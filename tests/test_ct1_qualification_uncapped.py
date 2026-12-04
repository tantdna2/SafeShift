"""Synthetic V3 authority/process fixtures: no external audit or model result."""
from copy import deepcopy
from contextlib import nullcontext
import json,os,subprocess,sys,tempfile,time
from pathlib import Path
import unittest
from unittest.mock import patch
from safeshift.data.saved_reports import json_bytes,sha256,strict_json
from safeshift.evaluation.ct1_successor_contract import ROOT,checked_contract
from safeshift.fulltrain import ct1_qualification_uncapped as q,ct1_development_live as live,supervision
from safeshift.pilot.artifacts import write
from tests.test_ct1_qualification_release import synthetic_authority
from tests.test_ct1_process_receipt_composition import record

def fixture(base,version=3):
    route=q.route(version=version)
    profile,plan,_=synthetic_authority()
    snapshot=(ROOT/route['snapshot']).read_bytes()
    blobs={route['snapshot']:snapshot,q.AMENDMENT:(ROOT/q.AMENDMENT).read_bytes()}
    if version>=4:
        repair=q.DOMAIN_WIRE_REPAIR if version==8 else q.REFERENCE_REPAIR if version==7 else q.TRUNCATION_REPAIR if version==6 else q.FORMAT_REPAIR if version==5 else q.REPAIR
        blobs[repair]=(ROOT/repair).read_bytes()
        profile['qualification_writer_session']=strict_json(snapshot)['writer_session']
    if version in (5,6,7,8):
        c_ver=5 if version==8 else 4 if version==7 else 3 if version==6 else 2
        c=checked_contract(version=c_ver)
        value=strict_json(plan);value.update(successor_contract_version=c_ver,runtime_sha256=sha256(json_bytes(c.runtime())))
        plan=json_bytes(value);profile.update(plan_sha256=sha256(plan),successor_contract_version=c_ver)
        cpu_obj=dict(prompt_sha256=c.runtime()['prompt_sha256'],model_calls=0,weights_loaded=False)
        if version>=6:cpu_obj['facts_parser']=c.facts_parser
        cpu=json_bytes(cpu_obj)
        blobs[f'qualification-tokenizer-evidence.v{version}.json']=cpu
        envelope=json_bytes({'rows':[],'source_receipt_sha256':sha256(cpu)});blobs[f'qualification-envelope.v{version}.json']=envelope
        profile.update(envelope_sha256=sha256(envelope),qualification_envelope_sha256=sha256(envelope))
        profile['qualification_tokenizer_evidence_sha256']=sha256(cpu)
    for name,raw in blobs.items():
        path=base/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    profile.update(schema='ct1-development-release-v2',release='NOT_GRANTED',images=80,slots=240,
        implementation_sha256=checked_contract(version=5 if version==8 else 4 if version==7 else 3 if version==6 else 2 if version==5 else 1).implementation_sha256,source_sha256={n:sha256(b) for n,b in blobs.items()},
        job_cap=None,job_wall_seconds=5400,aggregate_job_count_policy='OWNER_UNCAPPED',
        qualification_release_kind=route['kind'],qualification_release_sha256=None,qualification_scope=q.SCOPE,
        qualification_dataset_sources=deepcopy(route['inputs']),qualification_history_sha256=sha256(snapshot),
        qualification_owner_amendment_sha256=sha256(blobs[q.AMENDMENT]))
    attempt='ct1-qualification-010203040506'
    audit=dict(schema=f'ct1-qualification-independent-audit-binding-v{version}',verdict='PASS_FOR_ONE_OWNER_QUALIFICATION_PREPARATION',
        source_commit=profile['source_commit'],profile_binding_sha256=q.profile_binding(profile),plan_sha256=profile['plan_sha256'],
        history_sha256=sha256(snapshot),attempt_id=attempt,auditor_session='12345678-abcd-abcd-abcd-123456789012',
        report_reference=route['report'],report_sha256=None)
    report={k:v for k,v in audit.items() if k not in ('report_reference','report_sha256')}
    report.update(schema=f'ct1-qualification-independent-audit-report-v{version}',verdict='CPU_PREPARATION_PASS_NOT_RELEASED',blocking_findings=[],release_granted=False)
    report_raw=json_bytes(report);audit['report_sha256']=sha256(report_raw)
    (base/audit['report_reference']).write_bytes(report_raw)
    raw_audit=json_bytes(audit);slots=live.admit(plan,plan_sha256=profile['plan_sha256'],source_commit=profile['source_commit'])
    release=dict(schema=route['schema'],attempt_id=attempt,scope=q.scope(profile,slots,strict_json(snapshot)),audit_sha256=sha256(raw_audit),prior_history_sha256=sha256(snapshot),owner_amendment_sha256=profile['qualification_owner_amendment_sha256'])
    raw=json_bytes(release);profile['qualification_release_sha256']=sha256(raw)
    return profile,plan,raw,snapshot,raw_audit

class UncappedQualification(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/'data/processed/tmp');self.addCleanup(self.temp.cleanup);self.base=Path(self.temp.name)
        self.data=fixture(self.base)
    def admit(self,data=None):return q.authority(*(data or self.data),repo=self.base)
    def test_v4_six_records_source4_and_actual_writer_rejected(self):
        directory=self.base/'v4';directory.mkdir()
        data=fixture(directory,version=4)
        p,plan,raw,h,a=data
        q.authority(*data,repo=directory)
        hist=strict_json(h);old=strict_json((ROOT/q.SNAPSHOT).read_bytes())
        self.assertEqual(hist['records'][:-1],old['records'])
        self.assertEqual(hist['quick_save_no_run_versions'],[1,4,8])
        self.assertEqual(hist['records'][-1]['model_calls'],0)
        self.assertFalse(hist['records'][-1]['qualification_complete'])
        self.assertEqual(q.route(p)['inputs'][0].split('/')[-1],'4')
        audit=strict_json(a);audit['auditor_session']=p['qualification_writer_session'];a=json_bytes(audit)
        value=strict_json(raw);value['audit_sha256']=sha256(a);raw=json_bytes(value)
        with self.assertRaisesRegex(PermissionError,'INDEPENDENT_AUDITOR'):
            q.authority({**p,'qualification_release_sha256':sha256(raw)},plan,raw,h,a,repo=directory)
    def test_full_five_history_is_not_four_cap_and_old_routes_stay_historical(self):
        release,slots=self.admit();self.assertEqual(len(slots),240)
        self.assertIsNone(release['scope']['provider_budget']['aggregate_job_count_limit'])
        self.assertEqual(release['scope']['provider_budget']['observed_prior_records'],5)
        self.assertEqual(q.budget({'records':[{}]*9})['observed_prior_records'],9)
        from safeshift.fulltrain import ct1_qualification_release as old
        with self.assertRaises(PermissionError):old.authority(*self.data[:3])
        old.authority(*synthetic_authority())
        from tests.test_ct1_qualification_recovery import fixture as historical
        old.authority(*historical())
    def test_strict_scope_types_and_caps(self):
        for field,bad in [('jobs',True),('job_seconds',5400.0),('max_calls',4),('no_retry',1),('mode','development'),('image_sha256','e'*64),('plan_sha256','f'*64),('source_commit','f'*40),('arms',['A','D']),('development',True)]:
            with self.subTest(field=field):
                p,plan,raw,h,a=self.data;v=strict_json(raw);v['scope'][field]=bad;raw=json_bytes(v)
                with self.assertRaises((PermissionError,ValueError)):self.admit(({**p,'qualification_release_sha256':sha256(raw)},plan,raw,h,a))
        for field,bad in [('aggregate_job_count_limit',4),('aggregate_job_count_limit',999999),('aggregate_job_count_policy','CAP4'),('new_owner_jobs',2)]:
            p,plan,raw,h,a=self.data;v=strict_json(raw);v['scope']['provider_budget'][field]=bad;raw=json_bytes(v)
            with self.assertRaises(PermissionError):self.admit(({**p,'qualification_release_sha256':sha256(raw)},plan,raw,h,a))
    def test_history_truncated_duplicate_active_unknown_or_forged_rejected(self):
        for mutate in [lambda v:v['records'].pop(),lambda v:v['records'].append(v['records'][-1]),lambda v:v['records'][0].update(status='RUNNING'),lambda v:v['records'][0].update(status='UNKNOWN'),lambda v:v['records'][0].update(model_calls=0),lambda v:v['records'][0].update(version=True),lambda v:v['records'][0].update(provider_ref='other/kernel'),lambda v:v['records'][0]['evidence']['log'].update(sha256='f'*64)]:
            value=strict_json(self.data[3]);mutate(value)
            with self.assertRaises(PermissionError):q.history(json_bytes(value),repo=self.base)
        with self.assertRaises(ValueError):q.history(b'{"a":1,"a":2}',repo=self.base)
        with self.assertRaises(ValueError):q.history(b'{"a":NaN}',repo=self.base)
    def test_source3_profile_null_pin_amendment_and_attempt_guards(self):
        for field,bad in [('qualification_release_kind','RECOVERY_V2'),('qualification_release_sha256',None),('job_cap',4),('job_cap',True),('qualification_owner_amendment_sha256','f'*64),('qualification_dataset_sources',[q.INPUTS[0].replace('/3','/2'),*q.INPUTS[1:]])]:
            p,*rest=self.data
            with self.assertRaises(PermissionError):self.admit(({**p,field:bad},*rest))
        for attempt in ('ct1-qualification-c4acca836ad6','ct1-qualification-9fdac3482d7d',True):
            p,plan,raw,h,a=self.data;v=strict_json(raw);v['attempt_id']=attempt;raw=json_bytes(v)
            with self.assertRaises(PermissionError):self.admit(({**p,'qualification_release_sha256':sha256(raw)},plan,raw,h,a))
    def test_exact_audit_report_required_and_writer_cannot_certify(self):
        for field,bad in [('source_commit','f'*40),('auditor_session',q.WRITER_SESSION),('profile_binding_sha256','f'*64),('verdict','APPROVED'),('attempt_id','ct1-qualification-eeeeeeeeeeee')]:
            p,plan,raw,h,a=self.data;v=strict_json(raw);audit=strict_json(a);audit[field]=bad;a=json_bytes(audit);v['audit_sha256']=sha256(a);raw=json_bytes(v)
            with self.assertRaises(PermissionError):self.admit(({**p,'qualification_release_sha256':sha256(raw)},plan,raw,h,a))
        (self.base/q.REPORT).write_bytes(b'TAMPER')
        with self.assertRaises(ValueError):self.admit()
    def files(self):
        p,plan,raw,h,a=self.data
        r=q.route(p)
        for name,blob in [('profile.json',json_bytes(p)),('qualification-plan.json',plan),('plan.json',synthetic_authority()[1] if r['version'] in (5,6,7,8) else plan),(r['marker'],raw),(r['history'],h),(r['audit'],a)]:
            (self.base/name).write_bytes(blob)
        return p,plan,strict_json(raw)['attempt_id']
    def test_public_blocked_process_before_input_access(self):
        (self.base/'blocked.json').write_bytes(json_bytes({'qualification_release_sha256':None}))
        program='import sys;sys.path.insert(0,sys.argv[1]);from safeshift.fulltrain.ct1_qualification_uncapped import main;main(["--mode","qualification","--profile",sys.argv[2]])'
        r=subprocess.run([sys.executable,'-I','-B','-c',program,str(ROOT),str(self.base/'blocked.json')],capture_output=True,text=True)
        self.assertNotEqual(r.returncode,0);self.assertIn('NO_VERIFIED_RELEASE_PIN',r.stderr)
    def test_public_phase_once_missing_history_and_second_local_job_rejected(self):
        p,plan,attempt=self.files();journal=self.base/'journal';live.initialize(journal,p,plan)
        op=self.base/'operations'/attempt;op.mkdir(parents=True)
        live.control.reserve_job(journal,attempt_id=attempt,mode='qualification',binding_sha256=sha256(json_bytes(live.binding(p))),cell_started=time.monotonic(),now=time.monotonic())
        cfg=dict(attempt_id=attempt,mode='qualification',operation=str(op),repo=str(self.base),images=str(self.base/'images'),journal=str(journal))
        (self.base/'config.json').write_bytes(json_bytes(cfg));args=['--mode','setup','--profile',str(self.base/'profile.json'),'--config',str(self.base/'config.json'),'--deadline',str(time.monotonic()+50)]
        with patch('safeshift.evaluation.ct1_development_release.unique_marker',side_effect=lambda base,name:self.base/name),patch.object(q.old,'_phase') as phase:
            q.main(args);phase.assert_called_once()
            with self.assertRaisesRegex(ValueError,'ALREADY_PUBLISHED'):q.main(args)
            (self.base/q.HISTORY).unlink()
            with self.assertRaises(FileNotFoundError):q.main(args)
            (self.base/q.HISTORY).write_bytes(self.data[3]);(journal/'admissions/002').mkdir()
            with self.assertRaisesRegex(PermissionError,'ONE_LOCAL_RESERVATION'):q.main(args)
    def composition(self,real=False,version=3,content=None):
        if version in (5,6,7,8):self.data=fixture(self.base,version=version)
        c_ver=5 if version==8 else 4 if version==7 else 3 if version==6 else 2 if version==5 else 1
        p,plan,attempt=self.files();journal=self.base/'journal';live.initialize(journal,p,plan)
        cfg=dict(mode='qualification',journal=str(journal),repo=str(ROOT),scratch=str(self.base/'scratch'),profile=str(self.base/'profile.json'),attempt_id=attempt)
        seen=[];actual=supervision.run
        def child(command,**kw):
            phase=command[command.index('--mode')+1];seen.append(phase)
            self.assertTrue(command[3].endswith('run_ct1_qualification_uncapped.py'))
            if phase=='worker' and content is not None:
                from safeshift.fulltrain.ct1_native import Backend
                backend=object.__new__(Backend);backend.prompts={a:b.decode() for a,b in checked_contract(version=c_ver).prompts}
                backend.processor=object();backend.cleanup_error=None
                images=self.base/'images';images.mkdir();slots=live.journal_state(journal,p)[:3]
                (images/(slots[0].case_id+'.png')).write_bytes(b'SYNTHETIC-NO-IMAGE-0')
                if version==8:
                    value=strict_json((ROOT/'configs/ct1_e2/successor_wire_v5_examples.v1.json').read_bytes())['examples'][1]['wire_v5']
                    f_text=json.dumps(value,separators=(',',':')) if content=='valid' else '{"v":5,"d":{"status":"known","selected":"tunnel","cues":[["scene",1,"upper_center","clear","Flat cue"]],"relevance":"Bad cue."},"o":[],"a":[false,false,false]}'
                elif version==7:
                    value=strict_json((ROOT/'configs/ct1_e2/successor_wire_v4_examples.v1.json').read_bytes())['examples'][1]['wire_v4']
                    f_text=json.dumps(value,separators=(',',':')) if content=='valid' else '{"v":4,"o":[[1,"structure_member",[2,"person"],"object","clear","upper_center","present",null,null,"Steel beam"]],"d":["unknown",null,[],"No industry context visible."],"a":[true,true,false]}'
                elif version==6:
                    value=strict_json((ROOT/'configs/ct1_e2/successor_wire_examples.v1.json').read_bytes())['examples'][1]['wire']
                    f_text=json.dumps(value,separators=(',',':')) if content=='valid' else '{"v":3,"e":[[1,"scene"]],"o":[[1,"structure_member",1,"scene","clear"'
                else:
                    value=strict_json((ROOT/'configs/ct1_e2/successor_format_examples.v1.json').read_bytes())[1]
                    if content=='invalid':value['domain']={'status':'unknown','industry':None,'cues':[]}
                    f_text=json.dumps(value)
                def generated(payload,arm,begin,tokens):
                    begin({'synthetic':True});tokens(dict(input_ids=[1],returned_ids=[[1,2]],seconds=.001))
                    return dict(raw_text=f_text if arm=='F' else '{"safety_level":"Level04"}',new_tokens=1,eos=content=='valid' or arm!='F',at_cap=content=='invalid' and arm=='F')
                with patch.object(backend,'generate',side_effect=generated),patch.object(backend,'finish_call'),patch.object(backend,'record_memory',return_value={}):
                    for slot in slots:live.control._capture_slot(backend,journal/'qualification'/attempt,slot,attempt,image_dir=images,
                        worker_deadline=time.monotonic()+700,expected_input={},request_root=Path(kw['receipt']).parent/'requests',contract_version=c_ver)
            if real:
                program='print("SYNTHETIC_STDLIB_ONLY")'
                if phase=='worker':program+=';import os;os.write('+str(kw['pass_fds'][0])+',b"1")'
                return actual([sys.executable,'-I','-B','-c',program],**kw)
            write(kw['receipt'],record());return {'status':'EXITED','returncode':0}
        with patch('safeshift.evaluation.ct1_development_release.unique_marker',side_effect=lambda base,name:self.base/name),patch.object(live,'_discover_config',return_value=cfg),patch.object(supervision,'run',side_effect=child),patch.object(supervision,'parent_deadline',wraps=supervision.parent_deadline if real else lambda *a:nullcontext()),patch.object(os,'set_blocking',create=True,wraps=getattr(os,'set_blocking',lambda *a:None)):
            args=['--mode','qualification','--profile',str(self.base/'profile.json'),'--cell-started',str(time.monotonic())]
            if content=='valid':q.main(args)
            else:
                with self.assertRaisesRegex(RuntimeError,'QUALIFICATION_INCOMPLETE_AFTER_EXPORT'):q.main(args)
        self.assertEqual(seen,['setup','probe','worker'])
        status=strict_json((self.base/'qualification-status.json').read_bytes())
        expected_prior=12 if version==8 else 9 if version==7 else 8 if version==6 else 7 if version==5 else 5
        self.assertIsNone(status['provider_budget']['aggregate_job_count_limit']);self.assertEqual(status['provider_budget']['observed_prior_records'],expected_prior)
        self.assertEqual(status['complete'],content=='valid');self.assertEqual(status['development'],'NOT_GRANTED')
        self.assertEqual(status['status'],'PASS' if content=='valid' else 'FAIL')
        if content is not None:
            self.assertEqual(status['jobs'][0]['qualification']['consumed_calls'],3)
            self.assertEqual(status['output_contract']['F'],'SUCCESS' if content=='valid' else 'INVALID')
            self.assertTrue(status['transport_complete'])
        self.assertTrue(list(self.base.glob('*-journal.zip')))
        self.assertTrue(list(self.base.glob('*-operations.zip')))

    def test_finish_good_and_failed_qualification_preserves_cause(self):
        for measured,cause in [(3,None),(3,'PHASE_FAILED_worker'),(0,'RuntimeError:SUPERVISED_CHILD_FAILURE')]:
            root=self.base/str(measured)/str(cause).replace(':','_');journal=root/'journal';journal.mkdir(parents=True)
            op=root/'operations'/'attempt';op.mkdir(parents=True)
            write(op/'phase-status.json',dict(failure=cause,phases=['worker'],automatic_retry=False))
            cfg=dict(journal=str(journal),attempt_id='attempt')
            jobs=[dict(qualification=dict(consumed_calls=measured,measured_calls=measured))]
            if cause:
                with self.assertRaisesRegex(RuntimeError,cause):q.finish_qualification(cfg,jobs,{'records':[]},'good')
            else:self.assertEqual(q.finish_qualification(cfg,jobs,{'records':[]},'good'),'good')
            status=strict_json((root/'qualification-status.json').read_bytes())
            self.assertEqual(status['failure'],cause);self.assertEqual(status['complete'],cause is None)
    def test_public_parent_composition_new_launcher_and_budget(self):self.composition()
    def test_v5_public_parent_real_export_missing_outputs(self):self.composition(version=5)
    def test_v5_public_parent_real_export_three_valid(self):self.composition(version=5,content='valid')
    def test_v5_public_parent_real_export_three_f_invalid(self):self.composition(version=5,content='invalid')
    @unittest.skipUnless(sys.platform=='linux','Requires existing Linux process groups')
    def test_v5_real_linux_children_export_and_strict_verdict(self):self.composition(real=True,version=5)
    def test_v6_public_parent_real_export_missing_outputs(self):self.composition(version=6)
    def test_v6_public_parent_real_export_three_valid(self):self.composition(version=6,content='valid')
    def test_v6_public_parent_real_export_three_f_truncated_invalid(self):self.composition(version=6,content='invalid')
    @unittest.skipUnless(sys.platform=='linux','Requires existing Linux process groups')
    def test_v6_real_linux_children_export_and_strict_verdict(self):self.composition(real=True,version=6)
    def test_v7_public_parent_real_export_missing_outputs(self):self.composition(version=7)
    def test_v7_public_parent_real_export_three_valid(self):self.composition(version=7,content='valid')
    def test_v7_public_parent_real_export_three_f_invalid(self):self.composition(version=7,content='invalid')
    @unittest.skipUnless(sys.platform=='linux','Requires existing Linux process groups')
    def test_v7_real_linux_children_export_and_strict_verdict(self):self.composition(real=True,version=7)
    def test_v8_public_parent_real_export_missing_outputs(self):self.composition(version=8)
    def test_v8_public_parent_real_export_three_valid(self):self.composition(version=8,content='valid')
    def test_v8_public_parent_real_export_three_f_invalid(self):self.composition(version=8,content='invalid')
    @unittest.skipUnless(sys.platform=='linux','Requires existing Linux process groups')
    def test_v8_real_linux_children_export_and_strict_verdict(self):self.composition(real=True,version=8)
    def test_builder_conditional_and_binding_without_source_cycle(self):
        from scripts import build_ct1_qualification_uncapped as builder
        p,plan,_,h,_=self.data
        asset=dict(schema='ct1-development-release-v2',source_commit=p['source_commit'],plan_sha256=sha256(plan),envelope_sha256=p['envelope_sha256'])
        blobs={name:(self.base/name).read_bytes() for name in p['source_sha256']}
        def source(repo,command,revision):return blobs[revision.split(':',1)[1]]
        with patch.object(builder,'profile_for',side_effect=lambda *a:deepcopy(p)),patch.object(builder,'git',side_effect=source):
            blocked=builder.build(p['source_commit'],asset,plan,h,self.base/'conditional')
        self.assertIsNone(blocked['qualification_release_sha256'])
        self.assertFalse((self.base/'conditional/source'/q.MARKER).exists())
        self.assertIn('UNAPPROVED',''.join(strict_json(builder.render(blocked))['cells'][0]['source']))
        conditional_intro=''.join(strict_json(builder.render(blocked))['cells'][0]['source'])
        self.assertIn('Source Dataset /3 is conditional on publication',conditional_intro)
        self.assertNotIn('Source Dataset /3 is required',conditional_intro)
        # Synthetic binding artifact, explicitly a schema test, not independent evidence.
        attempt='ct1-qualification-010203040506'
        report=dict(schema='ct1-qualification-independent-audit-report-v3',verdict='CPU_PREPARATION_PASS_NOT_RELEASED',source_commit=p['source_commit'],profile_binding_sha256=q.profile_binding(blocked),plan_sha256=blocked['plan_sha256'],history_sha256=blocked['qualification_history_sha256'],attempt_id=attempt,auditor_session='12345678-abcd-abcd-abcd-123456789012',blocking_findings=[],release_granted=False)
        report_raw=json_bytes(report);audit={k:v for k,v in report.items() if k not in ('blocking_findings','release_granted')}
        audit.update(schema='ct1-qualification-independent-audit-binding-v3',verdict='PASS_FOR_ONE_OWNER_QUALIFICATION_PREPARATION',report_reference=q.REPORT,report_sha256=sha256(report_raw));audit_raw=json_bytes(audit)
        new_plan=(self.base/'conditional/source/qualification-plan.json').read_bytes()
        slots=live.admit(new_plan,plan_sha256=blocked['plan_sha256'],source_commit=p['source_commit'])
        value=dict(schema=q.SCHEMA,attempt_id=attempt,scope=q.scope(blocked,slots,strict_json(h)),audit_sha256=sha256(audit_raw),prior_history_sha256=sha256(h),owner_amendment_sha256=blocked['qualification_owner_amendment_sha256'])
        with patch.object(builder,'profile_for',side_effect=lambda *a:deepcopy(p)),patch.object(builder,'git',side_effect=source):
            bound=builder.build(p['source_commit'],asset,plan,h,self.base/'bound',release_raw=json_bytes(value),audit_raw=audit_raw,report_raw=report_raw)
        self.assertEqual(q.profile_binding(blocked),q.profile_binding(bound))
        bound_intro=''.join(strict_json(builder.render(bound))['cells'][0]['source'])
        self.assertIn('BOUND ONE OWNER-RUN QUALIFICATION AUTHORIZED by the bound exact-source independent audit and release receipt',bound_intro)
        self.assertIn('Source Dataset /3 is required; /2 and notebook v7 are historical and must not be rerun',bound_intro)
        self.assertNotIn('conditional on publication',bound_intro)
        self.assertNotIn('UNAPPROVED',bound_intro)
        self.assertIn('Same-job filesystem/ABI/GPU/RAM/load gates remain unverified',bound_intro)
        for name in blocked['source_sha256']:
            self.assertEqual((self.base/'conditional/source'/name).read_bytes(),(self.base/'bound/source'/name).read_bytes())
        self.assertEqual(strict_json(builder.render(blocked))['cells'][3],strict_json(builder.render(bound))['cells'][3])
        for cell in strict_json(builder.render(blocked))['cells']:
            if cell['cell_type']=='code':
                self.assertEqual(cell['outputs'],[]);self.assertIsNone(cell['execution_count']);compile(''.join(cell['source']),'<synthetic-v3>','exec')
    @unittest.skipUnless(sys.platform=='linux','Requires existing Linux process groups')
    def test_real_linux_stdlib_children_through_new_public_parent(self):self.composition(real=True)

if __name__=='__main__':unittest.main()
