"""Reproducibly generate or verify versioned CT1 successor CPU reachability v3 record.

Runs full synthetic verification across frozen contracts v1..v5 through public
parse_facts and evaluate_facts without any real images, GT, model weights, GPU,
network, or .git access:
  1. All 137 valid rubric fixtures across v1..v5:
     - exact canonical round-trip: json.loads(ev.facts) == case["facts"]
     - exact full 22-rule trace + domain_status + selected_domain + cue_ids parity across v1..v5
     - exact fixture expected-oracle assertions (eligible_levels, eligible_hits / causal rule_id,
       excluded_rule_ids, expected_domain)
     - exact 19-rule HIT witness parity against immutable historical v1 reachability record
  2. All 13 parse_invalid_cases across v1..v5:
     - exact raw payload bytes rejected as INVALID on all 5 versions
     - deliberate mechanical wire-v3/v4/v5 invalid mirrors (never using valid-only encoders to fix
       invalid inputs) rejected as INVALID on v3, v4, and v5.

Preserves configs/ct1_e2/successor_cpu_reachability.v1.json and v2.json immutable.
"""

from argparse import ArgumentParser
from dataclasses import asdict
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from safeshift.ct1_pilot import read_regular
from safeshift.data.saved_reports import checked, json_bytes, sha256
from safeshift.evaluation.ct1_successor import evaluate_facts, parse_facts
from safeshift.evaluation.ct1_successor_contract import SPEC_FILES, checked_contract
from safeshift.evaluation.ct1_successor_wire import (
    encode_facts_wire_v3,
    encode_facts_wire_v4,
    encode_facts_wire_v5,
)
from safeshift.fulltrain.qwen_semantics import strict_json

HISTORICAL_V1_PATH = "configs/ct1_e2/successor_cpu_reachability.v1.json"
HISTORICAL_V1_SHA = "ecc4cbdc752f5f004a4358367e2bb21549c8a4b96e93f6bea3462e889220d374"
PRIOR_V2_PATH = "configs/ct1_e2/successor_cpu_reachability.v2.json"
PRIOR_V2_SHA = "9c2ffdfff26fcf7b4c5f19a857c6a93c4ffcc625c1d8cd0f85664369d98f6203"
OUTPUT_PATH = "configs/ct1_e2/successor_cpu_reachability.v3.json"
OUTPUT_SCHEMA = "safeshift.ct1.successor-synthetic-reachability-v3"
SUPPORTED_VERSIONS = (1, 2, 3, 4, 5)
BOUND_CODE_PATHS = (
    "safeshift/evaluation/ct1_successor.py",
    "safeshift/evaluation/ct1_successor_contract.py",
    "safeshift/evaluation/ct1_successor_wire.py",
)


def _encode_valid_for_version(facts: dict, version: int) -> bytes:
    """Encode a valid canonical-v2 dict into the version's wire representation."""
    if version in (1, 2):
        return json_bytes(facts)
    if version == 3:
        return json.dumps(encode_facts_wire_v3(facts), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if version == 4:
        return json.dumps(encode_facts_wire_v4(facts), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if version == 5:
        return json.dumps(encode_facts_wire_v5(facts), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    raise ValueError(f"UNSUPPORTED_CONTRACT_VERSION:{version}")


def _raw_invalid_bytes(icase: dict) -> bytes:
    if "facts" in icase:
        return json_bytes(icase["facts"])
    if "raw_utf8" in icase:
        return icase["raw_utf8"].encode("utf-8")
    if "raw_hex" in icase:
        return bytes.fromhex(icase["raw_hex"])
    if "raw_recipe" in icase:
        return (icase["raw_recipe"]["repeat"] * icase["raw_recipe"]["count"]).encode("utf-8")
    raise ValueError(f"UNKNOWN_INVALID_CASE_FORMAT:{icase.get('id')}")


def _mechanical_wire_invalid_mirror(facts: dict, version: int) -> bytes:
    """Mechanically project an intentionally invalid canonical-v2 dict into wire v3/v4/v5
    WITHOUT repairing or dropping its defect (never calls valid-only encoders).
    """
    entities = facts["entities"]
    obs = facts["observations"]
    dom = facts["domain"]
    assess = facts["assessment"]
    a_arr = [assess["unassessed_people"], assess["unassessed_scene"], assess["overflow"]]

    if version == 3:
        w3 = {
            "v": 3,
            "e": [[e["id"], e["kind"]] for e in entities],
            "o": [
                [
                    o["id"], o["predicate"], o["subject"], o["part"], o["visibility"],
                    o["region"], o["state"], o["target"], o["relation_detail"], o["cue"],
                ]
                for o in obs
            ],
            "d": [
                dom["status"],
                dom["selected"],
                [[c["domain"], c["entity"], c["region"], c["visibility"], c["cue"]] for c in dom["cues"]],
                dom["relevance"],
            ],
            "a": a_arr,
        }
        return json.dumps(w3, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

    # For wire v4/v5 (inline [id, kind]): build lookup preserving exact raw IDs (including bools);
    # undeclared dangling IDs stay as raw bare ints so the dangling defect is preserved without inventing a kind!
    by_exact_id = {(type(e["id"]), e["id"]): e["kind"] for e in entities}
    used_keys = set()

    def ref(eid):
        k = (type(eid), eid)
        if k in by_exact_id:
            used_keys.add(k)
            return [eid, by_exact_id[k]]
        return eid  # Deliberately uninvented bare ref for dangling entity defect!

    o_arr = [
        [
            o["id"], o["predicate"], ref(o["subject"]), o["part"], o["visibility"],
            o["region"], o["state"], None if o["target"] is None else ref(o["target"]),
            o["relation_detail"], o["cue"],
        ]
        for o in obs
    ]
    if version == 4:
        d_val = [
            dom["status"],
            dom["selected"],
            [[c["domain"], ref(c["entity"]), c["region"], c["visibility"], c["cue"]] for c in dom["cues"]],
            dom["relevance"],
        ]
        wire = {"v": 4, "o": o_arr, "d": d_val, "a": a_arr}
    elif version == 5:
        d_val = {
            "status": dom["status"],
            "selected": dom["selected"],
            "cues": [
                {
                    "domain": c["domain"],
                    "entity": ref(c["entity"]),
                    "region": c["region"],
                    "visibility": c["visibility"],
                    "cue": c["cue"],
                }
                for c in dom["cues"]
            ],
            "relevance": dom["relevance"],
        }
        wire = {"v": 5, "d": d_val, "o": o_arr, "a": a_arr}
    else:
        raise ValueError(f"UNSUPPORTED_WIRE_VERSION:{version}")

    unused = [[e["id"], e["kind"]] for e in entities if (type(e["id"]), e["id"]) not in used_keys]
    if unused:
        wire["u"] = unused
    return json.dumps(wire, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _assert_case_expected_oracle(case: dict, ev, version: int) -> None:
    expected = case["expected"]
    if sorted(ev.hits) != sorted(expected["eligible_levels"]):
        raise ValueError(f"ORACLE_ELIGIBLE_LEVELS_MISMATCH:v{version}:{case['id']}")
    hits = {(t.rule_id, t.level) for t in ev.trace if t.status == "HIT"}
    if "eligible_hits" in expected:
        exact = {(h["rule_id"], h["level"]) for h in expected["eligible_hits"]}
    elif not expected["eligible_levels"]:
        exact = set()
    elif case["id"] == "CONFLICT_LIQUID_UNIVERSAL_SURVIVES":
        exact = {("OPEN_FLAME", "Level01")}
    elif case["id"] == "MULTI_HIT_02_AND03":
        exact = {("WATER_POOLING", "Level02"), ("NO_MASK", "Level03")}
    elif expected.get("expected_specific_child"):
        exact = {(expected["expected_specific_child"], expected["eligible_levels"][0])}
    elif case.get("expected_specific_child"):
        exact = {(case["expected_specific_child"], expected["eligible_levels"][0])}
    else:
        levels = list(expected["eligible_levels"])
        if case["variant"] == "compound":
            levels.remove("Level01")
        exact = {(case["rule_id"], levels[0])}
        if case["variant"] == "compound":
            exact.add(("OPEN_FLAME", "Level01"))
    if hits != exact:
        raise ValueError(f"ORACLE_EXACT_HITS_MISMATCH:v{version}:{case['id']}:{hits}!={exact}")
    for rid in expected.get("excluded_rule_ids", []):
        if any(h[0] == rid for h in hits):
            raise ValueError(f"ORACLE_EXCLUDED_RULE_HIT:v{version}:{case['id']}:{rid}")
    if "expected_domain" in case and ev.domain_status != case["expected_domain"]:
        raise ValueError(f"ORACLE_DOMAIN_STATUS_MISMATCH:v{version}:{case['id']}")


def build_reachability_v3(repo: Path = ROOT) -> dict:
    # Verify immutable historical v1 and prior R1 v2 records on disk first.
    v1_raw = checked(read_regular(repo / HISTORICAL_V1_PATH, 65536), HISTORICAL_V1_SHA)
    v1_obj = strict_json(v1_raw)
    checked(read_regular(repo / PRIOR_V2_PATH, 2**20), PRIOR_V2_SHA)

    fixture_rel = "configs/ct1_e2/successor_rubric_fixtures.v2.json"
    fixture_raw = checked(read_regular(repo / fixture_rel, 2**21), SPEC_FILES[fixture_rel])
    fixtures = strict_json(fixture_raw)
    cases = fixtures["cases"]
    invalid_cases = fixtures["parse_invalid_cases"]
    if len(cases) != 137:
        raise ValueError(f"EXPECTED_137_RUBRIC_CASES:{len(cases)}")
    if len(invalid_cases) != 13:
        raise ValueError(f"EXPECTED_13_PARSE_INVALID_CASES:{len(invalid_cases)}")

    code_hashes = {
        rel: sha256(read_regular(repo / rel, 2**20))
        for rel in BOUND_CODE_PATHS
    }

    canonical_witnesses = None
    canonical_witnesses_sha = None
    ref_full_trace_sigs = None
    ref_full_trace_sha = None
    contracts = {}

    for version in SUPPORTED_VERSIONS:
        contract = checked_contract(version=version)
        runtime = contract.runtime()
        witnesses_by_rule = {}
        levels = set()
        valid_count = 0
        version_sigs = {}

        for case in cases:
            raw = _encode_valid_for_version(case["facts"], version)
            ev = evaluate_facts(raw, contract, version=version)
            if ev.status != "SUCCESS":
                raise ValueError(f"RUBRIC_EVAL_FAILED:v{version}:{case['id']}:{ev.error}")
            # 1. Exact canonical JSON round-trip check
            if type(ev.facts) is not bytes or strict_json(ev.facts.decode("utf-8")) != case["facts"]:
                raise ValueError(f"CANONICAL_ROUNDTRIP_MISMATCH:v{version}:{case['id']}")
            # 2. Exact 22 distinct rules traced + full trace & domain parity signature
            if len({t.rule_id for t in ev.trace}) != 22:
                raise ValueError(f"UNEXPECTED_TRACED_RULE_SET:v{version}:{case['id']}:{len({t.rule_id for t in ev.trace})}")
            sig = {
                "cue_ids": list(ev.cue_ids),
                "domain_status": ev.domain_status,
                "selected_domain": ev.selected_domain,
                "trace": [asdict(t) for t in ev.trace],
            }
            version_sigs[case["id"]] = sig
            # 3. Fixture expected-oracle check
            _assert_case_expected_oracle(case, ev, version)

            valid_count += 1
            for trace in ev.trace:
                if trace.status == "HIT":
                    levels.add(trace.level)
                    witnesses_by_rule.setdefault(trace.rule_id, set()).add(
                        (trace.column, trace.level, case["id"])
                    )

        # 4. Cross-version full 22-rule trace + domain parity check
        v_trace_sha = sha256(json_bytes(version_sigs))
        if ref_full_trace_sigs is None:
            ref_full_trace_sigs = version_sigs
            ref_full_trace_sha = v_trace_sha
        elif version_sigs != ref_full_trace_sigs or v_trace_sha != ref_full_trace_sha:
            raise ValueError(f"FULL_TRACE_OR_DOMAIN_PARITY_DIVERGENCE:v{version}")

        # 5. All 13 parse_invalid_cases (exact raw bytes on v1..v5 AND mechanical wire mirrors on v3..v5)
        invalid_checked = 0
        for icase in invalid_cases:
            raw_bad = _raw_invalid_bytes(icase)
            if parse_facts(raw_bad, version=version).status != "INVALID":
                raise ValueError(f"PARSE_INVALID_CASE_ACCEPTED:v{version}:{icase['id']}")
            if evaluate_facts(raw_bad, contract, version=version).status != "INVALID":
                raise ValueError(f"EVAL_INVALID_CASE_ACCEPTED:v{version}:{icase['id']}")
            if version in (3, 4, 5) and "facts" in icase:
                wire_bad = _mechanical_wire_invalid_mirror(icase["facts"], version)
                if parse_facts(wire_bad, version=version).status != "INVALID":
                    raise ValueError(f"WIRE_INVALID_MIRROR_ACCEPTED:v{version}:{icase['id']}")
                if evaluate_facts(wire_bad, contract, version=version).status != "INVALID":
                    raise ValueError(f"WIRE_EVAL_INVALID_MIRROR_ACCEPTED:v{version}:{icase['id']}")
            invalid_checked += 1

        ordered_witnesses = {
            rule_id: [
                {"column": col, "fixture": fix, "level": lvl}
                for col, lvl, fix in sorted(items)
            ]
            for rule_id, items in sorted(witnesses_by_rule.items())
        }
        ordered_levels = sorted(levels)
        if (
            valid_count != 137
            or invalid_checked != 13
            or len(ordered_witnesses) != 19
            or ordered_levels != ["Level01", "Level02", "Level03"]
        ):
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
            "canonical_roundtrip_verified": True,
            "expected_oracles_verified": True,
            "facts_parser": contract.facts_parser,
            "facts_schema_sha256": runtime["facts_schema_sha256"],
            "facts_wire_schema_sha256": runtime.get("facts_wire_schema_sha256"),
            "full_trace_parity_sha256": v_trace_sha,
            "implementation_sha256": contract.implementation_sha256,
            "invalid_packets": invalid_checked,
            "levels": ordered_levels,
            "parse_invalid_verified": True,
            "policy_sha256": runtime["policy_sha256"],
            "prompt_f_sha256": runtime["prompt_sha256"]["F"],
            "rule_paths": len(ordered_witnesses),
            "total_rules_traced": 22,
            "valid_packets": valid_count,
            "version": version,
            "witnesses_sha256": w_sha,
        }

    return {
        "authorization": "NOT_GRANTED",
        "canonical_roundtrip_verified": True,
        "code_hashes": code_hashes,
        "contracts": contracts,
        "expected_oracles_verified": True,
        "fixture_sha256": SPEC_FILES[fixture_rel],
        "full_trace_parity_sha256": ref_full_trace_sha,
        "full_trace_parity_verified": True,
        "historical_predecessor": {
            "note": (
                "Immutable historical v1 CPU reachability record bound to pre-wire-v5 "
                "contract-1 code_hashes; retained verbatim and verified unchanged."
            ),
            "path": HISTORICAL_V1_PATH,
            "sha256": HISTORICAL_V1_SHA,
        },
        "interpretation": (
            "Full synthetic CPU reachability and parity assertions executed across frozen "
            "contracts v1..v5 through public parse_facts and evaluate_facts (137 valid cases "
            "with exact canonical round-trip, 22-rule trace/domain parity, and expected oracles, "
            "plus 13 parse_invalid_cases and deliberate mechanical wire-v3/v4/v5 invalid mirrors); "
            "not real-image observations, visual utility, model efficacy, or campaign permission."
        ),
        "invalid_packets": 13,
        "levels": ["Level01", "Level02", "Level03"],
        "parse_invalid_verified": True,
        "policy_sha256": SPEC_FILES["configs/ct1_e2/successor_rules.v2.json"],
        "prior_v2_record": {
            "note": "Immutable R1 v2 reachability record preserved in Git and ignored snapshot.",
            "path": PRIOR_V2_PATH,
            "sha256": PRIOR_V2_SHA,
        },
        "rule_paths": 19,
        "schema": OUTPUT_SCHEMA,
        "schema_sha256": SPEC_FILES["configs/ct1_e2/successor_facts.schema.v2.json"],
        "status": "SYNTHETIC_REACHABILITY_VERIFIED_NOT_REAL_IMAGE_EFFICACY",
        "total_rules_traced": 22,
        "valid_packets": 137,
        "witnesses": canonical_witnesses,
    }


def main(argv=None) -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="Verify existing v3 file matches regenerated bytes.")
    parser.add_argument("--receipt", type=Path, default=None, help="Optional JSON receipt output path.")
    args = parser.parse_args(argv)

    record = build_reachability_v3(ROOT)
    payload = json_bytes(record)
    digest = sha256(payload)
    target = ROOT / OUTPUT_PATH

    if args.verify:
        existing = read_regular(target, 2**20)
        if existing != payload:
            raise SystemExit("REACHABILITY_V3_DRIFT: existing bytes differ from regenerated proof")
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
        "prior_v2_path": PRIOR_V2_PATH,
        "prior_v2_sha256": PRIOR_V2_SHA,
        "code_hashes": record["code_hashes"],
        "versions_verified": list(SUPPORTED_VERSIONS),
        "valid_packets_per_version": 137,
        "invalid_packets_per_version": 13,
        "total_rules_traced": 22,
        "rule_paths": 19,
        "full_trace_parity_sha256": record["full_trace_parity_sha256"],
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
