"""No Kaggle submission or real checkpoint reads in these regressions."""

import ast
import base64
import builtins
from contextlib import nullcontext
from gzip import GzipFile
from hashlib import sha256
from io import BytesIO, StringIO
import json
import mmap
import os
from pathlib import Path
import signal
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
                  patch.object(diagnostic.supervision, "parent_deadline", side_effect=lambda *_: nullcontext()),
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

    def test_unverified_group_keeps_loose_evidence_and_stops(self):
        with TemporaryDirectory() as temp:
            out = Path(temp).resolve()
            args = SimpleNamespace(out=out, scratch=out, start=time.monotonic())
            with (patch.object(diagnostic, "preflight", return_value=(out, out)),
                  patch.object(diagnostic.supervision, "parent_deadline", side_effect=lambda *_: nullcontext()),
                  patch.object(diagnostic.supervision, "run",
                               side_effect=RuntimeError("SUPERVISED_PROCESS_GROUP_CLEANUP_UNVERIFIED")) as launch,
                  patch.object(diagnostic.supervision, "seal_supervisor") as export):
                diagnostic.supervise(args)
            outcome = parity.read_json(out / "status.json")
            self.assertEqual(outcome["status"], "BLOCKED")
            self.assertEqual(outcome["export_policy"], "LOOSE_UNVERIFIED_GROUP")
            self.assertFalse(outcome["process_groups_closed"])
            self.assertEqual(launch.call_count, 1)
            self.assertFalse(export.called)

    @unittest.skipUnless(sys.platform == "linux", "Linux deadline and process groups")
    def test_bootstrap_timer_covers_first_mkdir(self):
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            code = compile(builder.BOOTSTRAP.replace('"/kaggle/working"', repr(str(root))), "bootstrap", "exec")
            context = {"CAPSULE_SHA": "a" * 64, "time": time, "started": time.monotonic() - 39.7}
            prior = signal.getsignal(signal.SIGALRM)
            with (patch.object(Path, "mkdir", side_effect=lambda **_: time.sleep(2)),
                  self.assertRaisesRegex(TimeoutError, "CT1_CPU_CELL_BOOTSTRAP")):
                exec(code, context)
            self.assertEqual(signal.getitimer(signal.ITIMER_REAL), (0, 0))
            self.assertEqual(signal.getsignal(signal.SIGALRM), prior)
            self.assertEqual(list(root.iterdir()), [])

    @unittest.skipUnless(sys.platform == "linux", "Linux SIGALRM")
    def test_bootstrap_timer_covers_source_imports(self):
        code = compile(builder.BOOTSTRAP, "bootstrap", "exec")
        original_import = builtins.__import__
        context = {"time": time, "started": time.monotonic() - 39.7}

        def stalled(name, *args, **kwargs):
            if name == "base64":
                time.sleep(2)
            return original_import(name, *args, **kwargs)

        with (patch.object(builtins, "__import__", side_effect=stalled),
              self.assertRaisesRegex(TimeoutError, "CT1_CPU_CELL_BOOTSTRAP")):
            exec(code, context)
        self.assertEqual(signal.getitimer(signal.ITIMER_REAL), (0, 0))
        self.assertFalse(context["created"])

    @unittest.skipUnless(sys.platform == "linux", "Linux deadline and process groups")
    def test_verified_setup_timeout_seals_blocked_zip(self):
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            out = root / "evidence"
            out.mkdir()
            args = SimpleNamespace(out=out, scratch=root, start=time.monotonic())
            supervisor = diagnostic.supervision.run

            def stalled(_, **kwargs):
                return supervisor([sys.executable, "-c", "import time; time.sleep(20)"], **kwargs)

            with (patch.object(diagnostic, "preflight", return_value=(out, out)),
                  patch.object(diagnostic, "SETUP_CUTOFF", 1),
                  patch.object(diagnostic.supervision, "run", side_effect=stalled)):
                diagnostic.supervise(args)
            status = parity.read_json(out / "status.json")
            self.assertEqual(status["error"], "SUPERVISED_HARD_DEADLINE")
            self.assertTrue(status["process_groups_closed"])
            self.assertTrue(out.with_suffix(".zip").is_file())
            self.assertTrue(Path(str(out.with_suffix(".zip")) + ".sha256.json").is_file())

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
            with (patch.object(builder, "NOTEBOOK_BYTE_LIMIT", len(first) - 1),
                  self.assertRaisesRegex(ValueError, "KAGGLE_NOTEBOOK_SIZE")):
                builder.render("1" * 40, oracle)
        document = json.loads(first)
        sealed = "".join(document["cells"][1]["source"])
        self.assertIn(capsule_sha, sealed)
        self.assertIn("started = time.monotonic()", sealed)
        commands = "".join(document["cells"][-1]["source"])
        assignment = ast.parse("".join(document["cells"][2]["source"])).body[0]
        encoded = ast.literal_eval(assignment.value)
        unpack = next(node for node in ast.parse(commands).body
                      if isinstance(node, ast.FunctionDef) and node.name == "unpack")
        namespace = {"base64": base64, "BytesIO": BytesIO, "GzipFile": GzipFile,
                     "hashlib": SimpleNamespace(sha256=sha256)}
        exec(compile(ast.Module(body=[unpack], type_ignores=[]), "unpack", "exec"), namespace)
        decode = namespace["unpack"]
        self.assertEqual(decode(encoded, sha256(oracle).hexdigest(), 1024, compressed=True), oracle)
        with self.assertRaisesRegex(AssertionError, "DIAGNOSTIC_SEAL"):
            decode(encoded, "0" * 64, 1024, compressed=True)
        with self.assertRaisesRegex(AssertionError, "DIAGNOSTIC_SEAL"):
            bomb = BytesIO()
            with GzipFile(fileobj=bomb, mode="wb", mtime=0) as stream:
                stream.write(b" " * 2048)
            decode(base64.b64encode(bomb.getvalue()).decode(), "0" * 64, 1024, compressed=True)
        self.assertIn("started + 1190", commands)
        self.assertLess(commands.index('arm(started + 40, "BOOTSTRAP")'), commands.index("import base64"))
        self.assertIn("controller.supervise", commands)
        self.assertNotIn("subprocess.run", commands)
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
