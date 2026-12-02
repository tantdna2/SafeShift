"""Build the read-only CT1 E2 source-bound CPU preparation notebook."""

from argparse import ArgumentParser
from pathlib import Path
from pprint import pformat

from safeshift.data.saved_reports import git, json_bytes, sha256
from safeshift.evaluation.ct1_e2 import OID
from safeshift.evaluation.ct1_e2_contract import ROOT, load_contract
from safeshift.evaluation.ct1_e2_preparation import (
    CONTRACT_FIELDS, CPU_IMPORT_FILES, PROFILE, SOURCE_FILES, STATUS, preflight,
)
from scripts.build_ct1_evidence_notebooks import notebook

NAME = "SafeShift_CT1_E2_CPU_PREPARATION.ipynb"
PREFLIGHT_CHILD = r"""import hashlib
from importlib.abc import MetaPathFinder
from importlib.machinery import SourceFileLoader
from importlib.util import spec_from_file_location
import json
import os
from pathlib import Path, PurePosixPath
import stat
import sys

repo_arg, profile, profile_sha256, inventory, executable = json.load(sys.stdin)
repo = Path(os.path.abspath(repo_arg))
if os.name == "nt" and repo.drive.upper() != "D:":
    raise ValueError("SafeShift workspace must be on D:")
encoded = (json.dumps(profile, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")
if hashlib.sha256(encoded).hexdigest() != profile_sha256:
    raise ValueError("CT1 E2 profile hash mismatch")
if set(profile["source_sha256"]) != set(inventory) or not set(executable) <= set(inventory):
    raise ValueError("CT1 E2 source inventory mismatch")

def no_alias(path):
    info = path.lstat()
    if (stat.S_ISLNK(info.st_mode) or
            getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise ValueError("CT1 E2 source alias: " + str(path))
    return info

for component in (*reversed(repo.parents), repo):
    if not stat.S_ISDIR(no_alias(component).st_mode):
        raise ValueError("CT1 E2 source directory required")

verified = {}
limit = 2 * 1024 * 1024
for relative in sorted(inventory):
    posix = PurePosixPath(relative)
    if (posix.is_absolute() or not posix.parts or ".." in posix.parts
            or posix.as_posix() != relative or ":" in relative or "\\" in relative):
        raise ValueError("CT1 E2 source path rejected: " + relative)
    path = repo
    for component in posix.parts[:-1]:
        path = path / component
        if not stat.S_ISDIR(no_alias(path).st_mode):
            raise ValueError("CT1 E2 source directory required")
    path = path / posix.name
    before = no_alias(path)
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > limit:
        raise ValueError("CT1 E2 source file rejected: " + relative)
    with path.open("rb") as stream:
        opened = os.fstat(stream.fileno())
        if not os.path.samestat(before, opened):
            raise ValueError("CT1 E2 source replaced: " + relative)
        blob = stream.read(limit + 1)
    if len(blob) > limit or hashlib.sha256(blob).hexdigest() != profile["source_sha256"][relative]:
        raise ValueError("CT1 E2 source mismatch: " + relative)
    if relative in executable:
        verified[relative] = blob

class SealedLoader(SourceFileLoader):
    def get_code(self, fullname):
        relative = Path(self.path).relative_to(repo).as_posix()
        return self.source_to_code(verified[relative], self.path)

class SealedImports(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname != "safeshift" and not fullname.startswith("safeshift."):
            return None
        base = fullname.replace(".", "/")
        package = base + "/__init__.py"
        relative = package if package in verified else base + ".py"
        if relative not in verified:
            raise ImportError("CT1 E2 unsealed project import: " + fullname)
        name = str(repo / relative)
        return spec_from_file_location(fullname, name, loader=SealedLoader(fullname, name))

if any(name == "safeshift" or name.startswith("safeshift.") for name in sys.modules):
    raise ValueError("CT1 E2 expected a fresh preflight interpreter")
sys.meta_path.insert(0, SealedImports())
from safeshift.evaluation.ct1_e2_preparation import preflight
receipt = preflight(repo, profile, profile_sha256)
print(json.dumps(receipt, sort_keys=True))
"""


def preflight_cell():
    return f"""import json
import os
import subprocess
import sys

request = [os.environ.get("SAFESHIFT_CT1_REPO", "."), profile, profile_sha256,
           {SOURCE_FILES!r}, {CPU_IMPORT_FILES!r}]
subprocess.run(
    [sys.executable, "-I", "-B", "-c", {PREFLIGHT_CHILD!r}],
    input=json.dumps(request), text=True, check=True,
)
"""


def prepare(repo: Path, commit: str):
    if not OID.fullmatch(commit) or git(repo, "rev-parse", f"{commit}^{{commit}}").decode().strip() != commit:
        raise ValueError("CT1 E2 needs a full source commit")
    profile = {
        "schema": PROFILE, "status": STATUS, "source_commit": commit,
        "source_sha256": {path: sha256(git(repo, "show", f"{commit}:{path}")) for path in SOURCE_FILES},
    }
    effective = load_contract(repo)
    profile["contract"] = {name: effective[name] for name in CONTRACT_FIELDS}
    seal = sha256(json_bytes(profile))
    preflight(repo, profile, seal)
    return profile, seal


def render(profile, seal):
    return notebook([
        ("intro", "markdown", "# SafeShift CT1 E2 · Chuẩn bị CPU\n"
         "PREPARED_NOT_RUN. Kiểm checkout và hợp đồng A/D/F cục bộ bằng stdlib. "
         "Đặt SAFESHIFT_CT1_REPO nếu thư mục hiện tại khác checkout đã duyệt.\n"
         "Chiến dịch P đủ mức bị chặn ở cổng scientific coverage. "
         "Notebook này có preflight chỉ đọc; native entrypoint của profile đóng. "
         "Xem docs/research/THESIS_CT1_E2_CPU.md.\n"),
        ("profile", "code", f"profile = {pformat(profile, sort_dicts=True)}\nprofile_sha256 = {seal!r}\n"),
        ("preflight", "code", preflight_cell()),
    ])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    blob = render(*prepare(ROOT, args.commit))
    target = ROOT / "notebooks" / NAME
    if args.check:
        if target.read_bytes() != blob:
            raise ValueError("CT1 E2 committed notebook differs from its generator")
    else:
        with target.open("xb") as stream:
            stream.write(blob)


if __name__ == "__main__":
    main()
