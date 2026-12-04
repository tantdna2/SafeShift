"""Synthetic CPU tests for CT1 compact wire-v3 encoding, contract3, and route V6.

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
from safeshift.evaluation.ct1_successor_contract import FACTS_PARSER, ROOT, checked_contract
from safeshift.evaluation.ct1_successor_wire import (
    WIRE_V3_PARSER, decode_facts_wire_v3, encode_facts_wire_v3,
)
from safeshift.fulltrain import ct1_development_live as live
from safeshift.fulltrain import ct1_qualification_uncapped as q
from safeshift.fulltrain.ct1_native import Backend
from safeshift.fulltrain.ct1_successor_native import _compose_instance
from safeshift.fulltrain.ct1_successor_run import admit, initialize, reconstruct
from tests.test_ct1_qualification_release import synthetic_authority
from tests.test_ct1_qualification_uncapped import fixture as uncapped_fixture

RUBRIC = json.loads((ROOT / "configs/ct1_e2/successor_rubric_fixtures.v2.json").read_bytes())
WIRE_EXAMPLES = json.loads((ROOT / "configs/ct1_e2/successor_wire_examples.v1.json").read_bytes())["examples"]


def wire_bytes(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


class WireV3CodecAndSemantics(unittest.TestCase):
    def test_all_137_rubric_fixtures_exact_roundtrip_and_evaluator_parity(self):
        c1 = checked_contract(version=1)
        c3 = checked_contract(version=3)
        reachable = set()
        for case in RUBRIC["cases"]:
            canonical = case["facts"]
            c_raw = json.dumps(canonical, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            w_obj = encode_facts_wire_v3(canonical)
            w_raw = wire_bytes(w_obj)
            with self.subTest(case=case["id"]):
                self.assertEqual(decode_facts_wire_v3(w_raw), canonical)
                p1 = successor.parse_facts(c_raw, version=1)
                p3 = successor.parse_facts(w_raw, version=3)
                self.assertEqual(p1.status, "SUCCESS")
                self.assertEqual(p3.status, "SUCCESS")
                self.assertEqual(p3.facts, p1.facts)
                # Strict separation: old parser rejects wire v3; wire v3 parser rejects canonical v2.
                self.assertEqual(successor.parse_facts(w_raw, version=1).status, "INVALID")
                self.assertEqual(successor.parse_facts(w_raw, version=2).status, "INVALID")
                self.assertEqual(successor.parse_facts(c_raw, version=3).status, "INVALID")
                e1 = successor.evaluate_facts(c_raw, c1, version=1)
                e3 = successor.evaluate_facts(w_raw, c3, version=3)
                self.assertEqual(e3.status, e1.status)
                self.assertEqual(e3.domain_status, e1.domain_status)
                self.assertEqual(e3.selected_domain, e1.selected_domain)
                self.assertEqual(e3.cue_ids, e1.cue_ids)
                self.assertEqual(e3.trace, e1.trace)
                self.assertEqual(e3.hits, e1.hits)
                self.assertEqual(e3.facts, e1.facts)
                reachable |= {t.rule_id for t in e3.trace if t.status == "HIT"}
        self.assertEqual(len(reachable), 19)

    def test_wire_examples_and_prompt_v4_examples_roundtrip_and_isolation(self):
        for ex in WIRE_EXAMPLES:
            with self.subTest(example=ex["id"]):
                self.assertEqual(encode_facts_wire_v3(ex["canonical"]), ex["wire"])
                raw = wire_bytes(ex["wire"])
                parsed = successor.parse_facts(raw, version=3)
                self.assertEqual(parsed.status, "SUCCESS", parsed.error)
                self.assertEqual(json.loads(parsed.facts), ex["canonical"])
                self.assertEqual(successor.parse_facts(raw, version=1).status, "INVALID")
                self.assertEqual(successor.parse_facts(raw, version=2).status, "INVALID")
        prompt_text = dict(checked_contract(version=3).prompts)["F"].decode("utf-8")
        example_lines = [line for line in prompt_text.splitlines() if line.startswith('{"v":3,')]
        self.assertEqual(len(example_lines), 2)
        for line in example_lines:
            parsed = successor.parse_facts(line.encode("utf-8"), version=3)
            self.assertEqual(parsed.status, "SUCCESS", parsed.error)
            self.assertEqual(json.loads(parsed.facts)["domain"]["status"], "unknown")

    def test_wire_v3_strict_negative_rejections_no_repair(self):
        base_multi = deepcopy(WIRE_EXAMPLES[7]["wire"])
        base_min = deepcopy(WIRE_EXAMPLES[0]["wire"])
        # Raw syntax / truncation / framing / duplicate keys / nonfinite / byte limit
        raw_invalids = [
            b"",
            b'{"v":3,"e":[[1,"scene"]],"o":[[1,"structure_member",1,"scene","clear',  # truncated at cap / no EOS
            wire_bytes(base_min) + b" trailing",
            wire_bytes(base_min) + wire_bytes(base_min),
            b"```json\n" + wire_bytes(base_min) + b"\n```",
            b'{"v":3,"v":3,"e":[],"o":[],"d":["unknown",null,[],"x"],"a":[false,false,false]}',
            b'{"v":3,"e":[],"o":[],"d":["unknown",null,[],"x"],"a":[false,false,NaN]}',
            b"\xff\xfe",
            b'{"v":3,"e":[[1,"scene"]],"o":[],"d":["unknown",null,[],"' + b"x" * 8200 + b'"],"a":[false,false,false]}',
            json_bytes(WIRE_EXAMPLES[0]["canonical"]),  # canonical v2 rejected under v3
        ]
        for raw in raw_invalids:
            with self.subTest(raw=raw[:48]):
                self.assertEqual(successor.parse_facts(raw, version=3).status, "INVALID")

        def mutate_and_reject(label, src, fn):
            obj = deepcopy(src)
            fn(obj)
            with self.subTest(case=label):
                self.assertEqual(successor.parse_facts(wire_bytes(obj), version=3).status, "INVALID")

        # Root / version / alias violations
        mutate_and_reject("extra_root_key", base_min, lambda o: o.update({"extra": 1}))
        mutate_and_reject("missing_a", base_min, lambda o: o.pop("a"))
        mutate_and_reject("version_2", base_min, lambda o: o.update({"v": 2}))
        mutate_and_reject("version_bool", base_min, lambda o: o.update({"v": True}))
        mutate_and_reject("version_str", base_min, lambda o: o.update({"v": "3"}))
        mutate_and_reject("domain_dict_alias", base_min, lambda o: o.update({"d": {"status": "unknown", "industry": None, "cues": []}}))

        # Arity / type / range violations
        mutate_and_reject("entity_arity_1", base_min, lambda o: o["e"].append([2]))
        mutate_and_reject("entity_arity_3", base_min, lambda o: o["e"].append([2, "person", "x"]))
        mutate_and_reject("entity_id_bool", base_min, lambda o: o["e"].append([True, "person"]))
        mutate_and_reject("entity_id_0", base_min, lambda o: o["e"].append([0, "person"]))
        mutate_and_reject("entity_id_13", base_min, lambda o: o["e"].append([13, "person"]))
        mutate_and_reject("entity_dup_id", base_min, lambda o: o["e"].append([1, "person"]))
        mutate_and_reject("entity_over_12", base_min, lambda o: o["e"].extend([[i, "object"] for i in range(2, 14)]))
        mutate_and_reject("obs_arity_9", base_multi, lambda o: o["o"][0].pop())
        mutate_and_reject("obs_arity_11", base_multi, lambda o: o["o"][0].append(None))
        mutate_and_reject("obs_id_bool", base_multi, lambda o: o["o"][0].__setitem__(0, True))
        mutate_and_reject("obs_subj_bool", base_multi, lambda o: o["o"][0].__setitem__(2, True))
        mutate_and_reject("obs_target_bool", base_multi, lambda o: o["o"][4].__setitem__(7, True))
        mutate_and_reject("obs_dup_id", base_multi, lambda o: o["o"][1].__setitem__(0, 1))
        mutate_and_reject("obs_dup_tuple", base_multi, lambda o: o["o"].append([9, *o["o"][0][1:]]))
        mutate_and_reject("assessment_int_0", base_min, lambda o: o.update({"a": [0, True, False]}))
        mutate_and_reject("assessment_arity_2", base_min, lambda o: o.update({"a": [True, True]}))
        mutate_and_reject("domain_arity_3", base_min, lambda o: o["d"].pop())
        mutate_and_reject("domain_cue_arity_4", base_multi, lambda o: o["d"][2][0].pop())

        # V13 exact failure regressions: wrong subject kind/part & partial+present
        mutate_and_reject("v13_scene_for_object_predicate", base_min, lambda o: o["o"].append([1, "structure_member", 1, "scene", "clear", "upper_center", "present", None, None, "Steel beams"]))
        mutate_and_reject("v13_object_wrong_part", base_multi, lambda o: o["o"].append([9, "object_is_loose", 4, "scene", "clear", "lower_center", "present", None, None, "Loose pile"]))
        mutate_and_reject("v13_partial_with_present", base_multi, lambda o: o["o"].append([9, "object_is_loose", 4, "object", "partial", "lower_center", "present", None, None, "Partly occluded pile"]))
        mutate_and_reject("v13_unknown_region_with_present", base_multi, lambda o: o["o"].append([9, "object_is_loose", 4, "object", "clear", "unknown", "present", None, None, "Unclear region"]))
        mutate_and_reject("wrong_part_gloves", base_multi, lambda o: o["o"][1].__setitem__(3, "hand"))
        mutate_and_reject("wrong_target_kind", base_multi, lambda o: o["o"][4].__setitem__(7, 4))
        mutate_and_reject("null_detail_on_present_relation", base_multi, lambda o: o["o"][4].__setitem__(8, None))
        mutate_and_reject("nonnull_detail_on_unary", base_multi, lambda o: o["o"][0].__setitem__(8, "finger_touching_screen"))
        mutate_and_reject("dangling_subject", base_multi, lambda o: o["o"][0].__setitem__(2, 12))
        mutate_and_reject("blank_obs_cue", base_multi, lambda o: o["o"][0].__setitem__(9, "   "))

        # Domain contract negatives
        mutate_and_reject("known_null_selected", base_multi, lambda o: o["d"].__setitem__(1, None))
        mutate_and_reject("unknown_nonnull_selected", base_min, lambda o: o["d"].__setitem__(1, "power"))
        mutate_and_reject("conflict_single_industry", base_multi, lambda o: o.update({"d": ["conflict", None, [["power", 1, "center", "clear", "c1"], ["power", 1, "upper_left", "clear", "c2"]], "same industry"]}))
        mutate_and_reject("domain_cue_non_scene", base_multi, lambda o: o["d"][2][0].__setitem__(1, 2))
        mutate_and_reject("domain_cue_unknown_region", base_multi, lambda o: o["d"][2][0].__setitem__(2, "unknown"))


class Contract3AndRouteV6(unittest.TestCase):
    def test_contract3_isolation_native_backend_and_panel_replay_scoring(self):
        c1 = checked_contract()
        c2 = checked_contract(version=2)
        c3 = checked_contract(version=3)
        self.assertEqual(c1.version, 1)
        self.assertEqual(c2.version, 2)
        self.assertEqual(c3.version, 3)
        self.assertEqual(c1.facts_parser, FACTS_PARSER)
        self.assertEqual(c2.facts_parser, FACTS_PARSER)
        self.assertEqual(c3.facts_parser, WIRE_V3_PARSER)
        self.assertEqual(c1.registry, c3.registry)
        self.assertEqual(c1.schema, c3.schema)
        self.assertEqual(c1.prompts[:2], c3.prompts[:2])  # A and D identical
        self.assertNotEqual(c2.prompts[2], c3.prompts[2])  # F prompt v4 distinct
        self.assertNotIn("facts_parser", c1.runtime())
        self.assertNotIn("facts_parser", c2.runtime())
        self.assertEqual(c3.runtime()["facts_parser"], WIRE_V3_PARSER)

        backend = object.__new__(Backend)
        _compose_instance(backend, c3, version=3)
        self.assertEqual(backend.prompts["F"], dict(c3.prompts)["F"].decode("utf-8"))
        with self.assertRaises(ValueError):
            _compose_instance(backend, c3, version=2)
        with self.assertRaises(ValueError):
            _compose_instance(backend, c2, version=3)
        with self.assertRaises(ValueError):
            checked_contract(version=True)
        with self.assertRaises(ValueError):
            checked_contract(version=5)

        # Replay + scoring on synthetic 80-case contract3 wire-v3 panel (no GT leakage, Q no-hit BLOCKED_SPEC)
        p, plan_raw, _ = synthetic_authority()
        plan = strict_json(plan_raw)
        plan.update(successor_contract_version=3, runtime_sha256=sha256(json_bytes(c3.runtime())))
        plan_bytes = json_bytes(plan)
        slots = admit(plan_bytes, plan_sha256=sha256(plan_bytes), source_commit=p["source_commit"])
        f_slot = next(s for s in slots if s.arm == "F")
        self.assertEqual(f_slot.parser, WIRE_V3_PARSER)
        self.assertEqual(f_slot.prompt_sha256, sha256(dict(c3.prompts)["F"]))

        # Build ledger: first 40 cases multi-hazard HIT, last 40 cases minimal unknown (no-hit -> Q BLOCKED_SPEC)
        hit_wire = wire_bytes(WIRE_EXAMPLES[7]["wire"]).decode("utf-8")
        nohit_wire = wire_bytes(WIRE_EXAMPLES[0]["wire"]).decode("utf-8")
        records = []
        for idx, slot in enumerate(slots):
            case_idx = idx // 3
            if slot.arm == "F":
                text = hit_wire if case_idx < 40 else nohit_wire
            else:
                text = '{"safety_level":"Level04"}'
            records.append(dict(
                identity=asdict(slot), attempt_id="synthetic-dev-v3", acquisition="RETURNED",
                intent=True, consumed=True, raw_text=text, raw_sha256=sha256(text.encode("utf-8")),
                error=None, cost=dict(text_tokens=16, visual_tokens=16, output_tokens=10, generate_ms=10, eos=True, at_cap=False),
            ))
        ledger_raw = json_bytes(dict(
            plan_sha256=sha256(plan_bytes),
            jobs=[dict(attempt_id="synthetic-dev-v3", phase="development", wall_ms=10000)],
            records=records,
        ))
        panel = successor.lock_panel(
            plan_bytes, ledger_raw,
            plan_sha256=sha256(plan_bytes), ledger_sha256=sha256(ledger_raw), source_commit=p["source_commit"],
        )
        self.assertEqual(panel.implementation_sha256, c3.implementation_sha256)
        self.assertEqual(panel.projection.cases[0].f.status, "SUCCESS")
        self.assertEqual(panel.projection.cases[0].p.level, "Level01")
        self.assertEqual(panel.projection.cases[0].q.status, "HIT")
        self.assertEqual(panel.projection.cases[40].f.status, "SUCCESS")
        self.assertEqual(panel.projection.cases[40].p.level, "Level04")
        self.assertEqual(panel.projection.cases[40].q.status, "BLOCKED_SPEC")

        # Synthetic score_method works for P/A/D/R01/AF and still refuses Q before truth
        truth = [SampleRecord(c.case_id, "Level01" if i < 40 else "Level04") for i, c in enumerate(panel.projection.cases)]
        scored_p = scoring.score_method("P", panel, panel_sha256=panel.seal(), samples=truth)
        self.assertEqual(scored_p["support"]["Level01"], 40)
        with self.assertRaises(ValueError):
            scoring.score_method("Q", panel, panel_sha256=panel.seal(), samples=truth)

        # Journal initialize + reconstruct preserves contract3 without caller override
        with tempfile.TemporaryDirectory(dir=ROOT / "data/processed/tmp") as d:
            jroot = Path(d) / "journal"
            initialize(jroot, plan_bytes, plan_sha256=sha256(plan_bytes), source_commit=p["source_commit"])
            empty_panel = reconstruct(jroot)
            self.assertEqual(empty_panel.implementation_sha256, c3.implementation_sha256)

    def test_v6_history_authority_writer_and_envelope_guards(self):
        r = q.route(version=6)
        self.assertEqual(r["kind"], "OWNER_UNCAPPED_V6")
        self.assertEqual(r["inputs"][0], "nguynanhtn/ct1-qualification-source-20261203/6")
        h_raw = (ROOT / r["snapshot"]).read_bytes()
        h = q.history(h_raw, version=6)
        self.assertEqual([rec["version"] for rec in h["records"]], [2, 3, 5, 6, 7, 9, 11, 13])
        self.assertEqual(h["quick_save_no_run_versions"], [1, 4, 8, 10, 12])
        v5_h = q.history((ROOT / q.route(version=5)["snapshot"]).read_bytes(), version=5)
        self.assertEqual(h["records"][:-1], v5_h["records"])
        v13 = h["records"][-1]
        self.assertEqual(v13["status"], "ERROR")
        self.assertEqual((v13["model_calls"], v13["measured_calls"]), (3, 3))
        self.assertEqual(v13["content_verdict"], {"A": "SUCCESS", "D": "SUCCESS", "F": "INVALID"})
        self.assertTrue(v13["f_at_cap"])
        self.assertFalse(v13["f_eos"])
        self.assertEqual(v13["f_output_tokens"], 768)
        self.assertFalse(v13["refund"])
        self.assertEqual(v13["stop_session"], "UNCONFIRMED_NO_NEW_RECEIPT")
        self.assertEqual(h["writer_session"], "718181bc-750b-4a7f-9704-2000847c4173")

        with tempfile.TemporaryDirectory(dir=ROOT / "data/processed/tmp") as d:
            base = Path(d)
            p, plan, raw, h_bytes, a = uncapped_fixture(base, version=6)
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
            bad_p = {**p, "successor_contract_version": 2}
            with self.assertRaisesRegex(PermissionError, "CONTRACT_VERSION"):
                q.preflight(base, bad_p, sha256(json_bytes(bad_p)))
            # Null pin CLI fails before Input/model
            blocked = base / "blocked-v6.json"
            blocked.write_bytes(json_bytes({**p, "qualification_release_sha256": None}))
            proc = subprocess.run(
                [sys.executable, "-I", "-B", "-c",
                 "import sys;sys.path.insert(0,sys.argv[1]);from safeshift.fulltrain.ct1_qualification_uncapped import main;main(['--mode','qualification','--profile',sys.argv[2]])",
                 str(ROOT), str(blocked)],
                capture_output=True, text=True, timeout=30,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("NO_VERIFIED_RELEASE_PIN", proc.stderr)
            # Wrong facts_parser in tokenizer evidence rejected
            bad_cpu = json_bytes(dict(prompt_sha256=checked_contract(version=3).runtime()["prompt_sha256"],
                                      model_calls=0, weights_loaded=False, facts_parser=FACTS_PARSER))
            (base / "qualification-tokenizer-evidence.v6.json").write_bytes(bad_cpu)
            bad_env = json_bytes({"rows": [], "source_receipt_sha256": sha256(bad_cpu)})
            (base / "qualification-envelope.v6.json").write_bytes(bad_env)
            bad_sources = dict(p["source_sha256"])
            bad_sources["qualification-tokenizer-evidence.v6.json"] = sha256(bad_cpu)
            bad_sources["qualification-envelope.v6.json"] = sha256(bad_env)
            p_bad_tok = {**p, "source_sha256": bad_sources, "envelope_sha256": sha256(bad_env),
                         "qualification_envelope_sha256": sha256(bad_env),
                         "qualification_tokenizer_evidence_sha256": sha256(bad_cpu)}
            with self.assertRaisesRegex(PermissionError, "TOKENIZER_EVIDENCE"):
                q.preflight(base, p_bad_tok, sha256(json_bytes(p_bad_tok)))

    def test_v6_output_contract_verdict_enforces_wire_v3_and_rejects_v2(self):
        # Under V6, canonical v2 JSON MUST fail strict output contract verdict; wire v3 PASSES.
        for label, f_raw, expect_valid in [
            ("valid_wire_v3", wire_bytes(WIRE_EXAMPLES[7]["wire"]).decode("utf-8"), True),
            ("valid_wire_v3_unknown", wire_bytes(WIRE_EXAMPLES[0]["wire"]).decode("utf-8"), True),
            ("valid_wire_v3_conflict_overflow", wire_bytes(WIRE_EXAMPLES[8]["wire"]).decode("utf-8"), True),
            ("canonical_v2_rejected_under_v6", json.dumps(WIRE_EXAMPLES[1]["canonical"]), False),
            ("truncated_wire_v3_rejected", '{"v":3,"e":[[1,"scene"]],"o":[[1,"open_flame",', False),
            ("v13_subject_kind_violation_rejected", wire_bytes({"v": 3, "e": [[1, "scene"]], "o": [[1, "structure_member", 1, "scene", "clear", "upper_center", "present", None, None, "beam"]], "d": ["unknown", None, [], "none"], "a": [False, False, False]}).decode("utf-8"), False),
        ]:
            with self.subTest(case=label), tempfile.TemporaryDirectory(dir=ROOT / "data/processed/tmp") as d:
                base = Path(d)
                p, plan, release, h_bytes, _ = uncapped_fixture(base, version=6)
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
