"""Neon CE regressions: handwritten CPU bytes only; no native/model claims."""
import copy
from dataclasses import asdict
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
import subprocess
from zipfile import ZipFile, ZIP_DEFLATED

from safeshift.data.saved_reports import json_bytes,sha256
from safeshift.evaluation import ct1_successor as facts
from safeshift.evaluation.ct1_successor_preparation import preflight,source_path
from safeshift.fulltrain import ct1_successor_run as run
from tests.test_ct1_successor import ROOT,SOURCE,CASES,packet,panel_fixture,synthetic_call
from tests.test_ct1_successor_preparation import working_profile


class Revision(unittest.TestCase):
    def journal(self):
        tmp=tempfile.TemporaryDirectory(dir=ROOT/'data/processed');self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)/'journal';plan,ledger=panel_fixture()
        run.initialize(root,plan,plan_sha256=sha256(plan),source_commit=SOURCE)
        return root,plan,ledger['jobs']

    def partial(self,root,jobs,one=False):
        if one:
            def stop(sample):raise RuntimeError('SYNTHETIC_CLEANUP_STOP')
            with self.assertRaises(RuntimeError):
                run._drive(root,synthetic_call,attempt_id=jobs[-1]['attempt_id'],jobs=jobs,deadline=time.monotonic()+60,after_slot=stop)
        else:
            run.rehearse(root,synthetic_call,attempt_id=jobs[-1]['attempt_id'],jobs=jobs,deadline=time.monotonic()-1)
        return run.reconstruct(root)

    def roundtrip(self,root,plan,name):
        before=run.reconstruct(root);archive=root.parent/(name+'.zip');digest=run.export(root,archive)
        target=root.parent/name
        after=run.restore(archive,archive_sha256=digest,destination=target,plan_sha256=sha256(plan),source_commit=SOURCE)
        self.assertEqual(before.seal(),after.seal())
        self.assertEqual(len(list((target/'calls').iterdir())),240)
        return target,after

    def test_partial_zero_and_one_roundtrip_and_second_actual_attempt(self):
        root,plan,jobs=self.journal();self.partial(root,jobs)
        zero,_=self.roundtrip(root,plan,'zero')
        self.partial(zero,jobs,one=True)
        one,panel=self.roundtrip(zero,plan,'one')
        raw=(one/'calls/001/raw.json').read_bytes()
        jobs2=[*jobs,dict(attempt_id='job-2',phase='retry',wall_ms=20000)]
        seen=[]
        def continued(slot,*args):
            self.assertNotEqual(slot.ordinal,1);seen.append(slot.ordinal)
            return synthetic_call(slot,*args)
        result=run.rehearse(one,continued,attempt_id='job-2',jobs=jobs2,deadline=time.monotonic()+60)
        self.assertEqual(len(seen),239);self.assertEqual((one/'calls/001/raw.json').read_bytes(),raw)
        self.assertEqual([j.attempt_id for j in result.projection.jobs],['synthetic-job','job-2'])
        self.assertEqual(sum(j.wall_ms for j in result.projection.jobs),30000)
        self.assertEqual(result.projection.cases[0].a.attempt_id,'synthetic-job')
        self.assertEqual(result.projection.cases[-1].f.attempt_id,'job-2')
        self.roundtrip(one,plan,'finished')

    def test_job_prefix_four_cap_and_partial_atomic_append(self):
        root,plan,jobs=self.journal();self.partial(root,jobs)
        for i in range(2,5):
            jobs=[*jobs,dict(attempt_id=f'job-{i}',phase='retry',wall_ms=i)]
            run.append_jobs(root,jobs)
        self.assertEqual(len(run._job_rows(root)),4)
        with self.assertRaisesRegex(ValueError,'SUCCESSOR_ATTEMPT'):
            run.rehearse(root,synthetic_call,attempt_id=jobs[0]['attempt_id'],jobs=jobs,deadline=time.monotonic()+1)
        for invalid in ([*jobs,dict(attempt_id='fifth',phase='retry',wall_ms=1)],list(reversed(jobs)),
                        [dict(jobs[0],wall_ms=1),*jobs[1:]],jobs[1:]):
            with self.subTest(jobs=invalid),self.assertRaises(ValueError):run.append_jobs(root,invalid)
        other,_,j=self.journal();self.partial(other,j)
        (other/'jobs/.002.json.0123456789abcdef0123456789abcdef.pending').write_bytes(b'partial-job')
        with self.assertRaisesRegex(ValueError,'JOBS_PARTIAL'):run.reconstruct(other)

    def test_all_target_types_and_nonbytes_boundary(self):
        target_schema={'anyOf':[{'type':'integer','minimum':1,'maximum':12},{'type':'null'}]}
        for target in (*range(1,13),None):facts._schema(target,target_schema)
        for state in ('unknown','present'):
            for target in (True,False,1.0,{},[],[1],'1',0,13):
                p=copy.deepcopy(CASES['MOBILE_PHONE_USE_positive']['facts'])
                o=next(o for o in p['observations'] if o['predicate']=='phone_interaction')
                o['target']=target;o['state']=state
                if state=='unknown':o.update(visibility='partial',region='unknown',relation_detail=None)
                with self.subTest(state=state,target=target):
                    result=facts.evaluate_facts(json_bytes(p));self.assertEqual(result.status,'INVALID')
                    self.assertNotIn('unhashable',result.error)
        for bad in ('{}',{},None,[],bytearray(b'{}')):
            with self.assertRaisesRegex(ValueError,'FACTS_BYTES_REQUIRED'):facts.evaluate_facts(bad)
        with self.assertRaisesRegex(ValueError,'UNSUPPORTED'):facts._schema(1,{'unsupported':True})

    def test_initialized_zero_jobs_roundtrip_and_closed_prefix_mutation(self):
        root,plan,jobs=self.journal()
        restored,_=self.roundtrip(root,plan,'unstarted')
        self.partial(restored,jobs,one=True)
        self.assertEqual(run.producer_stability(restored)['status'],'SYNCHRONOUS_CALLBACKS_CLOSED')
        path=restored/'calls/001/raw.json';original=path.read_bytes()
        path.write_bytes(original+b' ')
        with self.assertRaises(ValueError):run.export(restored,root.parent/'mutated.zip')
        with self.assertRaises(ValueError):run.append_jobs(restored,[*jobs,dict(attempt_id='j2',phase='retry',wall_ms=1)])
        path.write_bytes(original)

    def test_orphan_pending_forensics_survive_export_no_retry(self):
        root,plan,jobs=self.journal();self.partial(root,jobs,one=True)
        name='.intent.json.0123456789abcdef0123456789abcdef.pending'
        (root/'calls/003'/name).write_bytes(b'UNKNOWN_PARTIAL_INTENT')
        panel=run.reconstruct(root);self.assertEqual(panel.projection.cases[0].f.status,'TECHNICAL_ERROR')
        target,_=self.roundtrip(root,plan,'orphan')
        self.assertEqual((target/'calls/003'/name).read_bytes(),b'UNKNOWN_PARTIAL_INTENT')
        jobs2=[*jobs,dict(attempt_id='j2',phase='retry',wall_ms=20000)]
        def continued(slot,*args):
            self.assertNotIn(slot.ordinal,(1,3));return synthetic_call(slot,*args)
        result=run.rehearse(target,continued,attempt_id='j2',jobs=jobs2,deadline=time.monotonic()+60)
        self.assertEqual(result.projection.cases[0].f.status,'TECHNICAL_ERROR')
        self.assertEqual(result.projection.cases[0].f.attempt_id,'synthetic-job')

    def test_missing_raw_and_post_slot_failure_do_not_forge_call_failure(self):
        root,plan,jobs=self.journal();self.partial(root,jobs,one=True)
        self.assertFalse((root/'calls/001/failure.json').exists())
        self.assertEqual(run.slot_state(root,1).status,'SUCCESS')
        self.assertTrue(list((root/'diagnostics').glob('*.json')))
        (root/'calls/001/raw.json').unlink()
        with self.assertRaisesRegex(ValueError,'WITHOUT_RAW'):run.reconstruct(root)
        root,plan,jobs=self.journal();self.partial(root,jobs)
        def failed(slot,begin,tokens):begin({});raise RuntimeError('synthetic call error')
        with self.assertRaises(RuntimeError):run.rehearse(root,failed,attempt_id=jobs[0]['attempt_id'],jobs=jobs,deadline=time.monotonic()+60)
        (root/'calls/001/result.json').write_bytes(json_bytes({'status':'TECHNICAL_ERROR','raw_sha256':None}))
        with self.assertRaisesRegex(ValueError,'WITHOUT_RAW'):run.reconstruct(root)

    def test_optional_telemetry_is_separate_and_busy_unknown_producer_blocks(self):
        root,plan,jobs=self.journal();observed=[]
        def during(slot,*args):
            if not observed:
                with self.assertRaisesRegex(ValueError,'BUSY_OR_UNKNOWN'):run.export(root,root.parent/'busy.zip')
                observed.append(True)
            return synthetic_call(slot,*args)
        def telemetry(sample):raise run.OptionalTelemetryError('SYNTHETIC_TELEMETRY')
        panel=run._drive(root,during,attempt_id=jobs[0]['attempt_id'],jobs=jobs,deadline=time.monotonic()+60,after_slot=telemetry)
        self.assertEqual(panel.projection.cases[-1].f.status,'SUCCESS')
        self.assertFalse(list(root.glob('calls/*/failure.json')))
        self.assertEqual(len(list((root/'diagnostics').glob('*.json'))),240)
        producer=root/'producers'/('f'*32);producer.mkdir();(producer/'begin.json').write_bytes(b'{}')
        with self.assertRaisesRegex(ValueError,'BUSY_OR_UNKNOWN'):run.export(root,root.parent/'unknown.zip')

    def test_malicious_pending_directories_memory_and_raw_failure_conflict(self):
        root,plan,jobs=self.journal();self.partial(root,jobs)
        pending=root/'calls/001/.intent.json.0123456789abcdef0123456789abcdef.pending'
        pending.mkdir()
        with self.assertRaisesRegex(ValueError,'RECORD_TYPE_OR_SIZE'):run.reconstruct(root)
        pending.rmdir()
        (root/'calls/001/intent.json').write_bytes(json_bytes(dict(identity=asdict(run._binding(root)[2][0]),attempt_id=jobs[0]['attempt_id'],detail={})))
        (root/'calls/001/memory.json').write_bytes(b'{}')
        with self.assertRaisesRegex(ValueError,'WITHOUT_RAW'):run.reconstruct(root)
        other,plan,jobs=self.journal();self.partial(other,jobs,one=True)
        (other/'calls/001/failure.json').write_bytes(json_bytes({'automatic_retry':False}))
        with self.assertRaisesRegex(ValueError,'FAILURE_WITH_RAW'):run.reconstruct(other)

    def test_binding_archive_cap_and_validation_leave_no_destination(self):
        root,plan,jobs=self.journal();self.partial(root,jobs)
        archive=root.parent/'good.zip';run.export(root,archive)
        with ZipFile(archive) as z:entries={n:z.read(n) for n in z.namelist()}
        for change in ({'route':'LIVE'},{'implementation_sha256':'0'*64},{'approved':True},{'schema':'wrong'}):
            altered=dict(entries);binding=json.loads(altered['binding.json']);binding.update(change)
            altered['binding.json']=json_bytes(binding)
            altered['checksums.json']=json_bytes({n:sha256(b) for n,b in altered.items() if n!='checksums.json'})
            bad=root.parent/(str(len(change))+next(iter(change))+'.zip')
            with ZipFile(bad,'x') as z:
                for n,b in altered.items():z.writestr(n,b)
            dest=root.parent/(bad.stem+'-dest')
            with self.assertRaises(ValueError):run.restore(bad,archive_sha256=sha256(bad.read_bytes()),destination=dest,plan_sha256=sha256(plan),source_commit=SOURCE)
            self.assertFalse(dest.exists())
        huge=root.parent/'huge.zip'
        with huge.open('wb') as stream:stream.truncate(32*2**20+1)
        with self.assertRaises(ValueError):run.restore(huge,archive_sha256='0'*64,destination=root.parent/'big-dest',plan_sha256=sha256(plan),source_commit=SOURCE)
        self.assertFalse((root.parent/'big-dest').exists())

    def test_expanded_archive_cap_precedes_member_verification(self):
        root,plan,_=self.journal();archive=root.parent/'compressed.zip'
        # A small compressed input must not trigger generic member reads first.
        with ZipFile(archive,'x',compression=ZIP_DEFLATED) as z:
            z.writestr('oversize',b'0'*(run.EXPANDED_ARCHIVE_BYTES+1))
        dest=root.parent/'compressed-dest'
        with self.assertRaisesRegex(ValueError,'SUCCESSOR_ARCHIVE_BOUND'):
            run.restore(archive,archive_sha256=sha256(archive.read_bytes()),destination=dest,
                        plan_sha256=sha256(plan),source_commit=SOURCE)
        self.assertFalse(dest.exists())

    def test_public_preflight_exact_inventory_types_and_path_aliases(self):
        profile,seal,_=working_profile();self.assertEqual(preflight(ROOT,profile,seal)['planned_images'],80)
        mutations=[lambda p:p.update(approved=True),lambda p:p.update(source_commit='z'*40),
                   lambda p:p.update(planned_images=True),lambda p:p.update(planned_slots=240.0),
                   lambda p:p.update(source_sha256={}),lambda p:p['source_sha256'].pop(next(iter(p['source_sha256']))),
                   lambda p:p['source_sha256'].update({'configs\\bad':'a'*64}),
                   lambda p:p['source_sha256'].update({next(iter(p['source_sha256'])):'x'*64})]
        for mutate in mutations:
            p=copy.deepcopy(profile);mutate(p)
            with self.subTest(mutate=mutate),self.assertRaises(ValueError):preflight(ROOT,p,sha256(json_bytes(p)))
        for bad in ('a\\b','a:b','../a','./a','a//b','/a'):
            with self.assertRaises(ValueError):source_path(ROOT,bad)

    def test_supervised_process_receipts_are_bound_and_distinct(self):
        root,_,_=self.journal()
        # Synthetic receipt bytes exercise validation only; no process exit claim.
        closed=dict(schema='fresh-process-supervision-v1',status='EXITED',returncode=0,
                    group_kill_sent=True,group_exit={'status':'NO_LIVE_MEMBERS','members':[]})
        records={n:json_bytes(closed) for n in ('setup-supervisor.json','worker-supervisor.json')}
        records['successor-identity.json']=json_bytes({'binding_sha256':sha256((root/'binding.json').read_bytes()),
            'receipt_sha256':{n:sha256(b) for n,b in records.items()}})
        self.assertEqual(run.supervised_stability(root,records.__getitem__)['status'],'LEDGER_STABLE')
        for status in ('RUNNING','UNKNOWN'):
            records['worker-supervisor.json']=json_bytes(dict(closed,status=status))
            with self.assertRaises(ValueError):run.supervised_stability(root,records.__getitem__)

    def test_intermediate_and_leaf_symlink_aliases(self):
        root,_,_=self.journal();real=root.parent/'real';real.mkdir();(real/'file').write_bytes(b'synthetic')
        link=root.parent/'alias'
        try:os.symlink(real,link,target_is_directory=True)
        except OSError as error:self.skipTest('OS symlink permission unavailable: '+str(error))
        with self.assertRaisesRegex(ValueError,'ALIAS'):source_path(root.parent,'alias/file')
        leaf=root.parent/'leaf';os.symlink(real/'file',leaf)
        with self.assertRaisesRegex(ValueError,'ALIAS'):source_path(root.parent,'leaf')

    @unittest.skipUnless(os.name=='nt','Windows junction-specific alias check')
    def test_windows_junction_alias_without_symlink_privilege(self):
        root,_,_=self.journal();real=root.parent/'real';real.mkdir();(real/'file').write_bytes(b'synthetic')
        link=root.parent/'junction'
        result=subprocess.run(['cmd','/c','mklink','/J',str(link),str(real)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        try:
            with self.assertRaisesRegex(ValueError,'ALIAS'):source_path(root.parent,'junction/file')
        finally:os.rmdir(link)

    def test_redundant_witness_ids_are_retained_without_duplicate_hit(self):
        p=copy.deepcopy(CASES['OPEN_FLAME_positive']['facts']);o=copy.deepcopy(p['observations'][0])
        o.update(id=max(x['id'] for x in p['observations'])+1,cue='Independent redundant visual witness')
        p['observations'].append(o);ev=facts.evaluate_facts(json_bytes(p))
        traces=[t for t in ev.trace if t.rule_id=='OPEN_FLAME' and t.status=='HIT']
        self.assertEqual(len(traces),1);self.assertIn(o['id'],traces[0].observation_ids)


if __name__=='__main__':unittest.main()
