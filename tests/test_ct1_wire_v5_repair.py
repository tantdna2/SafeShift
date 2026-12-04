"""Synthetic CPU tests for CT1 lossless hybrid wire-v5 encoding, contract5, and route V8.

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

from safeshift.data.saved_reports import json_bytes, sha256, strict_json
from safeshift.data.schema import SampleRecord
from safeshift.evaluation import ct1_successor as successor
from safeshift.evaluation import ct1_successor_scoring as scoring
from safeshift.evaluation.ct1_successor_contract import (
    FACTS_PARSER, ROOT, WIRE_V3_PARSER, WIRE_V4_PARSER, WIRE_V5_PARSER, checked_contract,
)
from safeshift.evaluation.ct1_successor_wire import (
    decode_facts_wire_v5, encode_facts_wire_v3, encode_facts_wire_v4, encode_facts_wire_v5,
)
from safeshift.fulltrain import ct1_development_live as live
from safeshift.fulltrain import ct1_qualification_uncapped as q
from safeshift.fulltrain.ct1_native import Backend
from safeshift.fulltrain.ct1_successor_native import _compose_instance
from safeshift.fulltrain.ct1_successor_run import admit, initialize, reconstruct
from tests.test_ct1_qualification_release import synthetic_authority
from tests.test_ct1_qualification_uncapped import fixture as uncapped_fixture

RUBRIC = json.loads((ROOT / "configs/ct1_e2/successor_rubric_fixtures.v2.json").read_bytes())
WIRE_V5_EXAMPLES = json.loads((ROOT / "configs/ct1_e2/successor_wire_v5_examples.v1.json").read_bytes())["examples"]

EXACT_V19_OLD_RAW = (
    b'{"v":4,"o":['
    b'[1,"structure_member",[1,"object"],"object","clear","upper_center","present",null,null,"Metal beam ceiling"],'
    b'[2,"structure_member",[2,"object"],"object","clear","upper_center","present",null,null,"Metal beam ceiling"],'
    b'[3,"structure_member",[3,"object"],"object","clear","upper_center","present",null,null,"Metal beam ceiling"],'
    b'[4,"structure_member",[4,"object"],"object","clear","upper_center","present",null,null,"Metal beam ceiling"],'
    b'[5,"structure_member",[5,"object"],"object","clear","upper_center","present",null,null,"Metal beam ceiling"],'
    b'[6,"structure_member",[6,"object"],"object","clear","upper_center","present",null,null,"Metal beam ceiling"],'
    b'[7,"structure_member",[7,"object"],"object","clear","upper_center","present",null,null,"Metal beam ceiling"],'
    b'[8,"structure_member",[8,"object"],"object","clear","upper_center","present",null,null,"Metal beam ceiling"],'
    b'[9,"structure_member",[9,"object"],"object","clear","upper_center","present",null,null,"Metal beam ceiling"],'
    b'[10,"structure_member",[10,"object"],"object","clear","upper_center","present",null,null,"Metal beam ceiling"]'
    b'],"d":["known","coal_conveyor",["scene",1,"upper_center","clear","Ceiling beams and pipes visible"],'
    b'"Coal conveyor facility interior."],"a":[false,false,false]}'
)
EXACT_V19_OLD_RAW_SHA256 = "37b52d0b45242352a9e962b3868a0eb850bf34bd33a4d30a7095f51cf408e5d0"

EXPLICIT_V19_HYBRID_V5_ANALOGUE = (
    b'{"v":5,"d":{"status":"known","selected":"tunnel","cues":['
    b'{"domain":"tunnel","entity":[1,"scene"],"region":"upper_center","visibility":"clear",'
    b'"cue":"Arched concrete tunnel lining and roadway lights"}],'
    b'"relevance":"Arched concrete lining establishes tunnel context."},'
    b'"o":[[1,"structure_member",[2,"object"],"object","clear","upper_center","present",null,null,'
    b'"Overhead support strut"]],"a":[false,false,false]}'
)


def wire_bytes(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


class WireV5ExactLosslessCodecAndSemantics(unittest.TestCase):
    def test_all_137_rubric_fixtures_exact_json_roundtrip_and_evaluator_parity(self):
        c1 = checked_contract(version=1)
        c5 = checked_contract(version=5)
        reachable = set()
        unused_cases = 0
        k_cases = 0
        for case in RUBRIC["cases"]:
            canonical = case["facts"]
            c_raw = wire_bytes(canonical)
            w5_obj = encode_facts_wire_v5(canonical)
            w5_raw = wire_bytes(w5_obj)
            w4_raw = wire_bytes(encode_facts_wire_v4(canonical))
            w3_raw = wire_bytes(encode_facts_wire_v3(canonical))
            if "u" in w5_obj:
                unused_cases += 1
            if "k" in w5_obj:
                k_cases += 1
            with self.subTest(case=case["id"]):
                # Exact JSON-value equivalence including original entities/observations/cues array order & unused entities!
                decoded = decode_facts_wire_v5(w5_raw)
                self.assertEqual(decoded, canonical)
                self.assertEqual([e["id"] for e in decoded["entities"]], [e["id"] for e in canonical["entities"]])
                self.assertEqual([o["id"] for o in decoded["observations"]], [o["id"] for o in canonical["observations"]])
                self.assertEqual(decoded["domain"]["cues"], canonical["domain"]["cues"])
                p1 = successor.parse_facts(c_raw, version=1)
                p5 = successor.parse_facts(w5_raw, version=5)
                self.assertEqual(p1.status, "SUCCESS")
                self.assertEqual(p5.status, "SUCCESS", p5.error)
                self.assertEqual(p5.facts, p1.facts)
                # Strict cross-version isolation: v5 rejected on v1..v4; v2/v3/v4 rejected on v5.
                for old_v in (1, 2, 3, 4):
                    self.assertEqual(successor.parse_facts(w5_raw, version=old_v).status, "INVALID")
                self.assertEqual(successor.parse_facts(c_raw, version=5).status, "INVALID")
                self.assertEqual(successor.parse_facts(w3_raw, version=5).status, "INVALID")
                self.assertEqual(successor.parse_facts(w4_raw, version=5).status, "INVALID")
                e1 = successor.evaluate_facts(c_raw, c1, version=1)
                e5 = successor.evaluate_facts(w5_raw, c5, version=5)
                self.assertEqual(e5.status, e1.status)
                self.assertEqual(e5.domain_status, e1.domain_status)
                self.assertEqual(e5.selected_domain, e1.selected_domain)
                self.assertEqual(e5.cue_ids, e1.cue_ids)
                self.assertEqual(e5.trace, e1.trace)
                self.assertEqual(e5.hits, e1.hits)
                self.assertEqual(e5.facts, e1.facts)
                reachable |= {t.rule_id for t in e5.trace if t.status == "HIT"}
        self.assertEqual(len(reachable), 19)
        self.assertEqual(unused_cases, 7)
        # Domain-first first-use traversal aligns with rubric scene-first entities so 0/137 need k!
        self.assertEqual(k_cases, 0)

    def test_domain_first_and_raw_object_key_permutations_deterministic_decode(self):
        # Regardless of raw JSON object key order (d before o, o before d, permuted keys inside d and d.cues),
        # decode_facts_wire_v5 MUST deterministically traverse d.cues -> o -> u and yield identical canonical dicts!
        d_first = (
            b'{"v":5,"d":{"status":"known","selected":"tunnel","cues":['
            b'{"domain":"tunnel","entity":[1,"scene"],"region":"upper_center","visibility":"clear","cue":"Arched lining"}'
            b'],"relevance":"Arched roadway lining."},'
            b'"o":[[1,"phone_identified",[2,"device"],"object","clear","center","present",null,null,"Lit screen"],'
            b'[2,"phone_interaction",[3,"person"],"hand","clear","center","present",[2,"device"],"finger_touching_screen","Finger on screen"]],'
            b'"a":[false,false,false]}'
        )
        o_first_permuted_keys = (
            b'{"a":[false,false,false],'
            b'"o":[[1,"phone_identified",[2,"device"],"object","clear","center","present",null,null,"Lit screen"],'
            b'[2,"phone_interaction",[3,"person"],"hand","clear","center","present",[2,"device"],"finger_touching_screen","Finger on screen"]],'
            b'"d":{"relevance":"Arched roadway lining.","cues":['
            b'{"cue":"Arched lining","visibility":"clear","region":"upper_center","entity":[1,"scene"],"domain":"tunnel"}'
            b'],"selected":"tunnel","status":"known"},"v":5}'
        )
        dec_d = decode_facts_wire_v5(d_first)
        dec_o = decode_facts_wire_v5(o_first_permuted_keys)
        self.assertEqual(dec_d, dec_o)
        self.assertEqual([e["id"] for e in dec_d["entities"]], [1, 2, 3])
        p_d = successor.parse_facts(d_first, version=5)
        p_o = successor.parse_facts(o_first_permuted_keys, version=5)
        self.assertEqual(p_d.status, "SUCCESS", p_d.error)
        self.assertEqual(p_o.status, "SUCCESS", p_o.error)
        self.assertEqual(p_d.facts, p_o.facts)

    def test_unsorted_entities_unused_all_11_kinds_non1_scene_and_shared_relations(self):
        # 1. Explicit unsorted entity list with shared subjects/targets across people, devices, vehicles, lanes,
        # objects, surfaces, liquids, multi-scene cues, and interleaved unused cabinet.
        unsorted = {
            "schema_version": 2,
            "entities": [
                {"id": 12, "kind": "surface"},
                {"id": 9, "kind": "lane"},
                {"id": 3, "kind": "person"},
                {"id": 7, "kind": "device"},
                {"id": 4, "kind": "scene"},   # scene ID is 4 (not 1!)
                {"id": 1, "kind": "object"},  # object ID is 1 (proves no hardcoded scene-ID-1 gate!)
                {"id": 11, "kind": "vehicle"},
                {"id": 2, "kind": "person"},
                {"id": 6, "kind": "cabinet"},  # unused entity interleaved in the middle
                {"id": 8, "kind": "scene"},    # second scene entity in domain cues
                {"id": 10, "kind": "liquid"},
            ],
            "observations": [
                {"id": 1, "predicate": "hard_hat_worn", "subject": 3, "part": "head", "visibility": "clear", "region": "center", "state": "absent", "target": None, "relation_detail": None, "cue": "Person 3 bare head"},
                {"id": 2, "predicate": "phone_identified", "subject": 7, "part": "object", "visibility": "clear", "region": "center", "state": "present", "target": None, "relation_detail": None, "cue": "Device 7 screen"},
                {"id": 3, "predicate": "phone_interaction", "subject": 3, "part": "hand", "visibility": "clear", "region": "center", "state": "present", "target": 7, "relation_detail": "finger_touching_screen", "cue": "Person 3 touches device 7"},
                {"id": 4, "predicate": "hard_hat_worn", "subject": 2, "part": "head", "visibility": "clear", "region": "middle_right", "state": "present", "target": None, "relation_detail": None, "cue": "Person 2 helmet"},
                {"id": 5, "predicate": "bicycle_identified", "subject": 11, "part": "vehicle", "visibility": "clear", "region": "lower_left", "state": "present", "target": None, "relation_detail": None, "cue": "Bicycle frame"},
                {"id": 6, "predicate": "fast_lane_signed", "subject": 9, "part": "lane", "visibility": "clear", "region": "lower_left", "state": "present", "target": None, "relation_detail": None, "cue": "Fast lane sign"},
                {"id": 7, "predicate": "vehicle_in_lane", "subject": 11, "part": "vehicle", "visibility": "clear", "region": "lower_left", "state": "present", "target": 9, "relation_detail": None, "cue": "Bicycle in fast lane"},
                {"id": 8, "predicate": "plastic_bag", "subject": 1, "part": "object", "visibility": "clear", "region": "lower_center", "state": "present", "target": None, "relation_detail": None, "cue": "Plastic bag"},
                {"id": 9, "predicate": "foreign_placement", "subject": 1, "part": "object", "visibility": "clear", "region": "lower_center", "state": "present", "target": 12, "relation_detail": "discarded_on_walking_or_traffic_floor", "cue": "Bag on floor"},
                {"id": 10, "predicate": "liquid_is_oil", "subject": 10, "part": "liquid", "visibility": "clear", "region": "lower_right", "state": "present", "target": None, "relation_detail": None, "cue": "Oil sheen on floor"},
                {"id": 11, "predicate": "liquid_pooled", "subject": 10, "part": "liquid", "visibility": "clear", "region": "lower_right", "state": "present", "target": None, "relation_detail": None, "cue": "Pooled oil"},
            ],
            "domain": {
                "status": "known",
                "selected": "tunnel",
                "cues": [
                    {"domain": "tunnel", "entity": 4, "region": "upper_center", "visibility": "clear", "cue": "Arched concrete tunnel lining"},
                    {"domain": "tunnel", "entity": 8, "region": "upper_right", "visibility": "clear", "cue": "Jet ventilation fans under vault"},
                ],
                "relevance": "Arched lining and jet fans establish tunnel context.",
            },
            "assessment": {"unassessed_people": False, "unassessed_scene": False, "overflow": False},
        }
        w5 = encode_facts_wire_v5(unsorted)
        self.assertEqual(list(w5.keys())[:4], ["v", "d", "o", "a"])
        self.assertEqual(w5["u"], [[6, "cabinet"]])
        self.assertEqual(w5["k"], [12, 9, 3, 7, 4, 1, 11, 2, 6, 8, 10])
        raw5 = wire_bytes(w5)
        self.assertEqual(decode_facts_wire_v5(raw5), unsorted)
        p1 = successor.parse_facts(wire_bytes(unsorted), version=1)
        p5 = successor.parse_facts(raw5, version=5)
        self.assertEqual(p5.status, "SUCCESS", p5.error)
        self.assertEqual(p5.facts, p1.facts)
        e1 = successor.evaluate_facts(wire_bytes(unsorted), version=1)
        e5 = successor.evaluate_facts(raw5, version=5)
        self.assertEqual(
            (e5.status, e5.domain_status, e5.selected_domain, e5.trace, e5.hits),
            (e1.status, e1.domain_status, e1.selected_domain, e1.trace, e1.hits),
        )

        # 2. Unused entity of EVERY legal kind round-trips individually and in reversed multi-entity order
        all_kinds = ["scene", "person", "fire", "smoke", "liquid", "device", "object", "vehicle", "lane", "cabinet", "surface"]
        for idx, kind in enumerate(all_kinds, 1):
            pkt = {
                "schema_version": 2,
                "entities": [{"id": idx, "kind": kind}],
                "observations": [],
                "domain": {"status": "unknown", "selected": None, "cues": [], "relevance": "No industry context visible."},
                "assessment": {"unassessed_people": True, "unassessed_scene": True, "overflow": False},
            }
            w = encode_facts_wire_v5(pkt)
            self.assertEqual(w["u"], [[idx, kind]])
            self.assertNotIn("k", w)
            self.assertEqual(decode_facts_wire_v5(wire_bytes(w)), pkt)
            self.assertEqual(
                successor.parse_facts(wire_bytes(w), version=5).facts,
                successor.parse_facts(wire_bytes(pkt), version=1).facts,
            )

        reversed_all = {
            "schema_version": 2,
            "entities": [{"id": idx, "kind": kind} for idx, kind in reversed(list(enumerate(all_kinds, 1)))],
            "observations": [],
            "domain": {"status": "unknown", "selected": None, "cues": [], "relevance": "No industry context visible."},
            "assessment": {"unassessed_people": True, "unassessed_scene": True, "overflow": False},
        }
        w_rev = encode_facts_wire_v5(reversed_all)
        self.assertEqual(len(w_rev["u"]), 11)
        self.assertNotIn("k", w_rev)  # u preserves orig_order directly!
        self.assertEqual(decode_facts_wire_v5(wire_bytes(w_rev)), reversed_all)

        # 3. Ordinary domain-first payload omits BOTH u and k!
        ordinary = {
            "schema_version": 2,
            "entities": [{"id": 1, "kind": "scene"}, {"id": 2, "kind": "person"}, {"id": 5, "kind": "device"}],
            "observations": [
                {"id": 1, "predicate": "phone_interaction", "subject": 2, "part": "hand", "visibility": "clear", "region": "center", "state": "present", "target": 5, "relation_detail": "finger_touching_screen", "cue": "Finger on phone"},
                {"id": 2, "predicate": "phone_identified", "subject": 5, "part": "object", "visibility": "clear", "region": "center", "state": "present", "target": None, "relation_detail": None, "cue": "Lit screen"},
            ],
            "domain": {
                "status": "known",
                "selected": "power",
                "cues": [{"domain": "power", "entity": 1, "region": "upper_left", "visibility": "clear", "cue": "High-voltage insulators"}],
                "relevance": "High-voltage substation insulators indicate power industry.",
            },
            "assessment": {"unassessed_people": False, "unassessed_scene": False, "overflow": False},
        }
        w_ord = encode_facts_wire_v5(ordinary)
        self.assertNotIn("u", w_ord)
        self.assertNotIn("k", w_ord)
        self.assertEqual(decode_facts_wire_v5(wire_bytes(w_ord)), ordinary)

        # 4. Encoder domain guard (valid canonical v2 only; not an admission validator)
        with self.assertRaisesRegex(ValueError, "CANONICAL_V2_REQUIRED"):
            encode_facts_wire_v5({"schema_version": 1})
        with self.assertRaisesRegex(ValueError, "DUPLICATE_ENTITY_ID"):
            encode_facts_wire_v5({**ordinary, "entities": [{"id": 1, "kind": "scene"}, {"id": 1, "kind": "person"}]})
        with self.assertRaisesRegex(ValueError, "UNDECLARED_ENTITY_IN_CANONICAL"):
            encode_facts_wire_v5({**ordinary, "entities": [{"id": 1, "kind": "scene"}]})

    def test_v19_old_raw_stays_invalid_while_explicit_hybrid_v5_analogue_is_valid(self):
        self.assertEqual(sha256(EXACT_V19_OLD_RAW), EXACT_V19_OLD_RAW_SHA256)
        # Exact V19 raw remains strictly INVALID under BOTH contract4 and contract5 (never repaired!).
        p4_v19 = successor.parse_facts(EXACT_V19_OLD_RAW, version=4)
        self.assertEqual(p4_v19.status, "INVALID")
        self.assertEqual(p4_v19.error, "WIRE_V4_DOMAIN_CUE_ARITY")
        p5_v19 = successor.parse_facts(EXACT_V19_OLD_RAW, version=5)
        self.assertEqual(p5_v19.status, "INVALID")
        self.assertEqual(p5_v19.error, "WIRE_V5_VERSION")
        # Even if version bumped to 5, flat d array is strictly rejected as WIRE_V5_DOMAIN_OBJECT.
        p5_v19_v5 = successor.parse_facts(EXACT_V19_OLD_RAW.replace(b'"v":4', b'"v":5', 1), version=5)
        self.assertEqual(p5_v19_v5.status, "INVALID")
        self.assertEqual(p5_v19_v5.error, "WIRE_V5_DOMAIN_OBJECT")

        # Explicit valid Wire v5 hybrid analogue parses cleanly under contract5 and is rejected under contract4.
        p5_new = successor.parse_facts(EXPLICIT_V19_HYBRID_V5_ANALOGUE, version=5)
        self.assertEqual(p5_new.status, "SUCCESS", p5_new.error)
        decoded = json.loads(p5_new.facts)
        self.assertEqual(decoded["entities"], [{"id": 1, "kind": "scene"}, {"id": 2, "kind": "object"}])
        self.assertEqual(decoded["domain"]["selected"], "tunnel")
        self.assertEqual(decoded["observations"][0]["subject"], 2)
        self.assertEqual(successor.parse_facts(EXPLICIT_V19_HYBRID_V5_ANALOGUE, version=4).status, "INVALID")

    def test_wire_v5_examples_and_prompt_v6_examples_valid_unbiased_and_consistent(self):
        self.assertGreaterEqual(len(WIRE_V5_EXAMPLES), 15)
        for ex in WIRE_V5_EXAMPLES:
            with self.subTest(example=ex["id"]):
                self.assertEqual(encode_facts_wire_v5(ex["canonical"]), ex["wire_v5"])
                raw = wire_bytes(ex["wire_v5"])
                parsed = successor.parse_facts(raw, version=5)
                self.assertEqual(parsed.status, "SUCCESS", parsed.error)
                self.assertEqual(json.loads(parsed.facts), ex["canonical"])
                self.assertEqual(successor.parse_facts(raw, version=4).status, "INVALID")

        prompt_text = dict(checked_contract(version=5).prompts)["F"].decode("utf-8")
        example_lines = [line for line in prompt_text.splitlines() if line.startswith('{"v":5,')]
        self.assertEqual(len(example_lines), 3)
        statuses = []
        for line in example_lines:
            parsed = successor.parse_facts(line.encode("utf-8"), version=5)
            self.assertEqual(parsed.status, "SUCCESS", parsed.error)
            obj = json.loads(line)
            self.assertNotIn("u", obj)
            self.assertNotIn("k", obj)
            self.assertNotIn("e", obj)
            # Prompt examples emit d before o and avoid actual qualification wording / coal_conveyor bias.
            self.assertLess(line.index('"d":'), line.index('"o":'))
            for forbidden in ("coal_conveyor", "Metal beam ceiling", "Steel beam"):
                self.assertNotIn(forbidden, line)
            statuses.append(json.loads(parsed.facts)["domain"]["status"])
        self.assertEqual(statuses, ["unknown", "known", "conflict"])
        # Prompt guard (B1 regression): excessive four-field coarse dedup restriction must be absent,
        # while existing canonical full-tuple-excluding-id duplicate semantics remains stated.
        self.assertNotIn("duplicate (entity,predicate,part,state)", prompt_text)
        self.assertIn("No duplicate tuples (excl. id).", prompt_text)

    def test_b1_multi_target_and_distinct_detail_region_preservation_witnesses(self):
        """Regression for B1 audit witness: distinct targets, regions, relation_details, and cues
        must remain expressible under canonical v2 and public contract5 without coarse four-field pruning.
        Note: verifies representability and evaluator parity only, not live model compliance.
        """
        c1 = checked_contract(version=1)
        c5 = checked_contract(version=5)

        # 1. Auditor's two-device witness: person 8 interacts with device 1 (unidentified) and device 3 (phone_identified).
        complete_canonical = {
            "schema_version": 2,
            "entities": [
                {"id": 3, "kind": "device"},
                {"id": 5, "kind": "liquid"},
                {"id": 9, "kind": "scene"},
                {"id": 8, "kind": "person"},
                {"id": 1, "kind": "device"},
            ],
            "observations": [
                {
                    "id": 6, "predicate": "phone_interaction", "subject": 8, "part": "hand",
                    "visibility": "clear", "region": "center", "state": "present",
                    "target": 1, "relation_detail": "held_to_ear", "cue": "Device at left ear",
                },
                {
                    "id": 7, "predicate": "phone_interaction", "subject": 8, "part": "hand",
                    "visibility": "clear", "region": "middle_right", "state": "present",
                    "target": 3, "relation_detail": "finger_touching_screen", "cue": "Finger on other device",
                },
                {
                    "id": 8, "predicate": "phone_identified", "subject": 3, "part": "object",
                    "visibility": "clear", "region": "middle_right", "state": "present",
                    "target": None, "relation_detail": None, "cue": "Visible second phone screen",
                },
            ],
            "domain": {
                "status": "known",
                "selected": "power",
                "cues": [
                    {"domain": "power", "entity": 9, "region": "upper_right", "visibility": "clear", "cue": "Switchgear and busbars"},
                ],
                "relevance": "Rows of switchgear cabinets.",
            },
            "assessment": {"unassessed_people": False, "unassessed_scene": False, "overflow": False},
        }
        w5_complete = encode_facts_wire_v5(complete_canonical)
        raw_c_complete = wire_bytes(complete_canonical)
        raw_w5_complete = wire_bytes(w5_complete)
        self.assertEqual(decode_facts_wire_v5(raw_w5_complete), complete_canonical)

        p1_full = successor.parse_facts(raw_c_complete, version=1)
        p5_full = successor.parse_facts(raw_w5_complete, version=5)
        self.assertEqual(p1_full.status, "SUCCESS", p1_full.error)
        self.assertEqual(p5_full.status, "SUCCESS", p5_full.error)
        self.assertEqual(p5_full.facts, p1_full.facts)

        e1_full = successor.evaluate_facts(raw_c_complete, c1, version=1)
        e5_full = successor.evaluate_facts(raw_w5_complete, c5, version=5)
        self.assertEqual(e5_full.hits, ("Level02",))
        self.assertEqual([t.rule_id for t in e5_full.trace if t.status == "HIT"], ["MOBILE_PHONE_USE"])
        self.assertEqual((e5_full.status, e5_full.hits, e5_full.trace), (e1_full.status, e1_full.hits, e1_full.trace))

        # Documented effect if second interaction were dropped under coarse dedup (kept strictly as witness, not desired policy).
        reduced_canonical = deepcopy(complete_canonical)
        reduced_canonical["observations"].pop(1)
        raw_c_reduced = wire_bytes(reduced_canonical)
        raw_w5_reduced = wire_bytes(encode_facts_wire_v5(reduced_canonical))
        self.assertEqual(successor.parse_facts(raw_c_reduced, version=1).status, "SUCCESS")
        self.assertEqual(successor.parse_facts(raw_w5_reduced, version=5).status, "SUCCESS")
        e1_red = successor.evaluate_facts(raw_c_reduced, c1, version=1)
        e5_red = successor.evaluate_facts(raw_w5_reduced, c5, version=5)
        self.assertEqual(e5_red.hits, ())
        self.assertEqual([t.rule_id for t in e5_red.trace if t.status == "HIT"], [])
        self.assertEqual((e5_red.status, e5_red.hits, e5_red.trace), (e1_red.status, e1_red.hits, e1_red.trace))

        # 2. Distinct relation_detail + cue on same (subject, predicate, part, state, target, region)
        # AND distinct targets/regions/relation_details for same subject/predicate/part/state both remain valid.
        detail_and_region_canonical = {
            "schema_version": 2,
            "entities": [
                {"id": 1, "kind": "scene"},
                {"id": 2, "kind": "person"},
                {"id": 3, "kind": "device"},
                {"id": 4, "kind": "object"},
                {"id": 5, "kind": "surface"},
                {"id": 6, "kind": "surface"},
            ],
            "observations": [
                {
                    "id": 1, "predicate": "phone_identified", "subject": 3, "part": "object",
                    "visibility": "clear", "region": "center", "state": "present",
                    "target": None, "relation_detail": None, "cue": "Lit smartphone screen",
                },
                {
                    "id": 2, "predicate": "phone_interaction", "subject": 2, "part": "hand",
                    "visibility": "clear", "region": "center", "state": "present",
                    "target": 3, "relation_detail": "held_to_ear", "cue": "Phone held against ear",
                },
                {
                    "id": 3, "predicate": "phone_interaction", "subject": 2, "part": "hand",
                    "visibility": "clear", "region": "center", "state": "present",
                    "target": 3, "relation_detail": "finger_touching_screen", "cue": "Thumb touching screen",
                },
                {
                    "id": 4, "predicate": "foreign_placement", "subject": 4, "part": "object",
                    "visibility": "clear", "region": "lower_left", "state": "present",
                    "target": 5, "relation_detail": "discarded_on_walking_or_traffic_floor", "cue": "Debris edge on floor",
                },
                {
                    "id": 5, "predicate": "foreign_placement", "subject": 4, "part": "object",
                    "visibility": "clear", "region": "lower_right", "state": "present",
                    "target": 6, "relation_detail": "on_conveyor_material_path", "cue": "Debris overhanging belt",
                },
            ],
            "domain": {
                "status": "known",
                "selected": "coal_conveyor",
                "cues": [
                    {"domain": "coal_conveyor", "entity": 1, "region": "upper_left", "visibility": "clear", "cue": "Coal conveyor roller gallery"},
                ],
                "relevance": "Conveyor gallery carrying coal establishes coal_conveyor context.",
            },
            "assessment": {"unassessed_people": False, "unassessed_scene": False, "overflow": False},
        }
        raw_dr_c = wire_bytes(detail_and_region_canonical)
        raw_dr_w5 = wire_bytes(encode_facts_wire_v5(detail_and_region_canonical))
        self.assertEqual(decode_facts_wire_v5(raw_dr_w5), detail_and_region_canonical)
        self.assertEqual(successor.parse_facts(raw_dr_w5, version=5).facts, successor.parse_facts(raw_dr_c, version=1).facts)
        e1_dr = successor.evaluate_facts(raw_dr_c, c1, version=1)
        e5_dr = successor.evaluate_facts(raw_dr_w5, c5, version=5)
        self.assertEqual(e5_dr.status, "SUCCESS")
        self.assertEqual((e5_dr.hits, e5_dr.trace), (e1_dr.hits, e1_dr.trace))
        self.assertIn("MOBILE_PHONE_USE", [t.rule_id for t in e5_dr.trace if t.status == "HIT"])

        # 3. Exact full-tuple duplicate (identical except id) remains strictly INVALID under canonical admission!
        dup_exact = deepcopy(detail_and_region_canonical)
        dup_exact["observations"].append({**detail_and_region_canonical["observations"][1], "id": 6})
        self.assertEqual(successor.parse_facts(wire_bytes(dup_exact), version=1).status, "INVALID")
        self.assertEqual(successor.parse_facts(wire_bytes(encode_facts_wire_v5(dup_exact)), version=5).status, "INVALID")

    def test_wire_v5_strict_negative_rejections_d1_to_d4_and_all_invariants(self):
        base_min = {
            "v": 5,
            "d": {"status": "unknown", "selected": None, "cues": [], "relevance": "No industry context visible."},
            "o": [],
            "a": [True, True, False],
        }
        base_multi = deepcopy(WIRE_V5_EXAMPLES[7]["wire_v5"])

        # Raw syntax / framing / duplicate keys (including nested d & cue duplicate keys!) / NaN / truncation / byte limit
        raw_invalids = [
            b"",
            b'{"v":5,"d":{"status":"known","selected":"tunnel","cues":[{"domain":"tunnel"',
            wire_bytes(base_min) + b" extra",
            b"```json\n" + wire_bytes(base_min) + b"\n```",
            b'{"v":5,"v":5,"d":{"status":"unknown","selected":null,"cues":[],"relevance":"x"},"o":[],"a":[false,false,false]}',
            b'{"v":5,"d":{"status":"unknown","status":"unknown","selected":null,"cues":[],"relevance":"x"},"o":[],"a":[false,false,false]}',
            b'{"v":5,"d":{"status":"known","selected":"tunnel","cues":[{"domain":"tunnel","domain":"tunnel","entity":[1,"scene"],"region":"center","visibility":"clear","cue":"Lining"}],"relevance":"Lining."},"o":[],"a":[false,false,false]}',
            b'{"v":5,"d":{"status":"unknown","selected":null,"cues":[],"relevance":"x"},"o":[],"a":[false,false,NaN]}',
            b"\xff\xfe",
            b'{"v":5,"d":{"status":"unknown","selected":null,"cues":[],"relevance":"' + b"x" * 8200 + b'"},"o":[],"a":[false,false,false]}',
            EXACT_V19_OLD_RAW,
            json_bytes(WIRE_V5_EXAMPLES[0]["canonical"]),
        ]
        for raw in raw_invalids:
            with self.subTest(raw=raw[:56]):
                self.assertEqual(successor.parse_facts(raw, version=5).status, "INVALID")

        def reject(label, src, fn, expected_err=None):
            obj = deepcopy(src)
            fn(obj)
            res = successor.parse_facts(wire_bytes(obj), version=5)
            with self.subTest(case=label):
                self.assertEqual(res.status, "INVALID")
                if expected_err is not None:
                    self.assertEqual(res.error, expected_err)

        # D1-D4 separately and together
        # D1: flat domain array / flat cue array / missing domain key inside cue
        reject("d1_flat_domain_array", base_min, lambda o: o.update({"d": ["unknown", None, [], "None"]}), "WIRE_V5_DOMAIN_OBJECT")
        reject("d1_flat_cue_array", base_multi, lambda o: o["d"].update({"cues": [["coal_conveyor", [1, "scene"], "center", "clear", "Belt"]]}), "WIRE_V5_DOMAIN_CUE_OBJECT")
        reject("d1_missing_cue_domain_key", base_multi, lambda o: o["d"]["cues"][0].pop("domain"), "WIRE_V5_DOMAIN_CUE_OBJECT")

        # D2: unwrapped / bare int / swapped ["scene", 1] entity pair in cue
        reject("d2_swapped_cue_entity_pair", base_multi, lambda o: o["d"]["cues"][0].update({"entity": ["scene", 1]}), "WIRE_V5_CUE_ENTITY_ID")
        reject("d2_bare_int_cue_entity", base_multi, lambda o: o["d"]["cues"][0].update({"entity": 1}), "WIRE_V5_CUE_ENTITY_REF")
        reject("d2_unwrapped_cue_entity_arity3", base_multi, lambda o: o["d"]["cues"][0].update({"entity": [1, "scene", "extra"]}), "WIRE_V5_CUE_ENTITY_REF")

        # D3: global ID 1 collision between [1, "scene"] in d.cues and [1, "object"] in o
        reject(
            "d3_global_id1_collision_scene_vs_object",
            base_min,
            lambda o: o.update({
                "d": {"status": "known", "selected": "tunnel", "cues": [{"domain": "tunnel", "entity": [1, "scene"], "region": "upper_center", "visibility": "clear", "cue": "Arched lining"}], "relevance": "Tunnel lining."},
                "o": [[1, "structure_member", [1, "object"], "object", "clear", "upper_center", "present", None, None, "Support beam"]],
            }),
            "WIRE_V5_CONFLICTING_ENTITY_KIND",
        )

        # D4: missing/extra named domain & cue keys (never infer missing relevance/selected/status/cues!)
        reject("d4_missing_relevance", base_min, lambda o: o["d"].pop("relevance"), "WIRE_V5_DOMAIN_OBJECT")
        reject("d4_missing_selected", base_min, lambda o: o["d"].pop("selected"), "WIRE_V5_DOMAIN_OBJECT")
        reject("d4_missing_status", base_min, lambda o: o["d"].pop("status"), "WIRE_V5_DOMAIN_OBJECT")
        reject("d4_missing_cues", base_min, lambda o: o["d"].pop("cues"), "WIRE_V5_DOMAIN_OBJECT")
        reject("d4_extra_domain_key", base_min, lambda o: o["d"].update({"industry": "tunnel"}), "WIRE_V5_DOMAIN_OBJECT")
        reject("d4_missing_cue_visibility", base_multi, lambda o: o["d"]["cues"][0].pop("visibility"), "WIRE_V5_DOMAIN_CUE_OBJECT")
        reject("d4_extra_cue_key", base_multi, lambda o: o["d"]["cues"][0].update({"extra": "x"}), "WIRE_V5_DOMAIN_CUE_OBJECT")

        # D1+D2+D3+D4 combined
        reject(
            "d1_d2_d3_d4_combined",
            base_min,
            lambda o: o.update({
                "d": {"status": "known", "selected": "tunnel", "cues": [["scene", 1, "upper_center", "clear", "Beam"]]},
                "o": [[1, "structure_member", [1, "object"], "object", "clear", "upper_center", "present", None, None, "Beam"]],
            }),
            "WIRE_V5_DOMAIN_OBJECT",
        )

        # Root / version / legacy "e"
        reject("legacy_e_key", base_min, lambda o: o.update({"e": [[1, "scene"]]}), "WIRE_V5_ROOT_KEYS")
        reject("extra_root_key", base_min, lambda o: o.update({"extra": 1}), "WIRE_V5_ROOT_KEYS")
        reject("missing_a", base_min, lambda o: o.pop("a"), "WIRE_V5_ROOT_KEYS")
        reject("missing_d", base_min, lambda o: o.pop("d"), "WIRE_V5_ROOT_KEYS")
        reject("missing_o", base_min, lambda o: o.pop("o"), "WIRE_V5_ROOT_KEYS")
        reject("version_4", base_min, lambda o: o.update({"v": 4}), "WIRE_V5_VERSION")
        reject("version_bool", base_min, lambda o: o.update({"v": True}), "WIRE_V5_VERSION")
        reject("version_float", base_min, lambda o: o.update({"v": 5.0}), "WIRE_V5_VERSION")

        # Entity pair types, swapped order, bool/float/out-of-range in observations & cues
        reject("bare_int_subject", base_multi, lambda o: o["o"][0].__setitem__(2, 2), "WIRE_V5_SUBJECT_REF")
        reject("swapped_subject_pair", base_multi, lambda o: o["o"][0].__setitem__(2, ["person", 2]), "WIRE_V5_SUBJECT_ID")
        reject("bare_int_target", base_multi, lambda o: o["o"][4].__setitem__(7, 3), "WIRE_V5_TARGET_REF")
        reject("swapped_target_pair", base_multi, lambda o: o["o"][4].__setitem__(7, ["device", 3]), "WIRE_V5_TARGET_ID")
        reject("obs_id_bool", base_multi, lambda o: o["o"][0].__setitem__(0, True), "WIRE_V5_OBS_ID")
        reject("obs_id_float", base_multi, lambda o: o["o"][0].__setitem__(0, 1.0), "WIRE_V5_OBS_ID")
        reject("subj_id_bool", base_multi, lambda o: o["o"][0][2].__setitem__(0, True), "WIRE_V5_SUBJECT_ID")
        reject("subj_id_float", base_multi, lambda o: o["o"][0][2].__setitem__(0, 2.0), "WIRE_V5_SUBJECT_ID")
        reject("target_id_bool", base_multi, lambda o: o["o"][4][7].__setitem__(0, True), "WIRE_V5_TARGET_ID")
        reject("target_id_float", base_multi, lambda o: o["o"][4][7].__setitem__(0, 3.0), "WIRE_V5_TARGET_ID")
        reject("cue_id_bool", base_multi, lambda o: o["d"]["cues"][0]["entity"].__setitem__(0, True), "WIRE_V5_CUE_ENTITY_ID")
        reject("cue_id_float", base_multi, lambda o: o["d"]["cues"][0]["entity"].__setitem__(0, 1.0), "WIRE_V5_CUE_ENTITY_ID")
        reject("subj_id_0", base_multi, lambda o: o["o"][0][2].__setitem__(0, 0), "WIRE_V5_SUBJECT_ID")
        reject("subj_id_13", base_multi, lambda o: o["o"][0][2].__setitem__(0, 13), "WIRE_V5_SUBJECT_ID")
        reject("cue_id_0", base_multi, lambda o: o["d"]["cues"][0]["entity"].__setitem__(0, 0), "WIRE_V5_CUE_ENTITY_ID")
        reject("cue_id_13", base_multi, lambda o: o["d"]["cues"][0]["entity"].__setitem__(0, 13), "WIRE_V5_CUE_ENTITY_ID")

        # Global kind conflicts across o-o, subject-target, and d-o
        reject(
            "conflicting_kind_obs_vs_obs",
            base_min,
            lambda o: o["o"].extend([
                [1, "hard_hat_worn", [2, "person"], "head", "clear", "center", "absent", None, None, "Bare head"],
                [2, "structure_member", [2, "object"], "object", "clear", "upper_center", "present", None, None, "Beam"],
            ]),
            "WIRE_V5_CONFLICTING_ENTITY_KIND",
        )
        reject(
            "conflicting_kind_subject_vs_target",
            base_min,
            lambda o: o["o"].extend([
                [1, "phone_identified", [3, "device"], "object", "clear", "center", "present", None, None, "Phone"],
                [2, "phone_interaction", [2, "person"], "hand", "clear", "center", "present", [3, "object"], "finger_touching_screen", "Touch"],
            ]),
            "WIRE_V5_CONFLICTING_ENTITY_KIND",
        )
        reject(
            "conflicting_kind_d_vs_target",
            base_multi,
            lambda o: o["o"][4].__setitem__(7, [1, "device"]),
            "WIRE_V5_CONFLICTING_ENTITY_KIND",
        )

        # Wrong explicit kinds caught by canonical v2 cross-reference validator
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
            lambda o: o.update({"d": {"status": "known", "selected": "power", "cues": [{"domain": "power", "entity": [1, "object"], "region": "upper_left", "visibility": "clear", "cue": "Transformer bank"}], "relevance": "Substation gear visible."}}),
            "DOMAIN_CUE_ENTITY_KIND",
        )

        # >12 entity union (used + unused) & >12 observations & >5 domain cues
        reject(
            "entity_union_over_12",
            base_multi,
            lambda o: o.update({"u": [[i, "object"] for i in range(7, 14)]}),
            "WIRE_V5_UNUSED_ENTITY_ID",  # id 13 caught at id bound
        )
        reject(
            "entity_union_12_plus_unused_overflow",
            base_min,
            lambda o: o.update({
                "o": [[i, "metal_present", [i, "object"], "object", "clear", "center", "present", None, None, f"Metal {i}"] for i in range(1, 13)],
                "u": [[1, "scene"]],
            }),
            "WIRE_V5_OVERLAPPING_UNREFERENCED_ENTITY",
        )
        reject(
            "obs_over_12",
            base_min,
            lambda o: o.update({"o": [[1, "metal_present", [2, "object"], "object", "clear", "center", "present", None, None, "Metal"]] * 13}),
            "WIRE_V5_OBSERVATIONS",
        )
        reject(
            "obs_arity_9",
            base_min,
            lambda o: o.update({"o": [[1, "metal_present", [2, "object"], "object", "clear", "center", "present", None, None]]}),
            "WIRE_V5_OBSERVATION_ARITY",
        )
        reject(
            "domain_cues_over_5",
            base_min,
            lambda o: o["d"].update({"cues": [{"domain": "tunnel", "entity": [1, "scene"], "region": "center", "visibility": "clear", "cue": f"Cue {i}"} for i in range(6)]}),
            "WIRE_V5_DOMAIN_CUES",
        )

        # Optional u violations
        reject("u_not_list", base_min, lambda o: o.update({"u": {}}), "WIRE_V5_UNUSED_ENTITIES")
        reject("u_over_12", base_min, lambda o: o.update({"u": [[i, "object"] for i in range(1, 14)]}), "WIRE_V5_UNUSED_ENTITIES")
        reject("u_arity_1", base_min, lambda o: o.update({"u": [[1]]}), "WIRE_V5_UNUSED_ENTITY_ARITY")
        reject("u_id_bool", base_min, lambda o: o.update({"u": [[True, "scene"]]}), "WIRE_V5_UNUSED_ENTITY_ID")
        reject("u_id_float", base_min, lambda o: o.update({"u": [[1.0, "scene"]]}), "WIRE_V5_UNUSED_ENTITY_ID")
        reject("u_duplicate_id", base_min, lambda o: o.update({"u": [[1, "scene"], [1, "person"]]}), "WIRE_V5_DUPLICATE_UNREFERENCED_ENTITY")
        reject("u_overlaps_used_subject", base_multi, lambda o: o.update({"u": [[2, "person"]]}), "WIRE_V5_OVERLAPPING_UNREFERENCED_ENTITY")
        reject("u_overlaps_used_cue", base_multi, lambda o: o.update({"u": [[1, "scene"]]}), "WIRE_V5_OVERLAPPING_UNREFERENCED_ENTITY")
        reject("u_invalid_kind_enum", base_min, lambda o: o.update({"u": [[1, "not_a_kind"]]}), "SCHEMA_ENUM")

        # Optional k violations
        reject("k_not_list", base_multi, lambda o: o.update({"k": "123"}), "WIRE_V5_ORDER_TYPE")
        reject("k_over_12", base_min, lambda o: o.update({"k": list(range(1, 14))}), "WIRE_V5_ORDER_TYPE")
        reject("k_id_bool", base_min, lambda o: o.update({"u": [[1, "scene"]], "k": [True]}), "WIRE_V5_ORDER_ID")
        reject("k_id_float", base_min, lambda o: o.update({"u": [[1, "scene"]], "k": [1.0]}), "WIRE_V5_ORDER_ID")
        reject("k_duplicate", base_min, lambda o: o.update({"u": [[1, "scene"], [2, "object"]], "k": [1, 1]}), "WIRE_V5_ORDER_DUPLICATE")
        reject("k_incomplete_missing_id", base_min, lambda o: o.update({"u": [[1, "scene"], [2, "object"]], "k": [1]}), "WIRE_V5_ORDER_MISMATCH")
        reject("k_extra_undeclared_id", base_min, lambda o: o.update({"u": [[1, "scene"]], "k": [1, 2]}), "WIRE_V5_ORDER_MISMATCH")
        reject("k_nonempty_on_empty_entities", base_min, lambda o: o.update({"k": [1]}), "WIRE_V5_ORDER_MISMATCH")

        # Unknown/conflict/known domain contradictions & canonical observation/visibility/part/target/assessment bounds
        reject("unknown_with_selected", base_min, lambda o: o["d"].update({"selected": "tunnel"}))
        reject("known_with_null_selected", base_multi, lambda o: o["d"].update({"selected": None}))
        reject("known_cue_region_unknown", base_multi, lambda o: o["d"]["cues"][0].update({"region": "unknown"}))
        reject("conflict_with_selected", WIRE_V5_EXAMPLES[6]["wire_v5"], lambda o: o["d"].update({"selected": "power"}))
        reject("conflict_with_single_industry", base_multi, lambda o: o["d"].update({"status": "conflict", "selected": None}))

        # Domain computational acceptance policy parity (empty cues / partial-only cue / bare industry relevance
        # parse as valid JSON under canonical v2 but evaluate to DOMAIN_NOT_ACCEPTED identically to contract 1!)
        for label, mut in [
            ("known_with_empty_cues", lambda o: o["d"].update({"cues": []})),
            ("known_with_partial_only_cue", lambda o: o["d"]["cues"][0].update({"visibility": "partial"})),
            ("known_with_bare_industry_relevance", lambda o: o["d"].update({"relevance": "coal_conveyor"})),
        ]:
            obj = deepcopy(base_multi)
            mut(obj)
            raw_v5 = wire_bytes(obj)
            e5 = successor.evaluate_facts(raw_v5, version=5)
            e1 = successor.evaluate_facts(wire_bytes(decode_facts_wire_v5(raw_v5)), version=1)
            with self.subTest(domain_policy=label):
                self.assertEqual(e5.status, "SUCCESS")
                self.assertEqual(e5.domain_status, "DOMAIN_NOT_ACCEPTED")
                self.assertIsNone(e5.selected_domain)
                self.assertEqual((e5.domain_status, e5.selected_domain, e5.hits), (e1.domain_status, e1.selected_domain, e1.hits))
        reject("partial_with_present_state", base_multi, lambda o: o["o"][2].__setitem__(6, "present"))
        reject("unknown_region_with_present_state", base_multi, lambda o: o["o"][0].__setitem__(5, "unknown"))
        reject("wrong_part_for_predicate", base_multi, lambda o: o["o"][0].__setitem__(3, "hand"))
        reject("missing_required_relation_target", base_multi, lambda o: o["o"][4].__setitem__(7, None))
        reject("unexpected_target_on_non_relation", base_multi, lambda o: o["o"][0].__setitem__(7, [3, "device"]))
        reject("bad_relation_detail_enum", base_multi, lambda o: o["o"][4].__setitem__(8, "invalid_detail"))
        reject("assessment_arity_2", base_min, lambda o: o.update({"a": [True, True]}), "WIRE_V5_ASSESSMENT_ARITY")
        reject("assessment_non_bool", base_min, lambda o: o.update({"a": [1, False, False]}), "WIRE_V5_ASSESSMENT_BOOL")
        reject("cue_text_over_160_chars", base_multi, lambda o: o["o"][0].__setitem__(9, "x" * 161))

        # Canonical expansion > 8192 UTF-8 bytes even when compact wire-v5 raw <= 8192 UTF-8 bytes!
        huge_wire = {
            "v": 5,
            "d": {
                "status": "conflict",
                "selected": None,
                "cues": [
                    {"domain": dom, "entity": [1, "scene"], "region": "center", "visibility": "clear", "cue": ("a" * 155) + str(i)}
                    for i, dom in enumerate(["oil_chemical", "coal_conveyor", "tunnel", "power", "metallurgy"])
                ],
                "relevance": "r" * 310,
            },
            "o": [
                [i, "metal_present", [i, "object"], "object", "clear", "center", "present", None, None, ("m" * 155) + f"{i:02d}"]
                for i in range(2, 13)
            ] + [[12, "metal_present", [2, "object"], "object", "clear", "lower_left", "present", None, None, "z" * 155]],
            "a": [False, False, True],
        }
        # Pad cue texts with multi-byte UTF-8 characters so wire raw <= 8192 but expanded canonical > 8192.
        # In wire_v5, 12 observations omit 10 field names (~115 bytes/obs = ~1380 bytes expansion).
        # Target wire raw ~7400 bytes -> canonical ~8800 > 8192 bytes!
        mb_cue = "\u00e9" * 155  # 155 chars, 310 UTF-8 bytes
        huge_wire["d"]["cues"] = [
            {"domain": dom, "entity": [1, "scene"], "region": "center", "visibility": "clear", "cue": mb_cue + str(i)}
            for i, dom in enumerate(["oil_chemical", "coal_conveyor", "tunnel", "power", "metallurgy"])
        ]
        huge_wire["d"]["relevance"] = "\u00e9" * 310
        huge_wire["o"] = [
            [i, "metal_present", [i, "object"], "object", "clear", "center", "present", None, None, mb_cue + f"{i:02d}"]
            for i in range(2, 13)
        ] + [[12, "metal_present", [2, "object"], "object", "clear", "lower_left", "present", None, None, mb_cue + "99"]]
        huge_raw = wire_bytes(huge_wire)
        self.assertLessEqual(len(huge_raw), 8192)
        res_huge = successor.parse_facts(huge_raw, version=5)
        self.assertEqual(res_huge.status, "INVALID")
        self.assertEqual(res_huge.error, "FACTS_CANONICAL_BYTE_LIMIT")


class Contract5AndRouteV8(unittest.TestCase):
    def test_contract5_isolation_native_backend_and_panel_replay_scoring(self):
        c1 = checked_contract()
        c4 = checked_contract(version=4)
        c5 = checked_contract(version=5)
        self.assertEqual(c5.version, 5)
        self.assertEqual(c5.facts_parser, WIRE_V5_PARSER)
        self.assertEqual(c1.registry, c5.registry)
        self.assertEqual(c1.schema, c5.schema)
        self.assertEqual(c1.prompts[:2], c5.prompts[:2])  # A and D identical
        self.assertNotEqual(c4.prompts[2], c5.prompts[2])  # F prompt v6 distinct from v5
        self.assertEqual(c5.runtime()["facts_parser"], WIRE_V5_PARSER)

        backend = object.__new__(Backend)
        _compose_instance(backend, c5, version=5)
        self.assertEqual(backend.prompts["F"], dict(c5.prompts)["F"].decode("utf-8"))
        with self.assertRaises(ValueError):
            _compose_instance(backend, c5, version=4)
        with self.assertRaises(ValueError):
            _compose_instance(backend, c4, version=5)

        # Synthetic 80-case contract5 panel replay & scoring (no GT leakage, Q BLOCKED_SPEC on no-hit)
        p, plan_raw, _ = synthetic_authority()
        plan = strict_json(plan_raw)
        plan.update(successor_contract_version=5, runtime_sha256=sha256(json_bytes(c5.runtime())))
        plan_bytes = json_bytes(plan)
        slots = admit(plan_bytes, plan_sha256=sha256(plan_bytes), source_commit=p["source_commit"])
        f_slot = next(s for s in slots if s.arm == "F")
        self.assertEqual(f_slot.parser, WIRE_V5_PARSER)
        self.assertEqual(f_slot.prompt_sha256, sha256(dict(c5.prompts)["F"]))

        hit_wire = wire_bytes(WIRE_V5_EXAMPLES[7]["wire_v5"]).decode("utf-8")
        nohit_wire = wire_bytes(WIRE_V5_EXAMPLES[0]["wire_v5"]).decode("utf-8")
        records = []
        for idx, slot in enumerate(slots):
            case_idx = idx // 3
            text = (hit_wire if case_idx < 40 else nohit_wire) if slot.arm == "F" else '{"safety_level":"Level04"}'
            records.append(dict(
                identity=asdict(slot), attempt_id="synthetic-dev-v5", acquisition="RETURNED",
                intent=True, consumed=True, raw_text=text, raw_sha256=sha256(text.encode("utf-8")),
                error=None, cost=dict(text_tokens=16, visual_tokens=16, output_tokens=10, generate_ms=10, eos=True, at_cap=False),
            ))
        ledger_raw = json_bytes(dict(
            plan_sha256=sha256(plan_bytes),
            jobs=[dict(attempt_id="synthetic-dev-v5", phase="development", wall_ms=10000)],
            records=records,
        ))
        panel = successor.lock_panel(
            plan_bytes, ledger_raw,
            plan_sha256=sha256(plan_bytes), ledger_sha256=sha256(ledger_raw), source_commit=p["source_commit"],
        )
        self.assertEqual(panel.implementation_sha256, c5.implementation_sha256)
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
            self.assertEqual(empty_panel.implementation_sha256, c5.implementation_sha256)

    def test_v8_history_authority_writer_and_envelope_guards(self):
        r = q.route(version=8)
        self.assertEqual(r["kind"], "OWNER_UNCAPPED_V8")
        self.assertEqual(r["inputs"][0], "nguynanhtn/ct1-qualification-source-20261203/8")
        h_raw = (ROOT / r["snapshot"]).read_bytes()
        h = q.history(h_raw, version=8)
        self.assertEqual([rec["version"] for rec in h["records"]], [2, 3, 5, 6, 7, 9, 11, 13, 15, 17, 18, 19])
        self.assertEqual(h["quick_save_no_run_versions"], [1, 4, 8, 10, 12, 14, 16])
        v7_h = q.history((ROOT / q.route(version=7)["snapshot"]).read_bytes(), version=7)
        # First 9 historical records preserved byte-for-byte!
        self.assertEqual(h["records"][:9], v7_h["records"])
        for idx, ver in ((9, 17), (10, 18)):
            rec = h["records"][idx]
            self.assertEqual(rec["version"], ver)
            self.assertEqual(rec["status"], "CANCEL_ACKNOWLEDGED")
            self.assertEqual(rec["model_calls"], "UNKNOWN")
            self.assertEqual(rec["execution_type"], "UNDETERMINED_FROM_STATUS_ALONE")
            self.assertEqual(rec["allocation"], "UNKNOWN")
            self.assertEqual(rec["billing"], "UNKNOWN")
            self.assertFalse(rec["refund"])
            self.assertEqual(rec["stop_session"], "UNCONFIRMED_NO_NEW_RECEIPT")
        v19 = h["records"][-1]
        self.assertEqual(v19["version"], 19)
        self.assertEqual(v19["attempt_id"], "ct1-qualification-100f94feb9d5")
        self.assertEqual(v19["status"], "ERROR")
        self.assertEqual((v19["model_calls"], v19["measured_calls"]), (3, 3))
        self.assertEqual(v19["content_verdict"], {"A": "SUCCESS", "D": "SUCCESS", "F": "INVALID"})
        self.assertFalse(v19["f_at_cap"])
        self.assertTrue(v19["f_eos"])
        self.assertEqual(v19["f_output_tokens"], 308)
        self.assertEqual(v19["f_parse_error"], "WIRE_V4_DOMAIN_CUE_ARITY")
        self.assertFalse(v19["refund"])
        self.assertEqual(v19["stop_session"], "UNCONFIRMED_NO_NEW_RECEIPT")
        self.assertEqual(h["writer_session"], "718181bc-750b-4a7f-9704-2000847c4173")

        with tempfile.TemporaryDirectory(dir=ROOT / "data/processed/tmp") as d:
            base = Path(d)
            p, plan, raw, h_bytes, a = uncapped_fixture(base, version=8)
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
            bad_p = {**p, "successor_contract_version": 4}
            with self.assertRaisesRegex(PermissionError, "CONTRACT_VERSION"):
                q.preflight(base, bad_p, sha256(json_bytes(bad_p)))
            # Reuse of historical V19 and V15 attempt IDs rejected
            for old_attempt in ("ct1-qualification-100f94feb9d5", "ct1-qualification-c3bfb505465a"):
                rec_old = strict_json(raw)
                rec_old["attempt_id"] = old_attempt
                raw_old = json_bytes(rec_old)
                with self.assertRaisesRegex(PermissionError, "NEW_ATTEMPT"):
                    q.authority({**p, "qualification_release_sha256": sha256(raw_old)}, plan, raw_old, h_bytes, a, repo=base)
            # Null pin CLI fails BEFORE Input/model
            blocked = base / "blocked-v8.json"
            blocked.write_bytes(json_bytes({**p, "qualification_release_sha256": None}))
            proc = subprocess.run(
                [sys.executable, "-I", "-B", "-c",
                 "import sys;sys.path.insert(0,sys.argv[1]);from safeshift.fulltrain.ct1_qualification_uncapped import main;main(['--mode','qualification','--profile',sys.argv[2]])",
                 str(ROOT), str(blocked)],
                capture_output=True, text=True, timeout=30,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("NO_VERIFIED_RELEASE_PIN", proc.stderr)
            # Wrong facts_parser (v2.1, v3, v4) in tokenizer evidence rejected
            for wrong_parser in (FACTS_PARSER, WIRE_V3_PARSER, WIRE_V4_PARSER):
                bad_cpu = json_bytes(dict(prompt_sha256=checked_contract(version=5).runtime()["prompt_sha256"],
                                          model_calls=0, weights_loaded=False, facts_parser=wrong_parser))
                (base / "qualification-tokenizer-evidence.v8.json").write_bytes(bad_cpu)
                bad_env = json_bytes({"rows": [], "source_receipt_sha256": sha256(bad_cpu)})
                (base / "qualification-envelope.v8.json").write_bytes(bad_env)
                bad_sources = dict(p["source_sha256"])
                bad_sources["qualification-tokenizer-evidence.v8.json"] = sha256(bad_cpu)
                bad_sources["qualification-envelope.v8.json"] = sha256(bad_env)
                p_bad_tok = {**p, "source_sha256": bad_sources, "envelope_sha256": sha256(bad_env),
                             "qualification_envelope_sha256": sha256(bad_env),
                             "qualification_tokenizer_evidence_sha256": sha256(bad_cpu)}
                with self.assertRaisesRegex(PermissionError, "TOKENIZER_EVIDENCE"):
                    q.preflight(base, p_bad_tok, sha256(json_bytes(p_bad_tok)))

    def test_v8_output_contract_verdict_enforces_wire_v5_and_rejects_v19_old_raw(self):
        for label, f_raw, expect_valid in [
            ("valid_wire_v5_hybrid_analogue", EXPLICIT_V19_HYBRID_V5_ANALOGUE.decode("utf-8"), True),
            ("valid_wire_v5_multi_relations", wire_bytes(WIRE_V5_EXAMPLES[7]["wire_v5"]).decode("utf-8"), True),
            ("valid_wire_v5_domain_conflict", wire_bytes(WIRE_V5_EXAMPLES[6]["wire_v5"]).decode("utf-8"), True),
            ("valid_wire_v5_unsorted_with_u_and_k", wire_bytes(WIRE_V5_EXAMPLES[11]["wire_v5"]).decode("utf-8"), True),
            ("v19_exact_old_raw_rejected", EXACT_V19_OLD_RAW.decode("utf-8"), False),
            ("canonical_v2_rejected_under_v8", json.dumps(WIRE_V5_EXAMPLES[1]["canonical"]), False),
            ("wire_v4_rejected_under_v8", wire_bytes(encode_facts_wire_v4(WIRE_V5_EXAMPLES[1]["canonical"])).decode("utf-8"), False),
            ("d3_global_id1_collision_rejected", '{"v":5,"d":{"status":"known","selected":"tunnel","cues":[{"domain":"tunnel","entity":[1,"scene"],"region":"upper_center","visibility":"clear","cue":"Lining"}],"relevance":"Tunnel."},"o":[[1,"structure_member",[1,"object"],"object","clear","upper_center","present",null,null,"Beam"]],"a":[false,false,false]}', False),
            ("truncated_wire_v5_rejected", '{"v":5,"d":{"status":"known","selected":"tunnel","cues":[{"domain":"tunnel"', False),
        ]:
            with self.subTest(case=label), tempfile.TemporaryDirectory(dir=ROOT / "data/processed/tmp") as d:
                base = Path(d)
                p, plan, release, h_bytes, _ = uncapped_fixture(base, version=8)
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
