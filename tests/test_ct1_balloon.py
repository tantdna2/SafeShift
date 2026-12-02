"""Synthetic admission tests; no images, checkpoint I/O, model or GPU."""
from contextlib import nullcontext
from copy import deepcopy
import json
import mmap
import os
from pathlib import Path
import sys
import time
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from safeshift.fulltrain.ct1_balloon import BalloonRecovery, sample
from scripts import run_ct1_direct_kaggle_cpu as direct

GIB=2**30


class Clock:
    def __init__(self):
        self.now=100.0
        self.sleeps=[]
    def __call__(self):
        return self.now
    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now+=seconds


def measured(clock, host=15*GIB, balloon=4*GIB, free=20*GIB):
    return {"begin_monotonic":clock(),"end_monotonic":clock(),"balloon_bytes":balloon,
        "memory":{"available_bytes":min(host,free),"host_mem_available_bytes":host,
            "meminfo_bytes":{"MemTotal":32*GIB,"Balloon":balloon},
            "cgroups":{"memory.max":{"limit_bytes":30*GIB,"usage_bytes":30*GIB-free,"remaining_bytes":free}}},
        "oom_events":{"memory.max":{"oom":0,"oom_kill":0}}}


def recovery(clock, values):
    records=[]
    def probe():
        item=values.pop(0) if len(values)>1 else values[0]
        return item() if callable(item) else deepcopy(item)
    policy=BalloonRecovery(16*GIB, records.append, probe=probe, clock=clock, sleep=clock.sleep,
                           timer=lambda *_:nullcontext())
    return policy,records


class BalloonAdmissionTests(unittest.TestCase):
    def test_transient_pressure_admits_exact_floor_without_balloon_credit(self):
        c=Clock()
        p,rows=recovery(c,[lambda:measured(c),lambda:measured(c,host=16*GIB,balloon=0)])
        result=p.admit(200,"io")
        self.assertEqual(result["memory"]["available_bytes"],16*GIB)
        self.assertEqual(c.sleeps,[1.0])
        self.assertEqual([r["decision"] for r in rows],["WAIT","ADMIT"])
        self.assertFalse(rows[-1]["balloon_is_usable_ram"])

    def test_persistent_pressure_and_repeated_episodes_share_one_30_second_budget(self):
        c=Clock()
        values=[lambda:measured(c)]*12+[lambda:measured(c,host=16*GIB)]
        p,rows=recovery(c,values)
        self.assertIsNotNone(p.admit(200,"before-cast"))
        first=p.spent_seconds
        p.probe=lambda:measured(c)
        self.assertIsNone(p.admit(200,"io"))
        self.assertLessEqual(p.spent_seconds,30)
        self.assertGreater(first,0)
        self.assertLessEqual(sum(c.sleeps),30)
        self.assertEqual(rows[-1]["decision"],"DENY")
        before=len(c.sleeps)
        self.assertIsNone(p.admit(200,"io"))
        self.assertEqual(len(c.sleeps),before)

    def test_missing_deadline_reserve_and_phase_deadline_are_finite(self):
        for deadline in (None,100,100.5,float("nan"),float("inf"),"invalid",{},True):
            c=Clock()
            p,rows=recovery(c,[lambda:measured(c)])
            self.assertIsNone(p.admit(deadline,"io"))
            self.assertEqual(c.sleeps,[])
            self.assertEqual(rows[-1]["reason"],"NO_DEADLINE_RESERVE")
        c=Clock()
        p,rows=recovery(c,[lambda:measured(c)])
        self.assertIsNone(p.admit(103,"io"))
        self.assertLess(c(),103)
        self.assertEqual(rows[-1]["reason"],"DEADLINE_RESERVE")

    def test_invalid_missing_stale_cgroup_oom_or_balloon_fail_without_sleep(self):
        c=Clock()
        cases=[]
        for value in (0,-1,None,True):
            item=measured(c)
            item["balloon_bytes"]=value
            cases.append(item)
        item=measured(c); del item["balloon_bytes"]; cases.append(item)
        item=measured(c,free=15*GIB); cases.append(item)
        item=measured(c); item["oom_events"]["memory.max"]["oom"]=1; cases.append(item)
        item=measured(c); item["oom_events"]={}; cases.append(item)
        item=measured(c); item["begin_monotonic"]=98; cases.append(item)
        item=measured(c); item["memory"]["available_bytes"]=25*GIB; cases.append(item)
        for total in (None,0,-1,True,14*GIB):
            item=measured(c); item["memory"]["meminfo_bytes"]["MemTotal"]=total; cases.append(item)
        item=measured(c,balloon=33*GIB); cases.append(item)
        item=measured(c); del item["memory"]["meminfo_bytes"]["MemTotal"]; cases.append(item)
        item=measured(c); item["memory"]["cgroups"]["leaf/memory.max"]={"limit_bytes":30*GIB,"usage_bytes":16*GIB,"remaining_bytes":14*GIB}; item["oom_events"]["leaf/memory.max"]={"oom":0,"oom_kill":0}; item["memory"]["available_bytes"]=14*GIB; cases.append(item)
        for item in cases:
            with self.subTest(item=item):
                clock=Clock()
                p,rows=recovery(clock,[item])
                self.assertIsNone(p.admit(200,"io"))
                self.assertEqual(clock.sleeps,[])
                self.assertEqual(rows[-1]["decision"],"DENY")

    def test_bounded_proc_and_cgroup_sample_preserves_actual_operands(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            proc,cg=root/"meminfo",root/"cgroup"
            cg.mkdir()
            proc.write_text("MemTotal: 33554432 kB\nMemAvailable: 15728640 kB\nBalloon: 4194304 kB\n")
            (cg/"memory.max").write_text(str(30*GIB))
            (cg/"memory.current").write_text(str(10*GIB))
            (cg/"memory.events").write_text("oom 0\noom_kill 0\n")
            original=direct.environment.meminfo_bytes
            with patch.object(direct.environment,"meminfo_bytes",wraps=original) as read_meminfo:
                value=sample(proc,cg)
            read_meminfo.assert_called_once()
            self.assertEqual(value["memory"]["available_bytes"],15*GIB)
            self.assertEqual(value["balloon_bytes"],4*GIB)
            (cg/"memory.events").write_text("oom 0\noom 0\noom_kill 0\n")
            with self.assertRaisesRegex(ValueError,"EVENTS_INVALID"):
                sample(proc,cg)

    @unittest.skipUnless(sys.platform=="linux","actual SIGALRM deadline")
    def test_actual_timer_bounds_stalled_probe_and_leaves_no_alarm(self):
        import signal
        rows=[]
        def blocked_probe():
            time.sleep(2)
        policy=BalloonRecovery(16*GIB, rows.append, probe=blocked_probe)
        policy.TOTAL_SECONDS=0.2
        policy.RESERVE_SECONDS=0.04
        began=time.monotonic()
        self.assertIsNone(policy.admit(began+1,"io"))
        self.assertLess(time.monotonic()-began,0.5)
        self.assertEqual(rows[-1]["decision"],"DENY")
        self.assertEqual(signal.getitimer(signal.ITIMER_REAL),(0,0))

    @unittest.skipUnless(sys.platform=="linux","actual descriptor/direct-I/O context")
    def test_cpu_trace_blocked_admission_never_issues_checkpoint_read(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            reading={"available_bytes":15*GIB,"host_mem_available_bytes":15*GIB,
                     "cgroups":{"memory.max":{"remaining_bytes":20*GIB}}}
            snapshot={"status":"OBSERVED","cgroup":{"memory.events":{"oom":0,"oom_kill":0}}}
            path=root/"synthetic.safetensors"
            path.write_bytes(b"x"*8192)
            fd=os.open(path,os.O_RDONLY|os.O_DIRECT)
            with (patch.object(direct.os,"preadv",create=True) as syscall,
                  patch.object(direct.qwen,"reference",return_value={"snapshot_files":[{"path":path.name,"size_bytes":8192}]}),
                  patch.object(direct.environment,"host_memory",return_value=reading),
                  patch.object(direct.memory,"snapshot",return_value=snapshot),
                  (root/"reads").open("x") as reads,(root/"samples").open("x") as samples):
                trace=direct.Trace(root,reads,samples)
                trace.opens.add(path)
                try:
                    with mmap.mmap(-1,4096) as aligned:
                        with self.assertRaisesRegex(ValueError,"HOST_OR_CGROUP_RAM"):
                            trace.preadv(fd,[aligned],0)
                finally:
                    os.close(fd)
                syscall.assert_not_called()
            ledger=[json.loads(s) for s in (root/"balloon-admission.jsonl").read_text().splitlines()]
            self.assertEqual(ledger[-1]["reason"],"NO_DEADLINE_RESERVE")

    def test_wait_outside_tensor_read_is_charged_to_original_materialize_budget(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            c=Clock()
            reading=measured(c)["memory"]
            snapshot={"status":"OBSERVED","cgroup":{"memory.events":{"oom":0,"oom_kill":0}}}
            with (patch.object(direct.os,"preadv",create=True),patch.object(direct.time,"monotonic",side_effect=c),
                  patch.object(direct.environment,"host_memory",return_value=reading),
                  patch.object(direct.memory,"snapshot",return_value=snapshot),
                  (root/"reads").open("x") as reads,(root/"samples").open("x") as samples):
                trace=direct.Trace(root,reads,samples,deadline=200)
                trace.phase="materialize"
                trace.read_seconds=359
                def admitted(*_):
                    c.now+=2
                    trace.recovery.spent_seconds=2
                    return measured(c,host=16*GIB)
                with patch.object(trace.recovery,"admit",side_effect=admitted):
                    with self.assertRaisesRegex(ValueError,"CT1_CPU_ADMISSION_DEADLINE"):
                        trace.observe("before-materialize",key="synthetic",tensor_bytes=2)
                self.assertEqual(trace.outside_read_wait,2)


if __name__=="__main__":
    unittest.main()
