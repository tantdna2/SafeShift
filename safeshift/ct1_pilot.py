"""Owner-run CT1 pilot48 preparation route over the unchanged audited core.

This controller is sealed separately from source/10. It provides no provider
submit API, GT reader, automatic retry, or cross-VM distributed claim service.
"""
import argparse
from contextlib import contextmanager
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import signal
import stat
import sys
import tempfile
from threading import Timer
import time
from zipfile import ZipFile

CORE_COMMIT = "60aea07ceb1e92deaa336be1419dcc1ea5e035b9"
CORE_CAPSULE = "3c5e97da4d09d53af93d3f53f51c877f7923fe9435fca2cabe0ea91cf42c8f99"
PLAN = "a4e1ec60eb966133748b4ee9c145cff7e6ab1d2aaae929d796af8c0d6dbfa4a5"
SOFTWARE = "f5af28b0d7b77b30a88732d2416b9216435bd1328e7d1aa336b753d3817820cc"
CPU_ENVELOPE = "95caa8e4771bfb35af7445933bf4986e73c8023fe6c5b439c5ae75510d906e56"
ROUTE = "CT1_DIRECT_PILOT48_V1"
SCOPE = "TRAIN_DEVELOPMENT_48_A_E_S_NATURAL_EOS_NOT_TEST"
ATTEMPT = re.compile(r"ct1-pilot48-[0-9a-f]{12}")
SERIES = re.compile(r"ct1-series-[0-9a-f]{12}")
LIMITS = {"images": 48, "series_calls": 144, "max_new_tokens": 768,
          "job_seconds": 5400, "call_seconds": 600, "export_reserve_seconds": 125}
ARCHIVE_BYTES = 64 * 2**20
EXPANDED_BYTES = 96 * 2**20
MAX_FILES = 2200
TOKEN_BYTES = 256 * 1024
RECORD_BYTES = 65536


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def decode(raw):
    def pairs(items):
        value = {}
        for key, item in items:
            require(key not in value, "PILOT_DUPLICATE_JSON_KEY")
            value[key] = item
        return value
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("PILOT_NONFINITE_JSON")))


def read_regular(path, limit):
    """Bounded descriptor read; reject both leaf aliases and changing files."""
    path = Path(path)
    before = path.stat(follow_symlinks=False)
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_size <= limit,
            "PILOT_RECORD_TYPE_SIZE")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        opened = os.fstat(stream.fileno())
        require(os.path.samestat(before, opened), "PILOT_RECORD_REPLACED")
        raw = stream.read(limit + 1)
        after = os.fstat(stream.fileno())
    require(len(raw) == before.st_size == after.st_size and after.st_nlink == 1
            and before.st_mtime_ns == after.st_mtime_ns and before.st_ctime_ns == after.st_ctime_ns,
            "PILOT_RECORD_CHANGED")
    return raw


def config(path):
    cfg = decode(read_regular(path, 16384))
    require(cfg["route"] == ROUTE and cfg["scope"] == SCOPE and cfg["execution_actor"] == "OWNER_UI_ONLY",
            "PILOT_OWNER_ONLY_ROUTE")
    require(cfg["core_commit"] == CORE_COMMIT and cfg["core_capsule_sha256"] == CORE_CAPSULE
            and cfg["plan_sha256"] == PLAN and cfg["software_marker_sha256"] == SOFTWARE,
            "PILOT_FIXED_CORE_AND_INPUTS")
    require(cfg["limits"] == LIMITS and SERIES.fullmatch(cfg["series_id"])
            and ATTEMPT.fullmatch(cfg["attempt_id"]), "PILOT_LIMITS_IDENTITY")
    require(type(cfg["ordinal"]) is int and 0 <= cfg["ordinal"] < 144, "PILOT_ORDINAL_BOUND")
    require(re.fullmatch("[0-9a-f]{40}", cfg["pilot_commit"]) is not None
            and cfg["pilot_auxiliary_sha256"] == digest(Path(__file__).read_bytes()), "PILOT_CODE_SEAL")
    require(re.fullmatch("[0-9a-f]{64}", cfg["request_sha256"]) is not None, "PILOT_REQUEST_SEAL")
    env = Path(cfg["cpu_envelope_path"])
    require(env == path.resolve().parent / "cpu-envelope.json" and env.resolve() == env
            and digest(read_regular(env, 2**20)) == cfg["cpu_envelope_sha256"] == CPU_ENVELOPE, "PILOT_CPU_ENVELOPE")
    drivers, driver = cfg["approved_drivers"], cfg["observed_driver"]
    require(type(drivers) is list and 0 < len(drivers) <= 8 and driver in drivers
            and all(type(d) is str and re.fullmatch(r"\d{1,4}(?:\.\d{1,4}){1,3}", d)
                    and tuple(map(int, d.split("."))) >= (570, 26) for d in drivers), "PILOT_DRIVER")
    parent = cfg["resume"]
    require((cfg["ordinal"] == 0) == (parent is None), "PILOT_RESUME_ORDINAL")
    if parent is not None:
        require(set(parent) == {"mount", "archive_name", "archive_sha256", "parent_attempt_id", "parent_ordinal",
                                "parent_job", "parent_version", "collection_sha256", "parent_code_sha256"},
                "PILOT_RESUME_FIELDS")
        require(ATTEMPT.fullmatch(parent["parent_attempt_id"]) and parent["parent_attempt_id"] != cfg["attempt_id"]
                and parent["parent_ordinal"] == cfg["ordinal"] - 1
                and parent["parent_job"].startswith("nguynanhtn/")
                and type(parent["parent_version"]) is int and parent["parent_version"] > 0,
                "PILOT_PARENT_ORDER")
        for name in ("archive_sha256", "collection_sha256", "parent_code_sha256"):
            require(re.fullmatch("[0-9a-f]{64}", parent[name]) is not None, "PILOT_PARENT_SEAL")
        require(parent["archive_name"] == parent["parent_attempt_id"] + ".zip", "PILOT_PARENT_ARCHIVE_NAME")
    return cfg


def binding(cfg):
    from safeshift.evaluation.ct1_contract import ARMS, prompt_hashes
    from safeshift.evaluation.ct1_pilot import MODEL_ID, REVISION
    return {"schema": "ct1-direct-pilot48-v1", "route": ROUTE, "scope": SCOPE,
            "run_id": cfg["series_id"], "plan_sha256": PLAN, "source_sha256": CORE_COMMIT,
            "model_id": MODEL_ID, "revision": REVISION,
            "capsule_sha256": CORE_CAPSULE, "software_sha256": SOFTWARE,
            "pilot_auxiliary_sha256": cfg["pilot_auxiliary_sha256"],
            "cpu_envelope_sha256": cfg["cpu_envelope_sha256"], "prompt_sha256": prompt_hashes(ARMS),
            "max_calls": 144, "max_new_tokens": 768, "generation": "GREEDY_NATURAL_EOS_UNCHANGED",
            "no_automatic_retry": True}


def publish(path, value, *, limit=RECORD_BYTES):
    from safeshift.fulltrain.ct1_run import publish_slot
    require(len(encode(value)) <= limit, "PILOT_RECORD_BOUND")
    publish_slot(path, value)


def validate_slots(root, plan, state):
    """Every source-bound slot remains original; rawless tokens are ambiguous."""
    from safeshift.fulltrain import ct1_run
    from safeshift.data.saved_reports import json_bytes, sha256, strict_json
    calls = root / "calls"
    if calls.exists():
        require(calls.is_dir() and not calls.is_symlink(), "PILOT_CALLS_DIRECTORY")
        require(all(p.is_dir() and not p.is_symlink() and re.fullmatch(r"\d{3}", p.name)
                    and int(p.name) < 144 for p in calls.iterdir()), "PILOT_SLOT_DIRECTORY")
    result = []
    sha = sha256(json_bytes(state))
    for index, (case, arm, image_sha) in enumerate(ct1_run.schedule(plan)):
        slot = calls / f"{index:03}"
        if slot.exists():
            for p in slot.iterdir():
                require(ct1_run.ENTRY.fullmatch("calls/000/" + p.name)
                        or ct1_run.PENDING.fullmatch("calls/000/" + p.name), "PILOT_SLOT_MEMBER")
                raw = read_regular(p, TOKEN_BYTES if "tokens.json" in p.name else RECORD_BYTES)
                if not p.name.startswith("."):
                    obj = strict_json(raw)
                    if p.name == "tokens.json":
                        prefix, returned = obj["input_ids"], obj["returned_ids"]
                        require(type(prefix) is list and 0 < len(prefix) <= 4800 and type(returned) is list
                                and len(returned) == 1 and type(returned[0]) is list
                                and returned[0][:len(prefix)] == prefix and 0 < len(returned[0]) - len(prefix) <= 768
                                and all(type(n) is int and 0 <= n < 151936 for n in prefix + returned[0]),
                                "PILOT_TOKEN_SHAPE")
                    if p.name == "raw.json":
                        require(type(obj.get("raw_text")) is str and type(obj.get("new_tokens")) is int
                                and 0 < obj["new_tokens"] <= 768 and type(obj.get("eos")) is bool
                                and type(obj.get("at_cap")) is bool, "PILOT_RAW_SHAPE")
        status, _ = ct1_run.slot_state(slot, case, arm, image_sha, sha)
        if status == "NOT_ATTEMPTED" and slot.exists() and any(slot.iterdir()):
            status = "TECHNICAL_ERROR"  # Any orphan pending record is ambiguous.
        result.append(status)
    require(len(result) == 144, "PILOT_144_SLOTS")
    return result


def parent_mount(value):
    """Bounded Dataset or attached Notebook Output discovery, never filesystem search."""
    base = Path("/kaggle/input")
    path = Path(value)
    require(path.is_absolute() and path.is_relative_to(base), "PILOT_PARENT_INPUT")
    parts = path.relative_to(base).parts
    if parts[:2] in (("datasets", "nguynanhtn"), ("notebooks", "nguynanhtn")):
        parts = parts[2:]
    require(len(parts) == 1 and re.fullmatch("[a-z0-9-]{1,100}", parts[0]), "PILOT_PARENT_MOUNT")
    found = [base.joinpath(*prefix, *parts) for prefix in ((), ("datasets", "nguynanhtn"), ("notebooks", "nguynanhtn"))
             if base.joinpath(*prefix, *parts).is_dir()]
    require(len(found) == 1, "PILOT_PARENT_MISSING_AMBIGUOUS")
    p = found[0]
    require(p.resolve() == p and not any(x.is_symlink() for x in (p, *p.parents)), "PILOT_PARENT_ALIAS")
    return p


def allowed_member(name):
    from safeshift.fulltrain import ct1_run
    if name.startswith("calls/"):
        return bool((ct1_run.ENTRY.fullmatch(name) or ct1_run.PENDING.fullmatch(name))
                    and int(name.split("/")[1]) < 144)
    roots = {"identity.json", "attempt.json", "config-summary.json", "parent-custody.json", "controller-failure.json",
             "export-status.json", "checkpoint-stability.json", "summary.json", "runs.json", "checksums.json",
             "no-model-needed.json", "call-admission-stop.json", "call-stop.json", "model-loaded.json", "model-load-start.json",
             "direct-checkpoint.json", "direct-checkpoint-trace.json", "direct-balloon-admission.jsonl",
             "driver-library-binding.json", "scratch-ownership.json", "wheel-cache-advice.json", "runtime-probe.json",
             "controller-worker-memory.json", "log_exports.json"}
    if name in roots or re.fullmatch(r"direct-ram-shortage-[0-9]{5}\.json", name):
        return True
    if re.fullmatch(r"(?:setup|probe|worker)-(?:supervisor|nvidia-smi)\.json", name):
        return True
    if re.fullmatch(r"(?:setup|probe|preload)-cache-advice\.json", name):
        return True
    if re.fullmatch(r"(?:setup|probe|preload)-reclaim-(?:before|after)-memory\.json", name):
        return True
    if re.fullmatch(r"(?:before|after)-wheel-cache-advice-memory\.json", name):
        return True
    if re.fullmatch(r"model-initialization-(?:entry|exit)-memory\.json", name):
        return True
    if re.fullmatch(r"before-model-load-ram-gate(?:-(?:before|failure)-memory)?\.json", name):
        return True
    if re.fullmatch(r"before-pilot-initialize-ram-gate(?:-(?:before|failure)-memory)?\.json", name):
        return True
    if name == "setup-ram-gate.json" or name == "runtime-probe-exit-memory.json":
        return True
    logs = {"setup.log", "probe.log", "worker.log", "setup/prebuilt-probe.log", "setup/venv.log",
            "setup/pip-bootstrap.log", "setup/offline-install.log", "setup/pip-check.log"}
    if name in logs or (name.endswith(".tail.txt") and name[:-9] in logs):
        return True
    return name in {"setup/prebuilt-runtime.json", "setup/runtime.json", "runtime-probe/software.json",
                    "runtime-probe/cuda.json", "runtime-probe/checkpoint-metadata.json", "runtime-probe/ram-gate.json",
                    "runtime-probe/before-gate-memory.json", "runtime-probe/gate-failure-memory.json",
                    "runtime-probe/driver-library-binding.json", "runtime-probe/probe-nvidia-smi.json"}


def archive_inventory(z):
    """Reject disallowed payloads and bombs before decompressing any member."""
    infos = z.infolist()
    require(len(infos) <= MAX_FILES and sum(i.file_size for i in infos) <= EXPANDED_BYTES,
            "PILOT_PARENT_ZIP_BOUND")
    names = set()
    for i in infos:
        name = PurePosixPath(i.filename)
        require(allowed_member(i.filename) and not i.is_dir() and not name.is_absolute() and name.as_posix() == i.filename
                and ".." not in name.parts and ":" not in i.filename and "\\" not in i.filename
                and stat.S_IFMT(i.external_attr >> 16) in (0, stat.S_IFREG) and i.filename not in names,
                "PILOT_PARENT_UNSAFE_MEMBER")
        names.add(i.filename)
        require(i.file_size <= (TOKEN_BYTES if i.filename.endswith("tokens.json") else
                               16 * 2**20 if i.filename.endswith((".log", ".log.tail.txt")) else 2**20),
                "PILOT_PARENT_MEMBER_BOUND")
    return infos


def verify_parent(archive, seal, state, *, parent=None, plan=None):
    """No core smoke/diagnostic ZIP can be promoted to pilot history."""
    from safeshift.fulltrain import ct1_run, supervision
    from safeshift.pilot.artifacts import verify_archive
    raw = read_regular(archive, ARCHIVE_BYTES)
    require(digest(raw) == seal, "PILOT_PARENT_OUTER_SHA")
    with ZipFile(archive) as z:
        archive_inventory(z)
        require(z.testzip() is None, "PILOT_PARENT_CRC")
        hashes = verify_archive(archive)
        require(decode(z.read("identity.json")) == state, "PILOT_PARENT_SERIES_MISMATCH")
        attempt = decode(z.read("attempt.json"))
        require(attempt["route"] == ROUTE and ATTEMPT.fullmatch(attempt["attempt_id"]), "PILOT_PARENT_ROUTE")
        if parent:
            require(attempt["attempt_id"] == parent["parent_attempt_id"]
                    and attempt["ordinal"] == parent["parent_ordinal"], "PILOT_PARENT_ATTEMPT")
        status = decode(z.read("export-status.json"))
        require(status["route"] == ROUTE and status["groups_closed"] is True and status["resumable"] is True,
                "PILOT_PARENT_NOT_RESUMABLE")
        receipts = {}
        for name in ct1_run.PROBED_PROCESS_RECEIPTS:
            require(name in hashes and z.getinfo(name).file_size <= RECORD_BYTES, "PILOT_PARENT_RECEIPT")
            receipts[name] = decode(z.read(name))
            require(supervision.process_group_closed(receipts[name]), "PILOT_PARENT_GROUP_NOT_CLOSED")
        require(receipts["setup-supervisor.json"]["status"] == receipts["probe-supervisor.json"]["status"] == "EXITED"
                and receipts["setup-supervisor.json"]["returncode"] == receipts["probe-supervisor.json"]["returncode"] == 0,
                "PILOT_PARENT_SETUP_PROBE")
        require(decode(z.read("checkpoint-stability.json")) == ct1_run.stability(z.read, probe_required=True),
                "PILOT_PARENT_STABILITY")
        call_files = {name: z.read(name) for name in hashes if name.startswith("calls/")}
        require(all(ct1_run.ENTRY.fullmatch(n) or ct1_run.PENDING.fullmatch(n) for n in call_files), "PILOT_PARENT_CALL_FILES")
        if plan is not None:
            from safeshift.pilot.artifacts import write_bytes, safe
            with tempfile.TemporaryDirectory(prefix="pilot-parent-check-") as directory:
                target = Path(directory)
                for name, raw in call_files.items():
                    write_bytes(safe(target, name), raw)
                states = validate_slots(target, plan, state)
                reconstruct(target, plan, state, states)
                require(decode(z.read("runs.json")) == decode((target / "runs.json").read_bytes())
                        and decode(z.read("summary.json")) == decode((target / "summary.json").read_bytes()),
                        "PILOT_PARENT_ACCOUNTING_MISMATCH")
        return call_files, attempt


@contextmanager
def call_budget(deadline):
    left = deadline - time.monotonic()
    require(sys.platform == "linux" and math.isfinite(left) and left > 0, "PILOT_CALL_DEADLINE")
    timer = Timer(left, lambda: os.kill(os.getpid(), signal.SIGKILL))
    timer.daemon = True
    timer.start()
    try:
        yield
    finally:
        timer.cancel()
        timer.join(timeout=.25)


class CheckedProcessor:
    """Observe CPU tokens before transfer/intent without replacing any tensor."""
    def __init__(self, processor, expected):
        self.processor, self.expected = processor, expected

    def __getattr__(self, name):
        return getattr(self.processor, name)

    def apply_chat_template(self, *args, **kwargs):
        import struct
        inputs = self.processor.apply_chat_template(*args, **kwargs)
        ids = inputs["input_ids"]
        require(ids.device.type == "cpu" and len(ids) == 1, "PILOT_CPU_TOKEN_CHECK")
        prefix = ids[0].tolist()
        require(len(prefix) == self.expected["input_tokens"]
                and inputs["image_grid_thw"].tolist() == self.expected["image_grid_thw"]
                and digest(struct.pack("<" + "q" * len(prefix), *prefix)) == self.expected["input_ids_sha256"],
                "PILOT_PRE_INTENT_CPU_ENVELOPE_DRIFT")
        return inputs


def execute(root, plan, state, images, backend, deadline, envelope, *, clock=time.monotonic, timer=call_budget):
    """One reservation per slot. No native replay or rawless token recovery."""
    from safeshift.fulltrain import ct1_run
    from safeshift.data.saved_reports import json_bytes, sha256
    import struct
    statuses = validate_slots(root, plan, state)
    binding_sha = sha256(json_bytes(state))
    longest = 0.0
    for index, (case, arm, image_sha) in enumerate(ct1_run.schedule(plan)):
        if statuses[index] != "NOT_ATTEMPTED":
            continue
        began = clock()
        needed = max(LIMITS["call_seconds"], 1.25 * longest) + 15
        if deadline - began <= needed:
            publish(root / "call-admission-stop.json", {"reason": "INSUFFICIENT_REMAINING_TIME", "next_slot": index,
                    "remaining_seconds": deadline - began, "required_seconds": needed, "automatic_retry": False})
            break
        slot = root / "calls" / f"{index:03}"
        expected = envelope[(case, arm)]
        backend.call_deadline = min(deadline - 10, began + LIMITS["call_seconds"])
        backend.call_vram = None
        original_processor = backend.processor
        backend.processor = CheckedProcessor(original_processor, expected)
        try:
            payload = ct1_run.read_sealed(images / (case + ".png"), image_sha, ct1_run.IMAGE_BYTES)
            def begin(detail):
                require(detail["max_new_tokens"] == 768 and detail["prompt_tokens"] == expected["input_tokens"]
                        and detail["image_grid_thw"] == expected["image_grid_thw"], "PILOT_CPU_ENVELOPE_DRIFT")
                publish(slot / "intent.json", {"case_id": case, "arm": arm, "image_sha256": image_sha,
                        "binding_sha256": binding_sha, **detail})
            def tokens(detail):
                require((slot / "intent.json").is_file(), "PILOT_TOKEN_INTENT_REQUIRED")
                publish(slot / "tokens.json", detail, limit=TOKEN_BYTES)
                prefix = detail["input_ids"]
                require(digest(struct.pack("<" + "q" * len(prefix), *prefix)) == expected["input_ids_sha256"],
                        "PILOT_INPUT_TOKEN_SHA_DRIFT")
            with timer(backend.call_deadline):
                raw = backend.generate(payload, arm, begin, tokens)
                publish(slot / "raw.json", {**raw, "tokens_sha256": digest((slot / "tokens.json").read_bytes())})
                publish(slot / "result.json", ct1_run._parsed(arm, raw))
                backend.finish_call()
                try:
                    ct1_run.publish_optional_memory(slot, backend.record_memory(), backend.call_deadline)
                except Exception:
                    pass  # Optional telemetry cannot undo durable raw/result.
                require(not backend.cleanup_error, "PILOT_CLEANUP_UNHEALTHY")
            longest = max(longest, clock() - began)
        except BaseException as error:
            # SIGKILL/power loss can leave only a pending intent; never imply no call.
            detail = {"type": type(error).__name__, "message": str(error)[:1000], "automatic_retry": False,
                      "case_id": case, "arm": arm, "index": index}
            try:
                detail["memory_at_failure"] = backend.record_memory()
                if (slot / "raw.json").is_file():
                    publish(root / "call-stop.json", {**detail, "returned_raw_preserved": True})
                else:
                    publish(slot / "failure.json", detail)
            except Exception:
                pass
            raise
        finally:
            backend.processor = original_processor


def layout(cfg, common):
    from safeshift.fulltrain import ct1_run
    from safeshift.pilot.artifacts import safe
    data = common.mount_path(cfg["pilot_input"], directory=True)
    plan, _ = ct1_run.admit(data, PLAN)
    software = common.mount_path(cfg["software_input"], directory=True)
    runtime = common.mount_path(cfg["runtime_input"], directory=True)
    checkpoint = common.mount_path(cfg["checkpoint"], directory=True)
    paths = (data, software, runtime, checkpoint)
    require(checkpoint.name == ct1_run.REVISION and len(set(paths)) == 4
            and not any(a.is_relative_to(b) for a in paths for b in paths if a != b), "PILOT_INPUT_LAYOUT")
    lock = decode(ct1_run.read_sealed(safe(software, ct1_run.SOFTWARE_MARKER), SOFTWARE, 2**20))["runtime_lock"]
    return data, plan, software, runtime, checkpoint, lock


def phase(args, cfg, common):
    from safeshift.fulltrain import ct1_native, ct1_smoke, environment, gpu_driver, memory, qwen
    from safeshift.pilot.artifacts import write
    root, deadline, scratch = args.job / "evidence", args.deadline, args.scratch
    data, plan, software, runtime, checkpoint, lock = layout(cfg, common)
    budgets = ct1_native.release_budgets([cfg["observed_driver"]])
    if args.command == "setup":
        environment.resources("qwen3", budgets, scratch, args.job, memory_receipt=root / "setup-ram-gate.json", include_ancestors=True)
        driver, _ = gpu_driver.locate()
        gpu_driver.hardware("qwen3", budgets, driver, root, "setup")
        ct1_smoke.setup(runtime, software, SOFTWARE, lock, args.repo, scratch, root / "setup", deadline)
        return
    common.require_closed_phase(root, "setup")
    if args.command == "probe":
        common.reclaim_setup(root, scratch, deadline, source_archives=False)
        memory.observe(root, "before-wheel-cache-advice")
        ct1_native.advise_locked_files(software / "wheels", {r["file"]: r["size"] for r in lock["wheels"]},
                                      root / "wheel-cache-advice.json", deadline)
        memory.observe(root, "after-wheel-cache-advice")
        try:
            write(root / "runtime-probe.json", ct1_native.probe_runtime(checkpoint, args.repo, lock,
                  [cfg["observed_driver"]], scratch, args.job, data, {**plan, "cases": plan["cases"][:1]}))
        finally:
            memory.observe(root, "runtime-probe-exit")
        return
    common.require_closed_phase(root, "probe")
    state = binding(cfg)
    require(decode(read_regular(root / "identity.json", RECORD_BYTES)) == state, "PILOT_IDENTITY_CHANGED")
    statuses = validate_slots(root, plan, state)
    if "NOT_ATTEMPTED" not in statuses:
        write(root / "no-model-needed.json", {"reason": "ALL_SLOTS_ALREADY_RESERVED_OR_RETURNED", "native_calls": 0})
        return
    require(type(args.loaded_fd) is int and args.loaded_fd >= 3 and type(args.loaded_by) in (int, float)
            and math.isfinite(args.loaded_by) and time.monotonic() < args.loaded_by <= deadline, "PILOT_MODEL_READY_PIPE")
    driver = gpu_driver.bind(root)
    memory.observe(root, "model-initialization-entry")
    try:
        backend = ct1_native.Backend(checkpoint, args.repo,
            before_load=lambda: common.admit_model_load(root, scratch, args.loaded_by, budgets, driver, source_archives=False),
            verified_load=lambda: ct1_smoke.verified(checkpoint, args.repo, root, args.loaded_by))
    finally:
        memory.observe(root, "model-initialization-exit")
    backend.input_device()
    write(root / "model-loaded.json", {"monotonic": time.monotonic(), "device_map": qwen.DEVICE_MAP,
          "generation": backend.config.to_dict(), "memory": backend.record_memory(), "weights_loaded": True})
    try:
        require(time.monotonic() < args.loaded_by and os.write(args.loaded_fd, b"1") == 1, "PILOT_READY_CUTOFF")
    finally:
        os.close(args.loaded_fd)
    envelope = decode(read_regular(Path(cfg["cpu_envelope_path"]), 2**20))["rows"]
    lookup = {(r["case_id"], r["arm"]): r for r in envelope}
    require(len(lookup) == len(envelope) == 144 and set(lookup) == {(c, a) for c, a, _ in common.ct1_run.schedule(plan)},
            "PILOT_144_CPU_ENVELOPE")
    execute(root, plan, state, data / "images", backend, deadline, lookup)


def initialize(root, cfg, plan):
    """Restore only sealed cumulative call records, never historical receipts."""
    from safeshift.pilot.artifacts import write, write_bytes, safe
    from safeshift.fulltrain import ct1_run
    state = binding(cfg)
    write(root / "identity.json", state)
    write(root / "attempt.json", {"route": ROUTE, "attempt_id": cfg["attempt_id"], "series_id": cfg["series_id"],
          "ordinal": cfg["ordinal"], "request_sha256": cfg["request_sha256"], "resume": cfg["resume"],
          "execution_actor": "OWNER_UI_ONLY", "pilot_commit": cfg["pilot_commit"]})
    write(root / "config-summary.json", {"mode": "pilot", "route": ROUTE, "loader_route": "CT1_DIRECT_SMOKE_V1",
          "checkpoint_stage_required": False, "runtime_probe_required": True})
    if cfg["resume"] is not None:
        parent = cfg["resume"]
        archive = parent_mount(parent["mount"]) / parent["archive_name"]
        calls, previous = verify_parent(archive, parent["archive_sha256"], state, parent=parent, plan=plan)
        for name, raw in calls.items():
            write_bytes(safe(root, name), raw)
        write(root / "parent-custody.json", {"archive_sha256": parent["archive_sha256"], "parent_attempt": previous,
              "collection_sha256": parent["collection_sha256"], "copied_call_files": len(calls),
              "provider_authentication": "TRUSTED_PREPARER_VERIFIED_COLLECTION; OFFLINE_VM_DOES_NOT_REAUTHENTICATE_PROVIDER"})
    validate_slots(root, plan, state)


def finalize(root, plan, state, *, phases_succeeded):
    from safeshift.fulltrain import ct1_run, ct1_smoke
    from safeshift.pilot.artifacts import write
    statuses = validate_slots(root, plan, state)
    reconstruct(root, plan, state, statuses)
    resumable = False
    try:
        stable = ct1_run.stable_journal(root)
        write(root / "checkpoint-stability.json", stable)
        ct1_smoke.validate_load(root)
        resumable = True
    except (OSError, ValueError, KeyError):
        pass
    counts = {s: statuses.count(s) for s in ("RETURNED", "TECHNICAL_ERROR", "NOT_ATTEMPTED")}
    outcome = ("PILOT144_COMPLETE" if counts["RETURNED"] == 144 else
               "FINISHED_WITH_TECHNICAL_ERRORS" if counts["NOT_ATTEMPTED"] == 0 else "PARTIAL")
    if not phases_succeeded:
        outcome = "PARTIAL_OR_BLOCKED"
    write(root / "export-status.json", {"route": ROUTE, "scope": SCOPE, "status": outcome, "groups_closed": True,
          "resumable": resumable, "coverage": counts, "scientific_utility": "NOT_SCORED", "GT_reads": 0,
          "TEST_reads": 0, "natural_eos": True, "no_global_exactly_once_claim": True})
    return outcome


def reconstruct(root, plan, state, statuses=None):
    """Keep evaluator's four-field records; never decode ambiguous tokens."""
    from collections import Counter
    from safeshift.fulltrain import ct1_run
    from safeshift.evaluation.ct1_contract import ARMS, parse
    from safeshift.evaluation.ct1_pilot import MODEL_ID, REVISION
    from safeshift.data.saved_reports import json_bytes, sha256
    from safeshift.pilot.artifacts import write
    statuses = validate_slots(root, plan, state) if statuses is None else statuses
    rows, parsed, caps = [], {a: Counter() for a in ARMS}, Counter()
    intents = uncertain = token_only = 0
    for i, (case, arm, _) in enumerate(ct1_run.schedule(plan)):
        slot = root / "calls" / f"{i:03}"
        status = statuses[i]
        raw = decode(read_regular(slot / "raw.json", RECORD_BYTES)) if status == "RETURNED" else None
        rows.append({"case_id": case, "arm": arm, "attempt_status": status, "raw_text": raw["raw_text"] if raw else None})
        parsed[arm][parse(arm, raw["raw_text"]).status if raw else status] += 1
        if raw:
            caps[arm] += raw["at_cap"]
        intents += (slot / "intent.json").is_file()
        uncertain += status == "TECHNICAL_ERROR" and not (slot / "intent.json").is_file()
        token_only += status == "TECHNICAL_ERROR" and (slot / "tokens.json").is_file()
    write(root / "runs.json", {"model_id": MODEL_ID, "revision": REVISION, "plan_sha256": PLAN,
          "prompt_sha256": state["prompt_sha256"], "runtime_sha256": sha256(json_bytes(state)), "records": rows})
    write(root / "summary.json", {"scope": "PILOT", "planned_calls": 144, "durable_native_intents": intents,
          "uncertain_intents": uncertain, "returned": statuses.count("RETURNED"),
          "technical_error": statuses.count("TECHNICAL_ERROR"), "not_attempted": statuses.count("NOT_ATTEMPTED"),
          "durable_tokens_without_raw": token_only, "arm_status_counts": {a: dict(v) for a, v in parsed.items()},
          "token_cap_hits_by_arm": {a: caps[a] for a in ARMS},
          "interpretation": "NATIVE_INTENT_IS_A_RESERVATION_NOT_COMPLETION"})


def supervise(args, cfg, common):
    from safeshift.fulltrain import ct1_run, provision, supervision, memory
    from safeshift.pilot.artifacts import write, export, verify_archive
    require(sys.platform == "linux" and args.job.parent == Path("/kaggle/working")
            and args.job.name == cfg["attempt_id"], "PILOT_KAGGLE_OUTPUT")
    require(math.isfinite(args.deadline) and time.monotonic() + 125 < args.deadline <= time.monotonic() + 5100,
            "PILOT_GLOBAL_DEADLINE")
    require(not args.job.exists() and not args.job.with_suffix(".zip").exists(), "PILOT_NO_RETRY_OVERWRITE")
    args.job.mkdir()
    root = args.job / "evidence"
    root.mkdir()
    scratch = Path(tempfile.mkdtemp(prefix=cfg["attempt_id"] + "-", dir="/tmp"))
    env = provision.clean_env(args.repo, scratch)
    env.update(PYTORCH_ALLOC_CONF="expandable_segments:True", CUDA_VISIBLE_DEVICES="0,1", TEMP=str(scratch), TMP=str(scratch),
               OMP_NUM_THREADS="2", MKL_NUM_THREADS="2")
    info = scratch.stat()
    write(root / "scratch-ownership.json", {"device": info.st_dev, "inode": info.st_ino})
    succeeded, initialized, worker_memory, plan = False, False, None, None
    def launch(name, python, cutoff, ready=None):
        cmd = [str(python), "-B", str(Path(__file__).resolve()), name, "--config", str(args.config), "--repo", str(args.repo),
               "--job", str(args.job), "--scratch", str(scratch), "--deadline", str(cutoff)]
        watch = {}
        if ready:
            r, w = ready
            loaded_by = min(cutoff, time.monotonic() + 900)
            cmd += ["--loaded-fd", str(w), "--loaded-by", str(loaded_by)]
            watch = {"pass_fds": (w,), "readiness": (r, loaded_by)}
        result = supervision.run(cmd, cwd=args.repo, env=env, deadline=cutoff, log=root / (name + ".log"),
              receipt=root / (name + "-supervisor.json"), max_log_bytes=16 * 2**20,
              watch_log_root=root / "setup" if name == "setup" else None, **watch)
        persisted = decode(ct1_run.read_controller_record(root, name + "-supervisor.json"))
        require(result["status"] == persisted["status"] == "EXITED" and result["returncode"] == persisted["returncode"] == 0
                and supervision.process_group_closed(persisted), "PILOT_PHASE_FAILED_" + name)
    try:
        with supervision.parent_deadline(args.deadline - 125, "pilot_initialize"):
            memory.ct1_ram_gate(root, "before-pilot-initialize-ram-gate", 16 * 2**30)
            _, plan, *_ = layout(cfg, common)
            initialize(root, cfg, plan)
            initialized = True
        launch("setup", sys.executable, min(args.deadline - 125, time.monotonic() + 600))
        python = scratch / "qwen-software/venv/bin/python"
        env.update(SAFESHIFT_WORKER_PYTHON=str(python), SAFESHIFT_RUNTIME_ROOT=str(python.parent.parent))
        launch("probe", python, min(args.deadline - 125, time.monotonic() + 240))
        r, w = os.pipe()
        try:
            os.set_blocking(r, False)
            with common.observe_worker_load(root, cutoff=args.deadline - 120) as worker_memory:
                launch("worker", python, args.deadline - 125, (r, w))
        finally:
            os.close(r)
            os.close(w)
        succeeded = True
    except BaseException as error:
        write(root / "controller-failure.json", {"type": type(error).__name__, "message": str(error)[:1000], "automatic_retry": False})
    closed = True
    for phase in ("setup", "probe", "worker"):
        p = root / (phase + "-supervisor.json")
        if not p.exists():
            if (root / (phase + ".log")).exists():
                closed = False
            continue
        try:
            closed = closed and supervision.process_group_closed(decode(read_regular(p, RECORD_BYTES)))
        except (OSError, ValueError):
            closed = False
    if not closed:
        write(args.job / "LOOSE_UNVERIFIED_GROUP.json", {"status": "LOOSE_UNVERIFIED_GROUP", "resumable": False})
        return
    try:
        common.publish_worker_memory(root, worker_memory, min(args.deadline, time.monotonic() + 5))
    except (OSError, ValueError, TimeoutError):
        pass
    with supervision.parent_deadline(args.deadline, "pilot_export"):
        if not initialized:
            write(root / "export-status.json", {"route": ROUTE, "status": "INITIALIZATION_BLOCKED", "groups_closed": True, "resumable": False})
        else:
            finalize(root, plan, binding(cfg), phases_succeeded=succeeded)
        files = list(root.rglob("*"))
        require(len(files) <= MAX_FILES and sum(p.stat().st_size for p in files if p.is_file()) <= EXPANDED_BYTES,
                "PILOT_EXPORT_BOUND")
        stage = args.job / "export-stage"
        stage.mkdir()
        pending = stage / (cfg["attempt_id"] + ".zip")
        export(root, pending)
        verify_archive(pending)
        require(pending.stat().st_size <= ARCHIVE_BYTES, "PILOT_COMPRESSED_ZIP_BOUND")
        final = Path("/kaggle/working") / pending.name
        require(not final.exists() and not Path(str(final) + ".sha256.json").exists(), "PILOT_EXPORT_EXISTS")
        os.link(Path(str(pending) + ".sha256.json"), Path(str(final) + ".sha256.json"))
        os.link(pending, final)
        pending.unlink()
        Path(str(pending) + ".sha256.json").unlink()
        fd = os.open(final.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        print("PILOT_EXPORT", final, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("supervise", "setup", "probe", "worker"))
    for name in ("config", "repo", "job"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--scratch", type=Path)
    parser.add_argument("--deadline", type=float, required=True)
    parser.add_argument("--loaded-fd", type=int)
    parser.add_argument("--loaded-by", type=float)
    args = parser.parse_args()
    cfg = config(args.config)
    require(math.isfinite(args.deadline) and time.monotonic() < args.deadline, "PILOT_EXPIRED")
    require(args.repo.is_absolute() and args.repo.resolve() == args.repo
            and args.repo.parent == Path("/kaggle/working") and args.repo.name == "ct1-source-" + cfg["attempt_id"],
            "PILOT_CORE_DIRECTORY")
    require(args.job.parent == Path("/kaggle/working") and args.job.name == cfg["attempt_id"] and not args.job.is_symlink(),
            "PILOT_JOB_DIRECTORY")
    sys.path.insert(0, str(args.repo))
    from scripts import run_ct1_native_pilot as common
    if args.command == "supervise":
        supervise(args, cfg, common)
    else:
        require(args.scratch is not None and args.scratch.is_dir(), "PILOT_SCRATCH_REQUIRED")
        phase(args, cfg, common)


if __name__ == "__main__":
    main()
