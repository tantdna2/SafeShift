"""R2 audit counterexamples using CPU fixtures and isolated source imports only."""
from contextlib import nullcontext
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from safeshift.data.saved_reports import json_bytes,sha256
from safeshift.fulltrain import ct1_development_live as live
from safeshift.fulltrain import ct1_development_budget as budget
from safeshift.fulltrain import ct1_development_custody as custody
from safeshift.fulltrain.ct1_development_controller import _capture_slot
from safeshift.fulltrain.ct1_run import publish_slot
from tests.test_ct1_successor import panel_fixture,SOURCE,ROOT
from tests.test_ct1_development_live import closed


class Revision(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=ROOT/'data/processed/tmp');self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)

    def journal(self,mode='development'):
        plan,_=panel_fixture();profile=dict(source_commit=SOURCE,plan_sha256=sha256(plan),
            implementation_sha256='c'*64,envelope_sha256='d'*64)
        root=self.base/'journal';live.initialize(root,profile,plan)
        def launch(phase,cutoff,ready,op):
            receipt=closed();publish_slot(op/(phase+'-supervisor.json'),receipt);return receipt
        live._orchestrate(root,profile,attempt_id='synthetic-first',mode=mode,cell_started=time.monotonic(),launch=launch)
        return root,profile

    def test_actual_isolated_namespace_import_and_unsealed_rejection(self):
        repo=self.base/'capsule';repo.mkdir();files={}
        # Exact current source bytes, no images/runtime/model. Namespace scripts
        # has no __init__, matching the real source capsule.
        for folder in ('safeshift','scripts','configs'):
            for p in (ROOT/folder).rglob('*'):
                if p.is_file() and p.suffix in ('.py','.json','.txt'):
                    name=p.relative_to(ROOT).as_posix();dest=repo/name;dest.parent.mkdir(parents=True,exist_ok=True)
                    raw=p.read_bytes();dest.write_bytes(raw);files[name]=sha256(raw)
        profile=repo/'profile.json';profile.write_bytes(json_bytes({'source_sha256':files}))
        (repo/'scripts/unsealed.py').write_text('raise AssertionError("must not import")')
        code="""import importlib.util,importlib,sys
s=importlib.util.spec_from_file_location('bootstrap',sys.argv[1]);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
m.sealed_imports(sys.argv[2])
for name in ('scripts.run_ct1_native_pilot','safeshift.fulltrain.ct1_smoke','safeshift.fulltrain.ct1_development_live'):
    importlib.import_module(name)
assert 'torch' not in sys.modules and 'transformers' not in sys.modules
for name in ('scripts.unsealed','scripts.no_such_namespace.child'):
    try:importlib.import_module(name)
    except ImportError as e:assert 'DEVELOPMENT_UNSEALED_IMPORT' in str(e)
    else:raise AssertionError(name)
print('SEALED_IMPORT_CHAIN_PASS_ZERO_MODEL_IMPORTS')
"""
        result=subprocess.run([sys.executable,'-I','-B','-c',code,str(repo/'scripts/run_ct1_development.py'),str(profile)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('SEALED_IMPORT_CHAIN_PASS',result.stdout)

    def test_checkpoint_actual_layout_and_reject_forgery_missing_duplicate(self):
        from safeshift.fulltrain import qwen
        mount=self.base/'checkpoint';mount.mkdir();revision='a'*40;snapshot=mount/revision;snapshot.mkdir()
        files=[]
        for name in ('config.json','model-00001-of-00001.safetensors'):
            raw=b'{}';(snapshot/name).write_bytes(raw)
            files.append(dict(path=name,size_bytes=2,sha256=sha256(raw),expected_hash=sha256(raw)))
        pin=dict(model=dict(id='SYNTHETIC',revision=revision),snapshot_files=files)
        receipt=dict(deserialized_weights=False,weight_bytes_verified=True,model=pin['model'],files={r['path']:r['sha256'] for r in files})
        marker=mount/'checkpoint-receipt.json';marker.write_bytes(json_bytes(receipt))
        # Metadata verifier is exercised separately through actual layout; tiny
        # synthetic weight index is irrelevant to weights=False.
        with patch.object(qwen,'reference',return_value=pin),patch.object(qwen,'verify_snapshot',return_value={}) as verify:
            self.assertEqual(live.checkpoint_input(self.base,ROOT),snapshot)
            self.assertFalse(verify.call_args.kwargs['weights'])
            marker.write_bytes(json_bytes({**receipt,'weight_bytes_verified':False}))
            with self.assertRaises(ValueError):live.checkpoint_input(self.base,ROOT)
            marker.write_bytes(json_bytes(receipt));snapshot.rename(mount/('b'*40))
            with self.assertRaisesRegex(ValueError,'DIRECTORY'):live.checkpoint_input(self.base,ROOT)
            (mount/('b'*40)).rename(snapshot)
            (self.base/'checkpoint-receipt.json').write_bytes(json_bytes(receipt))
            with self.assertRaisesRegex(ValueError,'DUPLICATE'):live.checkpoint_input(self.base,ROOT)

    def test_discovery_uses_owned_scratch_outside_output(self):
        from safeshift.evaluation.ct1_development_release import IMAGE_MARKER
        from safeshift import ct1_prebuilt
        data=self.base/'input';data.mkdir();(data/IMAGE_MARKER).write_text('{}')
        software=data/'software';software.mkdir();(software/'fresh_qwen_software.json').write_text('{}')
        runtime=data/'runtime';runtime.mkdir();(runtime/'ct1_cpu_runtime.json').write_text('{}')
        (runtime/ct1_prebuilt.TRANSPORT).write_bytes(b'synthetic')
        (data/'plan.json').write_text('{}');working=self.base/'output';working.mkdir();scratch=self.base/'tmp';scratch.mkdir()
        from safeshift.evaluation import ct1_development_release as release
        def marker(base,name,**kw):
            return {IMAGE_MARKER:data/IMAGE_MARKER,'fresh_qwen_software.json':software/name,'ct1_cpu_runtime.json':runtime/name}[name]
        with patch.object(release,'input_preflight'),patch.object(release,'unique_marker',side_effect=marker),\
             patch.object(live,'checked',return_value=json_bytes({'runtime_lock':{}})),\
             patch.object(ct1_prebuilt,'read_input'),patch.object(live,'checkpoint_input',return_value=self.base/'checkpoint'),\
             patch.object(live,'initialize'):
            cfg=live._discover_config({},ROOT/'profile.json','qualification',input_root=data,working=working,scratch_root=scratch)
        path=Path(cfg['scratch']);self.assertTrue(path.is_dir());self.assertFalse(any(path.iterdir()))
        self.assertTrue(path.is_relative_to(scratch));self.assertFalse(path.is_relative_to(working))
        self.assertEqual(cfg['scratch_identity'],[path.stat().st_dev,path.stat().st_ino])

    def test_telemetry_adf_raw_first_optional_failure_and_invalid_root(self):
        from safeshift.fulltrain.ct1_native import Backend
        from safeshift.fulltrain.ct1_successor_native import _compose_instance
        from safeshift.evaluation.ct1_successor_contract import checked_contract
        plan,_=panel_fixture();slots=live.admit(plan,plan_sha256=sha256(plan),source_commit=SOURCE)[:3]
        images=self.base/'images';images.mkdir();(images/'s0.png').write_bytes(b'SYNTHETIC-NO-IMAGE-0')
        calls=self.base/'journal/calls';requests=self.base/'operations/requests'
        backend=Backend.__new__(Backend);backend.processor=object();backend.cleanup_error=None
        _compose_instance(backend,checked_contract())
        def generate(payload,arm,begin,tokens):
            begin({'synthetic':arm});tokens(dict(input_ids=[1],returned_ids=[[1,2]],seconds=.001))
            return dict(raw_text='{}',new_tokens=1,eos=True,at_cap=False)
        current=[None]
        def memory():
            self.assertTrue((calls/f'{current[0]:03}'/'raw.json').exists())
            return {'vram_telemetry':{'schema':'ct1-vram-phases-v1','synthetic':True}}
        with patch.object(backend,'generate',side_effect=generate),patch.object(backend,'finish_call'),patch.object(backend,'record_memory',side_effect=memory):
            for s in slots:
                current[0]=s.ordinal
                _capture_slot(backend,calls,s,'synthetic',image_dir=images,worker_deadline=time.monotonic()+700,expected_input={},request_root=requests)
                self.assertTrue((requests/f'{s.ordinal:03}'/'memory.json').exists())
                self.assertFalse((calls/f'{s.ordinal:03}'/'memory.json').exists())
        with self.assertRaisesRegex(ValueError,'OUTSIDE_JOURNAL'):
            _capture_slot(backend,calls,slots[0],'synthetic',image_dir=images,worker_deadline=time.monotonic()+700,expected_input={},request_root=calls/'requests')
        other=self.base/'journal2/calls';op=self.base/'operations2/requests'
        with patch.object(backend,'generate',side_effect=generate),patch.object(backend,'finish_call'),\
             patch.object(backend,'record_memory',side_effect=RuntimeError('SYNTHETIC_TELEMETRY_ERROR')):
            self.assertTrue(_capture_slot(backend,other,slots[0],'synthetic',image_dir=images,
                worker_deadline=time.monotonic()+700,expected_input={},request_root=op))
        self.assertTrue((other/'001/raw.json').exists());self.assertFalse((other/'001/failure.json').exists())
        self.assertTrue((op/'001/telemetry-error.json').exists())

    def test_atomic_replay_failure_has_no_destination_and_qualification_allowlist(self):
        root,profile=self.journal();archive=self.base/'journal.zip';digest=custody.export_journal(root,profile,archive)
        from zipfile import ZipFile
        with ZipFile(archive) as z:members={n:z.read(n) for n in z.namelist()}
        marker=json.loads(members['transport.json']);marker['ledger_sha256']='f'*64
        members['transport.json']=json_bytes(marker)
        bad=self.base/'bad.zip'
        with ZipFile(bad,'w') as z:
            for n,b in members.items():z.writestr(n,b)
        seal=sha256(bad.read_bytes());col=json_bytes(dict(schema='ct1-development-collection-v2',archive_sha256=seal,
            profile_sha256=sha256(json_bytes(profile)),terminal_status='COMPLETE',old_session_stopped=True))
        dest=self.base/'destination'
        with self.assertRaisesRegex(ValueError,'REPLAY_MISMATCH'):custody.restore_journal(bad,seal,dest,profile,col,sha256(col))
        self.assertFalse(dest.exists());self.assertFalse(list(self.base.glob('ct1-restore-*')))
        staging=self.base/'publish-source';staging.mkdir();dest.mkdir()
        with self.assertRaises(FileExistsError):custody.publish_directory(staging,dest)
        self.assertTrue(staging.exists())
        for name in ('arbitrary-extra.json','memory.json','setup-supervisor.json'):
            self.assertFalse(custody.allowed('qualification/synthetic/001/'+name))

    def test_qualification_partial_large_raw_bound_identity_and_membership(self):
        from dataclasses import asdict
        root,profile=self.journal('qualification');slot=live.journal_state(root,profile)[0]
        sample=root/'qualification/synthetic-first/001';sample.mkdir(parents=True)
        publish_slot(sample/'intent.json',dict(identity=asdict(slot),attempt_id='synthetic-first',detail={}))
        tokens=json_bytes(dict(input_ids=[1],returned_ids=[[1,2]],seconds=.001));(sample/'tokens.json').write_bytes(tokens)
        text='x'*70000
        publish_slot(sample/'raw.json',dict(raw_text=text,raw_sha256=sha256(text.encode()),tokens_sha256=sha256(tokens),
            cost=dict(text_tokens=None,visual_tokens=None,output_tokens=1,generate_ms=1,eos=True,at_cap=False)))
        self.assertEqual(live.measured_jobs(root,profile)[0]['qualification']['measured_calls'],1)
        archive=self.base/'q.zip';digest=custody.export_journal(root,profile,archive)
        col=json_bytes(dict(schema='ct1-development-collection-v2',archive_sha256=digest,profile_sha256=sha256(json_bytes(profile)),terminal_status='ERROR',old_session_stopped=True))
        restored=custody.restore_journal(archive,digest,self.base/'restored-q',profile,col,sha256(col))
        self.assertEqual((restored/'qualification/synthetic-first/001/raw.json').read_bytes(),(sample/'raw.json').read_bytes())
        extra=sample/'arbitrary-extra.json';extra.write_text('{}')
        with self.assertRaisesRegex(ValueError,'RECORD_MEMBERSHIP'):live.measured_jobs(root,profile)
        extra.unlink()
        intent=json.loads((sample/'intent.json').read_bytes());intent['attempt_id']='wrong-attempt';(sample/'intent.json').write_bytes(json_bytes(intent))
        with self.assertRaisesRegex(ValueError,'IDENTITY'):live.measured_jobs(root,profile)

    def test_budget_audit_counterexample_and_bound_provisional_not_authority(self):
        assumptions=dict(generation_factor=1,setup_seconds=600,probe_seconds=240,load_seconds=900,export_seconds=125,tail_reserve_seconds=600)
        jobs=[dict(attempt_id='q',phase='qualification',wall_ms=5000000,
            qualification=dict(consumed_calls=3,measured_calls=3,measured_generate_ms=4998000))]
        def evaluate(metrics,assumptions=assumptions):
            return budget.assess(jobs,metrics,assumptions,collection_sha256='a'*64,profile_sha256='b'*64)
        metrics=dict(A=1666000,D=1666000,F=1666000);assessment=evaluate(metrics)
        self.assertEqual(assessment['forecast_generation_seconds'],399840)
        self.assertEqual(assessment['status'],'INSUFFICIENT')
        with self.assertRaisesRegex(ValueError,'INSUFFICIENT'):
            budget.admit_budget(dict(assumptions=assumptions,assessment=assessment),jobs,metrics,collection_sha256='a'*64,profile_sha256='b'*64)
        self.assertEqual(evaluate({})['status'],'UNVERIFIED')
        self.assertEqual(evaluate(metrics,{**assumptions,'generation_factor':.1})['status'],'UNVERIFIED')
        jobs[0]['qualification']['measured_generate_ms']=3000;metrics=dict(A=1000,D=1000,F=1000)
        assessment=evaluate(metrics);self.assertEqual(assessment['status'],'PROVISIONAL_FORECAST_WITHIN_CAP')
        with self.assertRaisesRegex(PermissionError,'RESOURCE_ADMISSION_NOT_GRANTED'):
            budget.admit_budget(dict(assumptions=assumptions,assessment=assessment),jobs,metrics,collection_sha256='a'*64,profile_sha256='b'*64)
        with self.assertRaisesRegex(ValueError,'BINDING'):
            budget.admit_budget(dict(assumptions=assumptions,assessment=assessment),jobs,metrics,collection_sha256='c'*64,profile_sha256='b'*64)


if __name__=='__main__':unittest.main()
