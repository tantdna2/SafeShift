"""Comprehensive synthetic 80/240 public-API tests for versioned CT1 successor scoring (R2 / F1-F5).

Covers:
  - Frozen historical contracts v1..v4 and current Wire v5 (contract 5) full 80/240 public APIs,
    exact numerical parity against ct1_e2 / ct1_e2_scoring and exact-Fraction hand oracle.
  - F1 strict coherent panel-contract validation across all 4 public APIs.
  - F2 + F3 real on-disk standalone capsule tamper detection (zero read/hash mocks, no .git,
    no pre-existing data/processed/tmp).
  - F4 exact int (no bool/float) and all-5-entry semantic validation (separately labeled rehash tests).
  - F5 generator full-proof mutation tests (canonical round-trip, non-HIT trace/domain parity,
    expected oracles, and 13 parse_invalid_cases + mechanical wire invalid mirrors).

Zero real images, GT, visual review, model weights, GPU, or network access.
"""

import copy
from dataclasses import asdict, replace
from fractions import Fraction
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from safeshift.data.saved_reports import IntegrityError, json_bytes, sha256
from safeshift.data.schema import SampleRecord
from safeshift.evaluation import ct1_e2, ct1_e2_scoring, ct1_successor as successor, ct1_successor_scoring as scoring
from safeshift.evaluation.ct1_successor_contract import ROOT, checked_contract
from safeshift.evaluation.ct1_successor_wire import (
    encode_facts_wire_v3,
    encode_facts_wire_v4,
    encode_facts_wire_v5,
)
from safeshift.fulltrain.ct1_successor_run import admit
from scripts import generate_ct1_successor_reachability as gen_reach

SOURCE = "a" * 40
FIXTURES = json.loads((ROOT / "configs/ct1_e2/successor_rubric_fixtures.v2.json").read_bytes())
CASES = {c["id"]: c for c in FIXTURES["cases"]}
SUPPORT = {"Level01": 20, "Level02": 20, "Level04": 20}


def _portable_tempdir(prefix="ct1-scoring-"):
    """Create a temporary directory portably without assuming data/processed/tmp pre-exists."""
    for env_key in ("TMPDIR", "TEMP", "TMP"):
        env_val = os.environ.get(env_key)
        if env_val:
            base = Path(env_val)
            try:
                base.mkdir(parents=True, exist_ok=True)
                return tempfile.TemporaryDirectory(prefix=prefix, dir=base)
            except OSError:
                pass
    local_tmp = ROOT / "data" / "processed" / "tmp"
    local_tmp.mkdir(parents=True, exist_ok=True)
    return tempfile.TemporaryDirectory(prefix=prefix, dir=local_tmp)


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


def _copy_standalone_capsule(dest: Path) -> None:
    """Copy minimal standalone CPU scoring capsule (no .git, no data/processed)."""
    for rel_dir in ("safeshift", "configs", "scripts"):
        shutil.copytree(
            ROOT / rel_dir,
            dest / rel_dir,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
    doc_rel = Path("docs/research")
    (dest / doc_rel).mkdir(parents=True, exist_ok=True)
    for md in (ROOT / doc_rel).glob("*.md"):
        shutil.copy2(md, dest / doc_rel / md.name)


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

                # 2. cost_summary exact numerical parity + strict versioned reachability v3 binding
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
                self.assertEqual(cov["reachability"]["schema"], scoring.REACHABILITY_SCHEMA)
                self.assertEqual(cov["reachability"]["record_sha256"], scoring.REACHABILITY_SHA)
                self.assertEqual(cov["reachability"]["historical_v1_sha256"], scoring.HISTORICAL_REACHABILITY_V1_SHA)
                self.assertEqual(cov["reachability"]["prior_v2_sha256"], scoring.PRIOR_REACHABILITY_V2_SHA)
                self.assertEqual(cov["reachability"]["rule_paths"], 19)
                self.assertEqual(cov["reachability"]["total_rules_traced"], 22)
                self.assertEqual(cov["reachability"]["valid_packets"], 137)
                self.assertEqual(cov["reachability"]["invalid_packets"], 13)
                self.assertEqual(cov["reachability"]["levels"], ["Level01", "Level02", "Level03"])

                # 3. score_development exact numerical parity + independent exact-Fraction hand oracle
                dev = scoring.score_development(panel, panel_sha256=seal, samples=truth, support_minima=SUPPORT)
                base_dev = ct1_e2_scoring.score_development(
                    panel.projection, panel_sha256=panel.projection.seal(), samples=truth, support_minima=SUPPORT,
                )
                for key in (
                    "scope", "gate_interpretation", "scores", "stage_status", "aux",
                    "q_operator_status", "primary", "af_guardrails_vs_a", "secondary", "paired_recall01",
                ):
                    self.assertEqual(dev[key], base_dev[key])
                # Independent hand-oracle checks: A has 18/20 Level01 recall, P has 20/20, gain = 1/10 exact.
                self.assertEqual(dev["scores"]["A"]["per_class"]["Level01"]["recall"], {"numerator": 18, "denominator": 20, "value": 0.9})
                self.assertEqual(dev["scores"]["P"]["per_class"]["Level01"]["recall"], {"numerator": 20, "denominator": 20, "value": 1.0})
                self.assertEqual(dev["primary"]["gates"]["recall01_gain"]["value"], str(Fraction(1, 10)))
                self.assertEqual(dev["paired_recall01"]["P-A"]["gain"], 2)
                self.assertEqual(dev["paired_recall01"]["P-A"]["loss"], 0)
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
                return {"A": '{"safety_level":"Level02"}', "D": '{"safety_level":"Level02"}', "F": l1_v5}
            if i == 20:
                return {"A": '{"safety_level":"Level04"}', "D": '{"safety_level":"Level04"}', "F": l2_v5}
            if i == 40:
                return {"A": '{"safety_level":"Level04"}', "D": '{"safety_level":"Level04"}', "F": l3_v5}
            if i == 41:
                return {"A": '{"safety_level":"Level02"}', "D": '{"safety_level":"Level02"}', "F": l3_v5}
            if i == 61:
                return {"A": '{"safety_level":"Level04"}', "D": '{"safety_level":"Level04"}', "F": "{bad-wire-v5"}
            if i == 62:
                return {"A": '{"safety_level":"Level04"}', "D": '{"safety_level":"Level04"}', "F": "I cannot assess this image."}
            if i == 63:
                return {"A": '{"safety_level":"Level04"}', "D": '{"safety_level":"Level04"}', "F": "__TECHNICAL_ERROR__"}
            if i == 64:
                return {"A": '{"safety_level":"Level04"}', "D": '{"safety_level":"Level04"}', "F": "__NOT_ATTEMPTED__"}
            return {"A": json.dumps({"safety_level": gt}), "D": json.dumps({"safety_level": gt}), "F": nohit_v5}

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
        self.assertEqual((cases[41].a.level, cases[41].p.level, cases[41].q.hit_level), ("Level02", "Level02", "Level03"))
        self.assertEqual(cases[2].q.status, "BLOCKED_SPEC")
        self.assertEqual((cases[61].f.status, cases[62].f.status, cases[63].f.status, cases[64].f.status),
                         ("INVALID", "INVALID", "TECHNICAL_ERROR", "NOT_ATTEMPTED"))

        dev = scoring.score_development(panel, panel_sha256=panel.seal(), samples=truth, support_minima=SUPPORT)
        self.assertEqual(dev["aux"]["P"]["aux_failure_per_valid_a"], {"numerator": 4, "denominator": 80, "value": 0.05})
        self.assertEqual(dev["primary"]["gates"]["aux_failure"]["status"], "PASS")
        self.assertEqual(dev["stage_status"]["F"]["parse_within_returned"]["INVALID"], 2)
        self.assertEqual(dev["stage_status"]["F"]["acquisition"]["TECHNICAL_ERROR"], 1)
        self.assertEqual(dev["stage_status"]["F"]["acquisition"]["NOT_ATTEMPTED"], 1)
        self.assertEqual(dev["q_operator_status"]["HIT"], 5)
        self.assertEqual(dev["q_operator_status"]["BLOCKED_SPEC"], 71)
        self.assertEqual(dev["cost"]["job_wall_ms"], 587993)
        self.assertEqual(dev["cost"]["panel_cost_status"], "UNVERIFIED")
        self.assertEqual(dev["secondary"]["status"], "INCONCLUSIVE")
        self.assertIn("PANEL_COST_UNVERIFIED", dev["secondary"]["reasons"])
        self.assertEqual(dev["campaign_authorization"], "NOT_GRANTED")

    def test_wire_v5_gate_precedence_precision_zero_hard_fail_af_and_job_cap(self):
        nohit_v5 = encode_facts_for_version(CASES["DOMAIN_unknown_INDUSTRY_ONLY"]["facts"], 5)
        l1_v5 = encode_facts_for_version(CASES["OPEN_FLAME_positive"]["facts"], 5)

        def zero_pred01_no_gain(i, gt, _v):
            lvl = "Level02" if gt == "Level01" else gt
            return {"A": json.dumps({"safety_level": lvl}), "D": json.dumps({"safety_level": lvl}), "F": nohit_v5}

        _, _, panel_fail, truth = build_synthetic_80_panel(5, case_spec_fn=zero_pred01_no_gain)
        res_fail = scoring.score_development(panel_fail, panel_sha256=panel_fail.seal(), samples=truth, support_minima=SUPPORT)
        self.assertEqual(res_fail["primary"]["status"], "FAIL")
        self.assertIn("recall01_gain", res_fail["primary"]["failed_gates"])
        self.assertIn("precision01_change", res_fail["primary"]["undefined_gates"])
        self.assertEqual(res_fail["secondary"]["status"], "NOT_EVALUATED_PRIMARY_GATE")

        res_nosup = scoring.score_development(panel_fail, panel_sha256=panel_fail.seal(), samples=truth, support_minima=None)
        self.assertEqual(res_nosup["primary"]["status"], "INCONCLUSIVE")
        self.assertFalse(res_nosup["primary"]["custodian_support_met"])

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
        with _portable_tempdir(prefix="ct1-replay-cli-") as td:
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
                timeout=180,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            out = json.loads(proc.stdout)
            self.assertEqual(out["panel_sha256"], panel.seal())
            self.assertEqual(out["cost"]["coverage"]["contract_version"], 5)
            self.assertEqual(out["cost"]["coverage"]["authorization"], "NOT_GRANTED")

        gen_proc = subprocess.run(
            [sys.executable, "-B", str(ROOT / "scripts/generate_ct1_successor_reachability.py"), "--verify"],
            cwd=str(ROOT),
            env={**os.environ, "PYTHONPATH": str(ROOT)},
            capture_output=True,
            text=True,
            timeout=360,
        )
        self.assertEqual(gen_proc.returncode, 0, gen_proc.stderr)
        gen_out = json.loads(gen_proc.stdout)
        self.assertEqual(gen_out["mode"], "VERIFIED_BYTE_IDENTICAL")
        self.assertEqual(gen_out["output_sha256"], scoring.REACHABILITY_SHA)


class F1StrictPanelAdmissionTests(unittest.TestCase):
    def setUp(self):
        _, _, self.panel_v1, self.truth_v1 = build_synthetic_80_panel(1)
        _, _, self.panel_v5, self.truth_v5 = build_synthetic_80_panel(5)

    def _assert_all_four_apis_reject(self, bad_panel, truth, seal=None):
        s = bad_panel.seal() if seal is None else seal
        with self.assertRaises(ValueError):
            scoring.coverage(bad_panel)
        with self.assertRaises(ValueError):
            scoring.cost_summary(bad_panel, panel_sha256=s)
        with self.assertRaises(ValueError):
            scoring.score_development(bad_panel, panel_sha256=s, samples=truth, support_minima=SUPPORT)
        with self.assertRaises(ValueError):
            scoring.score_method("P", bad_panel, panel_sha256=s, samples=truth)

    def test_f1_rejects_mixed_contract_five_jobs_empty_evidence_short_and_corrupt_panels(self):
        # 1. v1 projection + v1 evidence stamped as v5 implementation (self-sealed!)
        mixed_v1_as_v5 = successor.LockedSuccessorPanel(
            projection=self.panel_v1.projection,
            evidence=self.panel_v1.evidence,
            implementation_sha256=self.panel_v5.implementation_sha256,
        )
        self._assert_all_four_apis_reject(mixed_v1_as_v5, self.truth_v1)

        # 2. Mixed 40 v1 cases + 40 v5 cases with v5 implementation (self-sealed!)
        mixed_proj = replace(
            self.panel_v5.projection,
            cases=self.panel_v1.projection.cases[:40] + self.panel_v5.projection.cases[40:],
        )
        mixed_slots = successor.LockedSuccessorPanel(
            projection=mixed_proj,
            evidence=self.panel_v1.evidence[:40] + self.panel_v5.evidence[40:],
            implementation_sha256=self.panel_v5.implementation_sha256,
        )
        self._assert_all_four_apis_reject(mixed_slots, self.truth_v5)

        # 3. 5 jobs > MAX_JOBS=4 (self-sealed!)
        five_jobs = self.panel_v5.projection.jobs + tuple(
            ct1_e2.Job(f"extra-{k}", "retry", 1000) for k in range(4)
        )
        five_jobs_panel = successor.LockedSuccessorPanel(
            projection=replace(self.panel_v5.projection, jobs=five_jobs),
            evidence=self.panel_v5.evidence,
            implementation_sha256=self.panel_v5.implementation_sha256,
        )
        self._assert_all_four_apis_reject(five_jobs_panel, self.truth_v5)

        # 4. Empty evidence tuple (self-sealed!)
        empty_ev = successor.LockedSuccessorPanel(
            projection=self.panel_v5.projection,
            evidence=(),
            implementation_sha256=self.panel_v5.implementation_sha256,
        )
        self._assert_all_four_apis_reject(empty_ev, self.truth_v5)

        # 5. Short 79-case panel (self-sealed!)
        short79 = successor.LockedSuccessorPanel(
            projection=replace(self.panel_v5.projection, cases=self.panel_v5.projection.cases[:79]),
            evidence=self.panel_v5.evidence[:79],
            implementation_sha256=self.panel_v5.implementation_sha256,
        )
        self._assert_all_four_apis_reject(short79, self.truth_v5[:79])

        # 6. Contradictory evidence (None for RETURNED F slot, or wrong status/raw_sha256)
        none_ev_0 = (("s0", None),) + self.panel_v5.evidence[1:]
        self._assert_all_four_apis_reject(
            replace(self.panel_v5, evidence=none_ev_0), self.truth_v5,
        )
        bad_ev_0 = (("s0", replace(self.panel_v5.evidence[0][1], status="INVALID", facts=None)),) + self.panel_v5.evidence[1:]
        self._assert_all_four_apis_reject(
            replace(self.panel_v5, evidence=bad_ev_0), self.truth_v5,
        )

        # 7. Corrupt derived outcome P (forged upgrade/downgrade inconsistent with A and F evidence!)
        bad_case_0 = replace(self.panel_v5.projection.cases[0], p=ct1_e2.Outcome("SUCCESS", "Level04", "FORGED", self.panel_v5.projection.cases[0].a.raw_sha256))
        forged_p = replace(
            self.panel_v5,
            projection=replace(self.panel_v5.projection, cases=(bad_case_0,) + self.panel_v5.projection.cases[1:]),
        )
        self._assert_all_four_apis_reject(forged_p, self.truth_v5)

        # 8. Corrupt serial wall budget (job wall_ms=1 < sum of generate_ms!)
        bad_wall_jobs = (replace(self.panel_v5.projection.jobs[0], wall_ms=1),)
        bad_wall = replace(
            self.panel_v5,
            projection=replace(self.panel_v5.projection, jobs=bad_wall_jobs),
        )
        self._assert_all_four_apis_reject(bad_wall, self.truth_v5)

        # 9. Wrong seal types / non-LockedSuccessorPanel
        for bad_seal in (True, 1.0, None, "0" * 64):
            with self.assertRaisesRegex(ValueError, "SUCCESSOR_PANEL_SEAL"):
                scoring.cost_summary(self.panel_v5, panel_sha256=bad_seal)
            with self.assertRaisesRegex(ValueError, "SUCCESSOR_PANEL_SEAL"):
                scoring.score_method("P", self.panel_v5, panel_sha256=bad_seal, samples=self.truth_v5)
            with self.assertRaisesRegex(ValueError, "SUCCESSOR_PANEL_SEAL"):
                scoring.score_development(self.panel_v5, panel_sha256=bad_seal, samples=self.truth_v5, support_minima=SUPPORT)
        with self.assertRaisesRegex(ValueError, "SUCCESSOR_LOCKED_PANEL_REQUIRED"):
            scoring.cost_summary(self.panel_v5.projection, panel_sha256=self.panel_v5.projection.seal())


class RealOnDiskStandaloneCapsuleTests(unittest.TestCase):
    """F2 + F3 real on-disk standalone capsule checks (ZERO mocks for read_regular or REACHABILITY_SHA)."""

    def test_clean_standalone_capsule_positive_and_real_on_disk_tamper_all_4_apis(self):
        with _portable_tempdir(prefix="ct1-capsule-") as td:
            capsule = Path(td) / "capsule"
            _copy_standalone_capsule(capsule)
            self.assertFalse((capsule / ".git").exists())
            self.assertFalse((capsule / "data/processed/tmp").exists())

            base_env = {
                **os.environ,
                "PYTHONDONTWRITEBYTECODE": "1",
                "PYTHONPATH": str(capsule),
                "TEMP": td,
                "TMP": td,
                "TMPDIR": td,
            }

            # 1. Positive standalone capsule check: generator --verify with NO .git
            gv = subprocess.run(
                [sys.executable, "-B", str(capsule / "scripts/generate_ct1_successor_reachability.py"), "--verify"],
                cwd=str(capsule),
                env=base_env,
                capture_output=True,
                text=True,
                timeout=360,
            )
            self.assertEqual(gv.returncode, 0, gv.stderr)
            self.assertEqual(json.loads(gv.stdout)["mode"], "VERIFIED_BYTE_IDENTICAL")

            # 2. Real on-disk tamper matrix across ALL 4 public APIs (zero mocks, fresh process!)
            probe_code = r'''
import json, sys
from dataclasses import asdict
from pathlib import Path
from safeshift.data.saved_reports import json_bytes, sha256
from safeshift.data.schema import SampleRecord
from safeshift.evaluation import ct1_successor, ct1_successor_contract, ct1_successor_scoring, ct1_successor_wire
from safeshift.fulltrain.ct1_successor_run import admit

ROOT = ct1_successor_contract.ROOT
CASES = {c["id"]: c for c in json.loads((ROOT / "configs/ct1_e2/successor_rubric_fixtures.v2.json").read_bytes())["cases"]}
SUPPORT = {"Level01": 20, "Level02": 20, "Level04": 20}
SOURCE = "a" * 40
c = ct1_successor_contract.checked_contract(version=5)
r = c.runtime()
plan = dict(source_commit=SOURCE, runtime_sha256=sha256(json_bytes(r)), successor_contract_version=5,
            model_id=r["model_id"], revision=r["revision"], series_id="capsule-v5",
            generation=r["generation"],
            cases=[dict(case_id=f"s{i}", image_sha256=sha256(f"CAP-{i}".encode()), order=["A","D","F"]) for i in range(80)])
pr = json_bytes(plan)
slots = admit(pr, plan_sha256=sha256(pr), source_commit=SOURCE)
nohit = json.dumps(ct1_successor_wire.encode_facts_wire_v5(CASES["DOMAIN_unknown_INDUSTRY_ONLY"]["facts"]), ensure_ascii=False, separators=(",", ":"))
l1 = json.dumps(ct1_successor_wire.encode_facts_wire_v5(CASES["OPEN_FLAME_positive"]["facts"]), ensure_ascii=False, separators=(",", ":"))
truth = [SampleRecord(f"s{i}", ("Level01","Level02","Level03","Level04")[i//20]) for i in range(80)]
recs = []
for s in slots:
    i = int(s.case_id[1:]); gt = ("Level01","Level02","Level03","Level04")[i//20]
    a_lvl = "Level02" if i < 2 else gt
    txt = (l1 if i < 2 else nohit) if s.arm == "F" else json.dumps({"safety_level": a_lvl})
    recs.append(dict(identity=asdict(s), attempt_id="dev-job-1", acquisition="RETURNED", intent=True, consumed=True,
                     raw_text=txt, raw_sha256=sha256(txt.encode()), error=None,
                     cost=dict(text_tokens=32, visual_tokens=12, output_tokens=10, generate_ms=5, eos=True, at_cap=False)))
lr = json_bytes(dict(plan_sha256=sha256(pr), jobs=[dict(attempt_id="dev-job-1", phase="development", wall_ms=12000)], records=recs))
panel = ct1_successor.lock_panel(pr, lr, plan_sha256=sha256(pr), ledger_sha256=sha256(lr), source_commit=SOURCE)
seal = panel.seal()

# Positive check first in clean capsule
assert ct1_successor_scoring.coverage(panel)["contract_version"] == 5
assert ct1_successor_scoring.cost_summary(panel, panel_sha256=seal)["panel_cost_status"] == "WITHIN_CAP"
assert ct1_successor_scoring.score_development(panel, panel_sha256=seal, samples=truth, support_minima=SUPPORT)["primary"]["status"] == "PASS"
assert ct1_successor_scoring.score_method("P", panel, panel_sha256=seal, samples=truth)["valid_label_rate"]["value"] == 1.0

# Real on-disk tamper check for all 6 bound files across all 4 APIs
targets = json.loads(sys.argv[1])
out = {}
for rel in targets:
    p = ROOT / rel
    orig = p.read_bytes()
    try:
        p.write_bytes(orig + (b"\n" if rel.endswith(".py") else b" "))
        row = {}
        for api, fn in (
            ("coverage", lambda: ct1_successor_scoring.coverage(panel)),
            ("cost_summary", lambda: ct1_successor_scoring.cost_summary(panel, panel_sha256=seal)),
            ("score_development", lambda: ct1_successor_scoring.score_development(panel, panel_sha256=seal, samples=truth, support_minima=SUPPORT)),
            ("score_method_P", lambda: ct1_successor_scoring.score_method("P", panel, panel_sha256=seal, samples=truth)),
        ):
            try:
                fn()
                row[api] = "BYPASSED"
            except Exception as e:
                row[api] = type(e).__name__
        out[rel] = row
    finally:
        p.write_bytes(orig)
print(json.dumps(out))
'''
            targets = [
                "safeshift/evaluation/ct1_successor.py",
                "safeshift/evaluation/ct1_successor_contract.py",
                "safeshift/evaluation/ct1_successor_wire.py",
                "configs/ct1_e2/successor_cpu_reachability.v3.json",
                "configs/ct1_e2/successor_cpu_reachability.v2.json",
                "configs/ct1_e2/successor_cpu_reachability.v1.json",
            ]
            proc = subprocess.run(
                [sys.executable, "-B", "-c", probe_code, json.dumps(targets)],
                cwd=str(capsule),
                env=base_env,
                capture_output=True,
                text=True,
                timeout=360,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            matrix = json.loads(proc.stdout)
            for rel in targets:
                for api in ("coverage", "cost_summary", "score_development", "score_method_P"):
                    with self.subTest(tampered=rel, api=api):
                        self.assertEqual(matrix[rel][api], "IntegrityError")


class SemanticValidationRehashTests(unittest.TestCase):
    """F4 post-hash semantic validation tests (mocks binding SHA ONLY to reach post-hash checks;
    distinct from real on-disk threat model tested in RealOnDiskStandaloneCapsuleTests).
    """

    def setUp(self):
        _, _, self.panel_v1, self.truth_v1 = build_synthetic_80_panel(1)
        _, _, self.panel_v5, self.truth_v5 = build_synthetic_80_panel(5)
        self.v3_obj = json.loads((ROOT / scoring.REACHABILITY_PATH).read_bytes())
        self.v1_obj = json.loads((ROOT / scoring.HISTORICAL_REACHABILITY_V1_PATH).read_bytes())

    def test_historical_v1_archive_intact_and_rejects_bool_float_counts(self):
        hist = scoring.verify_historical_reachability_v1()
        self.assertEqual(hist["sha256"], scoring.HISTORICAL_REACHABILITY_V1_SHA)
        self.assertEqual(hist["status"], "HISTORICAL_ARCHIVE_VERIFIED_PRE_WIRE_V5_CODE")
        self.assertNotEqual(
            hist["bound_historical_code_hashes"]["safeshift/evaluation/ct1_successor.py"],
            sha256((ROOT / "safeshift/evaluation/ct1_successor.py").read_bytes()),
        )
        # Rehash check for bool/float confusion in historical v1 record
        v1_abs = (ROOT / scoring.HISTORICAL_REACHABILITY_V1_PATH).resolve()
        real_read = scoring.read_regular
        for label, mut in (
            ("v1_rule_paths_float", lambda o: o.update(rule_paths=19.0)),
            ("v1_valid_packets_float", lambda o: o.update(valid_packets=137.0)),
            ("v1_rule_paths_bool", lambda o: o.update(rule_paths=True)),
        ):
            altered = copy.deepcopy(self.v1_obj)
            mut(altered)
            raw = json_bytes(altered)
            digest = sha256(raw)

            def fake_read(path, limit, _raw=raw):
                return _raw if Path(path).resolve() == v1_abs else real_read(path, limit)

            with (
                self.subTest(case=label),
                patch.object(scoring, "read_regular", side_effect=fake_read),
                patch.object(scoring, "HISTORICAL_REACHABILITY_V1_SHA", digest),
                self.assertRaisesRegex(ValueError, "SUCCESSOR_HISTORICAL_V1_REACHABILITY_INVALID"),
            ):
                scoring.verify_historical_reachability_v1()

    def test_f4_exact_int_and_all_five_entries_validated_regardless_of_dispatched_version(self):
        mutations = [
            # bool/float confusion (F4)
            ("entry_v1_version_bool_true", self.panel_v1, lambda o: o["contracts"]["1"].update(version=True), "SUCCESSOR_REACHABILITY_VERSION_BINDING"),
            ("entry_v1_version_float_1_0", self.panel_v1, lambda o: o["contracts"]["1"].update(version=1.0), "SUCCESSOR_REACHABILITY_VERSION_BINDING"),
            ("entry_v5_valid_packets_float", self.panel_v5, lambda o: o["contracts"]["5"].update(valid_packets=137.0), "SUCCESSOR_REACHABILITY_VERSION_BINDING"),
            ("entry_v5_rule_paths_float", self.panel_v5, lambda o: o["contracts"]["5"].update(rule_paths=19.0), "SUCCESSOR_REACHABILITY_VERSION_BINDING"),
            ("entry_v5_invalid_packets_float", self.panel_v5, lambda o: o["contracts"]["5"].update(invalid_packets=13.0), "SUCCESSOR_REACHABILITY_VERSION_BINDING"),
            ("entry_v5_total_rules_float", self.panel_v5, lambda o: o["contracts"]["5"].update(total_rules_traced=22.0), "SUCCESSOR_REACHABILITY_VERSION_BINDING"),
            ("top_valid_packets_float", self.panel_v5, lambda o: o.update(valid_packets=137.0), "SUCCESSOR_REACHABILITY_TOP_INVARIANTS"),
            ("top_rule_paths_float", self.panel_v5, lambda o: o.update(rule_paths=19.0), "SUCCESSOR_REACHABILITY_TOP_INVARIANTS"),
            ("top_invalid_packets_float", self.panel_v5, lambda o: o.update(invalid_packets=13.0), "SUCCESSOR_REACHABILITY_TOP_INVARIANTS"),
            # Non-dispatched contract corruption MUST fail even when scoring v5 or v1!
            ("corrupt_v1_parser_while_scoring_v5", self.panel_v5, lambda o: o["contracts"]["1"].update(facts_parser="CORRUPTED"), "SUCCESSOR_REACHABILITY_VERSION_BINDING"),
            ("corrupt_v3_prompt_while_scoring_v5", self.panel_v5, lambda o: o["contracts"]["3"].update(prompt_f_sha256="f" * 64), "SUCCESSOR_REACHABILITY_VERSION_BINDING"),
            ("corrupt_v5_impl_while_scoring_v1", self.panel_v1, lambda o: o["contracts"]["5"].update(implementation_sha256="f" * 64), "SUCCESSOR_REACHABILITY_VERSION_BINDING"),
            # General structural & binding checks
            ("bad_schema", self.panel_v5, lambda o: o.update(schema="wrong"), "SUCCESSOR_REACHABILITY_SCHEMA_OR_STATUS"),
            ("bad_authorization", self.panel_v5, lambda o: o.update(authorization="GRANTED"), "SUCCESSOR_REACHABILITY_SCHEMA_OR_STATUS"),
            ("bad_predecessor_sha", self.panel_v5, lambda o: o["historical_predecessor"].update(sha256="0" * 64), "SUCCESSOR_REACHABILITY_PREDECESSOR_BINDING"),
            ("bad_prior_v2_sha", self.panel_v5, lambda o: o["prior_v2_record"].update(sha256="0" * 64), "SUCCESSOR_REACHABILITY_PRIOR_V2_BINDING"),
            ("missing_code_path", self.panel_v5, lambda o: o["code_hashes"].pop("safeshift/evaluation/ct1_successor_wire.py"), "SUCCESSOR_REACHABILITY_CODE_BINDING_SET"),
            ("bad_fixture_sha", self.panel_v5, lambda o: o.update(fixture_sha256="0" * 64), "SUCCESSOR_REACHABILITY_FIXTURE_BINDING"),
            ("bad_policy_sha", self.panel_v5, lambda o: o.update(policy_sha256="0" * 64), "SUCCESSOR_REACHABILITY_SPEC_BINDING"),
            ("extra_contract_6", self.panel_v5, lambda o: o["contracts"].update({"6": o["contracts"]["5"]}), "SUCCESSOR_REACHABILITY_CONTRACT_SET"),
            ("dropped_witness_rule", self.panel_v5, lambda o: o["witnesses"].pop("WOOD"), "SUCCESSOR_REACHABILITY_WITNESS_SET"),
        ]
        real_read = scoring.read_regular
        v3_abs = (ROOT / scoring.REACHABILITY_PATH).resolve()
        for label, panel, mut, regex in mutations:
            altered = copy.deepcopy(self.v3_obj)
            mut(altered)
            raw = json_bytes(altered)
            digest = sha256(raw)

            def fake_read(path, limit, _raw=raw):
                return _raw if Path(path).resolve() == v3_abs else real_read(path, limit)

            with (
                self.subTest(case=label),
                patch.object(scoring, "read_regular", side_effect=fake_read),
                patch.object(scoring, "REACHABILITY_SHA", digest),
                self.assertRaisesRegex(ValueError, regex),
            ):
                scoring.cost_summary(panel, panel_sha256=panel.seal())


class GeneratorF5MutationProofTests(unittest.TestCase):
    """F5 regression proofs showing build_reachability_v3 catches round-trip, non-HIT trace/domain,
    expected-oracle, and parse_invalid_cases drift (not merely HIT count drift).
    """

    def test_f5_generator_catches_roundtrip_trace_domain_oracle_and_invalid_drift(self):
        real_eval = gen_reach.evaluate_facts
        real_parse = gen_reach.parse_facts

        # 1. Canonical ev.facts round-trip drift caught even when HITs and status stay identical!
        def mutated_facts_eval(raw, contract=None, *, version=1):
            ev = real_eval(raw, contract, version=version)
            if version == 5 and ev.status == "SUCCESS" and ev.facts is not None:
                altered = json.loads(ev.facts.decode("utf-8"))
                altered["assessment"]["overflow"] = not altered["assessment"]["overflow"]
                return replace(ev, facts=json_bytes(altered))
            return ev

        with patch.object(gen_reach, "evaluate_facts", side_effect=mutated_facts_eval):
            with self.assertRaisesRegex(ValueError, "CANONICAL_ROUNDTRIP_MISMATCH"):
                gen_reach.build_reachability_v3(ROOT)

        # 2. Non-HIT trace / domain_status divergence on v5 caught even when all 19 HIT paths stay identical!
        def mutated_nonhit_eval(raw, contract=None, *, version=1):
            ev = real_eval(raw, contract, version=version)
            if version == 5 and ev.status == "SUCCESS" and ev.domain_status == "DOMAIN_NOT_ACCEPTED":
                return replace(ev, domain_status="ACCEPTED")
            return ev

        with patch.object(gen_reach, "evaluate_facts", side_effect=mutated_nonhit_eval):
            with self.assertRaisesRegex(ValueError, "ORACLE_DOMAIN_STATUS_MISMATCH|FULL_TRACE_OR_DOMAIN_PARITY_DIVERGENCE"):
                gen_reach.build_reachability_v3(ROOT)

        # 3. parse_invalid_cases drift caught (if any invalid case or wire mirror were accepted as SUCCESS)!
        def permissive_parse(raw, *, version=1):
            res = real_parse(raw, version=version)
            if version == 5 and res.status == "INVALID":
                return replace(res, status="SUCCESS", error=None)
            return res

        with patch.object(gen_reach, "parse_facts", side_effect=permissive_parse):
            with self.assertRaisesRegex(ValueError, "PARSE_INVALID_CASE_ACCEPTED|WIRE_INVALID_MIRROR_ACCEPTED"):
                gen_reach.build_reachability_v3(ROOT)


if __name__ == "__main__":
    unittest.main()
