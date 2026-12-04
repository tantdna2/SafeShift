"""Strict deterministic lossless wire-v3 codec for CT1 successor facts.

Maps compact positional JSON wire encoding v3 ({"v":3,"e":...,"o":...,"d":...,"a":...})
bijectively to canonical schema_version=2 payloads without silent defaults,
aliases, missing-field repair, or coverage reduction.
"""

import json

from safeshift.fulltrain.qwen_semantics import strict_json

WIRE_V3_PARSER = "ct1-successor-facts-v3-wire"
WIRE_V3_VERSION = 3
WIRE_V3_ROOT_KEYS = {"v", "e", "o", "d", "a"}
MAX_FACTS_BYTES = 8192


def _strict_int_id(value, code):
    if type(value) is not int or not 1 <= value <= 12:
        raise ValueError(code)
    return value


def _strict_str(value, code):
    if type(value) is not str:
        raise ValueError(code)
    return value


def _strict_bool(value, code):
    if type(value) is not bool:
        raise ValueError(code)
    return value


def decode_facts_wire_v3(raw):
    """Strictly decode wire-v3 UTF-8 JSON bytes into a canonical v2 dict.

    Validates raw UTF-8 byte bound, strict JSON (no duplicate keys / NaN / extra
    text), exact root keys, exact wire version, strict tuple arities, and strict
    scalar types (rejecting bool-as-int and int-as-bool). Caller must then run
    the unchanged canonical v2 schema and cross-reference validator.
    """
    if type(raw) is not bytes or len(raw) > MAX_FACTS_BYTES:
        raise ValueError("FACTS_BYTE_LIMIT")
    wire = strict_json(raw.decode("utf-8"))
    if type(wire) is not dict:
        raise ValueError("WIRE_V3_ROOT_TYPE")
    if set(wire) != WIRE_V3_ROOT_KEYS:
        raise ValueError("WIRE_V3_ROOT_KEYS")
    if type(wire["v"]) is not int or wire["v"] != WIRE_V3_VERSION:
        raise ValueError("WIRE_V3_VERSION")

    raw_entities = wire["e"]
    if type(raw_entities) is not list or len(raw_entities) > 12:
        raise ValueError("WIRE_V3_ENTITIES")
    entities = []
    for item in raw_entities:
        if type(item) is not list or len(item) != 2:
            raise ValueError("WIRE_V3_ENTITY_ARITY")
        entities.append({
            "id": _strict_int_id(item[0], "WIRE_V3_ENTITY_ID"),
            "kind": _strict_str(item[1], "WIRE_V3_ENTITY_KIND"),
        })

    raw_obs = wire["o"]
    if type(raw_obs) is not list or len(raw_obs) > 12:
        raise ValueError("WIRE_V3_OBSERVATIONS")
    observations = []
    for item in raw_obs:
        if type(item) is not list or len(item) != 10:
            raise ValueError("WIRE_V3_OBSERVATION_ARITY")
        target = item[7]
        if target is not None:
            _strict_int_id(target, "WIRE_V3_TARGET_TYPE_OR_RANGE")
        detail = item[8]
        if detail is not None and type(detail) is not str:
            raise ValueError("WIRE_V3_RELATION_DETAIL_TYPE")
        observations.append({
            "id": _strict_int_id(item[0], "WIRE_V3_OBS_ID"),
            "predicate": _strict_str(item[1], "WIRE_V3_PREDICATE"),
            "subject": _strict_int_id(item[2], "WIRE_V3_SUBJECT"),
            "part": _strict_str(item[3], "WIRE_V3_PART"),
            "visibility": _strict_str(item[4], "WIRE_V3_VISIBILITY"),
            "region": _strict_str(item[5], "WIRE_V3_REGION"),
            "state": _strict_str(item[6], "WIRE_V3_STATE"),
            "target": target,
            "relation_detail": detail,
            "cue": _strict_str(item[9], "WIRE_V3_CUE"),
        })

    raw_domain = wire["d"]
    if type(raw_domain) is not list or len(raw_domain) != 4:
        raise ValueError("WIRE_V3_DOMAIN_ARITY")
    d_status = _strict_str(raw_domain[0], "WIRE_V3_DOMAIN_STATUS")
    d_selected = raw_domain[1]
    if d_selected is not None and type(d_selected) is not str:
        raise ValueError("WIRE_V3_DOMAIN_SELECTED")
    raw_cues = raw_domain[2]
    if type(raw_cues) is not list or len(raw_cues) > 5:
        raise ValueError("WIRE_V3_DOMAIN_CUES")
    cues = []
    for item in raw_cues:
        if type(item) is not list or len(item) != 5:
            raise ValueError("WIRE_V3_DOMAIN_CUE_ARITY")
        cues.append({
            "domain": _strict_str(item[0], "WIRE_V3_CUE_DOMAIN"),
            "entity": _strict_int_id(item[1], "WIRE_V3_CUE_ENTITY"),
            "region": _strict_str(item[2], "WIRE_V3_CUE_REGION"),
            "visibility": _strict_str(item[3], "WIRE_V3_CUE_VISIBILITY"),
            "cue": _strict_str(item[4], "WIRE_V3_CUE_TEXT"),
        })
    d_relevance = _strict_str(raw_domain[3], "WIRE_V3_DOMAIN_RELEVANCE")

    raw_assessment = wire["a"]
    if type(raw_assessment) is not list or len(raw_assessment) != 3:
        raise ValueError("WIRE_V3_ASSESSMENT_ARITY")
    assessment = {
        "unassessed_people": _strict_bool(raw_assessment[0], "WIRE_V3_ASSESSMENT_BOOL"),
        "unassessed_scene": _strict_bool(raw_assessment[1], "WIRE_V3_ASSESSMENT_BOOL"),
        "overflow": _strict_bool(raw_assessment[2], "WIRE_V3_ASSESSMENT_BOOL"),
    }

    canonical = {
        "schema_version": 2,
        "entities": entities,
        "observations": observations,
        "domain": {
            "status": d_status,
            "selected": d_selected,
            "cues": cues,
            "relevance": d_relevance,
        },
        "assessment": assessment,
    }
    compact_canonical = json.dumps(canonical, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(compact_canonical) > MAX_FACTS_BYTES:
        raise ValueError("FACTS_CANONICAL_BYTE_LIMIT")
    return canonical


def encode_facts_wire_v3(canonical):
    """Deterministically encode a canonical v2 dict into wire-v3 dict."""
    if type(canonical) is not dict or canonical.get("schema_version") != 2:
        raise ValueError("CANONICAL_V2_REQUIRED")
    d = canonical["domain"]
    a = canonical["assessment"]
    return {
        "v": WIRE_V3_VERSION,
        "e": [[e["id"], e["kind"]] for e in canonical["entities"]],
        "o": [
            [
                o["id"],
                o["predicate"],
                o["subject"],
                o["part"],
                o["visibility"],
                o["region"],
                o["state"],
                o["target"],
                o["relation_detail"],
                o["cue"],
            ]
            for o in canonical["observations"]
        ],
        "d": [
            d["status"],
            d["selected"],
            [[c["domain"], c["entity"], c["region"], c["visibility"], c["cue"]] for c in d["cues"]],
            d["relevance"],
        ],
        "a": [
            a["unassessed_people"],
            a["unassessed_scene"],
            a["overflow"],
        ],
    }
