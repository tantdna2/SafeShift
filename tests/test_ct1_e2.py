"""Synthetic fixtures only. These tests produce no research outputs."""

from dataclasses import asdict, replace
import copy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from safeshift.data.saved_reports import json_bytes, sha256
from safeshift.data.schema import SampleRecord
from safeshift.evaluation import ct1_e2, ct1_e2_preparation as prep, ct1_e2_scoring as scoring
from safeshift.evaluation.ct1_contract import C1_SHA256, LEVELS
from safeshift.evaluation.ct1_e2_contract import ARMS, COVERAGE, ROOT, load_contract
from safeshift.evaluation.ct1_facts import (
    ASSESSMENT, KIND_PART, MAX_FACTS_BYTES, REGISTRY_PATH, _lookup_columns, _rules,
    evaluate_facts, parse_facts, validate_registry,
)
from safeshift.fulltrain.ct1_native import Backend
from scripts.build_ct1_e2_notebook import PREFLIGHT_CHILD, render

OID = "a" * 40
CONTRACT = load_contract()
REGISTRY = CONTRACT["registry"]


def witness(predicate, subject=1, *, region="center", state="present", visibility="clear"):
    kind, part = KIND_PART[predicate]
    return dict(subject=subject, predicate=predicate, kind=kind, part=part, region=region,
                state=state, visibility=visibility)


def facts(*items, domains=(), **assessment):
    return dict(schema_version=1, witnesses=list(items), domain_observations=list(domains),
                assessment={k: assessment.get(k, False) for k in ASSESSMENT})


def encoded(*items, **kwargs):
    return json_bytes(facts(*items, **kwargs))


def evaluate(*items, **kwargs):
    return evaluate_facts(encoded(*items, **kwargs), REGISTRY)


def classification(label):
    return json.dumps({"safety_level": label})


def journal(n):
    plan = dict(source_commit=OID, runtime_sha256="b"*64, model_id=CONTRACT["model_id"],
                revision=CONTRACT["revision"], series_id="synthetic-series", generation=CONTRACT["generation"],
                cases=[dict(case_id=f"s{i}", image_sha256=sha256(f"synthetic-{i}".encode()), order=["D", "F", "A"])
                       for i in range(n)])
    plan_raw = json_bytes(plan)
    plan_sha = sha256(plan_raw)
    ledger = dict(plan_sha256=plan_sha,
                  jobs=[dict(attempt_id="synthetic-attempt", phase="development", wall_ms=9876)], records=[])
    slots = ct1_e2._plan_slots(plan, plan_sha, CONTRACT)
    return plan_raw, ledger, {(slot.case_id, slot.arm): slot for slot in slots}


def row(slot, text):
    # Test-only source ledger. No backend or model generated these bytes.
    return dict(identity=asdict(slot), attempt_id="synthetic-attempt", acquisition="RETURNED",
                intent=True, consumed=True, raw_text=text, raw_sha256=sha256(text.encode()), error=None,
                cost=dict(text_tokens=32, visual_tokens=12, output_tokens=10, generate_ms=4, eos=True, at_cap=False))


def replay(plan, ledger, **overrides):
    raw = json_bytes(ledger)
    locks = dict(plan_sha256=sha256(plan), ledger_sha256=sha256(raw), source_commit=OID)
    return ct1_e2.lock_panel(plan, raw, **{**locks, **overrides})


def technical_slot(record):
    return {**record, "acquisition": "TECHNICAL_ERROR", "raw_text": None, "raw_sha256": None,
            "error": "SYNTHETIC technical error"}


SUPPORT = {"Level01": 20, "Level02": 20, "Level04": 20}


def development_fixture(*, omit_a_tp=False, smoke_hits=True):
    plan, ledger, slots = journal(80)
    samples = []
    for i in range(80):
        case = f"s{i}"
        gt = LEVELS[i // 20]
        samples.append(SampleRecord(case, gt))
        a = "Level02" if i in (0, 1) or (omit_a_tp and gt == "Level01") else gt
        f = encoded(witness("open_flame")).decode() if i in (0, 1) and smoke_hits else encoded().decode()
        ledger["records"].extend(row(slots[case, arm], text)
                                 for arm, text in (("A", classification(a)), ("D", classification(a)), ("F", f)))
    return plan, ledger, samples


def development_result(plan, ledger, samples, *, support=SUPPORT):
    panel = replay(plan, ledger)
    return scoring.score_development(panel, panel_sha256=panel.seal(), samples=samples, support_minima=support)


class FactsTest(unittest.TestCase):
    def test_strict_limits_and_utf8(self):
        raw = encoded()
        self.assertEqual(parse_facts(raw + b" " * (MAX_FACTS_BYTES-len(raw))).status, "SUCCESS")
        self.assertEqual(parse_facts(raw + b" " * (MAX_FACTS_BYTES+1-len(raw))).status, "INVALID")
        witnesses = [witness("open_flame", i) for i in range(1, 13)]
        self.assertEqual(parse_facts(encoded(*witnesses, overflow=True)).status, "SUCCESS")
        for invalid in (raw + b"\xff", raw.decode().encode("utf-16"),
                        b'{"schema_version":1,"schema_version":1}', b"[]",
                        b'{"schema_version":true}', b"\x60\x60\x60json\n" + raw + b"\x60\x60\x60",
                        encoded(*witnesses, witness("smoke")), encoded(witness("open_flame", True)),
                        encoded(witness("open_flame"), witness("open_flame")),
                        encoded(witness("open_flame"), witness("smoke")),
                        encoded(witness("open_flame", visibility="partial")),
                        encoded(witness("open_flame", region="unknown")),
                        json_bytes(facts({**witness("open_flame"), "part": "head"})),
                        json_bytes(facts({**witness("open_flame"), "hidden": 1})),
                        encoded(overflow=1)):
            with self.subTest(raw=invalid[:80]):
                self.assertEqual(parse_facts(invalid).status, "INVALID")

    def test_unknown_and_visible_independent_witness(self):
        result = evaluate(witness("person_collapsed", state="unknown", visibility="unverifiable"),
                          witness("open_flame", 2), unassessed_people=True, overflow=True)
        self.assertTrue(result.facts.unassessed_people)
        self.assertTrue(result.facts.overflow)
        self.assertEqual(result.hits, ("Level01",))
        self.assertEqual(result.trace[0].status, "UNKNOWN_OBSERVED")
        self.assertFalse(evaluate(witness("person_collapsed", state="absent")).hits)
        self.assertEqual(evaluate(witness("person_collapsed")).hits, ("Level01",))
        unresolved = evaluate(witness("hard_hat_worn", state="unknown"), witness("phone_use", state="unknown"))
        self.assertEqual({item.status for item in unresolved.trace}, {"UNKNOWN_OBSERVED"})

    def test_domain_is_trace_only_and_strict(self):
        domain = dict(domain="power", region="center", cue="a cabinet", visibility="clear")
        liquid = [witness("liquid_is_water"), witness("liquid_pooled")]
        result = evaluate(*liquid, domains=[domain])
        self.assertFalse(result.hits)
        self.assertTrue(any(t.reason == "DOMAIN_UNRESOLVED" for t in result.trace))
        for bad in (dict(domain="general"), dict(region="unknown"), dict(cue="   "), dict(cue="x"*81),
                    dict(cue="\ud800"), dict(cue=5), dict(visibility="absent"), dict(extra=0)):
            with self.subTest(bad=repr(bad)):
                raw = json.dumps(facts(domains=[{**domain, **bad}]), ensure_ascii=True)
                self.assertEqual(parse_facts(raw).status, "INVALID")
        self.assertEqual(parse_facts(encoded(domains=[domain, domain])).status, "INVALID")
        self.assertEqual(parse_facts(encoded(domains=[{**domain, "cue": str(n)} for n in range(6)])).status, "INVALID")
        with self.assertRaises(TypeError):
            evaluate_facts(encoded(*liquid), REGISTRY, domains=frozenset(("power",)))

    def test_entity_binding_liquid_and_policy(self):
        result = evaluate(witness("liquid_is_oil"), witness("liquid_pooled", 2))
        self.assertFalse(any(t.reason == "DOMAIN_UNRESOLVED" for t in result.trace))
        result = evaluate(witness("liquid_is_oil"), witness("liquid_pooled", region="lower_left"))
        self.assertTrue(any(t.status == "REGION_DISAGREEMENT" for t in result.trace))
        self.assertTrue(any(t.rule_id == "OIL_ACCUMULATION" and t.reason == "DOMAIN_UNRESOLVED"
                            for t in result.trace))
        result = evaluate(witness("liquid_is_oil"), witness("liquid_pooled"),
                          witness("liquid_is_water", region="lower_right"), witness("smoke", 2))
        self.assertEqual(result.hits, ("Level01",))
        self.assertIn("CONFLICT_LIQUID_TYPE", {t.status for t in result.trace})
        result = evaluate(witness("liquid_is_oil"), witness("liquid_is_water", 2),
                          witness("liquid_pooled", 2), witness("hard_hat_worn", 3, state="absent"),
                          witness("vehicle_in_motor_lane", 4), witness("cabinet_door_open", 5))
        self.assertFalse(result.hits)
        self.assertNotIn("CONFLICT_LIQUID_TYPE", {t.reason for t in result.trace})
        self.assertIn("CABINET_OPERATIONAL_EXCEPTION", {t.reason for t in result.trace})
        self.assertIn("PPE_REQUIREMENT", {t.reason for t in result.trace})
        self.assertIn("FAST_LANE", {t.reason for t in result.trace})

    def test_registry_hash_source_and_every_premise(self):
        self.assertEqual(sha256(CONTRACT["prompts"]["A"]), C1_SHA256)
        self.assertEqual(CONTRACT["generation"]["max_new_tokens"], 768)
        registry = json.loads(REGISTRY)
        self.assertEqual(registry["source"]["sha256"], C1_SHA256)
        self.assertEqual(registry["source"]["model_revision"], CONTRACT["revision"])
        self.assertEqual(len(_rules(REGISTRY)), 22)
        active = {"OPEN_FLAME", "SMOKE", "PERSON_COLLAPSE"}
        checked = set()
        for rule in _rules(REGISTRY):
            if rule.premise:
                good = [witness(pred) for pred in rule.premise.predicates]
                result = evaluate(*good)
                traces = [t for t in result.trace if t.rule_id == rule.id]
                expected = ("HIT", "UNIVERSAL_C1") if rule.id in active else (
                    ("BLOCKED_POLICY", rule.blocked_by) if rule.blocked_by else ("UNRESOLVED", "DOMAIN_UNRESOLVED"))
                self.assertIn(expected, [(t.status, t.reason) for t in traces])
                bad = [{**good[0], "state": "unknown"}, *good[1:]]
                self.assertIn("PREMISE_NOT_ESTABLISHED", {t.reason for t in evaluate(*bad).trace
                                                          if t.rule_id == rule.id})
                checked.add(rule.id)
        self.assertEqual(len(checked), 7)
        for changed in (REGISTRY + b" ", REGISTRY.replace(b'"Level01"', b'"Level02"', 1),
                        REGISTRY.replace(b'"domain_predicate_ids": []', b'"domain_predicate_ids": ["fake"]')):
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                validate_registry(changed)

    def test_all_c1_industry_cells(self):
        anchored = CONTRACT["prompts"]["A"].decode()
        cells = [line.split("|")[2:-1] for line in anchored.splitlines()
                 if line.startswith(("| Level one", "| Level two", "| Level three"))]
        translations = dict(zip(
            ("open flame", "smoke", "personnel collapse", "oil leakage", "oil accumulation", "water pooling",
             "using mobile phone", "smoking", "no hard hat", "no gloves", "no mask",
             "non-motorized vehicles in fast lane", "wood", "metal", "foreign objects", "plastic bags",
             "bottles", "plastic bottles", "foam", "paper", "cabinet door open"),
            ("OPEN_FLAME", "SMOKE", "PERSON_COLLAPSE", "OIL_LEAKAGE", "OIL_ACCUMULATION", "WATER_POOLING",
             "MOBILE_PHONE_USE", "SMOKING", "NO_HARD_HAT", "NO_GLOVES", "NO_MASK",
             "NON_MOTORIZED_IN_FAST_LANE", "WOOD", "METAL", "FOREIGN_OBJECT", "PLASTIC_BAG",
             "BOTTLE", "BOTTLE", "FOAM", "PAPER", "CABINET_DOOR_OPEN"), strict=True))
        rows = _rules(REGISTRY)
        for column in range(5):
            expected = {}
            for severity, cells_per_level in enumerate(cells, 1):
                source = cells_per_level[column].strip().lower().replace(
                    "foreign objects (plastic bags, bottles, foam, metal, paper)",
                    "plastic bags, bottles, foam, metal, paper")
                expected.update({translations[term]: f"Level0{severity}" for term in source.split(", ")})
            self.assertEqual({r.id:r.levels[column+1] for r in rows if r.levels[column+1] is not None}, expected)
        expected_general = {
            "OPEN_FLAME": "Level01", "SMOKE": "Level01", "PERSON_COLLAPSE": "Level01", "OIL_LEAKAGE": "Level01",
            "OIL_ACCUMULATION": "Level02", "MOBILE_PHONE_USE": "Level02", "FOREIGN_OBJECT": "Level02",
            "REQUIRED_PPE_MISSING": "Level02", "WATER_POOLING": "Level03",
            "SMALL_FOREIGN_OBJECT": "Level03", "NO_MASK": "Level03",
        }
        self.assertEqual({r.id:r.levels[0] for r in rows if r.levels[0] is not None}, expected_general)

    def test_pure_lookup_is_not_activation(self):
        indexed = {r.id: r for r in _rules(REGISTRY)}
        oil = indexed["OIL_ACCUMULATION"]
        self.assertEqual(_lookup_columns(oil, frozenset(("tunnel", "metallurgy"))), ("TABLE_LEVEL", "Level03"))
        self.assertEqual(_lookup_columns(oil, frozenset(("tunnel", "power"))), ("DOMAIN_CONFLICT", None))
        self.assertEqual(_lookup_columns(oil, frozenset(("oil_chemical",))), ("UNLISTED", None))
        self.assertEqual(_lookup_columns(indexed["FOREIGN_OBJECT"], frozenset(("power",))), ("BLOCKED_POLICY", None))
        self.assertEqual(_lookup_columns(indexed["FOREIGN_OBJECT"], frozenset(("tunnel",))), ("UNLISTED", None))
        self.assertEqual(_lookup_columns(indexed["CABINET_DOOR_OPEN"], frozenset(("power",))), ("TABLE_LEVEL", "Level02"))
        with self.assertRaisesRegex(ValueError, "INDUSTRY_SET"):
            _lookup_columns(oil, frozenset(("general",)))


class ReplayTest(unittest.TestCase):
    def test_four_label_matrix_and_failure_invariants(self):
        plan, ledger, slots = journal(16)
        for i, a in enumerate(LEVELS):
            for j, d in enumerate(LEVELS):
                case = f"s{4*i+j}"
                ledger["records"].extend((row(slots[case, "A"], classification(a)),
                    row(slots[case, "D"], classification(d)),
                    row(slots[case, "F"], encoded(witness("smoke")).decode() if j % 2 else encoded().decode())))
        panel = replay(plan, ledger)
        for i, case in enumerate(panel.cases):
            a, d = LEVELS[i//4], LEVELS[i%4]
            self.assertEqual(case.af.level, min(a, d))
            self.assertEqual(case.p.level, "Level01" if i % 2 else a)
            self.assertEqual(case.p, case.r01)
            self.assertEqual(case.p.anchor_raw_sha256, case.a.raw_sha256)
            self.assertEqual(case.q.status, "HIT" if i % 2 else "BLOCKED_SPEC")
            for proposal in LEVELS:
                result = ct1_e2._merge_label(ct1_e2.Outcome("SUCCESS", a, "EXACT_A"), (proposal,), True)
                self.assertEqual(result.level, min(a, proposal))
        traps = []
        def no_truth():
            traps.append(True)
            raise AssertionError("Q must fail before truth")
            yield
        for q in (panel, replace(panel, cases=tuple(case for case in panel.cases if case.q.status == "HIT"))):
            with self.assertRaisesRegex(ValueError, "NO_COMPLETE_CANONICAL_CONTRACT"):
                scoring.score_method("Q", q, panel_sha256=q.seal(), samples=no_truth())
        self.assertEqual(traps, [])

    def test_identity_seals_caps_and_statuses(self):
        plan, ledger, slots = journal(4)
        ledger["records"] = [row(slots["s0", "A"], classification("Level03")), row(slots["s0", "F"], "bad-json"),
                            row(slots["s1", "A"], "invalid"), row(slots["s1", "D"], classification("Level01"))]
        technical = row(slots["s2", "A"], "")
        technical.update(acquisition="TECHNICAL_ERROR", raw_text=None, raw_sha256=None, error="synthetic IO",
                         consumed=False, cost=None)
        ledger["records"].append(technical)
        panel = replay(plan, ledger)
        a, b, c, d = panel.cases
        self.assertEqual((a.p.reason, a.p.level, a.af.reason), ("AUX_FAILURE", "Level03", "AUX_FAILURE"))
        self.assertEqual((b.af.status, c.p.status, d.r01.status), ("INVALID", "TECHNICAL_ERROR", "NOT_ATTEMPTED"))
        self.assertEqual((b.af.level, c.p.level, d.r01.level), (None, None, None))
        self.assertEqual(a.q.status, "INVALID")
        for key, bad in (("source_commit", "9"*40), ("image_sha256","9"*64), ("arm","D"),
                         ("prompt_sha256","9"*64), ("ordinal", float(ledger["records"][0]["identity"]["ordinal"])),
                         ("runtime_sha256","9"*64), ("plan_sha256","9"*64), ("revision","wrong")):
            changed = copy.deepcopy(ledger)
            changed["records"][0]["identity"][key] = bad
            with self.assertRaises(ValueError):
                replay(plan, changed)
        for modification in ("duplicate", "raw", "token_cap", "jobs", "attempt"):
            changed = copy.deepcopy(ledger)
            if modification == "duplicate":
                changed["records"].append(changed["records"][0])
            elif modification == "raw":
                changed["records"][0]["raw_sha256"] = "1"*64
            elif modification == "token_cap":
                changed["records"][0]["cost"]["output_tokens"] = 769
            elif modification == "jobs":
                changed["jobs"][0]["wall_ms"] = 5400001
            else:
                changed["records"][0]["attempt_id"] = "wrong-attempt"
            with self.subTest(modification=modification), self.assertRaises(ValueError):
                replay(plan, changed)
        with self.assertRaisesRegex(ValueError, "SOURCE_MISMATCH"):
            replay(plan, ledger, source_commit="c"*40)
        with self.assertRaisesRegex(ValueError, "PREDICTION_SEAL"):
            scoring.score_method("P", panel, panel_sha256="0"*64, samples=())
        with self.assertRaisesRegex(ValueError, "EXACT_PLANNED_TRUTH"):
            scoring.score_method("P", panel, panel_sha256=panel.seal(), samples=())

    def test_duplicate_image_sha_with_different_case_id_is_rejected(self):
        plan, ledger, _ = journal(2)
        changed = json.loads(plan)
        changed["cases"][1]["image_sha256"] = changed["cases"][0]["image_sha256"]
        plan = json_bytes(changed)
        ledger["plan_sha256"] = sha256(plan)
        with self.assertRaisesRegex(ValueError, "DUPLICATE_IMAGE_SHA"):
            replay(plan, ledger)

    def test_attempt_wall_cost_rejects_neon_360_hour_counterexample(self):
        plan, ledger, _ = development_fixture()
        for record in ledger["records"]:
            record["cost"]["generate_ms"] = 5_400_000
        for wall in (0, 5_400_000):
            ledger["jobs"][0]["wall_ms"] = wall
            with self.subTest(wall=wall), self.assertRaisesRegex(ValueError, "SERIAL_ATTEMPT_WALL_BUDGET"):
                replay(plan, ledger)

    def test_serial_attempt_budget_includes_technical_retry_and_qualification_calls(self):
        plan, ledger, slots = journal(1)
        a, d, f = (row(slots["s0", arm], classification("Level02") if arm != "F" else encoded().decode())
                   for arm in ARMS)
        f = technical_slot({**f, "attempt_id": "retry"})
        ledger["records"] = [a, d, f]
        qualification = {"consumed_calls": 2, "measured_calls": 1, "measured_generate_ms": 6}
        ledger["jobs"] = [
            {"attempt_id": "synthetic-attempt", "phase": "development", "wall_ms": 8},
            {"attempt_id": "retry", "phase": "retry", "wall_ms": 4},
            {"attempt_id": "qualification", "phase": "qualification", "wall_ms": 6,
             "qualification": qualification},
            {"attempt_id": "last", "phase": "retry", "wall_ms": 5_400_000},
        ]
        cost = ct1_e2.cost_summary(replay(plan, ledger))
        self.assertEqual(cost["attempt_costs"][1]["measured_generate_ms"], 4)
        self.assertEqual(cost["attempt_costs"][2]["unmeasured_calls"], 1)
        self.assertEqual(cost["job_wall_ms"], 5_400_018)
        for i in range(3):
            changed = copy.deepcopy(ledger)
            changed["jobs"][i]["wall_ms"] -= 1
            with self.subTest(attempt=i), self.assertRaisesRegex(ValueError, "SERIAL_ATTEMPT_WALL_BUDGET"):
                replay(plan, changed)
        changed = copy.deepcopy(ledger)
        changed["records"][2]["cost"] = None
        changed["jobs"][1]["wall_ms"] = 0
        with self.assertRaisesRegex(ValueError, "SERIAL_ATTEMPT_WALL_BUDGET"):
            replay(plan, changed)
        changed = copy.deepcopy(ledger)
        del changed["jobs"][2]["qualification"]
        with self.assertRaises(ValueError):
            replay(plan, changed)
        changed = copy.deepcopy(ledger)
        changed["jobs"].append({"attempt_id": "fifth", "phase": "retry", "wall_ms": 1})
        with self.assertRaisesRegex(ValueError, "JOB_CAP"):
            replay(plan, changed)

    def test_secondary_requires_full_d_and_af_guardrails(self):
        plan, ledger, samples = development_fixture()
        d_slots = [i for i, row in enumerate(ledger["records"]) if row["identity"]["arm"] == "D"]
        partial = {**ledger, "records": [row for i, row in enumerate(ledger["records"]) if i not in d_slots[1:]]}
        result = development_result(plan, partial, samples)
        self.assertEqual(result["primary"]["status"], "PASS")
        self.assertEqual(result["secondary"]["status"], "INCONCLUSIVE")
        self.assertEqual(result["secondary"]["recorded_job_cost"], "UNVERIFIED")
        self.assertIn("D_NOT_ATTEMPTED_ON_PLANNED_SLOT", result["secondary"]["reasons"])
        self.assertNotIn("recall01_gain", result["secondary"])
        self.assertEqual(result["stage_status"]["D"]["acquisition"]["NOT_ATTEMPTED"], 79)

        for i in d_slots[:4]:
            ledger["records"][i] = technical_slot(ledger["records"][i])
        result = development_result(plan, ledger, samples)
        self.assertEqual(result["secondary"]["status"], "PASS")  # 4/80 equals the approved 5% cap.
        self.assertEqual(result["campaign_authorization"], "BLOCKED_SCIENTIFIC_COVERAGE_NOT_AUTHORIZED")
        self.assertEqual(result["gate_interpretation"], "DESCRIPTIVE_SYNTHETIC_OR_DEV_ARITHMETIC_ONLY")
        ledger["records"][d_slots[4]] = technical_slot(ledger["records"][d_slots[4]])
        result = development_result(plan, ledger, samples)
        self.assertEqual(result["secondary"]["status"], "INCONCLUSIVE")
        self.assertEqual(result["secondary"]["recorded_job_cost"], "WITHIN_CAP")
        self.assertIn("aux_failure", result["secondary"]["af_open_guardrails"])

        plan, ledger, samples = development_fixture()
        for i in d_slots[-2:]:
            record = ledger["records"][i]
            record["raw_text"] = classification("Level01")
            record["raw_sha256"] = sha256(record["raw_text"].encode())
        result = development_result(plan, ledger, samples)
        self.assertEqual(result["primary"]["status"], "PASS")
        self.assertEqual(result["secondary"]["status"], "INCONCLUSIVE")
        self.assertIn("fpr_increase", result["secondary"]["af_open_guardrails"])

    def test_missing_time_is_unverified_for_consumed_errors_and_qualification(self):
        plan, ledger, samples = development_fixture()
        changed = copy.deepcopy(ledger)
        changed["records"][1] = technical_slot(changed["records"][1])  # D for the first image.
        changed["records"][1]["cost"]["generate_ms"] = None
        result = development_result(plan, changed, samples)
        self.assertEqual(result["primary"]["status"], "PASS")
        self.assertEqual(result["secondary"]["status"], "INCONCLUSIVE")
        self.assertEqual(result["secondary"]["recorded_job_cost"], "UNVERIFIED")
        self.assertEqual(result["cost"]["attempt_costs"][0]["unmeasured_calls"], 1)
        ledger["jobs"].append({"attempt_id": "qual", "phase": "qualification", "wall_ms": 10,
                               "qualification": {"consumed_calls": 1, "measured_calls": 0,
                                                 "measured_generate_ms": 0}})
        result = development_result(plan, ledger, samples)
        self.assertEqual(result["cost"]["attempt_costs"][1]["measured_generate_ms"], None)
        self.assertEqual(result["secondary"]["recorded_job_cost"], "UNVERIFIED")

    def test_primary_hard_failure_precedes_undefined_with_supported_cohort(self):
        plan, ledger, samples = development_fixture(omit_a_tp=True, smoke_hits=False)
        result = development_result(plan, ledger, samples)
        self.assertEqual(result["primary"]["status"], "FAIL")
        self.assertIn("recall01_gain", result["primary"]["failed_gates"])
        self.assertIn("precision01_change", result["primary"]["undefined_gates"])
        missing_support = development_result(plan, ledger, samples, support=None)
        self.assertEqual(missing_support["primary"]["status"], "INCONCLUSIVE")
        self.assertEqual(missing_support["primary"]["failed_gates"], result["primary"]["failed_gates"])
        plan, ledger, samples = development_fixture(omit_a_tp=True)
        result = development_result(plan, ledger, samples)
        self.assertEqual(result["primary"]["status"], "INCONCLUSIVE")
        self.assertEqual(result["primary"]["failed_gates"], [])
        self.assertEqual(result["primary"]["undefined_gates"], ["precision01_change"])

    def test_development_exact_counts_and_aux_denominator(self):
        plan, ledger, slots = journal(80)
        samples = []
        for index in range(80):
            case = f"s{index}"
            gt = LEVELS[index//20]
            samples.append(SampleRecord(case, gt))
            a = "Level02" if index in (0, 1) else gt
            ledger["records"].extend((
                row(slots[case, "A"], "INVALID" if index == 61 else classification(a)),
                row(slots[case, "D"], classification(a)),
                row(slots[case, "F"], "INVALID" if index in (61, 65, 66, 67)
                    else encoded(witness("open_flame")).decode() if index in (0, 1)
                    else encoded().decode()),
            ))
        panel = replay(plan, ledger)
        support = {"Level01":20,"Level02":20,"Level04":20}  # Synthetic only.
        result = scoring.score_development(panel, panel_sha256=panel.seal(), samples=samples, support_minima=support)
        self.assertEqual(result["scientific_coverage"], COVERAGE)
        self.assertEqual(result["primary"]["status"], "PASS")
        self.assertEqual(result["secondary"]["status"], "PASS")
        self.assertEqual(result["aux"]["P"]["aux_failure_per_valid_a"]["numerator"], 3)
        self.assertEqual(result["aux"]["P"]["aux_failure_per_valid_a"]["denominator"], 79)
        self.assertEqual(result["stage_status"]["F"]["parse_within_returned"]["INVALID"], 4)
        self.assertEqual(result["scores"]["P"]["valid_label_rate"]["numerator"], 79)
        self.assertEqual(result["primary"]["gates"]["recall01_gain"]["value"], "1/10")
        self.assertEqual(result["paired_recall01"]["P-A_valid_anchor"]["q"],
                         result["paired_recall01"]["P-A_valid_anchor"]["delta"])
        self.assertEqual(result["paired_recall01"]["P-R01"]["gain"], 0)
        self.assertEqual(result["cost"]["planned_slots"], 240)
        self.assertEqual(result["cost"]["standalone_slots"]["P"], 160)
        self.assertEqual(result["cost"]["standalone_slots"]["D"], 80)
        without_threshold = scoring.score_development(panel, panel_sha256=panel.seal(), samples=samples)
        self.assertEqual(without_threshold["primary"]["status"], "INCONCLUSIVE")
        ledger["records"].remove(next(r for r in ledger["records"] if r["identity"]["case_id"]=="s62"
                                      and r["identity"]["arm"]=="A"))
        next_panel = replay(plan, ledger)
        fewer = scoring.score_development(next_panel, panel_sha256=next_panel.seal(),
                                          samples=samples, support_minima=support)
        self.assertEqual(fewer["primary"]["gates"]["operational_valid"]["status"], "FAIL")
        self.assertEqual(fewer["secondary"]["status"], "NOT_EVALUATED_PRIMARY_GATE")

    def test_zero_pred01_support_and_exact_fpr_bound(self):
        make = lambda fp, precision: {"level02_to01": scoring.ratio(0,20),
            "valid_label_rate": scoring.ratio(79,80), "binary":{"fpr":scoring.ratio(fp,20)},
            "per_class":{"Level01":{"recall":scoring.ratio(0,20),"precision":scoring.ratio(*precision)}}}
        aux = {"aux_failure_per_valid_a": scoring.ratio(4,80)}
        result = scoring._guardrails(make(1,(0,0)), make(0,(0,0)), aux)
        self.assertEqual(result["precision01_change"]["status"], "INCONCLUSIVE")
        self.assertEqual(result["fpr_increase"]["status"], "PASS")
        self.assertEqual(result["aux_failure"]["status"], "PASS")
        result = scoring._guardrails(make(2,(0,0)), make(0,(0,0)), aux)
        self.assertEqual(result["fpr_increase"]["status"], "FAIL")


class PreparationTest(unittest.TestCase):
    def _profile(self):
        profile = dict(schema=prep.PROFILE, status=prep.STATUS, source_commit=OID,
                       source_sha256={f:sha256((ROOT/f).read_bytes()) for f in prep.SOURCE_FILES},
                       contract={name:CONTRACT[name] for name in prep.CONTRACT_FIELDS})
        return profile, sha256(json_bytes(profile))

    def _child(self, repo, profile, seal, source=PREFLIGHT_CHILD):
        inputs = [str(repo), profile, seal, prep.SOURCE_FILES, prep.CPU_IMPORT_FILES]
        return subprocess.run([sys.executable, "-I", "-B", "-c", source],
                              input=json.dumps(inputs), text=True, capture_output=True, timeout=20)

    def test_fresh_preflight_import_closure_is_executable_and_sealed(self):
        profile, seal = self._profile()
        source = PREFLIGHT_CHILD + """
from safeshift.evaluation import ct1_e2, ct1_e2_scoring
loaded = {
    Path(module.__file__).relative_to(repo).as_posix()
    for name, module in sys.modules.items()
    if name == "safeshift" or name.startswith("safeshift.")
}
print(json.dumps(sorted(loaded)))
"""
        result = self._child(ROOT, profile, seal, source)
        self.assertEqual(result.returncode, 0, result.stderr)
        receipt, loaded = map(json.loads, result.stdout.splitlines())
        self.assertEqual(receipt["status"], "PREPARED_NOT_RUN")
        self.assertEqual(set(loaded), set(prep.CPU_IMPORT_FILES))
        self.assertLessEqual(set(loaded), set(prep.SOURCE_FILES))
        self.assertIn("safeshift/data/saved_reports.py", loaded)
        self.assertIn("safeshift/data/__init__.py", loaded)
        self.assertIn("safeshift/evaluation/qwen_composite.py", loaded)
        self.assertNotIn("safeshift/fulltrain/ct1_native.py", loaded)

    def test_preflight_refuses_bad_seals_before_any_project_import(self):
        profile, seal = self._profile()
        bad_hash = self._child(ROOT, profile, "f" * 64)
        self.assertNotEqual(bad_hash.returncode, 0)
        self.assertIn("profile hash mismatch", bad_hash.stderr)
        self.assertEqual(bad_hash.stdout, "")

        missing_file = copy.deepcopy(profile)
        helper = "safeshift/data/saved_reports.py"
        del missing_file["source_sha256"][helper]
        omitted = self._child(ROOT, missing_file, sha256(json_bytes(missing_file)))
        self.assertNotEqual(omitted.returncode, 0)
        self.assertIn("source inventory mismatch", omitted.stderr)

        with TemporaryDirectory(prefix="ct1-e2-source-") as scratch:
            clone = Path(scratch)
            for relative in prep.SOURCE_FILES:
                destination = clone / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes((ROOT / relative).read_bytes())
            (clone / helper).write_bytes(b"raise RuntimeError('UNVERIFIED_IMPORT_EXECUTED')\n")
            tampered = self._child(clone, profile, seal)
            self.assertNotEqual(tampered.returncode, 0)
            self.assertIn("source mismatch: " + helper, tampered.stderr)
            self.assertNotIn("UNVERIFIED_IMPORT_EXECUTED", tampered.stderr)
            self.assertEqual(tampered.stdout, "")

    def test_native_source_is_not_in_the_executable_preflight_inventory(self):
        profile, seal = self._profile()
        result = self._child(ROOT, profile, seal, PREFLIGHT_CHILD + "\nimport safeshift.fulltrain.ct1_native\n")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("unsealed project import: safeshift.fulltrain.ct1_native", result.stderr)

    def test_notebook_reproducible_and_closed(self):
        profile, seal = self._profile()
        self.assertEqual(prep.preflight(ROOT, profile, seal)["native"], "NOT_RUN_UNVERIFIED")
        self.assertEqual(render(profile, seal), render(profile, seal))
        payload = json.loads(render(profile, seal))
        for cell in payload["cells"]:
            if cell["cell_type"] == "code":
                compile("".join(cell["source"]), cell["id"], "exec")
                self.assertIsNone(cell["execution_count"])
                self.assertEqual(cell["outputs"], [])
        request = dict(source_commit=OID, profile_sha256=seal, input_manifest_sha256="6"*64,
                       series_id="synthetic-series", attempt_id="synthetic-attempt", image_count=80,
                       planned_slots=240, jobs_used=0, job_ms=5400000)
        trap = AssertionError("RECORD: native backend or generation invoked")
        with patch.object(Backend, "__init__", side_effect=trap) as loader, \
             patch.object(Backend, "generate", side_effect=trap) as generator:
            for fields, reason in (({"source_commit":"5"*40}, "SOURCE_MISMATCH"),
                                   ({"profile_sha256":"5"*64}, "SOURCE_MISMATCH"),
                                   ({"input_manifest_sha256":None}, "INPUT_MANIFEST"),
                                   ({"planned_slots":241}, "ATTEMPT_CAP"),
                                   ({"jobs_used":4}, "ATTEMPT_CAP"),
                                   ({}, "EXACT_GRANT_REQUIRED")):
                with self.subTest(fields=fields), self.assertRaisesRegex(ValueError, reason):
                    prep.native_entrypoint(profile, seal, {**request, **fields})
            with self.assertRaisesRegex(ValueError, "INPUT_MANIFEST"):
                prep.native_entrypoint(profile, seal)
            with self.assertRaisesRegex(ValueError, "NO_RELEASED_NATIVE_ROUTE"):
                prep.native_entrypoint(profile, seal, request, grant={"route":"CT1_DIRECT_PILOT48_V1"})
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                prep.native_entrypoint({**profile, "status":"READY"}, seal, request)
            tampered = copy.deepcopy(profile)
            tampered["source_sha256"][REGISTRY_PATH] = "0"*64
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                prep.preflight(ROOT, tampered, sha256(json_bytes(tampered)))
            loader.assert_not_called()
            generator.assert_not_called()
