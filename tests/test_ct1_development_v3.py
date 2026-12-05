"""Comprehensive synthetic CPU acceptance tests for Development80/continuation v3.

Exercises null-pin authority guards, 25-file native parity tamper rejection,
immutable Q21 journal handover, pending-only continuation with orphan intents
and failures, 80/240 contract-5 scoring R2 compatibility (including Level02/03
and P != R01), 5+ job unbounded raw custody with truthful frozen-scorer block,
negative security/custody/allowlist cases, budget sensitivity, real stdlib child
supervision, and deterministic closed notebook preflight.
"""

import base64
from dataclasses import asdict
import hashlib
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


def make_four_receipt_bundle(
    base_profile,
    *,
    mode,
    attempt_id,
    parent_archive_sha,
    parent_profile_sha,
    terminal_status="COMPLETE",
    owner_ref="synthetic-owner-grant-ref",
    operator_ref="synthetic-operator-stop-receipt",
    auditor_session="synthetic-auditor-session",
):
    """Build a valid synthetic 4-receipt authority bundle for CPU testing (never real authority)."""
    collection_raw = json_bytes(
        {
            "schema": "ct1-development-collection-v3",
            "status": "OPERATOR_VERIFIED_TERMINAL",
            "archive_sha256": parent_archive_sha,
            "parent_profile_sha256": parent_profile_sha,
            "terminal_status": terminal_status,
            "old_session_stopped": True,
            "stop_session_verified": True,
            "operator_reference": operator_ref,
        }
    )
    collection_sha = sha256(collection_raw)
    release_raw = json_bytes(
        {
            "schema": "ct1-development-release-receipt-v3",
            "status": "OWNER_GRANTED_EXACT_SOURCE",
            "attempt_id": attempt_id,
            "scope": {
                "mode": mode,
                "preparation_source_commit": base_profile["preparation_source_commit"],
                "native_source_commit": base_profile["native_source_commit"],
                "plan_sha256": base_profile["plan_sha256"],
                "envelope_sha256": base_profile["envelope_sha256"],
                "implementation_sha256": base_profile["implementation_sha256"],
                "successor_contract_version": 5,
                "parent_archive_sha256": parent_archive_sha,
                "parent_profile_sha256": parent_profile_sha,
                "per_job_seconds": 5400,
                "aggregate_job_count_policy": "OWNER_UNCAPPED",
                "scientific_cost_max_jobs": 4,
                "no_retry": True,
                "platform": "PRIVATE_KAGGLE_OWNER_UI",
            },
            "owner_authority_reference": owner_ref,
        }
    )
    resource_raw = json_bytes(
        {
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
    )
    audit_raw = json_bytes(
        {
            "schema": "ct1-development-audit-v3",
            "status": "PASS",
            "preparation_source_commit": base_profile["preparation_source_commit"],
            "native_source_commit": base_profile["native_source_commit"],
            "auditor_session": auditor_session,
            "blocking_findings": [],
        }
    )
    return {
        "release_raw": release_raw,
        "collection_raw": collection_raw,
        "resource_raw": resource_raw,
        "audit_raw": audit_raw,
    }


def make_mini_capsule(dst_dir, base_profile, fx):
    """Build a self-contained code capsule on disk (no .git) matching current repo source files."""
    dst_dir.mkdir(parents=True, exist_ok=True)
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
        target = dst_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        source_sha[rel] = sha256(raw)
    prof = {**base_profile, "source_sha256": source_sha}
    (dst_dir / "qualification-plan.json").write_bytes(fx["plan_v5_raw"])
    (dst_dir / "qualification-envelope.v8.json").write_bytes(fx["env_v5_raw"])
    (dst_dir / "qualification-history.v8.json").write_bytes(
        (ROOT / "configs/ct1_e2/qualification_history_snapshot.v8.json").read_bytes()
    )
    (dst_dir / v3.SOURCE_MARKER).write_bytes(json_bytes(prof))
    return prof


class TestDevelopmentV3Preparation(unittest.TestCase):
    def test_exact_v8_runtime_transition_preserves_prefix_and_rotates_same_source(self):
        artifact = ROOT / "data/processed/ct1-development80-run-after-v7-20261205"
        staged = (ROOT / "data/processed/ct1-development80-owner-error-20261205/cpu-launcher-repair"
                  / "actual-activated-job2/input1-source-v3")
        anchor = v3.V8_TRANSITION_ANCHOR
        root = artifact / "outputs" / anchor["attempt_id"]
        archive = root / f"{anchor['attempt_id']}-journal.zip"
        if not archive.is_file() or not (staged / v3.SOURCE_MARKER).is_file():
            self.skipTest("local sealed v8 inputs absent")
        collection = (artifact / v3.COLLECTION_MARKER).read_bytes()
        self.assertEqual(sha256(collection), anchor["collection_sha256"])
        old = json.loads((staged / v3.SOURCE_MARKER).read_bytes())
        profile = {**old, "preparation_source_commit": SYNTH_PREP_COMMIT,
                   "campaign_handover_source_commit": anchor["source_commit"],
                   "runtime_vram_mitigation": v3.MITIGATION_ID}
        plan = (staged / "qualification-plan.json").read_bytes()
        slots = admit(plan, plan_sha256=profile["plan_sha256"], source_commit=v3.NATIVE_SOURCE_COMMIT)
        self.assertEqual(v3.campaign_binding_sha256(profile), anchor["campaign_binding_sha256"])
        bundle = make_four_receipt_bundle(
            profile, mode="continuation", attempt_id="ct1-dev80-000000000003",
            parent_archive_sha=anchor["archive_sha256"], parent_profile_sha=anchor["profile_sha256"],
        )
        scope = {key: profile[key] for key in v3.RUNTIME_TRANSITION_FIELDS}
        scope.update(campaign_binding_sha256=anchor["campaign_binding_sha256"],
                     parent_archive_sha256=anchor["archive_sha256"], parent_profile_sha256=anchor["profile_sha256"],
                     collection_sha256=anchor["collection_sha256"])
        release = json.loads(bundle["release_raw"])
        release["scope"].update(scope)
        bundle.update(release_raw=json_bytes(release), collection_raw=collection,
                      resource_raw=json_bytes({**json.loads(bundle["resource_raw"]), **scope}),
                      audit_raw=json_bytes({**json.loads(bundle["audit_raw"]), **scope}))

        def activate(receipts):
            return builder.activate_profile_v3(
                ROOT, SYNTH_PREP_COMMIT, mode="continuation", plan_raw=plan,
                parent_archive_sha256=anchor["archive_sha256"], parent_profile_sha256=anchor["profile_sha256"],
                base_profile=profile, **receipts,
            )

        self.assertEqual(activate(bundle)[0]["runtime_vram_mitigation"], v3.MITIGATION_ID)
        for key in ("release_raw", "resource_raw", "audit_raw"):
            tampered_receipt = json.loads(bundle[key])
            fields = tampered_receipt["scope"] if key == "release_raw" else tampered_receipt
            fields.pop("runtime_vram_mitigation")
            with self.subTest(receipt=key), self.assertRaises(PermissionError):
                activate({**bundle, key: json_bytes(tampered_receipt)})
        for updated, mode in (({**profile, "campaign_handover_source_commit": "f"*40}, "continuation"),
                              ({**old, "runtime_vram_mitigation": v3.MITIGATION_ID}, "continuation"),
                              (profile, "development")):
            with self.assertRaisesRegex(ValueError, "RUNTIME_TRANSITION_PROFILE"):
                v3.validate_runtime_transition_profile(updated, mode=mode)
        with self.assertRaisesRegex(ValueError, "RUNTIME_FIRST_PARENT_ANCHOR"):
            tampered = json_bytes({**json.loads(collection), "operator_reference": "altered"})
            v3.restore_journal_v3(archive, anchor["archive_sha256"], self.root / "tampered",
                                  profile, tampered, sha256(tampered), mode="continuation")

        parent_dir = self.root / "raw_parent"
        parent_dir.mkdir()
        shutil.copy2(archive, parent_dir / archive.name)
        with self.assertRaisesRegex(ValueError, "RAW_ZIP"):
            v3.resolve_parent_archive_bytes(parent_dir, json.loads((root / v3.PARENT_MARKER).read_bytes()),
                                            expected_archive_sha256=anchor["archive_sha256"],
                                            expected_profile_sha256=anchor["profile_sha256"], allow_raw_zip=False)

        archive_sha = anchor["archive_sha256"]
        for i in (3, 4, 5):
            j = self.root / f"transition_job_{i}/journal"
            v3.restore_journal_v3(archive, archive_sha, j, profile, collection, sha256(collection), mode="continuation")
            pending = control.pending_slots(slots, j / "calls")
            self.assertEqual([(s.ordinal, s.case_id, s.arm) for s in pending],
                             [(s.ordinal, s.case_id, s.arm) for s in slots[5:]])
            if i == 3:
                with ZipFile(archive) as sealed:
                    for member in sealed.namelist():
                        if member != "transport.json":
                            self.assertEqual((j / member).read_bytes(), sealed.read(member))
                self.assertEqual(json.loads((j / "custody/002.json").read_bytes())["source_transition"]["to_source_commit"],
                                 SYNTH_PREP_COMMIT)
            else:
                edge = json.loads((j / f"custody/{i-1:03}.json").read_bytes())
                self.assertEqual(edge["runtime_binding"]["runtime_vram_mitigation"], v3.MITIGATION_ID)

            def launch(phase, cutoff, readiness, op):
                receipt = closed_receipt(0)
                publish_slot(op / f"{phase}-supervisor.json", receipt)
                return receipt

            attempt = f"ct1-dev80-{i:012x}"
            proj, _ = v3._orchestrate_v3(j, profile, attempt_id=attempt, mode="continuation",
                                          cell_started=1000.0, launch=launch, clock=lambda: 1001.0)
            reserve = json.loads((j / f"admissions/{i:03}/reservation.json").read_bytes())
            self.assertEqual(reserve["runtime_vram_mitigation"], v3.MITIGATION_ID)
            archive = j.parent / f"{attempt}-journal.zip"
            archive_sha = v3.export_journal_v3(j, profile, archive)
            collection = make_collection_raw(archive_sha, sha256(json_bytes(profile)))
            profile = {**profile, "collection_receipt_sha256": sha256(collection)}
        self.assertEqual(proj.job_count, 5)
        self.assertEqual(proj.scientific_cost_cap_status, "SCIENTIFIC_COST_CAP_EXCEEDED")
        self.assertTrue(proj.all_raw_retained)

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

        # PREP-04: Recompressed/reordered synthetic Q21 archive (identical files, different outer SHA) MUST be rejected!
        with ZipFile(q21["archive"]) as z:
            members = {n: z.read(n) for n in z.namelist()}
        reordered_zip = self.root / "reordered_q21.zip"
        with ZipFile(reordered_zip, "w", compression=ZIP_DEFLATED) as z:
            for k in reversed(sorted(members)):
                z.writestr(k, members[k])
        reordered_sha = sha256(reordered_zip.read_bytes())
        self.assertNotEqual(reordered_sha, q21["archive_sha"])
        col_reordered = make_collection_raw(reordered_sha, q21["q21_profile_sha"])
        with self.assertRaisesRegex(ValueError, "Q21_ARCHIVE_ANCHOR_MISMATCH"):
            v3.restore_journal_v3(
                reordered_zip, reordered_sha, self.root / "bad_reordered", prof, col_reordered, sha256(col_reordered), mode="development"
            )

        # Path traversal inside archive rejected even when outer SHA matches expected anchor.
        members_trav = {**members, "../escape.json": b"{}"}
        bad_zip = self.root / "traversal.zip"
        with ZipFile(bad_zip, "w", compression=ZIP_DEFLATED) as z:
            for k, val in members_trav.items():
                z.writestr(k, val)
        bad_sha = sha256(bad_zip.read_bytes())
        prof_matching_bad = {**prof, "qualification_parent": {**prof["qualification_parent"], "archive_sha256": bad_sha}}
        col_bad = make_collection_raw(bad_sha, q21["q21_profile_sha"])
        with self.assertRaisesRegex(ValueError, "ARCHIVE_MEMBER"):
            v3.restore_journal_v3(bad_zip, bad_sha, self.root / "bad4", prof_matching_bad, col_bad, sha256(col_bad), mode="development")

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

    def test_prep01_standalone_launcher_help_and_sealed_scripts_import_under_isolated_python(self):
        """PREP-01: python -I -B launcher --help, sealed null-pin denial, and CHILD_V3 lazy `scripts` import."""
        import subprocess

        fx = make_synthetic_contract5_plan_and_envelope()
        q21 = build_synthetic_q21_archive(self.root, fx)
        capsule = self.root / "prep01_capsule"
        prof = make_mini_capsule(capsule, q21["v3_profile"], fx)

        # 1) Standalone launcher --help under `python -I -B` (no PYTHONPATH, cwd outside repo).
        help_proc = subprocess.run(
            [sys.executable, "-I", "-B", str(capsule / "scripts/run_ct1_development_v3.py"), "--help"],
            cwd=self.root,
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(help_proc.returncode, 0, msg=help_proc.stderr)
        self.assertIn("--profile", help_proc.stdout)

        # 2) Standalone launcher execution under `python -I -B` reaches fail-closed null-pin PermissionError (not ImportError).
        deny_proc = subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                str(capsule / "scripts/run_ct1_development_v3.py"),
                "--mode",
                "development",
                "--profile",
                str(capsule / v3.SOURCE_MARKER),
            ],
            cwd=self.root,
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertNotEqual(deny_proc.returncode, 0)
        self.assertIn("DEVELOPMENT_V3_BLOCKED_NOT_GRANTED", deny_proc.stderr)
        self.assertNotIn("ModuleNotFoundError", deny_proc.stderr)

        # 3) CHILD_V3 supports lazy `from scripts import run_ct1_native_pilot` inside `python -I -B`.
        seal = sha256(json_bytes(prof))
        inventory = tuple(prof["source_sha256"])
        executable = tuple(p for p in inventory if p.endswith(".py"))
        lazy_probe = builder.CHILD_V3 + "\nfrom scripts import run_ct1_native_pilot as common\nprint('LAZY_SCRIPTS_OK:' + str(callable(common.require_closed_phase)))\n"
        lazy_proc = subprocess.run(
            [sys.executable, "-I", "-B", "-c", lazy_probe],
            input=json.dumps([str(capsule), prof, seal, inventory, executable]),
            cwd=self.root,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(lazy_proc.returncode, 0, msg=lazy_proc.stderr)
        self.assertIn("LAZY_SCRIPTS_OK:True", lazy_proc.stdout)

    def test_prep02_private_phase_modes_enforce_4_receipt_authority_before_config_and_bind_config(self):
        """PREP-02: Forged a*64 pins in setup/probe/worker/finalize fail authority BEFORE touching --config."""
        fx = make_synthetic_contract5_plan_and_envelope()
        q21 = build_synthetic_q21_archive(self.root, fx)
        capsule = self.root / "prep02_capsule"
        prof = make_mini_capsule(capsule, q21["v3_profile"], fx)
        forged_prof = {
            **prof,
            "release": "OWNER_LIVE_PINNED",
            "development_release_sha256": "a" * 64,
            "collection_receipt_sha256": "a" * 64,
            "resource_admission_sha256": "a" * 64,
            "audit_receipt_sha256": "a" * 64,
        }
        (capsule / v3.SOURCE_MARKER).write_bytes(json_bytes(forged_prof))
        empty_input = self.root / "empty_input"
        empty_input.mkdir()

        for phase in ("setup", "probe", "worker", "finalize"):
            with self.assertRaisesRegex(PermissionError, "DEVELOPMENT_V3_AUTHORITY_RECEIPTS_MISSING"):
                v3.main(
                    [
                        "--mode",
                        phase,
                        "--profile",
                        str(capsule / v3.SOURCE_MARKER),
                        "--input-root",
                        str(empty_input),
                        "--config",
                        str(self.root / "NO_SUCH_CONFIG.json"),
                    ]
                )

        # Now place genuine valid 4 receipts + parent marker in input_root, and verify config identity binding!
        att2 = "ct1-dev80-a1b2c3d4e5f6"
        bundle = make_four_receipt_bundle(
            prof,
            mode="development",
            attempt_id=att2,
            parent_archive_sha=q21["archive_sha"],
            parent_profile_sha=q21["q21_profile_sha"],
        )
        pinned, _, _, _, _ = builder.activate_profile_v3(
            ROOT,
            prof["preparation_source_commit"],
            mode="development",
            plan_raw=fx["plan_v5_raw"],
            release_raw=bundle["release_raw"],
            collection_raw=bundle["collection_raw"],
            resource_raw=bundle["resource_raw"],
            audit_raw=bundle["audit_raw"],
            parent_archive_sha256=q21["archive_sha"],
            parent_profile_sha256=q21["q21_profile_sha"],
            base_profile=prof,
        )
        (capsule / v3.SOURCE_MARKER).write_bytes(json_bytes(pinned))
        inp = self.root / "valid_input"
        (inp / "receipts").mkdir(parents=True)
        (inp / "receipts" / v3.RELEASE_MARKER).write_bytes(bundle["release_raw"])
        (inp / "receipts" / v3.COLLECTION_MARKER).write_bytes(bundle["collection_raw"])
        (inp / "receipts" / v3.RESOURCE_MARKER).write_bytes(bundle["resource_raw"])
        (inp / "receipts" / v3.AUDIT_MARKER).write_bytes(bundle["audit_raw"])
        (inp / "parent").mkdir()
        (inp / "parent" / "ct1-development-parent.v2.json").write_bytes(
            json_bytes(
                {
                    "profile_sha256": q21["q21_profile_sha"],
                    "archive": q21["archive"].name,
                    "archive_sha256": q21["archive_sha"],
                }
            )
        )
        j_dir = self.root / "phase_job/journal"
        v3.restore_journal_v3(
            q21["archive"], q21["archive_sha"], j_dir, pinned, bundle["collection_raw"], sha256(bundle["collection_raw"]), mode="development"
        )

        # Wrong attempt_id in config is rejected before reconstruct_v3 / _phase_v3.
        bad_cfg = self.root / "bad_cfg.json"
        bad_cfg.write_bytes(
            json_bytes(
                {
                    "attempt_id": "ct1-dev80-000000000000",
                    "mode": "development",
                    "repo": str(capsule),
                    "envelope": str(capsule / "qualification-envelope.v8.json"),
                    "journal": str(j_dir),
                }
            )
        )
        with self.assertRaisesRegex(PermissionError, "PHASE_CONFIG_IDENTITY"):
            v3.main(
                [
                    "--mode",
                    "finalize",
                    "--profile",
                    str(capsule / v3.SOURCE_MARKER),
                    "--profile-sha256",
                    sha256(json_bytes(pinned)),
                    "--input-root",
                    str(inp),
                    "--config",
                    str(bad_cfg),
                ]
            )

        # Matching finalize config succeeds after full 4-receipt validation!
        good_cfg = self.root / "good_cfg.json"
        good_cfg.write_bytes(
            json_bytes(
                {
                    "attempt_id": att2,
                    "mode": "development",
                    "repo": str(capsule),
                    "envelope": str(capsule / "qualification-envelope.v8.json"),
                    "journal": str(j_dir),
                }
            )
        )
        proj, _ = v3.main(
            [
                "--mode",
                "finalize",
                "--profile",
                str(capsule / v3.SOURCE_MARKER),
                "--profile-sha256",
                sha256(json_bytes(pinned)),
                "--input-root",
                str(inp),
                "--config",
                str(good_cfg),
            ]
        )
        self.assertEqual(proj.job_count, 1)

    def test_prep03_rotating_per_job_authority_pins_preserve_immutable_journal_across_continuation(self):
        """PREP-03: Job 2 (dev) and Job 3 (cont) use distinct rotating 4-receipt bundles on immutable journals."""
        fx = make_synthetic_contract5_plan_and_envelope()
        q21 = build_synthetic_q21_archive(self.root, fx)
        base = q21["v3_profile"]
        slots = fx["slots"]

        # Job 2: activate with Bundle 2 (Q21 parent).
        att2 = "ct1-dev80-202020202020"
        b2 = make_four_receipt_bundle(
            base,
            mode="development",
            attempt_id=att2,
            parent_archive_sha=q21["archive_sha"],
            parent_profile_sha=q21["q21_profile_sha"],
            owner_ref="synthetic-grant-job2",
            operator_ref="synthetic-stop-q21",
        )
        prof2, _, _, _, _ = builder.activate_profile_v3(
            ROOT,
            base["preparation_source_commit"],
            mode="development",
            plan_raw=fx["plan_v5_raw"],
            release_raw=b2["release_raw"],
            collection_raw=b2["collection_raw"],
            resource_raw=b2["resource_raw"],
            audit_raw=b2["audit_raw"],
            parent_archive_sha256=q21["archive_sha"],
            parent_profile_sha256=q21["q21_profile_sha"],
            base_profile=base,
        )
        prof2_sha = sha256(json_bytes(prof2))
        j2_root = self.root / "rot_job2"
        j2_dir = j2_root / "journal"
        v3.restore_journal_v3(
            q21["archive"], q21["archive_sha"], j2_dir, prof2, b2["collection_raw"], sha256(b2["collection_raw"]), mode="development"
        )
        handover_bytes_j2 = (j2_dir / v3.HANDOVER_RECORD).read_bytes()
        custody1_bytes_j2 = (j2_dir / "custody/001.json").read_bytes()

        now = [400.0]

        def launch_j2(phase, cutoff, ready_by, op):
            now[0] += 4.0
            if phase == "worker":
                for s in slots[:120]:
                    txt = '{"safety_level":"Level04"}' if s.arm in ("A", "D") else F_WIRE5_UNKNOWN_EMPTY
                    write_synthetic_slot_raw(j2_dir / "calls" / f"{s.ordinal:03}", s, att2, txt)
            rec = closed_receipt(0)
            publish_slot(op / f"{phase}-supervisor.json", rec)
            return rec

        v3._orchestrate_v3(j2_dir, prof2, attempt_id=att2, mode="development", cell_started=399.0, launch=launch_j2, clock=lambda: now[0])
        adm2_res_bytes = (j2_dir / "admissions/002/reservation.json").read_bytes()
        adm2_clo_bytes = (j2_dir / "admissions/002/closure.json").read_bytes()
        j2_zip = j2_root / f"{att2}-journal.zip"
        j2_sha = v3.export_journal_v3(j2_dir, prof2, j2_zip)

        # Job 3: rotate ALL 4 authority receipts + new attempt_id -> distinct profile SHA256!
        att3 = "ct1-dev80-303030303030"
        b3 = make_four_receipt_bundle(
            base,
            mode="continuation",
            attempt_id=att3,
            parent_archive_sha=j2_sha,
            parent_profile_sha=prof2_sha,
            owner_ref="synthetic-grant-job3",
            operator_ref="synthetic-stop-job2",
            auditor_session="synthetic-auditor-session-r2",
        )
        prof3, _, _, _, _ = builder.activate_profile_v3(
            ROOT,
            base["preparation_source_commit"],
            mode="continuation",
            plan_raw=fx["plan_v5_raw"],
            release_raw=b3["release_raw"],
            collection_raw=b3["collection_raw"],
            resource_raw=b3["resource_raw"],
            audit_raw=b3["audit_raw"],
            parent_archive_sha256=j2_sha,
            parent_profile_sha256=prof2_sha,
            base_profile=base,
        )
        prof3_sha = sha256(json_bytes(prof3))
        self.assertNotEqual(prof3_sha, prof2_sha)
        self.assertEqual(v3.campaign_binding_sha256(prof2), v3.campaign_binding_sha256(prof3))

        j3_root = self.root / "rot_job3"
        j3_dir = j3_root / "journal"
        v3.restore_journal_v3(
            j2_zip, j2_sha, j3_dir, prof3, b3["collection_raw"], sha256(b3["collection_raw"]), mode="continuation"
        )
        # All immutable prior files MUST stay byte-identical!
        self.assertEqual((j3_dir / "binding.json").read_bytes(), q21["q_binding_bytes"])
        self.assertEqual((j3_dir / v3.HANDOVER_RECORD).read_bytes(), handover_bytes_j2)
        self.assertEqual((j3_dir / "custody/001.json").read_bytes(), custody1_bytes_j2)
        self.assertEqual((j3_dir / "admissions/002/reservation.json").read_bytes(), adm2_res_bytes)
        self.assertEqual((j3_dir / "admissions/002/closure.json").read_bytes(), adm2_clo_bytes)
        custody2 = json.loads((j3_dir / "custody/002.json").read_bytes())
        self.assertEqual(custody2["parent_profile_sha256"], prof2_sha)
        self.assertEqual(custody2["child_profile_sha256"], prof3_sha)

        def launch_j3(phase, cutoff, ready_by, op):
            now[0] += 4.0
            if phase == "worker":
                for s in control.pending_slots(slots, j3_dir / "calls"):
                    txt = '{"safety_level":"Level04"}' if s.arm in ("A", "D") else F_WIRE5_UNKNOWN_EMPTY
                    write_synthetic_slot_raw(j3_dir / "calls" / f"{s.ordinal:03}", s, att3, txt)
            rec = closed_receipt(0)
            publish_slot(op / f"{phase}-supervisor.json", rec)
            return rec

        proj3, _ = v3._orchestrate_v3(j3_dir, prof3, attempt_id=att3, mode="continuation", cell_started=now[0] - 1.0, launch=launch_j3, clock=lambda: now[0])
        self.assertEqual(proj3.job_count, 3)
        self.assertEqual(proj3.records_count, 240)
        j3_zip = j3_root / f"{att3}-journal.zip"
        j3_sha = v3.export_journal_v3(j3_dir, prof3, j3_zip)
        self.assertTrue(v3._is_hex64(j3_sha))

        # Continuation MUST reject Q21 replay!
        col_q21_replay = make_collection_raw(q21["archive_sha"], prof2_sha)
        with self.assertRaisesRegex(ValueError, "CONTINUATION_CANNOT_REPLAY_Q21"):
            v3.restore_journal_v3(
                q21["archive"], q21["archive_sha"], self.root / "bad_replay", prof3, col_q21_replay, sha256(col_q21_replay), mode="continuation"
            )

    def test_prep05_activation_builder_and_cli_forbid_tracked_live_and_reject_unapproved(self):
        """PREP-05: Activation API + CLI work deterministically in non-tracked temp dir, reject UNAPPROVED & --write-tracked."""
        fx = make_synthetic_contract5_plan_and_envelope()
        q21 = build_synthetic_q21_archive(self.root, fx)
        base = q21["v3_profile"]
        b_ok = make_four_receipt_bundle(
            base,
            mode="development",
            attempt_id="ct1-dev80-555555555555",
            parent_archive_sha=q21["archive_sha"],
            parent_profile_sha=q21["q21_profile_sha"],
        )
        pinned, rel, _, _, _ = builder.activate_profile_v3(
            ROOT,
            base["preparation_source_commit"],
            mode="development",
            plan_raw=fx["plan_v5_raw"],
            release_raw=b_ok["release_raw"],
            collection_raw=b_ok["collection_raw"],
            resource_raw=b_ok["resource_raw"],
            audit_raw=b_ok["audit_raw"],
            parent_archive_sha256=q21["archive_sha"],
            parent_profile_sha256=q21["q21_profile_sha"],
            base_profile=base,
        )
        self.assertEqual(pinned["release"], "OWNER_LIVE_PINNED")
        self.assertEqual(rel["attempt_id"], "ct1-dev80-555555555555")
        nb_live = builder.render_notebook(pinned, "development")
        self.assertEqual(nb_live, builder.render_notebook(pinned, "development"))
        builder.verify_notebook_bytes(nb_live)
        self.assertIn(b"OWNER_LIVE_PINNED", nb_live)

        # UNAPPROVED receipt rejected before activation.
        bad_audit = json_bytes({**json.loads(b_ok["audit_raw"]), "status": "UNAPPROVED_PENDING"})
        with self.assertRaisesRegex(PermissionError, "UNAPPROVED"):
            builder.activate_profile_v3(
                ROOT,
                base["preparation_source_commit"],
                mode="development",
                plan_raw=fx["plan_v5_raw"],
                release_raw=b_ok["release_raw"],
                collection_raw=b_ok["collection_raw"],
                resource_raw=b_ok["resource_raw"],
                audit_raw=bad_audit,
                parent_archive_sha256=q21["archive_sha"],
                parent_profile_sha256=q21["q21_profile_sha"],
                base_profile=base,
            )

        # CLI forbids combining --activate-mode with --write-tracked.
        with self.assertRaisesRegex(ValueError, "ACTIVATED_LIVE_BUILD_FORBIDDEN_IN_TRACKED_PATHS"):
            builder.main(["--commit", "a" * 40, "--activate-mode", "development", "--write-tracked"])

    def test_supervise_v3_bounded_export_deadline_and_failure_export_custody(self):
        """Verify _supervise_v3 enforces export deadline and still exports journal+ops on orchestration failure."""
        import time as _time

        fx = make_synthetic_contract5_plan_and_envelope()
        q21 = build_synthetic_q21_archive(self.root, fx)
        prof = q21["v3_profile"]
        col = make_collection_raw(q21["archive_sha"], q21["q21_profile_sha"])

        # Case 1: Already-expired export_deadline -> TimeoutError recorded cleanly, NO final ZIP left behind.
        j1_root = self.root / "exp_timeout_job"
        j1_dir = j1_root / "journal"
        v3.restore_journal_v3(q21["archive"], q21["archive_sha"], j1_dir, prof, col, sha256(col), mode="development")
        att1 = "ct1-dev80-717171717171"
        cfg1 = {
            "repo": str(self.root),
            "journal": str(j1_dir),
            "scratch": str(self.root / "scratch1"),
            "mode": "development",
            "attempt_id": att1,
            "profile": str(self.root / v3.SOURCE_MARKER),
        }
        now = _time.monotonic()
        with patch.object(v3, "_orchestrate_v3", return_value=("ok", b"{}")):
            v3._supervise_v3(cfg1, prof, cell_started=now - 10.0, export_deadline=now - 1.0)
        timing1 = json.loads((j1_root / f"{att1}-export-timing.json").read_bytes())
        self.assertTrue(timing1["export_deadline_enforced"])
        self.assertEqual(timing1["status"], "PARTIAL_OR_FAILED")
        self.assertTrue(any("TimeoutError" in e for e in timing1["export_errors"]))
        self.assertFalse((j1_root / f"{att1}-journal.zip").exists())

        # Case 2: Orchestration raises failure -> journal + operations STILL export cleanly and root_error re-raises!
        j2_root = self.root / "exp_fail_custody"
        j2_dir = j2_root / "journal"
        v3.restore_journal_v3(q21["archive"], q21["archive_sha"], j2_dir, prof, col, sha256(col), mode="development")
        att2 = "ct1-dev80-727272727272"
        op2 = j2_root / "operations" / att2
        op2.mkdir(parents=True)
        publish_slot(op2 / "phase-status.json", {"failure": "synthetic_worker_boom", "phases": ["setup"], "automatic_retry": False})
        cfg2 = {
            "repo": str(self.root),
            "journal": str(j2_dir),
            "scratch": str(self.root / "scratch2"),
            "mode": "development",
            "attempt_id": att2,
            "profile": str(self.root / v3.SOURCE_MARKER),
        }
        now2 = _time.monotonic()
        with patch.object(v3, "_orchestrate_v3", side_effect=RuntimeError("SYNTHETIC_ORCHESTRATION_BOOM")):
            with self.assertRaisesRegex(RuntimeError, "SYNTHETIC_ORCHESTRATION_BOOM"):
                v3._supervise_v3(cfg2, prof, cell_started=now2, export_deadline=now2 + 60.0)
        timing2 = json.loads((j2_root / f"{att2}-export-timing.json").read_bytes())
        self.assertEqual(timing2["status"], "COMPLETE")
        self.assertEqual(timing2["root_error"], "RuntimeError")
        self.assertTrue((j2_root / f"{att2}-journal.zip").is_file())
        self.assertTrue((j2_root / f"{att2}-operations.zip").is_file())

    @unittest.skipUnless(sys.platform == "linux", "Linux ITIMER_REAL SIGALRM export deadline requires Linux")
    def test_real_linux_supervise_v3_hard_export_timeout_sigalrm(self):
        """Real Linux test: supervision.parent_deadline hard-kills a stalled export at cutoff without hanging."""
        import time as _time

        fx = make_synthetic_contract5_plan_and_envelope()
        q21 = build_synthetic_q21_archive(self.root, fx)
        prof = q21["v3_profile"]
        col = make_collection_raw(q21["archive_sha"], q21["q21_profile_sha"])
        j_root = self.root / "linux_sigalrm_job"
        j_dir = j_root / "journal"
        v3.restore_journal_v3(q21["archive"], q21["archive_sha"], j_dir, prof, col, sha256(col), mode="development")
        att = "ct1-dev80-737373737373"
        cfg = {
            "repo": str(self.root),
            "journal": str(j_dir),
            "scratch": str(self.root / "scratch_linux"),
            "mode": "development",
            "attempt_id": att,
            "profile": str(self.root / v3.SOURCE_MARKER),
        }

        def stalled_export(*args, **kwargs):
            _time.sleep(2.5)

        t0 = _time.monotonic()
        with patch.object(v3, "_orchestrate_v3", return_value=("ok", b"{}")), patch.object(
            v3, "export_journal_v3", side_effect=stalled_export
        ):
            v3._supervise_v3(cfg, prof, cell_started=t0, export_deadline=t0 + 0.15)
        elapsed = _time.monotonic() - t0
        self.assertLess(elapsed, 1.2)
        timing = json.loads((j_root / f"{att}-export-timing.json").read_bytes())
        self.assertEqual(timing["export_deadline_mechanism"], "linux_itimer_sigalrm")
        self.assertEqual(timing["status"], "PARTIAL_OR_FAILED")
        self.assertTrue(any("SUPERVISED_PARENT_DEADLINE_DEV_V3_JOURNAL" in e for e in timing["export_errors"]))
        self.assertFalse((j_root / f"{att}-journal.zip").exists())

    def test_parent_transport_b64_roundtrip_q21_continuation_over_64kib_and_readonly_mount(self):
        """Strict ASCII Base64 parent transport roundtrips Q21, multi-job continuations, >64 KiB archives, and RO mounts."""
        fx = make_synthetic_contract5_plan_and_envelope()
        q21 = build_synthetic_q21_archive(self.root, fx)
        base = q21["v3_profile"]
        slots = fx["slots"]
        scratch_root = self.root / "separate_scratch"
        scratch_root.mkdir()

        # 1. Q21 initial parent transport (NO raw .zip in mount!).
        q21_mount = self.root / "q21_b64_mount"
        q21_manifest = v3.write_parent_transport_b64(
            q21["archive"],
            q21_mount,
            parent_profile_sha256=q21["q21_profile_sha"],
            expected_archive_sha256=q21["archive_sha"],
        )
        self.assertEqual(q21_manifest["schema"], v3.PARENT_TRANSPORT_SCHEMA)
        self.assertEqual(q21_manifest["encoding"], v3.PARENT_TRANSPORT_ENCODING)
        self.assertEqual(q21_manifest["archive"], q21["archive"].name)
        self.assertEqual(q21_manifest["transport"], q21["archive"].name + ".b64")
        self.assertEqual(q21_manifest["archive_sha256"], q21["archive_sha"])
        self.assertFalse((q21_mount / q21["archive"].name).exists())

        q21_parent_val = {
            "schema": "ct1-development-parent-v2",
            "profile_sha256": q21["q21_profile_sha"],
            "archive": q21["archive"].name,
            "archive_sha256": q21["archive_sha"],
        }
        (q21_mount / "ct1-development-parent.v2.json").write_bytes(json_bytes(q21_parent_val))

        # Verify exclusive no-overwrite on write_parent_transport_b64.
        with self.assertRaises(FileExistsError):
            v3.write_parent_transport_b64(
                q21["archive"],
                q21_mount,
                parent_profile_sha256=q21["q21_profile_sha"],
                expected_archive_sha256=q21["archive_sha"],
            )

        # Read-only input mount test (on Linux chmod 0555; on Windows verify no files written into mount).
        if sys.platform == "linux":
            os.chmod(q21_mount, 0o555)
        try:
            mount_before = sorted(p.name for p in q21_mount.iterdir())
            att2 = "ct1-dev80-818181818181"
            b2 = make_four_receipt_bundle(
                base,
                mode="development",
                attempt_id=att2,
                parent_archive_sha=q21["archive_sha"],
                parent_profile_sha=q21["q21_profile_sha"],
                owner_ref="synthetic-b64-job2",
                operator_ref="synthetic-b64-stop-q21",
            )
            prof2, _, _, _, _ = builder.activate_profile_v3(
                ROOT,
                base["preparation_source_commit"],
                mode="development",
                plan_raw=fx["plan_v5_raw"],
                release_raw=b2["release_raw"],
                collection_raw=b2["collection_raw"],
                resource_raw=b2["resource_raw"],
                audit_raw=b2["audit_raw"],
                parent_archive_sha256=q21["archive_sha"],
                parent_profile_sha256=q21["q21_profile_sha"],
                base_profile=base,
            )
            prof2_sha = sha256(json_bytes(prof2))
            j2_root = self.root / "b64_job2"
            j2_dir = j2_root / "journal"
            owned_parent_tmp = None
            with v3.materialize_parent_archive(
                q21_mount,
                q21_parent_val,
                scratch_root=scratch_root,
                expected_archive_sha256=q21["archive_sha"],
                expected_profile_sha256=q21["q21_profile_sha"],
                allow_raw_zip=False,
            ) as (mat_zip, src_kind, marker):
                self.assertEqual(src_kind, "base64_transport")
                self.assertEqual(marker, q21_manifest)
                self.assertTrue(mat_zip.is_relative_to(scratch_root))
                self.assertEqual(sha256(mat_zip.read_bytes()), q21["archive_sha"])
                owned_parent_tmp = mat_zip.parent
                v3.restore_journal_v3(
                    mat_zip, q21["archive_sha"], j2_dir, prof2, b2["collection_raw"], sha256(b2["collection_raw"]), mode="development"
                )
            # Owned temp scratch MUST be cleaned up on context exit, and mount MUST remain untouched!
            self.assertFalse(owned_parent_tmp.exists())
            self.assertEqual(sorted(p.name for p in q21_mount.iterdir()), mount_before)
        finally:
            if sys.platform == "linux":
                os.chmod(q21_mount, 0o755)

        # 2. Multi-job synthetic continuation chain (Job 2 -> Job 3 -> Job 4) using ONLY .b64 parent transport!
        now = [500.0]

        def run_job(j_dir, prof, att, mode, slice_slots):
            def _launch(phase, cutoff, ready_by, op):
                now[0] += 3.0
                if phase == "worker":
                    for s in slice_slots:
                        txt = '{"safety_level":"Level04"}' if s.arm in ("A", "D") else F_WIRE5_UNKNOWN_EMPTY
                        write_synthetic_slot_raw(j_dir / "calls" / f"{s.ordinal:03}", s, att, txt)
                rec = closed_receipt(0)
                publish_slot(op / f"{phase}-supervisor.json", rec)
                return rec

            return v3._orchestrate_v3(j_dir, prof, attempt_id=att, mode=mode, cell_started=now[0] - 1.0, launch=_launch, clock=lambda: now[0])

        run_job(j2_dir, prof2, att2, "development", slots[:80])
        j2_zip = j2_root / f"{att2}-journal.zip"
        j2_sha = v3.export_journal_v3(j2_dir, prof2, j2_zip)

        prev_zip, prev_sha, prev_prof_sha = j2_zip, j2_sha, prof2_sha
        for step, (att_n, slot_slice) in enumerate(
            [("ct1-dev80-828282828282", slots[80:160]), ("ct1-dev80-838383838383", slots[160:240])], start=3
        ):
            mount_n = self.root / f"cont_b64_mount_{step}"
            v3.write_parent_transport_b64(
                prev_zip,
                mount_n,
                parent_profile_sha256=prev_prof_sha,
                expected_archive_sha256=prev_sha,
            )
            parent_v3_val = {
                "schema": "ct1-development-parent-v3",
                "profile_sha256": prev_prof_sha,
                "archive": prev_zip.name,
                "archive_sha256": prev_sha,
            }
            (mount_n / v3.PARENT_MARKER).write_bytes(json_bytes(parent_v3_val))
            bn = make_four_receipt_bundle(
                base,
                mode="continuation",
                attempt_id=att_n,
                parent_archive_sha=prev_sha,
                parent_profile_sha=prev_prof_sha,
                owner_ref=f"synthetic-b64-job{step}",
                operator_ref=f"synthetic-b64-stop-job{step - 1}",
            )
            profn, _, _, _, _ = builder.activate_profile_v3(
                ROOT,
                base["preparation_source_commit"],
                mode="continuation",
                plan_raw=fx["plan_v5_raw"],
                release_raw=bn["release_raw"],
                collection_raw=bn["collection_raw"],
                resource_raw=bn["resource_raw"],
                audit_raw=bn["audit_raw"],
                parent_archive_sha256=prev_sha,
                parent_profile_sha256=prev_prof_sha,
                base_profile=base,
            )
            jn_root = self.root / f"b64_job{step}"
            jn_dir = jn_root / "journal"
            with v3.materialize_parent_archive(
                mount_n,
                parent_v3_val,
                scratch_root=scratch_root,
                expected_archive_sha256=prev_sha,
                expected_profile_sha256=prev_prof_sha,
                allow_raw_zip=False,
            ) as (mat_zip, src_kind, _):
                self.assertEqual(src_kind, "base64_transport")
                self.assertEqual(sha256(mat_zip.read_bytes()), prev_sha)
                v3.restore_journal_v3(
                    mat_zip, prev_sha, jn_dir, profn, bn["collection_raw"], sha256(bn["collection_raw"]), mode="continuation"
                )
            proj_n, _ = run_job(jn_dir, profn, att_n, "continuation", slot_slice)
            self.assertEqual(proj_n.job_count, step)
            prev_zip = jn_root / f"{att_n}-journal.zip"
            prev_sha = v3.export_journal_v3(jn_dir, profn, prev_zip)
            prev_prof_sha = sha256(json_bytes(profn))
        self.assertEqual(proj_n.records_count, 240)

        # 3. Large archive (>64 KiB encoded Base64) proving reader uses PARENT_TRANSPORT_ENCODED_LIMIT, NOT 64 KiB cap!
        large_zip = self.root / "large-continuation-journal.zip"
        # Truly incompressible deterministic bytes (64 KiB) -> ZIP > 64 KiB -> Base64 > 85 KiB > 65,536 byte controller cap!
        incompressible = b"".join(hashlib.sha256(i.to_bytes(4, "big")).digest() for i in range(2048))
        with ZipFile(large_zip, "w", compression=ZIP_DEFLATED) as zf:
            zf.writestr("payload.bin", incompressible)
        large_raw = large_zip.read_bytes()
        large_sha = sha256(large_raw)
        self.assertGreater(len(large_raw), 55 * 1024)
        large_mount = self.root / "large_b64_mount"
        large_manifest = v3.write_parent_transport_b64(
            large_zip,
            large_mount,
            parent_profile_sha256=prof2_sha,
            expected_archive_sha256=large_sha,
        )
        self.assertGreater(large_manifest["transport_bytes"], 65536)
        large_parent_val = {
            "schema": "ct1-development-parent-v3",
            "profile_sha256": prof2_sha,
            "archive": large_zip.name,
            "archive_sha256": large_sha,
        }
        decoded_large, kind_large, _ = v3.resolve_parent_archive_bytes(
            large_mount,
            large_parent_val,
            expected_archive_sha256=large_sha,
            expected_profile_sha256=prof2_sha,
            allow_raw_zip=False,
        )
        self.assertEqual(kind_large, "base64_transport")
        self.assertEqual(decoded_large, large_raw)

    def test_parent_transport_rejects_kaggle_extracted_dir_ambiguity_invalid_b64_tamper_bounds_and_main_pre_job(self):
        """Reject Kaggle auto-extracted directory, ambiguity, orphan .b64, bad Base64/tamper/schema/bounds/alias, before job reservation."""
        fx = make_synthetic_contract5_plan_and_envelope()
        q21 = build_synthetic_q21_archive(self.root, fx)
        base = q21["v3_profile"]
        parent_val = {
            "schema": "ct1-development-parent-v2",
            "profile_sha256": q21["q21_profile_sha"],
            "archive": q21["archive"].name,
            "archive_sha256": q21["archive_sha"],
        }

        def make_valid_mount(name):
            m = self.root / name
            manifest = v3.write_parent_transport_b64(
                q21["archive"],
                m,
                parent_profile_sha256=q21["q21_profile_sha"],
                expected_archive_sha256=q21["archive_sha"],
            )
            (m / "ct1-development-parent.v2.json").write_bytes(json_bytes(parent_val))
            return m, manifest

        # 1. Exact Kaggle backend auto-extracted layout (`<stem>/` with loose files, no .zip / no .b64) -> FORBIDDEN!
        kaggle_mount = self.root / "kaggle_extracted_parent"
        extracted_dir = kaggle_mount / q21["archive"].stem
        extracted_dir.mkdir(parents=True)
        (extracted_dir / "transport.json").write_bytes(b"{}")
        (kaggle_mount / "ct1-development-parent.v2.json").write_bytes(json_bytes(parent_val))
        with self.assertRaisesRegex(ValueError, "DEVELOPMENT_V3_PARENT_EXTRACTED_DIRECTORY_FORBIDDEN"):
            v3.resolve_parent_archive_bytes(
                kaggle_mount,
                parent_val,
                expected_archive_sha256=q21["archive_sha"],
                expected_profile_sha256=q21["q21_profile_sha"],
            )

        # 2. Prove main() rejects Kaggle-extracted parent BEFORE input_preflight, job_dir, restore, or job reservation!
        att = "ct1-dev80-909090909090"
        b_live = make_four_receipt_bundle(
            base,
            mode="development",
            attempt_id=att,
            parent_archive_sha=q21["archive_sha"],
            parent_profile_sha=q21["q21_profile_sha"],
        )
        src_dir = self.root / "capsule_main_src"
        prof_live = make_mini_capsule(
            src_dir,
            {
                **base,
                "release": "OWNER_LIVE_PINNED",
                "development_release_sha256": sha256(b_live["release_raw"]),
                "collection_receipt_sha256": sha256(b_live["collection_raw"]),
                "resource_admission_sha256": sha256(b_live["resource_raw"]),
                "audit_receipt_sha256": sha256(b_live["audit_raw"]),
            },
            fx,
        )
        inp_root = self.root / "kaggle_inp_main"
        parent_in_inp = inp_root / "datasets" / "nguynanhtn" / "ct1-parent"
        (parent_in_inp / q21["archive"].stem).mkdir(parents=True)
        (parent_in_inp / q21["archive"].stem / "transport.json").write_bytes(b"{}")
        (parent_in_inp / "ct1-development-parent.v2.json").write_bytes(json_bytes(parent_val))
        (parent_in_inp / v3.RELEASE_MARKER).write_bytes(b_live["release_raw"])
        (parent_in_inp / v3.COLLECTION_MARKER).write_bytes(b_live["collection_raw"])
        (parent_in_inp / v3.RESOURCE_MARKER).write_bytes(b_live["resource_raw"])
        (parent_in_inp / v3.AUDIT_MARKER).write_bytes(b_live["audit_raw"])
        with patch.object(v3, "input_preflight") as inp_mock, patch.object(v3, "restore_journal_v3") as rest_mock:
            with self.assertRaisesRegex(ValueError, "DEVELOPMENT_V3_PARENT_EXTRACTED_DIRECTORY_FORBIDDEN"):
                v3.main(
                    [
                        "--mode",
                        "development",
                        "--profile",
                        str(src_dir / v3.SOURCE_MARKER),
                        "--profile-sha256",
                        sha256(json_bytes(prof_live)),
                        "--input-root",
                        str(inp_root),
                        "--cell-started",
                        "1.0",
                    ]
                )
            inp_mock.assert_not_called()
            rest_mock.assert_not_called()

        # 3. Ambiguity: BOTH raw .zip AND .b64/transport marker -> rejected!
        amb_mount, _ = make_valid_mount("ambiguous_mount")
        shutil.copy2(q21["archive"], amb_mount / q21["archive"].name)
        with self.assertRaisesRegex(ValueError, "DEVELOPMENT_V3_AMBIGUOUS_PARENT_ARCHIVE_AND_TRANSPORT"):
            v3.resolve_parent_archive_bytes(
                amb_mount, parent_val, expected_archive_sha256=q21["archive_sha"], expected_profile_sha256=q21["q21_profile_sha"]
            )
        (amb_mount / q21["archive"].name).unlink()
        # Stray unrelated .zip alongside transport marker -> also rejected!
        (amb_mount / "stray.zip").write_bytes(b"PK\x05\x06" + b"\x00" * 18)
        with self.assertRaisesRegex(ValueError, "DEVELOPMENT_V3_AMBIGUOUS_PARENT_ARCHIVE_AND_TRANSPORT"):
            v3.resolve_parent_archive_bytes(
                amb_mount, parent_val, expected_archive_sha256=q21["archive_sha"], expected_profile_sha256=q21["q21_profile_sha"]
            )

        # 4. Orphan .b64 without transport marker -> rejected!
        orphan_mount, _ = make_valid_mount("orphan_b64_mount")
        (orphan_mount / v3.PARENT_TRANSPORT_MARKER).unlink()
        with self.assertRaisesRegex(ValueError, "DEVELOPMENT_V3_ORPHAN_PARENT_TRANSPORT_WITHOUT_MARKER"):
            v3.resolve_parent_archive_bytes(
                orphan_mount, parent_val, expected_archive_sha256=q21["archive_sha"], expected_profile_sha256=q21["q21_profile_sha"]
            )

        # 5. Legacy raw ZIP compatibility (`allow_raw_zip=True`) vs strict transport (`allow_raw_zip=False`).
        raw_mount = self.root / "raw_only_mount"
        raw_mount.mkdir()
        shutil.copy2(q21["archive"], raw_mount / q21["archive"].name)
        raw_bytes, raw_kind, raw_marker = v3.resolve_parent_archive_bytes(
            raw_mount, parent_val, expected_archive_sha256=q21["archive_sha"], expected_profile_sha256=q21["q21_profile_sha"], allow_raw_zip=True
        )
        self.assertEqual(raw_kind, "raw_zip")
        self.assertIsNone(raw_marker)
        self.assertEqual(sha256(raw_bytes), q21["archive_sha"])
        with self.assertRaisesRegex(ValueError, "DEVELOPMENT_V3_RAW_ZIP_DISALLOWED_TRANSPORT_REQUIRED"):
            v3.resolve_parent_archive_bytes(
                raw_mount, parent_val, expected_archive_sha256=q21["archive_sha"], expected_profile_sha256=q21["q21_profile_sha"], allow_raw_zip=False
            )

        # 6. Missing archive completely -> FileNotFoundError.
        empty_mount = self.root / "empty_mount"
        empty_mount.mkdir()
        with self.assertRaisesRegex(FileNotFoundError, "DEVELOPMENT_V3_PARENT_ARCHIVE_MISSING"):
            v3.resolve_parent_archive_bytes(
                empty_mount, parent_val, expected_archive_sha256=q21["archive_sha"], expected_profile_sha256=q21["q21_profile_sha"]
            )

        # 7. Invalid Base64 (bad char, whitespace/newline), tampered bytes/SHA, schema/keys/bool/bounds/traversal/extra .b64.
        bad_b64_mount, manifest = make_valid_mount("bad_b64_char")
        tfile = bad_b64_mount / manifest["transport"]
        corrupt_b64 = b"!" + tfile.read_bytes()[1:]
        tfile.write_bytes(corrupt_b64)
        (bad_b64_mount / v3.PARENT_TRANSPORT_MARKER).write_bytes(
            json_bytes({**manifest, "transport_sha256": sha256(corrupt_b64)})
        )
        with self.assertRaisesRegex(ValueError, "DEVELOPMENT_V3_PARENT_TRANSPORT_BASE64_INVALID"):
            v3.resolve_parent_archive_bytes(
                bad_b64_mount, parent_val, expected_archive_sha256=q21["archive_sha"], expected_profile_sha256=q21["q21_profile_sha"]
            )

        # Whitespace inside Base64 (matching transport_sha256) rejected by validate=True!
        ws_mount, manifest = make_valid_mount("bad_b64_ws")
        ws_file = ws_mount / manifest["transport"]
        ws_b64 = ws_file.read_bytes()[:-1] + b"\n"
        ws_file.write_bytes(ws_b64)
        (ws_mount / v3.PARENT_TRANSPORT_MARKER).write_bytes(json_bytes({**manifest, "transport_sha256": sha256(ws_b64)}))
        with self.assertRaisesRegex(ValueError, "DEVELOPMENT_V3_PARENT_TRANSPORT_BASE64_INVALID"):
            v3.resolve_parent_archive_bytes(
                ws_mount, parent_val, expected_archive_sha256=q21["archive_sha"], expected_profile_sha256=q21["q21_profile_sha"]
            )

        # Valid Base64 decoding to tampered bytes (same length, matching transport_sha256, wrong archive_sha256) -> rejected!
        tamper_dec_mount, manifest = make_valid_mount("tamper_decoded")
        wrong_raw = bytes([q21["archive"].read_bytes()[0] ^ 0xFF]) + q21["archive"].read_bytes()[1:]
        wrong_b64 = base64.b64encode(wrong_raw)
        (tamper_dec_mount / manifest["transport"]).write_bytes(wrong_b64)
        (tamper_dec_mount / v3.PARENT_TRANSPORT_MARKER).write_bytes(
            json_bytes({**manifest, "transport_sha256": sha256(wrong_b64)})
        )
        with self.assertRaisesRegex(ValueError, "DEVELOPMENT_V3_PARENT_TRANSPORT_DECODED_SHA_MISMATCH"):
            v3.resolve_parent_archive_bytes(
                tamper_dec_mount, parent_val, expected_archive_sha256=q21["archive_sha"], expected_profile_sha256=q21["q21_profile_sha"]
            )

        # Tampered transport file without updating marker -> DEVELOPMENT_V3_PARENT_TRANSPORT_BYTES_OR_SHA.
        tamper_sha_mount, manifest = make_valid_mount("tamper_transport_sha")
        tf = tamper_sha_mount / manifest["transport"]
        tf.write_bytes(b"A" + tf.read_bytes()[1:])
        with self.assertRaisesRegex(ValueError, "DEVELOPMENT_V3_PARENT_TRANSPORT_BYTES_OR_SHA"):
            v3.resolve_parent_archive_bytes(
                tamper_sha_mount, parent_val, expected_archive_sha256=q21["archive_sha"], expected_profile_sha256=q21["q21_profile_sha"]
            )

        # Schema & value rejections: extra key, missing key, duplicate key, bool for int, >32 MiB, traversal, extra .b64.
        schema_mount, manifest = make_valid_mount("schema_checks")
        for bad_marker, pattern in [
            (json_bytes({**manifest, "extra": 1}), "DEVELOPMENT_V3_PARENT_TRANSPORT_SCHEMA"),
            (json_bytes({k: v for k, v in manifest.items() if k != "encoding"}), "DEVELOPMENT_V3_PARENT_TRANSPORT_SCHEMA"),
            (b'{"schema":"x","schema":"y"}', "duplicate"),
            (json_bytes({**manifest, "archive_bytes": True}), "DEVELOPMENT_V3_PARENT_TRANSPORT_VALUES"),
            (
                json_bytes(
                    {
                        **manifest,
                        "archive_bytes": v3.PARENT_ARCHIVE_COMPRESSED_LIMIT + 1,
                        "transport_bytes": 4 * ((v3.PARENT_ARCHIVE_COMPRESSED_LIMIT + 3) // 3),
                    }
                ),
                "DEVELOPMENT_V3_PARENT_TRANSPORT_VALUES",
            ),
            (json_bytes({**manifest, "transport": "../escape.b64"}), "DEVELOPMENT_V3_INVALID_BASENAME"),
            (json_bytes({**manifest, "parent_profile_sha256": "0" * 64}), "DEVELOPMENT_V3_PARENT_TRANSPORT_VALUES"),
        ]:
            (schema_mount / v3.PARENT_TRANSPORT_MARKER).write_bytes(bad_marker)
            with self.assertRaisesRegex(ValueError, pattern):
                v3.resolve_parent_archive_bytes(
                    schema_mount, parent_val, expected_archive_sha256=q21["archive_sha"], expected_profile_sha256=q21["q21_profile_sha"]
                )
        # Restore marker and add extra .b64 file -> rejected!
        (schema_mount / v3.PARENT_TRANSPORT_MARKER).write_bytes(json_bytes(manifest))
        (schema_mount / "extra.b64").write_bytes(b"AAAA")
        with self.assertRaisesRegex(ValueError, "DEVELOPMENT_V3_PARENT_TRANSPORT_AMBIGUOUS_OR_MISSING_B64"):
            v3.resolve_parent_archive_bytes(
                schema_mount, parent_val, expected_archive_sha256=q21["archive_sha"], expected_profile_sha256=q21["q21_profile_sha"]
            )

        # 8. Symlink rejection (real OS symlink on Linux, or wherever permitted).
        sym_mount, manifest = make_valid_mount("symlink_mount")
        real_b64 = self.root / "real_outside.b64"
        shutil.move(sym_mount / manifest["transport"], real_b64)
        try:
            os.symlink(real_b64, sym_mount / manifest["transport"])
        except OSError:
            if sys.platform == "linux":
                raise
        else:
            with self.assertRaisesRegex(ValueError, r"(DEVELOPMENT_V3_ALIAS|PATH_ALIAS)"):
                v3.resolve_parent_archive_bytes(
                    sym_mount, parent_val, expected_archive_sha256=q21["archive_sha"], expected_profile_sha256=q21["q21_profile_sha"]
                )

        # 9. write_parent_transport_b64 rejects bad ZIP CRC and expected_archive_sha256 mismatch.
        bad_zip = self.root / "not_a_zip.zip"
        bad_zip.write_bytes(b"not-a-valid-zip-payload")
        with self.assertRaises(Exception):
            v3.write_parent_transport_b64(bad_zip, self.root / "bad_out1", parent_profile_sha256=q21["q21_profile_sha"])
        with self.assertRaisesRegex(ValueError, "DEVELOPMENT_V3_PARENT_ARCHIVE_SHA_MISMATCH"):
            v3.write_parent_transport_b64(
                q21["archive"],
                self.root / "bad_out2",
                parent_profile_sha256=q21["q21_profile_sha"],
                expected_archive_sha256="f" * 64,
            )

    def test_rendered_third_cell_closed_entry_subprocess_live_pinned_sentinel_and_v6_seal_witness(self):
        """Execute EXACT rendered third cell + isolated -I -B subprocess for dev/cont (live sentinel + v6 seal NameError witness + null-pin + preflight)."""
        import ast
        import subprocess
        import time as _time
        import types

        fx = make_synthetic_contract5_plan_and_envelope()
        q21 = build_synthetic_q21_archive(self.root, fx)
        base = q21["v3_profile"]
        b_live = make_four_receipt_bundle(
            base,
            mode="development",
            attempt_id="ct1-dev80-919191919191",
            parent_archive_sha=q21["archive_sha"],
            parent_profile_sha=q21["q21_profile_sha"],
        )

        # Build disposable synthetic capsule with a TEST-HARNESS-ONLY sentinel appended to the disposable copy of
        # ct1_development_v3.py (never touches real repo source, keeps all 25 native files byte-identical, keeps real
        # preflight & real require_authority_pins active, stops inside native_entrypoint BEFORE any model/image work!).
        sentinel_code = (
            "\n\ndef native_entrypoint(mode, profile, **future_inputs):\n"
            "    require_authority_pins(profile)\n"
            "    import json as _sjson\n"
            "    print(_sjson.dumps({\n"
            "        'sentinel': 'CPU_ENTRY_BODY_REACHED',\n"
            "        'mode': mode,\n"
            "        'profile_sha256': future_inputs.get('profile_sha256'),\n"
            "        'canonical_profile_sha256': sha256(json_bytes(profile)),\n"
            "        'cell_started': future_inputs.get('cell_started'),\n"
            "        'profile_release': profile.get('release'),\n"
            "        'preparation_source_commit': profile.get('preparation_source_commit'),\n"
            "    }, sort_keys=True))\n"
            "    return 'CPU_ENTRY_SENTINEL_OK'\n"
        )
        live_cap = self.root / "live_sentinel_capsule"
        live_prof = make_mini_capsule(
            live_cap,
            {
                **base,
                "release": "OWNER_LIVE_PINNED",
                "development_release_sha256": sha256(b_live["release_raw"]),
                "collection_receipt_sha256": sha256(b_live["collection_raw"]),
                "resource_admission_sha256": sha256(b_live["resource_raw"]),
                "audit_receipt_sha256": sha256(b_live["audit_raw"]),
            },
            fx,
        )
        v3_copy = live_cap / "safeshift/fulltrain/ct1_development_v3.py"
        patched_v3_bytes = v3_copy.read_bytes() + sentinel_code.encode("utf-8")
        v3_copy.write_bytes(patched_v3_bytes)
        live_prof["source_sha256"]["safeshift/fulltrain/ct1_development_v3.py"] = sha256(patched_v3_bytes)
        (live_cap / v3.SOURCE_MARKER).write_bytes(json_bytes(live_prof))
        live_seal = sha256(json_bytes(live_prof))

        def run_rendered_third_cell(raw_nb_bytes, capsule_dir):
            doc = json.loads(raw_nb_bytes.decode("utf-8"))
            code_cells = [
                "".join(c["source"]) if isinstance(c["source"], list) else c["source"]
                for c in doc["cells"]
                if c.get("cell_type") == "code"
            ]
            self.assertEqual(len(code_cells), 3)
            bind_tree = ast.parse(code_cells[0])
            env = {}
            exec(compile(bind_tree, "<rendered-binding-cell>", "exec"), env)
            captured = {}

            def _wrapped_run(args, **kw):
                self.assertEqual(args[:4], [sys.executable, "-I", "-B", "-c"])
                captured["args"] = args
                captured["timeout"] = kw.get("timeout")
                child_env = {
                    **os.environ,
                    "PYTHONDONTWRITEBYTECODE": "1",
                    "CUDA_VISIBLE_DEVICES": "",
                    "HF_HUB_OFFLINE": "1",
                }
                proc = subprocess.run(
                    args,
                    input=kw["input"],
                    text=True,
                    capture_output=True,
                    cwd=str(self.root),
                    timeout=60,
                    env=child_env,
                )
                captured["proc"] = proc
                if kw.get("check") and proc.returncode != 0:
                    raise subprocess.CalledProcessError(proc.returncode, args, output=proc.stdout, stderr=proc.stderr)
                return proc

            env.update(
                {
                    "repo": capsule_dir,
                    "json": json,
                    "subprocess": types.SimpleNamespace(run=_wrapped_run),
                    "sys": sys,
                    "time": _time,
                }
            )
            raised = None
            try:
                exec(compile(code_cells[2], "<rendered-closed-entry-cell>", "exec"), env)
            except subprocess.CalledProcessError as exc:
                raised = exc
            return env, captured, raised

        # 1. Fixed rendered third cell MUST reach entry-body CPU sentinel for BOTH development and continuation!
        for mode in ("development", "continuation"):
            raw_nb = builder.render_notebook(live_prof, mode)
            builder.verify_notebook_bytes(raw_nb)
            env, captured, raised = run_rendered_third_cell(raw_nb, live_cap)
            self.assertIsNone(raised, f"Mode {mode} failed: {captured['proc'].stderr}")
            self.assertEqual(captured["proc"].returncode, 0)
            self.assertGreater(captured["timeout"], 0.0)
            self.assertLessEqual(captured["timeout"], 5400.0)
            lines = [ln for ln in captured["proc"].stdout.strip().splitlines() if ln.strip()]
            self.assertGreaterEqual(len(lines), 2)
            pf_rec = json.loads(lines[0])
            sent_rec = json.loads(lines[-1])
            self.assertEqual(pf_rec["release"], "OWNER_LIVE_PINNED")
            self.assertEqual(pf_rec["native_parity"], "VERIFIED_25_FILES_13455744")
            self.assertFalse(pf_rec["weights_loaded"])
            self.assertFalse(pf_rec["real_images_opened"])
            self.assertEqual(sent_rec["sentinel"], "CPU_ENTRY_BODY_REACHED")
            self.assertEqual(sent_rec["mode"], mode)
            self.assertEqual(sent_rec["profile_sha256"], live_seal)
            self.assertEqual(sent_rec["canonical_profile_sha256"], live_seal)
            self.assertEqual(sent_rec["cell_started"], env["cell_started"])
            self.assertEqual(sent_rec["profile_release"], "OWNER_LIVE_PINNED")
            self.assertEqual(sent_rec["preparation_source_commit"], live_prof["preparation_source_commit"])

            # 2. Old baseline witness (`profile_sha256=seal`) MUST fail both builder static guard AND subprocess with NameError at line 91!
            broken_nb = raw_nb.replace(b"profile_sha256=profile_sha256", b"profile_sha256=seal")
            self.assertNotEqual(broken_nb, raw_nb)
            with self.assertRaisesRegex(ValueError, "NOTEBOOK_CHILD_UNBOUND_NAMES.*seal"):
                builder.verify_notebook_bytes(broken_nb)
            _, bad_cap, bad_raised = run_rendered_third_cell(broken_nb, live_cap)
            self.assertIsNotNone(bad_raised)
            self.assertNotEqual(bad_cap["proc"].returncode, 0)
            self.assertIn("NameError: name 'seal' is not defined", bad_cap["proc"].stderr)
            self.assertIn("line 91", bad_cap["proc"].stderr)
            self.assertNotIn("CPU_ENTRY_BODY_REACHED", bad_cap["proc"].stdout)

        sealed = (ROOT / "data/processed/ct1-development80-owner-error-20261205/cpu-launcher-repair"
                  / "actual-activated-job2/input1-source-v3")
        if (sealed / v3.SOURCE_MARKER).is_file():
            transition = {**json.loads((sealed / v3.SOURCE_MARKER).read_bytes()),
                          "preparation_source_commit": SYNTH_PREP_COMMIT,
                          "campaign_handover_source_commit": v3.V8_TRANSITION_ANCHOR["source_commit"],
                          "runtime_vram_mitigation": v3.MITIGATION_ID, "source_sha256": live_prof["source_sha256"]}
            for name in ("qualification-plan.json", "qualification-envelope.v8.json", "qualification-history.v8.json"):
                shutil.copyfile(sealed / name, live_cap / name)
            (live_cap / v3.SOURCE_MARKER).write_bytes(json_bytes(transition))
            extended = builder.render_notebook(transition, "continuation")
            builder.verify_notebook_bytes(extended)
            _, result, raised = run_rendered_third_cell(extended, live_cap)
            self.assertIsNone(raised, result["proc"].stderr)
            sentinel = json.loads(result["proc"].stdout.strip().splitlines()[-1])
            self.assertEqual(sentinel["profile_sha256"], sha256(json_bytes(transition)))
            self.assertEqual(sentinel["mode"], "continuation")

        # 3. Null-pin NOT_GRANTED rendered third cell MUST still fail closed before entry body!
        null_cap = self.root / "null_pin_capsule"
        null_prof = make_mini_capsule(null_cap, dict(base), fx)
        for mode in ("development", "continuation"):
            null_nb = builder.render_notebook(null_prof, mode)
            builder.verify_notebook_bytes(null_nb)
            _, null_cap_res, null_raised = run_rendered_third_cell(null_nb, null_cap)
            self.assertIsNotNone(null_raised)
            self.assertIn("DEVELOPMENT_V3_BLOCKED_NOT_GRANTED", null_cap_res["proc"].stderr)
            self.assertNotIn("CPU_ENTRY_BODY_REACHED", null_cap_res["proc"].stdout)

        # 4. Preflight rendered third cell MUST succeed and print budget sensitivity JSON!
        pf_nb = builder.render_notebook(null_prof, "preflight")
        builder.verify_notebook_bytes(pf_nb)
        _, pf_cap_res, pf_raised = run_rendered_third_cell(pf_nb, null_cap)
        self.assertIsNone(pf_raised, pf_cap_res["proc"].stderr)
        self.assertEqual(pf_cap_res["proc"].returncode, 0)
        self.assertEqual(pf_cap_res["timeout"], 60)
        pf_lines = [ln for ln in pf_cap_res["proc"].stdout.strip().splitlines() if ln.strip()]
        self.assertIn("scenarios", json.loads(pf_lines[-1]))


if __name__ == "__main__":
    unittest.main()
