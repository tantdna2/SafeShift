"""Synthetic CPU process receipts; no image/model/GPU execution."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from safeshift.data.saved_reports import json_bytes,sha256
from safeshift.fulltrain.ct1_run import publish_slot
from safeshift.fulltrain import ct1_development_live as live


def closed(code=0):
    return dict(schema='fresh-process-supervision-v1',status='EXITED' if code==0 else 'CHILD_FAILURE',returncode=code,
                group_kill_sent=True,group_exit=dict(status='NO_LIVE_MEMBERS',members=[]))


class SyntheticComposition(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/'journal';self.root.mkdir()
        self.profile=dict(source_commit='a'*40,plan_sha256='b'*64,
                          implementation_sha256='c'*64,envelope_sha256='d'*64)
        publish_slot(self.root/'binding.json',live.binding(self.profile))
        self.now=101.;self.events=[]

    def launch(self,phase,cutoff,ready_by,op):
        self.events.append((phase,self.now,cutoff,ready_by))
        self.assertFalse((self.root/'admissions/001/closure.json').exists())
        self.now+=10
        receipt=closed();publish_slot(op/(phase+'-supervisor.json'),receipt)
        return receipt

    def run_job(self,mode='development',attempt='synthetic-one',launch=None):
        with patch.object(live,'journal_state',return_value=()),patch.object(live,'reconstruct',return_value=('panel',b'ledger')):
            return live._orchestrate(self.root,self.profile,attempt_id=attempt,mode=mode,cell_started=100,
                                     launch=launch or self.launch,clock=lambda:self.now)

    def test_exact_phase_choreography_and_measured_wall(self):
        self.assertEqual(self.run_job(),('panel',b'ledger'))
        self.assertEqual([e[0] for e in self.events],['setup','probe','worker'])
        end=json.loads((self.root/'admissions/001/closure.json').read_bytes())
        self.assertEqual(end['wall_ms'],31000)
        self.assertEqual(set(end['process_receipts_sha256']),{'setup','probe','worker'})
        self.assertLessEqual(self.events[0][2],701)
        self.assertLessEqual(self.events[1][2],351)
        self.assertEqual(self.events[2][2],5375)

    def test_failure_closes_measured_job_but_stops_phases(self):
        def failed(phase,cutoff,ready,op):
            self.now+=7;receipt=closed(12);publish_slot(op/(phase+'-supervisor.json'),receipt);return receipt
        self.run_job(launch=failed)
        self.assertEqual(json.loads((self.root/'admissions/001/closure.json').read_bytes())['wall_ms'],8000)
        self.assertFalse((self.root.parent/'operations/synthetic-one/probe-supervisor.json').exists())

    def test_unknown_and_missing_exit_leave_immutable_reservation(self):
        def unknown(phase,cutoff,ready,op):
            receipt=closed();receipt['group_exit']['status']='UNKNOWN'
            publish_slot(op/(phase+'-supervisor.json'),receipt);return receipt
        with self.assertRaisesRegex(RuntimeError,'UNKNOWN_EXIT'):self.run_job(launch=unknown)
        reservation=(self.root/'admissions/001/reservation.json').read_bytes()
        with self.assertRaisesRegex(ValueError,'UNCLOSED'):self.run_job(attempt='synthetic-two')
        self.assertEqual(reservation,(self.root/'admissions/001/reservation.json').read_bytes())
        self.assertFalse((self.root/'admissions/001/closure.json').exists())

    def test_qualification_counts_toward_four_jobs(self):
        def launch(phase,cutoff,ready,op):
            self.now+=1;receipt=closed();publish_slot(op/(phase+'-supervisor.json'),receipt);return receipt
        for i in range(4):self.run_job(mode='qualification' if i==0 else 'development',attempt=f'synthetic-{i}',launch=launch)
        with self.assertRaisesRegex(ValueError,'CAP'):self.run_job(attempt='synthetic-five',launch=launch)

    def test_public_cli_stops_before_config_or_native_import(self):
        with patch.object(live,'_phase') as phase,patch.object(live,'_supervise') as supervisor:
            for mode in ('setup','probe','worker','qualification','development','continuation','finalize'):
                with self.assertRaisesRegex(PermissionError,'NOT_GRANTED'):
                    live.main(['--mode',mode,'--profile','does-not-exist','--config','does-not-exist'])
            phase.assert_not_called();supervisor.assert_not_called()

    def test_envelope_mismatch_before_any_call(self):
        with self.assertRaisesRegex(ValueError,'ENVELOPE_240'):
            raw=json_bytes(dict(rows=[]))
            live.envelope({**self.profile,'envelope_sha256':sha256(raw)},raw,())

    def test_native_identity_cannot_use_cpu_binding(self):
        with patch.object(live,'binding',return_value={'different':True}):
            with self.assertRaisesRegex(ValueError,'NATIVE_IDENTITY'):live.journal_state(self.root,self.profile)

    def test_runtime_marker_does_not_confuse_tracked_source_config(self):
        from safeshift.evaluation.ct1_development_release import unique_marker
        source=self.root.parent/'source/configs';source.mkdir(parents=True)
        runtime=self.root.parent/'runtime';runtime.mkdir()
        for folder in (source,runtime):(folder/'ct1_cpu_runtime.json').write_text('{}')
        (runtime/'ct1-cpu-runtime-base64.bin').write_bytes(b'SYNTHETIC-TRANSPORT')
        self.assertEqual(unique_marker(self.root.parent,'ct1_cpu_runtime.json',
            sibling='ct1-cpu-runtime-base64.bin').parent,runtime)

    def test_real_empty_journal_replay_transport_and_no_overwrite(self):
        from tests.test_ct1_successor import panel_fixture,SOURCE
        from safeshift.fulltrain.ct1_development_custody import export_journal,restore_journal
        plan,_=panel_fixture();profile={**self.profile,'source_commit':SOURCE,'plan_sha256':sha256(plan)}
        root=self.root.parent/'native';live.initialize(root,profile,plan)
        def launch(phase,cutoff,ready,op):
            self.now+=1;receipt=closed();publish_slot(op/(phase+'-supervisor.json'),receipt);return receipt
        panel,ledger=live._orchestrate(root,profile,attempt_id='synthetic-real',mode='development',
                                      cell_started=100,clock=lambda:self.now,launch=launch)
        self.assertEqual(len(panel.projection.cases),80)
        archive=root.parent/'journal.zip';digest=export_journal(root,profile,archive)
        collection=json_bytes(dict(schema='ct1-development-collection-v2',archive_sha256=digest,
            profile_sha256=sha256(json_bytes(profile)),terminal_status='COMPLETE',old_session_stopped=True))
        target=root.parent/'restored'
        restore_journal(archive,digest,target,profile,collection,sha256(collection))
        self.assertEqual(live.reconstruct(target,profile)[1],ledger)
        self.assertEqual(len(list((target/'calls').iterdir())),240)
        self.assertFalse((target/'operations').exists())
        with self.assertRaises(FileExistsError):restore_journal(archive,digest,target,profile,collection,sha256(collection))
        with self.assertRaises(ValueError):restore_journal(archive,'e'*64,root.parent/'bad',profile,collection,sha256(collection))
        collection=json_bytes({**json.loads(collection),'old_session_stopped':False})
        with self.assertRaisesRegex(ValueError,'TERMINAL'):
            restore_journal(archive,digest,root.parent/'bad2',profile,collection,sha256(collection))
        # A self-consistent outer SHA cannot admit a traversal or changed replay.
        from zipfile import ZipFile
        with ZipFile(archive) as z:members={n:z.read(n) for n in z.namelist()}
        for name,mutate in [('escape',lambda m:m.update({'../outside.json':b'{}'})),
                            ('source',lambda m:m.update({'binding.json':json_bytes({'wrong':'source'})})),
                            ('replay',lambda m:m.update({'transport.json':json_bytes({**json.loads(m['transport.json']),'ledger_sha256':'f'*64})}))]:
            changed=dict(members);mutate(changed);bad=root.parent/(name+'.zip')
            with ZipFile(bad,'w') as z:
                for key,value in changed.items():z.writestr(key,value)
            seal=sha256(bad.read_bytes())
            collected=json_bytes(dict(schema='ct1-development-collection-v2',archive_sha256=seal,
                profile_sha256=sha256(json_bytes(profile)),terminal_status='ERROR',old_session_stopped=True))
            with self.assertRaises(ValueError):
                restore_journal(bad,seal,root.parent/('bad-'+name),profile,collected,sha256(collected))

    def test_capture_durable_tokens_and_raw_before_cleanup_interrupt(self):
        from tests.test_ct1_successor import panel_fixture,SOURCE
        from safeshift.fulltrain.ct1_native import Backend
        from safeshift.evaluation.ct1_successor_contract import checked_contract
        from safeshift.fulltrain.ct1_development_controller import _capture_slot
        plan,_=panel_fixture();slots=live.admit(plan,plan_sha256=sha256(plan),source_commit=SOURCE)
        slot=slots[0];images=self.root.parent/'images';images.mkdir()
        raw=b'SYNTHETIC-NO-IMAGE-0';(images/(slot.case_id+'.png')).write_bytes(raw)
        backend=Backend.__new__(Backend);backend.prompts={a:b.decode() for a,b in checked_contract().prompts}
        backend.processor=object();backend.cleanup_error=None
        calls=self.root/'calls'
        def captured(payload,arm,begin,tokens):
            self.assertTrue((calls/'001/intent.json').exists())
            begin({'synthetic_capture':True});tokens(dict(input_ids=[1],returned_ids=[[1,2]],seconds=.001))
            self.assertTrue((calls/'001/tokens.json').exists())
            return dict(raw_text='{"safety_level":"Level04"}',new_tokens=1,eos=True,at_cap=False)
        def cleanup():
            self.assertTrue((calls/'001/raw.json').exists());raise RuntimeError('SYNTHETIC_INTERRUPT')
        with patch.object(backend,'generate',side_effect=captured),patch.object(backend,'finish_call',side_effect=cleanup):
            with self.assertRaisesRegex(RuntimeError,'SYNTHETIC_INTERRUPT'):
                _capture_slot(backend,calls,slot,'synthetic-capture',image_dir=images,
                    worker_deadline=__import__('time').monotonic()+700,expected_input={},request_root=self.root.parent/'requests')
        self.assertTrue((calls/'001/raw.json').exists());self.assertFalse((calls/'001/failure.json').exists())
        self.assertFalse((calls/'001/native-request.json').exists())
        self.assertEqual(live.control.pending_slots(slots,calls)[0].ordinal,2)

    def test_probe_one_locked_image_adf_no_full_panel_loop(self):
        from contextlib import nullcontext
        from types import SimpleNamespace
        from tests.test_ct1_successor import panel_fixture,SOURCE
        from safeshift.fulltrain import ct1_native,environment,gpu_driver,preflight,qwen,supervision
        plan,_=panel_fixture();slots=live.admit(plan,plan_sha256=sha256(plan),source_commit=SOURCE)
        images=self.root.parent/'images';images.mkdir()
        (images/(slots[0].case_id+'.png')).write_bytes(b'SYNTHETIC-NO-IMAGE-0')
        lookup={(s.case_id,s.arm):dict(total=100,grid=[[1,2,2]]) for s in slots}
        seen=[]
        class Tensor:
            shape=(1,100);device=SimpleNamespace(type='cpu')
            def __len__(self):return 1
            def tolist(self):return [[1,2,2]]
        class Processor:
            def apply_chat_template(self,*a,**kw):
                seen.append(a);return dict(input_ids=Tensor(),image_grid_thw=Tensor())
        cfg=dict(operation=str(self.root.parent/'op'),scratch=str(self.root.parent),repo=str(self.root.parent),
                 checkpoint='SYNTHETIC-NO-CHECKPOINT',drivers=['580.178.04'],images=str(images),lock={})
        with patch.object(environment,'resources',return_value={}),patch.object(environment,'software',return_value={}),\
                patch.object(environment,'cuda',return_value={}),patch.object(gpu_driver,'bind',return_value=None),\
                patch.object(gpu_driver,'hardware',return_value={}),patch.object(preflight,'storage_probe',return_value={}),\
                patch.object(qwen,'verify_snapshot',return_value={}),patch.object(qwen,'native_setup',return_value=(Processor(),None,None)),\
                patch.object(ct1_native,'image_from_bytes',return_value=nullcontext(object())) as opened,\
                patch.object(supervision,'parent_deadline',side_effect=lambda *a:nullcontext()):
            live._probe(cfg,self.profile,slots,lookup,1000)
        self.assertEqual(opened.call_count,1);self.assertEqual(len(seen),3)
        receipt=json.loads((Path(cfg['operation'])/'runtime-probe.json').read_bytes())
        self.assertEqual(receipt['images'],1);self.assertEqual(set(receipt['counts']),{'A','D','F'})
        self.assertEqual(receipt['model_calls'],0)

    def test_production_supervisor_composes_commands_ready_pipe_and_export(self):
        from contextlib import nullcontext
        import time
        from tests.test_ct1_successor import panel_fixture,SOURCE
        from safeshift.fulltrain import supervision
        plan,_=panel_fixture();profile={**self.profile,'source_commit':SOURCE,'plan_sha256':sha256(plan)}
        root=self.root.parent/'production-journal';live.initialize(root,profile,plan)
        cfg=dict(repo=str(self.root.parent),scratch=str(self.root.parent/'scratch'),journal=str(root),
                 attempt_id='synthetic-production',mode='development',profile='SYNTHETIC-PROFILE')
        phases=[]
        def supervise(command,**kwargs):
            phase=command[command.index('--mode')+1];phases.append(phase)
            self.assertIn('-I',command);self.assertIn('--profile',command)
            self.assertFalse((root/'admissions/001/closure.json').exists())
            if phase=='worker':
                self.assertIn('readiness',kwargs);self.assertEqual(len(kwargs['pass_fds']),1)
            from safeshift.pilot.artifacts import write
            receipt=closed();write(kwargs['receipt'],receipt)
            return {key:receipt[key] for key in ('status','returncode')}
        with patch.object(supervision,'run',side_effect=supervise),patch.object(live.os,'set_blocking',create=True),\
                patch.object(supervision,'parent_deadline',side_effect=lambda *a:nullcontext()):
            live._supervise(cfg,profile,time.monotonic())
        self.assertEqual(phases,['setup','probe','worker'])
        self.assertTrue((root.parent/'synthetic-production-journal.zip').exists())
        self.assertTrue((root.parent/'synthetic-production-operations.zip').exists())
        self.assertTrue((root.parent/'ct1-development-parent.v2.json').exists())

    def test_orphan_intent_keeps_first_job_attribution_after_continuation(self):
        from tests.test_ct1_successor import panel_fixture,SOURCE
        plan,_=panel_fixture();profile={**self.profile,'source_commit':SOURCE,'plan_sha256':sha256(plan)}
        root=self.root.parent/'orphan';live.initialize(root,profile,plan)
        (root/'calls/001'/('.intent.json.'+'a'*32+'.pending')).write_bytes(b'SYNTHETIC-PARTIAL')
        def launch(phase,cutoff,ready,op):
            self.now+=1;receipt=closed();publish_slot(op/(phase+'-supervisor.json'),receipt);return receipt
        for attempt in ('synthetic-first','synthetic-next'):
            _,ledger=live._orchestrate(root,profile,attempt_id=attempt,mode='development',
                cell_started=100,clock=lambda:self.now,launch=launch)
            row=json.loads(ledger)['records'][0]
            self.assertEqual(row['attempt_id'],'synthetic-first');self.assertTrue(row['consumed'])


if __name__=='__main__':unittest.main()
