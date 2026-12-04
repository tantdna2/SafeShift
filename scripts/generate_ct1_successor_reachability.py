"""Reproducibly generate or verify versioned CT1 successor CPU reachability v2 record.

Runs all 137 synthetic rubric fixtures across frozen contracts v1..v5 through
public evaluate_facts without any real images, GT, model weights, GPU, network,
or .git access. Never modifies historical v1 reachability or native contracts.
"""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from safeshift.ct1_pilot import read_regular
from safeshift.data.saved_reports import checked, json_bytes, sha256
from safeshift.evaluation.ct1_successor import evaluate_facts
from safeshift.evaluation.ct1_successor_contract import SPEC_FILES, checked_contract
from safeshift.evaluation.ct1_successor_wire import (
    encode_facts_wire_v3,
    encode_facts_wire_v4,
    encode_facts_wire_v5,
)
from safeshift.fulltrain.qwen_semantics import strict_json

HISTORICAL_V1_PATH = "configs/ct1_e2/successor_cpu_reachability.v1.json"
HISTORICAL_V1_SHA = "ecc4cbdc752f5f004a4358367e2bb21549c8a4b96e93f6bea3462e889220d374"
OUTPUT_PATH = "configs/ct1_e2/successor_cpu_reachability.v2.json"
SUPPORTED_VERSIONS = (1, 2, 3, 4, 5)
BOUND_CODE_PATHS = (
    "safeshift/evaluation/ct1_successor.py",
    "safeshift/evaluation/ct1_successor_contract.py",
    "safeshift/evaluation/ct1_successor_wire.py",
)


def _encode_for_version(facts: dict, version: int) -> bytes:
    if version in (1, 2):
        return json_bytes(facts)
    if version == 3:
        return json.dumps(encode_facts_wire_v3(facts), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if version == 4:
        return json.dumps(encode_facts_wire_v4(facts), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if version == 5:
        return json.dumps(encode_facts_wire_v5(facts), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    raise ValueError(f"UNSUPPORTED_CONTRACT_VERSION:{version}")


def build_reachability_v2(repo: Path = ROOT) -> dict:
    # Verify immutable historical v1 record on disk first.
    v1_raw = checked(read_regular(repo / HISTORICAL_V1_PATH, 65536), HISTORICAL_V1_SHA)
    v1_obj = strict_json(v1_raw)

    fixture_rel = "configs/ct1_e2/successor_rubric_fixtures.v2.json"
    fixture_raw = checked(read_regular(repo / fixture_rel, 2**21), SPEC_FILES[fixture_rel])
    fixtures = strict_json(fixture_raw)
    cases = fixtures["cases"]
    if len(cases) != 137:
        raise ValueError(f"EXPECTED_137_RUBRIC_CASES:{len(cases)}")

    code_hashes = {
        rel: sha256(read_regular(repo / rel, 2**20))
        for rel in BOUND_CODE_PATHS
    }

    canonical_witnesses = None
    canonical_witnesses_sha = None
    contracts = {}

    for version in SUPPORTED_VERSIONS:
        contract = checked_contract(version=version)
        runtime = contract.runtime()
        witnesses_by_rule = {}
        levels = set()
        valid_count = 0
        for case in cases:
            raw = _encode_for_version(case["facts"], version)
            ev = evaluate_facts(raw, contract, version=version)
            if ev.status != "SUCCESS":
                raise ValueError(f"RUBRIC_EVAL_FAILED:v{version}:{case['id']}:{ev.error}")
            valid_count += 1
            for trace in ev.trace:
                if trace.status == "HIT":
                    levels.add(trace.level)
                    witnesses_by_rule.setdefault(trace.rule_id, set()).add(
                        (trace.column, trace.level, case["id"])
                    )

        ordered_witnesses = {
            rule_id: [
                {"column": col, "fixture": fix, "level": lvl}
                for col, lvl, fix in sorted(items)
            ]
            for rule_id, items in sorted(witnesses_by_rule.items())
        }
        ordered_levels = sorted(levels)
        if valid_count != 137 or len(ordered_witnesses) != 19 or ordered_levels != ["Level01", "Level02", "Level03"]:
            raise ValueError(f"REACHABILITY_INVARIANT_FAILED:v{version}")
        if ordered_witnesses != v1_obj["witnesses"]:
            raise ValueError(f"WITNESS_PARITY_MISMATCH_WITH_V1:v{version}")

        w_sha = sha256(json_bytes(ordered_witnesses))
        if canonical_witnesses is None:
            canonical_witnesses = ordered_witnesses
            canonical_witnesses_sha = w_sha
        elif w_sha != canonical_witnesses_sha:
            raise ValueError(f"CROSS_VERSION_WITNESS_DIVERGENCE:v{version}")

        contracts[str(version)] = {
            "facts_parser": contract.facts_parser,
            "facts_schema_sha256": runtime["facts_schema_sha256"],
            "facts_wire_schema_sha256": runtime.get("facts_wire_schema_sha256"),
            "implementation_sha256": contract.implementation_sha256,
            "levels": ordered_levels,
            "policy_sha256": runtime["policy_sha256"],
            "prompt_f_sha256": runtime["prompt_sha256"]["F"],
            "rule_paths": len(ordered_witnesses),
            "valid_packets": valid_count,
            "version": version,
            "witnesses_sha256": w_sha,
        }

    return {
        "authorization": "NOT_GRANTED",
        "code_hashes": code_hashes,
        "contracts": contracts,
        "fixture_sha256": SPEC_FILES[fixture_rel],
        "historical_predecessor": {
            "note": (
                "Immutable historical v1 CPU reachability record bound to pre-wire-v5 "
                "contract-1 code_hashes; retained verbatim and verified unchanged."
            ),
            "path": HISTORICAL_V1_PATH,
            "sha256": HISTORICAL_V1_SHA,
        },
        "interpretation": (
            "Synthetic CPU reachability assertions executed across frozen contracts v1..v5 "
            "through public evaluate_facts; not real-image observations, visual utility, "
            "model efficacy, or campaign permission; exact evaluator/contract/wire code "
            "hashes, fixture/policy/schema digests, and contract implementation seals bound above."
        ),
        "levels": ["Level01", "Level02", "Level03"],
        "policy_sha256": SPEC_FILES["configs/ct1_e2/successor_rules.v2.json"],
        "rule_paths": 19,
        "schema": "safeshift.ct1.successor-synthetic-reachability-v2",
        "schema_sha256": SPEC_FILES["configs/ct1_e2/successor_facts.schema.v2.json"],
        "status": "SYNTHETIC_REACHABILITY_VERIFIED_NOT_REAL_IMAGE_EFFICACY",
        "valid_packets": 137,
        "witnesses": canonical_witnesses,
    }


def main(argv=None) -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="Verify existing v2 file matches regenerated bytes.")
    parser.add_argument("--receipt", type=Path, default=None, help="Optional JSON receipt output path.")
    args = parser.parse_args(argv)

    record = build_reachability_v2(ROOT)
    payload = json_bytes(record)
    digest = sha256(payload)
    target = ROOT / OUTPUT_PATH

    if args.verify:
        existing = read_regular(target, 2**20)
        if existing != payload:
            raise SystemExit("REACHABILITY_V2_DRIFT: existing bytes differ from regenerated proof")
        mode = "VERIFIED_BYTE_IDENTICAL"
    else:
        target.write_bytes(payload)
        mode = "GENERATED"

    summary = {
        "mode": mode,
        "output_path": OUTPUT_PATH,
        "output_sha256": digest,
        "output_bytes": len(payload),
        "historical_v1_path": HISTORICAL_V1_PATH,
        "historical_v1_sha256": HISTORICAL_V1_SHA,
        "code_hashes": record["code_hashes"],
        "versions_verified": list(SUPPORTED_VERSIONS),
        "valid_packets_per_version": 137,
        "rule_paths": 19,
        "witnesses_sha256": record["contracts"]["5"]["witnesses_sha256"],
        "model_calls": 0,
        "pixels_read": 0,
    }
    if args.receipt is not None:
        args.receipt.parent.mkdir(parents=True, exist_ok=True)
        args.receipt.write_bytes(json_bytes(summary))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
