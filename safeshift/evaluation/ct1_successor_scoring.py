"""Unchanged v1 arithmetic with strictly sealed versioned successor coverage metadata."""

from safeshift.ct1_pilot import read_regular
from safeshift.data.saved_reports import checked, json_bytes, sha256
from safeshift.evaluation import ct1_e2, ct1_e2_scoring
from safeshift.evaluation.ct1_successor import LockedSuccessorPanel
from safeshift.evaluation.ct1_successor_contract import ROOT, SPEC_FILES, checked_contract
from safeshift.fulltrain.qwen_semantics import strict_json

SUPPORTED_VERSIONS = (1, 2, 3, 4, 5)
BOUND_CODE_PATHS = (
    "safeshift/evaluation/ct1_successor.py",
    "safeshift/evaluation/ct1_successor_contract.py",
    "safeshift/evaluation/ct1_successor_wire.py",
)

HISTORICAL_REACHABILITY_V1_PATH = "configs/ct1_e2/successor_cpu_reachability.v1.json"
HISTORICAL_REACHABILITY_V1_SHA = "ecc4cbdc752f5f004a4358367e2bb21549c8a4b96e93f6bea3462e889220d374"

REACHABILITY_PATH = "configs/ct1_e2/successor_cpu_reachability.v2.json"
REACHABILITY_SHA = "9c2ffdfff26fcf7b4c5f19a857c6a93c4ffcc625c1d8cd0f85664369d98f6203"
REACHABILITY_SCHEMA = "safeshift.ct1.successor-synthetic-reachability-v2"


def _resolve_version(panel):
    if type(panel) is not LockedSuccessorPanel or type(panel.projection) is not ct1_e2.LockedPanel:
        raise ValueError("SUCCESSOR_LOCKED_PANEL_REQUIRED")
    allowed = {checked_contract(version=v).implementation_sha256: v for v in SUPPORTED_VERSIONS}
    version = allowed.get(panel.implementation_sha256)
    if version is None:
        raise ValueError("SUCCESSOR_PANEL_SEAL")
    return version


def _check(panel, seal):
    version = _resolve_version(panel)
    if panel.seal() != seal:
        raise ValueError("SUCCESSOR_PANEL_SEAL")
    return version


def verify_historical_reachability_v1():
    """Verify the immutable historical v1 reachability archive without binding it to new code."""
    raw = checked(read_regular(ROOT / HISTORICAL_REACHABILITY_V1_PATH, 65536), HISTORICAL_REACHABILITY_V1_SHA)
    record = strict_json(raw)
    if (
        record.get("schema") != "safeshift.ct1.successor-synthetic-reachability-v1"
        or record.get("fixture_sha256") != SPEC_FILES["configs/ct1_e2/successor_rubric_fixtures.v2.json"]
        or record.get("rule_paths") != 19
        or record.get("valid_packets") != 137
    ):
        raise ValueError("SUCCESSOR_HISTORICAL_V1_REACHABILITY_INVALID")
    return {
        "path": HISTORICAL_REACHABILITY_V1_PATH,
        "sha256": HISTORICAL_REACHABILITY_V1_SHA,
        "schema": record["schema"],
        "status": "HISTORICAL_ARCHIVE_VERIFIED_PRE_WIRE_V5_CODE",
        "bound_historical_code_hashes": dict(record["code_hashes"]),
    }


def coverage(panel):
    version = _resolve_version(panel)
    contract = checked_contract(version=version)
    runtime = contract.runtime()

    record = strict_json(checked(read_regular(ROOT / REACHABILITY_PATH, 2**20), REACHABILITY_SHA))
    if (
        record.get("schema") != REACHABILITY_SCHEMA
        or record.get("status") != "SYNTHETIC_REACHABILITY_VERIFIED_NOT_REAL_IMAGE_EFFICACY"
        or record.get("authorization") != "NOT_GRANTED"
    ):
        raise ValueError("SUCCESSOR_REACHABILITY_SCHEMA_OR_STATUS")

    hist = verify_historical_reachability_v1()
    pred = record.get("historical_predecessor")
    if (
        type(pred) is not dict
        or pred.get("path") != HISTORICAL_REACHABILITY_V1_PATH
        or pred.get("sha256") != HISTORICAL_REACHABILITY_V1_SHA
    ):
        raise ValueError("SUCCESSOR_REACHABILITY_PREDECESSOR_BINDING")

    code_hashes = record.get("code_hashes")
    if type(code_hashes) is not dict or set(code_hashes) != set(BOUND_CODE_PATHS):
        raise ValueError("SUCCESSOR_REACHABILITY_CODE_BINDING_SET")
    for path in BOUND_CODE_PATHS:
        checked(read_regular(ROOT / path, 2**20), code_hashes[path])

    if record.get("fixture_sha256") != SPEC_FILES["configs/ct1_e2/successor_rubric_fixtures.v2.json"]:
        raise ValueError("SUCCESSOR_REACHABILITY_FIXTURE_BINDING")
    if (
        record.get("policy_sha256") != SPEC_FILES["configs/ct1_e2/successor_rules.v2.json"]
        or record.get("schema_sha256") != SPEC_FILES["configs/ct1_e2/successor_facts.schema.v2.json"]
    ):
        raise ValueError("SUCCESSOR_REACHABILITY_SPEC_BINDING")

    contracts = record.get("contracts")
    if type(contracts) is not dict or set(contracts) != {str(v) for v in SUPPORTED_VERSIONS}:
        raise ValueError("SUCCESSOR_REACHABILITY_CONTRACT_SET")
    entry = contracts[str(version)]
    witnesses = record.get("witnesses")
    if type(witnesses) is not dict or len(witnesses) != 19:
        raise ValueError("SUCCESSOR_REACHABILITY_WITNESS_SET")
    witnesses_sha = sha256(json_bytes(witnesses))

    if (
        type(entry) is not dict
        or entry.get("version") != version
        or entry.get("implementation_sha256") != contract.implementation_sha256
        or entry.get("facts_parser") != contract.facts_parser
        or entry.get("policy_sha256") != runtime["policy_sha256"]
        or entry.get("facts_schema_sha256") != runtime["facts_schema_sha256"]
        or entry.get("facts_wire_schema_sha256") != runtime.get("facts_wire_schema_sha256")
        or entry.get("prompt_f_sha256") != runtime["prompt_sha256"]["F"]
        or entry.get("valid_packets") != 137
        or entry.get("rule_paths") != 19
        or entry.get("levels") != ["Level01", "Level02", "Level03"]
        or entry.get("witnesses_sha256") != witnesses_sha
        or record.get("valid_packets") != 137
        or record.get("rule_paths") != 19
        or record.get("levels") != ["Level01", "Level02", "Level03"]
    ):
        raise ValueError("SUCCESSOR_REACHABILITY_VERSION_BINDING")

    return {
        "status": "SCOPED_SUCCESSOR_CPU_IMPLEMENTED_REAL_IMAGE_EFFICACY_UNVERIFIED",
        "panel_seal": panel.seal(),
        "projection_seal": panel.projection.seal(),
        "contract_version": version,
        "facts_parser": contract.facts_parser,
        "implementation_sha256": panel.implementation_sha256,
        "spec_hashes": dict(SPEC_FILES),
        "integrated_rule_paths": 19,
        "source_supported_ids": 22,
        "blocked_ids": ["REQUIRED_PPE_MISSING", "FOREIGN_OBJECT", "SMALL_FOREIGN_OBJECT"],
        "reachability": {
            "schema": record["schema"],
            "status": record["status"],
            "record_sha256": REACHABILITY_SHA,
            "historical_v1_sha256": hist["sha256"],
            "contract_version": version,
            "rule_paths": entry["rule_paths"],
            "levels": entry["levels"],
            "witnesses_sha256": witnesses_sha,
        },
        "authorization": "NOT_GRANTED",
    }


def score_method(method, panel, *, panel_sha256, samples):
    if method not in ct1_e2.METHODS:
        raise ValueError("CT1_E2_METHOD_NO_COMPLETE_CANONICAL_CONTRACT")
    _check(panel, panel_sha256)
    return ct1_e2_scoring.score_method(
        method, panel.projection, panel_sha256=panel.projection.seal(), samples=samples,
    )


def cost_summary(panel, *, panel_sha256):
    _check(panel, panel_sha256)
    result = ct1_e2.cost_summary(panel.projection)
    legacy = result.pop("coverage")
    result.update(coverage=coverage(panel), legacy_arithmetic_metadata={"coverage": legacy})
    return result


def score_development(panel, *, panel_sha256, samples, support_minima=None):
    _check(panel, panel_sha256)
    result = ct1_e2_scoring.score_development(
        panel.projection, panel_sha256=panel.projection.seal(), samples=samples, support_minima=support_minima,
    )
    legacy = {k: result.pop(k) for k in ("scientific_coverage", "campaign_authorization")}
    legacy["cost_coverage"] = result["cost"].pop("coverage")
    result["legacy_arithmetic_metadata"] = legacy
    result["scientific_coverage"] = coverage(panel)
    result["campaign_authorization"] = "NOT_GRANTED"
    result["cost"]["coverage"] = coverage(panel)
    return result
