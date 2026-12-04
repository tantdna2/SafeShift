"""Unchanged v1 arithmetic with separately sealed successor coverage metadata."""

from safeshift.evaluation import ct1_e2, ct1_e2_scoring
from safeshift.evaluation.ct1_successor import LockedSuccessorPanel
from safeshift.evaluation.ct1_successor_contract import checked_contract, SPEC_FILES, ROOT
from safeshift.data.saved_reports import checked,sha256
from safeshift.ct1_pilot import read_regular
from safeshift.fulltrain.qwen_semantics import strict_json

REACHABILITY_PATH='configs/ct1_e2/successor_cpu_reachability.v1.json'
REACHABILITY_SHA='ecc4cbdc752f5f004a4358367e2bb21549c8a4b96e93f6bea3462e889220d374'


def _check(panel, seal):
    if type(panel) is not LockedSuccessorPanel or type(panel.projection) is not ct1_e2.LockedPanel:
        raise ValueError("SUCCESSOR_LOCKED_PANEL_REQUIRED")
    allowed = {checked_contract(version=v).implementation_sha256 for v in (1, 2, 3, 4, 5)}
    if panel.seal() != seal or panel.implementation_sha256 not in allowed:
        raise ValueError("SUCCESSOR_PANEL_SEAL")


def coverage(panel):
    record=strict_json(checked(read_regular(ROOT/REACHABILITY_PATH,65536),REACHABILITY_SHA))
    for path,digest in record['code_hashes'].items():
        checked(read_regular(ROOT/path,2**20),digest)
    if record['fixture_sha256']!=SPEC_FILES['configs/ct1_e2/successor_rubric_fixtures.v2.json']:
        raise ValueError('SUCCESSOR_REACHABILITY_FIXTURE_BINDING')
    return {"status": "SCOPED_SUCCESSOR_CPU_IMPLEMENTED_REAL_IMAGE_EFFICACY_UNVERIFIED",
            "panel_seal": panel.seal(), "projection_seal": panel.projection.seal(),
            "implementation_sha256": panel.implementation_sha256, "spec_hashes": dict(SPEC_FILES),
            "integrated_rule_paths": 19, "source_supported_ids": 22,
            "blocked_ids": ["REQUIRED_PPE_MISSING", "FOREIGN_OBJECT", "SMALL_FOREIGN_OBJECT"],
            "reachability": {"status":record['status'],"record_sha256":REACHABILITY_SHA,
                             "rule_paths":record['rule_paths'],"levels":record['levels']},
            "authorization": "NOT_GRANTED"}


def score_method(method, panel, *, panel_sha256, samples):
    if method not in ct1_e2.METHODS:
        raise ValueError("CT1_E2_METHOD_NO_COMPLETE_CANONICAL_CONTRACT")
    _check(panel, panel_sha256)
    return ct1_e2_scoring.score_method(method, panel.projection,
                                     panel_sha256=panel.projection.seal(), samples=samples)


def cost_summary(panel, *, panel_sha256):
    _check(panel, panel_sha256)
    result = ct1_e2.cost_summary(panel.projection)
    legacy = result.pop("coverage")
    result.update(coverage=coverage(panel), legacy_arithmetic_metadata={"coverage": legacy})
    return result


def score_development(panel, *, panel_sha256, samples, support_minima=None):
    _check(panel, panel_sha256)
    result = ct1_e2_scoring.score_development(panel.projection, panel_sha256=panel.projection.seal(),
                                            samples=samples, support_minima=support_minima)
    legacy = {k: result.pop(k) for k in ("scientific_coverage", "campaign_authorization")}
    legacy["cost_coverage"] = result["cost"].pop("coverage")
    result["legacy_arithmetic_metadata"] = legacy
    result["scientific_coverage"] = coverage(panel)
    result["campaign_authorization"] = "NOT_GRANTED"
    result["cost"]["coverage"] = coverage(panel)
    return result
