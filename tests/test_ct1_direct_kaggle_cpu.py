"""No Kaggle submission or real checkpoint reads in these regressions."""

from hashlib import sha256
from io import BytesIO, StringIO
import json
import mmap
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from scripts import build_ct1_direct_kaggle_cpu as builder
from scripts import run_ct1_direct_kaggle_cpu as diagnostic
from scripts import verify_ct1_direct_cpu as parity


class DirectCPUDiagnosticTests(unittest.TestCase):
    def test_two_attachments_and_reject_any_extra(self):
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            declaration = diagnostic.qwen.reference(diagnostic.REPO)["model"]
            ancestor = root / "datasets" / "nguynanhtn"
            snapshot = ancestor / diagnostic.SLUGS[0] / declaration["revision"]
            snapshot.mkdir(parents=True)
            software = ancestor / diagnostic.SLUGS[1]
            software.mkdir()
            with (patch.object(os, "ST_RDONLY", 1, create=True),
                  patch.object(os, "statvfs", return_value=SimpleNamespace(f_flag=1), create=True)):
                self.assertEqual(diagnostic.attach(root), (snapshot, software))
                (ancestor / "ct1-train48").mkdir()
                with self.assertRaisesRegex(ValueError, "INPUT_LAYOUT"):
                    diagnostic.attach(root)

    def test_early_ram_stop_is_exported_before_setup(self):
        with TemporaryDirectory() as temp:
            out = Path(temp).resolve()
            args = SimpleNamespace(out=out, scratch=out, start=time.monotonic(), inputs=out,
                                   commit="a" * 40, capsule="b" * 64)
            with (patch.object(diagnostic, "cpu_vm"),
                  patch.object(diagnostic, "attach", return_value=(out, out)),
                  patch.object(diagnostic, "mounts", return_value={}),
                  patch.object(os, "sched_getaffinity", return_value={0}, create=True),
                  patch.object(diagnostic.memory, "ct1_ram_gate", side_effect=ValueError("HOST_OR_CGROUP_RAM")),
                  patch.object(diagnostic.supervision, "run") as launched,
                  patch.object(diagnostic.supervision, "seal_supervisor") as export):
                diagnostic.supervise(args)
            self.assertFalse(launched.called)
            self.assertEqual(export.call_args.args, (out, args.start + 1170))
            outcome = parity.read_json(out / "status.json")
            self.assertEqual((outcome["status"], outcome["error"]), ("BLOCKED", "HOST_OR_CGROUP_RAM"))
            self.assertFalse(outcome["automatic_retry"])
            self.assertFalse(outcome["native_release"])
            self.assertEqual(outcome["model_calls"], 0)

    def test_notebook_reproducible_and_rejects_wrong_oracle(self):
        oracle = b'{"tensors": {}}'
        capsule = BytesIO()
        with ZipFile(capsule, "w") as bundle:
            for path in builder.PATHS[1:]:
                bundle.writestr(path, "")
        with (patch.object(builder, "ORACLE_SHA", sha256(oracle).hexdigest()),
              patch.object(builder.subprocess, "check_output", return_value=capsule.getvalue())):
            first, capsule_sha = builder.render("1" * 40, oracle)
            self.assertEqual(first, builder.render("1" * 40, oracle)[0])
            with self.assertRaisesRegex(ValueError, "ORACLE_SHA"):
                builder.render("1" * 40, oracle + b" ")
        document = json.loads(first)
        sealed = "".join(document["cells"][1]["source"])
        self.assertIn(capsule_sha, sealed)
        commands = "".join(document["cells"][2]["source"])
        self.assertIn("started + 1190", commands)
        self.assertIn("CUDA_VISIBLE_DEVICES", commands)
        self.assertNotIn("submit", commands)

    def test_comparison_rejects_a_difference_in_cast_bits(self):
        def receipt(tensor):
            return {"tensors": {"k": {"bf16_sha256": "a", "fp16_sha256": tensor}},
                    "files": {"f": {"accounting": {"tensor_bytes": 3, "header_bytes": 5}}},
                    "telemetry": {"io": {"verify": {"f": {"returned": 16, "requested": 16}}}, "buffer_bytes": 8},
                    "verification_seconds": 1, "timing": {"read_seconds": 1},
                    "overlap": {"max_managed_temporary_bytes": 16}}

        with patch.object(parity, "COUNT", 1):
            self.assertEqual(parity.compare(receipt("b"), receipt("b"))["status"], "PASS")
            self.assertEqual(parity.compare(receipt("b"), receipt("c"))["mismatched_keys"], ["k"])

    @unittest.skipUnless(sys.platform == "linux", "actual Linux O_DIRECT syscall")
    def test_trace_checks_alignment_direct_and_descriptor(self):
        with TemporaryDirectory() as temp:
            path = Path(temp).resolve() / "weights.safetensors"
            path.write_bytes(b"C" * mmap.PAGESIZE)
            lock = {"snapshot_files": [{"path": path.name, "size_bytes": mmap.PAGESIZE}]}
            with (patch.object(diagnostic.qwen, "reference", return_value=lock),
                  (path.parent / "trace").open("x", encoding="utf-8") as read_log,
                  mmap.mmap(-1, mmap.PAGESIZE) as aligned):
                trace = diagnostic.Trace(path.parent, read_log, StringIO())
                flags = os.O_DIRECT | os.O_RDONLY
                with self.assertRaisesRegex(ValueError, "SHARD_OPEN"):
                    trace.audit("open", (str(path), None, os.O_RDONLY))
                trace.audit("open", (str(path), None, flags))
                fd = os.open(path, flags)
                try:
                    with memoryview(aligned) as view, patch.object(trace, "observe"):
                        self.assertEqual(trace.preadv(fd, [view], 0), mmap.PAGESIZE)
                        self.assertEqual(bytes(view), b"C" * mmap.PAGESIZE)
                        with self.assertRaisesRegex(ValueError, "ALIGNMENT"):
                            trace.preadv(fd, [view], 1)
                        second = os.open(path, flags)
                        try:
                            with self.assertRaisesRegex(ValueError, "DESCRIPTOR_CHANGED"):
                                trace.preadv(second, [view], 0)
                        finally:
                            os.close(second)
                finally:
                    os.close(fd)


if __name__ == "__main__":
    unittest.main()
