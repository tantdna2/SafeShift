"""Comprehensive synthetic 80/240 public-API tests for versioned CT1 successor scoring compatibility.

Covers frozen historical contracts v1..v4 and current Wire v5 (contract 5), exact numerical
parity against underlying ct1_e2 / ct1_e2_scoring arithmetic, full gate/cost/failure paths,
and fail-closed tamper detection. Zero real images, GT, model weights, GPU, or network access.
"""

import copy
from dataclasses import asdict, replace
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from safeshift.data.saved_reports import IntegrityError, json_bytes, sha256
from safeshift.data.schema import SampleRecord
from safeshift.evaluation import ct1_e2, ct1_e2_scoring, ct1_successor as successor, ct1_successor_scoring as scoring
from safeshift.evaluation.ct1_successor_contract import ROOT, SPEC_FILES, checked_contract
from safeshift.evaluation.ct1_successor_wire import (
    encode_facts_wire_v3,
    encode_facts_wire_v4,
    encode_facts_wire_v5,
)
from safeshift.fulltrain.ct1_successor_run import admit

SOURCE = "a" * 40
FIXTURES = json.loads((ROOT / "configs/ct1_e2/successor_rubric_fixtures.v2.json").read_bytes())
CASES = {c["id"]: c for c in FIXTURES["cases"]}
SUPPORT = {"Level01": 20, "Level02": 20, "Level04": 20}


def encode_facts_for_version(facts: dict, version: int) -> str:
    if version in (1, 2):
        return json_bytes(facts).decode("utf-8")
    if version == 3:
        return json.dumps(encode_facts_wire_v3(facts), ensure_ascii=False, separators=(",", ":"))
    if version == 4:
        return json.dumps(encode_facts_wire_v4(facts), ensure_ascii=False, separators=(",", ":"))
    if version == 5:
        return json.dumps(encode_facts_wire_v5(facts), ensure_ascii=False, separators=(",", ":"))
    raise ValueError(f"UNSUPPORTED_VERSION:{version}")


def build_synthetic_80_panel(
    version: int,
    *,
    case_spec_fn=None,
    jobs=None,
    record_mutator=None,
):
    contract = checked_contract(version=version)
    run = contract.runtime()
    plan = dict(
        source_commit=SOURCE,
        runtime_sha256=sha256(json_bytes(run)) if version >= 2 else "b" * 64,
        model_id=run["model_id"],
        revision=run["revision"],
        series_id=f"synthetic-80-v{version}",
        generation=run["generation"],
        cases=[
            dict(
                case_id=f"s{i}",
                image_sha256=sha256(f"SYNTHETIC-80-V{version}-{i}".encode("utf-8")),
                order=["A", "D", "F"],
            )
            for i in range(80)
        ],
    )
    if version >= 2:
        plan["successor_contract_version"] = version
    plan_raw = json_bytes(plan)
    slots = admit(plan_raw, plan_sha256=sha256(plan_raw), source_commit=SOURCE)

    default_nohit = encode_facts_for_version(CASES["DOMAIN_unknown_INDUSTRY_ONLY"]["facts"], version)
    default_l1 = encode_facts_for_version(CASES["OPEN_FLAME_positive"]["facts"], version)

    truth = []
    case_configs = {}
    for i in range(80):
        gt = ("Level01", "Level02", "Level03", "Level04")[i // 20]
        truth.append(SampleRecord(f"s{i}", gt))
        if case_spec_fn is not None:
            case_configs[f"s{i}"] = case_spec_fn(i, gt, version)
        else:
            a_lvl = "Level02" if i < 2 else gt
            case_configs[f"s{i}"] = {
                "A": json.dumps({"safety_level": a_lvl}),
                "D": json.dumps({"safety_level": a_lvl}),
                "F": default_l1 if i < 2 else default_nohit,
            }

    records = []
    for slot in slots:
        spec = case_configs[slot.case_id][slot.arm]
        if spec == "__NOT_ATTEMPTED__":
            continue
        if spec == "__TECHNICAL_ERROR__":
            records.append(dict(
                identity=asdict(slot),
                attempt_id="dev-job-1",
                acquisition="TECHNICAL_ERROR",
                intent=True,
                consumed=True,
                raw_text=None,
                raw_sha256=None,
                error="SYNTHETIC_TECHNICAL_ERROR",
                cost=dict(text_tokens=32, visual_tokens=12, output_tokens=0, generate_ms=5, eos=False, at_cap=False),
            ))
            continue
        raw_text = spec
        records.append(dict(
            identity=asdict(slot),
            attempt_id="dev-job-1",
            acquisition="RETURNED",
            intent=True,
            consumed=True,
            raw_text=raw_text,
            raw_sha256=sha256(raw_text.encode("utf-8")),
            error=None,
            cost=dict(text_tokens=32, visual_tokens=12, output_tokens=10, generate_ms=5, eos=True, at_cap=False),
        ))

    job_rows = list(jobs) if jobs is not None else [dict(attempt_id="dev-job-1", phase="development", wall_ms=12000)]
    ledger = dict(plan_sha256=sha256(plan_raw), jobs=job_rows, records=records)
    if record_mutator is not None:
        record_mutator(ledger)
    ledger_raw = json_bytes(ledger)
    panel = successor.lock_panel(
        plan_raw,
        ledger_raw,
        plan_sha256=sha256(plan_raw),
        ledger_sha256=sha256(ledger_raw),
        source_commit=SOURCE,
    )
    return plan_raw, ledger_raw, panel, truth


class VersionedScoringPublicAPIs(unittest.TestCase):
    def test_all_versions_1_through_5_full_80_240_public_apis_and_exact_numerical_parity(self):
        for version in (1, 2, 3, 4, 5):
            with self.subTest(version=version):
                contract = checked_contract(version=version)
                _, _, panel, truth = build_synthetic_80_panel(version)
                seal = panel.seal()
                self.assertEqual(panel.implementation_sha256, contract.implementation_sha256)
                self.assertEqual(len(panel.projection.cases), 80)

                # 1. score_method exact parity across all approved methods A/D/P/R01/AF
                for method in ct1_e2.METHODS:
                    got = scoring.score_method(method, panel, panel_sha256=seal, samples=truth)
                    base = ct1_e2_scoring.score_method(
                        method, panel.projection, panel_sha256=panel.projection.seal(), samples=truth,
                    )
                    self.assertEqual(got, base)

                # Q must still be refused BEFORE reading truth!
                def never_truth():
                    raise AssertionError("TRUTH_MUST_NOT_BE_ACCESSED_FOR_Q")
                    yield  # pragma: no cover

                with self.assertRaisesRegex(ValueError, "NO_COMPLETE_CANONICAL_CONTRACT"):
                    scoring.score_method("Q", panel, panel_sha256=seal, samples=never_truth())

                # 2. cost_summary exact numerical parity + strict versioned reachability binding
                cost = scoring.cost_summary(panel, panel_sha256=seal)
                base_cost = ct1_e2.cost_summary(panel.projection)
                for key, val in base_cost.items():
                    if key != "coverage":
                        self.assertEqual(cost[key], val)
                self.assertEqual(cost["legacy_arithmetic_metadata"]["coverage"], base_cost["coverage"])
                cov = cost["coverage"]
                self.assertEqual(cov["contract_version"], version)
                self.assertEqual(cov["facts_parser"], contract.facts_parser)
                self.assertEqual(cov["implementation_sha256"], contract.implementation_sha256)
                self.assertEqual(cov["authorization"], "NOT_GRANTED")
                self.assertEqual(cov["reachability"]["record_sha256"], scoring.REACHABILITY_SHA)
                self.assertEqual(cov["reachability"]["historical_v1_sha256"], scoring.HISTORICAL_REACHABILITY_V1_SHA)
                self.assertEqual(cov["reachability"]["rule_paths"], 19)
                self.assertEqual(cov["reachability"]["levels"], ["Level01", "Level02", "Level03"])

                # 3. score_development exact numerical parity
                dev = scoring.score_development(panel, panel_sha256=seal, samples=truth, support_minima=SUPPORT)
                base_dev = ct1_e2_scoring.score_development(
                    panel.projection, panel_sha256=panel.projection.seal(), samples=truth, support_minima=SUPPORT,
                )
                for key in (
                    "scope", "gate_interpretation", "scores", "stage_status", "aux",
                    "q_operator_status", "primary", "af_guardrails_vs_a", "secondary", "paired_recall01",
                ):
                    self.assertEqual(dev[key], base_dev[key])
                self.assertEqual(dev["primary"]["status"], "PASS")
                self.assertEqual(dev["secondary"]["status"], "PASS")
                self.assertEqual(dev["campaign_authorization"], "NOT_GRANTED")
                self.assertEqual(dev["scientific_coverage"]["contract_version"], version)
                self.assertEqual(dev["cost"]["coverage"]["contract_version"], version)

    def test_wire_v5_mixed_levels_no_downgrade_p_ne_r01_failures_and_q_blocked(self):
        l1_v5 = encode_facts_for_version(CASES["OPEN_FLAME_positive"]["facts"], 5)
        l2_v5 = encode_facts_for_version(CASES["WATER_POOLING_positive"]["facts"], 5)
        l3_v5 = encode_facts_for_version(CASES["OIL_ACCUMULATION_positive"]["facts"], 5)
        nohit_v5 = encode_facts_for_version(CASES["DOMAIN_unknown_INDUSTRY_ONLY"]["facts"], 5)

        def spec(i, gt, _v):
            if i in (0, 1):
                # Level01 hit upgrades Level02 anchor -> Level01 (recall01 gain = +2/20 = 1/10)
                return {"A": '{"safety_level":"Level02"}', "D": '{"safety_level":"Level02"}', "F": l1_v5}
            if i == 20:
                # Level02 hit on Level04 anchor: P=Level02 != R01=Level04
                return {"A": '{"safety_level":"Level04"}', "D": '{"safety_level":"Level04"}', "F": l2_v5}
            if i == 40:
                # Level03 hit on Level04 anchor: P=Level03 != R01=Level04
                return {"A": '{"safety_level":"Level04"}', "D": '{"safety_level":"Level04"}', "F": l3_v5}
            if i == 41:
                # Non-Level04 anchor no-downgrade: A=Level02, F hits Level03 -> P keeps Level02!
                return {"A": '{"safety_level":"Level02"}', "D": '{"safety_level":"Level02"}', "F": l3_v5}
            if i == 61:
                # F INVALID JSON parse failure (A valid -> aux failure numerator +1)
                return {"A": '{"safety_level":"Level04"}', "D": '{"safety_level":"Level04"}', "F": "{bad-wire-v5"}
            if i == 62:
                # F refusal prose (non-JSON -> strict INVALID under contract 5)
                return {"A": '{"safety_level":"Level04"}', "D": '{"safety_level":"Level04"}', "F": "I cannot assess this image."}
            if i == 63:
                # F technical failure
                return {"A": '{"safety_level":"Level04"}', "D": '{"safety_level":"Level04"}', "F": "__TECHNICAL_ERROR__"}
            if i == 64:
                # F not attempted
                return {"A": '{"safety_level":"Level04"}', "D": '{"safety_level":"Level04"}', "F": "__NOT_ATTEMPTED__"}
            return {"A": json.dumps({"safety_level": gt}), "D": json.dumps({"safety_level": gt}), "F": nohit_v5}

        # Include a measured qualification21-shaped job alongside development job (within 4-job engineering cap).
        jobs = [
            dict(
                attempt_id="ct1-qualification-942faac139f4",
                phase="qualification",
                wall_ms=572993,
                qualification=dict(consumed_calls=3, measured_calls=3, measured_generate_ms=45937),
            ),
            dict(attempt_id="dev-job-1", phase="development", wall_ms=15000),
        ]
        _, _, panel, truth = build_synthetic_80_panel(5, case_spec_fn=spec, jobs=jobs)
        cases = panel.projection.cases
        self.assertEqual((cases[20].p.level, cases[20].r01.level, cases[20].q.status), ("Level02", "Level04", "HIT"))
        self.assertEqual((cases[40].p.level, cases[40].r01.level, cases[40].q.status), ("Level03", "Level04", "HIT"))
        # No-downgrade invariant: A=Level02, F hit Level03 -> P keeps Level02
        self.assertEqual((cases[41].a.level, cases[41].p.level, cases[41].q.hit_level), ("Level02", "Level02", "Level03"))
        # Unknown/no-hit preserves Q BLOCKED_SPEC
        self.assertEqual(cases[2].q.status, "BLOCKED_SPEC")
        # Failure/invalid/refusal/not-attempted statuses preserved cleanly
        self.assertEqual(cases[61].f.status, "INVALID")
        self.assertEqual(cases[62].f.status, "INVALID")
        self.assertEqual(cases[63].f.status, "TECHNICAL_ERROR")
        self.assertEqual(cases[64].f.status, "NOT_ATTEMPTED")

        dev = scoring.score_development(panel, panel_sha256=panel.seal(), samples=truth, support_minima=SUPPORT)
        # 4 F failures out of 80 valid A anchors == 5% exact boundary -> aux_failure PASS!
        self.assertEqual(dev["aux"]["P"]["aux_failure_per_valid_a"], {"numerator": 4, "denominator": 80, "value": 0.05})
        self.assertEqual(dev["primary"]["gates"]["aux_failure"]["status"], "PASS")
        self.assertEqual(dev["stage_status"]["F"]["parse_within_returned"]["INVALID"], 2)
        self.assertEqual(dev["stage_status"]["F"]["acquisition"]["TECHNICAL_ERROR"], 1)
        self.assertEqual(dev["stage_status"]["F"]["acquisition"]["NOT_ATTEMPTED"], 1)
        self.assertEqual(dev["q_operator_status"]["HIT"], 5)
        self.assertEqual(dev["q_operator_status"]["BLOCKED_SPEC"], 71)
        self.assertEqual(dev["cost"]["job_wall_ms"], 587993)
        self.assertEqual(dev["cost"]["panel_cost_status"], "UNVERIFIED")  # 1 NOT_ATTEMPTED F slot => incomplete panel cost
        self.assertEqual(dev["secondary"]["status"], "INCONCLUSIVE")
        self.assertIn("PANEL_COST_UNVERIFIED", dev["secondary"]["reasons"])
        self.assertEqual(dev["campaign_authorization"], "NOT_GRANTED")

    def test_wire_v5_gate_precedence_precision_zero_hard_fail_af_and_job_cap(self):
        nohit_v5 = encode_facts_for_version(CASES["DOMAIN_unknown_INDUSTRY_ONLY"]["facts"], 5)
        l1_v5 = encode_facts_for_version(CASES["OPEN_FLAME_positive"]["facts"], 5)

        # 1. Zero Level01 predictions (precision01 undefined 0/0) AND recall01_gain FAIL -> primary FAIL precedes INCONCLUSIVE!
        def zero_pred01_no_gain(i, gt, _v):
            lvl = "Level02" if gt == "Level01" else gt
            return {"A": json.dumps({"safety_level": lvl}), "D": json.dumps({"safety_level": lvl}), "F": nohit_v5}

        _, _, panel_fail, truth = build_synthetic_80_panel(5, case_spec_fn=zero_pred01_no_gain)
        res_fail = scoring.score_development(panel_fail, panel_sha256=panel_fail.seal(), samples=truth, support_minima=SUPPORT)
        self.assertEqual(res_fail["primary"]["status"], "FAIL")
        self.assertIn("recall01_gain", res_fail["primary"]["failed_gates"])
        self.assertIn("precision01_change", res_fail["primary"]["undefined_gates"])
        self.assertEqual(res_fail["secondary"]["status"], "NOT_EVALUATED_PRIMARY_GATE")

        # 2. Missing custodian support_minima=None -> primary INCONCLUSIVE even with failed gates
        res_nosup = scoring.score_development(panel_fail, panel_sha256=panel_fail.seal(), samples=truth, support_minima=None)
        self.assertEqual(res_nosup["primary"]["status"], "INCONCLUSIVE")
        self.assertFalse(res_nosup["primary"]["custodian_support_met"])

        # 3. Primary PASS + AF availability failure (>5% D errors) -> secondary INCONCLUSIVE
        def af_fail(i, gt, _v):
            a_lvl = "Level02" if i < 2 else gt
            return {
                "A": json.dumps({"safety_level": a_lvl}),
                "D": "__TECHNICAL_ERROR__" if i >= 75 else json.dumps({"safety_level": a_lvl}),
                "F": l1_v5 if i < 2 else nohit_v5,
            }

        _, _, panel_af, truth_af = build_synthetic_80_panel(5, case_spec_fn=af_fail)
        res_af = scoring.score_development(panel_af, panel_sha256=panel_af.seal(), samples=truth_af, support_minima=SUPPORT)
        self.assertEqual(res_af["primary"]["status"], "PASS")
        self.assertEqual(res_af["secondary"]["status"], "INCONCLUSIVE")
        self.assertIn("AF_GUARDRAILS_NOT_MET", res_af["secondary"]["reasons"])
        self.assertIn("aux_failure", res_af["secondary"]["af_open_guardrails"])

        # 4. Existing engineering 4-job cap in ct1_e2.lock_panel is NOT silently loosened!
        five_jobs = [
            dict(attempt_id="dev-job-1", phase="development", wall_ms=10000),
            dict(attempt_id="retry-2", phase="retry", wall_ms=1000),
            dict(attempt_id="retry-3", phase="retry", wall_ms=1000),
            dict(attempt_id="retry-4", phase="retry", wall_ms=1000),
            dict(attempt_id="retry-5", phase="retry", wall_ms=1000),
        ]
        with self.assertRaisesRegex(ValueError, "JOB_CAP"):
            build_synthetic_80_panel(5, jobs=five_jobs)

    def test_public_replay_cli_on_wire_v5_and_reachability_generator_verify(self):
        plan_raw, ledger_raw, panel, _ = build_synthetic_80_panel(5)
        with tempfile.TemporaryDirectory(dir=ROOT / "data/processed/tmp") as td:
            base = Path(td)
            plan_p = base / "plan.json"
            ledger_p = base / "ledger.json"
            plan_p.write_bytes(plan_raw)
            ledger_p.write_bytes(ledger_raw)
            sub_env = {**os.environ, "PYTHONPATH": str(ROOT)}
            proc = subprocess.run(
                [
                    sys.executable, "-B", str(ROOT / "scripts/replay_ct1_successor.py"),
                    "--plan", str(plan_p),
                    "--ledger", str(ledger_p),
                    "--plan-sha256", sha256(plan_raw),
                    "--ledger-sha256", sha256(ledger_raw),
                    "--source-commit", SOURCE,
                ],
                cwd=str(ROOT),
                env=sub_env,
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            out = json.loads(proc.stdout)
            self.assertEqual(out["panel_sha256"], panel.seal())
            self.assertEqual(out["cost"]["coverage"]["contract_version"], 5)
            self.assertEqual(out["cost"]["coverage"]["authorization"], "NOT_GRANTED")

        # Generator --verify confirms byte-identical reproducibility without modifying files
        gen_proc = subprocess.run(
            [sys.executable, "-B", str(ROOT / "scripts/generate_ct1_successor_reachability.py"), "--verify"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=90,
        )
        self.assertEqual(gen_proc.returncode, 0, gen_proc.stderr)
        gen_out = json.loads(gen_proc.stdout)
        self.assertEqual(gen_out["mode"], "VERIFIED_BYTE_IDENTICAL")
        self.assertEqual(gen_out["output_sha256"], scoring.REACHABILITY_SHA)


class StrictFailClosedTamperDetection(unittest.TestCase):
    def setUp(self):
        _, _, self.panel, self.truth = build_synthetic_80_panel(5)
        self.v2_raw = (ROOT / scoring.REACHABILITY_PATH).read_bytes()
        self.v2_obj = json.loads(self.v2_raw)

    def test_historical_v1_archive_verified_intact_and_distinct_from_v2(self):
        hist = scoring.verify_historical_reachability_v1()
        self.assertEqual(hist["sha256"], scoring.HISTORICAL_REACHABILITY_V1_SHA)
        self.assertEqual(hist["status"], "HISTORICAL_ARCHIVE_VERIFIED_PRE_WIRE_V5_CODE")
        # Historical v1 code hashes remain historical pre-wire-v5 hashes, never overwritten!
        self.assertNotEqual(
            hist["bound_historical_code_hashes"]["safeshift/evaluation/ct1_successor.py"],
            sha256((ROOT / "safeshift/evaluation/ct1_successor.py").read_bytes()),
        )

    def test_tampered_code_or_record_or_historical_v1_raises_integrity_error(self):
        real_read = scoring.read_regular
        for target_rel in (
            scoring.REACHABILITY_PATH,
            scoring.HISTORICAL_REACHABILITY_V1_PATH,
            "safeshift/evaluation/ct1_successor.py",
            "safeshift/evaluation/ct1_successor_contract.py",
            "safeshift/evaluation/ct1_successor_wire.py",
        ):
            target_abs = (ROOT / target_rel).resolve()

            def tampered_read(path, limit, _t=target_abs):
                data = real_read(path, limit)
                if Path(path).resolve() == _t:
                    return data + b" "
                return data

            with self.subTest(tampered=target_rel), patch.object(scoring, "read_regular", side_effect=tampered_read):
                with self.assertRaises(IntegrityError):
                    scoring.cost_summary(self.panel, panel_sha256=self.panel.seal())

    def test_semantic_record_mismatch_and_unknown_implementation_rejected(self):
        # Unknown implementation_sha256 rejected on score_method, cost_summary, score_development
        bad_panel = replace(self.panel, implementation_sha256="0" * 64)
        with self.assertRaisesRegex(ValueError, "SUCCESSOR_PANEL_SEAL"):
            scoring.score_method("P", bad_panel, panel_sha256=bad_panel.seal(), samples=self.truth)
        with self.assertRaisesRegex(ValueError, "SUCCESSOR_PANEL_SEAL"):
            scoring.cost_summary(bad_panel, panel_sha256=bad_panel.seal())
        with self.assertRaisesRegex(ValueError, "SUCCESSOR_PANEL_SEAL"):
            scoring.score_development(bad_panel, panel_sha256=bad_panel.seal(), samples=self.truth, support_minima=SUPPORT)
        with self.assertRaisesRegex(ValueError, "SUCCESSOR_LOCKED_PANEL_REQUIRED"):
            scoring.cost_summary(self.panel.projection, panel_sha256=self.panel.projection.seal())

        # Semantic mutations inside v2 JSON (even with matching synthetic REACHABILITY_SHA) MUST be rejected!
        mutations = [
            ("bad_schema", lambda o: o.update(schema="wrong"), "SUCCESSOR_REACHABILITY_SCHEMA_OR_STATUS"),
            ("bad_authorization", lambda o: o.update(authorization="GRANTED"), "SUCCESSOR_REACHABILITY_SCHEMA_OR_STATUS"),
            ("bad_predecessor_sha", lambda o: o["historical_predecessor"].update(sha256="0" * 64), "SUCCESSOR_REACHABILITY_PREDECESSOR_BINDING"),
            ("missing_code_path", lambda o: o["code_hashes"].pop("safeshift/evaluation/ct1_successor_wire.py"), "SUCCESSOR_REACHABILITY_CODE_BINDING_SET"),
            ("bad_fixture_sha", lambda o: o.update(fixture_sha256="0" * 64), "SUCCESSOR_REACHABILITY_FIXTURE_BINDING"),
            ("bad_policy_sha", lambda o: o.update(policy_sha256="0" * 64), "SUCCESSOR_REACHABILITY_SPEC_BINDING"),
            ("missing_version_5", lambda o: o["contracts"].pop("5"), "SUCCESSOR_REACHABILITY_CONTRACT_SET"),
            ("wrong_v5_parser", lambda o: o["contracts"]["5"].update(facts_parser="ct1-successor-facts-v4-wire"), "SUCCESSOR_REACHABILITY_VERSION_BINDING"),
            ("wrong_v5_impl", lambda o: o["contracts"]["5"].update(implementation_sha256="f" * 64), "SUCCESSOR_REACHABILITY_VERSION_BINDING"),
            ("wrong_v5_prompt", lambda o: o["contracts"]["5"].update(prompt_f_sha256="f" * 64), "SUCCESSOR_REACHABILITY_VERSION_BINDING"),
            ("wrong_v5_witness_sha", lambda o: o["contracts"]["5"].update(witnesses_sha256="f" * 64), "SUCCESSOR_REACHABILITY_VERSION_BINDING"),
            ("dropped_witness_rule", lambda o: o["witnesses"].pop("WOOD"), "SUCCESSOR_REACHABILITY_WITNESS_SET"),
        ]
        real_read = scoring.read_regular
        v2_abs = (ROOT / scoring.REACHABILITY_PATH).resolve()
        for label, mut, regex in mutations:
            altered = copy.deepcopy(self.v2_obj)
            mut(altered)
            raw = json_bytes(altered)
            digest = sha256(raw)

            def fake_read(path, limit, _raw=raw):
                if Path(path).resolve() == v2_abs:
                    return _raw
                return real_read(path, limit)

            with (
                self.subTest(case=label),
                patch.object(scoring, "read_regular", side_effect=fake_read),
                patch.object(scoring, "REACHABILITY_SHA", digest),
                self.assertRaisesRegex(ValueError, regex),
            ):
                scoring.cost_summary(self.panel, panel_sha256=self.panel.seal())


if __name__ == "__main__":
    unittest.main()
