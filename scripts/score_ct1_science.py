"""Score the locked Pilot48 only after both AI forms and adjudication are sealed."""
from argparse import ArgumentParser
from datetime import datetime,timezone
from pathlib import Path,PurePosixPath
from zipfile import ZipFile
from safeshift.data.saved_reports import sha256,json_bytes,strict_json
from safeshift.pilot.artifacts import verify_archive
from safeshift.evaluation.ct1_pilot import replay,blind_packet
from safeshift.evaluation.ct1_review_gate import verify_gate,ROLES
from safeshift.evaluation.ct1_science import evaluate

ZIP_SHA256 = "f29db40e4395a551c6c1220fa4dd37c37f4e2e14cec69697e78e3824fed4533d"
PLAN_SHA256 = "a4e1ec60eb966133748b4ee9c145cff7e6ab1d2aaae929d796af8c0d6dbfa4a5"
TRUTH_SHA256 = "84590bdec184b2d17ad8a8b8c534bf4e7b85afd66b4181b003672f6ea96eed23"


def bounded(path, limit):
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1 or path.stat().st_size > limit:
        raise ValueError("scientific input type/size/alias")
    raw = path.read_bytes()
    if len(raw) > limit:
        raise ValueError("scientific input changed size")
    return raw


def run(args):
    if args.output.exists():
        raise FileExistsError(args.output)
    plan_raw = bounded(args.plan,65536)
    if sha256(plan_raw) != PLAN_SHA256:
        raise ValueError("exact locked48 plan required")
    plan = strict_json(plan_raw)
    archive = bounded(args.archive,64 * 2**20)
    if sha256(archive) != ZIP_SHA256:
        raise ValueError("exact audited cumulative144 archive required")
    verify_archive(args.archive)
    with ZipFile(args.archive) as z:
        runs_raw = z.read("runs.json")
    decoded = replay(plan,strict_json(runs_raw),sha256(plan_raw),strict_json(bounded(args.exclusions,4096)))
    key = bounded(args.review_key,4096)
    packet,tokens = blind_packet(decoded,key,sha256(plan_raw),sha256(runs_raw))
    gate_raw = bounded(args.review_gate,65536)
    gate = strict_json(gate_raw)
    if set(gate["artifacts"]) != set(ROLES):
        raise ValueError("incomplete pre-GT gate")
    base = args.review_root.resolve()
    artifacts = {}
    for role, ref in gate["artifacts"].items():
        name = PurePosixPath(ref["path"])
        if name.is_absolute() or ".." in name.parts or name.as_posix() != ref["path"] or ":" in ref["path"] or "\\" in ref["path"]:
            raise ValueError("unsafe review artifact locator")
        path = base.joinpath(*name.parts)
        if path.resolve() != path or not path.is_relative_to(base):
            raise ValueError("review artifact path alias")
        artifacts[role] = bounded(path,16 * 2**20)
    # No truth payload is touched before this complete custody/chronology gate.
    verified = verify_gate(gate,artifacts,plan,packet,tokens,
                           plan_sha256=sha256(plan_raw),runs_sha256=sha256(runs_raw))
    opened = datetime.now(timezone.utc).isoformat()
    truth_raw = bounded(args.truth,65536)
    if sha256(truth_raw) != TRUTH_SHA256:
        raise ValueError("exact original48 GT seal required; no relabeling")
    truth = strict_json(truth_raw)
    if len(plan["cases"]) != 48 or len(truth["cases"]) != 48:
        raise ValueError("exact48 truth required; no wider TRAIN or TEST")
    result = evaluate(plan,decoded,truth,sha256(plan_raw),
                      reviews=strict_json(artifacts["adjudication"]),packet=packet,token_to_case=tokens)
    result["input_sha256"] = {"archive":sha256(archive),"plan":sha256(plan_raw),"runs":sha256(runs_raw),
                             "truth":sha256(truth_raw),"gate":sha256(gate_raw)}
    result["review_gate"] = verified
    result["GT_access"] = {"opened_after_gate_utc":opened,"scope":"EXACT48TRAIN_ONLY_OWNER_AUTHORIZED","TEST_reads":0}
    with args.output.open("xb") as stream:
        stream.write(json_bytes(result))
    return result


def main():
    p = ArgumentParser(description=__doc__)
    for field in ("plan","archive","exclusions","review-key","review-gate","review-root","truth","output"):
        p.add_argument("--"+field,type=Path,required=True)
    args = p.parse_args()
    run(args)


if __name__ == "__main__":
    main()
