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
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from scripts import build_ct1_direct_kaggle_cpu as builder
from scripts import run_ct1_direct_kaggle_cpu as diagnostic
from scripts import verify_ct1_direct_cpu as parity
from safeshift import ct1_prebuilt


class DirectCPUDiagnosticTests(unittest.TestCase):
    def test_setup_preserves_original_timeout_when_cleanup_wait_also_times_out(self):
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            out, scratch = root / "out", root / "scratch"
            out.mkdir()
            scratch.mkdir()
            original = subprocess.TimeoutExpired("original-stage", 0.1)
            cleanup = subprocess.TimeoutExpired("cleanup-wait", 1)
            child = SimpleNamespace(pid=os.getpid(), returncode=None,
                                    wait=unittest.mock.Mock(side_effect=[original, cleanup]),
                                    kill=unittest.mock.Mock(side_effect=OSError("synthetic cleanup failure")))
            with (patch.object(diagnostic.ct1_prebuilt, "restore", return_value=(root / "python", {"python":"3.12.13", "zlib":"1.2.11"})),
                  patch.object(diagnostic.memory, "observe"),
                  patch.object(diagnostic.subprocess, "Popen", return_value=child)):
                with self.assertRaises(subprocess.TimeoutExpired) as error:
                    diagnostic.setup(out, scratch, root, root, time.monotonic()+5)
            self.assertIs(error.exception, original)
            events = [json.loads(s) for s in (out/"stage-events.jsonl").read_text().splitlines()]
            self.assertEqual([r["event"] for r in events],["start","exit"])

    def test_runtime_lock_and_transport_fail_closed(self):
        archive = BytesIO()
        with tarfile.open(fileobj=archive, mode="w:gz") as tar:
            item = tarfile.TarInfo("bin/python3.12")
            item.mode, item.size = 0o755, 4
            tar.addfile(item, BytesIO(b"test"))
        raw = archive.getvalue()
        transport = base64.b64encode(raw)
        pin = diagnostic.qwen.reference(diagnostic.REPO)
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            manifest = root / ct1_prebuilt.LOCK
            manifest.parent.mkdir(parents=True)
            lock = {
                "schema": ct1_prebuilt.SCHEMA, "python": "3.12.13", "zlib": "1.2.11",
                "python_source_sha256": pin["python_source"]["sha256"],
                "zlib_source_sha256": pin["zlib_source"]["sha256"],
                "base_image_sha256": "f" * 64, "glibc_min": [2, 35],
                "archive_sha256": sha256(raw).hexdigest(), "archive_bytes": len(raw),
                "transport_sha256": sha256(transport).hexdigest(), "transport_bytes": len(transport),
            }
            exact = json.dumps(lock).encode()
            manifest.write_bytes(exact)
            mount, runtime = root / "input", root / "runtime"
            mount.mkdir()
            runtime.mkdir()
            marker, payload = mount / ct1_prebuilt.MARKER, mount / ct1_prebuilt.TRANSPORT
            marker.write_bytes(exact)
            payload.write_bytes(transport)
            with (patch.object(diagnostic.qwen, "reference", return_value=pin),
                  patch.object(ct1_prebuilt, "require_abi", return_value=(2, 35))):
                marker.write_bytes(exact.replace(b"1.2.11", b"1.2.10"))
                with self.assertRaisesRegex(ValueError, "RUNTIME_INPUT_LOCK"):
                    ct1_prebuilt.restore(mount, root, runtime)
                marker.write_bytes(exact)
                payload.write_bytes(b"!" + transport[1:])
                with self.assertRaisesRegex(ValueError, "RUNTIME_TRANSPORT_SHA"):
                    ct1_prebuilt.restore(mount, root, runtime)
                self.assertEqual(list(runtime.iterdir()), [])
                payload.write_bytes(transport)
                restored, receipt = ct1_prebuilt.restore(mount, root, runtime)
                self.assertEqual(restored.read_bytes(), b"test")
                self.assertEqual(receipt["archive_sha256"], lock["archive_sha256"])

    def test_runtime_rejects_older_glibc(self):
        with (patch.object(ct1_prebuilt.platform, "system", return_value="Linux"),
              patch.object(ct1_prebuilt.platform, "machine", return_value="x86_64"),
              patch.object(os, "confstr", return_value="glibc 2.34", create=True)):
            with self.assertRaisesRegex(ValueError, "RUNTIME_HOST_ABI"):
                ct1_prebuilt.require_abi({"glibc_min": [2, 35]})

    def test_three_attachments_and_reject_any_extra(self):
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            declaration = diagnostic.qwen.reference(diagnostic.REPO)["model"]
            ancestor = root / "datasets" / "nguynanhtn"
            snapshot = ancestor / diagnostic.SLUGS[0] / declaration["revision"]
            snapshot.mkdir(parents=True)
            software = ancestor / diagnostic.SLUGS[1]
            software.mkdir()
            runtime = ancestor / diagnostic.SLUGS[2]
            runtime.mkdir()
            with (patch.object(os, "ST_RDONLY", 1, create=True),
                  patch.object(os, "statvfs", return_value=SimpleNamespace(f_flag=1), create=True)):
                self.assertEqual(diagnostic.attach(root), (snapshot, software, runtime))
                (ancestor / "ct1-train48").mkdir()
                with self.assertRaisesRegex(ValueError, "INPUT_LAYOUT"):
                    diagnostic.attach(root)

    def test_early_ram_stop_is_exported_before_setup(self):
        with TemporaryDirectory() as temp:
            out = Path(temp).resolve()
            args = SimpleNamespace(out=out, scratch=out, start=time.monotonic(), inputs=out,
                                   commit="a" * 40, capsule="b" * 64)
            with (patch.object(diagnostic, "cpu_vm"),
                  patch.object(diagnostic, "attach", return_value=(out, out, out)),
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

    def test_candidate_samples_exact_host_and_cgroup_stops(self):
        gib = 2**30
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            proc, group = root / "meminfo", root / "cgroup"
            group.mkdir()
            (group / "memory.max").write_text(str(30 * gib))
            host_memory = diagnostic.environment.host_memory
            diagnostic_sample = {"status": "OBSERVED", "cgroup": {"memory.events": {"oom": 0, "oom_kill": 0}}}
            with (patch.object(os, "preadv", create=True),
                  patch.object(diagnostic.environment, "host_memory",
                               side_effect=lambda **kwargs: host_memory(proc, group, **kwargs)),
                  patch.object(diagnostic.memory, "snapshot", return_value=diagnostic_sample),
                  (root / "reads").open("x") as reads, (root / "samples").open("x") as samples):
                trace = diagnostic.Trace(root, reads, samples)
                for available, remaining, blockers in (
                    (24, 15, ["memory.max"]), (9, 23, ["host"]), (16, 16, []),
                ):
                    with self.subTest(host=available, cgroup=remaining):
                        proc.write_text(f"MemTotal: {31 * 2**20} kB\nMemAvailable: {available * 2**20} kB\n")
                        (group / "memory.current").write_text(str((30 - remaining) * gib))
                        if blockers:
                            with self.assertRaisesRegex(ValueError, "HOST_OR_CGROUP_RAM"):
                                trace.observe("before-materialize", key=parity.EMBED, tensor_bytes=2)
                        else:
                            trace.observe("before-materialize", key=parity.EMBED, tensor_bytes=2)
                        record = json.loads((root / "samples").read_text().splitlines()[-1])
                        self.assertEqual(record["below_floor"], blockers)
                        self.assertEqual(record["ram_gate"]["available_bytes"], min(available, remaining) * gib)
                        self.assertEqual(record["floor_bytes"], 16 * gib)
                        self.assertEqual(record["stop"], "HOST_OR_CGROUP_RAM" if blockers else None)

    def test_unreadable_sample_is_persisted_without_a_recheck(self):
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            with (patch.object(os, "preadv", create=True),
                  patch.object(diagnostic.environment, "host_memory",
                               side_effect=[FileNotFoundError("transient proc read"), {"available_bytes": 30 * 2**30}])
                  as gate, patch.object(diagnostic.memory, "snapshot") as context,
                  (root / "reads").open("x") as reads, (root / "samples").open("x") as samples):
                trace = diagnostic.Trace(root, reads, samples)
                with self.assertRaisesRegex(ValueError, "CT1_CPU_RAM_COUNTER_UNREADABLE"):
                    trace.observe("before-verify")
                gate.assert_called_once_with(details=True, include_ancestors=True)
                context.assert_not_called()
                record = json.loads((root / "samples").read_text())
                self.assertIsNone(record["ram_gate"])
                self.assertEqual(record["stop"], "CT1_CPU_RAM_COUNTER_UNREADABLE")
                self.assertEqual(record["ram_read_error"]["type"], "FileNotFoundError")

    def test_meminfo_rejects_ambiguous_negative_and_unbounded_counters(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "meminfo"
            for text, error in (
                ("MemAvailable: 2\n", "INVALID_MEMINFO_COUNTER"),
                ("MemAvailable: 2 B\n", "INVALID_MEMINFO_COUNTER"),
                ("MemAvailable: -2 kB\n", "INVALID_MEMINFO_COUNTER"),
                ("MemAvailable: 2 kB\nMemAvailable: 3 kB\n", "INVALID_MEMINFO_COUNTER"),
                ("MemTotal: 1 kB\nMemAvailable: 2 kB\n", "INVALID_MEMINFO_TOTAL"),
                ("X" * 65536 + "\n", "MEMINFO_BOUND"),
            ):
                with self.subTest(error=error):
                    path.write_text(text)
                    with self.assertRaisesRegex(ValueError, error):
                        diagnostic.environment.host_memory(path, path.parent)

    def test_unverified_group_keeps_loose_evidence_and_stops(self):
        with TemporaryDirectory() as temp:
            out = Path(temp).resolve()
            args = SimpleNamespace(out=out, scratch=out, start=time.monotonic())
            with (patch.object(diagnostic, "preflight", return_value=(out, out, out)),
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

            with (patch.object(diagnostic, "preflight", return_value=(out, out, out)),
                  patch.object(diagnostic, "SETUP_CUTOFF", 1),
                  patch.object(diagnostic.supervision, "run", side_effect=stalled)):
                diagnostic.supervise(args)
            status = parity.read_json(out / "status.json")
            self.assertEqual(status["error"], "SUPERVISED_HARD_DEADLINE")
            self.assertTrue(status["process_groups_closed"])
            self.assertTrue(out.with_suffix(".zip").is_file())
            self.assertTrue(Path(str(out.with_suffix(".zip")) + ".sha256.json").is_file())

    @unittest.skipUnless(sys.platform == "linux", "Linux cache advice and process groups")
    def test_prebuilt_reclaim_admits_candidate_without_source_archives(self):
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            out, scratch = root / "evidence", root / "scratch"
            out.mkdir()
            scratch.mkdir()
            args = SimpleNamespace(out=out, scratch=scratch, oracle=root / "oracle.json", start=time.monotonic())
            phases = []

            def launch(argv, *, receipt, **_):
                phase = argv[4]
                phases.append(phase)
                if phase == "setup":
                    runtime = scratch / "qwen-software"
                    runtime.mkdir()
                    (runtime / "software.bin").write_bytes(b"x" * 2**20)
                else:
                    self.assertTrue((out / "software-cache-advice.json").is_file())
                    parity.write_exclusive(out / "parity.json", {"status": "PASS"})
                parity.write_exclusive(receipt, {
                    "schema": "fresh-process-supervision-v1", "status": "EXITED", "returncode": 0,
                    "group_kill_sent": True, "group_exit": {"status": "NO_LIVE_MEMBERS", "members": []},
                })

            with (patch.object(diagnostic, "preflight", return_value=(root, root, root)),
                  patch.object(diagnostic, "software_lock", return_value={"wheels": []}),
                  patch.object(diagnostic.memory, "ct1_ram_gate"),
                  patch.object(diagnostic.supervision, "run", side_effect=launch)):
                diagnostic.supervise(args)
            self.assertEqual(phases, ["setup", "candidate"])
            self.assertFalse((scratch / "ct1-build-archives").exists())
            self.assertEqual(parity.read_json(out / "status.json")["status"], "CPU_CHECKPOINT_PARITY_PASS")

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

    @unittest.skipUnless(sys.platform == "linux", "actual Linux descriptor and trace context")
    def test_ram_stop_identifies_next_read_without_issuing_it(self):
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            path = root / "weights.safetensors"
            path.write_bytes(b"C" * mmap.PAGESIZE)
            lock = {"snapshot_files": [{"path": path.name, "size_bytes": mmap.PAGESIZE}]}
            reading = {"available_bytes": 9 * 2**30, "host_mem_available_bytes": 9 * 2**30,
                       "cgroups": {"memory.max": {"remaining_bytes": 23 * 2**30}}}
            with (patch.object(diagnostic.qwen, "reference", return_value=lock),
                  patch.object(diagnostic.environment, "host_memory", return_value=reading),
                  patch.object(diagnostic.memory, "snapshot", return_value={"status": "INCOMPLETE"}),
                  (root / "reads").open("x") as reads, (root / "samples").open("x") as samples,
                  mmap.mmap(-1, mmap.PAGESIZE) as aligned):
                trace = diagnostic.Trace(root, reads, samples)
                flags = os.O_DIRECT | os.O_RDONLY
                trace.audit("open", (str(path), None, flags))
                fd = os.open(path, flags)
                try:
                    with memoryview(aligned) as view, patch.object(trace, "original") as read:
                        with self.assertRaisesRegex(ValueError, "HOST_OR_CGROUP_RAM"):
                            trace.preadv(fd, [view], 0)
                        read.assert_not_called()
                    record = json.loads((root / "samples").read_text())
                    self.assertEqual(record["next_read"], {
                        "shard": path.name, "fd": fd, "offset": 0, "requested": mmap.PAGESIZE})
                    self.assertEqual(record["diagnostic_error"]["message"], "MEMORY_DIAGNOSTICS_INCOMPLETE")
                    self.assertEqual([json.loads(line)["event"] for line in (root / "reads").read_text().splitlines()],
                                     ["open-request"])
                finally:
                    os.close(fd)


if __name__ == "__main__":
    unittest.main()
