"""Synthetic recovery authority/process boundaries; never real permission or native results."""
from copy import deepcopy
import json,subprocess,sys,tempfile,time
from pathlib import Path
import unittest
from unittest.mock import patch
from safeshift.data.saved_reports import json_bytes,sha256
from safeshift.fulltrain import ct1_qualification_release as qual,ct1_qualification_recovery as recovery,ct1_development_live as live
from tests.test_ct1_qualification_release import synthetic_authority
from tests.test_ct1_successor import ROOT,SOURCE

def fixture():
    profile,plan,raw=synthetic_authority();value=json.loads(raw)
    rows=[]
    for v,status,calls,trace in ((2,'CANCEL_ACKNOWLEDGED','UNKNOWN','UNKNOWN_NO_REFUND'),(3,'ERROR',0,'PRE_LOAD_DISCOVERY_FAILURE_TRACE')):
        ev=dict(status='PRESERVED_TERMINAL_PROVIDER_EVIDENCE',reference='SYNTHETIC_CPU_NOT_EXTERNAL_EVIDENCE',receipt_sha256=str(v)*64)
        rows.append(dict(provider_ref=recovery.REF,kernel_id=149294497,version=v,status=status,prior_attempt_id=recovery.OLD_ATTEMPT,
            source_commit='72b95ef51f4cdb51a8fbb1e73806d36c84deb76c',release_sha256='fd8dce2e57f0d006e396d32230ac4edfd3c810d22ef320d64fce3effe5f164e8',
            model_calls=calls,model_call_evidence=trace,reserved_jobs=1,reserved_seconds=5400,summary=deepcopy(ev),metadata=deepcopy(ev),log=deepcopy(ev)))
    profile.update(qualification_release_kind=recovery.KIND,qualification_recovery_history_sha256=sha256(json_bytes(rows)),qualification_dataset_sources=recovery.INPUTS)
    value.update(schema=recovery.SCHEMA,attempt_id='ct1-qualification-abcdef012345',prior_attempts=rows)
    value['scope'].update(history_sha256=profile['qualification_recovery_history_sha256'],provider_budget=recovery.budget())
    value['evidence']['operator_history']['status']='RECONCILED_V2_V3_TERMINAL_TWO_JOBS_CHARGED_NO_REFUND'
    value['evidence']['owner_run_authority']['status']='ONE_DIAGNOSED_RECOVERY_JOB_THREE_ADF_CALLS'
    raw=json_bytes(value);profile['qualification_release_sha256']=sha256(raw)
    return profile,plan,raw

class Recovery(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=ROOT/'data/processed/tmp');self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
    def test_valid_recovery_and_first_release_nonregression(self):
        p,plan,raw=fixture();value,slots=qual.authority(p,plan,raw)
        self.assertEqual(len(slots),240);self.assertEqual(value['scope']['provider_budget']['total_reserved_jobs'],3)
        self.assertEqual(value['prior_attempts'][0]['model_calls'],'UNKNOWN')
        qual.authority(*synthetic_authority())
        with self.assertRaises(PermissionError):qual.authority({**p,'qualification_release_kind':'UNKNOWN'},plan,raw)
    def denied(self,mutate):
        p,plan,raw=fixture();v=json.loads(raw);mutate(v);raw=json_bytes(v)
        with self.assertRaises((PermissionError,ValueError)):qual.authority({**p,'qualification_release_sha256':sha256(raw)},plan,raw)
    def test_history_reset_active_unknown_third_attempt_and_forged_hash_denied(self):
        changes=[lambda v:v.update(prior_attempts=[]),lambda v:v['prior_attempts'].append(deepcopy(v['prior_attempts'][1])),
                 lambda v:v.update(attempt_id=recovery.OLD_ATTEMPT),lambda v:v['prior_attempts'][0].update(status='RUNNING'),
                 lambda v:v['prior_attempts'][0].update(model_calls=0),lambda v:v['prior_attempts'][0].update(reserved_jobs=0),
                 lambda v:v['prior_attempts'][0]['metadata'].update(receipt_sha256='f'*64),
                 lambda v:v['prior_attempts'][1].pop('log'),
                 lambda v:v['evidence']['operator_history'].update(status='LOCAL_NEW_RELEASE_NO_PRIOR_CONSUMED_PROVIDER_UNQUERIED')]
        for change in changes:
            with self.subTest(change=changes.index(change)):self.denied(change)
    def test_scope_caps_canonical_types_and_source_plan_mismatch_denied(self):
        for field,value in [('jobs',True),('max_calls',4),('job_seconds',5400.0),('no_retry',1),('total_campaign_jobs',5),('plan_sha256','f'*64),('source_commit','e'*40)]:
            with self.subTest(field=field):self.denied(lambda v:v['scope'].update({field:value}))
        for field,value in [('prior_provider_jobs',0),('total_reserved_jobs',4),('prior_reserved_seconds',0),('new_provider_jobs',2)]:
            with self.subTest(field=field):self.denied(lambda v:v['scope']['provider_budget'].update({field:value}))
        p,plan,raw=fixture()
        with self.assertRaises((ValueError,PermissionError)):qual.authority({**p,'plan_sha256':'e'*64},plan,raw)
    def files(self):
        p,plan,raw=fixture();p['asset_binding']={'plan_sha256':p['plan_sha256']}
        for name,data in [('profile.json',json_bytes(p)),('plan.json',plan),('qualification-plan.json',plan),(recovery.MARKER,raw),(recovery.HISTORY,json_bytes(json.loads(raw)['prior_attempts']))]:
            (self.root/name).write_bytes(data)
        return p,plan,raw
    def test_public_phase_admits_once_and_denies_replay_and_third_local_reservation(self):
        from safeshift.fulltrain.ct1_run import publish_slot
        p,plan,raw=self.files();journal=self.root/'journal';live.initialize(journal,p,plan)
        attempt=json.loads(raw)['attempt_id'];operation=self.root/'operations'/attempt;operation.mkdir(parents=True)
        live.control.reserve_job(journal,attempt_id=attempt,mode='qualification',binding_sha256=sha256(json_bytes(live.binding(p))),cell_started=time.monotonic(),now=time.monotonic())
        cfg=dict(attempt_id=attempt,mode='qualification',operation=str(operation),repo=str(self.root),images=str(self.root/'images'),journal=str(journal))
        (self.root/'config.json').write_bytes(json_bytes(cfg))
        args=['--mode','setup','--profile',str(self.root/'profile.json'),'--config',str(self.root/'config.json'),'--deadline',str(time.monotonic()+50)]
        with patch('safeshift.evaluation.ct1_development_release.unique_marker',side_effect=lambda base,name:self.root/name),patch.object(live,'_phase') as phase:
            qual.main(args);phase.assert_called_once()
            with self.assertRaisesRegex(ValueError,'ALREADY_PUBLISHED'):qual.main(args)
            history_path=self.root/recovery.HISTORY;history_raw=history_path.read_bytes();history_path.unlink()
            with self.assertRaises(FileNotFoundError):qual.main(args)
            history_path.write_bytes(history_raw)
            (journal/'admissions/002').mkdir()
            with self.assertRaisesRegex(PermissionError,'JOB_RESERVATION'):qual.main(args)
    def test_public_discovery_failure_custody_no_admission_or_refund_claim(self):
        p,_,_=self.files()
        with patch('safeshift.evaluation.ct1_development_release.unique_marker',side_effect=lambda base,name:self.root/name),patch.object(live,'_discover_config',side_effect=ValueError('SYNTHETIC_INPUT_MISSING')),patch.object(qual,'DISCOVERY_EVIDENCE_ROOT',self.root),patch.object(live,'_supervise') as supervise:
            with self.assertRaisesRegex(ValueError,'SYNTHETIC_INPUT_MISSING'):qual.main(['--mode','qualification','--profile',str(self.root/'profile.json'),'--cell-started',str(time.monotonic())])
            supervise.assert_not_called()
        value=json.loads(next(self.root.glob('qualification-discovery-failure-*.json')).read_bytes())
        self.assertEqual(value['model_calls'],0);self.assertFalse(value['provider_job_refund']);self.assertIn('UNVERIFIED',value['journal_admission'])
        before=next(self.root.glob('qualification-discovery-failure-*.json')).read_bytes()
        with patch.object(qual,'DISCOVERY_EVIDENCE_ROOT',self.root),self.assertRaises(ValueError):
            qual.discovery_failure(ValueError('other'),json.loads((self.root/recovery.MARKER).read_bytes())['attempt_id'],p)
        self.assertEqual(next(self.root.glob('qualification-discovery-failure-*.json')).read_bytes(),before)
    def test_recovery_builder_active_and_blocked_with_unchanged_launch(self):
        from scripts import build_ct1_qualification_release as builder
        p,plan,raw=fixture();payload=b'# SYNTHETIC ONLY\n';p['source_sha256']={'synthetic.py':sha256(payload)}
        asset=dict(schema='ct1-development-release-v2',source_commit=SOURCE,plan_sha256=sha256(plan),envelope_sha256=p['envelope_sha256'])
        history=json_bytes(json.loads(raw)['prior_attempts'])
        with patch.object(builder,'profile_for',side_effect=lambda *a:deepcopy(p)),patch.object(builder,'git',return_value=payload):
            active=builder.build(SOURCE,asset,plan,self.root/'active',raw,history)
            blocked=builder.build(SOURCE,asset,plan,self.root/'blocked',recovery_history_raw=history)
        a=json.loads(builder.render(active));b=json.loads(builder.render(blocked))
        self.assertIn('BOUND_QUALIFICATION_RECOVERY_RELEASE',''.join(a['cells'][0]['source']))
        self.assertNotIn('planned after',''.join(a['cells'][0]['source']))
        self.assertIn('BLOCKED',''.join(b['cells'][0]['source']));self.assertFalse((self.root/'blocked/source'/recovery.MARKER).exists())
        self.assertEqual(a['cells'][3],b['cells'][3]);self.assertEqual((self.root/'active/source'/recovery.HISTORY).read_bytes(),history)
    def test_public_parent_composes_actual_supervisor_phases_without_native_predictions(self):
        code="""import sys,time,json,os
from pathlib import Path
from contextlib import nullcontext
from unittest.mock import patch
sys.path.insert(0,sys.argv[1])
from tests.test_ct1_qualification_recovery import fixture
from tests.test_ct1_development_live import closed
from safeshift.fulltrain import ct1_qualification_release as q,ct1_qualification_recovery as r,ct1_development_live as live,supervision
from safeshift.fulltrain.ct1_run import publish_slot
from safeshift.data.saved_reports import json_bytes
base=Path(sys.argv[2]);p,plan,raw=fixture();p['asset_binding']={'plan_sha256':p['plan_sha256']}
for name,data in [('profile.json',json_bytes(p)),('plan.json',plan),('qualification-plan.json',plan),(r.MARKER,raw),(r.HISTORY,json_bytes(json.loads(raw)['prior_attempts']))]:(base/name).write_bytes(data)
journal=base/'journal';live.initialize(journal,p,plan)
cfg=dict(mode='qualification',journal=str(journal),repo=sys.argv[1],scratch=str(base/'scratch'),profile=str(base/'profile.json'),attempt_id=json.loads(raw)['attempt_id'])
seen=[]
def run(command,**kw):
 phase=command[command.index('--mode')+1];seen.append(phase);assert command[3].endswith('run_ct1_qualification.py')
 receipt=closed();publish_slot(kw['receipt'],receipt);return {key:receipt[key] for key in ('status','returncode')}
with patch('safeshift.evaluation.ct1_development_release.unique_marker',side_effect=lambda base_,name:base/name),patch.object(live,'_discover_config',return_value=cfg),patch.object(supervision,'run',side_effect=run),patch.object(supervision,'parent_deadline',side_effect=lambda *a:nullcontext()),patch.object(os,'set_blocking',create=True):q.main(['--mode','qualification','--profile',str(base/'profile.json'),'--cell-started',str(time.monotonic())])
assert seen==['setup','probe','worker']
value=json.loads((base/'qualification-status.json').read_bytes());assert value['provider_budget']['total_reserved_jobs']==3 and value['development']=='NOT_GRANTED'
print('SYNTHETIC_RECOVERY_PHASE_COMPOSITION_NO_NATIVE_RESULTS')
"""
        r=subprocess.run([sys.executable,'-I','-B','-c',code,str(ROOT),str(self.root)],capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr);self.assertIn('SYNTHETIC_RECOVERY_PHASE_COMPOSITION',r.stdout)

if __name__=='__main__':unittest.main()
