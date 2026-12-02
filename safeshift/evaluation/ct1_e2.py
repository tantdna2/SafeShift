"""Replay sealed pre-parse CT1 E2 records and derive CPU predictions.

The controller has no acquisition backend. Prediction locking never receives GT.
"""

from dataclasses import asdict, dataclass
import re
from statistics import median

from safeshift.ct1_pilot import read_regular
from safeshift.data.saved_reports import checked, json_bytes, sha256
from safeshift.data.validation import validate_identifier
from safeshift.evaluation.ct1_e2_contract import (
    ARMS, COVERAGE, DEVELOPMENT_N, MAX_JOBS, MAX_JOB_MS, ROOT, load_contract,
)
from safeshift.evaluation.ct1_facts import FACTS_PARSER, Evaluation, evaluate_facts, parse_facts
from safeshift.evaluation.full_train_benchmark import is_sha256
from safeshift.fulltrain.qwen_semantics import LEVELS, fields, parse_classification, strict_json

METHODS = ("A", "D", "P", "R01", "AF")
ACQUIRE = ("RETURNED", "TECHNICAL_ERROR", "NOT_ATTEMPTED")
PARSE = ("SUCCESS", "INVALID")
MAX_PLAN_BYTES = 65536
MAX_LEDGER_BYTES = 16 * 1024 * 1024
OID = re.compile(r"[0-9a-f]{40}")
CASE_ID = re.compile(r"[A-Za-z0-9_-]{1,80}")


@dataclass(frozen=True)
class SlotIdentity:
    case_id: str
    arm: str
    ordinal: int
    image_sha256: str
    plan_sha256: str
    source_commit: str
    runtime_sha256: str
    series_id: str
    model_id: str
    revision: str
    prompt_sha256: str
    parser: str
    facts_schema_sha256: str
    policy_sha256: str


@dataclass(frozen=True)
class CallCost:
    text_tokens: int | None
    visual_tokens: int | None
    output_tokens: int | None
    generate_ms: int | None
    eos: bool | None
    at_cap: bool | None


@dataclass(frozen=True)
class Stage:
    identity: SlotIdentity
    acquisition: str
    status: str
    attempt_id: str | None = None
    raw_sha256: str | None = None
    level: str | None = None
    facts: Evaluation | None = None
    intent: bool = False
    consumed: bool = False
    cost: CallCost | None = None
    error: str | None = None
    wrapped: bool = False


@dataclass(frozen=True)
class Outcome:
    status: str
    level: str | None
    reason: str
    anchor_raw_sha256: str | None = None


@dataclass(frozen=True)
class QOperatorRecord:
    case_id: str
    status: str
    hit_level: str | None
    evaluation: Evaluation | None


@dataclass(frozen=True)
class Case:
    case_id: str
    a: Stage
    d: Stage
    f: Stage
    p: Outcome
    r01: Outcome
    af: Outcome
    q: QOperatorRecord


@dataclass(frozen=True)
class QualificationCost:
    consumed_calls: int
    measured_calls: int
    measured_generate_ms: int


@dataclass(frozen=True)
class Job:
    attempt_id: str
    phase: str
    wall_ms: int
    qualification: QualificationCost | None = None


@dataclass(frozen=True)
class LockedPanel:
    plan_sha256: str
    ledger_sha256: str
    cases: tuple[Case, ...]
    jobs: tuple[Job, ...]

    def seal(self):
        return sha256(json_bytes(asdict(self)))


def _plan_slots(plan, plan_sha, contract):
    fields(plan, {"source_commit", "runtime_sha256", "model_id", "revision", "series_id",
                  "generation", "cases"})
    if (type(plan["source_commit"]) is not str or not OID.fullmatch(plan["source_commit"])
            or not is_sha256(plan["runtime_sha256"]) or plan["generation"] != contract["generation"]
            or (plan["model_id"], plan["revision"]) != (contract["model_id"], contract["revision"])
            or type(plan["cases"]) is not list or not 1 <= len(plan["cases"]) <= DEVELOPMENT_N):
        raise ValueError("CT1_E2_PLAN_CONTRACT")
    validate_identifier(plan["series_id"], "series_id")
    seen = set()
    images = set()
    slots = []
    for case in plan["cases"]:
        fields(case, {"case_id", "image_sha256", "order"})
        key = case["case_id"]
        if (type(key) is not str or not CASE_ID.fullmatch(key) or key in seen
                or not is_sha256(case["image_sha256"]) or type(case["order"]) is not list
                or len(case["order"]) != len(ARMS) or any(type(arm) is not str for arm in case["order"])
                or set(case["order"]) != set(ARMS)):
            raise ValueError("CT1_E2_CASE_CONTRACT")
        seen.add(key)
        if case["image_sha256"] in images:
            raise ValueError("CT1_E2_DUPLICATE_IMAGE_SHA")
        images.add(case["image_sha256"])
        for arm in case["order"]:
            slots.append(SlotIdentity(
                key, arm, len(slots) + 1, case["image_sha256"], plan_sha, plan["source_commit"],
                plan["runtime_sha256"], plan["series_id"], plan["model_id"], plan["revision"],
                contract["prompt_sha256"][arm],
                FACTS_PARSER if arm == "F" else contract["classification_parser"],
                contract["facts_schema_sha256"], contract["policy_sha256"]))
    return tuple(slots)


def _jobs(rows):
    if type(rows) is not list or len(rows) > MAX_JOBS:
        raise ValueError("CT1_E2_JOB_CAP")
    jobs = {}
    for row in rows:
        fields(row, {"attempt_id", "phase", "wall_ms"}, {"qualification"})
        qualification = row.get("qualification")
        if row["phase"] == "qualification":
            fields(qualification, set(QualificationCost.__dataclass_fields__))
            if (any(type(v) is not int or v < 0 for v in qualification.values())
                    or qualification["measured_calls"] > qualification["consumed_calls"]
                    or (qualification["measured_calls"] == 0 and qualification["measured_generate_ms"] != 0)):
                raise ValueError("CT1_E2_QUALIFICATION_COST")
            job = Job(row["attempt_id"], row["phase"], row["wall_ms"], QualificationCost(**qualification))
        else:
            if "qualification" in row:
                raise ValueError("CT1_E2_QUALIFICATION_COST_ONLY_FOR_QUALIFICATION")
            job = Job(**row)
        validate_identifier(job.attempt_id, "attempt_id")
        if (job.attempt_id in jobs or job.phase not in ("development", "qualification", "retry")
                or type(job.wall_ms) is not int or not 0 <= job.wall_ms <= MAX_JOB_MS):
            raise ValueError("CT1_E2_JOB_BINDING_OR_CAP")
        jobs[job.attempt_id] = job
    return jobs


def _attempt_costs(jobs, stages):
    """Reconcile measured time with serial job wall, including failed calls."""
    counts = {job.attempt_id: [0, 0, 0] for job in jobs}
    for stage in stages:
        if not stage.consumed:
            continue
        count = counts[stage.attempt_id]
        count[0] += 1
        measured = stage.cost.generate_ms if stage.cost is not None else None
        if measured is not None:
            count[1] += 1
            count[2] += measured
    accounting = []
    for job in jobs:
        consumed, measured, total = counts[job.attempt_id]
        if job.qualification is not None:
            qualification = job.qualification
            consumed, measured, total = (
                qualification.consumed_calls, qualification.measured_calls, qualification.measured_generate_ms,
            )
        if (consumed and job.wall_ms <= 0) or total > job.wall_ms:
            raise ValueError("CT1_E2_SERIAL_ATTEMPT_WALL_BUDGET")
        accounting.append({"attempt_id": job.attempt_id, "consumed_calls": consumed,
                           "measured_calls": measured, "unmeasured_calls": consumed - measured,
                           "measured_generate_ms": total if measured else None})
    return accounting


def _cost(descriptor, generation):
    fields(descriptor, set(CallCost.__dataclass_fields__))
    cost = CallCost(**descriptor)
    for value, maximum in ((cost.text_tokens, generation["max_input"]),
                           (cost.visual_tokens, generation["max_input"]),
                           (cost.output_tokens, generation["max_new_tokens"]),
                           (cost.generate_ms, MAX_JOB_MS)):
        if value is not None and (type(value) is not int or not 0 <= value <= maximum):
            raise ValueError("CT1_E2_EFFECTIVE_CALL_CAP")
    if (cost.text_tokens or 0) + (cost.visual_tokens or 0) > generation["max_input"]:
        raise ValueError("CT1_E2_INPUT_TOKEN_CAP")
    if any(flag is not None and type(flag) is not bool for flag in (cost.eos, cost.at_cap)):
        raise ValueError("CT1_E2_EOS_TYPE")
    if cost.output_tokens is not None and cost.eos is not None and cost.at_cap is not None:
        if cost.at_cap != (cost.output_tokens == generation["max_new_tokens"] and not cost.eos):
            raise ValueError("CT1_E2_EOS_CAP_MISMATCH")
    return cost


def _replay_slot(expected, row, jobs, contract):
    if row is None:
        return Stage(expected, "NOT_ATTEMPTED", "NOT_ATTEMPTED")
    fields(row, {"identity", "attempt_id", "acquisition", "intent", "consumed",
                 "raw_text", "raw_sha256", "error", "cost"})
    # Compare canonical bytes so booleans/floats cannot masquerade as integer ordinals.
    if json_bytes(row["identity"]) != json_bytes(asdict(expected)):
        raise ValueError("CT1_E2_SLOT_IDENTITY_MISMATCH")
    acquisition, intent, consumed = row["acquisition"], row["intent"], row["consumed"]
    if (type(row["attempt_id"]) is not str or row["attempt_id"] not in jobs
            or acquisition not in ACQUIRE[:2] or type(intent) is not bool or type(consumed) is not bool
            or (consumed and not intent)):
        raise ValueError("CT1_E2_CALL_STATUS_OR_ATTEMPT")
    if jobs[row["attempt_id"]].phase == "qualification":
        raise ValueError("CT1_E2_QUALIFICATION_IS_NOT_DEVELOPMENT")
    raw = row["raw_text"]
    cost = None if row["cost"] is None else _cost(row["cost"], contract["generation"])
    if cost is not None and not consumed:
        raise ValueError("CT1_E2_COST_WITHOUT_CALL")
    base = {"attempt_id": row["attempt_id"], "intent": intent, "consumed": consumed, "cost": cost}
    if acquisition == "TECHNICAL_ERROR":
        if raw is not None or row["raw_sha256"] is not None or type(row["error"]) is not str or not row["error"].strip():
            raise ValueError("CT1_E2_TECHNICAL_ERROR_FIELDS")
        return Stage(expected, acquisition, acquisition, error=row["error"], **base)
    if not consumed or type(raw) is not str or row["error"] is not None:
        raise ValueError("CT1_E2_RETURNED_FIELDS")
    if cost is not None and cost.output_tokens == 0:
        raise ValueError("CT1_E2_RETURNED_OUTPUT_TOKEN_COUNT")
    payload = checked(raw.encode("utf-8"), row["raw_sha256"])
    base["raw_sha256"] = row["raw_sha256"]
    if expected.arm != "F":
        parsed = parse_classification(raw)
        level = parsed.value.safety_level if parsed.success else None
        return Stage(expected, acquisition, parsed.status, level=level, wrapped=parsed.format_wrapper_detected,
                     error=next(iter(parsed.errors), None), **base)
    parsed = parse_facts(payload)
    facts = evaluate_facts(payload, contract["registry"]) if parsed.facts is not None else None
    return Stage(expected, acquisition, parsed.status, facts=facts, error=parsed.error, **base)


def _merge_label(anchor: Outcome, proposals, aux_ok):
    if anchor.status != "SUCCESS":
        return Outcome(anchor.status, None, "ANCHOR_UNAVAILABLE", anchor.anchor_raw_sha256)
    if not aux_ok:
        return Outcome(anchor.status, anchor.level, "AUX_FAILURE", anchor.anchor_raw_sha256)
    level = min((anchor.level, *proposals))
    return Outcome(anchor.status, level, "UPGRADE" if level != anchor.level else "KEEP_A",
                   anchor.anchor_raw_sha256)


def _derive(a: Stage, d: Stage, f: Stage):
    # Only replay can supply Stages here. All three were checked against exact plan slots.
    anchor = Outcome(a.status, a.level, "EXACT_A", a.raw_sha256)
    hits = f.facts.hits if f.facts else ()
    p = _merge_label(anchor, hits, f.status == "SUCCESS")
    r01 = _merge_label(anchor, tuple(level for level in hits if level == LEVELS[0]), f.status == "SUCCESS")
    af = _merge_label(anchor, (d.level,) if d.level is not None else (), d.status == "SUCCESS")
    q = QOperatorRecord(a.identity.case_id, ("HIT" if hits else "BLOCKED_SPEC") if f.facts else f.status,
                        min(hits, default=None), f.facts)
    return Case(a.identity.case_id, a, d, f, p, r01, af, q)


def lock_panel(plan_raw, ledger_raw, *, plan_sha256, ledger_sha256, source_commit, root=ROOT):
    """CPU replay of already durable bytes, under independently supplied locks."""
    if (type(plan_raw) is not bytes or type(ledger_raw) is not bytes
            or len(plan_raw) > MAX_PLAN_BYTES or len(ledger_raw) > MAX_LEDGER_BYTES):
        raise ValueError("CT1_E2_REPLAY_BYTE_LIMIT")
    contract = load_contract(root)
    plan = strict_json(checked(plan_raw, plan_sha256).decode("utf-8"))
    slots = _plan_slots(plan, plan_sha256, contract)
    if plan["source_commit"] != source_commit:
        raise ValueError("CT1_E2_SOURCE_MISMATCH")
    ledger = strict_json(checked(ledger_raw, ledger_sha256).decode("utf-8"))
    fields(ledger, {"plan_sha256", "jobs", "records"})
    if ledger["plan_sha256"] != plan_sha256 or type(ledger["records"]) is not list:
        raise ValueError("CT1_E2_LEDGER_PLAN_BINDING")
    jobs = _jobs(ledger["jobs"])
    records = {}
    for row in ledger["records"]:
        if type(row) is not dict or type(row.get("identity")) is not dict:
            raise ValueError("CT1_E2_SLOT_IDENTITY_REQUIRED")
        ordinal = row["identity"].get("ordinal")
        if type(ordinal) is not int or not 1 <= ordinal <= len(slots) or ordinal in records:
            raise ValueError("CT1_E2_DUPLICATE_OR_EXTRA_SLOT")
        records[ordinal] = row
    grouped = {}
    for slot in slots:
        grouped.setdefault(slot.case_id, {})[slot.arm] = _replay_slot(
            slot, records.get(slot.ordinal), jobs, contract)
    _attempt_costs(jobs.values(), (stage for case in grouped.values() for stage in case.values()))
    cases = tuple(_derive(case["A"], case["D"], case["F"]) for case in grouped.values())
    return LockedPanel(plan_sha256, ledger_sha256, cases, tuple(jobs.values()))


def read_panel(plan_path, ledger_path, **locks):
    """Read the offline journal without accepting images, annotations or GT."""
    return lock_panel(read_regular(plan_path, MAX_PLAN_BYTES),
                      read_regular(ledger_path, MAX_LEDGER_BYTES), **locks)


def cost_summary(panel: LockedPanel):
    """Account for planned slots separately from real call intents and costs."""
    n = len(panel.cases)
    by_arm = {}
    all_stages = []
    for arm in ARMS:
        stages = [getattr(case, arm.lower()) for case in panel.cases]
        all_stages.extend(stages)
        consumed = [s for s in stages if s.consumed]
        totals = {}
        for field in ("text_tokens", "visual_tokens", "output_tokens", "generate_ms"):
            measured = sorted(getattr(s.cost, field) for s in consumed
                              if s.cost is not None and getattr(s.cost, field) is not None)
            totals[field] = {"sum": sum(measured) if measured else None,
                             "measured_calls": len(measured), "unmeasured_calls": len(consumed) - len(measured),
                             "p50": median(measured) if measured else None,
                             "p95": measured[(95 * len(measured) + 99) // 100 - 1] if measured else None,
                             "max": measured[-1] if measured else None}
        by_arm[arm] = {"planned": n, "intents": sum(s.intent for s in stages),
                       "accounted": sum(s.acquisition != "NOT_ATTEMPTED" for s in stages),
                       "consumed": len(consumed), "measurements": totals,
                       "at_cap": sum(s.cost is not None and s.cost.at_cap is True for s in consumed),
                       "natural_eos": sum(s.cost is not None and s.cost.eos is True for s in consumed)}
    attempts = _attempt_costs(panel.jobs, all_stages)
    complete = (n == DEVELOPMENT_N and all(arm["accounted"] == n for arm in by_arm.values())
                and any(arm["consumed"] for arm in by_arm.values())
                and all(item["unmeasured_calls"] == 0 for item in attempts))
    return {
        "coverage": COVERAGE, "planned_slots": n * len(ARMS),
        "standalone_slots": {"A": n, "D": n, "Q": n, "P": 2*n, "R01": 2*n, "AF": 2*n},
        "jobs": [asdict(job) for job in panel.jobs], "job_wall_ms": sum(job.wall_ms for job in panel.jobs),
        "attempt_costs": attempts, "panel_cost_status": "WITHIN_CAP" if complete else "UNVERIFIED",
        "arms": by_arm,
    }
