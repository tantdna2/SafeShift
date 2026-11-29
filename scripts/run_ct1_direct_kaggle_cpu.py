"""Supervised checkpoint-only diagnostic. No model construction or inference."""

from argparse import ArgumentParser
import ctypes
from datetime import datetime, timezone
import hashlib
import json
import mmap
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch

from safeshift import ct1_prebuilt
from safeshift.candidates.source import require, snapshot_stat
from safeshift.data.saved_reports import strict_json
from safeshift.fulltrain import ct1_run, environment, memory, provision, qwen, supervision
from safeshift.fulltrain.ct1_balloon import BalloonRecovery
from scripts import verify_ct1_direct_cpu as parity

FLOOR = 16 * 2**30
SETUP_CUTOFF = 405
WORK_CUTOFF = 1100
EXPORT_CUTOFF = 1170
READ_CUTOFF = 360
MAX_LOG = 8 * 2**20
ORACLE_SHA = "e7c9a49d0f7b135a149287ebc96f7fb239630e6d7e552f923342d1f8e785e360"
SOFTWARE_SHA = "f5af28b0d7b77b30a88732d2416b9216435bd1328e7d1aa336b753d3817820cc"
SLUGS = ("ct1-qwen-checkpoint", "ct1-qwen-software", ct1_prebuilt.SLUG)
REPO = Path(__file__).resolve().parents[1]


def attach(root):
    # Kaggle exposes either the flat layout or the account-qualified Dataset tree.
    snapshot_stat(root, directory=True)
    top = names(root, len(SLUGS))
    base = root
    if top == {"datasets"}:
        owner_root = root / "datasets"
        require(names(owner_root, 1) == {"nguynanhtn"}, "CT1_CPU_INPUT_OWNER")
        base = owner_root / "nguynanhtn"
    require(names(base, len(SLUGS)) == set(SLUGS), "CT1_CPU_EXACT_INPUTS")
    for slug in SLUGS:
        source = base / slug
        require(source.resolve(strict=True) == source
                and os.statvfs(source).f_flag & os.ST_RDONLY, "CT1_CPU_READONLY_MOUNT")
    model = qwen.reference(REPO)["model"]
    snapshot = base / SLUGS[0] / model["revision"]
    require(names(base / SLUGS[0], 1) == {snapshot.name}, "CT1_CPU_CHECKPOINT_MOUNT_LAYOUT")
    snapshot_stat(snapshot, directory=True)
    return snapshot, base / SLUGS[1], base / SLUGS[2]


def names(root, bound):
    snapshot_stat(root, directory=True)
    seen = set()
    for entry in root.iterdir():
        require(not entry.is_symlink() and len(seen) < bound, "CT1_CPU_INPUT_LAYOUT")
        seen.add(entry.name)
    return seen


def mounts(paths):
    with Path("/proc/self/mountinfo").open() as stream:
        raw = stream.read(256 * 1024 + 1)
    require(len(raw) <= 256 * 1024, "CT1_CPU_MOUNTINFO_BOUND")
    rows = [line.split(" - ", 1) for line in raw.splitlines()]
    return {str(path): max(((left.split()[4], right.split()[0]) for left, right in rows
                          if path.is_relative_to(left.split()[4])), key=lambda entry: len(entry[0]))
            for path in paths}


def cpu_vm():
    devices = Path("/dev")
    gpu_path = Path("/proc/driver/nvidia/gpus")
    require(sys.platform == "linux"
            and not any(devices.glob("nvidia[0-9]*"))
            and not (gpu_path.is_dir() and any(gpu_path.iterdir()))
            and not any(devices.glob("accel[0-9]*")), "CT1_CPU_ACCELERATOR_PRESENT")


def pid_start_ticks(pid):
    try:
        with Path(f"/proc/{pid}/stat").open() as stream:
            raw = stream.read(4097)
        require(len(raw) <= 4096, "CT1_SETUP_PROCESS_STAT_BOUND")
        return int(raw[raw.rfind(")") + 2:].split()[19])
    except (OSError, IndexError, ValueError):
        return None


def setup(out, scratch, software, runtime_input, deadline):
    runtime = scratch / "qwen-software"
    runtime.mkdir(exist_ok=False)
    env = provision.clean_env(REPO, scratch)

    def invoke(argv, name, cwd):
        remaining = deadline - time.monotonic()
        require(remaining > 0, "SETUP_DEADLINE")
        try:
            with (out / (name + ".log")).open("xb") as log:
                process = subprocess.Popen(list(map(str, argv)), cwd=cwd, env=env, stdout=log,
                                           stderr=subprocess.STDOUT)
                try:
                    with (out / "stage-events.jsonl").open("a", encoding="utf-8") as events:
                        row(events, {"event": "start", "stage": name, "pid": process.pid,
                            "process_start_ticks": pid_start_ticks(process.pid),
                            "clock": time.monotonic(), "utc": datetime.now(timezone.utc).isoformat()}, sync=True)
                    code = process.wait(timeout=remaining)
                    if code:
                        raise subprocess.CalledProcessError(code, argv)
                except BaseException:
                    try:
                        process.kill()
                    except OSError:
                        pass
                    try:
                        process.wait(timeout=1)
                    except (OSError, subprocess.TimeoutExpired):
                        pass  # Preserve the original failure; supervisor owns group cleanup.
                    raise
                finally:
                    with (out / "stage-events.jsonl").open("a", encoding="utf-8") as events:
                        row(events, {"event": "exit", "stage": name, "pid": process.pid,
                            "returncode": process.returncode, "clock": time.monotonic(),
                            "utc": datetime.now(timezone.utc).isoformat()}, sync=True)
        finally:
            memory.observe(out, name + "-exit")

    memory.observe(out, "prebuilt-start")
    python, bundle = ct1_prebuilt.restore(runtime_input, REPO, runtime)
    memory.observe(out, "prebuilt-restored")
    probe = (
        "import bz2,ctypes,hashlib,lzma,platform,sqlite3,ssl,sys,venv,zipfile,zlib; "
        "from pathlib import Path; "
        "assert platform.python_version() == sys.argv[1] and zlib.ZLIB_VERSION == "
        "zlib.ZLIB_RUNTIME_VERSION == sys.argv[2]; "
        "assert Path(sys.base_prefix).resolve() == Path(sys.argv[3]).resolve(); "
        "print(platform.python_version(), zlib.ZLIB_RUNTIME_VERSION, ssl.OPENSSL_VERSION)"
    )
    invoke([python, "-I", "-B", "-c", probe, bundle["python"], bundle["zlib"], python.parent.parent],
           "prebuilt-probe", REPO)
    parity.write_exclusive(out / "prebuilt-runtime.json", bundle)
    lock = software_lock(software)
    provision.wheelhouse_input(software, SOFTWARE_SHA, lock, REPO)
    memory.observe(out, "wheelhouse-verified")
    provision.install_qwen_wheelhouse(software, lock, REPO, python, runtime / "venv", invoke,
                                     pip_options=("--no-cache-dir", "--no-compile"))


def software_lock(software):
    marker = software / ct1_run.SOFTWARE_MARKER
    snapshot_stat(marker)
    return strict_json(ct1_run.read_sealed(marker, SOFTWARE_SHA, 2**20))["runtime_lock"]


def row(stream, value, sync=False):
    stream.write(json.dumps(value, sort_keys=True, allow_nan=False) + "\n")
    if sync:
        stream.flush()
        os.fsync(stream.fileno())


class Trace:
    """Inspect actual direct descriptors at the Python syscall boundary."""

    def __init__(self, snapshot, reads, samples, *, deadline=None):
        self.shards = {snapshot / item["path"]: item["size_bytes"]
                       for item in qwen.reference(REPO)["snapshot_files"] if item["path"].endswith(".safetensors")}
        self.reads, self.samples = reads, samples
        self.opens, self.fds = set(), {}
        self.calls = 0
        self.phase = "verify"
        self.tensor_key = None
        self.verify_started = time.monotonic()
        self.sampled = float("-inf")
        self.original = os.preadv
        self.deadline = deadline
        self.read_seconds = self.outside_read_wait = 0.0
        self.tensor_read_started = None
        self.recovery = BalloonRecovery(FLOOR, self.recovery_record)

    def recovery_record(self, value):
        with Path(self.samples.name).with_name("balloon-admission.jsonl").open("a", encoding="utf-8") as stream:
            row(stream, value, sync=True)

    def recovery_deadline(self):
        now = time.monotonic()
        if self.deadline is None:
            return None
        if self.phase == "verify":
            return min(self.deadline, self.verify_started+READ_CUTOFF)
        used = self.read_seconds+self.outside_read_wait
        if self.tensor_read_started is not None:
            used += max(0, now-self.tensor_read_started)
        return min(self.deadline, now+max(0, READ_CUTOFF-used))

    def audit(self, event, args):
        if event == "open" and isinstance(args[0], (str, bytes)) and os.fsdecode(args[0]).endswith(".safetensors"):
            path = Path(os.fsdecode(args[0]))
            flags = args[2]
            require(path in self.shards and path not in self.opens and self.phase == "verify"
                    and flags & os.O_DIRECT and flags & os.O_ACCMODE == os.O_RDONLY, "CT1_CPU_SHARD_OPEN")
            self.opens.add(path)
            row(self.reads, {"event": "open-request", "shard": path.name, "flags": flags}, sync=True)
        if event == "mmap.__new__" and args[0] >= 0:
            target = os.readlink(f"/proc/self/fd/{args[0]}")
            require(not target.endswith(".safetensors"), "CT1_CPU_WEIGHT_MMAP")

    def observe(self, event, **fields):
        if event == "before-verify":
            self.verify_started = time.monotonic()
        if event == "after-verify":
            require(time.monotonic()-self.verify_started <= READ_CUTOFF and self.opens == self.shards.keys()
                    and set(self.fds) == self.opens, "CT1_CPU_VERIFY_LIMIT_OR_SHARDS")
            self.phase = "materialize"
        if event == "before-cast":
            self.read_seconds = fields["read_seconds"]
            self.tensor_read_started = None
            require(self.read_seconds+self.outside_read_wait <= READ_CUTOFF, "CT1_CPU_MATERIALIZE_READ_LIMIT")
        if event == "before-materialize":
            self.tensor_key = fields["key"]
            self.tensor_read_started = time.monotonic()
        force = (event not in ("before-materialize", "before-cast", "after-cast", "io")
                 or (event != "io" and fields.get("key") in (parity.EMBED, parity.HEAD)))
        now = time.monotonic()
        if not force and now - self.sampled < 2:
            return
        self.sampled = now
        reading = sample = read_error = diagnostic_error = stop = None
        below_floor = []
        try:
            reading = environment.host_memory(details=True, include_ancestors=True)
        except (OSError, ValueError, KeyError) as error:
            read_error = {"type": type(error).__name__, "message": str(error)[:300]}
            stop = "CT1_CPU_RAM_COUNTER_UNREADABLE"
        else:
            if reading["host_mem_available_bytes"] < FLOOR:
                below_floor.append("host")
            below_floor.extend(group for group, values in reading["cgroups"].items()
                               if values.get("remaining_bytes", FLOOR) < FLOOR)
            try:
                sample = memory.snapshot(forensic=True)
                memory.complete(sample)
            except (OSError, ValueError, KeyError) as error:
                diagnostic_error = {"type": type(error).__name__, "message": str(error)[:300]}
                stop = (str(error) if isinstance(error, ValueError) and str(error) in {
                    "MEMORY_DIAGNOSTICS_INCOMPLETE", "CGROUP_OOM_OBSERVED_STOP"}
                    else "MEMORY_DIAGNOSTICS_INCOMPLETE")
            if reading["available_bytes"] < FLOOR:
                stop = "HOST_OR_CGROUP_RAM"
        row(self.samples, {"event": event, "phase": self.phase, "clock": now,
                           "ram_gate": reading, "floor_bytes": FLOOR, "below_floor": below_floor,
                           "ram_read_error": read_error, "diagnostic_error": diagnostic_error,
                           "process_and_cgroup": sample, "stop": stop, **fields}, sync=True)
        self.reads.flush()
        os.fsync(self.reads.fileno())
        if (stop == "HOST_OR_CGROUP_RAM" and diagnostic_error is None
                and event in ("before-verify", "before-materialize", "before-cast", "io")
                and reading["host_mem_available_bytes"] < FLOOR
                and all(v.get("remaining_bytes", FLOOR) >= FLOOR for v in reading["cgroups"].values())):
            began_wait = time.monotonic()
            try:
                admitted = self.recovery.admit(self.recovery_deadline(), event)
            except (OSError, ValueError, KeyError, TypeError, TimeoutError):
                admitted = None  # The original RAM stop remains authoritative.
            if self.phase == "materialize" and event != "io":
                self.outside_read_wait += time.monotonic()-began_wait
            if admitted is not None:
                row(self.samples, {"event":"r5-observed-safe", "origin_event":event, "phase":self.phase,
                    "clock":time.monotonic(), "ram_gate":admitted["memory"], "stop":None,
                    "floor_bytes":FLOOR, "recovery_total_seconds":self.recovery.spent_seconds}, sync=True)
                if time.monotonic()-admitted["begin_monotonic"] <= self.recovery.MAX_AGE_SECONDS:
                    stop = None
        if event == "before-materialize":
            self.tensor_read_started = time.monotonic()
        if stop is not None:
            raise ValueError(stop)
        if self.deadline is not None and self.recovery.spent_seconds:
            admission_deadline = self.recovery_deadline()
            require(time.monotonic() < admission_deadline, "CT1_CPU_ADMISSION_DEADLINE")

    def preadv(self, fd, buffers, offset):
        import fcntl

        self.calls += 1
        require(self.calls <= 12000 and len(buffers) == 1, "CT1_CPU_IO_BUDGET")
        if self.phase == "verify":
            require(time.monotonic() - self.verify_started <= READ_CUTOFF, "CT1_CPU_VERIFY_TIME")
        path = Path(os.readlink(f"/proc/self/fd/{fd}"))
        flags = fcntl.fcntl(fd, fcntl.F_GETFL)
        size = len(buffers[0])
        address = ctypes.addressof(ctypes.c_char.from_buffer(buffers[0]))
        require(path in self.opens and flags & os.O_DIRECT and flags & os.O_ACCMODE == os.O_RDONLY
                and 0 <= offset < self.shards[path] and 0 < size <= 8 * 2**20
                and not (offset % mmap.PAGESIZE or size % mmap.PAGESIZE or address % mmap.PAGESIZE),
                "CT1_CPU_DIRECT_FLAGS_OR_ALIGNMENT")
        identity = (fd, memory.identity(os.fstat(fd)))
        if path not in self.fds:
            require(self.phase == "verify", "CT1_CPU_MATERIALIZE_FD_NOT_VERIFIED")
            self.fds[path] = identity
        require(self.fds[path] == identity, "CT1_CPU_DESCRIPTOR_CHANGED")
        self.observe("io", key=self.tensor_key, next_read={
            "shard": path.name, "fd": fd, "offset": offset, "requested": size})
        began = time.monotonic()
        returned = None
        try:
            with supervision.parent_deadline(began + 30, "direct_read"):
                returned = self.original(fd, buffers, offset)
                return returned
        finally:
            row(self.reads, {"event": "preadv", "phase": self.phase, "shard": path.name, "fd": fd,
                             "offset": offset, "requested": size, "returned": returned,
                             "seconds": time.monotonic() - began}, sync=returned is None)


def candidate(out, snapshot, oracle_path, software, deadline):
    require(os.environ.get("CUDA_VISIBLE_DEVICES") == "", "CT1_CPU_VISIBILITY")
    oracle = strict_json(ct1_run.read_sealed(oracle_path, ORACLE_SHA, 2**20))
    require(oracle["reader"] == "oracle" and len(oracle["tensors"]) == parity.COUNT
            and len(oracle["files"]) == 4, "CT1_CPU_ORACLE_SCOPE")
    runtime = environment.software("qwen3", REPO, software_lock(software))
    parity.write_exclusive(out / "runtime-pins.json", runtime)
    with (out / "io-trace.jsonl").open("x", encoding="utf-8") as reads, (
            out / "memory-samples.jsonl").open("x", encoding="utf-8") as samples:
        trace = Trace(snapshot, reads, samples, deadline=deadline)
        sys.addaudithook(trace.audit)
        with patch.object(os, "preadv", trace.preadv):
            parity.worker(SimpleNamespace(worker="candidate", snapshot=snapshot, output=out / "candidate.json"),
                          observe=trace.observe, deadline=deadline)
        trace.observe("after-worker")
    proposed = parity.read_json(out / "candidate.json")
    require(proposed["timing"]["read_seconds"]+trace.outside_read_wait <= READ_CUTOFF,
            "CT1_CPU_MATERIALIZE_READ_LIMIT")
    require(proposed["verification"] == oracle["verification"], "CT1_CPU_CHECKPOINT_ORACLE_IDENTITY")
    stats = proposed["telemetry"]["io"]
    require(trace.calls == sum(s["calls"] for phase in stats.values() for s in phase.values())
            and all(set(stats[phase]) == {path.name for path in trace.opens}
                    for phase in ("verify", "materialize")), "CT1_CPU_TRACE_COUNT")
    result = parity.compare(oracle, proposed)
    result.update(oracle_sha256=ORACLE_SHA, candidate_sha256=hashlib.sha256(
        (out / "candidate.json").read_bytes()).hexdigest(), trace_calls=trace.calls,
        ram_floor_bytes=FLOOR, model_constructed=False, model_inference=False, gpu_operations=False,
        balloon_recovery_seconds=trace.recovery.spent_seconds,
        materialize_wait_outside_read_seconds=trace.outside_read_wait,
        recovery_scope="CPU_DIAGNOSTIC_ONLY_NOT_NATIVE_VALIDATED")
    parity.write_exclusive(out / "parity.json", result)
    require(result["status"] == "PASS", "CT1_CPU_PARITY_OR_BUDGET")


def preflight(args):
    out, scratch = args.out, args.scratch
    cpu_vm()
    snapshot, software, runtime_input = attach(args.inputs)
    platform = {"source_commit": args.commit, "source_capsule_sha256": args.capsule,
                "oracle_sha256": ORACLE_SHA, "software_sha256": SOFTWARE_SHA,
                "expected_input_refs": ["nguynanhtn/" + name + "/1" for name in SLUGS],
                "page_bytes": mmap.PAGESIZE, "cpu_count": len(os.sched_getaffinity(0)),
                "scratch_free": shutil.disk_usage(scratch).free, "output_free": shutil.disk_usage(out).free}
    platform["mounts"] = mounts((snapshot, software, runtime_input, out, scratch))
    platform["memory_mounts"] = mounts((Path("/proc/meminfo"), Path("/sys/fs/cgroup")))
    parity.write_exclusive(out / "platform.json", platform)
    memory.ct1_ram_gate(out, "before-setup", FLOOR)
    _, runtime_lock = ct1_prebuilt.read_input(runtime_input, REPO)
    host_glibc = ct1_prebuilt.require_abi(runtime_lock)
    parity.write_exclusive(out / "runtime-admission.json", {
        "host_glibc": host_glibc, "archive_sha256": runtime_lock["archive_sha256"],
        "transport_sha256": runtime_lock["transport_sha256"]})
    same = out.stat().st_dev == scratch.stat().st_dev
    reserve = 32 * 2**20
    require(platform["scratch_free"] >= 14 * 2**30 + (reserve if same else 0)
            and platform["output_free"] >= reserve, "CT1_CPU_SOFTWARE_DISK")
    require(args.oracle == REPO / "oracle.json", "CT1_CPU_ORACLE_LOCATION")
    ct1_run.read_sealed(args.oracle, ORACLE_SHA, 2**20)
    return snapshot, software, runtime_input


def all_groups_closed(receipts):
    for path in receipts:
        try:
            if not supervision.process_group_closed(parity.read_json(path)):
                return False
        except (OSError, ValueError):
            return False
    return True


def supervise(args):
    out, scratch, start = args.out, args.scratch, args.start
    stage = "platform"
    status = "BLOCKED"
    error_code = None
    receipts = []

    def run_phase(argv, cutoff, logs=None):
        receipt = out / (stage + "-process.json")
        receipts.append(receipt)
        # The child loop stops at cutoff. A backstop also bounds notebook-side
        # operations inside the supervisor and leaves time for its cleanup.
        with supervision.parent_deadline(cutoff + 8, stage + "_controller"):
            supervision.run(argv, cwd=REPO, env=env, deadline=cutoff, log=out / (stage + ".log"),
                            receipt=receipt, max_log_bytes=MAX_LOG, watch_log_root=logs)
        with supervision.parent_deadline(cutoff + 10, stage + "_receipt"):
            require(all_groups_closed((receipt,)), "CT1_CPU_PROCESS_GROUP_UNVERIFIED")

    try:
        with supervision.parent_deadline(start + 65, "preflight"):
            snapshot, software, runtime_input = preflight(args)
            own = scratch.stat()
            logs = out / "setup"
            logs.mkdir()
        stage = "setup"
        env = provision.clean_env(REPO, scratch)
        common = ["-B", "-m", "scripts.run_ct1_direct_kaggle_cpu"]
        run_phase([sys.executable, *common, "setup", "--out", str(logs), "--scratch", str(scratch),
                   "--software", str(software), "--runtime-input", str(runtime_input),
                   "--deadline", str(start + SETUP_CUTOFF)],
                  start + SETUP_CUTOFF, logs)
        stage = "reclaim"
        with supervision.parent_deadline(start + SETUP_CUTOFF + 60, "reclaim"):
            parity.write_exclusive(out / "software-cache-advice.json", memory.advise_ct1_setup(
                scratch, {"device": own.st_dev, "inode": own.st_ino}, deadline=time.monotonic() + 25,
                source_archives=False))
            from safeshift.fulltrain.ct1_native import advise_locked_files

            lock = software_lock(software)
            advise_locked_files(software / "wheels", {r["file"]: r["size"] for r in lock["wheels"]},
                                out / "wheel-cache-advice.json", time.monotonic() + 25)
            memory.ct1_ram_gate(out, "after-setup", FLOOR)
        stage = "candidate"
        python = scratch / "qwen-software/venv/bin/python"
        env.update(SAFESHIFT_WORKER_PYTHON=str(python), SAFESHIFT_RUNTIME_ROOT=str(python.parent.parent),
                   PYTORCH_ALLOC_CONF="expandable_segments:True")
        cutoff = start + WORK_CUTOFF
        run_phase([str(python), *common, "candidate", "--out", str(out), "--software", str(software),
                   "--snapshot", str(snapshot), "--oracle", str(args.oracle), "--deadline", str(cutoff)], cutoff)
        with supervision.parent_deadline(start + 1115, "compare_receipt"):
            require(parity.read_json(out / "parity.json")["status"] == "PASS", "CT1_CPU_MISSING_PASS")
            memory.ct1_ram_gate(out, "after-candidate", FLOOR)
        status = "CPU_CHECKPOINT_PARITY_PASS"
    except (OSError, ValueError, KeyError, RuntimeError, TimeoutError) as failure:
        error_code = (str(failure) if isinstance(failure, (ValueError, RuntimeError, TimeoutError))
                      else type(failure).__name__)[:240]
    finally:
        with supervision.parent_deadline(start + 1120, "status"):
            closed = all_groups_closed(receipts)
            if not closed:
                status = "BLOCKED"
            parity.write_exclusive(out / "status.json", {"status": status, "phase": stage, "error": error_code,
                "elapsed_before_export_seconds": time.monotonic() - start, "automatic_retry": False,
                "scope": "CHECKPOINT_ONLY", "model_calls": 0, "gpu_operations": False, "native_release": False,
                "process_groups_closed": closed, "export_policy": "ZIP" if closed else "LOOSE_UNVERIFIED_GROUP"})
        if closed:
            # Only technical evidence lives here. Runtime and source are elsewhere.
            supervision.seal_supervisor(out, start + EXPORT_CUTOFF)
        print(f"{status} — {'ZIP and checksum' if closed else 'loose evidence only'}", flush=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("supervise", "setup", "candidate"))
    for arg in ("out", "scratch", "software", "runtime-input", "snapshot", "oracle", "inputs"):
        parser.add_argument("--" + arg, type=Path)
    for arg in ("start", "deadline"):
        parser.add_argument("--" + arg, type=float)
    parser.add_argument("--commit")
    parser.add_argument("--capsule")
    args = parser.parse_args()
    if args.mode == "supervise":
        supervise(args)
    elif args.mode == "setup":
        setup(args.out, args.scratch, args.software, args.runtime_input, args.deadline)
    else:
        candidate(args.out, args.snapshot, args.oracle, args.software, args.deadline)


if __name__ == "__main__":
    main()
