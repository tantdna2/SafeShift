"""Explicit synthetic authority/CPU process fixtures; never external evidence."""
from copy import deepcopy
from contextlib import nullcontext
import json
from pathlib import Path
import subprocess,sys,tempfile,time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from safeshift.data.saved_reports import json_bytes,sha256
from safeshift.fulltrain import ct1_qualification_release as qual,ct1_development_live as live
from safeshift.fulltrain.ct1_run import publish_slot
from tests.test_ct1_successor import panel_fixture,SOURCE,ROOT


def synthetic_authority():
    plan,_=panel_fixture();profile=dict(source_commit=SOURCE,plan_sha256=sha256(plan),implementation_sha256='c'*64,envelope_sha256='d'*64,
                                      asset_binding={'plan_sha256':sha256(plan)})
    first=live.admit(plan,plan_sha256=sha256(plan),source_commit=SOURCE)[0]
    scope=dict(source_commit=SOURCE,plan_sha256=sha256(plan),implementation_sha256='c'*64,envelope_sha256='d'*64,
        image_sha256=first.image_sha256,case_id=first.case_id,arms=['A','D','F'],jobs=1,max_calls=3,job_seconds=5400,total_campaign_jobs=4,mode='qualification',no_retry=True,
        platform='PRIVATE_KAGGLE_OWNER_UI',asset_plan_sha256=sha256(plan),uploaded_asset_images=80)
    evidence={k:dict(status=v,reference='SYNTHETIC_CPU_FIXTURE_NOT_EXTERNAL_EVIDENCE',receipt_sha256='e'*64)
              for k,v in dict(rights='OWNER_SCOPE_GRANTED_NO_CONCRETE_EXTERNAL_PROHIBITION_ESTABLISHED',exact_source_audit='PASS',
                  owner_run_authority='ONE_JOB_THREE_ADF_CALLS',operator_history='LOCAL_NEW_RELEASE_NO_PRIOR_CONSUMED_PROVIDER_UNQUERIED').items()}
    receipt=json_bytes(dict(schema='ct1-qualification-release-v1',attempt_id='ct1-qualification-0123456789ab',scope=scope,evidence=evidence,prior_attempts=[]))
    profile['qualification_release_sha256']=sha256(receipt)
    profile['qualification_scope']='ONE_JOB_FIRST_IMAGE_THREE_ADF_ONLY'
    return profile,plan,receipt


class Qualification(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=ROOT/'data/processed/tmp');self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)

    def test_synthetic_scope_and_denied_receipts(self):
        profile,plan,raw=synthetic_authority();value,slots=qual.authority(profile,plan,raw)
        self.assertEqual(len(slots),240);self.assertEqual(value['scope']['max_calls'],3)
        self.assertEqual(live.binding(profile)['native'],'QUALIFICATION_ONLY_RELEASE_PINNED')
        for key,bad in [('max_calls',4),('jobs',2),('mode','development'),('image_sha256','f'*64),('job_seconds',5401)]:
            altered=json.loads(raw);altered['scope'][key]=bad;new=json_bytes(altered)
            with self.assertRaises(PermissionError):qual.authority({**profile,'qualification_release_sha256':sha256(new)},plan,new)
        for name in value['evidence']:
            altered=json.loads(raw);altered['evidence'][name]['status']='UNKNOWN';new=json_bytes(altered)
            with self.assertRaises(PermissionError):qual.authority({**profile,'qualification_release_sha256':sha256(new)},plan,new)
        altered=json.loads(raw);altered['prior_attempts']=['UNKNOWN'];new=json_bytes(altered)
        with self.assertRaises(PermissionError):qual.authority({**profile,'qualification_release_sha256':sha256(new)},plan,new)
        with self.assertRaises(PermissionError):qual.authority({**profile,'qualification_release_sha256':None},plan,raw)

    def test_public_cli_blocks_before_input_config_and_has_no_development_mode(self):
        p=self.root/'profile.json';p.write_bytes(json_bytes({'qualification_release_sha256':None}))
        code="""import sys
sys.path.insert(0,sys.argv[1])
from safeshift.fulltrain.ct1_qualification_release import main
main(['--mode','qualification','--profile',sys.argv[2],'--cell-started','0'])
"""
        r=subprocess.run([sys.executable,'-I','-B','-c',code,str(ROOT),str(p)],capture_output=True,text=True)
        self.assertNotEqual(r.returncode,0);self.assertIn('NO_VERIFIED_RELEASE_PIN',r.stderr)
        for mode in ('development','continuation','retry'):
            with self.assertRaises(SystemExit):qual.main(['--mode',mode,'--profile',str(p)])

    def test_filesystem_checks_existing_target_and_publication(self):
        work=self.root/'work';scratch=self.root/'scratch';op=self.root/'operation'
        for p in (work,scratch,op):p.mkdir()
        qual.filesystem_preflight(work,scratch,op)
        proof=json.loads((op/'qualification-filesystem.json').read_bytes())
        self.assertEqual(len(proof['proofs']),2);self.assertEqual(proof['model_calls'],0)
        self.assertEqual(list(work.iterdir()),[]);self.assertEqual(list(scratch.iterdir()),[])
        from safeshift.fulltrain.ct1_development_custody import publish_directory
        with patch('safeshift.fulltrain.ct1_development_custody.publish_directory',side_effect=OSError(22,'SYNTHETIC_UNSUPPORTED')):
            with self.assertRaises(OSError):qual.filesystem_preflight(work,scratch,op)
        self.assertTrue((op/'qualification-filesystem-failure.json').exists());self.assertEqual(list(work.iterdir()),[])

    def test_worker_reuses_native_loader_and_captures_exactly_first_three(self):
        from safeshift.fulltrain import ct1_native,ct1_smoke,gpu_driver,supervision
        from scripts import run_ct1_native_pilot as common
        profile,plan,_=synthetic_authority();journal=self.root/'journal';slots=live.initialize(journal,profile,plan)
        env=json_bytes({'rows':[dict(case_id=s.case_id,arm=s.arm,total=100,grid=[[1,2,2]]) for s in slots]})
        profile['envelope_sha256']=sha256(env)
        # Recreate profile binding as a synthetic fixture before execution.
        (journal/'binding.json').write_bytes(json_bytes(live.binding(profile)))
        envelope=self.root/'envelope.json';envelope.write_bytes(env)
        op=self.root/'operations';op.mkdir();publish_slot(op/'qualification-filesystem.json',dict(proofs=[{'atomic_noreplace':'PASS'}]*2,model_calls=0))
        cfg=dict(mode='qualification',journal=str(journal),repo=str(ROOT),operation=str(op),scratch=str(self.root/'scratch'),
            envelope=str(envelope),drivers=['580.178.04'],checkpoint='SYNTHETIC_NO_WEIGHTS',attempt_id='ct1-qualification-0123456789ab',images='SYNTHETIC_NO_IMAGES')
        def init(backend,*a,**k):backend.config=SimpleNamespace(to_dict=lambda:{});backend.cleanup_error=None
        with patch.object(common,'require_closed_phase'),patch.object(common,'admit_model_load'),\
             patch.object(gpu_driver,'bind'),patch.object(ct1_smoke,'validate_load'),\
             patch.object(supervision,'parent_deadline',side_effect=lambda *a:nullcontext()),\
             patch.object(ct1_native.Backend,'__init__',init),patch.object(ct1_native.Backend,'input_device'),\
             patch.object(ct1_native.Backend,'record_memory',return_value={'synthetic':True}),\
             patch.object(ct1_native.Backend,'generate',side_effect=AssertionError('NO_MODEL_CALL')),\
             patch.object(live.control,'_capture_slot',return_value=True) as capture,\
             patch.object(live.os,'write',return_value=1),patch.object(live.os,'close'):
            qual._phase('worker',cfg,profile,time.monotonic()+1200,99,time.monotonic()+900)
        self.assertEqual(capture.call_count,3)
        identities=[c.args[2] for c in capture.call_args_list]
        self.assertEqual({s.arm for s in identities},{'A','D','F'});self.assertEqual({s.case_id for s in identities},{slots[0].case_id})
        self.assertEqual([s.ordinal for s in identities],[1,2,3])

    def test_probe_fs_failure_prevents_native_probe(self):
        with patch.object(qual,'filesystem_preflight',side_effect=OSError('SYNTHETIC_FS_UNSUPPORTED')),patch.object(live,'_phase') as phase:
            with self.assertRaises(OSError):qual._phase('probe',dict(mode='qualification',journal=str(self.root/'j'),scratch=str(self.root/'s'),operation=str(self.root/'op')),{},123)
            phase.assert_not_called()

    def test_export_failure_keeps_journal_and_measured_partial_timing_before_outer_cap(self):
        from safeshift.fulltrain import supervision,ct1_development_custody
        from tests.test_ct1_development_live import closed
        profile,plan,_=synthetic_authority();journal=self.root/'journal';live.initialize(journal,profile,plan)
        cfg=dict(journal=str(journal),repo=str(ROOT),scratch=str(self.root/'scratch'),attempt_id='synthetic-export',mode='qualification',profile='SYNTHETIC')
        def run(command,**kw):
            receipt=closed();publish_slot(kw['receipt'],receipt)
            return {key:receipt[key] for key in ('status','returncode')}
        start=time.monotonic()
        with patch.object(supervision,'run',side_effect=run),patch.object(supervision,'parent_deadline',side_effect=lambda *a:nullcontext()),\
             patch.object(live.os,'set_blocking',create=True),patch.object(ct1_development_custody,'export_journal',side_effect=OSError('SYNTHETIC_EXPORT_FAILURE')):
            with self.assertRaises(OSError):live._supervise(cfg,profile,start,export_deadline=start+5385)
        receipt=json.loads((self.root/'synthetic-export-export-timing.json').read_bytes())
        self.assertEqual(receipt['status'],'PARTIAL_OR_FAILED');self.assertEqual(receipt['cutoff'],start+5385)
        self.assertGreaterEqual(receipt['export_ms'],0);self.assertTrue((journal/'admissions/001/closure.json').exists())

    def test_child_public_entry_single_reservation_no_repeat_or_path_swap(self):
        from safeshift.evaluation import ct1_development_release as release
        profile,plan,raw=synthetic_authority();profile['asset_binding']={'plan_sha256':profile['plan_sha256']}
        profile_path=self.root/'profile.json';profile_path.write_bytes(json_bytes(profile))
        (self.root/'qualification-plan.json').write_bytes(plan);(self.root/'plan.json').write_bytes(plan)
        (self.root/qual.RELEASE_MARKER).write_bytes(raw)
        journal=self.root/'journal';live.initialize(journal,profile,plan)
        attempt=json.loads(raw)['attempt_id'];op=self.root/'operations'/attempt;op.mkdir(parents=True)
        live.control.reserve_job(journal,attempt_id=attempt,mode='qualification',binding_sha256=sha256(json_bytes(live.binding(profile))),
            cell_started=time.monotonic(),now=time.monotonic())
        cfg=dict(attempt_id=attempt,mode='qualification',operation=str(op),repo=str(self.root),images=str(self.root/'images'),journal=str(journal))
        config=self.root/'config.json';config.write_bytes(json_bytes(cfg))
        args=['--mode','setup','--profile',str(profile_path),'--config',str(config),'--deadline',str(time.monotonic()+100)]
        with patch.object(release,'unique_marker',side_effect=lambda base,name:self.root/name),patch.object(qual,'_phase') as phase:
            qual.main(args);self.assertEqual(phase.call_count,1)
            with self.assertRaisesRegex(ValueError,'ALREADY_PUBLISHED'):qual.main(args)
            self.assertEqual(phase.call_count,1)
            config.write_bytes(json_bytes({**cfg,'operation':str(self.root/'different-op')}))
            with self.assertRaisesRegex(PermissionError,'PATH_BINDING'):qual.main(args)

    def test_notebook_single_job_no_development_and_empty_outputs(self):
        from scripts.build_ct1_qualification_release import render
        profile,_,_=synthetic_authority();profile['source_sha256']={};raw=render(profile)
        nb=json.loads(raw)
        for cell in nb['cells']:
            if cell['cell_type']=='code':
                self.assertEqual(cell['outputs'],[]);self.assertIsNone(cell['execution_count']);compile(''.join(cell['source']),'<qualification>','exec')
        self.assertEqual(raw.count(b"'--mode','qualification'"),1)
        self.assertNotIn(b"'--mode','development'",raw)

    def test_active_and_blocked_build_render_and_unchanged_execution_scope(self):
        from scripts import build_ct1_qualification_release as builder
        profile,plan,receipt=synthetic_authority()
        source_raw=b'# SYNTHETIC SOURCE ONLY\n'
        profile['source_sha256']={'synthetic.py':sha256(source_raw)}
        asset=dict(schema='ct1-development-release-v2',source_commit=SOURCE,plan_sha256=sha256(plan),envelope_sha256=profile['envelope_sha256'])
        with patch.object(builder,'profile_for',side_effect=lambda *a:deepcopy(profile)),patch.object(builder,'git',return_value=source_raw):
            active=builder.build(SOURCE,asset,plan,self.root/'active',release_raw=receipt)
            blocked=builder.build(SOURCE,asset,plan,self.root/'blocked')
        a=json.loads((self.root/'active/SafeShift_CT1_QualificationOnly.ipynb').read_bytes())
        b=json.loads((self.root/'blocked/SafeShift_CT1_QualificationOnly.ipynb').read_bytes())
        active_scope=''.join(a['cells'][0]['source']);blocked_scope=''.join(b['cells'][0]['source'])
        self.assertIn('BOUND_QUALIFICATION_ONLY_RELEASE',active_scope);self.assertIn(sha256(receipt)[:16],active_scope)
        for text in ('Owner runs once','Stop Session','One job≤5400s','exactly3 A/D/F','exact-source audit','VM gates are pending','No development/retry/continuation/TEST'):
            self.assertIn(text,active_scope)
        self.assertNotIn('BLOCKED',active_scope);self.assertNotIn('pin absent',active_scope)
        self.assertIn('BLOCKED',blocked_scope);self.assertIn('pin absent: do not run/upload',blocked_scope)
        self.assertEqual(active['plan_sha256'],blocked['plan_sha256'])
        self.assertEqual((self.root/'active/source/qualification-plan.json').read_bytes(),(self.root/'blocked/source/qualification-plan.json').read_bytes())
        for index in (2,3):self.assertEqual(a['cells'][index]['source'],b['cells'][index]['source'])
        self.assertEqual(json.loads(receipt)['scope']['max_calls'],3)

    def test_reconciled_rights_and_local_history_reject_old_overbroad_statuses(self):
        profile,plan,raw=synthetic_authority();value,_=qual.authority(profile,plan,raw)
        self.assertEqual(value['evidence']['rights']['status'],'OWNER_SCOPE_GRANTED_NO_CONCRETE_EXTERNAL_PROHIBITION_ESTABLISHED')
        self.assertEqual(value['evidence']['operator_history']['status'],'LOCAL_NEW_RELEASE_NO_PRIOR_CONSUMED_PROVIDER_UNQUERIED')
        for key,old in [('rights','CLEARED_FOR_PRIVATE_KAGGLE_QUALIFICATION'),('operator_history','NO_PRIOR_CONSUMED_OR_UNKNOWN')]:
            altered=json.loads(raw);altered['evidence'][key]['status']=old;new=json_bytes(altered)
            with self.assertRaisesRegex(PermissionError,'MISSING_EVIDENCE:'+key):
                qual.authority({**profile,'qualification_release_sha256':sha256(new)},plan,new)

    def test_public_main_in_subprocess_composes_supervisor_without_model_calls(self):
        code="""import sys,json,time,os
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,sys.argv[1])
from tests.test_ct1_qualification_release import synthetic_authority
from tests.test_ct1_development_live import closed
from safeshift.fulltrain import ct1_qualification_release as q,ct1_development_live as live,supervision
from safeshift.evaluation import ct1_development_release as release
from safeshift.data.saved_reports import json_bytes
from safeshift.fulltrain.ct1_run import publish_slot
base=Path(sys.argv[2]);profile,plan,raw=synthetic_authority();profile['asset_binding']={'plan_sha256':profile['plan_sha256']}
profile_path=base/'profile.json';profile_path.write_bytes(json_bytes(profile));(base/'plan.json').write_bytes(plan);(base/'qualification-plan.json').write_bytes(plan)
(base/q.RELEASE_MARKER).write_bytes(raw)
journal=base/'journal';live.initialize(journal,profile,plan)
cfg=dict(mode='qualification',journal=str(journal),repo=sys.argv[1],scratch=str(base/'scratch'),profile=str(profile_path),attempt_id=json.loads(raw)['attempt_id'])
seen=[]
def run(command,**kw):
    phase=command[command.index('--mode')+1];seen.append(phase)
    assert command[3].endswith('run_ct1_qualification.py')
    receipt=closed();publish_slot(kw['receipt'],receipt);return {key:receipt[key] for key in ('status','returncode')}
with patch.object(release,'unique_marker',side_effect=lambda base_,name:base/name),patch.object(live,'_discover_config',return_value=cfg),patch.object(supervision,'run',side_effect=run),patch.object(supervision,'parent_deadline',side_effect=lambda *a:__import__('contextlib').nullcontext()),patch.object(os,'set_blocking',create=True):
    q.main(['--mode','qualification','--profile',str(profile_path),'--cell-started',str(time.monotonic())])
assert seen==['setup','probe','worker']
status=json.loads((base/'qualification-status.json').read_bytes());assert status['complete'] is False
assert status['development']=='NOT_GRANTED'
print('SYNTHETIC_PUBLIC_COMPOSITION_PASS_NO_NATIVE_PREDICTIONS')
"""
        result=subprocess.run([sys.executable,'-I','-B','-c',code,str(ROOT),str(self.root)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('SYNTHETIC_PUBLIC_COMPOSITION_PASS',result.stdout)


if __name__=='__main__':unittest.main()
