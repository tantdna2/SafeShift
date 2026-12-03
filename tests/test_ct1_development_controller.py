"""Small synthetic CPU control tests; no native model, real GT or images."""
from dataclasses import dataclass
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from safeshift.pilot.artifacts import write

from safeshift.fulltrain.ct1_development_controller import (
    deadlines,reserve_job,close_job,pending_slots,reserve_slot,native_entrypoint,
    CheckedProcessor,supervised_phase)


@dataclass
class SyntheticSlot:
    ordinal:int
    case_id:str='p-synthetic'


class DevelopmentControls(unittest.TestCase):
    def test_deadline_includes_preflight_and_export(self):
        self.assertEqual(deadlines(100,200)['job'],5500)
        self.assertEqual(deadlines(100,200)['worker'],5375)
        for start,now in ((100,99),(100,5375),(float('nan'),200),(100,float('inf'))):
            with self.assertRaises(ValueError):deadlines(start,now)

    def test_reservation_blocks_unknown_exit_and_no_refund(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'journal';binding='a'*64
            for i in range(4):
                folder,_=reserve_job(root,attempt_id=f'synthetic-{i}',mode='qualification' if i==0 else 'development',
                    binding_sha256=binding,cell_started=100+i*6000,now=101+i*6000)
                original=(folder/'reservation.json').read_bytes()
                with self.assertRaisesRegex(ValueError,'UNCLOSED|CAP'):
                    reserve_job(root,attempt_id='other',mode='development',binding_sha256=binding,cell_started=100,now=101)
                with self.assertRaises(ValueError):
                    close_job(folder,now=200+i*6000,process_receipts={'worker':{'status':'UNKNOWN'}})
                receipt=dict(schema='fresh-process-supervision-v1',status='EXITED',returncode=0,
                    group_kill_sent=True,group_exit=dict(status='NO_LIVE_MEMBERS',members=[]))
                write(root.parent/'operations'/f'synthetic-{i}'/'worker-supervisor.json',receipt)
                close_job(folder,now=200+i*6000,process_receipts={'worker':receipt})
                self.assertEqual(original,(folder/'reservation.json').read_bytes())
            with self.assertRaisesRegex(ValueError,'CAP'):
                reserve_job(root,attempt_id='fifth',mode='qualification',binding_sha256=binding,cell_started=25000,now=25001)

    def test_one_based_orphan_consumption_and_reserve(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);slots=[SyntheticSlot(1),SyntheticSlot(2)]
            self.assertEqual(len(pending_slots(slots,root)),2)
            self.assertIsNone(reserve_slot(root,slots[0],'synthetic',now=100,worker_deadline=699))
            sample=reserve_slot(root,slots[0],'synthetic',now=100,worker_deadline=700)
            self.assertTrue((sample/'intent.json').exists())
            self.assertEqual(pending_slots(slots,root),(slots[1],))
            with self.assertRaisesRegex(ValueError,'NO_RETRY'):
                reserve_slot(root,slots[0],'synthetic',now=100,worker_deadline=700)
            (root/'002').mkdir();(root/'002/.intent.json.synthetic.pending').write_bytes(b'partial')
            self.assertEqual(pending_slots(slots,root),())
            with self.assertRaises(ValueError):pending_slots([SyntheticSlot(0)],root)

    def test_native_authority_stays_closed(self):
        with self.assertRaisesRegex(PermissionError,'NOT_GRANTED'):
            native_entrypoint(approved=True,grant={'approved':True})

    def test_processor_envelope_mismatch_and_arguments_fail_closed(self):
        from types import SimpleNamespace
        class Tensor:
            def __init__(self,shape,value=None):self.shape=shape;self.value=value;self.device=SimpleNamespace(type='cpu')
            def tolist(self):return self.value
        class Processor:
            def apply_chat_template(self,*a,**k):
                return dict(input_ids=Tensor((1,123)),image_grid_thw=Tensor((1,3),[[1,14,14]]))
        wrapper=CheckedProcessor(Processor(),dict(total=123,grid=[[1,14,14]]))
        kwargs=dict(truncation=False,tokenize=True,return_tensors='pt',add_generation_prompt=True)
        self.assertEqual(wrapper.apply_chat_template([],**kwargs)['input_ids'].shape,(1,123))
        with self.assertRaises(ValueError):wrapper.apply_chat_template([],**{**kwargs,'truncation':True})
        wrapper.expected['total']=124
        with self.assertRaises(ValueError):wrapper.apply_chat_template([],**kwargs)

    def test_supervisor_uses_existing_group_closure_and_no_retry(self):
        receipt=dict(schema='fresh-process-supervision-v1',status='EXITED',returncode=0,
            group_kill_sent=True,group_exit=dict(status='NO_LIVE_MEMBERS',members=[]))
        def supervise(command,**kw):
            write(kw['receipt'],receipt)
            return {key:receipt[key] for key in ('status','returncode')}
        with tempfile.TemporaryDirectory() as tmp,patch('safeshift.fulltrain.supervision.run',side_effect=supervise) as run:
            supervised_phase(['synthetic-command'],repo=Path(tmp),env={},cutoff=123,
                output=Path(tmp),phase='worker')
            self.assertEqual(run.call_count,1)
            self.assertEqual(run.call_args.kwargs['deadline'],123)
            receipt['group_exit']['status']='UNKNOWN'
            (Path(tmp)/'worker-supervisor.json').unlink()  # Own synthetic fixture only.
            with self.assertRaisesRegex(RuntimeError,'UNCLOSED'):
                supervised_phase(['synthetic-command'],repo=Path(tmp),env={},cutoff=123,
                    output=Path(tmp),phase='worker')


if __name__=='__main__':unittest.main()
