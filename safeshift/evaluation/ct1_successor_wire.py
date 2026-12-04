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
WIRE_V4_PARSER = "ct1-successor-facts-v4-wire"
WIRE_V4_VERSION = 4
WIRE_V4_REQUIRED_KEYS = {"v", "o", "d", "a"}
WIRE_V4_OPTIONAL_KEYS = {"u", "k"}
WIRE_V5_PARSER = "ct1-successor-facts-v5-wire"
WIRE_V5_VERSION = 5
WIRE_V5_REQUIRED_KEYS = {"v", "d", "o", "a"}
WIRE_V5_OPTIONAL_KEYS = {"u", "k"}
WIRE_V5_DOMAIN_KEYS = {"status", "selected", "cues", "relevance"}
WIRE_V5_CUE_KEYS = {"domain", "entity", "region", "visibility", "cue"}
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


def _register_v4_inline_entity(entity_map, first_use_order, ref, prefix):
    if type(ref) is not list or len(ref) != 2:
        raise ValueError(prefix + "_REF")
    eid = _strict_int_id(ref[0], prefix + "_ID")
    ekind = _strict_str(ref[1], prefix + "_KIND")
    if eid in entity_map:
        if entity_map[eid] != ekind:
            raise ValueError("WIRE_V4_CONFLICTING_ENTITY_KIND")
    else:
        entity_map[eid] = ekind
        first_use_order.append(eid)
    return eid


def decode_facts_wire_v4(raw):
    """Strictly decode wire-v4 UTF-8 JSON bytes into a canonical v2 dict.

    Wire v4 carries explicit inline [id, kind] entity pairs at every observation
    subject, non-null target, and domain cue, eliminating a separate required
    forward entity table without inferring undeclared entities or kinds.
    Optional representation-only keys:
      - "u": unused [id, kind] pairs strictly disjoint from inline references.
      - "k": exact permutation of all declared entity IDs (used union u) when
        original canonical entity order differs from deterministic first-use
        order followed by u order.
    Missing optional metadata means no unused entities and deterministic
    first-use order, never an inferred entity or kind. Caller must run the
    unchanged canonical v2 schema and cross-reference validator afterwards.
    """
    if type(raw) is not bytes or len(raw) > MAX_FACTS_BYTES:
        raise ValueError("FACTS_BYTE_LIMIT")
    wire = strict_json(raw.decode("utf-8"))
    if type(wire) is not dict:
        raise ValueError("WIRE_V4_ROOT_TYPE")
    keys = set(wire)
    if not (WIRE_V4_REQUIRED_KEYS <= keys <= (WIRE_V4_REQUIRED_KEYS | WIRE_V4_OPTIONAL_KEYS)):
        raise ValueError("WIRE_V4_ROOT_KEYS")
    if type(wire["v"]) is not int or wire["v"] != WIRE_V4_VERSION:
        raise ValueError("WIRE_V4_VERSION")

    entity_map = {}
    first_use_order = []

    raw_obs = wire["o"]
    if type(raw_obs) is not list or len(raw_obs) > 12:
        raise ValueError("WIRE_V4_OBSERVATIONS")
    observations = []
    for item in raw_obs:
        if type(item) is not list or len(item) != 10:
            raise ValueError("WIRE_V4_OBSERVATION_ARITY")
        sid = _register_v4_inline_entity(entity_map, first_use_order, item[2], "WIRE_V4_SUBJECT")
        tref = item[7]
        if tref is None:
            tid = None
        else:
            tid = _register_v4_inline_entity(entity_map, first_use_order, tref, "WIRE_V4_TARGET")
        detail = item[8]
        if detail is not None and type(detail) is not str:
            raise ValueError("WIRE_V4_RELATION_DETAIL_TYPE")
        observations.append({
            "id": _strict_int_id(item[0], "WIRE_V4_OBS_ID"),
            "predicate": _strict_str(item[1], "WIRE_V4_PREDICATE"),
            "subject": sid,
            "part": _strict_str(item[3], "WIRE_V4_PART"),
            "visibility": _strict_str(item[4], "WIRE_V4_VISIBILITY"),
            "region": _strict_str(item[5], "WIRE_V4_REGION"),
            "state": _strict_str(item[6], "WIRE_V4_STATE"),
            "target": tid,
            "relation_detail": detail,
            "cue": _strict_str(item[9], "WIRE_V4_CUE"),
        })

    raw_domain = wire["d"]
    if type(raw_domain) is not list or len(raw_domain) != 4:
        raise ValueError("WIRE_V4_DOMAIN_ARITY")
    d_status = _strict_str(raw_domain[0], "WIRE_V4_DOMAIN_STATUS")
    d_selected = raw_domain[1]
    if d_selected is not None and type(d_selected) is not str:
        raise ValueError("WIRE_V4_DOMAIN_SELECTED")
    raw_cues = raw_domain[2]
    if type(raw_cues) is not list or len(raw_cues) > 5:
        raise ValueError("WIRE_V4_DOMAIN_CUES")
    cues = []
    for item in raw_cues:
        if type(item) is not list or len(item) != 5:
            raise ValueError("WIRE_V4_DOMAIN_CUE_ARITY")
        eid = _register_v4_inline_entity(entity_map, first_use_order, item[1], "WIRE_V4_CUE_ENTITY")
        cues.append({
            "domain": _strict_str(item[0], "WIRE_V4_CUE_DOMAIN"),
            "entity": eid,
            "region": _strict_str(item[2], "WIRE_V4_CUE_REGION"),
            "visibility": _strict_str(item[3], "WIRE_V4_CUE_VISIBILITY"),
            "cue": _strict_str(item[4], "WIRE_V4_CUE_TEXT"),
        })
    d_relevance = _strict_str(raw_domain[3], "WIRE_V4_DOMAIN_RELEVANCE")

    used_ids = set(entity_map)
    unused_order = []
    if "u" in wire:
        raw_unused = wire["u"]
        if type(raw_unused) is not list or len(raw_unused) > 12:
            raise ValueError("WIRE_V4_UNUSED_ENTITIES")
        unused_seen = set()
        for item in raw_unused:
            if type(item) is not list or len(item) != 2:
                raise ValueError("WIRE_V4_UNUSED_ENTITY_ARITY")
            uid = _strict_int_id(item[0], "WIRE_V4_UNUSED_ENTITY_ID")
            ukind = _strict_str(item[1], "WIRE_V4_UNUSED_ENTITY_KIND")
            if uid in used_ids:
                raise ValueError("WIRE_V4_OVERLAPPING_UNREFERENCED_ENTITY")
            if uid in unused_seen:
                raise ValueError("WIRE_V4_DUPLICATE_UNREFERENCED_ENTITY")
            unused_seen.add(uid)
            entity_map[uid] = ukind
            unused_order.append(uid)

    if len(entity_map) > 12:
        raise ValueError("WIRE_V4_ENTITY_COUNT")

    default_order = first_use_order + unused_order
    if "k" in wire:
        raw_order = wire["k"]
        if type(raw_order) is not list or len(raw_order) > 12:
            raise ValueError("WIRE_V4_ORDER_TYPE")
        final_order = [_strict_int_id(item, "WIRE_V4_ORDER_ID") for item in raw_order]
        if len(set(final_order)) != len(final_order):
            raise ValueError("WIRE_V4_ORDER_DUPLICATE")
        if set(final_order) != set(entity_map):
            raise ValueError("WIRE_V4_ORDER_MISMATCH")
    else:
        final_order = default_order

    entities = [{"id": eid, "kind": entity_map[eid]} for eid in final_order]

    raw_assessment = wire["a"]
    if type(raw_assessment) is not list or len(raw_assessment) != 3:
        raise ValueError("WIRE_V4_ASSESSMENT_ARITY")
    assessment = {
        "unassessed_people": _strict_bool(raw_assessment[0], "WIRE_V4_ASSESSMENT_BOOL"),
        "unassessed_scene": _strict_bool(raw_assessment[1], "WIRE_V4_ASSESSMENT_BOOL"),
        "overflow": _strict_bool(raw_assessment[2], "WIRE_V4_ASSESSMENT_BOOL"),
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


def encode_facts_wire_v4(canonical):
    """Deterministically encode a canonical v2 dict into lossless wire-v4 dict.

    Emits optional "u" only when unreferenced entities exist and optional "k"
    only when canonical entities order differs from deterministic first-use
    order followed by unused-entity order.
    """
    if type(canonical) is not dict or canonical.get("schema_version") != 2:
        raise ValueError("CANONICAL_V2_REQUIRED")
    emap = {}
    orig_order = []
    for e in canonical["entities"]:
        eid = _strict_int_id(e["id"], "CANONICAL_ENTITY_ID")
        ekind = _strict_str(e["kind"], "CANONICAL_ENTITY_KIND")
        if eid in emap:
            raise ValueError("DUPLICATE_ENTITY_ID")
        emap[eid] = ekind
        orig_order.append(eid)

    first_use_order = []
    used_set = set()

    def use_id(eid):
        _strict_int_id(eid, "CANONICAL_ENTITY_REF_ID")
        if eid not in emap:
            raise ValueError("UNDECLARED_ENTITY_IN_CANONICAL")
        if eid not in used_set:
            used_set.add(eid)
            first_use_order.append(eid)
        return [eid, emap[eid]]

    obs_wire = []
    for o in canonical["observations"]:
        sref = use_id(o["subject"])
        tref = None if o["target"] is None else use_id(o["target"])
        obs_wire.append([
            o["id"],
            o["predicate"],
            sref,
            o["part"],
            o["visibility"],
            o["region"],
            o["state"],
            tref,
            o["relation_detail"],
            o["cue"],
        ])

    d = canonical["domain"]
    cues_wire = [
        [c["domain"], use_id(c["entity"]), c["region"], c["visibility"], c["cue"]]
        for c in d["cues"]
    ]
    a = canonical["assessment"]

    unused = [[eid, emap[eid]] for eid in orig_order if eid not in used_set]
    default_order = first_use_order + [item[0] for item in unused]

    wire = {
        "v": WIRE_V4_VERSION,
        "o": obs_wire,
        "d": [d["status"], d["selected"], cues_wire, d["relevance"]],
        "a": [a["unassessed_people"], a["unassessed_scene"], a["overflow"]],
    }
    if unused:
        wire["u"] = unused
    if orig_order != default_order:
        wire["k"] = orig_order
    return wire


def _register_v5_inline_entity(entity_map, first_use_order, ref, prefix):
    if type(ref) is not list or len(ref) != 2:
        raise ValueError(prefix + "_REF")
    eid = _strict_int_id(ref[0], prefix + "_ID")
    ekind = _strict_str(ref[1], prefix + "_KIND")
    if eid in entity_map:
        if entity_map[eid] != ekind:
            raise ValueError("WIRE_V5_CONFLICTING_ENTITY_KIND")
    else:
        entity_map[eid] = ekind
        first_use_order.append(eid)
    return eid


def decode_facts_wire_v5(raw):
    """Strictly decode wire-v5 UTF-8 JSON bytes into a canonical v2 dict.

    Wire v5 uses named canonical JSON objects for domain ("d") and each domain
    cue with explicit inline "entity": [id, kind], while keeping compact
    10-item observation tuples ("o") with explicit inline [id, kind] subjects
    and non-null targets. Deterministic first-use entity traversal is always
    d.cues -> o (subject, target) -> u regardless of raw JSON object key order.
    Optional representation-only keys:
      - "u": unused [id, kind] pairs strictly disjoint from inline references.
      - "k": exact permutation of all declared entity IDs (used union u) when
        original canonical entity order differs from deterministic d.cues->o->u
        first-use order.
    Missing optional metadata means no unused entities and deterministic
    first-use order, never an inferred entity, kind, or domain. Caller must run
    the unchanged canonical v2 schema and cross-reference validator afterwards.
    """
    if type(raw) is not bytes or len(raw) > MAX_FACTS_BYTES:
        raise ValueError("FACTS_BYTE_LIMIT")
    wire = strict_json(raw.decode("utf-8"))
    if type(wire) is not dict:
        raise ValueError("WIRE_V5_ROOT_TYPE")
    keys = set(wire)
    if not (WIRE_V5_REQUIRED_KEYS <= keys <= (WIRE_V5_REQUIRED_KEYS | WIRE_V5_OPTIONAL_KEYS)):
        raise ValueError("WIRE_V5_ROOT_KEYS")
    if type(wire["v"]) is not int or wire["v"] != WIRE_V5_VERSION:
        raise ValueError("WIRE_V5_VERSION")

    entity_map = {}
    first_use_order = []

    raw_domain = wire["d"]
    if type(raw_domain) is not dict or set(raw_domain) != WIRE_V5_DOMAIN_KEYS:
        raise ValueError("WIRE_V5_DOMAIN_OBJECT")
    d_status = _strict_str(raw_domain["status"], "WIRE_V5_DOMAIN_STATUS")
    d_selected = raw_domain["selected"]
    if d_selected is not None and type(d_selected) is not str:
        raise ValueError("WIRE_V5_DOMAIN_SELECTED")
    raw_cues = raw_domain["cues"]
    if type(raw_cues) is not list or len(raw_cues) > 5:
        raise ValueError("WIRE_V5_DOMAIN_CUES")
    cues = []
    for item in raw_cues:
        if type(item) is not dict or set(item) != WIRE_V5_CUE_KEYS:
            raise ValueError("WIRE_V5_DOMAIN_CUE_OBJECT")
        eid = _register_v5_inline_entity(entity_map, first_use_order, item["entity"], "WIRE_V5_CUE_ENTITY")
        cues.append({
            "domain": _strict_str(item["domain"], "WIRE_V5_CUE_DOMAIN"),
            "entity": eid,
            "region": _strict_str(item["region"], "WIRE_V5_CUE_REGION"),
            "visibility": _strict_str(item["visibility"], "WIRE_V5_CUE_VISIBILITY"),
            "cue": _strict_str(item["cue"], "WIRE_V5_CUE_TEXT"),
        })
    d_relevance = _strict_str(raw_domain["relevance"], "WIRE_V5_DOMAIN_RELEVANCE")

    raw_obs = wire["o"]
    if type(raw_obs) is not list or len(raw_obs) > 12:
        raise ValueError("WIRE_V5_OBSERVATIONS")
    observations = []
    for item in raw_obs:
        if type(item) is not list or len(item) != 10:
            raise ValueError("WIRE_V5_OBSERVATION_ARITY")
        sid = _register_v5_inline_entity(entity_map, first_use_order, item[2], "WIRE_V5_SUBJECT")
        tref = item[7]
        if tref is None:
            tid = None
        else:
            tid = _register_v5_inline_entity(entity_map, first_use_order, tref, "WIRE_V5_TARGET")
        detail = item[8]
        if detail is not None and type(detail) is not str:
            raise ValueError("WIRE_V5_RELATION_DETAIL_TYPE")
        observations.append({
            "id": _strict_int_id(item[0], "WIRE_V5_OBS_ID"),
            "predicate": _strict_str(item[1], "WIRE_V5_PREDICATE"),
            "subject": sid,
            "part": _strict_str(item[3], "WIRE_V5_PART"),
            "visibility": _strict_str(item[4], "WIRE_V5_VISIBILITY"),
            "region": _strict_str(item[5], "WIRE_V5_REGION"),
            "state": _strict_str(item[6], "WIRE_V5_STATE"),
            "target": tid,
            "relation_detail": detail,
            "cue": _strict_str(item[9], "WIRE_V5_CUE"),
        })

    used_ids = set(entity_map)
    unused_order = []
    if "u" in wire:
        raw_unused = wire["u"]
        if type(raw_unused) is not list or len(raw_unused) > 12:
            raise ValueError("WIRE_V5_UNUSED_ENTITIES")
        unused_seen = set()
        for item in raw_unused:
            if type(item) is not list or len(item) != 2:
                raise ValueError("WIRE_V5_UNUSED_ENTITY_ARITY")
            uid = _strict_int_id(item[0], "WIRE_V5_UNUSED_ENTITY_ID")
            ukind = _strict_str(item[1], "WIRE_V5_UNUSED_ENTITY_KIND")
            if uid in used_ids:
                raise ValueError("WIRE_V5_OVERLAPPING_UNREFERENCED_ENTITY")
            if uid in unused_seen:
                raise ValueError("WIRE_V5_DUPLICATE_UNREFERENCED_ENTITY")
            unused_seen.add(uid)
            entity_map[uid] = ukind
            unused_order.append(uid)

    if len(entity_map) > 12:
        raise ValueError("WIRE_V5_ENTITY_COUNT")

    default_order = first_use_order + unused_order
    if "k" in wire:
        raw_order = wire["k"]
        if type(raw_order) is not list or len(raw_order) > 12:
            raise ValueError("WIRE_V5_ORDER_TYPE")
        final_order = [_strict_int_id(item, "WIRE_V5_ORDER_ID") for item in raw_order]
        if len(set(final_order)) != len(final_order):
            raise ValueError("WIRE_V5_ORDER_DUPLICATE")
        if set(final_order) != set(entity_map):
            raise ValueError("WIRE_V5_ORDER_MISMATCH")
    else:
        final_order = default_order

    entities = [{"id": eid, "kind": entity_map[eid]} for eid in final_order]

    raw_assessment = wire["a"]
    if type(raw_assessment) is not list or len(raw_assessment) != 3:
        raise ValueError("WIRE_V5_ASSESSMENT_ARITY")
    assessment = {
        "unassessed_people": _strict_bool(raw_assessment[0], "WIRE_V5_ASSESSMENT_BOOL"),
        "unassessed_scene": _strict_bool(raw_assessment[1], "WIRE_V5_ASSESSMENT_BOOL"),
        "overflow": _strict_bool(raw_assessment[2], "WIRE_V5_ASSESSMENT_BOOL"),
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


def encode_facts_wire_v5(canonical):
    """Deterministically encode a valid canonical v2 dict into lossless wire-v5 dict.

    Encoder domain is valid canonical v2 dicts (not an admission validator).
    Emits "d" before "o", optional "u" only when unreferenced entities exist,
    and optional "k" only when canonical entity order differs from deterministic
    d.cues -> o -> u first-use order.
    """
    if type(canonical) is not dict or canonical.get("schema_version") != 2:
        raise ValueError("CANONICAL_V2_REQUIRED")
    emap = {}
    orig_order = []
    for e in canonical["entities"]:
        eid = _strict_int_id(e["id"], "CANONICAL_ENTITY_ID")
        ekind = _strict_str(e["kind"], "CANONICAL_ENTITY_KIND")
        if eid in emap:
            raise ValueError("DUPLICATE_ENTITY_ID")
        emap[eid] = ekind
        orig_order.append(eid)

    first_use_order = []
    used_set = set()

    def use_id(eid):
        _strict_int_id(eid, "CANONICAL_ENTITY_REF_ID")
        if eid not in emap:
            raise ValueError("UNDECLARED_ENTITY_IN_CANONICAL")
        if eid not in used_set:
            used_set.add(eid)
            first_use_order.append(eid)
        return [eid, emap[eid]]

    d = canonical["domain"]
    d_wire = {
        "status": d["status"],
        "selected": d["selected"],
        "cues": [
            {
                "domain": c["domain"],
                "entity": use_id(c["entity"]),
                "region": c["region"],
                "visibility": c["visibility"],
                "cue": c["cue"],
            }
            for c in d["cues"]
        ],
        "relevance": d["relevance"],
    }

    obs_wire = []
    for o in canonical["observations"]:
        sref = use_id(o["subject"])
        tref = None if o["target"] is None else use_id(o["target"])
        obs_wire.append([
            o["id"],
            o["predicate"],
            sref,
            o["part"],
            o["visibility"],
            o["region"],
            o["state"],
            tref,
            o["relation_detail"],
            o["cue"],
        ])

    a = canonical["assessment"]
    unused = [[eid, emap[eid]] for eid in orig_order if eid not in used_set]
    default_order = first_use_order + [item[0] for item in unused]

    wire = {
        "v": WIRE_V5_VERSION,
        "d": d_wire,
        "o": obs_wire,
        "a": [a["unassessed_people"], a["unassessed_scene"], a["overflow"]],
    }
    if unused:
        wire["u"] = unused
    if orig_order != default_order:
        wire["k"] = orig_order
    return wire
