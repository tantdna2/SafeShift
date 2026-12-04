"""Comprehensive synthetic CPU acceptance tests for Development80/continuation v3.

Exercises null-pin authority guards, 25-file native parity tamper rejection,
immutable Q21 journal handover, pending-only continuation with orphan intents
and failures, 80/240 contract-5 scoring R2 compatibility (including Level02/03
and P != R01), 5+ job unbounded raw custody with truthful frozen-scorer block,
negative security/custody/allowlist cases, budget sensitivity, real stdlib child
supervision, and deterministic closed notebook preflight.
"""

from dataclasses import asdict
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZIP_DEFLATED, ZipFile

from safeshift.data.schema import SampleRecord
from safeshift.data.saved_reports import json_bytes, sha256
from safeshift.evaluation import ct1_successor, ct1_successor_scoring
from safeshift.evaluation.ct1_development_release import IMAGE_MARKER
from safeshift.evaluation.ct1_successor_contract import ROOT, checked_contract
from safeshift.fulltrain import ct1_development_controller as control
from safeshift.fulltrain import ct1_development_custody as custody_v2
from safeshift.fulltrain import ct1_development_live as live
from safeshift.fulltrain import ct1_development_v3 as v3
from safeshift.fulltrain.ct1_run import publish_slot
from safeshift.fulltrain.ct1_successor_run import admit
from scripts import build_ct1_development_v3 as builder

SYNTH_PREP_COMMIT = "e" * 40
SYNTH_Q21_ATTEMPT = v3.Q21_ANCHOR["attempt_id"]

# Wire-v5 valid F payloads exercising Level02 (power + open cabinet) and Level03 (tunnel + oil pool).
F_WIRE5_POWER_CABINET_L02 = json.dumps(
    {
        "v": 5,
        "d": {
            "status": "known",
            "selected": "power",
            "cues": [
                {
                    "domain": "power",
                    "entity": [1, "scene"],
                    "region": "upper_left",
                    "visibility": "clear",
                    "cue": "High-voltage switchgear busbar and insulator bay",
                }
            ],
            "relevance": "Visible substation switchgear equipment confirms power context.",
        },
        "o": [
            [
                1,
                "cabinet_door_open",
                [2, "cabinet"],
                "door",
                "clear",
                "center",
                "present",
                None,
                None,
                "Electrical cabinet door swung open exposing busbars",
            ]
        ],
        "a": [False, False, False],
    },
    separators=(",", ":"),
)

F_WIRE5_TUNNEL_OIL_L03 = json.dumps(
    {
        "v": 5,
        "d": {
            "status": "known",
            "selected": "tunnel",
            "cues": [
                {
                    "domain": "tunnel",
                    "entity": [1, "scene"],
                    "region": "upper_center",
                    "visibility": "clear",
                    "cue": "Arched concrete roadway tunnel lining and portal lights",
                }
            ],
            "relevance": "Arched concrete roadway tunnel lining confirms tunnel context.",
        },
        "o": [
            [
                1,
                "liquid_is_oil",
                [2, "liquid"],
                "liquid",
                "clear",
                "lower_center",
                "present",
                None,
                None,
                "Dark iridescent oil puddle on concrete roadway",
            ],
            [
                2,
                "liquid_pooled",
                [2, "liquid"],
                "liquid",
                "clear",
                "lower_center",
                "present",
                None,
                None,
                "Standing oil pooled across roadway surface",
            ],
        ],
        "a": [False, False, False],
    },
    separators=(",", ":"),
)

F_WIRE5_UNKNOWN_EMPTY = (
    '{"v":5,"d":{"status":"unknown","selected":null,"cues":[],"relevance":"Generic corridor without sector cues."},"o":[],"a":[true,true,false]}'
)


def closed_receipt(code=0):
    return {
        "schema": "fresh-process-supervision-v1",
        "status": "EXITED" if code == 0 else "CHILD_FAILURE",
        "returncode": code,
        "group_kill_sent": True,
        "group_exit": {"status": "NO_LIVE_MEMBERS", "members": []},
    }


def make_synthetic_contract5_plan_and_envelope():
    """Build deterministic 80-image / 240-slot contract-5 plan and matching wire-v5 envelope."""
    c5 = checked_contract(version=5)
    c1 = checked_contract(version=1)
    cases = []
    images = {}
    for i in range(80):
        cid = f"synth-case-{i:03d}"
        blob = f"SYNTHETIC-IMAGE-PAYLOAD-{i:03d}".encode("utf-8")
        images[cid] = blob
        cases.append({"case_id": cid, "image_sha256": sha256(blob), "order": ["A", "D", "F"]})

    rt5 = c5.runtime()
    rt1 = c1.runtime()
    plan_v5 = {
        "series_id": "ct1-synthetic-dev80-v5",
        "source_commit": v3.NATIVE_SOURCE_COMMIT,
        "successor_contract_version": 5,
        "model_id": rt5["model_id"],
        "revision": rt5["revision"],
        "generation": rt5["generation"],
        "runtime_sha256": sha256(json_bytes(rt5)),
        "cases": cases,
    }
    plan_v5_raw = json_bytes(plan_v5)
    plan_v5_sha = sha256(plan_v5_raw)
    slots = admit(plan_v5_raw, plan_sha256=plan_v5_sha, source_commit=v3.NATIVE_SOURCE_COMMIT)

    asset_plan = {
        "series_id": "ct1-synthetic-dev80-v5",
        "source_commit": v3.Q21_ANCHOR["asset_source_commit"],
        "model_id": rt1["model_id"],
        "revision": rt1["revision"],
        "generation": rt1["generation"],
        "runtime_sha256": sha256(json_bytes(rt1)),
        "cases": cases,
    }
    asset_plan_raw = json_bytes(asset_plan)

    env_v5_raw = json_bytes(
        {
            "rows": [
                {"case_id": s.case_id, "arm": s.arm, "total": 2500 + (s.ordinal % 100), "grid": [[1, 34, 60]]}
                for s in slots
            ]
        }
    )
    asset_env_raw = json_bytes(
        {
            "rows": [
                {"case_id": s.case_id, "arm": s.arm, "total": 2400 + (s.ordinal % 50), "grid": [[1, 34, 60]]}
                for s in slots
            ]
        }
    )
    return {
        "plan_v5_raw": plan_v5_raw,
        "plan_v5_sha": plan_v5_sha,
        "asset_plan_raw": asset_plan_raw,
        "asset_plan_sha": sha256(asset_plan_raw),
        "env_v5_raw": env_v5_raw,
        "env_v5_sha": sha256(env_v5_raw),
        "asset_env_raw": asset_env_raw,
        "asset_env_sha": sha256(asset_env_raw),
        "slots": slots,
        "images": images,
        "cases": cases,
    }


def write_synthetic_slot_raw(sample_dir, slot, attempt_id, raw_text, *, seconds=0.05):
    """Write durable intent + tokens + raw matching exact custody invariants."""
    sample_dir.mkdir(parents=True, exist_ok=True)
    publish_slot(
        sample_dir / "intent.json",
        {
            "attempt_id": attempt_id,
            "detail": {"reserved_before_prepare": True, "watchdog_seconds": 600},
            "identity": asdict(slot),
        },
    )
    tokens = {"input_ids": [1, 2, 3], "returned_ids": [[1, 2, 3, 4, 5]], "seconds": seconds}
    publish_slot(sample_dir / "tokens.json", tokens)
    tokens_raw = (sample_dir / "tokens.json").read_bytes()
    publish_slot(
        sample_dir / "raw.json",
        {
            "cost": {
                "at_cap": False,
                "eos": True,
                "generate_ms": round(seconds * 1000),
                "output_tokens": 2,
                "text_tokens": None,
                "visual_tokens": None,
            },
            "raw_sha256": sha256(raw_text.encode("utf-8")),
            "raw_text": raw_text,
            "tokens_sha256": sha256(tokens_raw),
        },
    )


def build_synthetic_q21_archive(tmp_root, fx):
    """Create a realistic immutable Q21 qualification archive (CT1_QUALIFICATION_ONLY_V1) and matching v3 profile."""
    c5 = checked_contract(version=5)
    q21_profile = {
        "schema": "ct1-development-release-v2",
        "release": "NOT_GRANTED",
        "source_commit": v3.NATIVE_SOURCE_COMMIT,
        "plan_sha256": fx["plan_v5_sha"],
        "envelope_sha256": fx["env_v5_sha"],
        "implementation_sha256": c5.implementation_sha256,
        "successor_contract_version": 5,
        "qualification_scope": "ONE_JOB_FIRST_IMAGE_THREE_ADF_ONLY",
        "qualification_release_sha256": "1" * 64,
    }
    q21_profile_sha = sha256(json_bytes(q21_profile))
    q_root = tmp_root / "q21_run"
    q_root.mkdir(parents=True)
    journal = q_root / "journal"
    live.initialize(journal, q21_profile, fx["plan_v5_raw"])
    q_binding_sha = sha256((journal / "binding.json").read_bytes())

    op = q_root / "operations" / SYNTH_Q21_ATTEMPT
    op.mkdir(parents=True)
    rec = closed_receipt(0)
    for ph in ("setup", "probe", "worker"):
        publish_slot(op / f"{ph}-supervisor.json", rec)

    adm_dir, _ = control.reserve_job(
        journal,
        attempt_id=SYNTH_Q21_ATTEMPT,
        mode="qualification",
        binding_sha256=q_binding_sha,
        cell_started=100.0,
        now=101.0,
    )
    q_calls = journal / "qualification" / SYNTH_Q21_ATTEMPT
    for slot, text in (
        (fx["slots"][0], '{"safety_level":"Level04"}'),
        (fx["slots"][1], '{"safety_level":"Level04"}'),
        (fx["slots"][2], F_WIRE5_UNKNOWN_EMPTY),
    ):
        write_synthetic_slot_raw(q_calls / f"{slot.ordinal:03}", slot, SYNTH_Q21_ATTEMPT, text, seconds=0.05)

    control.close_job(
        adm_dir,
        now=120.0,
        process_receipts={"setup": rec, "probe": rec, "worker": rec},
    )
    archive = q_root / f"{SYNTH_Q21_ATTEMPT}-journal.zip"
    archive_sha = custody_v2.export_journal(journal, q21_profile, archive)

    history_sha = sha256((ROOT / "configs/ct1_e2/qualification_history_snapshot.v8.json").read_bytes())
    v3_profile = {
        "schema": v3.SCHEMA,
        "release": "NOT_GRANTED",
        "preparation_source_commit": SYNTH_PREP_COMMIT,
        "native_source_commit": v3.NATIVE_SOURCE_COMMIT,
        "successor_contract_version": 5,
        "implementation_sha256": c5.implementation_sha256,
        "plan_sha256": fx["plan_v5_sha"],
        "envelope_sha256": fx["env_v5_sha"],
        "images": 80,
        "slots": 240,
        "job_cap": None,
        "aggregate_job_count_policy": "OWNER_UNCAPPED",
        "scientific_cost_max_jobs": 4,
        "job_wall_seconds": 5400,
        "development_release_sha256": None,
        "collection_receipt_sha256": None,
        "resource_admission_sha256": None,
        "audit_receipt_sha256": None,
        "qualification_parent": {
            "attempt_id": SYNTH_Q21_ATTEMPT,
            "source_commit": v3.NATIVE_SOURCE_COMMIT,
            "profile_sha256": q21_profile_sha,
            "binding_sha256": q_binding_sha,
            "archive_sha256": archive_sha,
            "history_snapshot_sha256": history_sha,
        },
        "asset_binding": {
            "schema": "ct1-development-release-v2",
            "source_commit": v3.Q21_ANCHOR["asset_source_commit"],
            "plan_sha256": fx["asset_plan_sha"],
            "envelope_sha256": fx["asset_env_sha"],
        },
        "unchanged_heavy_inputs": list(v3.HEAVY_INPUT_DATASETS_UNCHANGED),
        "native_parity_sha256": dict(v3.NATIVE_CLOSURE_25),
        "source_sha256": dict(v3.NATIVE_CLOSURE_25),
    }
    return {
        "q21_profile": q21_profile,
        "q21_profile_sha": q21_profile_sha,
        "q_binding_sha": q_binding_sha,
        "q_binding_bytes": (journal / "binding.json").read_bytes(),
        "q_adm001_res": (journal / "admissions/001/reservation.json").read_bytes(),
        "q_adm001_clo": (journal / "admissions/001/closure.json").read_bytes(),
        "archive": archive,
        "archive_sha": archive_sha,
        "v3_profile": v3_profile,
    }


def make_collection_raw(archive_sha, parent_profile_sha, *, terminal_status="COMPLETE", stopped=True, verified=True, status="OPERATOR_VERIFIED_TERMINAL"):
    return json_bytes(
        {
            "schema": "ct1-development-collection-v3",
            "status": status,
            "archive_sha256": archive_sha,
            "parent_profile_sha256": parent_profile_sha,
            "terminal_status": terminal_status,
            "old_session_stopped": stopped,
            "stop_session_verified": verified,
            "operator_reference": "synthetic-operator-stop-receipt-001",
        }
    )


class TestDevelopmentV3Preparation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_null_pin_guard_denies_all_modes_before_inputs_or_heavy_imports(self):
        fx = make_synthetic_contract5_plan_and_envelope()
        q21 = build_synthetic_q21_archive(self.root, fx)
        prof_path = self.root / v3.SOURCE_MARKER
        prof_path.write_bytes(json_bytes(q21["v3_profile"]))

        with patch.object(v3, "_phase_v3") as phase_mock, patch.object(v3, "_supervise_v3") as sup_mock, patch.object(
            v3, "input_preflight"
        ) as inp_mock:
            for mode in ("development", "continuation", "setup", "probe", "worker", "finalize"):
                with self.assertRaisesRegex(PermissionError, "DEVELOPMENT_V3_BLOCKED"):
                    v3.main(["--mode", mode, "--profile", str(prof_path)])
            with self.assertRaisesRegex(PermissionError, "DEVELOPMENT_V3_BLOCKED"):
                v3.native_entrypoint("development", q21["v3_profile"], cell_started=1.0)
            with self.assertRaisesRegex(PermissionError, "DEVELOPMENT_V3_BLOCKED"):
                v3.native_entrypoint("continuation", q21["v3_profile"], cell_started=1.0)
            phase_mock.assert_not_called()
            sup_mock.assert_not_called()
            inp_mock.assert_not_called()

        # Mode qualification is intentionally absent (never rerun PASS Q21).
        with self.assertRaises(SystemExit):
            v3.main(["--mode", "qualification", "--profile", str(prof_path)])

    def test_validate_future_authority_rejects_unapproved_and_alien_receipts(self):
        fx = make_synthetic_contract5_plan_and_envelope()
        q21 = build_synthetic_q21_archive(self.root, fx)
        base_profile = dict(q21["v3_profile"])

        # Build valid synthetic 4-receipt bundle (zero self-hash cycle!) and verify PASS, then verify negative cases.
        collection_raw = make_collection_raw(q21["archive_sha"], q21["q21_profile_sha"])
        collection_sha = sha256(collection_raw)

        release_obj = {
            "schema": "ct1-development-release-receipt-v3",
            "status": "OWNER_GRANTED_EXACT_SOURCE",
            "attempt_id": "ct1-dev80-112233445566",
            "scope": {
                "mode": "development",
                "preparation_source_commit": base_profile["preparation_source_commit"],
                "native_source_commit": base_profile["native_source_commit"],
                "plan_sha256": base_profile["plan_sha256"],
                "envelope_sha256": base_profile["envelope_sha256"],
                "implementation_sha256": base_profile["implementation_sha256"],
                "successor_contract_version": 5,
                "parent_archive_sha256": q21["archive_sha"],
                "parent_profile_sha256": q21["q21_profile_sha"],
                "per_job_seconds": 5400,
                "aggregate_job_count_policy": "OWNER_UNCAPPED",
                "scientific_cost_max_jobs": 4,
                "no_retry": True,
                "platform": "PRIVATE_KAGGLE_OWNER_UI",
            },
            "owner_authority_reference": "synthetic-owner-grant-ref",
        }
        release_raw = json_bytes(release_obj)
        res_obj = {
            "schema": "ct1-development-resource-admission-v3",
            "status": "OWNER_ADMITTED_UNCAPPED_TECHNICAL_POLICY",
            "preparation_source_commit": base_profile["preparation_source_commit"],
            "native_source_commit": base_profile["native_source_commit"],
            "plan_sha256": base_profile["plan_sha256"],
            "envelope_sha256": base_profile["envelope_sha256"],
            "collection_sha256": collection_sha,
            "aggregate_job_count_policy": "OWNER_UNCAPPED",
            "per_job_seconds": 5400,
            "scientific_cost_max_jobs": 4,
            "fit_guarantee_claimed": False,
        }
        res_raw = json_bytes(res_obj)
        audit_obj = {
            "schema": "ct1-development-audit-v3",
            "status": "PASS",
            "preparation_source_commit": base_profile["preparation_source_commit"],
            "native_source_commit": base_profile["native_source_commit"],
            "auditor_session": "synthetic-auditor-session",
            "blocking_findings": [],
        }
        audit_raw = json_bytes(audit_obj)

        live_profile = {
            **base_profile,
            "release": "OWNER_LIVE_PINNED",
            "development_release_sha256": sha256(release_raw),
            "collection_receipt_sha256": collection_sha,
            "resource_admission_sha256": sha256(res_raw),
            "audit_receipt_sha256": sha256(audit_raw),
        }
        rel_out, _, _, _, slots_out = v3.validate_future_authority(
            live_profile,
            fx["plan_v5_raw"],
            release_raw=release_raw,
            collection_raw=collection_raw,
            resource_raw=res_raw,
            audit_raw=audit_raw,
            mode="development",
            parent_archive_sha256=q21["archive_sha"],
            parent_profile_sha256=q21["q21_profile_sha"],
        )
        self.assertEqual(rel_out["attempt_id"], "ct1-dev80-112233445566")
        self.assertEqual(len(slots_out), 240)

        # UNAPPROVED template MUST be rejected even with matching SHA pin.
        unapproved_rel = json_bytes({**release_obj, "status": "UNAPPROVED_TEMPLATE"})
        bad_profile = {**live_profile, "development_release_sha256": sha256(unapproved_rel)}
        with self.assertRaisesRegex(PermissionError, "UNAPPROVED"):
            v3.validate_future_authority(
                bad_profile,
                fx["plan_v5_raw"],
                release_raw=unapproved_rel,
                collection_raw=collection_raw,
                resource_raw=res_raw,
                audit_raw=audit_raw,
                mode="development",
                parent_archive_sha256=q21["archive_sha"],
                parent_profile_sha256=q21["q21_profile_sha"],
            )

        # Alien attempt_id (qualification format) rejected.
        alien_rel = json_bytes({**release_obj, "attempt_id": SYNTH_Q21_ATTEMPT})
        bad_profile2 = {**live_profile, "development_release_sha256": sha256(alien_rel)}
        with self.assertRaisesRegex(PermissionError, "RELEASE_RECEIPT_INVALID"):
            v3.validate_future_authority(
                bad_profile2,
                fx["plan_v5_raw"],
                release_raw=alien_rel,
                collection_raw=collection_raw,
                resource_raw=res_raw,
                audit_raw=audit_raw,
                mode="development",
                parent_archive_sha256=q21["archive_sha"],
                parent_profile_sha256=q21["q21_profile_sha"],
            )

        # Audit with non-empty blocking findings rejected.
        bad_audit = json_bytes({**audit_obj, "blocking_findings": ["OPEN_BLOCKER"]})
        bad_profile3 = {**live_profile, "audit_receipt_sha256": sha256(bad_audit)}
        with self.assertRaisesRegex(PermissionError, "AUDIT_RECEIPT_INVALID"):
            v3.validate_future_authority(
                bad_profile3,
                fx["plan_v5_raw"],
                release_raw=release_raw,
                collection_raw=collection_raw,
                resource_raw=res_raw,
                audit_raw=bad_audit,
                mode="development",
                parent_archive_sha256=q21["archive_sha"],
                parent_profile_sha256=q21["q21_profile_sha"],
            )

    def test_native_25_file_parity_passes_on_repo_and_fails_on_1byte_tamper(self):
        verified = v3.verify_native_parity(ROOT)
        self.assertEqual(len(verified), 25)
        self.assertEqual(verified, v3.NATIVE_CLOSURE_25)

        # Copy 25 native files + spec/contract dependencies into isolated dir and tamper 1 byte.
        repo_copy = self.root / "repo_tamper"
        for rel in v3.NATIVE_CLOSURE_25:
            dst = repo_copy / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes((ROOT / rel).read_bytes())
        self.assertEqual(v3.verify_native_parity(repo_copy), v3.NATIVE_CLOSURE_25)

        target = repo_copy / "configs/ct1_e2/successor_facts_prompt.v6.txt"
        target.write_bytes(target.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "NATIVE_PARITY_MISMATCH"):
            v3.verify_native_parity(repo_copy)

    def test_input_preflight_accepts_clean_assets_and_rejects_gt_alias_invalid_envelope(self):
        fx = make_synthetic_contract5_plan_and_envelope()
        q21 = build_synthetic_q21_archive(self.root, fx)
        prof = q21["v3_profile"]

        repo_dir = self.root / "capsule_repo"
        repo_dir.mkdir()
        (repo_dir / "qualification-plan.json").write_bytes(fx["plan_v5_raw"])
        (repo_dir / "qualification-envelope.v8.json").write_bytes(fx["env_v5_raw"])

        inp = self.root / "kaggle_input"
        assets = inp / "ct1-development80-assets"
        (assets / "images").mkdir(parents=True)
        (assets / IMAGE_MARKER).write_bytes(
            json_bytes({"schema": IMAGE_MARKER, "plan_sha256": fx["asset_plan_sha"], "images": 80})
        )
        (assets / "plan.json").write_bytes(fx["asset_plan_raw"])
        (assets / "offline-envelope.json").write_bytes(fx["asset_env_raw"])
        for cid, blob in fx["images"].items():
            (assets / "images" / f"{cid}.png").write_bytes(blob)

        res = v3.input_preflight(inp, prof, repo_dir)
        self.assertEqual(res["status"], "INPUT_HASH_PASS")
        self.assertEqual(res["images"], 80)
        self.assertEqual(res["slots"], 240)

        # Extra GT file MUST fail OPAQUE_INPUT_ALLOWLIST_NO_GT.
        gt_file = assets / "ground_truth.json"
        gt_file.write_text('{"leak": true}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "OPAQUE_INPUT_ALLOWLIST_NO_GT"):
            v3.input_preflight(inp, prof, repo_dir)
        gt_file.unlink()

        # Invalid envelope (>4800 tokens) rejected.
        bad_env = json_bytes({"rows": [{"case_id": s.case_id, "arm": s.arm, "total": 9999, "grid": [[1, 1, 1]]} for s in fx["slots"]]})
        bad_prof = {**prof, "envelope_sha256": sha256(bad_env)}
        (repo_dir / "qualification-envelope.v8.json").write_bytes(bad_env)
        with self.assertRaisesRegex(ValueError, "DEVELOPMENT_ENVELOPE_CAP"):
            v3.input_preflight(inp, bad_prof, repo_dir)

    def test_q21_handover_partial_continuation_orphan_failure_and_r2_scoring_p_ne_r01(self):
        """Full 80/240 synthetic contract-5 campaign: Q21 -> Dev (90+1 orphan+1 fail) -> Cont (148 pending) -> Scoring R2."""
        fx = make_synthetic_contract5_plan_and_envelope()
        q21 = build_synthetic_q21_archive(self.root, fx)
        prof = q21["v3_profile"]
        slots = fx["slots"]

        # Step 1: Restore immutable Q21 archive into Job 2 (mode=development).
        col1 = make_collection_raw(q21["archive_sha"], q21["q21_profile_sha"])
        j2_root = self.root / "job2"
        j2_journal = j2_root / "journal"
        proj_after_restore = v3.restore_journal_v3(
            q21["archive"], q21["archive_sha"], j2_journal, prof, col1, sha256(col1), mode="development"
        )
        self.assertEqual(proj_after_restore.job_count, 1)
        self.assertEqual(proj_after_restore.records_count, 0)
        # Q21 immutable bytes untouched.
        self.assertEqual((j2_journal / "binding.json").read_bytes(), q21["q_binding_bytes"])
        self.assertEqual((j2_journal / "admissions/001/reservation.json").read_bytes(), q21["q_adm001_res"])
        self.assertEqual((j2_journal / "admissions/001/closure.json").read_bytes(), q21["q_adm001_clo"])

        # No-overwrite check.
        with self.assertRaises(FileExistsError):
            v3.restore_journal_v3(q21["archive"], q21["archive_sha"], j2_journal, prof, col1, sha256(col1), mode="development")

        # Step 2: Run Job 2 via _orchestrate_v3 writing 90 returned + 1 orphan pending (ord 91) + 1 failure (ord 92).
        now = [200.0]
        att2 = "ct1-dev80-222222222222"

        def launch_j2(phase, cutoff, ready_by, op):
            now[0] += 5.0
            if phase == "worker":
                for s in slots[:90]:
                    if s.arm == "A":
                        txt = '{"safety_level":"Level04"}'
                    elif s.arm == "D":
                        txt = '{"safety_level":"Level04"}'
                    else:
                        txt = F_WIRE5_POWER_CABINET_L02 if s.ordinal == 3 else (F_WIRE5_TUNNEL_OIL_L03 if s.ordinal == 6 else F_WIRE5_UNKNOWN_EMPTY)
                    write_synthetic_slot_raw(j2_journal / "calls" / f"{s.ordinal:03}", s, att2, txt)
                # Slot 91: orphan atomic intent (.pending without intent.json).
                s91_dir = j2_journal / "calls/091"
                (s91_dir / (".intent.json." + "a" * 32 + ".pending")).write_bytes(b'{"partial":true}')
                # Slot 92: consumed intent + failure.json (no automatic retry).
                s92_dir = j2_journal / "calls/092"
                publish_slot(
                    s92_dir / "intent.json",
                    {"attempt_id": att2, "detail": {"reserved_before_prepare": True, "watchdog_seconds": 600}, "identity": asdict(slots[91])},
                )
                publish_slot(s92_dir / "failure.json", {"type": "RuntimeError", "message": "synthetic-oom", "automatic_retry": False})
            rec = closed_receipt(0)
            publish_slot(op / f"{phase}-supervisor.json", rec)
            return rec

        proj2, _ = v3._orchestrate_v3(j2_journal, prof, attempt_id=att2, mode="development", cell_started=199.0, launch=launch_j2, clock=lambda: now[0])
        self.assertEqual(proj2.job_count, 2)
        self.assertEqual(proj2.records_count, 92)
        self.assertTrue((j2_journal / "claims/091.json").exists())
        pending_after_j2 = control.pending_slots(slots, j2_journal / "calls")
        self.assertEqual(len(pending_after_j2), 148)
        self.assertEqual(pending_after_j2[0].ordinal, 93)

        # Export Job 2 journal ZIP and restore into Job 3 (mode=continuation).
        j2_zip = j2_root / f"{att2}-journal.zip"
        j2_sha = v3.export_journal_v3(j2_journal, prof, j2_zip)
        with self.assertRaises(FileExistsError):
            v3.export_journal_v3(j2_journal, prof, j2_zip)

        col2 = make_collection_raw(j2_sha, sha256(json_bytes(prof)))
        j3_root = self.root / "job3"
        j3_journal = j3_root / "journal"
        v3.restore_journal_v3(j2_zip, j2_sha, j3_journal, prof, col2, sha256(col2), mode="continuation")
        self.assertEqual(len(control.pending_slots(slots, j3_journal / "calls")), 148)

        # Step 3: Run Job 3 on strictly the 148 pending slots (ordinals 93..240).
        att3 = "ct1-dev80-333333333333"
        executed_ordinals = []

        def launch_j3(phase, cutoff, ready_by, op):
            now[0] += 5.0
            if phase == "worker":
                for s in control.pending_slots(slots, j3_journal / "calls"):
                    executed_ordinals.append(s.ordinal)
                    txt = '{"safety_level":"Level04"}' if s.arm in ("A", "D") else F_WIRE5_UNKNOWN_EMPTY
                    write_synthetic_slot_raw(j3_journal / "calls" / f"{s.ordinal:03}", s, att3, txt)
            rec = closed_receipt(0)
            publish_slot(op / f"{phase}-supervisor.json", rec)
            return rec

        proj3, ledger3 = v3._orchestrate_v3(j3_journal, prof, attempt_id=att3, mode="continuation", cell_started=now[0] - 1.0, launch=launch_j3, clock=lambda: now[0])
        self.assertEqual(executed_ordinals, list(range(93, 241)))
        self.assertEqual(proj3.job_count, 3)
        self.assertEqual(proj3.records_count, 240)
        self.assertEqual(proj3.admissibility, "ADMISSIBLE_TO_FROZEN_SCORER")
        self.assertEqual(proj3.scientific_cost_cap_status, "WITHIN_FOUR_JOB_ADMISSION_BOUND")
        self.assertIsNotNone(proj3.panel)

        # Verify Level02 / Level03 hits produce P != R01 on Case 0 and Case 1!
        c0, c1 = proj3.panel.projection.cases[0], proj3.panel.projection.cases[1]
        self.assertEqual(c0.p.level, "Level02")
        self.assertEqual(c0.r01.level, "Level04")
        self.assertEqual(c1.p.level, "Level03")
        self.assertEqual(c1.r01.level, "Level04")
        self.assertNotEqual(c0.p.level, c0.r01.level)

        # Feed directly into audited Scoring R2 overlay without modifying a single scoring record!
        samples = [
            SampleRecord(
                sample_id=c["case_id"],
                true_safety_level=("Level01" if i < 10 else "Level02" if i < 20 else "Level03" if i < 30 else "Level04"),
            )
            for i, c in enumerate(fx["cases"])
        ]
        scored = ct1_successor_scoring.score_development(
            proj3.panel, panel_sha256=proj3.panel.seal(), samples=samples
        )
        self.assertEqual(scored["campaign_authorization"], "NOT_GRANTED")
        self.assertEqual(scored["scientific_coverage"]["contract_version"], 5)
        self.assertEqual(scored["scientific_coverage"]["facts_parser"], "ct1-successor-facts-v5-wire")
        self.assertEqual(
            scored["scientific_coverage"]["reachability"]["schema"],
            "safeshift.ct1.successor-synthetic-reachability-v3",
        )
        self.assertEqual(scored["scientific_coverage"]["reachability"]["rule_paths"], 19)
        hist_v1 = ct1_successor_scoring.verify_historical_reachability_v1()
        self.assertEqual(hist_v1["status"], "HISTORICAL_ARCHIVE_VERIFIED_PRE_WIRE_V5_CODE")

    def test_five_plus_job_unbounded_raw_chain_exports_and_blocks_frozen_scorer_truthfully(self):
        """5 total jobs (Q21 + 4 dev/continuation): raw custody & export succeed, frozen scorer truthfully blocks (no first-4 subsetting)."""
        fx = make_synthetic_contract5_plan_and_envelope()
        q21 = build_synthetic_q21_archive(self.root, fx)
        prof = q21["v3_profile"]
        slots = fx["slots"]

        parent_zip, parent_sha = q21["archive"], q21["archive_sha"]
        parent_prof_sha = q21["q21_profile_sha"]
        now = [300.0]
        slices = [(0, 60), (60, 120), (120, 180), (180, 240)]

        last_proj = None
        last_ledger = None
        for idx, (lo, hi) in enumerate(slices, 2):
            mode = "development" if idx == 2 else "continuation"
            col = make_collection_raw(parent_sha, parent_prof_sha)
            j_root = self.root / f"overcap_job_{idx}"
            j_dir = j_root / "journal"
            v3.restore_journal_v3(parent_zip, parent_sha, j_dir, prof, col, sha256(col), mode=mode)
            att = f"ct1-dev80-{idx:012x}"

            def make_launch(lo_i, hi_i, att_i, jdir_i):
                def _launch(phase, cutoff, ready_by, op):
                    now[0] += 3.0
                    if phase == "worker":
                        for s in slots[lo_i:hi_i]:
                            txt = '{"safety_level":"Level04"}' if s.arm in ("A", "D") else F_WIRE5_UNKNOWN_EMPTY
                            write_synthetic_slot_raw(jdir_i / "calls" / f"{s.ordinal:03}", s, att_i, txt)
                    rec = closed_receipt(0)
                    publish_slot(op / f"{phase}-supervisor.json", rec)
                    return rec
                return _launch

            last_proj, last_ledger = v3._orchestrate_v3(
                j_dir, prof, attempt_id=att, mode=mode, cell_started=now[0] - 1.0, launch=make_launch(lo, hi, att, j_dir), clock=lambda: now[0]
            )
            parent_zip = j_root / f"{att}-journal.zip"
            parent_sha = v3.export_journal_v3(j_dir, prof, parent_zip)
            parent_prof_sha = sha256(json_bytes(prof))

        # Verify Job 5 exported cleanly AND restored cleanly with all 5 jobs and 240 records preserved!
        col5 = make_collection_raw(parent_sha, parent_prof_sha)
        verify_dir = self.root / "verify_job5_restore"
        restored_proj = v3.restore_journal_v3(parent_zip, parent_sha, verify_dir, prof, col5, sha256(col5), mode="continuation")
        self.assertEqual(last_proj.job_count, 5)
        self.assertEqual(restored_proj.job_count, 5)
        self.assertEqual(restored_proj.records_count, 240)
        self.assertEqual(restored_proj.admissibility, "NOT_ADMISSIBLE_TO_FROZEN_SCORER")
        self.assertEqual(restored_proj.scientific_cost_cap_status, "SCIENTIFIC_COST_CAP_EXCEEDED")
        self.assertIsNone(restored_proj.panel)
        self.assertTrue(restored_proj.all_raw_retained)
        self.assertTrue(restored_proj.first_four_subsetting_forbidden)
        self.assertEqual(len(restored_proj.attempt_costs), 5)

        # Frozen ct1_successor.lock_panel STILL strictly rejects >4 jobs (unchanged frozen scorer!).
        with self.assertRaisesRegex(ValueError, "CT1_E2_JOB_CAP"):
            ct1_successor.lock_panel(
                fx["plan_v5_raw"],
                last_ledger,
                plan_sha256=fx["plan_v5_sha"],
                ledger_sha256=sha256(last_ledger),
                source_commit=v3.NATIVE_SOURCE_COMMIT,
            )

    def test_negative_parent_mismatch_collection_tamper_and_traversal_rejected(self):
        fx = make_synthetic_contract5_plan_and_envelope()
        q21 = build_synthetic_q21_archive(self.root, fx)
        prof = q21["v3_profile"]

        # Unstopped collection rejected.
        bad_col = make_collection_raw(q21["archive_sha"], q21["q21_profile_sha"], stopped=False)
        with self.assertRaisesRegex(ValueError, "PARENT_TERMINAL_CUSTODY"):
            v3.restore_journal_v3(q21["archive"], q21["archive_sha"], self.root / "bad1", prof, bad_col, sha256(bad_col), mode="development")

        # UNAPPROVED collection status rejected.
        unapp_col = make_collection_raw(q21["archive_sha"], q21["q21_profile_sha"], status="UNAPPROVED_PENDING")
        with self.assertRaisesRegex(PermissionError, "UNAPPROVED"):
            v3.restore_journal_v3(q21["archive"], q21["archive_sha"], self.root / "bad2", prof, unapp_col, sha256(unapp_col), mode="development")

        # Historical parent binding mismatch rejected.
        wrong_prof = {**prof, "qualification_parent": {**prof["qualification_parent"], "binding_sha256": "f" * 64}}
        good_col = make_collection_raw(q21["archive_sha"], q21["q21_profile_sha"])
        with self.assertRaisesRegex(ValueError, "PARENT_Q21_BINDING"):
            v3.restore_journal_v3(q21["archive"], q21["archive_sha"], self.root / "bad3", wrong_prof, good_col, sha256(good_col), mode="development")

        # Path traversal inside archive rejected even with matching outer SHA256.
        with ZipFile(q21["archive"]) as z:
            members = {n: z.read(n) for n in z.namelist()}
        members["../escape.json"] = b"{}"
        bad_zip = self.root / "traversal.zip"
        with ZipFile(bad_zip, "w", compression=ZIP_DEFLATED) as z:
            for k, val in members.items():
                z.writestr(k, val)
        bad_sha = sha256(bad_zip.read_bytes())
        col_bad = make_collection_raw(bad_sha, q21["q21_profile_sha"])
        with self.assertRaisesRegex(ValueError, "ARCHIVE_MEMBER"):
            v3.restore_journal_v3(bad_zip, bad_sha, self.root / "bad4", prof, col_bad, sha256(col_bad), mode="development")

    @unittest.skipUnless(sys.platform == "linux", "supervision.run requires Linux process groups")
    def test_real_linux_supervision_orchestration(self):
        """Exercise _orchestrate_v3 with a real Linux subprocess supervised via supervision.run."""
        from safeshift.fulltrain import supervision

        fx = make_synthetic_contract5_plan_and_envelope()
        q21 = build_synthetic_q21_archive(self.root, fx)
        prof = q21["v3_profile"]
        col = make_collection_raw(q21["archive_sha"], q21["q21_profile_sha"])
        j_root = self.root / "real_child_job"
        j_dir = j_root / "journal"
        v3.restore_journal_v3(q21["archive"], q21["archive_sha"], j_dir, prof, col, sha256(col), mode="development")
        att = "ct1-dev80-999999999999"

        def launch_real_child(phase, cutoff, ready_by, op):
            summary = supervision.run(
                [sys.executable, "-I", "-B", "-c", "print('ok')"],
                cwd=self.root,
                env=dict(os.environ),
                deadline=cutoff,
                log=op / f"{phase}.log",
                receipt=op / f"{phase}-supervisor.json",
                max_log_bytes=65536,
            )
            return control.phase_receipt(op, phase, summary)

        start = __import__("time").monotonic()
        proj, _ = v3._orchestrate_v3(j_dir, prof, attempt_id=att, mode="development", cell_started=start, launch=launch_real_child)
        self.assertEqual(proj.job_count, 2)
        closure = json.loads((j_dir / "admissions/002/closure.json").read_bytes())
        self.assertEqual(closure["terminal_closure"], "VERIFIED")
        self.assertEqual(set(closure["process_receipts_sha256"]), {"setup", "probe", "worker"})

    def test_real_stdlib_child_orchestration_cross_platform(self):
        """Exercise _orchestrate_v3 spawning genuine isolated stdlib Python child processes on Windows/Linux."""
        import subprocess

        fx = make_synthetic_contract5_plan_and_envelope()
        q21 = build_synthetic_q21_archive(self.root, fx)
        prof = q21["v3_profile"]
        col = make_collection_raw(q21["archive_sha"], q21["q21_profile_sha"])
        j_root = self.root / "real_child_xp"
        j_dir = j_root / "journal"
        v3.restore_journal_v3(q21["archive"], q21["archive_sha"], j_dir, prof, col, sha256(col), mode="development")
        att = "ct1-dev80-888888888888"

        def launch_xp_child(phase, cutoff, ready_by, op):
            proc = subprocess.run(
                [sys.executable, "-I", "-B", "-c", f"print('phase:{phase}')"],
                cwd=self.root,
                capture_output=True,
                text=True,
                timeout=30,
                check=True,
            )
            self.assertEqual(proc.stdout.strip(), f"phase:{phase}")
            rec = closed_receipt(proc.returncode)
            publish_slot(op / f"{phase}-supervisor.json", rec)
            return rec

        start = __import__("time").monotonic()
        proj, _ = v3._orchestrate_v3(j_dir, prof, attempt_id=att, mode="development", cell_started=start, launch=launch_xp_child)
        self.assertEqual(proj.job_count, 2)
        closure = json.loads((j_dir / "admissions/002/closure.json").read_bytes())
        self.assertEqual(closure["terminal_closure"], "VERIFIED")
        self.assertEqual(set(closure["process_receipts_sha256"]), {"setup", "probe", "worker"})

    def test_budget_sensitivity_surfaces_uncertainty_without_fit_guarantee(self):
        report = v3.budget_sensitivity_v3()
        self.assertFalse(report["fit_guarantee"])
        self.assertEqual(report["resource_admission"], "NOT_GRANTED")
        self.assertEqual(report["aggregate_job_count_policy"], "OWNER_UNCAPPED")
        self.assertEqual(report["scientific_cost_max_jobs"], 4)
        self.assertTrue(report["unknown_new_run_latency_and_vram_beyond_3205_input"])
        by_id = {row["id"]: row for row in report["scenarios"]}
        self.assertFalse(by_id["S0_q21_1x"]["exceeds_scientific_four_job_cap_q21_overhead"])
        self.assertTrue(by_id["S2_f_200s"]["exceeds_scientific_four_job_cap_q21_overhead"])
        self.assertTrue(by_id["S3_watchdog_600s"]["exceeds_scientific_four_job_cap_conservative"])

    def test_notebook_rendering_determinism_empty_outputs_compile_and_isolated_preflight(self):
        fx = make_synthetic_contract5_plan_and_envelope()
        q21 = build_synthetic_q21_archive(self.root, fx)
        # Build a miniature self-contained capsule with all current repo safeshift/scripts/configs files.
        capsule = self.root / "mini_capsule"
        inv_old = json.loads((ROOT / "configs/ct1_e2/successor_source_inventory.v2.json").read_bytes())["files"]
        freeze_v5 = json.loads((ROOT / "configs/ct1_e2/successor_implementation_freeze.v5.json").read_bytes())
        src_files = sorted(
            set(inv_old)
            | set(freeze_v5["files"])
            | set(v3.NATIVE_CLOSURE_25)
            | {
                p.relative_to(ROOT).as_posix()
                for folder in ("safeshift", "scripts", "configs")
                for p in (ROOT / folder).rglob("*")
                if p.is_file()
                and p.suffix in (".py", ".json", ".txt")
                and "__pycache__" not in p.parts
                and p.relative_to(ROOT).as_posix() != builder.BINDING_REL
            }
            | {"docs/research/CT1_DEVELOPMENT80_Q21_V3_PREPARATION_20261204.md"}
        )
        source_sha = {}
        for rel in src_files:
            raw = (ROOT / rel).read_bytes()
            dst = capsule / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(raw)
            source_sha[rel] = sha256(raw)

        prof = {**q21["v3_profile"], "source_sha256": source_sha}
        (capsule / "qualification-plan.json").write_bytes(fx["plan_v5_raw"])
        (capsule / "qualification-envelope.v8.json").write_bytes(fx["env_v5_raw"])
        (capsule / "qualification-history.v8.json").write_bytes(
            (ROOT / "configs/ct1_e2/qualification_history_snapshot.v8.json").read_bytes()
        )
        (capsule / v3.SOURCE_MARKER).write_bytes(json_bytes(prof))

        # Determinism, empty outputs, AST compile across all 3 modes (qualification absent).
        self.assertEqual(builder.MODES, ("preflight", "development", "continuation"))
        for mode in builder.MODES:
            b1 = builder.render_notebook(prof, mode)
            b2 = builder.render_notebook(prof, mode)
            self.assertEqual(b1, b2)
            builder.verify_notebook_bytes(b1)
        with self.assertRaises(ValueError):
            builder.render_notebook(prof, "qualification")

        # Isolated python -I -B preflight on actual standalone capsule (no .git!).
        pf = builder.run_isolated_preflight(capsule, prof)
        self.assertEqual(pf["status"], "TECHNICAL_PREPARED_NOT_RUN")
        self.assertEqual(pf["release"], "NOT_GRANTED")
        self.assertEqual(pf["native_parity"], "VERIFIED_25_FILES_13455744")
        self.assertEqual(pf["model_calls"], 0)
        self.assertFalse(pf["weights_loaded"])
        self.assertFalse(pf["real_images_opened"])
        self.assertTrue(pf["capsule_plan_verified"])
        self.assertTrue(pf["capsule_envelope_verified"])


if __name__ == "__main__":
    unittest.main()
