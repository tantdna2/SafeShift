"""CPU synthetic diagnostics only; no image, GT or model inputs."""

import copy
from dataclasses import asdict
import json
from unittest.mock import patch
import unittest

from safeshift.data.saved_reports import json_bytes
from safeshift.evaluation import ct1_coverage as coverage
from safeshift.evaluation.ct1_e2_contract import load_contract
from safeshift.evaluation.ct1_facts import KIND_PART, evaluate_facts, parse_facts
from safeshift.fulltrain.qwen_semantics import strict_json


def raw_f(*predicates, unknown=False, domain=False):
    witnesses = [dict(subject=1, kind=KIND_PART[p][0], part=KIND_PART[p][1],
                      predicate=p, region="center", visibility="clear",
                      state="unknown" if unknown else "present") for p in predicates]
    return json_bytes(dict(schema_version=1, witnesses=witnesses,
                           domain_observations=([dict(domain="power", region="center",
                                                      visibility="clear", cue="a cabinet")]
                                                if domain else []),
                           assessment=dict(unassessed_people=False, unassessed_scene=False, overflow=False)))


class CoverageTest(unittest.TestCase):
    def setUp(self):
        self.registry = load_contract()["registry"]
        self.source = strict_json(self.registry)
        self.evidence = strict_json((coverage.ROOT / coverage.EVIDENCE_PATH).read_bytes())

    def test_exact_inventory_rejects_duplicate_missing_and_extraneous(self):
        coverage._validate_evidence(self.evidence, self.source)
        self.assertEqual(len(self.evidence["rules"]), 22)
        variants = [self.evidence["rules"][:-1],
                    self.evidence["rules"] + [self.evidence["rules"][0]],
                    self.evidence["rules"][:-1] + [self.evidence["rules"][0]]]
        extra = copy.deepcopy(self.evidence["rules"])
        extra[0]["id"] = "NEW_HAZARD"
        variants.append(extra)
        for rows in variants:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                coverage._validate_evidence({**self.evidence, "rules": rows}, self.source)

    def test_evidence_cannot_enable_or_approve_execution(self):
        for place, key, value in (("top", "enabled", True), ("row", "domain_override", "power"),
                                  ("row", "owner_approved", True), ("top", "ready", True)):
            obj = copy.deepcopy(self.evidence)
            (obj if place == "top" else obj["rules"][0])[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                coverage._validate_evidence(obj, self.source)

    def test_source_lines_cover_all_levels_and_parenthesized_examples(self):
        # Independent oracle for the audit finding and the metadata-only
        # FOREIGN_OBJECT industry levels, whose direct cells are null.
        by_id = {r["id"]: r for r in self.evidence["rules"]}
        self.assertEqual(by_id["SMOKING"]["c1_lines"], [12, 13, 14])
        self.assertEqual(by_id["FOREIGN_OBJECT"]["c1_lines"], [5, 13, 14])
        for rid, lines in (("SMOKING", [12, 14]), ("SMOKING", [12, 13, 14, 5]),
                           ("FOREIGN_OBJECT", [5, 14]), ("OPEN_FLAME", [12])):
            obj = copy.deepcopy(self.evidence)
            next(r for r in obj["rules"] if r["id"] == rid)["c1_lines"] = lines
            with self.subTest(rule=rid, lines=lines), self.assertRaisesRegex(
                    ValueError, "CT1_COVERAGE_C1_LEVEL_LOCATION_MISMATCH"):
                coverage._validate_evidence(obj, self.source)

    def test_register_hash_and_bound_source_tamper_fail(self):
        with patch.object(coverage, "EVIDENCE_SHA", "0" * 64), self.assertRaises(ValueError):
            coverage.coverage_report()
        # Even a structurally valid record with a changed C1 checksum cannot
        # attest the actual C1 bytes (test below the whole-register hash gate).
        bad = copy.deepcopy(self.evidence)
        bad["bindings"]["configs/pilot/classification_c1.txt"] = "0" * 64
        with patch.object(coverage, "strict_json", return_value=bad), self.assertRaises(ValueError):
            coverage._load_evidence(self.source)

    def test_static_support_is_not_integrated_readiness(self):
        report = coverage.coverage_report()
        self.assertEqual(report["rule_count"], 22)
        self.assertTrue(all(r["source_status"] == "SOURCE_SUPPORTED_CRITERION" for r in report["rules"]))
        self.assertEqual(set(report["integrated_reachable_rule_ids"]),
                         {"OPEN_FLAME", "SMOKE", "PERSON_COLLAPSE"})
        self.assertEqual(report["integrated_reachable_rule_count"], 3)
        self.assertEqual(report["integrated_reachable_levels"], ["Level01"])
        self.assertEqual(report["integrated_level02_03_reachable"], {"Level02": False, "Level03": False})
        self.assertEqual(report["full_p_coverage"], "BLOCKED_SCIENTIFIC_COVERAGE")
        self.assertEqual(report["execution_grant"], "NOT_ASSESSED")
        self.assertIsNone(report["execution_v1"])

    def test_cabinet_diagnostic_preserves_exact_execution_and_provenance(self):
        raw = raw_f("cabinet_door_open", domain=True)
        before = evaluate_facts(raw, self.registry)
        report = coverage.coverage_report(raw)
        self.assertEqual(report["execution_v1"], asdict(before))
        self.assertEqual(before.hits, ())
        diagnostic, = report["diagnostics"]
        trace = report["execution_v1"]["trace"][diagnostic["trace_index"]]
        self.assertEqual(trace["reason"], "CABINET_OPERATIONAL_EXCEPTION")
        self.assertEqual(diagnostic["status"], "SOURCE_PREMISE_MET_DOMAIN_PENDING")
        self.assertEqual(diagnostic["witness_keys"], ((1, "cabinet_door_open"),))
        self.assertEqual(diagnostic["raw_sha256"], before.raw_sha256)
        self.assertIn("separate cabinet literal-versus-exemption subdecision", diagnostic["meaning"])
        self.assertEqual(evaluate_facts(raw, self.registry), before)

    def test_unknown_cabinet_has_no_premise_met_diagnostic(self):
        report = coverage.coverage_report(raw_f("cabinet_door_open", unknown=True))
        self.assertEqual(report["diagnostics"], [])
        self.assertTrue(any(t["reason"] == "PREMISE_NOT_ESTABLISHED"
                            for t in report["execution_v1"]["trace"]))

    def test_invalid_raw_is_clean_diagnostic_without_execution_or_premise(self):
        for raw in (b"not JSON", b'{"schema_version":1,"schema_version":1}', b"\xff", b" " * 8193):
            with self.subTest(raw=raw[:40]):
                report = coverage.coverage_report(raw)
                self.assertEqual(report["input"]["parse_status"], "INVALID")
                self.assertTrue(report["input"]["error"])
                self.assertIsNone(report["execution_v1"])
                self.assertEqual(report["diagnostics"], [])
                self.assertNotIn("safety_level", report)

    def test_liquid_self_predicted_domain_and_conflict_remain_unresolved(self):
        raw = raw_f("liquid_is_water", "liquid_pooled", domain=True)
        report = coverage.coverage_report(raw)
        self.assertEqual(report["execution_v1"], asdict(evaluate_facts(raw, self.registry)))
        self.assertTrue(any(t["reason"] == "DOMAIN_UNRESOLVED" for t in report["execution_v1"]["trace"]))
        conflict = raw_f("liquid_is_water", "liquid_is_oil", "liquid_pooled", domain=True)
        report = coverage.coverage_report(conflict)
        self.assertEqual(evaluate_facts(conflict, self.registry).hits, ())
        self.assertTrue(any(t["reason"] == "CONFLICT_LIQUID_TYPE" for t in report["execution_v1"]["trace"]))

    def test_report_is_neither_facts_policy_nor_fusion_output(self):
        report = coverage.coverage_report(raw_f("open_flame"))
        raw = json_bytes(report)
        self.assertEqual(parse_facts(raw).status, "INVALID")
        with self.assertRaises(ValueError):
            evaluate_facts(raw, self.registry)
        with self.assertRaises(ValueError):
            evaluate_facts(raw_f("open_flame"), raw)
        self.assertNotIn("safety_level", report)
        self.assertNotIn("hits", report)
        self.assertFalse(hasattr(report, "hits"))
        for bad in (report, json.dumps(report), bytearray(raw)):
            with self.subTest(type=type(bad)), self.assertRaises(TypeError):
                coverage.coverage_report(bad)

    def test_cli_has_no_input_surface_and_prints_diagnostic(self):
        with patch("sys.argv", ["ct1_coverage", "image.jpg"]), self.assertRaises(SystemExit):
            coverage.main()
        with patch("sys.argv", ["ct1_coverage"]), patch("builtins.print") as output:
            coverage.main()
        report = json.loads(output.call_args.args[0])
        self.assertEqual(report["purpose"], "READ_ONLY_DIAGNOSTIC_NOT_PREDICTION")
        self.assertIsNone(report["execution_v1"])


if __name__ == "__main__":
    unittest.main()
