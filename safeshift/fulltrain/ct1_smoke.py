"""Source-bound direct CT1 smoke engineering; no pilot or provider operator."""

from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import time
import traceback

from safeshift import ct1_prebuilt
from safeshift.candidates.source import require
from safeshift.data.saved_reports import json_bytes, sha256
from safeshift.pilot.artifacts import write
from . import ct1_balloon, ct1_direct, environment, memory, provision, supervision

ROUTE = "CT1_DIRECT_SMOKE_V1"
SCOPE = "CT1_DIRECT_SMOKE_PRE_HEAVY_ONLY"
FLOOR = 16 * 2**30
PHASE_SECONDS = 360
RECORD = "direct-checkpoint.json"


def selected(cfg):
    return cfg.get("loader_route") == ROUTE


def validate_load(root):
    from . import ct1_run
    from safeshift.data.saved_reports import strict_json
    value = strict_json(ct1_run.read_controller_record(root, RECORD))
    require(value.get("loader_route") == ROUTE and value.get("status") == "COMPLETE"
            and value.get("descriptors_closed") is True and value.get("handles_closed") is True
            and value.get("buffer_closed") is True
            and value.get("tensor_count") == 750 and value.get("shard_count") == 4
            and value.get("checkpoint", {}).get("weight_bytes_verified") is True,
            "CT1_DIRECT_LOAD_NOT_COMPLETE")
    trace = strict_json(ct1_run.read_sealed(root / "direct-checkpoint-trace.json", value["trace_sha256"], 2**20))
    tensors = trace["tensors"]
    require(len(tensors) == 750 and len({(r["shard"], r["key"]) for r in tensors}) == 750
            and len({r["shard"] for r in tensors}) == 4, "CT1_DIRECT_EXPORT_TRACE")
    return value


def setup(runtime_input, software, marker_sha, lock, repo, scratch, output, deadline):
    """Restore the existing byte-pinned runtime, then the existing offline wheels."""
    runtime = scratch / "qwen-software"
    runtime.mkdir(exist_ok=False)
    output.mkdir(parents=True, exist_ok=True)
    env = provision.clean_env(repo, scratch)
    env.update(TEMP=str(scratch), TMP=str(scratch))

    def invoke(argv, name, cwd):
        memory.check_deadline(deadline)
        with (output / (name + ".log")).open("xb") as log:
            subprocess.run(list(map(str, argv)), cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT,
                           check=True, timeout=max(.001, deadline - time.monotonic()))

    interpreter, receipt = ct1_prebuilt.restore(runtime_input, repo, runtime)
    write(output / "prebuilt-runtime.json", receipt)
    probe = ("import bz2,ctypes,hashlib,lzma,platform,sqlite3,ssl,sys,venv,zipfile,zlib; "
             "from pathlib import Path; "
             "assert platform.python_version()==sys.argv[1]; "
             "assert zlib.ZLIB_VERSION==zlib.ZLIB_RUNTIME_VERSION==sys.argv[2]; "
             "assert Path(sys.base_prefix).resolve()==Path(sys.argv[3]).resolve(); "
             "print(platform.python_version(),zlib.ZLIB_RUNTIME_VERSION,ssl.OPENSSL_VERSION)")
    invoke([interpreter, "-I", "-B", "-c", probe, receipt["python"], receipt["zlib"],
            interpreter.parent.parent], "prebuilt-probe", repo)
    provision.wheelhouse_input(software, marker_sha, lock, repo)
    python = provision.install_qwen_wheelhouse(software, lock, repo, interpreter, runtime / "venv", invoke,
                                              pip_options=("--no-cache-dir", "--no-compile"))
    write(output / "runtime.json", {"loader_route": ROUTE, "python": str(python),
          "prebuilt": receipt, "weights_loaded": False, "model_calls": 0})
    return python


class Admission:
    """Fresh strict RAM before each heavy boundary; narrowly eligible R5 only."""
    def __init__(self, root):
        self.root = root
        self.count = 0
        self.minimum = None
        self.wait_observed = False
        self.recovery = ct1_balloon.BalloonRecovery(FLOOR, self.record, scope=SCOPE)

    def record(self, value):
        self.wait_observed |= value["decision"] == "WAIT"
        with (self.root / "direct-balloon-admission.jsonl").open("ab") as stream:
            # A durable JSONL decision must remain one complete JSON object
            # per line; the shared pretty JSON serializer is for .json files.
            stream.write((json.dumps({**value, "scope": SCOPE}, sort_keys=True,
                                     allow_nan=False) + "\n").encode("utf-8"))
            stream.flush()
            os.fsync(stream.fileno())

    def __call__(self, event, *, deadline, **detail):
        began = time.monotonic()
        with supervision.parent_deadline(deadline, "ct1_direct_ram_admission"):
            ram = environment.host_memory(include_ancestors=True, details=True)
        require(time.monotonic() - began <= self.recovery.MAX_AGE_SECONDS, "CT1_DIRECT_RAM_STALE")
        actual = ram["available_bytes"]
        require(type(actual) is int, "CT1_DIRECT_RAM_UNAVAILABLE")
        if actual < FLOOR:
            # Preserve the original denial operands before a bounded recovery.
            with supervision.parent_deadline(deadline, "ct1_direct_ram_denial"):
                write(self.root / f"direct-ram-shortage-{self.count:05}.json",
                      {"event": event, "detail": detail, "memory": ram, "floor_bytes": FLOOR})
            admitted = self.recovery.admit(deadline, event)
            require(admitted is not None, "CT1_DIRECT_RAM_ADMISSION_DENIED")
            # Final receipt fsync consumed the same 30s budget. Revalidate age
            # and every operand after it, immediately before the heavy action.
            actual, _, _ = self.recovery.validate(admitted)
        require(actual >= FLOOR, "CT1_DIRECT_RAM_FLOOR")
        memory.check_deadline(deadline)
        self.minimum = actual if self.minimum is None else min(self.minimum, actual)
        self.count += 1

    def summary(self):
        return {"scope": SCOPE, "floor_bytes": FLOOR, "boundaries_admitted": self.count,
                "min_admitted_available_bytes": self.minimum,
                "wait_seconds": self.recovery.spent_seconds,
                "wait_observed": self.wait_observed, "balloon_is_usable_ram": False}


@contextmanager
def verified(snapshot, repo, root, deadline):
    """Keep all weight FDs through HF load; seal explicit failure after closure."""
    admission = Admission(root)
    reader = ct1_direct.VerifiedCheckpoint(snapshot, repo, deadline=deadline - 3,
                                           boundary=admission, phase_seconds=PHASE_SECONDS)
    status, failure = "FAILED", None
    try:
        # No mmap weight read or buffered fallback is admitted on this route.
        require(os.statvfs(snapshot).f_flag & os.ST_RDONLY, "CT1_DIRECT_READONLY_INPUT_REQUIRED")
        with reader:
            require(len(reader.index()["weight_map"]) == 750 and len(reader._shards) == 4,
                    "CT1_DIRECT_PRODUCTION_CLOSURE")
            with reader.install():
                yield reader
            reader.require_complete_trace()
        status = "COMPLETE"
    except BaseException as error:
        failure = {"type": type(error).__name__, "message": str(error)[:1000],
                   "traceback": "".join(traceback.format_exception(error))[-6000:]}
        raise
    finally:
        # The reader has exited before this evidence becomes exportable. A
        # receipt write never extends the model-readiness cutoff.
        with supervision.parent_deadline(deadline, "ct1_direct_receipt"):
            trace = reader.telemetry()
            original_fds_open = []
            for shard in reader._shards.values():
                try:
                    if memory.identity(os.fstat(shard.fd)) == shard.identity:
                        original_fds_open.append(shard.path.name)
                except OSError:
                    pass
            trace_sha = write(root / "direct-checkpoint-trace.json", trace)
            write(root / RECORD, {"loader_route": ROUTE, "status": status, "failure": failure,
                  "checkpoint": reader.receipt, "trace_sha256": trace_sha,
                  "tensor_count": len(trace["tensors"]), "shard_count": len(reader._shards),
                  "admission": admission.summary(), "descriptors_closed": not original_fds_open,
                  "original_fds_open": original_fds_open,
                  "buffer_closed": getattr(getattr(reader, "_buffer", None), "closed", True),
                  "handles_closed": not reader._handles,
                  "index_mapping_sha256": sha256(json_bytes(reader._index)) if reader.receipt else None})
