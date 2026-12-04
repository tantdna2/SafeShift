"""Unchanged v1 arithmetic with strictly sealed, fail-closed versioned successor coverage metadata."""

import copy
from dataclasses import asdict

from safeshift.ct1_pilot import read_regular
from safeshift.data.saved_reports import checked, json_bytes, sha256
from safeshift.data.validation import validate_identifier
from safeshift.evaluation import ct1_e2, ct1_e2_scoring
from safeshift.evaluation.ct1_e2_contract import DEVELOPMENT_N, MAX_JOBS, MAX_JOB_MS
from safeshift.evaluation.ct1_successor import Evaluation, LockedSuccessorPanel
from safeshift.evaluation.ct1_successor_contract import ROOT, SPEC_FILES, checked_contract
from safeshift.evaluation.full_train_benchmark import is_sha256
from safeshift.fulltrain.qwen_semantics import LEVELS, strict_json

SUPPORTED_VERSIONS = (1, 2, 3, 4, 5)
BOUND_CODE_PATHS = (
    "safeshift/evaluation/ct1_successor.py",
    "safeshift/evaluation/ct1_successor_contract.py",
    "safeshift/evaluation/ct1_successor_wire.py",
)

HISTORICAL_REACHABILITY_V1_PATH = "configs/ct1_e2/successor_cpu_reachability.v1.json"
HISTORICAL_REACHABILITY_V1_SHA = "ecc4cbdc752f5f004a4358367e2bb21549c8a4b96e93f6bea3462e889220d374"

PRIOR_REACHABILITY_V2_PATH = "configs/ct1_e2/successor_cpu_reachability.v2.json"
PRIOR_REACHABILITY_V2_SHA = "9c2ffdfff26fcf7b4c5f19a857c6a93c4ffcc625c1d8cd0f85664369d98f6203"

REACHABILITY_PATH = "configs/ct1_e2/successor_cpu_reachability.v3.json"
REACHABILITY_SHA = "9cbb50259bb4727a73be9a9de827ffcfef4a8f08f6b31c1d49407f1d5dc651c3"
REACHABILITY_SCHEMA = "safeshift.ct1.successor-synthetic-reachability-v3"


def _exact_int(value, expected):
    return type(value) is int and value == expected


def _exact_int_range(value, lo, hi):
    return type(value) is int and lo <= value <= hi


def verify_historical_reachability_v1():
    """Verify the immutable historical v1 reachability archive without binding it to new code."""
    raw = checked(read_regular(ROOT / HISTORICAL_REACHABILITY_V1_PATH, 65536), HISTORICAL_REACHABILITY_V1_SHA)
    record = strict_json(raw)
    if (
        record.get("schema") != "safeshift.ct1.successor-synthetic-reachability-v1"
        or record.get("fixture_sha256") != SPEC_FILES["configs/ct1_e2/successor_rubric_fixtures.v2.json"]
        or not _exact_int(record.get("rule_paths"), 19)
        or not _exact_int(record.get("valid_packets"), 137)
    ):
        raise ValueError("SUCCESSOR_HISTORICAL_V1_REACHABILITY_INVALID")
    return {
        "path": HISTORICAL_REACHABILITY_V1_PATH,
        "sha256": HISTORICAL_REACHABILITY_V1_SHA,
        "schema": record["schema"],
        "status": "HISTORICAL_ARCHIVE_VERIFIED_PRE_WIRE_V5_CODE",
        "bound_historical_code_hashes": dict(record["code_hashes"]),
    }


def _validate_panel_contract(panel, contracts):
    if type(panel) is not LockedSuccessorPanel or type(panel.projection) is not ct1_e2.LockedPanel:
        raise ValueError("SUCCESSOR_LOCKED_PANEL_REQUIRED")
    if type(panel.implementation_sha256) is not str:
        raise ValueError("SUCCESSOR_PANEL_SEAL")
    by_impl = {c.implementation_sha256: v for v, c in contracts.items()}
    version = by_impl.get(panel.implementation_sha256)
    if version is None:
        raise ValueError("SUCCESSOR_PANEL_SEAL")
    contract = contracts[version]
    runtime = contract.runtime()
    expected_runtime_sha = sha256(json_bytes(runtime))

    proj = panel.projection
    if (
        not is_sha256(proj.plan_sha256)
        or not is_sha256(proj.ledger_sha256)
        or type(proj.cases) is not tuple
        or type(proj.jobs) is not tuple
        or type(panel.evidence) is not tuple
    ):
        raise ValueError("SUCCESSOR_PANEL_STRUCTURE")
    if len(proj.cases) != DEVELOPMENT_N or len(panel.evidence) != DEVELOPMENT_N:
        raise ValueError("SUCCESSOR_PANEL_CASE_OR_EVIDENCE_COUNT")
    if len(proj.jobs) > MAX_JOBS:
        raise ValueError("SUCCESSOR_PANEL_JOB_CAP")

    job_ids = set()
    non_qual_jobs = set()
    for job in proj.jobs:
        if type(job) is not ct1_e2.Job or type(job.attempt_id) is not str:
            raise ValueError("SUCCESSOR_PANEL_JOB_TYPE")
        validate_identifier(job.attempt_id, "attempt_id")
        if job.attempt_id in job_ids or job.phase not in ("qualification", "development", "retry"):
            raise ValueError("SUCCESSOR_PANEL_JOB_IDENTITY")
        if not _exact_int_range(job.wall_ms, 0, MAX_JOB_MS):
            raise ValueError("SUCCESSOR_PANEL_JOB_WALL")
        if job.phase == "qualification":
            qcost = job.qualification
            if (
                type(qcost) is not ct1_e2.QualificationCost
                or not _exact_int_range(qcost.consumed_calls, 0, 10**9)
                or not _exact_int_range(qcost.measured_calls, 0, qcost.consumed_calls)
                or not _exact_int_range(qcost.measured_generate_ms, 0, job.wall_ms)
            ):
                raise ValueError("SUCCESSOR_PANEL_QUALIFICATION_COST")
        else:
            if job.qualification is not None:
                raise ValueError("SUCCESSOR_PANEL_NON_QUAL_COST")
            non_qual_jobs.add(job.attempt_id)
        job_ids.add(job.attempt_id)

    seen_cases = set()
    seen_images = set()
    shared_source_commit = None
    shared_series_id = None
    shared_runtime_sha = None
    all_stages = []

    for idx, (case, ev_pair) in enumerate(zip(proj.cases, panel.evidence)):
        if type(case) is not ct1_e2.Case or type(ev_pair) is not tuple or len(ev_pair) != 2:
            raise ValueError("SUCCESSOR_PANEL_CASE_OR_EVIDENCE_TYPE")
        ev_case_id, ev = ev_pair
        if (
            type(case.case_id) is not str
            or not ct1_e2.CASE_ID.fullmatch(case.case_id)
            or case.case_id in seen_cases
            or type(ev_case_id) is not str
            or ev_case_id != case.case_id
        ):
            raise ValueError("SUCCESSOR_PANEL_CASE_ALIGNMENT")
        seen_cases.add(case.case_id)

        if case.f.facts is not None or type(case.q) is not ct1_e2.QOperatorRecord or case.q.evaluation is not None:
            raise ValueError("SUCCESSOR_PANEL_PROJECTION_INVARIANT")

        case_image_sha = None
        case_ordinals = set()
        for arm, stage in (("A", case.a), ("D", case.d), ("F", case.f)):
            if type(stage) is not ct1_e2.Stage or type(stage.identity) is not ct1_e2.SlotIdentity:
                raise ValueError("SUCCESSOR_PANEL_STAGE_TYPE")
            ident = stage.identity
            if (
                ident.case_id != case.case_id
                or ident.arm != arm
                or not _exact_int_range(ident.ordinal, 1, DEVELOPMENT_N * 3)
                or not is_sha256(ident.image_sha256)
                or ident.plan_sha256 != proj.plan_sha256
                or type(ident.source_commit) is not str
                or not ct1_e2.OID.fullmatch(ident.source_commit)
                or not is_sha256(ident.runtime_sha256)
            ):
                raise ValueError("SUCCESSOR_PANEL_SLOT_IDENTITY")
            validate_identifier(ident.series_id, "series_id")
            case_ordinals.add(ident.ordinal)

            if case_image_sha is None:
                case_image_sha = ident.image_sha256
            elif ident.image_sha256 != case_image_sha:
                raise ValueError("SUCCESSOR_PANEL_CASE_IMAGE_MISMATCH")

            if shared_source_commit is None:
                shared_source_commit = ident.source_commit
                shared_series_id = ident.series_id
                shared_runtime_sha = ident.runtime_sha256
            elif (
                ident.source_commit != shared_source_commit
                or ident.series_id != shared_series_id
                or ident.runtime_sha256 != shared_runtime_sha
            ):
                raise ValueError("SUCCESSOR_PANEL_SERIES_OR_SOURCE_MISMATCH")

            if version in (2, 3, 4, 5) and ident.runtime_sha256 != expected_runtime_sha:
                raise ValueError("SUCCESSOR_PANEL_RUNTIME_CONTRACT_MISMATCH")

            expected_parser = contract.facts_parser if arm == "F" else runtime["classification_parser"]
            if (
                ident.model_id != runtime["model_id"]
                or ident.revision != runtime["revision"]
                or ident.policy_sha256 != runtime["policy_sha256"]
                or ident.facts_schema_sha256 != runtime["facts_schema_sha256"]
                or ident.prompt_sha256 != runtime["prompt_sha256"][arm]
                or ident.parser != expected_parser
            ):
                raise ValueError("SUCCESSOR_PANEL_CONTRACT_IDENTITY_MISMATCH")

            if type(stage.intent) is not bool or type(stage.consumed) is not bool or type(stage.wrapped) is not bool:
                raise ValueError("SUCCESSOR_PANEL_STAGE_FLAGS")
            if stage.cost is not None:
                if type(stage.cost) is not ct1_e2.CallCost:
                    raise ValueError("SUCCESSOR_PANEL_STAGE_COST_TYPE")
                ct1_e2._cost(asdict(stage.cost), runtime["generation"])

            if stage.acquisition == "NOT_ATTEMPTED":
                if (
                    stage.status != "NOT_ATTEMPTED"
                    or stage.attempt_id is not None
                    or stage.raw_sha256 is not None
                    or stage.level is not None
                    or stage.intent
                    or stage.consumed
                    or stage.cost is not None
                    or stage.error is not None
                ):
                    raise ValueError("SUCCESSOR_PANEL_NOT_ATTEMPTED_FIELDS")
            elif stage.acquisition == "TECHNICAL_ERROR":
                if (
                    stage.status != "TECHNICAL_ERROR"
                    or stage.attempt_id not in non_qual_jobs
                    or stage.raw_sha256 is not None
                    or stage.level is not None
                    or (stage.consumed and not stage.intent)
                    or (stage.cost is not None and not stage.consumed)
                    or type(stage.error) is not str
                    or not stage.error.strip()
                ):
                    raise ValueError("SUCCESSOR_PANEL_TECHNICAL_ERROR_FIELDS")
            elif stage.acquisition == "RETURNED":
                if (
                    stage.status not in ("SUCCESS", "INVALID")
                    or stage.attempt_id not in non_qual_jobs
                    or not stage.intent
                    or not stage.consumed
                    or not is_sha256(stage.raw_sha256)
                    or (stage.cost is not None and stage.cost.output_tokens == 0)
                ):
                    raise ValueError("SUCCESSOR_PANEL_RETURNED_FIELDS")
                if arm == "F":
                    if stage.level is not None:
                        raise ValueError("SUCCESSOR_PANEL_F_LEVEL_FORBIDDEN")
                elif stage.status == "SUCCESS":
                    if stage.level not in LEVELS:
                        raise ValueError("SUCCESSOR_PANEL_STAGE_LEVEL")
                elif stage.level is not None:
                    raise ValueError("SUCCESSOR_PANEL_INVALID_STAGE_LEVEL")
            else:
                raise ValueError("SUCCESSOR_PANEL_ACQUISITION_STATUS")
            all_stages.append(stage)

        if case_ordinals != {3 * idx + 1, 3 * idx + 2, 3 * idx + 3}:
            raise ValueError("SUCCESSOR_PANEL_SLOT_ORDINAL_ORDER")
        if case_image_sha in seen_images:
            raise ValueError("SUCCESSOR_PANEL_DUPLICATE_IMAGE_SHA")
        seen_images.add(case_image_sha)

        if case.f.acquisition == "RETURNED":
            if (
                type(ev) is not Evaluation
                or ev.policy_sha256 != runtime["policy_sha256"]
                or ev.schema_sha256 != runtime["facts_schema_sha256"]
                or ev.status != case.f.status
                or ev.raw_sha256 != case.f.raw_sha256
            ):
                raise ValueError("SUCCESSOR_PANEL_EVIDENCE_MISMATCH")
            if ev.status == "SUCCESS":
                if type(ev.facts) is not bytes or not ev.facts or ev.error is not None:
                    raise ValueError("SUCCESSOR_PANEL_EVIDENCE_SUCCESS_FIELDS")
            elif ev.facts is not None:
                raise ValueError("SUCCESSOR_PANEL_EVIDENCE_INVALID_FIELDS")
        elif ev is not None:
            raise ValueError("SUCCESSOR_PANEL_UNEXPECTED_EVIDENCE")

        hits = ev.hits if ev and ev.status == "SUCCESS" else ()
        anchor = ct1_e2.Outcome(case.a.status, case.a.level, "EXACT_A", case.a.raw_sha256)
        expected_p = ct1_e2._merge_label(anchor, hits, case.f.status == "SUCCESS")
        expected_r01 = ct1_e2._merge_label(anchor, [h for h in hits if h == "Level01"], case.f.status == "SUCCESS")
        expected_af = ct1_e2._merge_label(
            anchor, [case.d.level] if case.d.level else [], case.d.status == "SUCCESS",
        )
        expected_q = ct1_e2.QOperatorRecord(
            case.case_id,
            ("HIT" if hits else "BLOCKED_SPEC") if case.f.status == "SUCCESS" else case.f.status,
            min(hits, default=None),
            None,
        )
        if (case.p, case.r01, case.af, case.q) != (expected_p, expected_r01, expected_af, expected_q):
            raise ValueError("SUCCESSOR_PANEL_DERIVED_OUTCOME_MISMATCH")

    ct1_e2._attempt_costs(proj.jobs, all_stages)
    return version, contract


def _verify_reachability_v3(contracts):
    record = strict_json(checked(read_regular(ROOT / REACHABILITY_PATH, 2**20), REACHABILITY_SHA))
    if (
        type(record) is not dict
        or record.get("schema") != REACHABILITY_SCHEMA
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

    checked(read_regular(ROOT / PRIOR_REACHABILITY_V2_PATH, 2**20), PRIOR_REACHABILITY_V2_SHA)
    prior_v2 = record.get("prior_v2_record")
    if (
        type(prior_v2) is not dict
        or prior_v2.get("path") != PRIOR_REACHABILITY_V2_PATH
        or prior_v2.get("sha256") != PRIOR_REACHABILITY_V2_SHA
    ):
        raise ValueError("SUCCESSOR_REACHABILITY_PRIOR_V2_BINDING")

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

    witnesses = record.get("witnesses")
    if type(witnesses) is not dict or len(witnesses) != 19:
        raise ValueError("SUCCESSOR_REACHABILITY_WITNESS_SET")
    witnesses_sha = sha256(json_bytes(witnesses))
    full_trace_sha = record.get("full_trace_parity_sha256")
    if (
        not _exact_int(record.get("valid_packets"), 137)
        or not _exact_int(record.get("invalid_packets"), 13)
        or not _exact_int(record.get("rule_paths"), 19)
        or not _exact_int(record.get("total_rules_traced"), 22)
        or record.get("levels") != ["Level01", "Level02", "Level03"]
        or record.get("canonical_roundtrip_verified") is not True
        or record.get("full_trace_parity_verified") is not True
        or record.get("expected_oracles_verified") is not True
        or record.get("parse_invalid_verified") is not True
        or not is_sha256(full_trace_sha)
    ):
        raise ValueError("SUCCESSOR_REACHABILITY_TOP_INVARIANTS")

    entries = record.get("contracts")
    if type(entries) is not dict or set(entries) != {str(v) for v in SUPPORTED_VERSIONS}:
        raise ValueError("SUCCESSOR_REACHABILITY_CONTRACT_SET")

    # Semantically validate ALL 5 sealed contract entries, not only the dispatched version!
    for v in SUPPORTED_VERSIONS:
        entry = entries[str(v)]
        contract = contracts[v]
        runtime = contract.runtime()
        if (
            type(entry) is not dict
            or not _exact_int(entry.get("version"), v)
            or entry.get("implementation_sha256") != contract.implementation_sha256
            or entry.get("facts_parser") != contract.facts_parser
            or entry.get("policy_sha256") != runtime["policy_sha256"]
            or entry.get("facts_schema_sha256") != runtime["facts_schema_sha256"]
            or entry.get("facts_wire_schema_sha256") != runtime.get("facts_wire_schema_sha256")
            or entry.get("prompt_f_sha256") != runtime["prompt_sha256"]["F"]
            or not _exact_int(entry.get("valid_packets"), 137)
            or not _exact_int(entry.get("invalid_packets"), 13)
            or not _exact_int(entry.get("rule_paths"), 19)
            or not _exact_int(entry.get("total_rules_traced"), 22)
            or entry.get("levels") != ["Level01", "Level02", "Level03"]
            or entry.get("witnesses_sha256") != witnesses_sha
            or entry.get("full_trace_parity_sha256") != full_trace_sha
            or entry.get("canonical_roundtrip_verified") is not True
            or entry.get("expected_oracles_verified") is not True
            or entry.get("parse_invalid_verified") is not True
        ):
            raise ValueError("SUCCESSOR_REACHABILITY_VERSION_BINDING")

    return record, hist, witnesses_sha, full_trace_sha


def _verify_and_build_coverage(panel, *, seal=None, require_seal=False):
    contracts = {v: checked_contract(version=v) for v in SUPPORTED_VERSIONS}
    version, contract = _validate_panel_contract(panel, contracts)
    if require_seal and (type(seal) is not str or panel.seal() != seal):
        raise ValueError("SUCCESSOR_PANEL_SEAL")
    record, hist, witnesses_sha, full_trace_sha = _verify_reachability_v3(contracts)
    entry = record["contracts"][str(version)]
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
            "prior_v2_sha256": PRIOR_REACHABILITY_V2_SHA,
            "contract_version": version,
            "rule_paths": entry["rule_paths"],
            "total_rules_traced": entry["total_rules_traced"],
            "valid_packets": entry["valid_packets"],
            "invalid_packets": entry["invalid_packets"],
            "levels": list(entry["levels"]),
            "witnesses_sha256": witnesses_sha,
            "full_trace_parity_sha256": full_trace_sha,
        },
        "authorization": "NOT_GRANTED",
    }


def coverage(panel):
    return _verify_and_build_coverage(panel, require_seal=False)


def score_method(method, panel, *, panel_sha256, samples):
    if method not in ct1_e2.METHODS:
        raise ValueError("CT1_E2_METHOD_NO_COMPLETE_CANONICAL_CONTRACT")
    _verify_and_build_coverage(panel, seal=panel_sha256, require_seal=True)
    return ct1_e2_scoring.score_method(
        method, panel.projection, panel_sha256=panel.projection.seal(), samples=samples,
    )


def cost_summary(panel, *, panel_sha256):
    cov = _verify_and_build_coverage(panel, seal=panel_sha256, require_seal=True)
    result = ct1_e2.cost_summary(panel.projection)
    legacy = result.pop("coverage")
    result.update(coverage=cov, legacy_arithmetic_metadata={"coverage": legacy})
    return result


def score_development(panel, *, panel_sha256, samples, support_minima=None):
    cov = _verify_and_build_coverage(panel, seal=panel_sha256, require_seal=True)
    result = ct1_e2_scoring.score_development(
        panel.projection, panel_sha256=panel.projection.seal(), samples=samples, support_minima=support_minima,
    )
    legacy = {k: result.pop(k) for k in ("scientific_coverage", "campaign_authorization")}
    legacy["cost_coverage"] = result["cost"].pop("coverage")
    result["legacy_arithmetic_metadata"] = legacy
    result["scientific_coverage"] = cov
    result["campaign_authorization"] = "NOT_GRANTED"
    result["cost"]["coverage"] = copy.deepcopy(cov)
    return result
