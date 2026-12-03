"""Read-only CT1 reachability diagnostics; never predictions or runtime policy.

The reachability calculation describes the hash-bound, audited v1 executor:
only enabled rules with a premise and no block can reach its HIT branch.
Changing that executor requires a fresh audit/binding, not an evidence flag.
"""

from dataclasses import asdict
import json

from safeshift.data.saved_reports import checked, sha256
from safeshift.evaluation.ct1_e2_contract import ROOT, load_contract
from safeshift.evaluation.ct1_facts import evaluate_facts, parse_facts
from safeshift.fulltrain.qwen_semantics import fields, strict_json

EVIDENCE_PATH = "configs/ct1_e2/coverage_evidence.v1.json"
EVIDENCE_SHA = "c52213be55c014927c8afe2556359091eff5232ab7799509aaccad8e9d1446c4"
EXECUTOR_SHA = "f3182cc65e36d929c471c80dfd39ffacd3c89d67aab8ac683e57db2ea27eb0b2"
DECISIONS = frozenset(("D01", "D02", "D03", "D04", "D05"))


def _validate_evidence(obj, registry):
    """Structural checks complement the exact whole-register checksum."""
    fields(obj, {"schema", "purpose", "authority", "bindings", "public_source_scope", "rules"})
    if (obj["schema"] != "safeshift.ct1.coverage-evidence.v1" or
            obj["purpose"] != "READ_ONLY_DIAGNOSTIC_NOT_RUNTIME_POLICY"):
        raise ValueError("CT1_COVERAGE_EVIDENCE_SCOPE")
    bindings = obj["bindings"]
    fields(bindings, {
        "configs/pilot/classification_c1.txt", "configs/ct1_e2/c1_rules.v1.json",
        "configs/ct1_e2/spec_freeze.json", "docs/research/THESIS_CT1_E2_SPEC.md",
        "docs/research/DECISIONS.md", "safeshift/evaluation/ct1_facts.py",
        "safeshift/evaluation/ct1_e2_contract.py", "safeshift/fulltrain/qwen_semantics.py",
    })
    if bindings["safeshift/evaluation/ct1_facts.py"] != EXECUTOR_SHA:
        raise ValueError("CT1_COVERAGE_UNAUDITED_EXECUTOR")
    scope = obj["public_source_scope"]
    fields(scope, {"author_prompt", "paper", "cabinet_absence", "privacy"})
    fields(scope["author_prompt"], {"url", "lines", "scope"})
    fields(scope["paper"], {"url", "scope"})
    source_rules = {r["id"]: r for r in registry["rules"]}
    source_ids = set(source_rules)
    rows = obj["rules"]
    if type(rows) is not list or len(rows) != len(source_ids):
        raise ValueError("CT1_COVERAGE_EXACT_RULE_INVENTORY")
    seen = set()
    for row in rows:
        fields(row, {"id", "source_status", "c1_lines", "registry_reference",
                     "pending_decisions", "formalization_correction"})
        rid = row["id"]
        if type(rid) is not str or rid not in source_ids or rid in seen:
            raise ValueError("CT1_COVERAGE_EXACT_RULE_INVENTORY")
        seen.add(rid)
        if (row["source_status"] != "SOURCE_SUPPORTED_CRITERION" or
                row["registry_reference"] != "rules/" + rid):
            raise ValueError("CT1_COVERAGE_SOURCE_REFERENCE")
        lines, pending = row["c1_lines"], row["pending_decisions"]
        if (type(lines) is not list or not lines or
                any(type(n) is not int or n not in (4, 5, 6, 12, 13, 14) for n in lines) or
                len(set(lines)) != len(lines)):
            raise ValueError("CT1_COVERAGE_C1_LOCATION")
        source = source_rules[rid]
        general_lines = {"Level01": 4, "Level02": 5, "Level03": 6}
        industry_lines = {"Level01": 12, "Level02": 13, "Level03": 14}
        expected_lines = {industry_lines[level] for level in source["levels"][1:]
                          if level is not None}
        if source["levels"][0] is not None:
            expected_lines.add(general_lines[source["levels"][0]])
        expected_lines.update(industry_lines[level] for level in
                              source.get("parenthesized_example_columns", {}).values())
        if set(lines) != expected_lines:
            raise ValueError("CT1_COVERAGE_C1_LEVEL_LOCATION_MISMATCH")
        if (type(pending) is not list or any(type(d) is not str or d not in DECISIONS for d in pending)
                or len(set(pending)) != len(pending)):
            raise ValueError("CT1_COVERAGE_PENDING_DECISION")
        correction = ("UNSUPPORTED_EXTRA_CONDITION_SOURCE_SCOPE_BOUNDED"
                      if rid == "CABINET_DOOR_OPEN" else None)
        if row["formalization_correction"] != correction:
            raise ValueError("CT1_COVERAGE_CORRECTION_SCOPE")


def _load_evidence(registry):
    raw = (ROOT / EVIDENCE_PATH).read_bytes()
    obj = strict_json(checked(raw, EVIDENCE_SHA))
    _validate_evidence(obj, registry)
    for path, digest in obj["bindings"].items():
        checked((ROOT / path).read_bytes(), digest)
    return obj


def _reachable(rule):
    # Exact audited evaluate_facts branch order, not table-cell availability.
    return (rule["state"] == "enabled" and "premise" in rule and
            not rule.get("blocked_by", rule.get("unresolved_policy")))


def coverage_report(raw_f: bytes | None = None) -> dict:
    """Return diagnostics from locked sources, optionally preserving a v1 evaluation.

    No caller-supplied policy, domain, path, approval or prediction adapter exists.
    The CLI accepts no raw input; API bytes must already be authorized by caller.
    """
    if raw_f is not None and type(raw_f) is not bytes:
        raise TypeError("CT1_COVERAGE_F_BYTES_ONLY")
    contract = load_contract()
    registry = strict_json(contract["registry"])
    evidence = _load_evidence(registry)
    inventory = []
    reachable_ids, levels = [], set()
    by_id = {r["id"]: r for r in evidence["rules"]}
    for rule in registry["rules"]:
        reachable = _reachable(rule)
        if reachable:
            # Audited enabled rules fire rule.levels[0]; do not count every
            # column of a conditional rule as an integrated hit.
            reachable_ids.append(rule["id"])
            levels.add(rule["levels"][0])
        row = by_id[rule["id"]]
        inventory.append({**row, "execution_state_v1": rule["state"],
                          "integrated_reachable_v1": reachable})
    execution, diagnostics = None, []
    input_record = {"parse_status": "NOT_SUPPLIED", "raw_sha256": None, "error": None}
    if raw_f is not None:
        parsed = parse_facts(raw_f)
        input_record = {"parse_status": parsed.status, "raw_sha256": sha256(raw_f), "error": parsed.error}
    if raw_f is not None and input_record["parse_status"] == "SUCCESS":
        evaluation = evaluate_facts(raw_f, contract["registry"])
        execution = asdict(evaluation)  # Exact original fields, no replacement trace.
        for index, trace in enumerate(evaluation.trace):
            if (trace.rule_id == "CABINET_DOOR_OPEN" and
                    trace.status == "BLOCKED_POLICY" and
                    trace.reason == "CABINET_OPERATIONAL_EXCEPTION"):
                # In audited v1 this branch is AFTER the complete-premise test.
                diagnostics.append({
                    "trace_index": index, "rule_id": trace.rule_id,
                    "status": "SOURCE_PREMISE_MET_DOMAIN_PENDING",
                    "pending_decisions": ["D01"],
                    "formalization_correction": by_id[trace.rule_id]["formalization_correction"],
                    "legacy_reason": trace.reason,
                    "witness_keys": trace.witness_keys,
                    "raw_sha256": evaluation.raw_sha256,
                    "meaning": ("Model-declared premise passes v1 structure, not verified pixel truth; "
                                "activation still needs domain acceptance AND the separate cabinet "
                                "literal-versus-exemption subdecision within D01"),
                })
    return {
        "schema": "safeshift.ct1.coverage-report.v1",
        "purpose": "READ_ONLY_DIAGNOSTIC_NOT_PREDICTION",
        "execution_policy_sha256": contract["policy_sha256"],
        "evidence_register_sha256": EVIDENCE_SHA,
        "audited_executor_sha256": EXECUTOR_SHA,
        "rule_count": len(inventory), "rules": inventory,
        "integrated_reachable_rule_ids": reachable_ids,
        "integrated_reachable_rule_count": len(reachable_ids),
        "integrated_reachable_levels": sorted(levels),
        "integrated_level02_03_reachable": {level: level in levels for level in ("Level02", "Level03")},
        "full_p_coverage": "BLOCKED_SCIENTIFIC_COVERAGE",
        "readiness_reason": "V1_NO_INTEGRATED_02_03_AND_PRIMARY_SCOPE_NOT_QUALIFIED",
        "pending_decisions": sorted({d for r in inventory for d in r["pending_decisions"]}) + ["Qempty"],
        "execution_grant": "NOT_ASSESSED",
        "input": input_record, "execution_v1": execution, "diagnostics": diagnostics,
    }


def main():
    import sys
    if len(sys.argv) != 1:
        raise SystemExit("coverage diagnostic takes no CLI inputs")
    print(json.dumps(coverage_report(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
