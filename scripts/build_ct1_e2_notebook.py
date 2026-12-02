"""Build the read-only CT1 E2 source-bound CPU preparation notebook."""

from argparse import ArgumentParser
from pathlib import Path
from pprint import pformat

from safeshift.data.saved_reports import git, json_bytes, sha256
from safeshift.evaluation.ct1_e2 import OID
from safeshift.evaluation.ct1_e2_contract import ROOT, load_contract
from safeshift.evaluation.ct1_e2_preparation import CONTRACT_FIELDS, PROFILE, SOURCE_FILES, STATUS, preflight
from scripts.build_ct1_evidence_notebooks import notebook

NAME = "SafeShift_CT1_E2_CPU_PREPARATION.ipynb"
CELL = """import hashlib
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
repo = Path(os.environ.get("SAFESHIFT_CT1_REPO", ".")).resolve(strict=True)
if os.name == "nt" and repo.drive.upper() != "D:":
    raise ValueError("SafeShift workspace must be on D:")
# Before importing project code, verify the complete preparation inventory.
for relative, expected in profile["source_sha256"].items():
    path = repo / relative
    if (not path.is_file() or path.stat().st_size > 2 * 1024 * 1024
            or hashlib.sha256(path.read_bytes()).hexdigest() != expected):
        raise ValueError("CT1 E2 source mismatch: " + relative)
sys.path.insert(0, str(repo))
from safeshift.evaluation.ct1_e2_preparation import preflight
receipt = preflight(repo, profile, profile_sha256)
print(receipt)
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
        ("preflight", "code", CELL),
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
