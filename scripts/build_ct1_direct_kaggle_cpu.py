"""Render the sealed checkpoint-only Kaggle CPU notebook from an exact commit."""

from argparse import ArgumentParser
import base64
from gzip import GzipFile
import hashlib
from io import BytesIO
from pathlib import Path
import re
import subprocess
import textwrap
from zipfile import ZipFile

from safeshift.fulltrain.ct1_prebuilt import LOCK, SLUG
from scripts.build_ct1_evidence_notebooks import notebook
from scripts.run_ct1_direct_kaggle_cpu import ORACLE_SHA, REPO

PATHS = ("safeshift", "scripts/verify_ct1_direct_cpu.py", "scripts/run_ct1_direct_kaggle_cpu.py",
         "configs/fulltrain/qwen3.json", "configs/pilot/pip_bootstrap.json", LOCK)
NOTEBOOK_BYTE_LIMIT = 950_000  # Headroom for Kaggle's 1 MB kernel-source limit.

BOOTSTRAP = r"""# _signal and time (from the first cell) are CPython built-ins.
import _signal as signal

created = False

def arm(absolute, phase):
    remaining = absolute - time.monotonic()
    assert remaining > 0 and signal.getitimer(signal.ITIMER_REAL) == (0, 0), "CT1_CPU_CELL_CLOCK"
    def expired(*_):
        raise TimeoutError("CT1_CPU_CELL_" + phase)
    prior = signal.signal(signal.SIGALRM, expired)
    try:
        signal.setitimer(signal.ITIMER_REAL, remaining)
    except BaseException:
        signal.signal(signal.SIGALRM, prior)
        raise
    return prior

def disarm(prior):
    signal.setitimer(signal.ITIMER_REAL, 0)
    signal.signal(signal.SIGALRM, prior)

def unpack(encoded, expected, limit, *, compressed=False):
    data = base64.b64decode("".join(encoded.split()), validate=True)
    assert 0 < len(data) <= limit, "DIAGNOSTIC_TRANSPORT_SIZE"
    if compressed:
        with GzipFile(fileobj=BytesIO(data), mode="rb") as stream:
            data = stream.read(limit + 1)
    assert 0 < len(data) <= limit and hashlib.sha256(data).hexdigest() == expected, "DIAGNOSTIC_SEAL"
    return data

try:
    prior = arm(started + 40, "BOOTSTRAP")
    try:
        import base64
        from gzip import GzipFile
        import hashlib
        from io import BytesIO
        import json
        from pathlib import Path, PurePosixPath
        import stat
        import sys
        import tempfile
        from types import SimpleNamespace
        from zipfile import ZipFile

        base = Path("/kaggle/working")
        out = base / ("ct1-direct-cpu-" + CAPSULE_SHA[:12])
        assert sys.platform == "linux" and base.resolve() == base and base.is_dir(), "KAGGLE_LINUX_REQUIRED"
        out.mkdir(exist_ok=False)
        created = True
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
            stream.write(unpack(ORACLE_GZIP, ORACLE_SHA, 2**20, compressed=True))
        assert not any(name.partition(".")[0] in ("safeshift", "scripts") for name in sys.modules), "CT1_CPU_STALE_KERNEL"
        (repo / "scripts/__init__.py").touch(exist_ok=False)
        sys.dont_write_bytecode = True
        sys.path.insert(0, str(repo))
        from scripts import run_ct1_direct_kaggle_cpu as controller
        assert Path(controller.__file__) == repo / "scripts/run_ct1_direct_kaggle_cpu.py", "CT1_CPU_WRONG_CONTROLLER"
        if time.monotonic() >= started + 40:
            raise TimeoutError("CT1_CPU_CELL_BOOTSTRAP")
    finally:
        disarm(prior)
    # The notebook process is the supervisor. No outer kill can bypass its
    # process-group check for the setup and candidate children.
    controller.supervise(SimpleNamespace(out=out, scratch=runtime, start=started, inputs=Path("/kaggle/input"),
                                         oracle=sealed_oracle, commit=SOURCE_COMMIT, capsule=CAPSULE_SHA))
except Exception as error:
    if created:
        prior = arm(min(started + 1190, time.monotonic() + 5), "FAILURE_RECEIPT")
        try:
            with (out / "bootstrap-failure.json").open("x", encoding="utf-8") as stream:
                json.dump({"status": "BLOCKED", "error_type": type(error).__name__,
                           "elapsed_seconds": time.monotonic() - started, "automatic_retry": False,
                           "scope": "CHECKPOINT_ONLY", "model_calls": 0}, stream)
        finally:
            disarm(prior)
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
    settings = ("import time\nstarted = time.monotonic()\n"
                f"SOURCE_COMMIT = {commit!r}\nCAPSULE_SHA = {sha!r}\nORACLE_SHA = {ORACLE_SHA!r}\n"
                f"EXACT_FILES = {PATHS[1:]!r}\nCAPSULE = " + literal(capsule))
    compressed_oracle = BytesIO()
    with GzipFile(fileobj=compressed_oracle, mode="wb", mtime=0) as stream:
        stream.write(oracle)
    result = notebook([
        ("intro", "markdown", "# SafeShift CT1 — Diagnostic checkpoint trên CPU\n\n"
         "Chạy một lần sau khi Owner duyệt. Private, Accelerator None, Internet Off. "
         f"Gắn ba Dataset private v1 ct1-qwen-checkpoint, ct1-qwen-software và {SLUG}. "
         "Không gắn source Dataset, ảnh, GT hoặc TEST. Source và oracle đã được niêm phong trong notebook. "
         "Thời lượng tối đa 20 phút. Mở Output để lấy ZIP, checksum và trạng thái.\n"),
        ("sealed", "code", settings),
        ("sealed-oracle", "code", "ORACLE_GZIP = " + literal(compressed_oracle.getvalue())),
        ("checkpoint-cpu", "code", BOOTSTRAP),
    ])
    if len(result) > NOTEBOOK_BYTE_LIMIT:
        raise ValueError("CT1_CPU_KAGGLE_NOTEBOOK_SIZE")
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
    print(f"notebook bytes {len(result)}")


if __name__ == "__main__":
    main()
