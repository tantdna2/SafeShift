"""Render the sealed checkpoint-only Kaggle CPU notebook from an exact commit."""

from argparse import ArgumentParser
import base64
import hashlib
from io import BytesIO
from pathlib import Path
import re
import subprocess
import textwrap
from zipfile import ZipFile

from scripts.build_ct1_evidence_notebooks import notebook
from scripts.run_ct1_direct_kaggle_cpu import ORACLE_SHA, REPO

PATHS = ("safeshift", "scripts/verify_ct1_direct_cpu.py", "scripts/run_ct1_direct_kaggle_cpu.py",
         "configs/fulltrain/qwen3.json", "configs/pilot/pip_bootstrap.json")

BOOTSTRAP = r"""import base64
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path, PurePosixPath
import stat
import subprocess
import sys
import tempfile
import time
from zipfile import ZipFile

started = time.monotonic()
base = Path("/kaggle/working")
assert sys.platform == "linux" and base.resolve() == base and base.is_dir(), "KAGGLE_LINUX_REQUIRED"
out = base / ("ct1-direct-cpu-" + CAPSULE_SHA[:12])
out.mkdir(exist_ok=False)

def unpack(encoded, expected, limit):
    data = base64.b64decode("".join(encoded.split()), validate=True)
    assert 0 < len(data) <= limit and hashlib.sha256(data).hexdigest() == expected, "DIAGNOSTIC_SEAL"
    return data

try:
    work = Path(tempfile.mkdtemp(prefix="ct1-direct-cpu-", dir="/tmp"))
    repo, runtime = work / "repo", work / "runtime"
    repo.mkdir()
    runtime.mkdir()
    with ZipFile(BytesIO(unpack(CAPSULE, CAPSULE_SHA, 8 * 2**20))) as source:
        members = [item for item in source.infolist() if not item.is_dir()]
        names = {item.filename for item in members}
        assert len(names) == len(members) <= 512
        assert sum(item.file_size for item in members) <= 16 * 2**20
        for item in members:
            name = item.filename
            path = PurePosixPath(name)
            assert not path.is_absolute() and path.as_posix() == name and ".." not in path.parts
            assert ":" not in name and chr(92) not in name and not stat.S_ISLNK(item.external_attr >> 16)
            assert (name.startswith("safeshift/") and name.endswith(".py")) or name in EXACT_FILES
            target = repo.joinpath(*path.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(source.read(item))
    assert set(EXACT_FILES) <= names, "DIAGNOSTIC_SOURCE_INCOMPLETE"
    sealed_oracle = repo / "oracle.json"
    with sealed_oracle.open("xb") as stream:
        stream.write(unpack(ORACLE, ORACLE_SHA, 2**20))
    env = {key: os.environ[key] for key in ("PATH", "LANG", "LC_ALL") if key in os.environ}
    env.update(CUDA_VISIBLE_DEVICES="", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
               PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1",
               TMPDIR=str(runtime), TMP=str(runtime), TEMP=str(runtime), HOME=str(runtime))
    command = [sys.executable, "-B", "-m", "scripts.run_ct1_direct_kaggle_cpu", "supervise",
               "--out", str(out), "--scratch", str(runtime), "--start", str(started),
               "--inputs", "/kaggle/input", "--oracle", str(sealed_oracle),
               "--commit", SOURCE_COMMIT, "--capsule", CAPSULE_SHA]
    subprocess.run(command, cwd=repo, env=env, check=True,
                   timeout=max(0.001, started + 1190 - time.monotonic()))
except Exception as error:
    with (out / "bootstrap-failure.json").open("x", encoding="utf-8") as stream:
        json.dump({"status": "BLOCKED", "error_type": type(error).__name__,
                   "elapsed_seconds": time.monotonic() - started, "automatic_retry": False,
                   "scope": "CHECKPOINT_ONLY", "model_calls": 0}, stream)
    print("BLOCKED — thu evidence đã lưu, không chạy lại.")
    raise
"""


def literal(raw):
    return '"""\n' + "\n".join(textwrap.wrap(base64.b64encode(raw).decode("ascii"), 100)) + '\n"""\n'


def render(commit, oracle):
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("CT1_CPU_EXACT_COMMIT")
    if len(oracle) > 2**20 or hashlib.sha256(oracle).hexdigest() != ORACLE_SHA:
        raise ValueError("CT1_CPU_ORACLE_SHA")
    capsule = subprocess.check_output(["git", "archive", "--format=zip", commit, *PATHS], cwd=REPO)
    if not 0 < len(capsule) <= 8 * 2**20:
        raise ValueError("CT1_CPU_CAPSULE_BOUND")
    with ZipFile(BytesIO(capsule)) as source:
        files = [item for item in source.infolist() if not item.is_dir()]
        if (len(files) > 512 or sum(item.file_size for item in files) > 16 * 2**20
                or any(not (item.filename.startswith("safeshift/") and item.filename.endswith(".py"))
                       and item.filename not in PATHS[1:] for item in files)):
            raise ValueError("CT1_CPU_CAPSULE_INVENTORY")
    sha = hashlib.sha256(capsule).hexdigest()
    settings = (f"SOURCE_COMMIT = {commit!r}\nCAPSULE_SHA = {sha!r}\nORACLE_SHA = {ORACLE_SHA!r}\n"
                f"EXACT_FILES = {PATHS[1:]!r}\nCAPSULE = " + literal(capsule) + "ORACLE = " + literal(oracle))
    result = notebook([
        ("intro", "markdown", "# SafeShift CT1 — Diagnostic checkpoint trên CPU\n\n"
         "Chạy một lần sau khi Owner duyệt. Private, Accelerator None, Internet Off. "
         "Gắn hai Dataset v1 ct1-qwen-checkpoint và ct1-qwen-software. "
         "Không gắn source Dataset, ảnh, GT hoặc TEST. Source và oracle đã được niêm phong trong notebook. "
         "Thời lượng tối đa 20 phút. Mở Output để lấy ZIP, checksum và trạng thái.\n"),
        ("sealed", "code", settings),
        ("checkpoint-cpu", "code", BOOTSTRAP),
    ])
    return result, sha


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--oracle", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with args.oracle.open("rb") as stream:
        result, source_sha = render(args.commit, stream.read(2**20 + 1))
    with args.output.open("xb") as stream:
        stream.write(result)
    print(f"source capsule SHA-256 {source_sha}")
    print(f"notebook SHA-256 {hashlib.sha256(result).hexdigest()}")


if __name__ == "__main__":
    main()
