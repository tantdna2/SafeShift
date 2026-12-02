"""Direct smoke fixtures: synthetic bytes/models only, no provider or research I/O."""

from contextlib import contextmanager, nullcontext
from copy import deepcopy
from hashlib import sha256
from importlib.util import find_spec
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Event
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from zipfile import ZipFile
from io import BytesIO

from safeshift.data.saved_reports import json_bytes, strict_json
from safeshift.fulltrain import ct1_direct, ct1_native, ct1_run, ct1_smoke, provision, qwen, supervision
from safeshift.pilot.artifacts import write, write_bytes
from scripts import build_ct1_kaggle_notebooks as notebook
from scripts import prepare_ct1_native_pilot as preparation
from scripts import run_ct1_native_pilot as controller
from scripts import submit_ct1_smoke as operator


def request():
    owner = {"run_id": "ct1-smoke-0123456789ab", "plan_sha256": operator.PLAN_SHA,
             "software_marker_sha256": operator.SOFTWARE_SHA, "approved_drivers": [], "resume": None,
             "loader_route": ct1_smoke.ROUTE,
             "smoke_case": {"case_id": "p-0123456789ab", "image_sha256": "c" * 64}}
    refs = {"source": "owner/ct1-reviewed-source/9", "pilot_input": "owner/ct1-train48/1",
            "checkpoint": "owner/ct1-qwen-checkpoint/1", "software_input": "owner/ct1-qwen-software/1",
            "runtime_input": "owner/ct1-qwen-cpu-runtime/1"}
    for role, ref in refs.items():
        if role != "source":
            owner[role] = "/kaggle/input/" + ref.split("/")[1]
    owner["checkpoint"] += "/" + ct1_run.REVISION
    return {"settings": {"source": "/kaggle/input/ct1-reviewed-source", "source_commit": "a" * 40,
                         "source_zip_sha256": "b" * 64, "owner": owner},
            "inputs": refs, "kaggle_owner": "owner", "data_authority_ref": "synthetic Owner chat scope",
            "agent_attempt": {"route": operator.AGENT_ROUTE, "attempt_id": "0123456789ab", "prior_attempts": []}}


class SmokeContractTests(unittest.TestCase):
    def test_direct_renderer_binds_five_inputs_and_preserves_templates(self):
        value = request()
        bound, seal, raw = operator.prepare(value)
        self.assertEqual(bound["job"], "owner/" + operator.JOB + "-0123456789ab")
        self.assertEqual(bound["limits"], operator.LIMITS)
        self.assertEqual(bound["engineering"]["ram_admission_scope"], ct1_smoke.SCOPE)
        cells = strict_json(raw)["cells"]
        source = "".join(cells[-1]["source"])
        compile(source, "direct-smoke", "exec")
        self.assertIn('"configs/ct1_cpu_runtime.json"', source)
        self.assertIn('"runtime_input")', source)
        self.assertNotIn('"runtime_input")', notebook.BOOTSTRAP)
        self.assertTrue(all(isinstance(cell["source"], str) for cell in cells))
        self.assertIn(seal, "".join(cells[-2]["source"]))
        self.assertEqual(raw, operator.prepare(value)[2])
        self.assertEqual(raw, operator.prepare(strict_json(json_bytes(value)))[2])
        for role in ("checkpoint", "software_input", "pilot_input", "runtime_input"):
            bad = deepcopy(value)
            bad["inputs"][role] = bad["inputs"][role][:-1] + "2"
            with self.assertRaises(ValueError):
                operator.prepare(bad)
        bad = deepcopy(value)
        bad["owner_ui_slug"] = operator.JOB + "-ui"
        with self.assertRaisesRegex(ValueError, "OWNER_UI"):
            operator.prepare(bad)

    def test_source_capsule_explicit_runtime_allowlist_and_source_only_transport(self):
        calls = []
        def archive(argv, **_):
            calls.append(argv)
            output = BytesIO()
            with ZipFile(output, "w") as bundle:
                for name in argv[5:]:
                    if name != "safeshift":
                        bundle.writestr(name, b"synthetic source")
            return output.getvalue()
        with patch.object(preparation.subprocess, "check_output", side_effect=archive):
            legacy = preparation.source_payload("a" * 40)
            direct = preparation.source_payload("a" * 40, direct_smoke=True)
            with ZipFile(BytesIO(legacy)) as bundle:
                self.assertNotIn("configs/ct1_cpu_runtime.json", bundle.namelist())
            with ZipFile(BytesIO(direct)) as bundle:
                self.assertIn("configs/ct1_cpu_runtime.json", bundle.namelist())
            with TemporaryDirectory() as directory:
                output = Path(directory) / "source"
                preparation.source_bundle("a" * 40, output, direct_smoke=True)
                self.assertEqual({p.name for p in output.iterdir()},
                                 {"ct1-source.json", "ct1-source-base64.bin"})

    def test_direct_setup_reuses_existing_installer_without_build_or_guard(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "logs"
            output.mkdir()
            receipt = {"python": "3.12.13", "zlib": "1.2.11"}
            with (patch.object(ct1_smoke.ct1_prebuilt, "restore", return_value=(root / "bin/python3.12", receipt)) as restore,
                  patch.object(provision, "wheelhouse_input") as wheels,
                  patch.object(provision, "prepare") as compile_python,
                  patch.object(provision, "install_qwen_wheelhouse", return_value=root / "qwen-software/venv/bin/python") as install,
                  patch.object(ct1_smoke.subprocess, "run", return_value=None)):
                result = ct1_smoke.setup(root / "runtime-input", root / "software", "a" * 64, {},
                                         root, root, output, time.monotonic() + 10)
            compile_python.assert_not_called()
            restore.assert_called_once()
            wheels.assert_called_once()
            self.assertEqual(install.call_args.kwargs["pip_options"], ("--no-cache-dir", "--no-compile"))
            self.assertEqual(result, root / "qwen-software/venv/bin/python")
            self.assertNotIn("LD_LIBRARY_PATH", provision.clean_env(root, root))

    def test_agent_history_requires_terminal_code_and_sealed_collection(self):
        from safeshift.internvl3763_operator import code_hash
        with TemporaryDirectory() as directory:
            root = Path(directory)
            receipt = {"job": "owner/" + operator.JOB, "version": 1, "status": "COMPLETE", "reconciled": True}
            path = "data/processed/prior.json"
            digest = write(root / path, receipt)
            row = {**{k: receipt[k] for k in ("job", "version", "status")},
                   "code_sha256": code_hash({"cells": []}), "collection_receipt": path, "collection_sha256": digest}
            value = request()
            value["agent_attempt"]["prior_attempts"] = [row]
            bound = operator.prepare(value)[0]
            response = SimpleNamespace(metadata=SimpleNamespace(ref=row["job"], is_private=True, current_version_number=1),
                                       blob=SimpleNamespace(source='{"cells":[]}'))
            remote = SimpleNamespace(kernels=SimpleNamespace(kernels_api_client=SimpleNamespace(get_kernel=lambda _: response)))
            client = SimpleNamespace(kernels_status=lambda _: SimpleNamespace(status="COMPLETE"),
                                     build_kaggle_client=lambda: nullcontext(remote))
            sdk = SimpleNamespace(ApiGetKernelRequest=SimpleNamespace)
            with (patch.dict(sys.modules, {"kagglesdk.kernels.types.kernels_api_service": sdk}),
                  patch.object(operator, "PROJECT", root)):
                operator.verify_prior_attempts(client, bound, {row["job"]})
                with self.assertRaisesRegex(ValueError, "UNKNOWN_PRIOR"):
                    operator.verify_prior_attempts(client, bound, {row["job"], "owner/ct1-smoke-unknown"})
                client.kernels_status = lambda _: SimpleNamespace(status="RUNNING")
                with self.assertRaisesRegex(ValueError, "RUNNING_OR_UNKNOWN"):
                    operator.verify_prior_attempts(client, bound, {row["job"]})
                client.kernels_status = lambda _: SimpleNamespace(status="COMPLETE")
                response.metadata.current_version_number = 2
                with self.assertRaisesRegex(ValueError, "CODE_IDENTITY"):
                    operator.verify_prior_attempts(client, bound, {row["job"]})
                (root / path).write_bytes(b"changed")
                with self.assertRaises(ValueError):
                    operator.verify_prior_attempts(client, bound, {row["job"]})

    def test_direct_refuses_staging_and_pilot_before_inputs(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            value = request()["settings"]["owner"]
            value = {**value, "source_commit": "a" * 40, "source_capsule_sha256": "b" * 64,
                     "observed_driver": "570.26", "approved_drivers": ["570.26"],
                     "mode": "smoke", "operator_request_sha256": "d" * 64}
            write(path, value)
            for phase in ("stage", "io-probe"):
                with patch.object(controller, "layout") as layout, self.assertRaisesRegex(ValueError, "STAGING_FORBIDDEN"):
                    controller.worker(SimpleNamespace(config=path, command=phase, deadline=time.monotonic()+30,
                                                      job=Path(directory), scratch=Path(directory)))
                layout.assert_not_called()
            with self.assertRaisesRegex(ValueError, "NO_TRUSTED_SINGLE_USE"):
                controller.require_native_admission({"mode": "pilot", "loader_route": ct1_smoke.ROUTE})

    def test_current_native_worker_uses_verified_factory_without_staging_or_extra_hash(self):
        from test_ct1_native import NativeTest
        fixture = NativeTest()
        fixture.setUp()
        reader, writer = os.pipe()
        try:
            cfg = fixture.config_value(mode="smoke", run_id="ct1-smoke-000000000000",
                loader_route=ct1_smoke.ROUTE, runtime_input="/kaggle/input/ct1-qwen-cpu-runtime",
                smoke_case=fixture.plan["cases"][0], operator_request_sha256="d"*64)
            config = fixture.root/"config.json"
            write(config, cfg)
            state = controller.binding(cfg, {})
            (fixture.root/"direct-worker").mkdir()
            root = fixture.evidence("direct-worker/evidence", mode="smoke", binding=state)
            write(root/"probe-supervisor.json", fixture.receipt())
            write(root/"runtime-probe.json", {"model_calls": 0, "weights_loaded": False})
            write(root/ct1_smoke.RECORD, {"status": "COMPLETE", "synthetic": True})
            backend = SimpleNamespace(config=SimpleNamespace(to_dict=lambda:{}), record_memory=lambda:{},
                                      input_device=lambda: "cuda:1")
            def construct(checkpoint, repo, *, before_load, verified_load):
                self.assertTrue(callable(verified_load))
                before_load()
                return backend
            with (patch.object(controller, "layout", return_value=(fixture.data, fixture.root, fixture.root, {},
                  {**fixture.plan, "cases": fixture.plan["cases"][:1]})),
                  patch.object(controller, "admit_model_load") as admission,
                  patch.object(controller.gpu_driver, "bind", return_value="driver"),
                  patch.object(controller.memory, "observe"),
                  patch.object(ct1_native, "Backend", side_effect=construct),
                  patch.object(ct1_native, "verify_checkpoint") as hash_again,
                  patch.object(ct1_native, "advise_locked_files") as weight_advice,
                  patch.object(controller.ct1_checkpoint, "verified_stage") as staged,
                  patch.object(ct1_run, "execute") as execute):
                controller.worker(SimpleNamespace(command="worker", config=config, job=root.parent,
                    scratch=fixture.root, deadline=time.monotonic()+30, loaded_by=time.monotonic()+20, loaded_fd=writer))
            writer = None  # Worker owns/closes its readiness pipe endpoint.
            self.assertEqual(os.read(reader, 1), b"1")
            admission.assert_called_once()
            execute.assert_called_once()
            staged.assert_not_called()
            hash_again.assert_not_called()
            weight_advice.assert_not_called()
        finally:
            os.close(reader)
            if writer is not None:
                try:
                    os.close(writer)
                except OSError:
                    pass
            fixture.doCleanups()

    def test_agent_post_remains_one_shot_per_attempt_and_unknown_local_intent_blocks(self):
        bound, seal, raw = operator.prepare(request())
        with TemporaryDirectory() as directory:
            root = Path(directory)
            ledger = root/"0123456789ab"
            response = SimpleNamespace(error="", ref="/code/"+bound["job"], version_number=1,
                invalid_dataset_sources=[], invalid_competition_sources=[], invalid_kernel_sources=[],
                invalid_model_sources=[], invalid_tags=[])
            posts = []
            def post(client, checked_request, notebook_bytes):
                self.assertTrue((ledger/"push-intent.json").is_file())
                metadata = strict_json((ledger/"submission/kernel-metadata.json").read_bytes())
                self.assertEqual(len(metadata["dataset_sources"]), 5)
                self.assertEqual(metadata["title"], bound["job"].split("/")[1])
                self.assertEqual(checked_request, bound)
                self.assertEqual(notebook_bytes, raw)
                posts.append(checked_request["job"])
                return response
            with (patch.object(operator, "api", return_value=SimpleNamespace()),
                  patch.object(operator, "push_direct", side_effect=post),
                  patch.object(operator, "provider_inventory", return_value={}),
                  patch.object(operator, "bounded_http", return_value=nullcontext())):
                operator.submit(bound, seal, raw, sha256(raw).hexdigest(), ledger)
                with self.assertRaisesRegex(ValueError, "NO_RETRY"):
                    operator.submit(bound, seal, raw, sha256(raw).hexdigest(), ledger)
                self.assertEqual(len(posts), 1)
                newer = deepcopy(bound)
                newer["agent_attempt"]["attempt_id"] = "000000000001"
                newer["job"] = "owner/"+operator.JOB+"-000000000001"
                with self.assertRaisesRegex(ValueError, "UNRECONCILED_LOCAL_INTENT"):
                    operator.submit(newer, seal, raw, sha256(raw).hexdigest(), root/"000000000001")
                self.assertEqual(len(posts), 1)


    @unittest.skipUnless(find_spec("kagglesdk"), "pinned official Kaggle SDK serialization")
    def test_official_direct_request_preserves_exact_bytes_and_explicit_gpu_batch_settings(self):
        bound, _, raw = operator.prepare(request())
        captured = []
        def save(call):
            captured.append(call.to_dict())
            return "synthetic-provider-response"
        client = SimpleNamespace(build_kaggle_client=lambda: nullcontext(SimpleNamespace(
            kernels=SimpleNamespace(kernels_api_client=SimpleNamespace(save_kernel=save)))))
        self.assertEqual(operator.push_direct(client, bound, raw), "synthetic-provider-response")
        wire, = captured
        self.assertEqual(wire["text"].encode("utf-8"), raw)
        self.assertEqual(wire["slug"], bound["job"])
        self.assertEqual(wire["kernelExecutionType"], "SAVE_AND_RUN_ALL")
        self.assertEqual(wire["machineShape"], "NvidiaTeslaT4")
        self.assertEqual(wire["sessionTimeoutSeconds"], 5400)
        self.assertTrue(wire["isPrivate"])
        self.assertTrue(wire["enableGpu"])
        self.assertFalse(wire["enableTpu"])
        self.assertFalse(wire["enableInternet"])
        self.assertEqual(wire["datasetDataSources"], [bound["inputs"][role] for role in operator.DIRECT_ROLES])
        self.assertNotIn("id", wire)

    def test_direct_response_rejections_preserve_intent_and_block_every_second_post(self):
        bound, seal, raw = operator.prepare(request())
        for changed in ({"ref":"/code/owner/wrong-job"}, {"error":"provider rejected"},
                        {"invalid_dataset_sources":["owner/missing/1"]}, {"version_number":2}):
            with self.subTest(changed=changed), TemporaryDirectory() as directory:
                ledger = Path(directory)/"attempt"
                response = SimpleNamespace(**({"error":"", "ref":"/code/"+bound["job"], "version_number":1,
                    "invalid_dataset_sources":[], "invalid_competition_sources":[], "invalid_kernel_sources":[],
                    "invalid_model_sources":[], "invalid_tags":[]} | changed))
                with (patch.object(operator,"api",return_value=SimpleNamespace()),
                      patch.object(operator,"provider_inventory",return_value={}),
                      patch.object(operator,"bounded_http",return_value=nullcontext()),
                      patch.object(operator,"push_direct",return_value=response) as post):
                    with self.assertRaisesRegex(ValueError,"UNCERTAIN_NO_RETRY"):
                        operator.submit(bound,seal,raw,sha256(raw).hexdigest(),ledger)
                    self.assertTrue((ledger/"push-intent.json").exists())
                    self.assertTrue((ledger/"submission-reconciliation.json").exists())
                    self.assertFalse((ledger/"submitted.json").exists())
                    with self.assertRaisesRegex(ValueError,"POSSIBLE_SUBMISSION_NO_RETRY"):
                        operator.submit(bound,seal,raw,sha256(raw).hexdigest(),ledger)
                    self.assertEqual(post.call_count,1)


class SmokeCustodyTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "linux", "verified owned runtime cache advice")
    def test_prebuilt_native_reclaim_and_preload_do_not_require_source_archives(self):
        with TemporaryDirectory() as directory:
            base = Path(directory).resolve()
            root, scratch = base/"evidence", base/"scratch"
            root.mkdir(); scratch.mkdir()
            runtime = scratch/"qwen-software/venv/lib"
            runtime.mkdir(parents=True)
            (runtime/"synthetic.bin").write_bytes(b"a"*(2*2**20))
            st = scratch.stat()
            write(root/"scratch-ownership.json", {"device":st.st_dev,"inode":st.st_ino})
            receipt = {"schema":"fresh-process-supervision-v1","status":"EXITED","returncode":0,
                       "group_kill_sent":True,"group_exit":{"status":"NO_LIVE_MEMBERS","members":[]}}
            for phase in ("setup","probe"):
                write(root/(phase+"-supervisor.json"),receipt)
            with patch.object(controller.memory,"observe"):
                controller.reclaim_setup(root,scratch,time.monotonic()+10,source_archives=False)
                report = strict_json((root/"setup-cache-advice.json").read_bytes())
                self.assertEqual(report["advised_files"],1)
                self.assertEqual(report["advised_bytes"],2*2**20)
                self.assertFalse((scratch/"ct1-build-archives").exists())
                budgets = ct1_native.release_budgets(["580.178.04"])
                with (patch.object(controller.environment,"host_memory",side_effect=[
                        {"available_bytes":ct1_smoke.FLOOR-1},{"available_bytes":ct1_smoke.FLOOR}]),
                      patch.object(controller.gpu_driver,"hardware")):
                    controller.admit_model_load(root,scratch,time.monotonic()+10,budgets,"driver",
                                                source_archives=False)
                self.assertEqual(strict_json((root/"preload-cache-advice.json").read_bytes())["advised_files"],1)
                self.assertTrue((root/"model-load-start.json").exists())

    def test_agent_history_rejects_missing_earlier_versions_before_provider_access(self):
        value=request()
        value["agent_attempt"]["prior_attempts"]=[{"job":"owner/"+operator.JOB,"version":2,
            "status":"COMPLETE","code_sha256":"c"*64,"collection_receipt":"data/processed/history.json",
            "collection_sha256":"d"*64}]
        with self.assertRaisesRegex(ValueError,"NONCONTIGUOUS"):
            operator.prepare(value)
        bound=operator.prepare(request())[0]
        bound["agent_attempt"]["prior_attempts"]=value["agent_attempt"]["prior_attempts"]
        client=SimpleNamespace(build_kaggle_client=unittest.mock.Mock())
        with self.assertRaisesRegex(ValueError,"NONCONTIGUOUS"):
            operator.verify_prior_attempts(client,bound,{"owner/"+operator.JOB})
        client.build_kaggle_client.assert_not_called()

    def test_post_raw_telemetry_write_failure_does_not_abort_next_arms(self):
        # Use the shared real journal fixture, never a production backend.
        from test_ct1_native import NativeTest, FixtureBackend
        fixture = NativeTest()
        fixture.setUp()
        try:
            fixture.plan = {**fixture.plan, "cases": fixture.plan["cases"][:1]}
            fixture.binding = {**fixture.binding, "max_calls": 3}
            root = fixture.evidence("telemetry")
            backend = FixtureBackend()
            backend.direct_route = True
            backend.finish_call = lambda: None
            original = ct1_run.publish_slot
            def fail(path, value):
                if path.name == "memory.json":
                    raise OSError("synthetic telemetry failure")
                return original(path, value)
            with patch.object(ct1_run, "publish_slot", side_effect=fail):
                fixture.run_it(root, backend)
            self.assertEqual(len(backend.calls), 3)
            self.assertEqual(len(list(root.glob("calls/*/raw.json"))), 3)
            self.assertFalse(list(root.glob("calls/*/failure.json")))
        finally:
            fixture.doCleanups()

    def test_cleanup_error_cannot_override_raw_and_blocks_next_generate(self):
        backend = ct1_native.Backend.__new__(ct1_native.Backend)
        backend.direct_route = True
        backend.cleanup_error = None
        def fail():
            raise RuntimeError("synthetic CUDA cleanup failure")
        backend.torch = SimpleNamespace(cuda=SimpleNamespace(empty_cache=fail))
        backend.finish_call()
        self.assertEqual(backend.cleanup_error, {"status": "FAILED", "type": "RuntimeError"})
        with self.assertRaisesRegex(ValueError, "CLEANUP_UNHEALTHY"):
            backend.generate(b"", "A", None, None)

    def test_cleanup_failure_after_return_keeps_raw_and_stops_remaining_arms(self):
        from test_ct1_native import NativeTest, FixtureBackend
        fixture = NativeTest()
        fixture.setUp()
        try:
            fixture.plan = {**fixture.plan, "cases": fixture.plan["cases"][:1]}
            fixture.binding = {**fixture.binding, "max_calls": 3}
            root = fixture.evidence("cleanup")
            backend = FixtureBackend()
            backend.direct_route = True
            def cleanup():
                self.assertTrue((root / "calls/000/raw.json").is_file())
                self.assertTrue((root / "calls/000/result.json").is_file())
                backend.cleanup_error = {"status": "FAILED", "type": "RuntimeError"}
            backend.finish_call = cleanup
            with self.assertRaisesRegex(ValueError, "CLEANUP_UNHEALTHY"):
                fixture.run_it(root, backend)
            self.assertEqual(len(backend.calls), 1)
            self.assertTrue((root / "calls/000/raw.json").is_file())
            self.assertTrue((root / "calls/000/failure.json").is_file())
            self.assertFalse((root / "calls/001/intent.json").exists())
        finally:
            fixture.doCleanups()

    def test_healthy_cleanup_over_one_second_uses_explicit_ten_second_allowance(self):
        backend = ct1_native.Backend.__new__(ct1_native.Backend)
        backend.direct_route = True
        backend.cleanup_error = None
        backend.torch = SimpleNamespace(cuda=SimpleNamespace(empty_cache=lambda: time.sleep(1.05)))
        backend.finish_call()
        self.assertIsNone(backend.cleanup_error)
        self.assertEqual(ct1_native.CALL_CLEANUP_SECONDS, 10)

    def test_cleanup_allowance_cannot_extend_existing_worker_deadline(self):
        backend = ct1_native.Backend.__new__(ct1_native.Backend)
        backend.direct_route = True
        backend.cleanup_error = None
        release = Event()
        backend.torch = SimpleNamespace(cuda=SimpleNamespace(empty_cache=lambda: release.wait(5)))
        began = time.monotonic()
        backend.call_deadline = began+.05
        try:
            backend.finish_call()
            self.assertLess(time.monotonic()-began, .5)
            self.assertEqual(backend.cleanup_error["type"], "CLEANUP_TIMEOUT")
        finally:
            release.set()

    def test_hung_optional_cuda_observer_is_bounded(self):
        backend = ct1_native.Backend.__new__(ct1_native.Backend)
        backend.direct_route = True
        backend.cleanup_error = None
        released = Event()
        backend.failure_memory = lambda: (released.wait(5), {})[1]
        began = time.monotonic()
        try:
            value = backend.record_memory()
            self.assertLess(time.monotonic() - began, 1)
            self.assertEqual(value["error_type"], "OBSERVER_TIMEOUT")
        finally:
            released.set()

    @unittest.skipUnless(sys.platform == "linux", "Linux admission/read deadline and signals")
    def test_admission_read_timeout_and_ram_denial_precede_read(self):
        with TemporaryDirectory() as directory:
            policy = ct1_smoke.Admission(Path(directory))
            with patch.object(ct1_smoke.environment, "host_memory", return_value={"available_bytes": ct1_smoke.FLOOR}):
                policy("before-read", deadline=time.monotonic()+2)
            self.assertEqual(policy.summary()["boundaries_admitted"], 1)
            self.assertFalse(policy.summary()["wait_observed"])
            with (patch.object(ct1_smoke.environment, "host_memory", return_value={"available_bytes": ct1_smoke.FLOOR-1}),
                  patch.object(policy.recovery, "admit", return_value=None)):
                with self.assertRaisesRegex(ValueError, "ADMISSION_DENIED"):
                    policy("before-materialize", deadline=time.monotonic()+2)
            def stall(**_):
                time.sleep(5)
            began = time.monotonic()
            with patch.object(ct1_smoke.environment, "host_memory", side_effect=stall):
                with self.assertRaises(TimeoutError):
                    policy("before-read", deadline=began+.05)
            self.assertLess(time.monotonic()-began, 1)
            self.assertEqual(signal.getitimer(signal.ITIMER_REAL), (0, 0))

    @unittest.skipUnless(sys.platform == "linux", "Linux O_DIRECT syscall deadline")
    def test_native_read_syscall_keeps_30_second_ceiling_inside_phase_budget(self):
        from test_ct1_direct import DirectCheckpointTests
        fixture = DirectCheckpointTests()
        fixture.setUp()
        deadlines = []
        def timer(deadline, stage):
            deadlines.append((deadline-time.monotonic(), stage))
            return nullcontext()
        try:
            with patch.object(ct1_direct.supervision, "parent_deadline", side_effect=timer):
                with ct1_direct.VerifiedCheckpoint(fixture.root, fixture.root,
                        deadline=time.monotonic()+90, boundary=lambda *_, **__: None):
                    pass
            self.assertTrue(deadlines)
            self.assertTrue(all(0 < remaining <= 30 and stage == "ct1_direct_read"
                                for remaining, stage in deadlines))
        finally:
            fixture.doCleanups()

    @unittest.skipUnless(sys.platform == "linux", "Linux O_DIRECT syscall deadline")
    def test_direct_reader_read_timeout_restores_fd_buffer_and_seam(self):
        from test_ct1_direct import DirectCheckpointTests
        fixture = DirectCheckpointTests()
        fixture.setUp()
        try:
            for phase in ("verify", "materialize"):
                reader = ct1_direct.VerifiedCheckpoint(fixture.root, fixture.root,
                    deadline=time.monotonic()+10, boundary=lambda *_, **__: None, phase_seconds=5)
                def admit(event, **_):
                    if event == "before-read" and reader._phase == phase:
                        reader.deadline = min(reader.deadline, time.monotonic()+.05)
                reader._boundary = admit
                def stalled(*_):
                    time.sleep(5)
                began = time.monotonic()
                with patch.dict(sys.modules, {"torch": SimpleNamespace()}), self.assertRaises(TimeoutError):
                    if phase == "verify":
                        with patch.object(os, "preadv", side_effect=stalled), reader:
                            self.fail("expired verification admitted")
                    else:
                        with reader:
                            fd = next(iter(reader._shards.values())).fd
                            with patch.object(os, "preadv", side_effect=stalled):
                                with reader.open(fixture.shard) as handle:
                                    handle.get_tensor("a")
                self.assertLess(time.monotonic()-began, 1)
                self.assertFalse(reader._live)
                self.assertFalse(reader._handles)
                self.assertTrue(reader._buffer.closed)
                for shard in reader._shards.values():
                    with self.assertRaises(OSError):
                        os.fstat(shard.fd)
                self.assertEqual(signal.getitimer(signal.ITIMER_REAL), (0, 0))
        finally:
            fixture.doCleanups()

    @unittest.skipUnless(sys.platform == "linux", "Linux timer scopes")
    def test_native_r5_extension_uses_actual_floor_and_explicit_scope(self):
        from test_ct1_balloon import Clock, measured
        from safeshift.fulltrain.ct1_balloon import BalloonRecovery
        with TemporaryDirectory() as directory:
            policy = ct1_smoke.Admission(Path(directory))
            clock = Clock()
            values = [lambda: measured(clock), lambda: measured(clock, host=ct1_smoke.FLOOR, balloon=0)]
            policy.recovery = BalloonRecovery(ct1_smoke.FLOOR, policy.record,
                probe=lambda: values.pop(0)(), clock=clock, sleep=clock.sleep,
                timer=lambda *_: nullcontext(), scope=ct1_smoke.SCOPE)
            with patch.object(ct1_smoke.environment, "host_memory", return_value={"available_bytes": ct1_smoke.FLOOR-1}):
                policy("before-hf-cast", deadline=time.monotonic()+10)
            self.assertEqual(policy.minimum, ct1_smoke.FLOOR)
            self.assertEqual(clock.sleeps, [1])
            rows = [strict_json(line) for line in (Path(directory)/"direct-balloon-admission.jsonl").read_bytes().splitlines()]
            self.assertEqual([r["decision"] for r in rows], ["WAIT", "ADMIT"])
            self.assertTrue(all(r["scope"] == ct1_smoke.SCOPE for r in rows))
            self.assertTrue(all(not r.get("balloon_is_usable_ram", False) for r in rows))

    @unittest.skipUnless(sys.platform == "linux", "Linux publication SIGALRM")
    def test_optional_memory_timeout_before_and_after_atomic_publication(self):
        for after in (False, True):
            with self.subTest(after=after), TemporaryDirectory() as directory:
                root = Path(directory)
                write(root / "raw.json", {"authoritative": True})
                write(root / "result.json", {"authoritative": True})
                original = ct1_run.publish_slot
                def stall(path, value):
                    if after:
                        original(path, value)
                    time.sleep(5)
                began = time.monotonic()
                with patch.object(ct1_run, "publish_slot", side_effect=stall), self.assertRaises(TimeoutError):
                    ct1_run.publish_optional_memory(root, {"status": "OBSERVED"}, began+10)
                self.assertLess(time.monotonic()-began, 1.5)
                self.assertTrue((root/"raw.json").is_file())
                self.assertTrue((root/"result.json").is_file())
                self.assertEqual((root/"memory.json").exists(), after)
                if after:
                    self.assertEqual(strict_json(ct1_run.read_controller_record(root, "memory.json")), {"status": "OBSERVED"})
                    os.link(root/"memory.json", root/"aliased.json")
                    with self.assertRaisesRegex(ValueError, "TYPE_OR_SIZE|NONREGULAR_OR_HARDLINK"):
                        ct1_run.read_controller_record(root, "memory.json")
                self.assertEqual(signal.getitimer(signal.ITIMER_REAL), (0, 0))

    @unittest.skipUnless(sys.platform == "linux", "Linux native R5 admission")
    def test_delayed_final_r5_receipt_cannot_admit_stale_ram(self):
        from test_ct1_balloon import Clock, measured
        from safeshift.fulltrain.ct1_balloon import BalloonRecovery
        with TemporaryDirectory() as directory:
            policy = ct1_smoke.Admission(Path(directory))
            clock = Clock()
            def delayed_receipt(row):
                policy.record(row)
                if row["decision"] == "ADMIT":
                    clock.now += 1.1  # Emulates the final durable fsync delay.
            policy.recovery = BalloonRecovery(ct1_smoke.FLOOR, delayed_receipt,
                probe=lambda: measured(clock, host=ct1_smoke.FLOOR), clock=clock,
                sleep=clock.sleep, timer=lambda *_: nullcontext(), scope=ct1_smoke.SCOPE)
            with patch.object(ct1_smoke.environment, "host_memory", return_value={"available_bytes": ct1_smoke.FLOOR-1}):
                with self.assertRaisesRegex(ValueError, "STALE_READING"):
                    policy("before-materialize", deadline=time.monotonic()+10)
            self.assertEqual(policy.count, 0)
            self.assertLessEqual(policy.recovery.spent_seconds, 30)


@unittest.skipUnless(sys.platform == "linux" and all(find_spec(name) for name in
                    ("torch", "transformers", "safetensors", "accelerate")), "pinned Linux model seam")
class NativePinnedSeamTests(unittest.TestCase):
    def test_backend_tiny_hf_parity_restores_seam_and_closes_fds(self):
        import safetensors
        import torch
        import transformers
        from transformers import Qwen3VLConfig, Qwen3VLForConditionalGeneration, modeling_utils
        self.assertEqual((torch.__version__, transformers.__version__, safetensors.__version__),
                         ("2.10.0+cu128", "4.57.1", "0.6.2"))
        for tied in (False, True):
            with self.subTest(tied=tied), TemporaryDirectory() as directory:
                root = Path(directory)
                config = Qwen3VLConfig(
                    text_config={"vocab_size": 64, "hidden_size": 32, "intermediate_size": 64,
                                 "num_hidden_layers": 1, "num_attention_heads": 4, "num_key_value_heads": 2,
                                 "head_dim": 8, "tie_word_embeddings": tied,
                                 "bos_token_id": 1, "eos_token_id": 2, "pad_token_id": 0,
                                 "rope_scaling": {"rope_type": "default", "mrope_section": [2, 1, 1]}},
                    vision_config={"depth": 1, "hidden_size": 16, "intermediate_size": 32,
                                   "out_hidden_size": 32, "num_heads": 2, "patch_size": 2,
                                   "deepstack_visual_indexes": []}, tie_word_embeddings=tied)
                model = Qwen3VLForConditionalGeneration(config).to(torch.bfloat16)
                model.save_pretrained(root, max_shard_size=20000)
                lock = {"model": {"revision": root.name}, "snapshot_files": [
                    {"path": p.name, "size_bytes": p.stat().st_size, "hash_algorithm": "sha256",
                     "expected_hash": sha256(p.read_bytes()).hexdigest()} for p in root.iterdir()]}
                expected = Qwen3VLForConditionalGeneration.from_pretrained(root, dtype=torch.float16,
                    device_map={"": "cpu"}, attn_implementation="sdpa", local_files_only=True)
                readers = []
                @contextmanager
                def load():
                    with ct1_direct.VerifiedCheckpoint(root, root, deadline=time.monotonic()+30) as reader:
                        readers.append(reader)
                        with reader.install():
                            yield reader
                with (patch.object(qwen, "reference", return_value=lock),
                      patch.object(qwen, "native_setup", return_value=(None, None, None)),
                      patch.object(qwen, "loaded_state"), patch.object(qwen, "DEVICE_MAP", {"": "cpu"})):
                    actual = ct1_native.Backend(root, notebook.ROOT, before_load=lambda: None, verified_load=load).model
                    for key, value in actual.state_dict().items():
                        self.assertTrue(torch.equal(value, expected.state_dict()[key]), key)
                    self.assertEqual(actual.hf_device_map, expected.hf_device_map)
                    self.assertEqual(actual.generation_config.to_dict(), expected.generation_config.to_dict())
                    self.assertEqual(actual.get_input_embeddings().weight is actual.get_output_embeddings().weight, tied)
                    for key, value in actual.named_buffers():
                        self.assertTrue(torch.equal(value, dict(expected.named_buffers())[key]), key)
                    def failure(*_, **__):
                        with modeling_utils.safe_open(next(root.glob("*.safetensors")), framework="pt"):
                            raise RuntimeError("synthetic HF load failure")
                    with patch.object(Qwen3VLForConditionalGeneration, "from_pretrained", side_effect=failure):
                        with self.assertRaisesRegex(RuntimeError, "synthetic HF"):
                            ct1_native.Backend(root, notebook.ROOT, before_load=lambda: None, verified_load=load)
                self.assertIs(modeling_utils.safe_open, safetensors.safe_open)
                for reader in readers:
                    self.assertFalse(reader._live)
                    self.assertFalse(reader._handles)
                    self.assertTrue(reader._buffer.closed)
                    for shard in reader._shards.values():
                        with self.assertRaises(OSError):
                            os.fstat(shard.fd)

    def test_actual_accelerate_cpu_offload_hooks_and_int_cuda_check(self):
        import torch
        import accelerate
        from accelerate import dispatch_model
        from accelerate.hooks import AlignDevicesHook
        self.assertEqual(accelerate.__version__, "1.11.0")
        model = torch.nn.Sequential(torch.nn.Linear(2, 2), torch.nn.Linear(2, 2))
        model = dispatch_model(model, {"0": "cpu", "1": "cpu"}, force_hooks=True)
        self.assertEqual(model._hf_hook.execution_device, "cpu")
        self.assertTrue(model._hf_hook.io_same_device)
        # Actual pinned hook stores int(1) verbatim; CPU assertion fixture
        # needs no CUDA allocation and must not route a model forward.
        root_hook = AlignDevicesHook(execution_device=1, io_same_device=True)
        embed_hook = AlignDevicesHook(execution_device=1, offload=True)
        backend = ct1_native.Backend.__new__(ct1_native.Backend)
        backend.direct_route = True
        backend.torch = torch
        backend.model = SimpleNamespace(_hf_hook=root_hook, device=torch.device("cuda:1"),
                                       get_input_embeddings=lambda: SimpleNamespace(_hf_hook=embed_hook))
        self.assertEqual(backend.input_device(), torch.device("cuda:1"))
        backend.model.device = torch.device("meta")
        with self.assertRaisesRegex(ValueError, "DEVICE_EXECUTION_PARITY"):
            backend.input_device()


if __name__ == "__main__":
    unittest.main()
