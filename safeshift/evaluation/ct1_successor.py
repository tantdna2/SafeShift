"""Strict F v2 acceptance, registry joins and immutable A/D/F CPU replay.

Computational acceptance does not certify pixel truth or authorize acquisition.
"""

from dataclasses import asdict, dataclass
import json
import re
import unicodedata

from safeshift.data.saved_reports import checked, json_bytes, sha256
from safeshift.evaluation import ct1_e2 as v1
from safeshift.evaluation.ct1_successor_contract import (
    ARMS, DEVELOPMENT_N, FACTS_PARSER, ROOT, WIRE_V3_PARSER, WIRE_V4_PARSER, WIRE_V5_PARSER, checked_contract,
)
from safeshift.fulltrain.qwen_semantics import fields, parse_classification, strict_json


def _schema(value, spec):
    """The finite JSON Schema vocabulary in the sealed schema, using stdlib."""
    supported = {'$schema', '$id', '$comment', 'title', 'description', 'type', 'const', 'enum',
                 'required', 'additionalProperties', 'properties', 'minItems', 'maxItems',
                 'uniqueItems', 'items', 'minLength', 'maxLength', 'pattern', 'minimum',
                 'maximum', 'allOf', 'anyOf', 'if', 'then', 'else'}
    if set(spec) - supported:
        raise ValueError('SCHEMA_UNSUPPORTED_KEYWORD')
    if 'anyOf' in spec:
        for branch in spec['anyOf']:
            try:
                _schema(value, branch)
                break
            except ValueError:
                pass
        else:
            raise ValueError('SCHEMA_ANYOF')
    if "const" in spec and (type(value) is not type(spec["const"]) or value != spec["const"]):
        raise ValueError("SCHEMA_CONST")
    if "enum" in spec and not any(type(value) is type(x) and value == x for x in spec["enum"]):
        raise ValueError("SCHEMA_ENUM")
    types = {"object": dict, "array": list, "integer": int, "string": str, "boolean": bool, "null": type(None)}
    kind = spec.get("type")
    if kind and not any(type(value) is types[k] for k in ([kind] if type(kind) is str else kind)):
        raise ValueError("SCHEMA_TYPE")
    if type(value) is dict:
        if not set(spec.get("required", ())) <= value.keys():
            raise ValueError("SCHEMA_REQUIRED")
        if spec.get("additionalProperties") is False and not value.keys() <= spec.get("properties", {}).keys():
            raise ValueError("SCHEMA_EXTRA")
        for key, val in value.items():
            if key in spec.get("properties", {}):
                _schema(val, spec["properties"][key])
    if type(value) is list:
        if not spec.get("minItems", 0) <= len(value) <= spec.get("maxItems", 10**9):
            raise ValueError("SCHEMA_COUNT")
        if spec.get("uniqueItems") and len({json_bytes(x) for x in value}) != len(value):
            raise ValueError("SCHEMA_DUPLICATE")
        for item in value:
            _schema(item, spec.get("items", {}))
    if type(value) is str:
        value.encode("utf-8")  # Escaped lone surrogates are invalid, including cues.
        if not spec.get("minLength", 0) <= len(value) <= spec.get("maxLength", 10**9):
            raise ValueError("SCHEMA_LENGTH")
        if "pattern" in spec and re.search(spec["pattern"], value) is None:
            raise ValueError("SCHEMA_PATTERN")
    if type(value) is int and not spec.get("minimum", -10**20) <= value <= spec.get("maximum", 10**20):
        raise ValueError("SCHEMA_RANGE")
    for sub in spec.get("allOf", ()):
        _schema(value, sub)
    if "if" in spec:
        try:
            _schema(value, spec["if"])
            matches = True
        except ValueError:
            matches = False
        _schema(value, spec.get("then" if matches else "else", {}))


@dataclass(frozen=True)
class FactsParse:
    status: str
    facts: bytes | None = None
    error: str | None = None


@dataclass(frozen=True)
class Trace:
    rule_id: str
    status: str
    reason: str
    level: str | None = None
    observation_ids: tuple[int, ...] = ()
    column: str | None = None


@dataclass(frozen=True)
class Evaluation:
    status: str
    raw_sha256: str
    policy_sha256: str
    schema_sha256: str
    domain_status: str
    selected_domain: str | None
    cue_ids: tuple[int, ...]
    trace: tuple[Trace, ...]
    facts: bytes | None
    error: str | None = None

    @property
    def hits(self):
        return tuple(t.level for t in self.trace if t.status == "HIT")


def _parse(raw, contract):
    try:
        if type(raw) is not bytes or len(raw) > 8192:
            raise ValueError("FACTS_BYTE_LIMIT")
        if contract.facts_parser == WIRE_V5_PARSER:
            from safeshift.evaluation.ct1_successor_wire import decode_facts_wire_v5
            p = decode_facts_wire_v5(raw)
        elif contract.facts_parser == WIRE_V4_PARSER:
            from safeshift.evaluation.ct1_successor_wire import decode_facts_wire_v4
            p = decode_facts_wire_v4(raw)
        elif contract.facts_parser == WIRE_V3_PARSER:
            from safeshift.evaluation.ct1_successor_wire import decode_facts_wire_v3
            p = decode_facts_wire_v3(raw)
        else:
            p = strict_json(raw.decode("utf-8"))
        _schema(p, json.loads(contract.schema))
        entities = {e["id"]: e["kind"] for e in p["entities"]}
        if len(entities) != len(p["entities"]):
            raise ValueError("DUPLICATE_ENTITY_ID")
        reg = json.loads(contract.registry)
        ids, tuples = set(), set()
        for o in p["observations"]:
            key = json_bytes({k: v for k, v in o.items() if k != "id"})
            if o["id"] in ids or key in tuples:
                raise ValueError("DUPLICATE_OBSERVATION")
            ids.add(o["id"]); tuples.add(key)
            pc = reg["predicate_contracts"][o["predicate"]]
            if entities.get(o["subject"]) != pc["kind"]:
                raise ValueError("SUBJECT_KIND_OR_REFERENCE")
            if o['target'] is not None and (type(o['target']) is not int or not 1 <= o['target'] <= 12):
                raise ValueError('TARGET_TYPE_OR_RANGE')
            if o["target"] is not None and entities.get(o["target"]) != pc["target_kind"]:
                raise ValueError("TARGET_KIND_OR_REFERENCE")
            if not o["cue"].strip():
                raise ValueError("BLANK_OBSERVATION_CUE")
        d = p["domain"]
        if any(entities.get(c["entity"]) != "scene" for c in d["cues"]):
            raise ValueError("DOMAIN_CUE_ENTITY_KIND")
        if d["status"] == "conflict" and len({c["domain"] for c in d["cues"]}) < 2:
            raise ValueError("CONFLICT_DISTINCT_INDUSTRIES")
        return FactsParse("SUCCESS", json_bytes(p))
    except (ValueError, TypeError, KeyError, UnicodeError, RecursionError) as error:
        return FactsParse("INVALID", error=str(error))


def parse_facts(raw, *, version=1):
    return _parse(raw, checked_contract(version=version))


def _normalize(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    return " ".join("".join(c if c.isalnum() else " " for c in text).split())


def _accepted_domain(d, reg):
    if d["status"] != "known" or not d["relevance"].strip():
        return None
    names = reg["domain_acceptance"]["normalized_bare_names"]
    if _normalize(d["relevance"]) in names or any(_normalize(c["cue"]) in names for c in d["cues"]):
        return None
    return d["selected"] if any(c["domain"] == d["selected"] and c["visibility"] == "clear" and c["cue"].strip() for c in d["cues"]) else None


def _key(o):
    return o["subject"], o["part"], o["predicate"], o["target"]


def _evaluate(raw, contract):
    if type(raw) is not bytes:
        raise ValueError('FACTS_BYTES_REQUIRED')
    parsed = _parse(raw, contract)
    runtime = contract.runtime()
    base = dict(raw_sha256=sha256(raw), policy_sha256=runtime["policy_sha256"], schema_sha256=runtime["facts_schema_sha256"])
    if parsed.status != "SUCCESS":
        return Evaluation("INVALID", **base, domain_status="UNAVAILABLE", selected_domain=None,
                          cue_ids=(), trace=(), facts=None, error=parsed.error)
    p = json.loads(parsed.facts); reg = json.loads(contract.registry)
    domain = _accepted_domain(p["domain"], reg)
    groups = {}
    for o in p["observations"]:
        groups.setdefault(_key(o), []).append(o)
    conflicted = {k for k, rows in groups.items() if len({o["state"] for o in rows}) > 1 or len({o["region"] for o in rows}) > 1}
    oil = {o["subject"] for o in p["observations"] if o["predicate"] == "liquid_is_oil" and o["state"] == "present"}
    water = {o["subject"] for o in p["observations"] if o["predicate"] == "liquid_is_water" and o["state"] == "present"}
    usable = [o for o in p["observations"] if _key(o) not in conflicted and o["subject"] not in oil & water
              and o["state"] != "unknown" and o["visibility"] == "clear"]
    kinds = {e["id"]: e["kind"] for e in p["entities"]}
    trace = []
    for rule in reg["rules"]:
        if rule["integrated_status"] != "PLANNED_NOT_IMPLEMENTED":
            trace.append(Trace(rule["id"], "BLOCKED_SCOPED_CELL", rule.get("blocked_reason") or "GENERIC_SCOPE_UNRESOLVED")); continue
        universal = rule["domain_mode"] == "universal"
        column = "general" if universal else domain
        if column is None:
            trace.append(Trace(rule["id"], "UNRESOLVED", "DOMAIN_NOT_ACCEPTED")); continue
        level = rule["levels"][reg["columns"].index(column)]
        if level is None:
            trace.append(Trace(rule["id"], "UNRESOLVED", "UNLISTED_CELL", column=column)); continue
        premises = rule["premises"] + rule["column_premises"].get(column, [])
        states = [({}, (), None)]
        for premise in premises:
            following = []
            for bindings, witnesses, region in states:
                for o in usable:
                    if (o["predicate"] != premise["predicate"] or o["state"] != premise["state"]
                            or o["part"] not in premise["parts"] or kinds[o["subject"]] != premise["kind"]
                            or o["relation_detail"] not in premise["allowed_relation_details"]):
                        continue
                    bound = dict(bindings); valid = True
                    for var, value in ((premise["subject_var"], o["subject"]), (premise["target_var"], o["target"])):
                        if var is not None:
                            if var in bound and bound[var] != value:valid = False
                            bound[var] = value
                    if rule["same_region_required"] and region is not None and region != o["region"]:
                        valid = False
                    if valid:following.append((bound, witnesses+(o["id"],), o["region"]))
            states = following
        if states:
            # One trace per rule/binding/cell. Keep independent witnesses in evidence.
            unique = {}
            for bound, witnesses, _ in states:
                key = tuple(sorted(bound.items()))
                unique.setdefault(key, set()).update(witnesses)
            for witnesses in unique.values():
                trace.append(Trace(rule['id'], 'HIT', 'CLEAR_BOUND_PREMISES', level, tuple(sorted(witnesses)), column))
        else:
            trace.append(Trace(rule["id"], "UNRESOLVED", "OBSERVATION_CONFLICT_OR_MISSING_PREMISE" if conflicted or oil & water else "NO_CLEAR_BOUND_PREMISES", column=column))
    return Evaluation("SUCCESS", **base, domain_status="ACCEPTED" if domain else "DOMAIN_NOT_ACCEPTED",
                      selected_domain=domain, cue_ids=tuple(range(1, len(p["domain"]["cues"])+1)),
                      trace=tuple(trace), facts=parsed.facts)


def evaluate_facts(raw, contract=None, *, version=1):
    return _evaluate(raw, checked_contract(contract, version=version))


@dataclass(frozen=True)
class LockedSuccessorPanel:
    projection: v1.LockedPanel
    evidence: tuple[tuple[str, Evaluation | None], ...]
    implementation_sha256: str

    def seal(self):
        evidence = []
        for case_id, ev in self.evidence:
            item = asdict(ev) if ev is not None else None
            if item is not None and item["facts"] is not None:
                item["facts"] = item["facts"].decode("utf-8")
            evidence.append((case_id, item))
        return sha256(json_bytes({"projection": self.projection.seal(), "evidence": evidence,
                                  "implementation_sha256": self.implementation_sha256}))


def _plan_slots(plan, plan_sha, contract):
    runtime = contract.runtime()
    fields(plan, {"source_commit", "runtime_sha256", "model_id", "revision", "series_id", "generation", "cases"})
    if (type(plan["source_commit"]) is not str or not v1.OID.fullmatch(plan["source_commit"])
            or not v1.is_sha256(plan["runtime_sha256"]) or plan["generation"] != runtime["generation"]
            or (plan["model_id"], plan["revision"]) != (runtime["model_id"], runtime["revision"])
            or type(plan["cases"]) is not list or len(plan["cases"]) != DEVELOPMENT_N):
        raise ValueError("SUCCESSOR_EXACT_80_PLAN")
    v1.validate_identifier(plan["series_id"], "series_id")
    seen, images, slots = set(), set(), []
    for row in plan["cases"]:
        fields(row, {"case_id", "image_sha256", "order"})
        if (type(row["case_id"]) is not str or not v1.CASE_ID.fullmatch(row["case_id"]) or row["case_id"] in seen
                or not v1.is_sha256(row["image_sha256"]) or row["image_sha256"] in images
                or type(row["order"]) is not list or len(row["order"]) != 3
                or any(type(a) is not str for a in row["order"]) or set(row["order"]) != set(ARMS)):
            raise ValueError("SUCCESSOR_CASE_IDENTITY")
        seen.add(row["case_id"]); images.add(row["image_sha256"])
        for arm in row["order"]:
            slots.append(v1.SlotIdentity(row["case_id"], arm, len(slots)+1, row["image_sha256"], plan_sha,
                plan["source_commit"], plan["runtime_sha256"], plan["series_id"], runtime["model_id"], runtime["revision"],
                runtime["prompt_sha256"][arm], contract.facts_parser if arm == "F" else runtime["classification_parser"],
                runtime["facts_schema_sha256"], runtime["policy_sha256"]))
    return tuple(slots)


def _replay_slot(expected, row, jobs, contract):
    if row is None:return v1.Stage(expected, "NOT_ATTEMPTED", "NOT_ATTEMPTED"), None
    fields(row, {"identity", "attempt_id", "acquisition", "intent", "consumed", "raw_text", "raw_sha256", "error", "cost"})
    if json_bytes(row["identity"]) != json_bytes(asdict(expected)):
        raise ValueError("SUCCESSOR_SLOT_IDENTITY")
    if (type(row["attempt_id"]) is not str or row["attempt_id"] not in jobs or jobs[row["attempt_id"]].phase == "qualification"
            or row["acquisition"] not in ("RETURNED", "TECHNICAL_ERROR") or type(row["intent"]) is not bool
            or type(row["consumed"]) is not bool or row["consumed"] and not row["intent"]):
        raise ValueError("SUCCESSOR_ATTEMPT_OR_STATUS")
    cost = None if row["cost"] is None else v1._cost(row["cost"], contract.runtime()["generation"])
    if cost is not None and not row["consumed"]:raise ValueError("SUCCESSOR_COST_WITHOUT_CALL")
    base = dict(attempt_id=row["attempt_id"], intent=row["intent"], consumed=row["consumed"], cost=cost)
    if row["acquisition"] == "TECHNICAL_ERROR":
        if row["raw_text"] is not None or row["raw_sha256"] is not None or type(row["error"]) is not str or not row["error"].strip():
            raise ValueError("SUCCESSOR_ERROR_FIELDS")
        return v1.Stage(expected, "TECHNICAL_ERROR", "TECHNICAL_ERROR", error=row["error"], **base), None
    if not row["consumed"] or type(row["raw_text"]) is not str or row["error"] is not None or cost is not None and cost.output_tokens == 0:
        raise ValueError("SUCCESSOR_RETURNED_FIELDS")
    raw = checked(row["raw_text"].encode("utf-8"), row["raw_sha256"]); base["raw_sha256"] = row["raw_sha256"]
    if expected.arm == "F":
        result = _evaluate(raw, contract)
        return v1.Stage(expected, "RETURNED", result.status, error=result.error, **base), result
    parsed = parse_classification(row["raw_text"])
    return v1.Stage(expected, "RETURNED", parsed.status, level=parsed.value.safety_level if parsed.success else None,
                    wrapped=parsed.format_wrapper_detected, error=next(iter(parsed.errors), None), **base), None


def lock_panel(plan_raw, ledger_raw, *, plan_sha256, ledger_sha256, source_commit, root=ROOT):
    if root != ROOT:raise ValueError("SUCCESSOR_ROOT_OVERRIDE_FORBIDDEN")
    if type(plan_raw) is not bytes or type(ledger_raw) is not bytes or len(plan_raw)>65536 or len(ledger_raw)>16*2**20:
        raise ValueError("SUCCESSOR_REPLAY_BYTES")
    plan = strict_json(checked(plan_raw, plan_sha256).decode("utf-8"))
    version = plan.pop('successor_contract_version', 1)
    contract = checked_contract(version=version)
    if version in (2, 3, 4, 5) and plan['runtime_sha256']!=sha256(json_bytes(contract.runtime())):
        raise ValueError('SUCCESSOR_FORMAT_RUNTIME_HASH')
    slots = _plan_slots(plan, plan_sha256, contract)
    if plan["source_commit"] != source_commit:raise ValueError("SUCCESSOR_SOURCE_LOCK")
    ledger = strict_json(checked(ledger_raw, ledger_sha256).decode("utf-8"))
    fields(ledger, {"plan_sha256", "jobs", "records"})
    if ledger["plan_sha256"] != plan_sha256 or type(ledger["records"]) is not list:raise ValueError("SUCCESSOR_LEDGER_BINDING")
    jobs = v1._jobs(ledger["jobs"]); rows = {}; previous = 0
    for row in ledger["records"]:
        if type(row) is not dict or type(row.get("identity")) is not dict:raise ValueError("SUCCESSOR_RECORD_TYPE")
        ordinal = row["identity"].get("ordinal")
        if type(ordinal) is not int or not previous < ordinal <= 240:raise ValueError("SUCCESSOR_RECORD_ORDER_OR_DUPLICATE")
        rows[ordinal] = row; previous = ordinal
    grouped, evidence = {}, []
    for slot in slots:
        stage, evaluation = _replay_slot(slot, rows.get(slot.ordinal), jobs, contract)
        grouped.setdefault(slot.case_id, {})[slot.arm] = stage
        if slot.arm == "F":evidence.append((slot.case_id, evaluation))
    v1._attempt_costs(jobs.values(), (stage for case in grouped.values() for stage in case.values()))
    cases = []
    for case_id, ev in evidence:
        a, d, f = (grouped[case_id][arm] for arm in ARMS)
        hits = ev.hits if ev and ev.status == "SUCCESS" else ()
        anchor = v1.Outcome(a.status, a.level, "EXACT_A", a.raw_sha256)
        # _merge_label is count/arm independent exact-anchor arithmetic, unchanged.
        p = v1._merge_label(anchor, hits, f.status == "SUCCESS")
        r01 = v1._merge_label(anchor, [h for h in hits if h == "Level01"], f.status == "SUCCESS")
        af = v1._merge_label(anchor, [d.level] if d.level else [], d.status == "SUCCESS")
        q = v1.QOperatorRecord(case_id, ("HIT" if hits else "BLOCKED_SPEC") if f.status == "SUCCESS" else f.status, min(hits, default=None), None)
        cases.append(v1.Case(case_id, a, d, f, p, r01, af, q))
    return LockedSuccessorPanel(v1.LockedPanel(plan_sha256, ledger_sha256, tuple(cases), tuple(jobs.values())), tuple(evidence), contract.implementation_sha256)
