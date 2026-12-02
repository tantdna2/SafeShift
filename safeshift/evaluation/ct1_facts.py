"""Frozen CT1 E2 facts contract and deterministic, pixel-facts-only rules."""

from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache

from safeshift.data.saved_reports import checked, sha256
from safeshift.evaluation.ct1_contract import REGIONS
from safeshift.evaluation.ct1_pilot import MODEL_ID, REVISION
from safeshift.fulltrain.qwen_semantics import fields, strict_json

REGISTRY_PATH = "configs/ct1_e2/c1_rules.v1.json"
REGISTRY_SHA = "9003da221455ec35df111d58845e4133370a48dba4d8b3df136709f04d548485"
FACTS_PARSER = "ct1-e2-facts-v1"
INDUSTRIES = ("oil_chemical", "coal_conveyor", "tunnel", "power", "metallurgy")
VISIBILITY = ("clear", "partial", "unverifiable")
STATES = ("present", "absent", "unknown")
MAX_FACTS_BYTES = 8192
MAX_WITNESSES = 12
MAX_DOMAINS = 5
ASSESSMENT = ("unassessed_people", "unassessed_scene", "overflow")
KIND_PART = {
    "open_flame": ("fire", "scene"),
    "smoke": ("smoke", "scene"),
    "person_collapsed": ("person", "body"),
    "phone_use": ("person", "body"),
    "smoking_action": ("person", "body"),
    "hard_hat_worn": ("person", "head"),
    "gloves_worn": ("person", "hands"),
    "mask_worn": ("person", "face"),
    **dict.fromkeys(("liquid_is_oil", "liquid_is_water", "liquid_leaking", "liquid_pooled"),
                    ("liquid", "liquid")),
    "vehicle_non_motorized": ("vehicle", "vehicle"),
    "vehicle_in_fast_lane": ("vehicle", "lane"),
    "vehicle_in_motor_lane": ("vehicle", "lane"),
    **dict.fromkeys(("wood_present", "metal_present", "object_is_loose", "object_is_foreign",
                     "object_is_small", "plastic_bag", "bottle", "bottle_is_plastic", "foam", "paper"),
                    ("object", "object")),
    "cabinet_door_open": ("cabinet", "door"),
}
# Trace candidates only. These cues cannot authorize a hit.
BLOCKED_CUES = {
    "MOBILE_PHONE_USE": ("phone_use",), "SMOKING": ("smoking_action",),
    "NO_HARD_HAT": ("hard_hat_worn",), "NO_GLOVES": ("gloves_worn",),
    "NO_MASK": ("mask_worn",), "REQUIRED_PPE_MISSING": ("hard_hat_worn", "gloves_worn", "mask_worn"),
    "NON_MOTORIZED_IN_FAST_LANE": ("vehicle_non_motorized", "vehicle_in_fast_lane", "vehicle_in_motor_lane"),
    "WOOD": ("wood_present",), "METAL": ("metal_present",),
    "FOREIGN_OBJECT": ("object_is_foreign",), "SMALL_FOREIGN_OBJECT": ("object_is_small",),
    "PLASTIC_BAG": ("plastic_bag",), "BOTTLE": ("bottle", "bottle_is_plastic"),
    "FOAM": ("foam",), "PAPER": ("paper",),
}
PPE = frozenset(BLOCKED_CUES["REQUIRED_PPE_MISSING"])


@dataclass(frozen=True)
class Witness:
    subject: int
    kind: str
    part: str
    predicate: str
    region: str
    visibility: str
    state: str

    @property
    def key(self):
        return self.subject, self.predicate


@dataclass(frozen=True)
class DomainObservation:
    domain: str
    region: str
    cue: str
    visibility: str


@dataclass(frozen=True)
class Facts:
    witnesses: tuple[Witness, ...]
    domain_observations: tuple[DomainObservation, ...]
    unassessed_people: bool
    unassessed_scene: bool
    overflow: bool


@dataclass(frozen=True)
class FactsParse:
    status: str
    facts: Facts | None = None
    error: str | None = None


@dataclass(frozen=True)
class Premise:
    kind: str
    part: str
    predicates: tuple[str, ...]


@dataclass(frozen=True)
class Rule:
    id: str
    levels: tuple[str | None, ...]
    state: str
    premise: Premise | None
    blocked_by: str | None
    examples: tuple[str, ...]


@dataclass(frozen=True)
class RuleTrace:
    status: str
    reason: str
    rule_id: str | None = None
    witness_keys: tuple[tuple[int, str], ...] = ()
    columns: tuple[str, ...] = ()
    level: str | None = None


@dataclass(frozen=True)
class Evaluation:
    raw_sha256: str
    policy_sha256: str
    facts: Facts
    trace: tuple[RuleTrace, ...]

    @property
    def hits(self):
        return tuple(item.level for item in self.trace if item.status == "HIT")


def _enum(value, choices):
    if type(value) is not str or value not in choices:
        raise ValueError("CT1_FACTS_ENUM")


def _witness(row):
    fields(row, set(Witness.__dataclass_fields__))
    if type(row["subject"]) is not int or not 1 <= row["subject"] <= MAX_WITNESSES:
        raise ValueError("CT1_FACTS_SUBJECT")
    _enum(row["predicate"], KIND_PART)
    if (row["kind"], row["part"]) != KIND_PART[row["predicate"]]:
        raise ValueError("CT1_FACTS_KIND_PART")
    _enum(row["region"], REGIONS)
    _enum(row["visibility"], VISIBILITY)
    _enum(row["state"], STATES)
    if row["state"] != "unknown" and (row["region"] == "unknown" or row["visibility"] != "clear"):
        raise ValueError("CT1_FACTS_DECISIVE_WITNESS_REQUIRES_VISIBLE_REGION")
    return Witness(**row)


def _domain(row):
    fields(row, set(DomainObservation.__dataclass_fields__))
    _enum(row["domain"], INDUSTRIES)
    _enum(row["region"], REGIONS[:-1])
    _enum(row["visibility"], VISIBILITY)
    cue = row["cue"]
    if type(cue) is not str or not (1 <= len(cue) <= 80) or not cue.strip():
        raise ValueError("CT1_FACTS_DOMAIN_CUE")
    cue.encode("utf-8")  # Reject escaped lone surrogates.
    return DomainObservation(**row)


def parse_facts(raw: bytes | str) -> FactsParse:
    """Unwrapped exact UTF-8 JSON. An unknown witness is a successful parse."""
    try:
        if type(raw) is str:
            raw = raw.encode("utf-8")
        if type(raw) is not bytes or len(raw) > MAX_FACTS_BYTES:
            raise ValueError("CT1_FACTS_BYTE_LIMIT")
        obj = strict_json(raw.decode("utf-8"))
        fields(obj, {"schema_version", "witnesses", "domain_observations", "assessment"})
        if type(obj["schema_version"]) is not int or obj["schema_version"] != 1:
            raise ValueError("CT1_FACTS_SCHEMA_VERSION")
        witnesses, domains, assessment = obj["witnesses"], obj["domain_observations"], obj["assessment"]
        if type(witnesses) is not list or len(witnesses) > MAX_WITNESSES:
            raise ValueError("CT1_FACTS_WITNESS_LIMIT")
        if type(domains) is not list or len(domains) > MAX_DOMAINS:
            raise ValueError("CT1_FACTS_DOMAIN_LIMIT")
        fields(assessment, set(ASSESSMENT))
        if any(type(assessment[k]) is not bool for k in ASSESSMENT):
            raise ValueError("CT1_FACTS_ASSESSMENT_BOOLEAN")
        witnesses = tuple(_witness(row) for row in witnesses)
        domains = tuple(_domain(row) for row in domains)
        if len({w.key for w in witnesses}) != len(witnesses) or len(set(domains)) != len(domains):
            raise ValueError("CT1_FACTS_DUPLICATE_OBSERVATION")
        if len({(w.subject, w.kind) for w in witnesses}) != len({w.subject for w in witnesses}):
            raise ValueError("CT1_FACTS_SUBJECT_KIND_CONFLICT")
        return FactsParse("SUCCESS", Facts(witnesses, domains, **assessment))
    except (ValueError, TypeError, RecursionError) as exc:
        return FactsParse("INVALID", error=str(exc))


@lru_cache(maxsize=1)
def _rules(raw: bytes) -> tuple[Rule, ...]:
    # Do not accept an independently supplied hash or any unsigned registry override.
    obj = strict_json(checked(raw, REGISTRY_SHA))
    source = obj["source"]
    if (source["model_id"], source["model_revision"]) != (MODEL_ID, REVISION):
        raise ValueError("CT1_REGISTRY_MODEL")
    contract = obj["premise_contract"]
    if (obj["columns"] != ["general", *INDUSTRIES] or obj["domain_predicate_ids"] or
            obj["level04"]["q_level04_enabled"] or
            (contract["binding"], contract["required_state"], contract["required_visibility"]) !=
            ("same_subject_kind_part", "present", "clear")):
        raise ValueError("CT1_REGISTRY_CONTRACT")
    definitions = contract["premises"]
    rules = []
    for row in obj["rules"]:
        premise = None
        if "premise" in row:
            p = definitions[row["premise"]]
            binding = p["kind"], p["part"]
            if any(KIND_PART[key] != binding for key in p["predicates"]):
                raise ValueError("CT1_REGISTRY_PREMISE_BINDING")
            premise = Premise(*binding, tuple(p["predicates"]))
        rules.append(Rule(row["id"], tuple(row["levels"]), row["state"], premise,
                          row.get("blocked_by", row.get("unresolved_policy")),
                          tuple(row.get("parenthesized_example_columns", ()))))
    return tuple(rules)


def validate_registry(raw: bytes) -> None:
    """Verify frozen source identity and that all seven bindings fit the F parser."""
    _rules(raw)


def _lookup_columns(rule: Rule, domains: frozenset[str]):
    """Pure table lookup of candidate levels. No caller domain enters the executor."""
    if type(domains) is not frozenset or not domains <= frozenset(INDUSTRIES):
        raise ValueError("CT1_INDUSTRY_SET_REQUIRED")
    if not domains:
        return "DOMAIN_UNRESOLVED", None
    if domains.intersection(rule.examples):
        return "BLOCKED_POLICY", None
    levels = {rule.levels[1 + INDUSTRIES.index(domain)] for domain in domains}
    if None in levels:
        return "UNLISTED", None
    if rule.state == "blocked":
        return "BLOCKED_POLICY", None
    if len(levels) != 1:
        return "DOMAIN_CONFLICT", None
    return "TABLE_LEVEL", levels.pop()


def _matches(facts: Facts, premise: Premise):
    groups = defaultdict(dict)
    for w in facts.witnesses:
        if (w.kind, w.part) == (premise.kind, premise.part) and w.predicate in premise.predicates:
            groups[w.subject][w.predicate] = w
    for subject, group in sorted(groups.items()):
        witnesses = tuple(group[key] for key in premise.predicates if key in group)
        complete = len(witnesses) == len(premise.predicates)
        yield subject, tuple(w.key for w in witnesses), complete and all(
            w.state == "present" and w.visibility == "clear" for w in witnesses)


def _observations(facts: Facts):
    regions = defaultdict(set)
    liquid_types = defaultdict(set)
    trace = []
    for w in sorted(facts.witnesses, key=lambda w: w.key):
        if w.state == "unknown":
            trace.append(RuleTrace("UNKNOWN_OBSERVED", "WITNESS_UNKNOWN", witness_keys=(w.key,)))
        else:
            regions[w.subject, w.part].add(w.region)
        if w.kind == "liquid" and w.state == "present" and w.predicate in ("liquid_is_oil", "liquid_is_water"):
            liquid_types[w.subject].add(w.predicate)
    for (subject, part), claimed in sorted(regions.items()):
        if len(claimed) > 1:
            keys = tuple(sorted(w.key for w in facts.witnesses
                                if w.subject == subject and w.part == part and w.state != "unknown"))
            trace.append(RuleTrace("REGION_DISAGREEMENT", "COARSE_REGIONS_DIFFER", witness_keys=keys))
    conflicts = {subject for subject, types in liquid_types.items() if len(types) > 1}
    for subject in sorted(conflicts):
        keys = tuple((subject, pred) for pred in sorted(liquid_types[subject]))
        trace.append(RuleTrace("CONFLICT_LIQUID_TYPE", "SAME_SUBJECT_OIL_AND_WATER", witness_keys=keys))
    return trace, conflicts


def evaluate_facts(raw: bytes, registry: bytes) -> Evaluation:
    """Revalidate facts at the integration boundary; only the locked registry can fire."""
    rules = _rules(registry)
    parsed = parse_facts(raw)
    if type(raw) is not bytes or parsed.facts is None:
        raise ValueError(parsed.error or "CT1_FACTS_BYTES_REQUIRED")
    facts = parsed.facts
    trace, conflicts = _observations(facts)
    for rule in rules:
        if rule.premise is None:
            keys = tuple(sorted(w.key for w in facts.witnesses
                                if w.predicate in BLOCKED_CUES[rule.id]
                                and w.state != ("present" if w.predicate in PPE else "absent")))
            if keys:
                trace.append(RuleTrace("BLOCKED_POLICY", rule.blocked_by, rule.id, keys))
            continue
        for subject, keys, complete in _matches(facts, rule.premise):
            if rule.premise.kind == "liquid" and subject in conflicts:
                trace.append(RuleTrace("UNRESOLVED", "CONFLICT_LIQUID_TYPE", rule.id, keys))
            elif not complete:
                trace.append(RuleTrace("UNRESOLVED", "PREMISE_NOT_ESTABLISHED", rule.id, keys))
            elif rule.blocked_by:
                trace.append(RuleTrace("BLOCKED_POLICY", rule.blocked_by, rule.id, keys))
            elif rule.state == "conditional":
                trace.append(RuleTrace("UNRESOLVED", "DOMAIN_UNRESOLVED", rule.id, keys))
            else:
                trace.append(RuleTrace("HIT", "UNIVERSAL_C1", rule.id, keys,
                                       ("general", *INDUSTRIES), rule.levels[0]))
    return Evaluation(sha256(raw), REGISTRY_SHA, facts, tuple(trace))
