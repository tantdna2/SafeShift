"""CPU process/custody regressions; stdlib children are not native model tests."""
from contextlib import contextmanager, nullcontext
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from safeshift.data.saved_reports import json_bytes, sha256
from safeshift.fulltrain import ct1_development_live as live, ct1_qualification_release as qual, supervision
from safeshift.fulltrain import ct1_development_controller as control
from safeshift.pilot.artifacts import write, verify_archive
from tests.test_ct1_successor import panel_fixture, SOURCE, ROOT


def record(status='EXITED', code=0):
    # Same serializer and full fields as supervision.run's persisted contract.
    return dict(schema='fresh-process-supervision-v1', status=status, returncode=code,
                seconds=.01, log_bytes=0, group_kill_sent=True,
                group_exit=dict(status='NO_LIVE_MEMBERS', members=[]), automatic_retry=False,
                retention='ALL_PARTIAL_FILES_RETAINED', model_fit='NOT_ESTABLISHED')


class ProcessReceiptComposition(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name); self.root=self.base/'journal'
        plan,_=panel_fixture()
        self.profile=dict(source_commit=SOURCE, plan_sha256=sha256(plan),
                          implementation_sha256='c'*64, envelope_sha256='d'*64)
        live.initialize(self.root,self.profile,plan)
        self.cfg=dict(repo=str(self.base), scratch=str(self.base/'scratch'), journal=str(self.root),
                      attempt_id='synthetic-composition', mode='development', profile='SYNTHETIC')
        self.op=self.base/'operations'/self.cfg['attempt_id']; self.phases=[]

    def fake_run(self,command,**kw):
        phase=command[command.index('--mode')+1]; self.phases.append(phase)
        write(kw['receipt'],record())
        return dict(status='EXITED',returncode=0)  # Actual public return contract.

    def supervise(self,run=None):
        with patch.object(supervision,'run',side_effect=run or self.fake_run), \
                patch.object(live.os,'set_blocking',create=True), \
                patch.object(supervision,'parent_deadline',side_effect=lambda *a:nullcontext()):
            return live._supervise(self.cfg,self.profile,time.monotonic())

    def test_summary_return_full_compact_receipts_all_phases_and_replay(self):
        panel,ledger=self.supervise()
        self.assertEqual(self.phases,['setup','probe','worker'])
        self.assertEqual(len(panel.projection.cases),80)
        closure=json.loads((self.root/'admissions/001/closure.json').read_bytes())
        for phase,digest in closure['process_receipts_sha256'].items():
            raw=(self.op/(phase+'-supervisor.json')).read_bytes()
            self.assertEqual(digest,sha256(raw))
            self.assertNotEqual(raw,json_bytes(json.loads(raw)))
        self.assertEqual(live.reconstruct(self.root,self.profile)[1],ledger)
        self.assertTrue(verify_archive(self.base/'synthetic-composition-operations.zip'))
        # Even whitespace-only tampering is rejected by exact-byte custody.
        path=self.op/'setup-supervisor.json'; path.write_bytes(path.read_bytes()+b'\n')
        with self.assertRaisesRegex(ValueError,'SHA-256/size mismatch'):
            live.measured_jobs(self.root,self.profile)

    def test_close_job_binds_file_bytes_and_rejects_contradictory_record(self):
        folder,_=control.reserve_job(self.root,attempt_id=self.cfg['attempt_id'],mode='development',
            binding_sha256=sha256(json_bytes(live.binding(self.profile))),cell_started=100,now=101)
        raw_record=record(); write(self.op/'setup-supervisor.json',raw_record)
        with self.assertRaisesRegex(ValueError,'PARITY'):
            control.close_job(folder,now=102,process_receipts={'setup':{**raw_record,'seconds':99}})
        self.assertFalse((folder/'closure.json').exists())
        control.close_job(folder,now=102,process_receipts={'setup':raw_record})
        digest=json.loads((folder/'closure.json').read_bytes())['process_receipts_sha256']['setup']
        self.assertEqual(digest,sha256((self.op/'setup-supervisor.json').read_bytes()))

    def test_phase_receipt_and_close_job_reject_bool_missing_and_slash_names(self):
        raw_record=record(); write(self.op/'setup-supervisor.json',raw_record)
        for bad in (dict(status='EXITED',returncode=False), dict(status='EXITED'), 'EXITED'):
            with self.assertRaisesRegex(ValueError,'PARITY'):
                control.phase_receipt(self.op,'setup',bad)
        with self.assertRaisesRegex(ValueError,'PARITY'):
            control.phase_receipt(self.op,'sub/setup',dict(status='EXITED',returncode=0))
        write(self.op/'bad-supervisor.json',{'status':'EXITED'})
        with self.assertRaisesRegex(ValueError,'PARITY'):
            control.phase_receipt(self.op,'bad',dict(status='EXITED',returncode=0))
        folder,_=control.reserve_job(self.root,attempt_id=self.cfg['attempt_id'],mode='development',
            binding_sha256=sha256(json_bytes(live.binding(self.profile))),cell_started=100,now=101)
        with self.assertRaisesRegex(ValueError,'CLOSURE'):
            control.close_job(folder,now=102,process_receipts={'a/b':raw_record})
        with self.assertRaisesRegex(ValueError,'PARITY'):
            control.close_job(folder,now=102,process_receipts={'setup':{**raw_record,'log_bytes':False}})

    def test_pre_operation_orchestrate_failure_preserves_error_without_empty_op_dir(self):
        with patch.object(live,'journal_state',side_effect=ValueError('SYNTHETIC_PRE_OP')):
            with self.assertRaisesRegex(ValueError,'SYNTHETIC_PRE_OP'):self.supervise()
        self.assertFalse(self.op.exists())
        self.assertFalse((self.base/'synthetic-composition-operations.zip').exists())
        timing=json.loads((self.base/'synthetic-composition-export-timing.json').read_bytes())
        self.assertEqual(timing['status'],'PARTIAL_OR_FAILED')
        self.assertIn('SYNTHETIC_PRE_OP',timing['root_error'])
        self.assertTrue(any('DEVELOPMENT_OPERATIONAL_MISSING' in e for e in timing['export_errors']))

    def test_nonzero_and_deadline_remain_charged_closed_without_next_phase(self):
        for status,code in [('CHILD_FAILURE',9),('HARD_DEADLINE',-9)]:
            with self.subTest(status=status):
                # Separate create-only fixture for each consumed attempt.
                if status=='HARD_DEADLINE':
                    self.root=self.base/status/'journal';self.root.parent.mkdir()
                    plan,_=panel_fixture();live.initialize(self.root,self.profile,plan)
                    self.cfg['journal']=str(self.root)
                attempt='synthetic-'+status.lower(); self.cfg['attempt_id']=attempt
                self.cfg['scratch']=str(self.base/('scratch-'+status))
                def failed(command,**kw):
                    self.phases.append(command[command.index('--mode')+1])
                    write(kw['receipt'],record(status,code)); raise RuntimeError('SUPERVISED_'+status)
                self.supervise(failed)
                self.assertEqual(self.phases.pop(),'setup')
                self.assertEqual(len(live.measured_jobs(self.root,self.profile)),len(list((self.root/'admissions').iterdir())))

    def test_missing_receipt_keeps_reservation_and_exports_diagnostics(self):
        def missing(command,**kw):
            raise RuntimeError('SYNTHETIC_MISSING_RECEIPT')
        with self.assertRaisesRegex(RuntimeError,'SYNTHETIC_MISSING_RECEIPT'):self.supervise(missing)
        self.assertFalse((self.root/'admissions/001/closure.json').exists())
        self.assertTrue(verify_archive(self.base/'synthetic-composition-operations.zip'))
        self.assertFalse((self.base/'synthetic-composition-journal.zip').exists())
        timing=json.loads((self.base/'synthetic-composition-export-timing.json').read_bytes())
        self.assertEqual(timing['status'],'PARTIAL_OR_FAILED')
        self.assertIn('SYNTHETIC_MISSING_RECEIPT',timing['root_error'])

    def test_unknown_group_keeps_reservation_and_exports_without_verified_journal(self):
        def unknown(command,**kw):
            value=record(); value['group_exit']['status']='UNVERIFIED'
            write(kw['receipt'],value); raise RuntimeError('SUPERVISED_CLEANUP_UNVERIFIED')
        with self.assertRaisesRegex(RuntimeError,'UNKNOWN_EXIT'):self.supervise(unknown)
        self.assertFalse((self.root/'admissions/001/closure.json').exists())
        self.assertTrue(verify_archive(self.base/'synthetic-composition-operations.zip'))
        self.assertFalse((self.base/'ct1-development-parent.v2.json').exists())

    def test_reconstruction_error_survives_secondary_export_error(self):
        with patch.object(live,'reconstruct',side_effect=ValueError('SYNTHETIC_RECONSTRUCT')), \
                patch('safeshift.pilot.artifacts.export',side_effect=OSError('SYNTHETIC_EXPORT')):
            with self.assertRaisesRegex(ValueError,'SYNTHETIC_RECONSTRUCT'):self.supervise()
        timing=json.loads((self.base/'synthetic-composition-export-timing.json').read_bytes())
        self.assertIn('SYNTHETIC_RECONSTRUCT',timing['root_error'])
        self.assertTrue(any('SYNTHETIC_EXPORT' in e for e in timing['export_errors']))

    def test_summary_contradiction_stops_successive_phases(self):
        def contradictory(command,**kw):
            self.fake_run(command,**kw); return dict(status='EXITED',returncode=7)
        self.supervise(contradictory)
        self.assertEqual(self.phases,['setup'])
        status=json.loads((self.op/'phase-status.json').read_bytes())
        self.assertIn('PARITY',status['failure'])

    @unittest.skipUnless(sys.platform=='linux','Hard process groups require existing Linux runtime')
    def test_real_child_nonzero_and_timeout_close_without_launching_probe(self):
        actual=supervision.run
        for label,program in [('CHILD_FAILURE','raise SystemExit(8)'),
                              ('HARD_DEADLINE','import time; time.sleep(60)')]:
            with self.subTest(status=label):
                if label=='HARD_DEADLINE':
                    self.root=self.base/label/'journal';self.root.parent.mkdir()
                    plan,_=panel_fixture();live.initialize(self.root,self.profile,plan)
                    self.cfg['journal']=str(self.root)
                self.cfg['attempt_id']='synthetic-real-'+label.lower()
                self.cfg['scratch']=str(self.base/('scratch-'+label))
                def child(command,**kw):
                    self.phases.append(command[command.index('--mode')+1])
                    if label=='HARD_DEADLINE':kw['deadline']=time.monotonic()+.3
                    return actual([sys.executable,'-I','-B','-c',program],**kw)
                with patch.object(supervision,'run',side_effect=child):
                    live._supervise(self.cfg,self.profile,time.monotonic())
                self.assertEqual(self.phases.pop(),'setup')
                receipt=json.loads((self.root.parent/'operations'/self.cfg['attempt_id']/'setup-supervisor.json').read_bytes())
                self.assertEqual(receipt['status'],label)
                self.assertTrue(supervision.process_group_closed(receipt))
                self.assertEqual(len(live.measured_jobs(self.root,self.profile)),len(list((self.root/'admissions').iterdir())))
                self.assertTrue(verify_archive(self.root.parent/(self.cfg['attempt_id']+'-operations.zip')))

    @unittest.skipUnless(sys.platform=='linux','Hard process groups require existing Linux runtime')
    def test_real_hard_supervised_stdlib_children_through_production_parent(self):
        actual=supervision.run
        def child(command,**kw):
            phase=command[command.index('--mode')+1]; self.phases.append(phase)
            program='print("SYNTHETIC_STDLIB_CHILD", flush=True)'
            if phase=='worker':program+='; import os; os.write('+str(kw['pass_fds'][0])+',b"1")'
            return actual([sys.executable,'-I','-B','-c',program],**kw)
        # Real timer, guardian, kill/reap, /proc observation, compact serialization,
        # orchestration, closure, measured_jobs, reconstruct and both exports.
        with patch.object(supervision,'run',side_effect=child):
            panel,ledger=live._supervise(self.cfg,self.profile,time.monotonic())
        self.assertEqual(self.phases,['setup','probe','worker'])
        self.assertEqual(len(panel.projection.cases),80)
        self.assertEqual(live.reconstruct(self.root,self.profile)[1],ledger)
        self.assertTrue(verify_archive(self.base/'synthetic-composition-operations.zip'))
        self.assertTrue((self.base/'synthetic-composition-journal.zip').exists())

    @unittest.skipUnless(sys.platform=='linux','Real ITIMER_REAL and renameat2 require existing Linux runtime')
    def test_real_linux_worker_load_allows_inner_parent_deadline_and_signals_ready(self):
        from safeshift.fulltrain import ct1_native, ct1_smoke, gpu_driver
        from scripts import run_ct1_native_pilot as common
        plan,_=panel_fixture()
        slots=live.admit(plan,plan_sha256=sha256(plan),source_commit=SOURCE)
        env_raw=json_bytes({'rows':[dict(case_id=s.case_id,arm=s.arm,total=100,grid=[[1,2,2]]) for s in slots]})
        profile={**self.profile,'envelope_sha256':sha256(env_raw),'qualification_scope':'ONE_JOB_FIRST_IMAGE_THREE_ADF_ONLY',
                 'qualification_release_sha256':'e'*64}
        journal=self.base/'worker-journal'; live.initialize(journal,profile,plan)
        envelope=self.base/'envelope.json'; envelope.write_bytes(env_raw)
        op=self.base/'worker-op'; op.mkdir(); scratch=self.base/'worker-scratch'; scratch.mkdir()
        from safeshift.fulltrain.ct1_run import publish_slot
        publish_slot(op/'qualification-filesystem.json',dict(proofs=[{'atomic_noreplace':'PASS'}]*2,model_calls=0))
        for p in ('setup','probe'):write(op/(p+'-supervisor.json'),record())
        cfg=dict(mode='qualification',journal=str(journal),repo=str(ROOT),operation=str(op),scratch=str(scratch),
                 envelope=str(envelope),drivers=['580.178.04'],checkpoint='SYNTHETIC_NO_WEIGHTS',
                 attempt_id='ct1-qualification-0123456789ab',images='SYNTHETIC_NO_IMAGES')
        timer_scopes=[]
        @contextmanager
        def fake_verified(checkpoint,repo,root,deadline):
            # Real Linux supervision.parent_deadline scopes as used by ct1_smoke.verified/ct1_direct.
            with supervision.parent_deadline(deadline,'ct1_direct_ram_admission'):
                timer_scopes.append('ram')
            with supervision.parent_deadline(deadline,'ct1_direct_read'):
                timer_scopes.append('read')
            yield object()
            with supervision.parent_deadline(deadline,'ct1_direct_receipt'):
                timer_scopes.append('receipt')
        def init(backend,*a,**kw):
            kw['before_load']()
            with kw['verified_load']():
                pass
            backend.config=SimpleNamespace(to_dict=lambda:{}); backend.cleanup_error=None
        r,w=os.pipe()
        try:
            with patch.object(common,'admit_model_load'), patch.object(gpu_driver,'bind'), \
                    patch.object(ct1_smoke,'verified',side_effect=fake_verified), \
                    patch.object(ct1_smoke,'validate_load'), \
                    patch.object(ct1_native.Backend,'__init__',init), \
                    patch.object(ct1_native.Backend,'input_device'), \
                    patch.object(ct1_native.Backend,'record_memory',return_value={'synthetic':True}), \
                    patch.object(live.control,'_capture_slot',return_value=True) as capture:
                qual._phase('worker',cfg,profile,time.monotonic()+60,w,time.monotonic()+30)
            self.assertEqual(os.read(r,1),b'1')
            with self.assertRaises(OSError):os.fstat(w)
            self.assertEqual(timer_scopes,['ram','read','receipt'])
            self.assertEqual(capture.call_count,3)
            self.assertTrue((op/'model-loaded.json').exists())
        finally:
            os.close(r)


if __name__=='__main__':unittest.main()
