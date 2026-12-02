"""Synthetic CPU contracts for Owner-only 48-image pilot preparation."""
from contextlib import nullcontext
import copy
import hashlib
import json
import os
from pathlib import Path
import signal
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from safeshift import ct1_pilot as m
from safeshift.fulltrain import ct1_run, ct1_smoke, supervision
from safeshift.evaluation.ct1_contract import ARMS
from safeshift.evaluation.ct1_pilot import replay
from safeshift.pilot.artifacts import write, write_bytes, export, verify_archive
from scripts import build_ct1_pilot_notebook as builder


class Tensor:
    device = SimpleNamespace(type="cpu")
    def __init__(self, rows): self.rows = rows
    def __len__(self): return len(self.rows)
    def __getitem__(self, index): return Tensor(self.rows[index])
    def tolist(self): return self.rows


class Processor:
    def apply_chat_template(self, *args, **kw):
        return {"input_ids": Tensor([[1, 2, 3]]), "image_grid_thw": Tensor([[1, 1, 1]])}


class Backend:
    """Injected fixture only; no model, real image or GPU operation."""
    def __init__(self):
        self.calls, self.cleanup_error = [], None
        self.processor = Processor()
        self.fail = self.telemetry_fail = self.cleanup_fail = False

    def generate(self, payload, arm, begin, tokens):
        self.processor.apply_chat_template(None)
        begin({"prompt_tokens": 3, "image_grid_thw": [[1, 1, 1]], "max_new_tokens": 768})
        self.calls.append(arm)
        if self.fail: raise RuntimeError("synthetic model failure")
        tokens({"input_ids": [1, 2, 3], "returned_ids": [[1, 2, 3, 4]], "seconds": 0.1})
        text = {"safety_level": "Level04"}
        if arm != "A": text.update(evidence_status="NO_VISIBLE_HAZARD", evidence=[])
        return {"raw_text": json.dumps(text), "new_tokens": 1, "eos": True, "at_cap": False}

    def finish_call(self):
        if self.cleanup_fail: self.cleanup_error = {"status": "FAILED"}

    def record_memory(self):
        if self.telemetry_fail: raise TimeoutError("synthetic optional telemetry")
        return {"call_cleanup": self.cleanup_error or {"status": "COMPLETE"}}

    def decode(self, *args): raise AssertionError("orphan tokens must never be replayed")


class PilotTest(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / "evidence"
        self.root.mkdir()
        self.images = self.base / "images"
        self.images.mkdir()
        self.plan = {"kind": "SYNTHETIC", "arms": list(ARMS), "cases": []}
        for i in range(48):
            case = f"p-{i:012x}"
            payload = f"synthetic-image-{i}".encode()
            write_bytes(self.images / (case + ".png"), payload)
            self.plan["cases"].append({"case_id": case, "image_sha256": m.digest(payload)})
        self.patch = patch.object(m, "PLAN", m.digest(m.encode(self.plan)))
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.cfg = {"series_id": "ct1-series-aabbccddeeff", "attempt_id": "ct1-pilot48-000000000000", "ordinal": 0,
                    "pilot_auxiliary_sha256": "a" * 64, "cpu_envelope_sha256": "b" * 64}
        self.state = m.binding(self.cfg)
        self.lookup = {(c, a): {"input_tokens": 3, "image_grid_thw": [[1, 1, 1]],
                "input_ids_sha256": m.digest(struct.pack("<qqq", 1, 2, 3))} for c, a, _ in ct1_run.schedule(self.plan)}

    def execute(self, backend, **kwargs):
        m.execute(self.root, self.plan, self.state, self.images, backend, time.monotonic() + 10000,
                  self.lookup, timer=lambda *_: nullcontext(), **kwargs)

    @staticmethod
    def receipt():
        return {"schema": "fresh-process-supervision-v1", "status": "EXITED", "returncode": 0,
                "group_kill_sent": True, "group_exit": {"status": "NO_LIVE_MEMBERS", "members": []}}

    def seal_parent(self, directory=None, *, bad_summary=False):
        root = self.root if directory is None else directory
        write(root / "identity.json", self.state)
        write(root / "attempt.json", {"route": m.ROUTE, "attempt_id": self.cfg["attempt_id"], "ordinal": 0})
        write(root / "config-summary.json", {"mode": "pilot", "loader_route": "CT1_DIRECT_SMOKE_V1",
              "checkpoint_stage_required": False, "runtime_probe_required": True})
        for name in ct1_run.PROBED_PROCESS_RECEIPTS: write(root / name, self.receipt())
        write(root / "checkpoint-stability.json", ct1_run.stable_journal(root))
        m.reconstruct(root, self.plan, self.state)
        if bad_summary:
            p = root / "summary.json";x = json.loads(p.read_bytes());x["returned"] = 144;p.write_bytes(m.encode(x))
        write(root / "export-status.json", {"route": m.ROUTE, "groups_closed": True, "resumable": True, "status": "PARTIAL"})
        archive = self.base / ("parent-" + str(time.monotonic_ns()) + ".zip")
        export(root, archive)
        return archive

    def test_full144_natural_calls_raw_tokens_and_evaluator_compatibility(self):
        b = Backend();self.execute(b)
        self.assertEqual(len(b.calls), 144)
        states = m.validate_slots(self.root, self.plan, self.state)
        self.assertEqual(set(states), {"RETURNED"})
        m.reconstruct(self.root, self.plan, self.state, states)
        runs = json.loads((self.root / "runs.json").read_bytes())
        decoded = replay(self.plan, runs, m.PLAN)
        self.assertEqual(len(decoded), 144)
        self.assertTrue(all(row["status"] == "SUCCESS" for row in decoded.values()))
        self.assertTrue(all(set(row) == {"case_id", "arm", "attempt_status", "raw_text"} for row in runs["records"]))
        self.assertIsInstance(b.processor, Processor)

    def test_insufficient_time_stops_before_intent(self):
        b = Backend()
        m.execute(self.root, self.plan, self.state, self.images, b, 1000, self.lookup,
                  clock=lambda: 400, timer=lambda *_: nullcontext())
        self.assertFalse(b.calls)
        self.assertFalse((self.root / "calls").exists())
        self.assertEqual(json.loads((self.root / "call-admission-stop.json").read_bytes())["next_slot"], 0)

    def test_initialize_rejects_finished_series_before_setup_or_readiness(self):
        b=Backend();self.execute(b)
        cfg={**self.cfg,'request_sha256':'c'*64,'pilot_commit':'d'*40,'resume':None}
        with self.assertRaisesRegex(ValueError,'PILOT_NO_REMAINING_CALLS'):
            m.initialize(self.root,cfg,self.plan)
        self.assertEqual(len(b.calls),144)
        self.assertEqual(set(m.validate_slots(self.root,self.plan,self.state)),{'RETURNED'})

    def test_failed_intent_never_retried_on_continuation(self):
        b = Backend();b.fail = True
        with self.assertRaisesRegex(RuntimeError, "synthetic model"): self.execute(b)
        b.fail = False;self.execute(b)
        self.assertEqual(len(b.calls), 144)
        self.assertEqual(m.validate_slots(self.root, self.plan, self.state).count("TECHNICAL_ERROR"), 1)

    def test_tokens_without_raw_and_pending_without_intent_are_not_replayed(self):
        b = Backend();b.fail = True
        with self.assertRaises(RuntimeError): self.execute(b)
        slot = self.root / "calls/000"
        m.publish(slot / "tokens.json", {"input_ids": [1, 2, 3], "returned_ids": [[1, 2, 3, 4]]}, limit=m.TOKEN_BYTES)
        pending = self.root / "calls/001" / (".tokens.json." + "a" * 32 + ".pending")
        write_bytes(pending, b'{"partial":')
        b.fail = False;self.execute(b)
        self.assertEqual(len(b.calls), 143)  # One failed call +142 new calls.
        self.assertEqual(m.validate_slots(self.root, self.plan, self.state).count("TECHNICAL_ERROR"), 2)
        self.assertFalse((slot / "raw.json").exists())
        m.reconstruct(self.root, self.plan, self.state)
        self.assertEqual(json.loads((self.root / "summary.json").read_bytes())["technical_error"], 2)

    def test_optional_memory_failure_keeps_all_raw(self):
        b = Backend();b.telemetry_fail = True;self.execute(b)
        self.assertEqual(m.validate_slots(self.root, self.plan, self.state).count("RETURNED"), 144)
        self.assertFalse((self.root / "calls/000/memory.json").exists())

    def test_invalid_raw_is_retained_and_never_retried_for_a_better_label(self):
        b = Backend();original = b.generate
        def invalid(*args):
            raw = original(*args);raw['raw_text'] = 'synthetic invalid output';return raw
        b.generate = invalid
        self.execute(b);self.execute(b)
        self.assertEqual(len(b.calls),144)
        m.reconstruct(self.root,self.plan,self.state)
        counts=json.loads((self.root/'summary.json').read_bytes())['arm_status_counts']
        self.assertEqual(counts, {a:{'INVALID':48} for a in ARMS})

    def test_readonly_collector_settings_parser_never_executes_notebook(self):
        from scripts.collect_ct1_pilot import notebook_owner
        cfg={**self.cfg,'route':m.ROUTE,'execution_actor':'OWNER_UI_ONLY'}
        doc={'cells':[{'id':'owner-settings','cell_type':'code','source':['OWNER='+repr(cfg)+'\n']} ]}
        self.assertEqual(notebook_owner(m.encode(doc)),cfg)
        doc['cells'][0]['source']=['import os\nOWNER='+repr(cfg)+'\n']
        with self.assertRaisesRegex(ValueError,'LITERAL'):notebook_owner(m.encode(doc))
        with self.assertRaisesRegex(ValueError,'DUPLICATE_JSON'):m.decode('{"key":1,"key":2}')

    def test_cleanup_error_preserves_returned_slot_and_stops_next(self):
        b = Backend();b.cleanup_fail = True
        with self.assertRaisesRegex(ValueError, "CLEANUP"): self.execute(b)
        self.assertEqual(len(b.calls), 1)
        self.assertTrue((self.root / "calls/000/raw.json").is_file())
        self.assertFalse((self.root / "calls/000/failure.json").exists())
        self.assertTrue(m.decode((self.root / "call-stop.json").read_bytes())["returned_raw_preserved"])
        self.assertEqual(m.validate_slots(self.root, self.plan, self.state)[0], "RETURNED")

    def test_input_hash_drift_denied_before_native_intent(self):
        b = Backend();self.lookup[next(iter(self.lookup))]["input_ids_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "PRE_INTENT"): self.execute(b)
        self.assertFalse(b.calls)
        self.assertFalse((self.root / "calls/000/intent.json").exists())
        self.assertIsInstance(b.processor, Processor)

    def test_checked_processor_returns_original_objects(self):
        inputs = Processor().apply_chat_template()
        p = SimpleNamespace(apply_chat_template=lambda *a, **kw: inputs)
        checked = m.CheckedProcessor(p, next(iter(self.lookup.values())))
        self.assertIs(checked.apply_chat_template(), inputs)

    def test_large135k_tokens_roundtrip_not64k_controller_read(self):
        c, a, h = ct1_run.schedule(self.plan)[0]
        slot = self.root / "calls/000"
        m.publish(slot / "intent.json", {"case_id": c, "arm": a, "image_sha256": h, "binding_sha256": m.digest(m.encode(self.state))})
        prefix = [151935] * 4800
        m.publish(slot / "tokens.json", {"input_ids": prefix, "returned_ids": [prefix + [151935] * 768], "seconds": 0.0}, limit=m.TOKEN_BYTES)
        self.assertGreater((slot / "tokens.json").stat().st_size, 65536)
        self.assertEqual(m.validate_slots(self.root, self.plan, self.state)[0], "TECHNICAL_ERROR")
        archive = self.seal_parent()
        calls, _ = m.verify_parent(archive, m.digest(archive.read_bytes()), self.state, plan=self.plan)
        self.assertEqual(calls["calls/000/tokens.json"], (slot / "tokens.json").read_bytes())

    def test_parent_corrupted_accounting_rejected(self):
        archive = self.seal_parent(bad_summary=True)
        with self.assertRaisesRegex(ValueError, "ACCOUNTING"): m.verify_parent(archive, m.digest(archive.read_bytes()), self.state, plan=self.plan)

    def test_parent_forbidden_payload_rejected_before_content_hashing(self):
        write_bytes(self.root / "truth.json", b'{"synthetic":true}')
        archive = self.seal_parent()
        with patch("safeshift.pilot.artifacts.verify_archive") as checked:
            with self.assertRaisesRegex(ValueError, "UNSAFE_MEMBER"): m.verify_parent(archive, m.digest(archive.read_bytes()), self.state)
            checked.assert_not_called()

    def test_parent_wrong_identity_or_unverified_groups_rejected(self):
        archive = self.seal_parent()
        changed = {**self.state, "run_id": "ct1-series-000000000001"}
        with self.assertRaisesRegex(ValueError, "SERIES_MISMATCH"): m.verify_parent(archive, m.digest(archive.read_bytes()), changed)
        with self.assertRaisesRegex(ValueError, "OUTER_SHA"): m.verify_parent(archive, "0" * 64, self.state)

    def test_supervisor_finalize_coverage_is_not_classification_quality(self):
        b = Backend();self.execute(b)
        with patch.object(ct1_smoke, "validate_load"):
            for name in ct1_run.PROBED_PROCESS_RECEIPTS: write(self.root / name, self.receipt())
            write(self.root / "config-summary.json", {"mode": "pilot", "loader_route": "CT1_DIRECT_SMOKE_V1",
                  "checkpoint_stage_required": False, "runtime_probe_required": True})
            self.assertEqual(m.finalize(self.root, self.plan, self.state, phases_succeeded=True), "PILOT144_COMPLETE")
        self.assertEqual(json.loads((self.root / "export-status.json").read_bytes())["scientific_utility"], "NOT_SCORED")

    def test_notebook_render_separates_core_and_pilot_hashes_and_clears_alarm(self):
        owner = {**self.cfg, "route": m.ROUTE, "scope": m.SCOPE, "execution_actor": "OWNER_UI_ONLY", "limits": m.LIMITS,
                 "core_commit": m.CORE_COMMIT, "core_capsule_sha256": m.CORE_CAPSULE, "pilot_commit": "c" * 40,
                 "plan_sha256": m.PLAN, "software_marker_sha256": m.SOFTWARE, "approved_drivers": [], "resume": None,
                 "pilot_input": "/kaggle/input/ct1-train48", "checkpoint": "/kaggle/input/ct1-qwen-checkpoint/revision",
                 "software_input": "/kaggle/input/ct1-qwen-software", "runtime_input": "/kaggle/input/ct1-qwen-cpu-runtime"}
        spec = {"source": "/kaggle/input/ct1-reviewed-source", "owner": owner}
        raw = builder.render(spec, b'# synthetic controller\n', b'{"rows":[]}')
        self.assertEqual(raw, builder.render(spec, b'# synthetic controller\n', b'{"rows":[]}'))
        self.assertEqual(raw, builder.render(m.decode(m.encode(spec)), b'# synthetic controller\n', b'{"rows":[]}'))
        shuffled={**spec,'owner':dict(reversed(list(owner.items())))}
        self.assertEqual(raw, builder.render(shuffled, b'# synthetic controller\n', b'{"rows":[]}'))
        doc = json.loads(raw)
        for c in doc["cells"]:
            if c["cell_type"] == "code": compile("".join(c["source"]), c["id"], "exec")
        code = "".join("".join(c["source"]) for c in doc["cells"] if c["cell_type"] == "code")
        self.assertIn(m.CORE_COMMIT, code)
        self.assertIn("signal.setitimer(signal.ITIMER_REAL,0)", code)
        self.assertNotIn("min_new_tokens", code)
        self.assertLess(len(raw), 950000)
        from unittest.mock import Mock
        fake=SimpleNamespace(SIGALRM=14,ITIMER_REAL=0,signal=Mock(),setitimer=Mock())
        first=next(c for c in doc['cells'] if c.get('id')=='gpu-observe')
        with patch.dict(sys.modules,{'signal':fake}),patch.object(subprocess,'run',side_effect=OSError('synthetic no GPU')):
            with self.assertRaisesRegex(OSError,'synthetic no GPU'):exec(''.join(first['source']),{})
        self.assertEqual(fake.setitimer.call_args.args,(0,0))

    @unittest.skipUnless(sys.platform == "linux", "Linux real setup cache advice")
    def test_prebuilt_probe_has_owned_scratch_and_real_wheel_reclaim(self):
        from scripts import run_ct1_native_pilot as common
        from safeshift.fulltrain import ct1_native
        scratch = self.base / "scratch"
        (scratch / "qwen-software/venv").mkdir(parents=True)
        (scratch / "qwen-software/cpython").mkdir()
        (scratch / "qwen-software/venv/fixture.bin").write_bytes(b"x" * 2**20)
        software = self.base / "software"
        (software / "wheels").mkdir(parents=True)
        (software / "wheels/fixture.whl").write_bytes(b"w" * 2**20)
        write(self.root / "setup-supervisor.json", self.receipt())
        info = scratch.stat()
        write(self.root / "scratch-ownership.json", {"device": info.st_dev, "inode": info.st_ino})
        args = SimpleNamespace(command="probe", job=self.base, scratch=scratch, deadline=time.monotonic()+30, repo=Path(__file__).resolve().parents[1])
        # phase() expects job/evidence, the same root created by setUp.
        cfg = {"observed_driver": "580.178.04"}
        values = (self.base, self.plan, software, self.base/"runtime", self.base/"checkpoint", {"wheels": [{"file":"fixture.whl","size":2**20}]})
        with patch.object(m, "layout", return_value=values), patch.object(ct1_native, "probe_runtime", return_value={"model_calls":0,"weights_loaded":False}):
            m.phase(args, cfg, common)
        advice = json.loads((self.root / "wheel-cache-advice.json").read_bytes())
        self.assertTrue(advice["files"]["fixture.whl"]["advised"])
        self.assertNotEqual(json.loads((self.root / "setup-cache-advice.json").read_bytes()).get("status"), "ADVICE_FAILED")

    def test_config_rejects_fake_source_or_expanded_runtime_limits(self):
        env = self.base / "cpu-envelope.json";env.write_bytes(b'{"rows":[]}')
        cfg = {**self.cfg, "route":m.ROUTE,"scope":m.SCOPE,"execution_actor":"OWNER_UI_ONLY","limits":m.LIMITS,
            "core_commit":m.CORE_COMMIT,"core_capsule_sha256":m.CORE_CAPSULE,"plan_sha256":m.PLAN,
            "software_marker_sha256":m.SOFTWARE,"pilot_commit":"a"*40,"request_sha256":"a"*64,
            "pilot_auxiliary_sha256":m.digest(Path(m.__file__).read_bytes()),"cpu_envelope_path":str(env.resolve()),
            "cpu_envelope_sha256":m.digest(env.read_bytes()),"approved_drivers":["580.178.04"],"observed_driver":"580.178.04","resume":None}
        path = self.base / "config.json"
        with patch.object(m,"CPU_ENVELOPE",m.digest(env.read_bytes())):
            path.write_bytes(m.encode(cfg));self.assertEqual(m.config(path)["route"],m.ROUTE)
            for key,value in [("route","CT1_DIRECT_SMOKE_V1"),("execution_actor","AGENT"),("ordinal",1),("core_commit","0"*40),("pilot_auxiliary_sha256","0"*64)]:
                bad=copy.deepcopy(cfg);bad[key]=value;path.write_bytes(m.encode(bad))
                with self.assertRaises(ValueError):m.config(path)
            bad=copy.deepcopy(cfg);bad['limits']['max_new_tokens']=769;path.write_bytes(m.encode(bad))
            with self.assertRaises(ValueError):m.config(path)

    def test_builder_registry_and_verified_parent_continue_without_fork_or_replay(self):
        """Synthetic provider receipt exercises the complete offline preparation seam."""
        from safeshift.internvl3763_operator import code_hash
        aux = Path(m.__file__).read_bytes()
        envelope = self.base/'envelope.json'
        envelope.write_bytes(m.encode({'rows':[{'case_id':c,'arm':a,**self.lookup[(c,a)]}
            for c,a,_ in ct1_run.schedule(self.plan)]}))
        plan = self.base/'plan.json';plan.write_bytes(m.encode(self.plan))
        initial = self.base/'initial';registry = self.base/'registry'
        with patch.object(builder,'git',return_value=aux),patch.object(builder,'source_payload',return_value=b'synthetic-capsule'),patch.object(m,'CORE_CAPSULE',m.digest(b'synthetic-capsule')),patch.object(m,'CPU_ENVELOPE',m.digest(envelope.read_bytes())):
            result=builder.prepare('a'*40,envelope,initial,registry,plan_path=plan)
            with self.assertRaisesRegex(ValueError,'EXISTING_SERIES'):
                builder.prepare('a'*40,envelope,self.base/'duplicate-initial',registry,plan_path=plan)
            self.cfg=m.decode((initial/'request.json').read_bytes())['owner'];self.state=m.binding(self.cfg)
            failed=Backend();failed.fail=True
            with self.assertRaisesRegex(RuntimeError,'synthetic model failure'):self.execute(failed)
            previous=self.seal_parent()
            provider=self.base/'collected';provider.mkdir()
            archive=provider/(result['attempt_id']+'.zip');archive.write_bytes(previous.read_bytes())
            book=(initial/'SafeShift_CT1_PILOT48_OWNER.ipynb').read_bytes()
            (provider/'provider-code.ipynb').write_bytes(book)
            receipt={'reconciled':True,'private':True,'enable_gpu':True,'enable_internet':False,
                'machine_shape':'NvidiaTeslaT4','status':'COMPLETE','job':'nguynanhtn/synthetic-pilot',
                'version':1,'code_sha256':code_hash(m.decode(book)),'provider_source_sha256':m.digest(book),
                'archives':[{'file':archive.name,'sha256':m.digest(archive.read_bytes())}]}
            collection=provider/'collection.json';collection.write_bytes(m.encode(receipt))
            kwargs={'plan_path':plan,'parent_collection':collection,
                'parent_notebook':initial/'SafeShift_CT1_PILOT48_OWNER.ipynb','parent_mount':'/kaggle/input/synthetic-pilot'}
            successor=builder.prepare('a'*40,envelope,self.base/'successor',registry,**kwargs)
            self.assertEqual(successor['ordinal'],1);self.assertEqual(successor['series_id'],result['series_id'])
            self.assertNotEqual(successor['attempt_id'],result['attempt_id'])
            with self.assertRaises(FileExistsError):
                builder.prepare('a'*40,envelope,self.base/'fork',registry,**kwargs)
            self.assertFalse((self.base/'fork').exists())
            kwargs['parent_mount']='/kaggle/input/unrelated-output'
            with self.assertRaisesRegex(ValueError,'MOUNT_JOB_BINDING'):
                builder.prepare('a'*40,envelope,self.base/'wrong-mount',registry,**kwargs)
            kwargs['parent_mount']='/kaggle/input/synthetic-pilot'
            doc=m.decode(book)
            for cell in doc['cells']:
                if cell.get('id')=='owner-settings':
                    cell['source']=[s.replace("'ordinal': 0", "'ordinal': 2") for s in cell['source']]
            different=m.encode(doc)
            kwargs['parent_notebook'].write_bytes(different)
            (provider/'provider-code.ipynb').write_bytes(different)
            receipt.update(code_sha256=code_hash(doc),provider_source_sha256=m.digest(different))
            collection.write_bytes(m.encode(receipt))
            with self.assertRaisesRegex(ValueError,'ARCHIVE_NOTEBOOK_ATTEMPT'):
                builder.prepare('a'*40,envelope,self.base/'wrong-notebook-ordinal',registry,**kwargs)

    @unittest.skipUnless(sys.platform == "linux", "Linux hard process deadline")
    def test_real_call_timeout_kills_and_parent_reaps_descendants(self):
        code = "import time,sys,subprocess;from safeshift import ct1_pilot as m;subprocess.Popen([sys.executable,'-c','import time;time.sleep(30)']);\nwith m.call_budget(time.monotonic()+.2):time.sleep(20)"
        with self.assertRaises(RuntimeError):
            supervision.run([sys.executable, "-B", "-c", code], cwd=Path(__file__).resolve().parents[1], env=os.environ.copy(),
                            deadline=time.monotonic() + 5, log=self.base / "child.log", receipt=self.base / "receipt.json", max_log_bytes=65536)
        self.assertTrue(supervision.process_group_closed(json.loads((self.base / "receipt.json").read_bytes())))
        self.assertEqual(signal.getitimer(signal.ITIMER_REAL), (0, 0))

    @unittest.skipUnless(sys.platform == "linux", "Linux real controller supervision")
    def test_three_phase_supervisor_real_receipts_and_partial_archive(self):
        self.run_supervised_fixture("success")

    @unittest.skipUnless(sys.platform == "linux", "Linux real controller supervision")
    def test_worker_timeout_keeps_raw_and_exports_only_after_reap(self):
        self.run_supervised_fixture("timeout")

    @unittest.skipUnless(sys.platform == "linux", "Linux real controller supervision")
    def test_unverified_closure_cannot_export_or_publish_worker_memory(self):
        self.run_supervised_fixture("unverified")

    def run_supervised_fixture(self, kind):
        run = "ct1-pilot48-123456789abc"
        job = self.base / run
        repo = self.base / ("ct1-source-" + run)
        repo.mkdir()
        plan_path = self.base / "fixture-plan.json";plan_path.write_bytes(m.encode(self.plan))
        args = SimpleNamespace(job=job, repo=repo, config=self.base/"config.json", deadline=time.monotonic()+300)
        cfg = {**self.cfg, "attempt_id":run,"resume":None,"request_sha256":"c"*64,"pilot_commit":"d"*40}
        actual_path, actual_run, mkdtemp = m.Path, supervision.run, m.tempfile.mkdtemp
        def path(*a, **kw): return actual_path(self.base) if a == ("/kaggle/working",) else actual_path(*a, **kw)
        child = '''import sys,os,json,time,hashlib
from pathlib import Path
phase,root,ready,kind,planpath=sys.argv[1:]
r=Path(root)
if phase=='worker':
 os.write(int(ready),b'1')
 plan=json.loads(Path(planpath).read_bytes());state=json.loads((r/'identity.json').read_bytes())
 def raw(v):return (json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2)+'\\n').encode()
 def save(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw(v))
 case=plan['cases'][0];s=r/'calls/000'
 save(s/'intent.json',{'case_id':case['case_id'],'arm':'A','image_sha256':case['image_sha256'],'binding_sha256':hashlib.sha256(raw(state)).hexdigest()})
 save(s/'tokens.json',{'input_ids':[1,2,3],'returned_ids':[[1,2,3,4]]})
 save(s/'raw.json',{'raw_text':'{"safety_level":"Level04"}','new_tokens':1,'eos':True,'at_cap':False,'tokens_sha256':hashlib.sha256((s/'tokens.json').read_bytes()).hexdigest()})
 if kind=='timeout':time.sleep(30)
'''
        published = []
        def intercepted(command, **kw):
            self.assertEqual(signal.getitimer(signal.ITIMER_REAL),(0,0))
            self.assertTrue((job/'evidence/scratch-ownership.json').is_file())
            if kind == "unverified":
                Path(kw['log']).write_text('synthetic missing reaping receipt')
                raise OSError('synthetic missing closure')
            phase = command[3];ready = str(kw['pass_fds'][0]) if kw.get('pass_fds') else 'none'
            if kind == 'timeout' and phase == 'worker':
                # Allow cold Linux/Python startup before testing an in-flight kill.
                # A subsecond deadline can instead exercise pre-start failure.
                kw['deadline'] = time.monotonic()+10;kw['readiness']=(kw['readiness'][0],kw['deadline'])
            return actual_run([sys.executable,'-B','-c',child,phase,str(job/'evidence'),ready,kind,str(plan_path)],**kw)
        def publish(*args):
            self.assertEqual(signal.getitimer(signal.ITIMER_REAL),(0,0));published.append(True)
        common = SimpleNamespace(observe_worker_load=lambda *a,**k:nullcontext({}),publish_worker_memory=publish)
        with patch.object(m,'Path',side_effect=path),patch.object(m.tempfile,'mkdtemp',side_effect=lambda *a,**k:mkdtemp(dir=self.base)),patch.object(m,'layout',return_value=(self.base,self.plan,None,None,None,None)),patch.object(supervision,'run',side_effect=intercepted),patch.object(ct1_smoke,'validate_load'),patch('safeshift.fulltrain.memory.ct1_ram_gate'):
            m.supervise(args,cfg,common)
        archive = self.base/(run+'.zip')
        if kind == 'unverified':
            self.assertFalse(archive.exists());self.assertFalse(published)
            self.assertTrue((job/'LOOSE_UNVERIFIED_GROUP.json').exists());return
        verify_archive(archive)
        status = json.loads((job/'evidence/export-status.json').read_bytes())
        self.assertEqual(status['status'],'PARTIAL' if kind=='success' else 'PARTIAL_OR_BLOCKED')
        self.assertEqual(status['coverage']['RETURNED'],1)
        self.assertTrue(published)
        for phase in ('setup','probe','worker'):
            self.assertTrue(supervision.process_group_closed(json.loads((job/'evidence'/(phase+'-supervisor.json')).read_bytes())))

    @unittest.skipUnless(os.environ.get('CT1_PILOT_PINNED_TEST')=='1','Pinned tiny Qwen3 CPU')
    def test_real_pinned_HF_natural_EOS_stays_one_token_not_forced768(self):
        import importlib.util
        import torch
        from transformers import Qwen3VLConfig,Qwen3VLForConditionalGeneration,BatchFeature
        from accelerate import dispatch_model
        from safeshift.fulltrain import ct1_native,qwen
        fixture_spec=importlib.util.spec_from_file_location('ct1_vram_cpu_fixture',Path(__file__).parent/'test_ct1_vram.py')
        old=importlib.util.module_from_spec(fixture_spec);fixture_spec.loader.exec_module(old)
        torch.manual_seed(19);torch.set_num_threads(2)
        cfg=Qwen3VLConfig(text_config={'vocab_size':64,'hidden_size':32,'intermediate_size':64,'num_hidden_layers':1,'num_attention_heads':4,'num_key_value_heads':2,'head_dim':8,'bos_token_id':1,'eos_token_id':2,'pad_token_id':0,'rope_scaling':{'rope_type':'default','mrope_section':[2,1,1]}},vision_config={'depth':1,'hidden_size':16,'intermediate_size':32,'out_hidden_size':32,'num_heads':2,'patch_size':2,'deepstack_visual_indexes':[]})
        model=dispatch_model(Qwen3VLForConditionalGeneration(cfg).eval(),{'':'cpu'},force_hooks=True)
        ids=torch.tensor([[1,4,5,6]])
        with torch.inference_mode():expected=model.generate(ids,max_new_tokens=1,do_sample=False)
        eos=int(expected[0,-1]);model.generation_config.eos_token_id=eos;model.model.rope_deltas=None
        processor=SimpleNamespace(apply_chat_template=lambda *a,**k:BatchFeature({'input_ids':ids,'attention_mask':torch.ones_like(ids),'image_grid_thw':torch.tensor([[1,1,1]])}))
        row={'input_tokens':4,'image_grid_thw':[[1,1,1]],'input_ids_sha256':m.digest(struct.pack('<qqqq',1,4,5,6))}
        backend=ct1_native.Backend.__new__(ct1_native.Backend)
        backend.torch=SimpleNamespace(cuda=old.FakeCuda(),inference_mode=torch.inference_mode)
        backend.model=model;backend.config=model.generation_config;backend.eos=[eos]
        backend.tokenizer=SimpleNamespace(decode=lambda *a,**k:'synthetic raw')
        backend.processor=m.CheckedProcessor(processor,row);backend.prompts={'A':'synthetic prompt'}
        backend.direct_route=True;backend.cleanup_error=None;backend.call_deadline=time.monotonic()+30
        backend.input_device=lambda:'cpu';recorded=[];options=[];original=model.generate
        def generate(**kw):
            self.assertNotIn('min_new_tokens',kw);self.assertEqual(kw['max_new_tokens'],768)
            options.append(kw);kw.pop('image_grid_thw');return original(**kw)
        hook=model._hf_hook
        with patch.object(ct1_native,'image_from_bytes',lambda *_:nullcontext(None)),patch.object(ct1_native,'memory_headroom',return_value={}),patch.object(qwen,'loaded_state'),patch.object(model,'generate',side_effect=generate):
            result=backend.generate(b'synthetic','A',lambda _:None,recorded.append)
        self.assertEqual(result['new_tokens'],1);self.assertTrue(result['eos']);self.assertFalse(result['at_cap'])
        self.assertEqual(len(recorded),1);self.assertEqual(recorded[0]['returned_ids'],expected.tolist())
        self.assertIs(model._hf_hook,hook);self.assertFalse(model._forward_hooks or model._forward_pre_hooks)
        self.assertFalse(torch.cuda.is_initialized())


if __name__ == "__main__":
    unittest.main()
