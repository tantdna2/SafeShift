"""Synthetic CPU tests for CT1 lossless inline wire-v4 encoding, contract4, and route V7.

No real images, GT, model weights, GPU, or provider mutations.
"""

from copy import deepcopy
from dataclasses import asdict
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from safeshift.data.saved_reports import json_bytes, sha256, strict_json
from safeshift.data.schema import SampleRecord
from safeshift.evaluation import ct1_successor as successor
from safeshift.evaluation import ct1_successor_scoring as scoring
from safeshift.evaluation.ct1_successor_contract import (
    FACTS_PARSER, ROOT, WIRE_V3_PARSER, WIRE_V4_PARSER, checked_contract,
)
from safeshift.evaluation.ct1_successor_wire import (
    decode_facts_wire_v4, encode_facts_wire_v4, encode_facts_wire_v3,
)
from safeshift.fulltrain import ct1_development_live as live
from safeshift.fulltrain import ct1_qualification_uncapped as q
from safeshift.fulltrain.ct1_native import Backend
from safeshift.fulltrain.ct1_successor_native import _compose_instance
from safeshift.fulltrain.ct1_successor_run import admit, initialize, reconstruct
from tests.test_ct1_qualification_release import synthetic_authority
from tests.test_ct1_qualification_uncapped import fixture as uncapped_fixture

RUBRIC = json.loads((ROOT / "configs/ct1_e2/successor_rubric_fixtures.v2.json").read_bytes())
WIRE_V4_EXAMPLES = json.loads((ROOT / "configs/ct1_e2/successor_wire_v4_examples.v1.json").read_bytes())["examples"]

EXACT_V15_OLD_RAW = (
    b'{"v":3,"e":[[1,"scene"]],"o":[[1,"structure_member",2,"object","clear",'
    b'"upper_center","present",null,null,"Steel beam"]],"d":["unknown",null,[],'
    b'"No industry context visible."],"a":[true,true,false]}'
)
EXPLICIT_V15_INLINE_ANALOGUE = (
    b'{"v":4,"o":[[1,"structure_member",[2,"object"],"object","clear",'
    b'"upper_center","present",null,null,"Steel beam"]],"d":["unknown",null,[],'
    b'"No industry context visible."],"a":[true,true,false]}'
)


def wire_bytes(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


class WireV4ExactLosslessCodecAndSemantics(unittest.TestCase):
    def test_all_137_rubric_fixtures_exact_json_roundtrip_and_evaluator_parity(self):
        c1 = checked_contract(version=1)
        c4 = checked_contract(version=4)
        reachable = set()
        unused_cases = 0
        for case in RUBRIC["cases"]:
            canonical = case["facts"]
            c_raw = wire_bytes(canonical)
            w4_obj = encode_facts_wire_v4(canonical)
            w4_raw = wire_bytes(w4_obj)
            w3_raw = wire_bytes(encode_facts_wire_v3(canonical))
            if "u" in w4_obj:
                unused_cases += 1
            with self.subTest(case=case["id"]):
                # Exact JSON-value equivalence including original entities array order & unused entities!
                decoded = decode_facts_wire_v4(w4_raw)
                self.assertEqual(decoded, canonical)
                self.assertEqual([e["id"] for e in decoded["entities"]], [e["id"] for e in canonical["entities"]])
                p1 = successor.parse_facts(c_raw, version=1)
                p4 = successor.parse_facts(w4_raw, version=4)
                self.assertEqual(p1.status, "SUCCESS")
                self.assertEqual(p4.status, "SUCCESS", p4.error)
                self.assertEqual(p4.facts, p1.facts)
                # Strict version isolation: new wire rejected on old contracts; old wires rejected on new contract.
                self.assertEqual(successor.parse_facts(w4_raw, version=1).status, "INVALID")
                self.assertEqual(successor.parse_facts(w4_raw, version=2).status, "INVALID")
                self.assertEqual(successor.parse_facts(w4_raw, version=3).status, "INVALID")
                self.assertEqual(successor.parse_facts(c_raw, version=4).status, "INVALID")
                self.assertEqual(successor.parse_facts(w3_raw, version=4).status, "INVALID")
                e1 = successor.evaluate_facts(c_raw, c1, version=1)
                e4 = successor.evaluate_facts(w4_raw, c4, version=4)
                self.assertEqual(e4.status, e1.status)
                self.assertEqual(e4.domain_status, e1.domain_status)
                self.assertEqual(e4.selected_domain, e1.selected_domain)
                self.assertEqual(e4.cue_ids, e1.cue_ids)
                self.assertEqual(e4.trace, e1.trace)
                self.assertEqual(e4.hits, e1.hits)
                self.assertEqual(e4.facts, e1.facts)
                reachable |= {t.rule_id for t in e4.trace if t.status == "HIT"}
        self.assertEqual(len(reachable), 19)
        self.assertEqual(unused_cases, 7)

    def test_unsorted_entities_unused_all_11_kinds_and_shared_multi_entity_relations(self):
        # 1. Explicit unsorted entity list with shared subjects/targets across people, devices, vehicles, lanes, objects, surfaces, domain cues
        unsorted = {
            "schema_version": 2,
            "entities": [
                {"id": 12, "kind": "surface"},
                {"id": 9, "kind": "lane"},
                {"id": 3, "kind": "person"},
                {"id": 7, "kind": "device"},
                {"id": 1, "kind": "scene"},
                {"id": 5, "kind": "object"},
                {"id": 11, "kind": "vehicle"},
                {"id": 2, "kind": "person"},
                {"id": 6, "kind": "cabinet"},  # unused entity interleaved in the middle
            ],
            "observations": [
                {"id": 1, "predicate": "hard_hat_worn", "subject": 3, "part": "head", "visibility": "clear", "region": "center", "state": "absent", "target": None, "relation_detail": None, "cue": "Person 3 bare head"},
                {"id": 2, "predicate": "phone_identified", "subject": 7, "part": "object", "visibility": "clear", "region": "center", "state": "present", "target": None, "relation_detail": None, "cue": "Device 7 screen"},
                {"id": 3, "predicate": "phone_interaction", "subject": 3, "part": "hand", "visibility": "clear", "region": "center", "state": "present", "target": 7, "relation_detail": "finger_touching_screen", "cue": "Person 3 touches device 7"},
                {"id": 4, "predicate": "hard_hat_worn", "subject": 2, "part": "head", "visibility": "clear", "region": "middle_right", "state": "present", "target": None, "relation_detail": None, "cue": "Person 2 helmet"},
                {"id": 5, "predicate": "bicycle_identified", "subject": 11, "part": "vehicle", "visibility": "clear", "region": "lower_left", "state": "present", "target": None, "relation_detail": None, "cue": "Bicycle frame"},
                {"id": 6, "predicate": "fast_lane_signed", "subject": 9, "part": "lane", "visibility": "clear", "region": "lower_left", "state": "present", "target": None, "relation_detail": None, "cue": "Fast lane sign"},
                {"id": 7, "predicate": "vehicle_in_lane", "subject": 11, "part": "vehicle", "visibility": "clear", "region": "lower_left", "state": "present", "target": 9, "relation_detail": None, "cue": "Bicycle in fast lane"},
                {"id": 8, "predicate": "plastic_bag", "subject": 5, "part": "object", "visibility": "clear", "region": "lower_center", "state": "present", "target": None, "relation_detail": None, "cue": "Plastic bag"},
                {"id": 9, "predicate": "foreign_placement", "subject": 5, "part": "object", "visibility": "clear", "region": "lower_center", "state": "present", "target": 12, "relation_detail": "discarded_on_walking_or_traffic_floor", "cue": "Bag on floor"},
            ],
            "domain": {
                "status": "known",
                "selected": "tunnel",
                "cues": [
                    {"domain": "tunnel", "entity": 1, "region": "upper_center", "visibility": "clear", "cue": "Arched concrete tunnel lining"},
                ],
                "relevance": "Visible arched roadway lining indicates tunnel context.",
            },
            "assessment": {"unassessed_people": False, "unassessed_scene": False, "overflow": False},
        }
        w4 = encode_facts_wire_v4(unsorted)
        self.assertEqual(w4["u"], [[6, "cabinet"]])
        self.assertEqual(w4["k"], [12, 9, 3, 7, 1, 5, 11, 2, 6])
        raw4 = wire_bytes(w4)
        self.assertEqual(decode_facts_wire_v4(raw4), unsorted)
        p1 = successor.parse_facts(wire_bytes(unsorted), version=1)
        p4 = successor.parse_facts(raw4, version=4)
        self.assertEqual(p4.status, "SUCCESS", p4.error)
        self.assertEqual(p4.facts, p1.facts)
        e1 = successor.evaluate_facts(wire_bytes(unsorted), version=1)
        e4 = successor.evaluate_facts(raw4, version=4)
        self.assertEqual((e4.status, e4.domain_status, e4.selected_domain, e4.trace, e4.hits),
                         (e1.status, e1.domain_status, e1.selected_domain, e1.trace, e1.hits))

        # 2. Unused entity of EVERY legal kind round-trips individually and in reverse order
        all_kinds = ["scene", "person", "fire", "smoke", "liquid", "device", "object", "vehicle", "lane", "cabinet", "surface"]
        for idx, kind in enumerate(all_kinds, 1):
            pkt = {
                "schema_version": 2,
                "entities": [{"id": idx, "kind": kind}],
                "observations": [],
                "domain": {"status": "unknown", "selected": None, "cues": [], "relevance": "No industry context visible."},
                "assessment": {"unassessed_people": True, "unassessed_scene": True, "overflow": False},
            }
            w = encode_facts_wire_v4(pkt)
            self.assertEqual(w["u"], [[idx, kind]])
            self.assertNotIn("k", w)  # default_order == [idx] == orig_order, so k omitted!
            self.assertEqual(decode_facts_wire_v4(wire_bytes(w)), pkt)
            self.assertEqual(successor.parse_facts(wire_bytes(w), version=4).facts,
                             successor.parse_facts(wire_bytes(pkt), version=1).facts)

        # 3. Ordinary first-use payload omits BOTH u and k!
        ordinary = {
            "schema_version": 2,
            "entities": [{"id": 2, "kind": "person"}, {"id": 5, "kind": "device"}],
            "observations": [
                {"id": 1, "predicate": "phone_interaction", "subject": 2, "part": "hand", "visibility": "clear", "region": "center", "state": "present", "target": 5, "relation_detail": "finger_touching_screen", "cue": "Finger on phone"},
                {"id": 2, "predicate": "phone_identified", "subject": 5, "part": "object", "visibility": "clear", "region": "center", "state": "present", "target": None, "relation_detail": None, "cue": "Lit screen"},
            ],
            "domain": {"status": "unknown", "selected": None, "cues": [], "relevance": "No industry context visible."},
            "assessment": {"unassessed_people": False, "unassessed_scene": True, "overflow": False},
        }
        w_ord = encode_facts_wire_v4(ordinary)
        self.assertNotIn("u", w_ord)
        self.assertNotIn("k", w_ord)
        self.assertEqual(decode_facts_wire_v4(wire_bytes(w_ord)), ordinary)

    def test_v15_old_raw_stays_invalid_while_explicit_inline_analogue_is_valid(self):
        # Exact V15 raw remains strictly INVALID under BOTH contract3 and contract4 (never repaired!).
        p3_v15 = successor.parse_facts(EXACT_V15_OLD_RAW, version=3)
        self.assertEqual(p3_v15.status, "INVALID")
        self.assertEqual(p3_v15.error, "SUBJECT_KIND_OR_REFERENCE")
        p4_v15 = successor.parse_facts(EXACT_V15_OLD_RAW, version=4)
        self.assertEqual(p4_v15.status, "INVALID")

        # Explicit valid Wire v4 inline analogue parses cleanly without any retroactive raw repair.
        p4_new = successor.parse_facts(EXPLICIT_V15_INLINE_ANALOGUE, version=4)
        self.assertEqual(p4_new.status, "SUCCESS", p4_new.error)
        decoded = json.loads(p4_new.facts)
        self.assertEqual(decoded["entities"], [{"id": 2, "kind": "object"}])
        self.assertEqual(decoded["observations"][0]["subject"], 2)
        self.assertEqual(successor.parse_facts(EXPLICIT_V15_INLINE_ANALOGUE, version=3).status, "INVALID")

    def test_wire_v4_examples_and_prompt_v5_examples_are_valid_compact_and_consistent(self):
        for ex in WIRE_V4_EXAMPLES:
            with self.subTest(example=ex["id"]):
                self.assertEqual(encode_facts_wire_v4(ex["canonical"]), ex["wire_v4"])
                raw = wire_bytes(ex["wire_v4"])
                parsed = successor.parse_facts(raw, version=4)
                self.assertEqual(parsed.status, "SUCCESS", parsed.error)
                self.assertEqual(json.loads(parsed.facts), ex["canonical"])
                self.assertEqual(successor.parse_facts(raw, version=3).status, "INVALID")
        prompt_text = dict(checked_contract(version=4).prompts)["F"].decode("utf-8")
        example_lines = [line for line in prompt_text.splitlines() if line.startswith('{"v":4,')]
        self.assertEqual(len(example_lines), 2)
        for line in example_lines:
            parsed = successor.parse_facts(line.encode("utf-8"), version=4)
            self.assertEqual(parsed.status, "SUCCESS", parsed.error)
            obj = json.loads(line)
            self.assertNotIn("u", obj)
            self.assertNotIn("k", obj)
            self.assertNotIn("e", obj)
            self.assertEqual(json.loads(parsed.facts)["domain"]["status"], "unknown")
            # Prompt v5 examples must NOT contain unused scene entities or V15 Steel beam copy pattern!
            self.assertNotIn("Steel beam", line)
            self.assertNotIn("structure_member", line)

    def test_wire_v4_strict_negative_rejections_no_inference_no_repair(self):
        base_min = {"v": 4, "o": [], "d": ["unknown", None, [], "No industry context visible."], "a": [True, True, False]}
        base_multi = deepcopy(WIRE_V4_EXAMPLES[7]["wire_v4"])

        # Raw syntax / framing / duplicate keys / NaN / truncation / byte limit
        raw_invalids = [
            b"",
            b'{"v":4,"o":[[1,"structure_member",[2,"object"],"object","clear',
            wire_bytes(base_min) + b" extra",
            b"```json\n" + wire_bytes(base_min) + b"\n```",
            b'{"v":4,"v":4,"o":[],"d":["unknown",null,[],"x"],"a":[false,false,false]}',
            b'{"v":4,"o":[],"d":["unknown",null,[],"x"],"a":[false,false,NaN]}',
            b"\xff\xfe",
            b'{"v":4,"o":[],"d":["unknown",null,[],"' + b"x" * 8200 + b'"],"a":[false,false,false]}',
            EXACT_V15_OLD_RAW,
            json_bytes(WIRE_V4_EXAMPLES[0]["canonical"]),
        ]
        for raw in raw_invalids:
            with self.subTest(raw=raw[:48]):
                self.assertEqual(successor.parse_facts(raw, version=4).status, "INVALID")

        def reject(label, src, fn, expected_err=None):
            obj = deepcopy(src)
            fn(obj)
            res = successor.parse_facts(wire_bytes(obj), version=4)
            with self.subTest(case=label):
                self.assertEqual(res.status, "INVALID")
                if expected_err is not None:
                    self.assertEqual(res.error, expected_err)

        # Root / version / forbidden legacy "e" key
        reject("legacy_e_key", base_min, lambda o: o.update({"e": [[1, "scene"]]}), "WIRE_V4_ROOT_KEYS")
        reject("extra_root_key", base_min, lambda o: o.update({"extra": 1}), "WIRE_V4_ROOT_KEYS")
        reject("missing_a", base_min, lambda o: o.pop("a"), "WIRE_V4_ROOT_KEYS")
        reject("version_3", base_min, lambda o: o.update({"v": 3}), "WIRE_V4_VERSION")
        reject("version_bool", base_min, lambda o: o.update({"v": True}), "WIRE_V4_VERSION")
        reject("version_float", base_min, lambda o: o.update({"v": 4.0}), "WIRE_V4_VERSION")

        # Bare integer refs (must NEVER infer kind!) & bool/float IDs
        reject("bare_int_subject", base_multi, lambda o: o["o"][0].__setitem__(2, 2), "WIRE_V4_SUBJECT_REF")
        reject("bare_int_target", base_multi, lambda o: o["o"][4].__setitem__(7, 3), "WIRE_V4_TARGET_REF")
        reject("bare_int_cue_entity", base_multi, lambda o: o["d"][2][0].__setitem__(1, 1), "WIRE_V4_CUE_ENTITY_REF")
        reject("obs_id_bool", base_multi, lambda o: o["o"][0].__setitem__(0, True), "WIRE_V4_OBS_ID")
        reject("obs_id_float", base_multi, lambda o: o["o"][0].__setitem__(0, 1.0), "WIRE_V4_OBS_ID")
        reject("subj_id_bool", base_multi, lambda o: o["o"][0][2].__setitem__(0, True), "WIRE_V4_SUBJECT_ID")
        reject("subj_id_float", base_multi, lambda o: o["o"][0][2].__setitem__(0, 2.0), "WIRE_V4_SUBJECT_ID")
        reject("target_id_bool", base_multi, lambda o: o["o"][4][7].__setitem__(0, True), "WIRE_V4_TARGET_ID")
        reject("target_id_float", base_multi, lambda o: o["o"][4][7].__setitem__(0, 3.0), "WIRE_V4_TARGET_ID")
        reject("cue_id_float", base_multi, lambda o: o["d"][2][0][1].__setitem__(0, 1.0), "WIRE_V4_CUE_ENTITY_ID")
        reject("subj_id_0", base_multi, lambda o: o["o"][0][2].__setitem__(0, 0), "WIRE_V4_SUBJECT_ID")
        reject("subj_id_13", base_multi, lambda o: o["o"][0][2].__setitem__(0, 13), "WIRE_V4_SUBJECT_ID")

        # Conflicting kinds across inline observations / target / domain cue
        reject(
            "conflicting_kind_obs_vs_obs",
            base_min,
            lambda o: o["o"].extend([
                [1, "hard_hat_worn", [2, "person"], "head", "clear", "center", "absent", None, None, "Bare head"],
                [2, "structure_member", [2, "object"], "object", "clear", "upper_center", "present", None, None, "Beam"],
            ]),
            "WIRE_V4_CONFLICTING_ENTITY_KIND",
        )
        reject(
            "conflicting_kind_subject_vs_target",
            base_min,
            lambda o: o["o"].extend([
                [1, "phone_identified", [3, "device"], "object", "clear", "center", "present", None, None, "Phone"],
                [2, "phone_interaction", [2, "person"], "hand", "clear", "center", "present", [3, "object"], "finger_touching_screen", "Touch"],
            ]),
            "WIRE_V4_CONFLICTING_ENTITY_KIND",
        )
        reject(
            "conflicting_kind_obs_vs_cue",
            base_multi,
            lambda o: o["d"][2][0][1].__setitem__(0, 2),
            "WIRE_V4_CONFLICTING_ENTITY_KIND",
        )

        # Wrong explicit kind still strictly caught by canonical v2 cross-reference checks!
        reject(
            "wrong_explicit_subject_kind",
            base_min,
            lambda o: o["o"].append([1, "structure_member", [2, "person"], "object", "clear", "upper_center", "present", None, None, "Beam"]),
            "SUBJECT_KIND_OR_REFERENCE",
        )
        reject(
            "wrong_explicit_target_kind",
            base_min,
            lambda o: o["o"].append([1, "phone_interaction", [2, "person"], "hand", "clear", "center", "present", [3, "object"], "finger_touching_screen", "Touch"]),
            "TARGET_KIND_OR_REFERENCE",
        )
        reject(
            "wrong_explicit_cue_kind",
            base_min,
            lambda o: o.update({"d": ["known", "power", [["power", [1, "object"], "upper_left", "clear", "Transformer bank"]], "Substation gear visible."]}),
            "DOMAIN_CUE_ENTITY_KIND",
        )

        # Optional u violations (overlap, duplicate, malformed, bool/float, >12)
        reject("u_not_list", base_min, lambda o: o.update({"u": {}}), "WIRE_V4_UNUSED_ENTITIES")
        reject("u_over_12", base_min, lambda o: o.update({"u": [[i, "object"] for i in range(1, 14)]}), "WIRE_V4_UNUSED_ENTITIES")
        reject("u_arity_1", base_min, lambda o: o.update({"u": [[1]]}), "WIRE_V4_UNUSED_ENTITY_ARITY")
        reject("u_id_bool", base_min, lambda o: o.update({"u": [[True, "scene"]]}), "WIRE_V4_UNUSED_ENTITY_ID")
        reject("u_id_float", base_min, lambda o: o.update({"u": [[1.0, "scene"]]}), "WIRE_V4_UNUSED_ENTITY_ID")
        reject("u_duplicate_id", base_min, lambda o: o.update({"u": [[1, "scene"], [1, "person"]]}), "WIRE_V4_DUPLICATE_UNREFERENCED_ENTITY")
        reject("u_overlaps_used_subject", base_multi, lambda o: o.update({"u": [[2, "person"]]}), "WIRE_V4_OVERLAPPING_UNREFERENCED_ENTITY")
        reject("u_overlaps_used_cue", base_multi, lambda o: o.update({"u": [[1, "scene"]]}), "WIRE_V4_OVERLAPPING_UNREFERENCED_ENTITY")
        reject("u_invalid_kind_enum", base_min, lambda o: o.update({"u": [[1, "not_a_kind"]]}), "SCHEMA_ENUM")

        # Optional k violations (malformed, bool/float, duplicate, missing ID, extra ID, >12)
        reject("k_not_list", base_multi, lambda o: o.update({"k": "123"}), "WIRE_V4_ORDER_TYPE")
        reject("k_over_12", base_min, lambda o: o.update({"k": list(range(1, 14))}), "WIRE_V4_ORDER_TYPE")
        reject("k_id_bool", base_min, lambda o: o.update({"u": [[1, "scene"]], "k": [True]}), "WIRE_V4_ORDER_ID")
        reject("k_id_float", base_min, lambda o: o.update({"u": [[1, "scene"]], "k": [1.0]}), "WIRE_V4_ORDER_ID")
        reject("k_duplicate", base_min, lambda o: o.update({"u": [[1, "scene"], [2, "object"]], "k": [1, 1]}), "WIRE_V4_ORDER_DUPLICATE")
        reject("k_incomplete_missing_id", base_min, lambda o: o.update({"u": [[1, "scene"], [2, "object"]], "k": [1]}), "WIRE_V4_ORDER_MISMATCH")
        reject("k_extra_undeclared_id", base_min, lambda o: o.update({"u": [[1, "scene"]], "k": [1, 2]}), "WIRE_V4_ORDER_MISMATCH")
        reject("k_nonempty_on_empty_entities", base_min, lambda o: o.update({"k": [1]}), "WIRE_V4_ORDER_MISMATCH")


class Contract4AndRouteV7(unittest.TestCase):
    def test_contract4_isolation_native_backend_and_panel_replay_scoring(self):
        c1 = checked_contract()
        c3 = checked_contract(version=3)
        c4 = checked_contract(version=4)
        self.assertEqual(c4.version, 4)
        self.assertEqual(c4.facts_parser, WIRE_V4_PARSER)
        self.assertEqual(c1.registry, c4.registry)
        self.assertEqual(c1.schema, c4.schema)
        self.assertEqual(c1.prompts[:2], c4.prompts[:2])
        self.assertNotEqual(c3.prompts[2], c4.prompts[2])
        self.assertEqual(c4.runtime()["facts_parser"], WIRE_V4_PARSER)

        backend = object.__new__(Backend)
        _compose_instance(backend, c4, version=4)
        self.assertEqual(backend.prompts["F"], dict(c4.prompts)["F"].decode("utf-8"))
        with self.assertRaises(ValueError):
            _compose_instance(backend, c4, version=3)
        with self.assertRaises(ValueError):
            _compose_instance(backend, c3, version=4)

        # Synthetic 80-case contract4 panel replay & scoring (no GT leakage, Q BLOCKED_SPEC on no-hit)
        p, plan_raw, _ = synthetic_authority()
        plan = strict_json(plan_raw)
        plan.update(successor_contract_version=4, runtime_sha256=sha256(json_bytes(c4.runtime())))
        plan_bytes = json_bytes(plan)
        slots = admit(plan_bytes, plan_sha256=sha256(plan_bytes), source_commit=p["source_commit"])
        f_slot = next(s for s in slots if s.arm == "F")
        self.assertEqual(f_slot.parser, WIRE_V4_PARSER)
        self.assertEqual(f_slot.prompt_sha256, sha256(dict(c4.prompts)["F"]))

        hit_wire = wire_bytes(WIRE_V4_EXAMPLES[7]["wire_v4"]).decode("utf-8")
        nohit_wire = wire_bytes(WIRE_V4_EXAMPLES[0]["wire_v4"]).decode("utf-8")
        records = []
        for idx, slot in enumerate(slots):
            case_idx = idx // 3
            text = (hit_wire if case_idx < 40 else nohit_wire) if slot.arm == "F" else '{"safety_level":"Level04"}'
            records.append(dict(
                identity=asdict(slot), attempt_id="synthetic-dev-v4", acquisition="RETURNED",
                intent=True, consumed=True, raw_text=text, raw_sha256=sha256(text.encode("utf-8")),
                error=None, cost=dict(text_tokens=16, visual_tokens=16, output_tokens=10, generate_ms=10, eos=True, at_cap=False),
            ))
        ledger_raw = json_bytes(dict(
            plan_sha256=sha256(plan_bytes),
            jobs=[dict(attempt_id="synthetic-dev-v4", phase="development", wall_ms=10000)],
            records=records,
        ))
        panel = successor.lock_panel(
            plan_bytes, ledger_raw,
            plan_sha256=sha256(plan_bytes), ledger_sha256=sha256(ledger_raw), source_commit=p["source_commit"],
        )
        self.assertEqual(panel.implementation_sha256, c4.implementation_sha256)
        self.assertEqual(panel.projection.cases[0].f.status, "SUCCESS")
        self.assertEqual(panel.projection.cases[0].p.level, "Level01")
        self.assertEqual(panel.projection.cases[0].q.status, "HIT")
        self.assertEqual(panel.projection.cases[40].f.status, "SUCCESS")
        self.assertEqual(panel.projection.cases[40].p.level, "Level04")
        self.assertEqual(panel.projection.cases[40].q.status, "BLOCKED_SPEC")

        truth = [SampleRecord(c.case_id, "Level01" if i < 40 else "Level04") for i, c in enumerate(panel.projection.cases)]
        scored_p = scoring.score_method("P", panel, panel_sha256=panel.seal(), samples=truth)
        self.assertEqual(scored_p["support"]["Level01"], 40)
        with self.assertRaises(ValueError):
            scoring.score_method("Q", panel, panel_sha256=panel.seal(), samples=truth)

        with tempfile.TemporaryDirectory(dir=ROOT / "data/processed/tmp") as d:
            jroot = Path(d) / "journal"
            initialize(jroot, plan_bytes, plan_sha256=sha256(plan_bytes), source_commit=p["source_commit"])
            empty_panel = reconstruct(jroot)
            self.assertEqual(empty_panel.implementation_sha256, c4.implementation_sha256)

    def test_v7_history_authority_writer_and_envelope_guards(self):
        r = q.route(version=7)
        self.assertEqual(r["kind"], "OWNER_UNCAPPED_V7")
        self.assertEqual(r["inputs"][0], "nguynanhtn/ct1-qualification-source-20261203/7")
        h_raw = (ROOT / r["snapshot"]).read_bytes()
        h = q.history(h_raw, version=7)
        self.assertEqual([rec["version"] for rec in h["records"]], [2, 3, 5, 6, 7, 9, 11, 13, 15])
        self.assertEqual(h["quick_save_no_run_versions"], [1, 4, 8, 10, 12, 14])
        v6_h = q.history((ROOT / q.route(version=6)["snapshot"]).read_bytes(), version=6)
        self.assertEqual(h["records"][:-1], v6_h["records"])
        v15 = h["records"][-1]
        self.assertEqual(v15["attempt_id"], "ct1-qualification-c3bfb505465a")
        self.assertEqual(v15["status"], "ERROR")
        self.assertEqual((v15["model_calls"], v15["measured_calls"]), (3, 3))
        self.assertEqual(v15["content_verdict"], {"A": "SUCCESS", "D": "SUCCESS", "F": "INVALID"})
        self.assertFalse(v15["f_at_cap"])
        self.assertTrue(v15["f_eos"])
        self.assertEqual(v15["f_output_tokens"], 59)
        self.assertEqual(v15["f_parse_error"], "SUBJECT_KIND_OR_REFERENCE")
        self.assertFalse(v15["refund"])
        self.assertEqual(v15["stop_session"], "UNCONFIRMED_NO_NEW_RECEIPT")
        self.assertEqual(h["writer_session"], "718181bc-750b-4a7f-9704-2000847c4173")

        with tempfile.TemporaryDirectory(dir=ROOT / "data/processed/tmp") as d:
            base = Path(d)
            p, plan, raw, h_bytes, a = uncapped_fixture(base, version=7)
            q.authority(p, plan, raw, h_bytes, a, repo=base)
            # Self-audit by Neon writer UUID rejected
            audit = strict_json(a)
            audit["auditor_session"] = "718181bc-750b-4a7f-9704-2000847c4173"
            a_self = json_bytes(audit)
            rec = strict_json(raw)
            rec["audit_sha256"] = sha256(a_self)
            raw_self = json_bytes(rec)
            with self.assertRaisesRegex(PermissionError, "INDEPENDENT_AUDITOR"):
                q.authority({**p, "qualification_release_sha256": sha256(raw_self)}, plan, raw_self, h_bytes, a_self, repo=base)
            # Wrong contract version rejected
            bad_p = {**p, "successor_contract_version": 3}
            with self.assertRaisesRegex(PermissionError, "CONTRACT_VERSION"):
                q.preflight(base, bad_p, sha256(json_bytes(bad_p)))
            # Reuse of historical V15 attempt ID rejected
            rec_old = strict_json(raw)
            rec_old["attempt_id"] = "ct1-qualification-c3bfb505465a"
            raw_old = json_bytes(rec_old)
            with self.assertRaisesRegex(PermissionError, "NEW_ATTEMPT"):
                q.authority({**p, "qualification_release_sha256": sha256(raw_old)}, plan, raw_old, h_bytes, a, repo=base)
            # Null pin CLI fails before Input/model
            blocked = base / "blocked-v7.json"
            blocked.write_bytes(json_bytes({**p, "qualification_release_sha256": None}))
            proc = subprocess.run(
                [sys.executable, "-I", "-B", "-c",
                 "import sys;sys.path.insert(0,sys.argv[1]);from safeshift.fulltrain.ct1_qualification_uncapped import main;main(['--mode','qualification','--profile',sys.argv[2]])",
                 str(ROOT), str(blocked)],
                capture_output=True, text=True, timeout=30,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("NO_VERIFIED_RELEASE_PIN", proc.stderr)
            # Wrong facts_parser (v3 or v2.1) in tokenizer evidence rejected
            for wrong_parser in (FACTS_PARSER, WIRE_V3_PARSER):
                bad_cpu = json_bytes(dict(prompt_sha256=checked_contract(version=4).runtime()["prompt_sha256"],
                                          model_calls=0, weights_loaded=False, facts_parser=wrong_parser))
                (base / "qualification-tokenizer-evidence.v7.json").write_bytes(bad_cpu)
                bad_env = json_bytes({"rows": [], "source_receipt_sha256": sha256(bad_cpu)})
                (base / "qualification-envelope.v7.json").write_bytes(bad_env)
                bad_sources = dict(p["source_sha256"])
                bad_sources["qualification-tokenizer-evidence.v7.json"] = sha256(bad_cpu)
                bad_sources["qualification-envelope.v7.json"] = sha256(bad_env)
                p_bad_tok = {**p, "source_sha256": bad_sources, "envelope_sha256": sha256(bad_env),
                             "qualification_envelope_sha256": sha256(bad_env),
                             "qualification_tokenizer_evidence_sha256": sha256(bad_cpu)}
                with self.assertRaisesRegex(PermissionError, "TOKENIZER_EVIDENCE"):
                    q.preflight(base, p_bad_tok, sha256(json_bytes(p_bad_tok)))

    def test_v7_output_contract_verdict_enforces_wire_v4_and_rejects_v15_old_raw(self):
        for label, f_raw, expect_valid in [
            ("valid_wire_v4_inline_v15_analogue", EXPLICIT_V15_INLINE_ANALOGUE.decode("utf-8"), True),
            ("valid_wire_v4_multi_relations", wire_bytes(WIRE_V4_EXAMPLES[7]["wire_v4"]).decode("utf-8"), True),
            ("valid_wire_v4_unsorted_with_u_and_k", wire_bytes(WIRE_V4_EXAMPLES[10]["wire_v4"]).decode("utf-8"), True),
            ("v15_exact_old_raw_rejected", EXACT_V15_OLD_RAW.decode("utf-8"), False),
            ("canonical_v2_rejected_under_v7", json.dumps(WIRE_V4_EXAMPLES[1]["canonical"]), False),
            ("conflicting_inline_kind_rejected", '{"v":4,"o":[[1,"hard_hat_worn",[2,"person"],"head","clear","center","absent",null,null,"head"],[2,"structure_member",[2,"object"],"object","clear","upper_center","present",null,null,"beam"]],"d":["unknown",null,[],"none"],"a":[false,false,false]}', False),
            ("truncated_wire_v4_rejected", '{"v":4,"o":[[1,"open_flame",[2,"fire"],"scene","clear', False),
        ]:
            with self.subTest(case=label), tempfile.TemporaryDirectory(dir=ROOT / "data/processed/tmp") as d:
                base = Path(d)
                p, plan, release, h_bytes, _ = uncapped_fixture(base, version=7)
                profile_path = base / "profile.json"
                profile_path.write_bytes(json_bytes(p))
                journal = base / "journal"
                slots = live.initialize(journal, p, plan)
                attempt = strict_json(release)["attempt_id"]
                for slot in slots[:3]:
                    sample = journal / "qualification" / attempt / f"{slot.ordinal:03}"
                    sample.mkdir(parents=True)
                    text = f_raw if slot.arm == "F" else '{"safety_level":"Level04"}'
                    (sample / "raw.json").write_bytes(json_bytes({"raw_text": text}))
                op = base / "operations" / attempt
                op.mkdir(parents=True)
                (op / "phase-status.json").write_bytes(json_bytes({"failure": None}))
                cfg = dict(journal=str(journal), profile=str(profile_path), attempt_id=attempt)
                jobs = [{"qualification": {"consumed_calls": 3, "measured_calls": 3}}]
                snap = strict_json(h_bytes)
                if expect_valid:
                    self.assertEqual(q.finish_qualification(cfg, jobs, snap, "exported"), "exported")
                else:
                    with self.assertRaisesRegex(RuntimeError, "REQUIRED_OUTPUT_CONTRACT_INVALID"):
                        q.finish_qualification(cfg, jobs, snap, "exported")
                status = strict_json((base / "qualification-status.json").read_bytes())
                self.assertEqual(status["complete"], expect_valid)
                self.assertTrue(status["transport_complete"])
                self.assertEqual(status["output_contract"]["F"], "SUCCESS" if expect_valid else "INVALID")
                self.assertEqual(status["jobs"][0]["qualification"]["consumed_calls"], 3)


if __name__ == "__main__":
    unittest.main()
