"""Prepare Owner-only pilot notebooks; never upload, submit, infer or score."""
from argparse import ArgumentParser
import base64
import gzip
import hashlib
import io
import json
from pathlib import Path
import secrets
import tempfile
from zipfile import ZipFile

from safeshift import ct1_pilot as pilot
from safeshift.data.saved_reports import git
from safeshift.kaggle_handoff import lock
from safeshift.pilot.artifacts import write, write_bytes, safe
from scripts.build_ct1_evidence_notebooks import notebook
from scripts.build_ct1_kaggle_notebooks import BOOTSTRAP, ROOT
from scripts.prepare_ct1_native_pilot import source_payload


def render(spec, auxiliary, envelope):
    """Embed new controller separately; the proven source/10 is not relabeled."""
    code = BOOTSTRAP
    old = 'r"ct1-(?:smoke-)?[0-9a-f]{12}"'
    assert code.count(old) == 1
    code = code.replace(old, 'r"ct1-pilot48-[0-9a-f]{12}"')
    code = code.replace('"configs/pilot/classification_c1.txt", "configs/pilot/pip_bootstrap.json"}',
                        '"configs/pilot/classification_c1.txt", "configs/pilot/pip_bootstrap.json", "configs/ct1_cpu_runtime.json"}')
    code = code.replace('("pilot_input", "software_input", "checkpoint")',
                        '("pilot_input", "software_input", "checkpoint", "runtime_input")')
    code = code[:code.index('with (repo / "owner-run.json")')]
    for name, raw in (("AUX", auxiliary), ("ENVELOPE", envelope)):
        packed = gzip.compress(raw, mtime=0)
        code += (f"\n{name}_GZIP={base64.b64encode(packed).decode()!r}\n"
                 f"{name}_SHA={pilot.digest(raw)!r}\n{name}_PACKED_SHA={pilot.digest(packed)!r}\n")
    code += '''
import gzip
def unpack_exact(encoded,packed_sha,raw_sha,limit):
    packed=base64.b64decode(encoded,validate=True)
    assert hashlib.sha256(packed).hexdigest()==packed_sha
    with gzip.GzipFile(fileobj=io.BytesIO(packed),mode='rb') as stream:
        raw=stream.read(limit+1)
        assert not stream.read(1)
    assert len(raw)<=limit and hashlib.sha256(raw).hexdigest()==raw_sha
    return raw
auxiliary=base/('pilot48-aux-'+OWNER['run_id'])
auxiliary.mkdir(exist_ok=False)
code_path=auxiliary/'pilot_controller.py'
envelope_path=auxiliary/'cpu-envelope.json'
for path,raw in ((code_path,unpack_exact(AUX_GZIP,AUX_PACKED_SHA,AUX_SHA,131072)),
                 (envelope_path,unpack_exact(ENVELOPE_GZIP,ENVELOPE_PACKED_SHA,ENVELOPE_SHA,2**20))):
    with path.open('xb') as stream:
        stream.write(raw);stream.flush();os.fsync(stream.fileno())
owner_values.pop('run_id')
owner_values.update(pilot_auxiliary_sha256=AUX_SHA,cpu_envelope_path=str(envelope_path),cpu_envelope_sha256=ENVELOPE_SHA)
config_path=auxiliary/'pilot-owner.json'
with config_path.open('x',encoding='utf-8') as stream:
    json.dump(owner_values,stream,allow_nan=False);stream.flush();os.fsync(stream.fileno())
clean={k:os.environ[k] for k in ('PATH','LANG','LC_ALL') if k in os.environ}
clean.update(PYTHONNOUSERSITE='1',PYTHONDONTWRITEBYTECODE='1',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TEMP=str(base),TMP=str(base),TMPDIR=str(base))
deadline=notebook_started+5100
assert time.monotonic()<deadline-125,'PILOT_EXPORT_RESERVE'
command=[sys.executable,'-B',str(code_path),'supervise','--repo',str(repo),'--config',str(config_path),
         '--job',str(base/OWNER['attempt_id']),'--deadline',str(deadline)]
result=subprocess.run(command,cwd=repo,env=clean,timeout=max(.001,notebook_started+5250-time.monotonic()),check=False)
print('Inspect export-status.json, summary.json and raw calls; Kaggle COMPLETE alone is not pilot success.')
print('Download the ZIP + SHA sidecar. Stop Session before any continuation; keep every partial/error.')
result.check_returncode()
'''
    code = "try:\n" + "".join("    " + line + "\n" for line in code.splitlines()) + "finally:\n    signal.setitimer(signal.ITIMER_REAL,0)\n"
    cfg = pilot.decode(pilot.encode({**spec["owner"], "run_id": spec["owner"]["attempt_id"],
                                    "request_sha256": pilot.digest(pilot.encode(spec))}))
    constants = (f"SOURCE={spec['source']!r}\nSOURCE_COMMIT={pilot.CORE_COMMIT!r}\n"
                 f"SOURCE_ZIP_SHA256={pilot.CORE_CAPSULE!r}\nOWNER={cfg!r}\n")
    observe = '''import time
notebook_started=time.monotonic()
import signal
def pilot_outer_timeout(signum,frame):raise TimeoutError('PILOT_OUTER_DEADLINE')
signal.signal(signal.SIGALRM,pilot_outer_timeout)
signal.setitimer(signal.ITIMER_REAL,5300)
try:
    import subprocess
    gpu_query=subprocess.run(['nvidia-smi','--query-gpu=index,name,driver_version,memory.free','--format=csv,noheader,nounits'],capture_output=True,text=True,check=True,timeout=10)
    print(gpu_query.stdout.strip())
except BaseException:
    signal.setitimer(signal.ITIMER_REAL,0)
    raise
'''
    intro = f'''# SafeShift CT1 — Pilot 48 ảnh A/E/S
CHỈ CHUẨN BỊ: notebook này chưa được chạy trong task chuẩn bị; Owner mở quyền pilot riêng trước khi Run.
48 ảnh TRAIN mù × A/E/S =144 ô. EOS tự nhiên, tối đa768token, không ép đủ768; giữ nguyên FP16/SDPA/model/revision/device map/C1/parser/cohort. Không GT/TEST/chấm điểm.
Private • Internet Off • T4×2 • tối đa90phút/job. Không retry. Dừng nhận call khi thời gian không đủ, lưu raw trước parse, xuất phần đã làm. INVALID và TECHNICAL_ERROR giữ nguyên.
Core là source/10 commit{pilot.CORE_COMMIT[:7]} đã kiểm chứng; controller pilot có commit/SHA riêng. Gắn5Input: ct1-reviewed-source v10, ct1-train48/checkpoint/software/cpu-runtime đều v1.
Nếu cần tiếp tục: Stop Session, thu và xác minh ZIP+sidecar+terminal trước; chuẩn bị notebook tiếp theo với nonce mới và Output cha đã khóa hash. Không chạy lại notebook cũ. Không có khóa phân tán giữa các VM; Owner chỉ chạy một phiên/lượt đã chuẩn bị.
Các lượt smoke và diagnostic trước không được nhập làm kết quả pilot. Không đảm bảo đủ144câu trong một job; không tự chia job hay mở lượt kế tiếp.
'''
    if spec["owner"]["resume"]:
        intro += "\nLượt tiếp tục: gắn thêm Output notebook cha đúng phiên bản trong hồ sơ. Chỉ NOT_ATTEMPTED được gọi; mọi intent/tokens/error/partial cũ giữ nguyên, không decode lại token thiếu raw.\n"
    raw = notebook([("intro", "markdown", intro), ("gpu-observe", "code", observe),
                    ("owner-settings", "code", constants), ("pilot", "code", code)])
    if len(raw) >= 950000:
        raise ValueError("PILOT_NOTEBOOK_SOURCE_TOO_LARGE")
    return raw


def parent_from_collection(collection_path, parent_notebook, mount, cfg, plan):
    """Consume a real collected parent, not a status typed into notebook settings."""
    from safeshift.internvl3763_operator import code_hash
    import re
    raw = pilot.read_regular(collection_path, 65536)
    c = pilot.decode(raw)
    pilot.require(c["reconciled"] is True and c["private"] is True and c["enable_gpu"] is True
                  and c["enable_internet"] is False and c["machine_shape"] == "NvidiaTeslaT4"
                  and c["status"] in ("COMPLETE", "ERROR", "CANCELLED", "CANCEL_ACKNOWLEDGED")
                  and c["job"].startswith("nguynanhtn/") and type(c["version"]) is int and c["version"] > 0,
                  "PILOT_AUTHENTIC_TERMINAL_COLLECTION_REQUIRED")
    pilot.require(re.fullmatch(r"/kaggle/input/(?:(?:datasets|notebooks)/nguynanhtn/)?[a-z0-9-]{1,100}", mount)
                  and mount.rsplit("/", 1)[-1] == c["job"].split("/", 1)[1], "PILOT_PARENT_MOUNT_JOB_BINDING")
    book = pilot.read_regular(parent_notebook, 950000)
    pilot.require(code_hash(pilot.decode(book)) == c["code_sha256"], "PILOT_COLLECTED_PARENT_NOTEBOOK")
    from scripts.collect_ct1_pilot import notebook_owner
    previous = notebook_owner(book)
    pilot.require(previous["series_id"] == cfg["series_id"] and previous["pilot_auxiliary_sha256"] == cfg["pilot_auxiliary_sha256"]
                  and previous["cpu_envelope_sha256"] == cfg["cpu_envelope_sha256"] and previous["limits"] == pilot.LIMITS,
                  "PILOT_PARENT_PREPARED_SOURCE_BINDING")
    hosted = pilot.read_regular(collection_path.parent / "provider-code.ipynb", 2**20)
    pilot.require(pilot.digest(hosted) == c["provider_source_sha256"] and code_hash(pilot.decode(hosted)) == c["code_sha256"],
                  "PILOT_HOSTED_PARENT_CODE")
    archives = c["archives"]
    pilot.require(type(archives) is list and len(archives) == 1, "PILOT_ONE_PARENT_ARCHIVE")
    item = archives[0]
    pilot.require(item["file"].endswith(".zip") and pilot.ATTEMPT.fullmatch(item["file"][:-4]), "PILOT_PARENT_ARCHIVE_FILENAME")
    archive = collection_path.parent / item["file"]
    calls, attempt = pilot.verify_parent(archive, item["sha256"], pilot.binding(cfg), plan=plan)
    pilot.require(attempt["attempt_id"] == previous["attempt_id"] and attempt["ordinal"] == previous["ordinal"],
                  "PILOT_PARENT_ARCHIVE_NOTEBOOK_ATTEMPT")
    with tempfile.TemporaryDirectory(prefix="pilot-parent-") as directory:
        root = Path(directory)
        for name, value in calls.items():
            write_bytes(safe(root, name), value)
        states = pilot.validate_slots(root, plan, pilot.binding(cfg))
        pilot.require("NOT_ATTEMPTED" in states, "PILOT_SERIES_FINISHED_NO_CONTINUATION")
    pilot.require(item["file"] == attempt["attempt_id"] + ".zip", "PILOT_PARENT_NAME")
    return {"mount": mount, "archive_name": item["file"], "archive_sha256": item["sha256"],
            "parent_attempt_id": attempt["attempt_id"], "parent_ordinal": attempt["ordinal"],
            "parent_job": c["job"], "parent_version": c["version"], "collection_sha256": pilot.digest(raw),
            "parent_code_sha256": c["code_sha256"]}, attempt


def prepare(commit, envelope_path, output, registry, *, plan_path, parent_collection=None, parent_notebook=None, parent_mount=None):
    import re
    pilot.require(re.fullmatch("[0-9a-f]{40}", commit) is not None, "PILOT_EXACT_COMMIT")
    aux = git(ROOT, "show", commit + ":safeshift/ct1_pilot.py")
    capsule = source_payload(pilot.CORE_COMMIT, direct_smoke=True)
    pilot.require(pilot.digest(capsule) == pilot.CORE_CAPSULE, "PILOT_UNCHANGED_CORE_CAPSULE")
    env = pilot.read_regular(envelope_path, 2**20)
    cpu = pilot.decode(env)
    pilot.require(pilot.digest(env) == pilot.CPU_ENVELOPE
                  and len(cpu["rows"]) == len({(r["case_id"], r["arm"]) for r in cpu["rows"]}) == 144,
                  "PILOT_SEALED_CPU144_ENVELOPE")
    plan_raw = pilot.read_regular(plan_path, 65536)
    pilot.require(pilot.digest(plan_raw) == pilot.PLAN, "PILOT_EXACT_COHORT_PLAN")
    plan = pilot.decode(plan_raw)
    owner = {"route": pilot.ROUTE, "scope": pilot.SCOPE, "execution_actor": "OWNER_UI_ONLY", "limits": pilot.LIMITS,
             "core_commit": pilot.CORE_COMMIT, "core_capsule_sha256": pilot.CORE_CAPSULE, "pilot_commit": commit,
             "plan_sha256": pilot.PLAN, "software_marker_sha256": pilot.SOFTWARE, "approved_drivers": [],
             "pilot_input": "/kaggle/input/ct1-train48", "software_input": "/kaggle/input/ct1-qwen-software",
             "runtime_input": "/kaggle/input/ct1-qwen-cpu-runtime",
             "checkpoint": "/kaggle/input/ct1-qwen-checkpoint/0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
             "attempt_id": "ct1-pilot48-" + secrets.token_hex(6), "series_id": "ct1-series-" + secrets.token_hex(6),
             "ordinal": 0, "resume": None, "pilot_auxiliary_sha256": pilot.digest(aux), "cpu_envelope_sha256": pilot.digest(env)}
    if parent_collection is not None:
        pilot.require(parent_notebook is not None and parent_mount is not None, "PILOT_PARENT_ARGUMENTS")
        # Read identity only after bounding and verifying parent archive membership.
        c = pilot.decode(pilot.read_regular(parent_collection, 65536))
        item, = c["archives"]
        archive = parent_collection.parent / item["file"]
        pilot.require(item["file"].endswith(".zip") and pilot.ATTEMPT.fullmatch(item["file"][:-4]), "PILOT_PARENT_FILENAME")
        pilot.require(pilot.digest(pilot.read_regular(archive, pilot.ARCHIVE_BYTES)) == item["sha256"], "PILOT_PARENT_SHA")
        with ZipFile(archive) as z:
            pilot.archive_inventory(z)
            from safeshift.pilot.artifacts import verify_archive
            verify_archive(archive)
            i = z.getinfo("identity.json")
            pilot.require(i.file_size <= 65536, "PILOT_PARENT_IDENTITY_BOUND")
            identity = pilot.decode(z.read(i))
        owner["series_id"] = identity["run_id"]
        parent, attempt = parent_from_collection(parent_collection, parent_notebook, parent_mount, owner, plan)
        owner.update(resume=parent, ordinal=attempt["ordinal"] + 1)
    spec = {"kind": "PILOT48_OWNER_NOTEBOOK_PREPARATION_ONLY", "source": "/kaggle/input/ct1-reviewed-source", "owner": owner,
            "execution_this_task": "NOT_AUTHORIZED_NOT_RUN", "inputs": {
                "source": "nguynanhtn/ct1-reviewed-source/10", "pilot_input": "nguynanhtn/ct1-train48/1",
                "software_input": "nguynanhtn/ct1-qwen-software/1", "runtime_input": "nguynanhtn/ct1-qwen-cpu-runtime/1",
                "checkpoint": "nguynanhtn/ct1-qwen-checkpoint/1"}}
    raw = render(spec, aux, env)
    registry.mkdir(parents=True, exist_ok=True)
    with lock(registry):
        if owner["ordinal"] == 0:
            pilot.require(not any(p.is_dir() and pilot.SERIES.fullmatch(p.name) for p in registry.iterdir()),
                          "PILOT_EXISTING_SERIES_USE_VERIFIED_CONTINUATION")
        series = registry / owner["series_id"]
        series.mkdir(exist_ok=True)
        for n in range(owner["ordinal"]):
            p = series / f"{n:03}-prepared.json"
            prior = pilot.decode(pilot.read_regular(p, 65536))
            if n == owner["ordinal"] - 1:
                pilot.require(prior["attempt_id"] == owner["resume"]["parent_attempt_id"]
                              and prior["notebook_code_sha256"] == owner["resume"]["parent_code_sha256"],
                              "PILOT_PARENT_NOT_IN_PREPARATION_REGISTRY")
                witness = series / f"{n:03}-collected.json"
                data = {"collection_sha256": owner["resume"]["collection_sha256"], "job": owner["resume"]["parent_job"],
                        "version": owner["resume"]["parent_version"]}
                if witness.exists():
                    pilot.require(pilot.decode(witness.read_bytes()) == data, "PILOT_COLLECTION_FORK")
                else:
                    write(witness, data)
            else:
                pilot.read_regular(series / f"{n:03}-collected.json", 65536)
        reservation = series / f"{owner['ordinal']:03}-preparation-intent.json"
        write(reservation, {"kind": "LOCAL_PREPARATION_INTENT_NOT_NATIVE_RESERVATION", "attempt_id": owner["attempt_id"],
              "spec_sha256": pilot.digest(pilot.encode(spec)), "no_execution_authority": True})
        output.mkdir(parents=True, exist_ok=False)
        write(output / "request.json", spec)
        write_bytes(output / "pilot_controller.py", aux)
        write_bytes(output / "cpu-envelope.json", env)
        write_bytes(output / "SafeShift_CT1_PILOT48_OWNER.ipynb", raw)
        from safeshift.internvl3763_operator import code_hash
        manifest = {"status": "PREPARED_NOT_RUN_AUDIT_PENDING", "pilot_commit": commit, "core_commit": pilot.CORE_COMMIT,
                    "source_capsule_sha256": pilot.CORE_CAPSULE, "pilot_auxiliary_sha256": pilot.digest(aux),
                    "cpu_envelope_sha256": pilot.digest(env), "notebook_sha256": pilot.digest(raw), "notebook_bytes": len(raw),
                    "request_sha256": pilot.digest(pilot.encode(spec)), "attempt_id": owner["attempt_id"],
                    "series_id": owner["series_id"], "ordinal": owner["ordinal"], "inputs": spec["inputs"],
                    "source_dataset_unchanged": "nguynanhtn/ct1-reviewed-source/10", "provider_mutations": 0}
        write(output / "manifest.json", manifest)
        write(series / f"{owner['ordinal']:03}-prepared.json", {**manifest, "notebook_code_sha256": code_hash(pilot.decode(raw))})
    return manifest


def main():
    parser = ArgumentParser(description=__doc__)
    for name in ("commit", "envelope", "plan", "output", "registry"):
        parser.add_argument("--" + name, required=True, type=str if name == "commit" else Path)
    parser.add_argument("--parent-collection", type=Path)
    parser.add_argument("--parent-notebook", type=Path)
    parser.add_argument("--parent-mount")
    a = parser.parse_args()
    print(json.dumps(prepare(a.commit, a.envelope, a.output, a.registry, plan_path=a.plan,
          parent_collection=a.parent_collection, parent_notebook=a.parent_notebook, parent_mount=a.parent_mount)))


if __name__ == "__main__":
    main()
