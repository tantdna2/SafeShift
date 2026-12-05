"""Versioned conditional Development80/continuation preparation adapter (v3).

Reuses the exact 25-file Q21 native generation closure from commit 13455744,
contract v5 / wire v5 / prompt v6, and immutable Q21 qualification journal
handover while preserving unbounded (>4) technical raw chains and keeping the
frozen 4-job scientific scorer boundary strictly unchanged.

Conditional prepared packets carry null authority pins and fail closed before
private Inputs, image reads, heavy imports, scratch, or GPU access.
"""

from argparse import ArgumentParser
import base64
import binascii
from contextlib import contextmanager, nullcontext
from dataclasses import asdict, dataclass
from io import BytesIO
import math
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import tempfile
import time
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile

from safeshift.ct1_pilot import read_regular
from safeshift.data.saved_reports import checked, json_bytes, sha256
from safeshift.evaluation.ct1_development_release import IMAGE_MARKER, unique_marker
from safeshift.evaluation.ct1_e2 import Job, QualificationCost, _attempt_costs
from safeshift.evaluation.ct1_e2_contract import MAX_JOBS as SCIENTIFIC_MAX_JOBS, MAX_JOB_MS
from safeshift.evaluation.ct1_successor import (
    LockedSuccessorPanel,
    _plan_slots,
    _replay_slot,
    lock_panel,
)
from safeshift.evaluation.ct1_successor_contract import checked_contract
from safeshift.fulltrain import ct1_development_controller as control
from safeshift.fulltrain import ct1_development_custody as custody_v2
from safeshift.fulltrain import ct1_development_live as live
from safeshift.fulltrain import ct1_sdpa_sm75
from safeshift.fulltrain.ct1_run import publish_slot, read_controller_record
from safeshift.fulltrain.ct1_successor_run import PENDING, _row, _tokens, admit, read_slot_record
from safeshift.fulltrain.qwen_semantics import fields, strict_json
from safeshift.pilot.artifacts import safe

SCHEMA = "ct1-development-release-v3"
ROUTE = "CT1_DEVELOPMENT80_Q21_V3"
SOURCE_MARKER = "ct1-development-source.v3.json"
HANDOVER_RECORD = "handover.v3.json"
PARENT_MARKER = "ct1-development-parent.v3.json"
PARENT_TRANSPORT_MARKER = "ct1-development-parent-transport.v1.json"
PARENT_TRANSPORT_SCHEMA = "ct1-development-parent-transport-v1"
PARENT_TRANSPORT_ENCODING = "base64-rfc4648-standard"
PARENT_TRANSPORT_FIELDS = frozenset(
    {
        "schema",
        "encoding",
        "archive",
        "archive_bytes",
        "archive_sha256",
        "transport",
        "transport_bytes",
        "transport_sha256",
        "parent_profile_sha256",
    }
)
PARENT_ARCHIVE_COMPRESSED_LIMIT = 32 * 2**20
PARENT_TRANSPORT_ENCODED_LIMIT = 4 * ((PARENT_ARCHIVE_COMPRESSED_LIMIT + 2) // 3)
COLLECTION_MARKER = "ct1-development-collection.v3.json"
RELEASE_MARKER = "ct1-development-release.v3.json"
RESOURCE_MARKER = "ct1-development-resource-admission.v3.json"
AUDIT_MARKER = "ct1-development-audit.v3.json"
JOURNAL_SCHEMA_V3 = "ct1-development-journal-v3"
CONTRACT_VERSION = 5
NATIVE_SOURCE_COMMIT = "13455744fd36d5ed9c7620e8762118b9733d1b46"
MITIGATION_ID = ct1_sdpa_sm75.MITIGATION_ID
V8_TRANSITION_ANCHOR = {
    "source_commit": "df8e0d9a14392d56e24b5d31a55b86496684acbf",
    "attempt_id": "ct1-dev80-f029a94b1262",
    "archive_sha256": "8815539103ea21867824384a745b99ee94356b167121c61c45e8cee849ef923b",
    "profile_sha256": "993afc0f6c5cc061d47ff73d87144225a6bbf88ae0380115cf3f0752d48388f2",
    "campaign_binding_sha256": "667ccc5817e836462eec47f6a7787168ec79f55b2eaf62fed541c712f0ee6865",
    "collection_sha256": "768aa5a4b986458686d3042959852d59a0fd775aa965f421dfd241512c3d4816",
    "handover_sha256": "5722597720cce6fa6a6c546fe3ba8b898746ca7a0407759bb8833e3728720c0e",
    "custody_sha256": "18ab66ae015a77787555a6099abc03ec35c2d4217d110e5b9644691099e8d7ab",
    "consumed_ordinals": (1, 2, 3, 4, 5),
    "first_pending": (6, "p-d5a5f5678b93", "D"),
    "pending_count": 235,
}
RUNTIME_TRANSITION_FIELDS = ("campaign_handover_source_commit", "runtime_vram_mitigation")
MAX_TECHNICAL_JOBS = 999
ARCHIVE_LIMIT = custody_v2.LIMIT
HEX64 = re.compile(r"[a-f0-9]{64}")
HEX40 = re.compile(r"[a-f0-9]{40}")
ATTEMPT_RE = re.compile(r"ct1-dev80-[a-f0-9]{12}")

AUTHORITY_PIN_FIELDS = (
    "development_release_sha256",
    "collection_receipt_sha256",
    "resource_admission_sha256",
    "audit_receipt_sha256",
)

Q21_ANCHOR = {
    "attempt_id": "ct1-qualification-942faac139f4",
    "source_commit": NATIVE_SOURCE_COMMIT,
    "profile_sha256": "32774b6a6e32fe9cb751609361863976616ff2866ebff8a357764a185807c5a7",
    "binding_sha256": "370277fa78235a562b5e18ba02a840dbec71b08ca3f4d7f5a8fa7da42a1abafc",
    "plan_sha256": "bf8da3d5e98d391c44e8c89e2e3dae311117e2eb86859d71c3fedc58637757e2",
    "envelope_sha256": "afe4b59d4c00709940a299857a154ba69f072dc45f988d28f675958a23cc08cb",
    "implementation_sha256": "633ff271603f7e786c9bcb1f860a32b8323e2e5d5f354b94f668e885e376b532",
    "archive_sha256": "dc19753b1c504bbb37e3d791ce7e589de424646c559a03cedfe02933f0d001b9",
    "history_snapshot_sha256": "f3f2d0649360afb7d50b4bb8b96edba14e28d060b789f7acbd801964cd3ac4b9",
    "asset_plan_sha256": "00c2d1373c827517f7cd2ffd276a5683fc30303d8ad6301c88a96dd54b2199ba",
    "asset_envelope_sha256": "a07c16d6065cb770f278172aa121d3b93b564ed23d2528300377f5e18a0b76ae",
    "asset_source_commit": "188552ae21f8604b33895c24331a7b992c6f8c69",
}

Q21_MEASURED_RUNTIME = {
    "setup_seconds": 126.074,
    "probe_seconds": 27.128,
    "worker_total_seconds": 358.917,
    "estimated_load_and_init_seconds": 312.98,
    "export_seconds": 0.325,
    "closure_wall_seconds": 572.993,
    "call_ms": {"A": 12109, "D": 10292, "F": 23536},
    "output_tokens": {"A": 10, "D": 10, "F": 37},
    "input_tokens": {"A": 2589, "D": 2655, "F": 3205},
}

HEAVY_INPUT_DATASETS_UNCHANGED = (
    "nguynanhtn/ct1-development80-assets-20261203/1",
    "nguynanhtn/ct1-qwen-checkpoint/1",
    "nguynanhtn/ct1-qwen-software/1",
    "nguynanhtn/ct1-qwen-cpu-runtime/1",
)

# Exact 25-file unchanged native generation + contract-5 closure from commit 13455744.
NATIVE_CLOSURE_25 = {
    "safeshift/fulltrain/ct1_native.py": "904a2a5d43b7aa8a14596b2a26b89113467b6bb2c72b1d8ba4a76425937b7ec3",
    "safeshift/fulltrain/ct1_successor_native.py": "a922d5dbd7855466ccedd982553da0196edab39ea7787f057352fe4d276d0045",
    "safeshift/fulltrain/qwen.py": "8659fd62ec4f39fd2fffac0e5b181f79cc48ecfbe9cfa43fa645a0711695e3e9",
    "safeshift/fulltrain/qwen_semantics.py": "0853f21636e37cf18f78c178906e418b1730336971b0594ce572caffb17a35b7",
    "safeshift/fulltrain/ct1_smoke.py": "7253d07d730d523f0b1a2f84a89ce6df7cd52c918a3a579d6be576a94dededfa",
    "safeshift/fulltrain/ct1_direct.py": "20e947c890b33cf588055cdc935671add35a51e9d911e8edce933bc23ee13385",
    "safeshift/fulltrain/ct1_balloon.py": "746d4ab0f1ae58d1d2369ba8cae65fa6832e0e2baa80c1c51ec175d4ff9a59f9",
    "safeshift/fulltrain/environment.py": "102b25f808289c114ce43b27086fa32b64a0bdefef38f2e2b76ba02974504b30",
    "safeshift/fulltrain/gpu_driver.py": "cf4cf65bc6a06a128495957861ab46e33d4db9abe3a3a84c5e8b3d299397fdbe",
    "safeshift/fulltrain/memory.py": "e914df5d63b14aefc9bd6cdd82ef2aaee52dd29fd06cdd2cbcb19f00533df489",
    "safeshift/fulltrain/preflight.py": "bfadac1a203367fc3b5ea50fad78e444bd65fcc15c9f7dacb694472586d8d4de",
    "safeshift/fulltrain/provision.py": "1a0d253b2b090a421889619f0c1ebee545b8093a96cae57692df28d079160034",
    "safeshift/fulltrain/supervision.py": "26b540b7c9e7fc565082557c32f8782d47561ea6cbff6b7a245747395bb149c3",
    "safeshift/ct1_prebuilt.py": "b8cba3ca48b7cfa2f9bcf154f6320a116d3429f39c3fedbe9911c9179a329693",
    "safeshift/ct1_vram.py": "fb34f558d9556870cee4b8a656454996d485123339fb88ec8b6282583e485171",
    "safeshift/evaluation/ct1_successor_contract.py": "956af37b797af0ed349fad33aa8f4e53b0305b36f6c515668a24410a5516ae70",
    "safeshift/evaluation/ct1_successor_wire.py": "85f843af827c66ccbaa97602d1426af980e9abcff22c02af4ae62e35ebe685a3",
    "safeshift/evaluation/ct1_successor.py": "8004823f096482a53f5a7342999a08ca479a29483ef267ba5d445cf644267164",
    "configs/pilot/classification_c1.txt": "816a9c2602fc6ab8c4589a0df22b9d7063f9427b7bda2554788f8c92a95bfbe3",
    "configs/ct1_e2/successor_direct.v2.txt": "c8996335d5094be3bbedea64026b6c65cdfbc8126dbf3fd394e3c051eae84d70",
    "configs/ct1_e2/successor_facts_prompt.v6.txt": "6ef6233b132492cdca5e8c871dca24944d91262afa21e86247fd9ebf0649f60c",
    "configs/ct1_e2/successor_facts_wire.schema.v5.json": "eadc1f161b6b6d5ce6f3c5863aa09683b68dd53f15fef23f53ed01fecdcf31ac",
    "configs/ct1_e2/successor_facts.schema.v2.json": "721abd5e8217d424ae5b75aa528ab50d7cd2eb3b95b62914fb26d87314abe51d",
    "configs/ct1_e2/successor_rules.v2.json": "c098a21d2544bf437bfd6d137893a7e576770756bf1b01db091774634e6dbb98",
    "configs/ct1_e2/successor_implementation_freeze.v5.json": "633ff271603f7e786c9bcb1f860a32b8323e2e5d5f354b94f668e885e376b532",
}


def _deny(condition, code):
    if not condition:
        raise PermissionError("DEVELOPMENT_V3_" + code)


def _is_hex64(value):
    return type(value) is str and bool(HEX64.fullmatch(value))


def _is_hex40(value):
    return type(value) is str and bool(HEX40.fullmatch(value))


def _check_safe_rel(relative):
    posix = PurePosixPath(relative)
    if (
        type(relative) is not str
        or not relative
        or posix.is_absolute()
        or ".." in posix.parts
        or posix.as_posix() != relative
        or ":" in relative
        or "\\" in relative
        or relative.startswith("data/")
    ):
        raise ValueError("DEVELOPMENT_V3_UNSAFE_PATH:" + str(relative))
    return relative


def _no_alias(path):
    info = Path(path).lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & getattr(
        stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0
    ):
        raise ValueError("DEVELOPMENT_V3_ALIAS:" + str(path))
    return info


def verify_native_parity(repo):
    """Verify every one of the 25 Q21 native closure files byte-for-byte without .git."""
    root = Path(repo)
    for component in (*reversed(root.parents), root):
        if not stat.S_ISDIR(_no_alias(component).st_mode):
            raise ValueError("DEVELOPMENT_V3_NATIVE_PARITY_DIR")
    verified = {}
    for rel, expected in sorted(NATIVE_CLOSURE_25.items()):
        _check_safe_rel(rel)
        target = safe(root, rel)
        raw = read_regular(target, 2 * 2**20)
        actual = sha256(raw)
        if actual != expected:
            raise ValueError("DEVELOPMENT_V3_NATIVE_PARITY_MISMATCH:" + rel)
        verified[rel] = actual
    return verified


def validate_runtime_transition_profile(profile, *, mode=None):
    """Return the exact optional continuation descriptor or deny half-pins."""
    fields = {key: profile[key] for key in RUNTIME_TRANSITION_FIELDS if key in profile}
    if fields and (
        fields != dict(zip(RUNTIME_TRANSITION_FIELDS, (V8_TRANSITION_ANCHOR["source_commit"], MITIGATION_ID)))
        or mode not in (None, "continuation")
        or not _is_hex40(profile.get("preparation_source_commit"))
        or profile["preparation_source_commit"] == V8_TRANSITION_ANCHOR["source_commit"]
    ):
        raise ValueError("DEVELOPMENT_V3_RUNTIME_TRANSITION_PROFILE")
    return fields


def runtime_transition_binding(profile):
    descriptor = validate_runtime_transition_profile(profile)
    return {**descriptor, "preparation_source_commit": profile["preparation_source_commit"]} if descriptor else {}


def _runtime_custody_fields(profile, index):
    binding = runtime_transition_binding(profile)
    if not binding or index < 2:
        return {}
    if index == 2:
        return {"source_transition": {
            "schema": "ct1-development-runtime-source-transition-v1",
            "from_source_commit": binding["campaign_handover_source_commit"],
            "to_source_commit": binding["preparation_source_commit"],
            "runtime_vram_mitigation": binding["runtime_vram_mitigation"],
        }}
    return {"runtime_binding": {key: binding[key] for key in ("preparation_source_commit", "runtime_vram_mitigation")}}


def campaign_identity_v3(profile):
    """Campaign-immutable identity shared across Job 2..N; excludes rotating per-job authority pins."""
    return {
        "schema": ROUTE,
        "preparation_source_commit": validate_runtime_transition_profile(profile).get(
            "campaign_handover_source_commit", profile["preparation_source_commit"]
        ),
        "native_source_commit": profile["native_source_commit"],
        "plan_sha256": profile["plan_sha256"],
        "envelope_sha256": profile["envelope_sha256"],
        "implementation_sha256": profile["implementation_sha256"],
        "successor_contract_version": profile["successor_contract_version"],
        "qualification_parent": dict(profile["qualification_parent"]),
        "asset_binding": dict(profile["asset_binding"]),
        "aggregate_job_count_policy": profile["aggregate_job_count_policy"],
        "scientific_cost_max_jobs": profile["scientific_cost_max_jobs"],
    }


def campaign_binding_sha256(profile):
    """Stable SHA256 of campaign_identity_v3 across per-job rotating receipts."""
    return sha256(json_bytes(campaign_identity_v3(profile)))


def binding_v3(profile):
    """Stable campaign v3 binding (alias of campaign_identity_v3 for immutable handover/admissions)."""
    return campaign_identity_v3(profile)


def handover_record(profile):
    """Additive immutable journal handover manifest linking Q21 binding to campaign-stable v3 identity."""
    ident = campaign_identity_v3(profile)
    return {
        "schema": "ct1-development-handover-v3",
        "qualification_parent": dict(profile["qualification_parent"]),
        "campaign_binding": ident,
        "campaign_binding_sha256": sha256(json_bytes(ident)),
    }


def require_authority_pins(profile):
    """Fail-closed null-pin check BEFORE input discovery, image reads, heavy imports, or scratch."""
    _deny(type(profile) is dict, "INVALID_PROFILE")
    _deny(profile.get("schema") == SCHEMA, "SCHEMA")
    _deny(profile.get("release") == "OWNER_LIVE_PINNED", "BLOCKED_NOT_GRANTED")
    for field in AUTHORITY_PIN_FIELDS:
        pin = profile.get(field)
        _deny(_is_hex64(pin), "BLOCKED_NO_VERIFIED_RELEASE_PIN:" + field)


def preflight(repo, profile, profile_sha256):
    """Standalone CPU/metadata preflight without .git, network, real images, or heavy imports."""
    checked(json_bytes(profile), profile_sha256)
    transition = validate_runtime_transition_profile(profile)
    if transition and campaign_binding_sha256(profile) != V8_TRANSITION_ANCHOR["campaign_binding_sha256"]:
        raise ValueError("DEVELOPMENT_V3_RUNTIME_CAMPAIGN_ANCHOR")
    if (
        profile.get("schema") != SCHEMA
        or profile.get("release") not in ("NOT_GRANTED", "OWNER_LIVE_PINNED")
        or profile.get("images") != 80
        or profile.get("slots") != 240
        or profile.get("job_wall_seconds") != 5400
        or profile.get("job_cap") is not None
        or profile.get("aggregate_job_count_policy") != "OWNER_UNCAPPED"
        or profile.get("scientific_cost_max_jobs") != SCIENTIFIC_MAX_JOBS
        or profile.get("successor_contract_version") != CONTRACT_VERSION
        or not _is_hex40(profile.get("preparation_source_commit"))
        or profile.get("native_source_commit") != NATIVE_SOURCE_COMMIT
        or not _is_hex64(profile.get("plan_sha256"))
        or not _is_hex64(profile.get("envelope_sha256"))
    ):
        raise ValueError("DEVELOPMENT_V3_PROFILE_CONTRACT")
    if profile["release"] == "NOT_GRANTED":
        if any(profile.get(k) is not None for k in AUTHORITY_PIN_FIELDS):
            raise ValueError("DEVELOPMENT_V3_NONNULL_PIN_IN_NOT_GRANTED")
    else:
        if not all(_is_hex64(profile.get(k)) for k in AUTHORITY_PIN_FIELDS):
            raise ValueError("DEVELOPMENT_V3_MISSING_PIN_IN_LIVE_PROFILE")
    qp = profile.get("qualification_parent")
    if type(qp) is not dict or set(qp) != {
        "attempt_id",
        "source_commit",
        "profile_sha256",
        "binding_sha256",
        "archive_sha256",
        "history_snapshot_sha256",
    }:
        raise ValueError("DEVELOPMENT_V3_QUALIFICATION_PARENT_SCHEMA")
    if qp["source_commit"] != NATIVE_SOURCE_COMMIT or not all(
        _is_hex64(qp[k])
        for k in ("profile_sha256", "binding_sha256", "archive_sha256", "history_snapshot_sha256")
    ):
        raise ValueError("DEVELOPMENT_V3_QUALIFICATION_PARENT_VALUES")
    ab = profile.get("asset_binding")
    if type(ab) is not dict or set(ab) != {
        "schema",
        "source_commit",
        "plan_sha256",
        "envelope_sha256",
    }:
        raise ValueError("DEVELOPMENT_V3_ASSET_BINDING_SCHEMA")
    if (
        ab["schema"] != "ct1-development-release-v2"
        or not _is_hex40(ab["source_commit"])
        or not _is_hex64(ab["plan_sha256"])
        or not _is_hex64(ab["envelope_sha256"])
    ):
        raise ValueError("DEVELOPMENT_V3_ASSET_BINDING_VALUES")

    if profile.get("native_parity_sha256") != NATIVE_CLOSURE_25:
        raise ValueError("DEVELOPMENT_V3_NATIVE_PARITY_MANIFEST")
    source_map = profile.get("source_sha256")
    if type(source_map) is not dict or not set(NATIVE_CLOSURE_25) <= set(source_map):
        raise ValueError("DEVELOPMENT_V3_SOURCE_INVENTORY_MISSING_NATIVE")
    for rel, digest in NATIVE_CLOSURE_25.items():
        if source_map[rel] != digest:
            raise ValueError("DEVELOPMENT_V3_SOURCE_NATIVE_HASH_MISMATCH:" + rel)

    root = Path(repo)
    verify_native_parity(root)
    for rel, digest in sorted(source_map.items()):
        _check_safe_rel(rel)
        checked(read_regular(safe(root, rel), 2 * 2**20), digest)

    contract = checked_contract(version=CONTRACT_VERSION)
    if profile["implementation_sha256"] != contract.implementation_sha256:
        raise ValueError("DEVELOPMENT_V3_IMPLEMENTATION_BINDING")

    # Verify optional sealed capsule metadata artifacts when present in source capsule.
    capsule_meta = {}
    plan_file = safe(root, "qualification-plan.json")
    env_file = safe(root, "qualification-envelope.v8.json")
    hist_file = safe(root, "qualification-history.v8.json")
    if plan_file.exists() or env_file.exists() or hist_file.exists():
        plan_raw = checked(read_regular(plan_file, 65536), profile["plan_sha256"])
        slots = admit(plan_raw, plan_sha256=profile["plan_sha256"], source_commit=profile["native_source_commit"])
        env_raw = checked(read_regular(env_file, 2 * 2**20), profile["envelope_sha256"])
        live.envelope(profile, env_raw, slots)
        checked(read_regular(hist_file, 2 * 2**20), qp["history_snapshot_sha256"])
        capsule_meta = {
            "capsule_plan_verified": True,
            "capsule_envelope_verified": True,
            "capsule_history_verified": True,
            "planned_slots": len(slots),
        }

    return {
        "status": "TECHNICAL_PREPARED_NOT_RUN" if profile["release"] == "NOT_GRANTED" else "LIVE_PIN_PREFLIGHT_PASS",
        "release": profile["release"],
        "preparation_source_commit": profile["preparation_source_commit"],
        "native_source_commit": profile["native_source_commit"],
        "native_parity": "VERIFIED_25_FILES_13455744",
        "source_files": len(source_map),
        "model_calls": 0,
        "weights_loaded": False,
        "real_images_opened": False,
        **capsule_meta,
    }


def verify_cohort_parity(asset_plan_raw, runtime_plan_raw):
    """Verify immutable assets/1 cohort matches runtime contract-5 plan exactly."""
    original = strict_json(asset_plan_raw)
    runtime = strict_json(runtime_plan_raw)
    omitted = {"source_commit", "successor_contract_version", "runtime_sha256"}
    if json_bytes({k: v for k, v in original.items() if k not in omitted}) != json_bytes(
        {k: v for k, v in runtime.items() if k not in omitted}
    ):
        raise ValueError("DEVELOPMENT_V3_COHORT_MISMATCH")


def input_preflight(input_root, profile, repo):
    """Verify opaque assets/1 allowlist (no GT, no aliases) and cohort parity with contract-5 plan."""
    ab = profile["asset_binding"]
    marker = unique_marker(input_root, IMAGE_MARKER)
    marker_val = strict_json(read_regular(marker, 65536))
    if marker_val != {"schema": IMAGE_MARKER, "plan_sha256": ab["plan_sha256"], "images": 80}:
        raise ValueError("DEVELOPMENT_V3_IMAGE_MARKER_BINDING")
    asset_root = marker.parent
    asset_plan_raw = checked(read_regular(safe(asset_root, "plan.json"), 65536), ab["plan_sha256"])
    checked(read_regular(safe(asset_root, "offline-envelope.json"), 2 * 2**20), ab["envelope_sha256"])
    asset_slots = admit(asset_plan_raw, plan_sha256=ab["plan_sha256"], source_commit=ab["source_commit"])

    runtime_plan_raw = checked(read_regular(safe(Path(repo), "qualification-plan.json"), 65536), profile["plan_sha256"])
    verify_cohort_parity(asset_plan_raw, runtime_plan_raw)
    runtime_slots = admit(
        runtime_plan_raw, plan_sha256=profile["plan_sha256"], source_commit=profile["native_source_commit"]
    )
    runtime_env_raw = checked(
        read_regular(safe(Path(repo), "qualification-envelope.v8.json"), 2 * 2**20), profile["envelope_sha256"]
    )
    live.envelope(profile, runtime_env_raw, runtime_slots)

    expected = {"plan.json", IMAGE_MARKER, "offline-envelope.json"} | {
        "images/" + s.case_id + ".png" for s in asset_slots
    }
    actual = set()
    for path in asset_root.rglob("*"):
        info = _no_alias(path)
        if path.is_dir():
            continue
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("DEVELOPMENT_V3_INPUT_ALIAS")
        actual.add(path.relative_to(asset_root).as_posix())
    if actual != expected:
        raise ValueError("OPAQUE_INPUT_ALLOWLIST_NO_GT")

    for s in runtime_slots[::3]:
        checked(read_regular(safe(asset_root, "images/" + s.case_id + ".png"), 32 * 2**20), s.image_sha256)
    return {
        "status": "INPUT_HASH_PASS",
        "images": 80,
        "slots": 240,
        "model_calls": 0,
        "asset_plan_sha256": ab["plan_sha256"],
        "runtime_plan_sha256": profile["plan_sha256"],
        "envelope_sha256": profile["envelope_sha256"],
    }


def _reject_unapproved(record, label):
    for key in ("schema", "status", "release", "approval"):
        val = record.get(key)
        if type(val) is str and any(tok in val.upper() for tok in ("UNAPPROVED", "PENDING", "TEMPLATE", "NOT_GRANTED")):
            raise PermissionError("DEVELOPMENT_V3_UNAPPROVED_RECEIPT:" + label)


def validate_future_authority(
    profile,
    plan_raw,
    *,
    release_raw,
    collection_raw,
    resource_raw,
    audit_raw,
    mode,
    parent_archive_sha256,
    parent_profile_sha256,
):
    """Strictly validate exact audited future receipts; never accepts UNAPPROVED templates."""
    require_authority_pins(profile)
    _deny(mode in ("development", "continuation"), "MODE")
    transition = validate_runtime_transition_profile(profile, mode=mode)
    extra = {}
    if transition:
        extra = {
            **transition, "campaign_binding_sha256": campaign_binding_sha256(profile),
            "parent_archive_sha256": parent_archive_sha256, "parent_profile_sha256": parent_profile_sha256,
            "collection_sha256": profile["collection_receipt_sha256"],
        }
        anchor = V8_TRANSITION_ANCHOR
        _deny(extra["campaign_binding_sha256"] == anchor["campaign_binding_sha256"], "RUNTIME_CAMPAIGN_ANCHOR")
        if parent_archive_sha256 == anchor["archive_sha256"] or parent_profile_sha256 == anchor["profile_sha256"]:
            _deny((parent_archive_sha256, parent_profile_sha256, extra["collection_sha256"]) ==
                  (anchor["archive_sha256"], anchor["profile_sha256"], anchor["collection_sha256"]),
                  "RUNTIME_V8_PARENT_PINS")
    if mode == "development":
        _deny(
            parent_archive_sha256 == profile["qualification_parent"]["archive_sha256"],
            "Q21_ARCHIVE_ANCHOR_MISMATCH",
        )
        _deny(
            parent_profile_sha256 == profile["qualification_parent"]["profile_sha256"],
            "Q21_PROFILE_ANCHOR_MISMATCH",
        )
    else:
        _deny(
            _is_hex64(parent_archive_sha256)
            and parent_archive_sha256 != profile["qualification_parent"]["archive_sha256"],
            "CONTINUATION_PARENT_ARCHIVE_INVALID",
        )
        _deny(
            _is_hex64(parent_profile_sha256)
            and parent_profile_sha256 != profile["qualification_parent"]["profile_sha256"],
            "CONTINUATION_PARENT_PROFILE_INVALID",
        )
    release = strict_json(checked(release_raw, profile["development_release_sha256"]))
    collection = strict_json(checked(collection_raw, profile["collection_receipt_sha256"]))
    resource = strict_json(checked(resource_raw, profile["resource_admission_sha256"]))
    audit = strict_json(checked(audit_raw, profile["audit_receipt_sha256"]))
    for rec, lbl in ((release, "release"), (collection, "collection"), (resource, "resource"), (audit, "audit")):
        _deny(type(rec) is dict, "RECEIPT_TYPE:" + lbl)
        _reject_unapproved(rec, lbl)

    slots = admit(plan_raw, plan_sha256=profile["plan_sha256"], source_commit=profile["native_source_commit"])
    expected_scope = {
        "mode": mode,
        "preparation_source_commit": profile["preparation_source_commit"],
        "native_source_commit": profile["native_source_commit"],
        "plan_sha256": profile["plan_sha256"],
        "envelope_sha256": profile["envelope_sha256"],
        "implementation_sha256": profile["implementation_sha256"],
        "successor_contract_version": CONTRACT_VERSION,
        "parent_archive_sha256": parent_archive_sha256,
        "parent_profile_sha256": parent_profile_sha256,
        "per_job_seconds": 5400,
        "aggregate_job_count_policy": "OWNER_UNCAPPED",
        "scientific_cost_max_jobs": SCIENTIFIC_MAX_JOBS,
        "no_retry": True,
        "platform": "PRIVATE_KAGGLE_OWNER_UI",
        **extra,
    }
    _deny(
        set(release) == {"schema", "status", "attempt_id", "scope", "owner_authority_reference"}
        and release["schema"] == "ct1-development-release-receipt-v3"
        and release["status"] == "OWNER_GRANTED_EXACT_SOURCE"
        and type(release["attempt_id"]) is str
        and bool(ATTEMPT_RE.fullmatch(release["attempt_id"]))
        and release["scope"] == expected_scope
        and type(release["owner_authority_reference"]) is str
        and bool(release["owner_authority_reference"].strip()),
        "RELEASE_RECEIPT_INVALID",
    )
    _deny(
        set(collection)
        == {
            "schema",
            "status",
            "archive_sha256",
            "parent_profile_sha256",
            "terminal_status",
            "old_session_stopped",
            "stop_session_verified",
            "operator_reference",
        }
        and collection["schema"] == "ct1-development-collection-v3"
        and collection["status"] == "OPERATOR_VERIFIED_TERMINAL"
        and collection["archive_sha256"] == parent_archive_sha256
        and collection["parent_profile_sha256"] == parent_profile_sha256
        and collection["terminal_status"] in ("COMPLETE", "ERROR", "CANCELLED")
        and collection["old_session_stopped"] is True
        and collection["stop_session_verified"] is True
        and type(collection["operator_reference"]) is str
        and bool(collection["operator_reference"].strip()),
        "COLLECTION_RECEIPT_INVALID",
    )
    _deny(
        set(resource)
        == {
            "schema",
            "status",
            "preparation_source_commit",
            "native_source_commit",
            "plan_sha256",
            "envelope_sha256",
            "collection_sha256",
            "aggregate_job_count_policy",
            "per_job_seconds",
            "scientific_cost_max_jobs",
            "fit_guarantee_claimed",
        } | set(extra)
        and resource["schema"] == "ct1-development-resource-admission-v3"
        and all(resource[key] == value for key, value in extra.items())
        and resource["status"] == "OWNER_ADMITTED_UNCAPPED_TECHNICAL_POLICY"
        and resource["preparation_source_commit"] == profile["preparation_source_commit"]
        and resource["native_source_commit"] == profile["native_source_commit"]
        and resource["plan_sha256"] == profile["plan_sha256"]
        and resource["envelope_sha256"] == profile["envelope_sha256"]
        and resource["collection_sha256"] == profile["collection_receipt_sha256"]
        and resource["aggregate_job_count_policy"] == "OWNER_UNCAPPED"
        and resource["per_job_seconds"] == 5400
        and resource["scientific_cost_max_jobs"] == SCIENTIFIC_MAX_JOBS
        and resource["fit_guarantee_claimed"] is False,
        "RESOURCE_ADMISSION_INVALID",
    )
    _deny(
        set(audit)
        == {
            "schema",
            "status",
            "preparation_source_commit",
            "native_source_commit",
            "auditor_session",
            "blocking_findings",
        } | set(extra)
        and audit["schema"] == "ct1-development-audit-v3"
        and all(audit[key] == value for key, value in extra.items())
        and audit["status"] == "PASS"
        and audit["preparation_source_commit"] == profile["preparation_source_commit"]
        and audit["native_source_commit"] == profile["native_source_commit"]
        and type(audit["auditor_session"]) is str
        and bool(audit["auditor_session"].strip())
        and audit["blocking_findings"] == [],
        "AUDIT_RECEIPT_INVALID",
    )
    return release, collection, resource, audit, slots


def allowed_v3(name):
    return name == HANDOVER_RECORD or custody_v2.allowed(name)


def journal_state_v3(root, profile):
    """Verify immutable Q21 binding + additive v3 handover manifest + 240 call dirs."""
    root = Path(root)
    q_binding_raw = read_controller_record(root, "binding.json")
    if sha256(q_binding_raw) != profile["qualification_parent"]["binding_sha256"]:
        raise ValueError("DEVELOPMENT_V3_QUALIFICATION_BINDING_MISMATCH")
    q_binding = strict_json(q_binding_raw)
    if (
        q_binding.get("schema") != "CT1_QUALIFICATION_ONLY_V1"
        or q_binding.get("profile_sha256") != profile["qualification_parent"]["profile_sha256"]
        or q_binding.get("plan_sha256") != profile["plan_sha256"]
        or q_binding.get("source_commit") != profile["native_source_commit"]
    ):
        raise ValueError("DEVELOPMENT_V3_QUALIFICATION_BINDING_CONTENT")
    handover = strict_json(read_controller_record(root, HANDOVER_RECORD))
    if handover != handover_record(profile):
        raise ValueError("DEVELOPMENT_V3_HANDOVER_MISMATCH")
    plan_raw = read_controller_record(root, "plan.json")
    slots = admit(plan_raw, plan_sha256=profile["plan_sha256"], source_commit=profile["native_source_commit"])
    calls = safe(root, "calls")
    if {p.name for p in calls.iterdir()} != {f"{s.ordinal:03}" for s in slots}:
        raise ValueError("DEVELOPMENT_V3_CALL_DIRECTORY_MEMBERSHIP")
    return slots


def measured_jobs_v3(root, profile):
    """Read immutable Q21 + unbounded development/continuation closed jobs without 4-job crash."""
    from safeshift.fulltrain.supervision import process_group_closed

    root = Path(root)
    slots = journal_state_v3(root, profile)
    q_bind_sha = profile["qualification_parent"]["binding_sha256"]
    dev_bind_sha = campaign_binding_sha256(profile)

    admissions = safe(root, "admissions")
    names = sorted(p.name for p in admissions.iterdir()) if admissions.exists() else []
    if not names or names != [f"{i:03}" for i in range(1, len(names) + 1)] or len(names) > MAX_TECHNICAL_JOBS:
        raise ValueError("DEVELOPMENT_V3_ADMISSION_PREFIX")

    custody = root / "custody"
    custody_files = sorted(custody.iterdir()) if custody.exists() else []
    if [p.name for p in custody_files] != [f"{i:03}.json" for i in range(1, len(custody_files) + 1)] or len(
        custody_files
    ) > MAX_TECHNICAL_JOBS:
        raise ValueError("DEVELOPMENT_V3_CUSTODY_PREFIX")
    prior_custody = None
    prior_child_profile = None
    transported_closures = {}
    runtime_binding = runtime_transition_binding(profile)
    runtime_children = {}
    if runtime_binding and len(custody_files) not in (len(names) - 1, len(names)):
        raise ValueError("DEVELOPMENT_V3_RUNTIME_CUSTODY_LENGTH")
    for cidx, cfile in enumerate(custody_files, 1):
        raw = read_controller_record(custody, cfile.name)
        rec = strict_json(raw)
        expected_runtime = _runtime_custody_fields(profile, cidx)
        if ({key: rec[key] for key in ("source_transition", "runtime_binding") if key in rec} != expected_runtime):
            raise ValueError("DEVELOPMENT_V3_RUNTIME_CUSTODY_BINDING")
        if runtime_binding and cidx == 1 and sha256(raw) != V8_TRANSITION_ANCHOR["custody_sha256"]:
            raise ValueError("DEVELOPMENT_V3_RUNTIME_V8_CUSTODY_PREFIX")
        if runtime_binding and cidx == 2:
            anchor = V8_TRANSITION_ANCHOR
            if (rec.get("parent_archive_sha256"), rec.get("parent_profile_sha256"), rec.get("collection_sha256")) != (
                anchor["archive_sha256"], anchor["profile_sha256"], anchor["collection_sha256"]
            ):
                raise ValueError("DEVELOPMENT_V3_RUNTIME_V8_CUSTODY_EDGE")
        if expected_runtime:
            runtime_children[cidx + 1] = rec.get("child_profile_sha256")
        if rec.get("previous_custody_sha256") != prior_custody:
            raise ValueError("DEVELOPMENT_V3_CUSTODY_CHAIN")
        if not (
            _is_hex64(rec.get("parent_archive_sha256"))
            and _is_hex64(rec.get("parent_profile_sha256"))
            and _is_hex64(rec.get("child_profile_sha256"))
            and _is_hex64(rec.get("collection_sha256"))
        ):
            raise ValueError("DEVELOPMENT_V3_CUSTODY_FIELDS")
        if cidx == 1:
            if (
                rec["parent_archive_sha256"] != profile["qualification_parent"]["archive_sha256"]
                or rec["parent_profile_sha256"] != profile["qualification_parent"]["profile_sha256"]
            ):
                raise ValueError("DEVELOPMENT_V3_CUSTODY_Q21_ANCHOR")
        elif prior_child_profile is not None and rec["parent_profile_sha256"] != prior_child_profile:
            raise ValueError("DEVELOPMENT_V3_CUSTODY_PROFILE_LINK")
        prior_child_profile = rec["child_profile_sha256"]
        prior_custody = sha256(raw)
        for cname, cdigest in rec.get("closures", {}).items():
            transported_closures[cname] = cdigest

    jobs = []
    previous = None
    seen_attempts = set()
    for idx, name in enumerate(names, 1):
        directory = safe(admissions, name)
        start = read_controller_record(directory, "reservation.json")
        end = read_controller_record(directory, "closure.json")
        row = strict_json(start)
        closed = strict_json(end)
        fields = (*RUNTIME_TRANSITION_FIELDS, "preparation_source_commit")
        if ({key: row[key] for key in fields if key in row} != (runtime_binding if idx >= 3 else {})
                or (runtime_binding and idx >= 3 and row.get("job_profile_sha256") != runtime_children.get(idx))):
            raise ValueError("DEVELOPMENT_V3_RUNTIME_RESERVATION_BINDING")
        if runtime_binding and idx == 2 and (
            row.get("attempt_id") != V8_TRANSITION_ANCHOR["attempt_id"]
            or row.get("job_profile_sha256") != V8_TRANSITION_ANCHOR["profile_sha256"]
        ):
            raise ValueError("DEVELOPMENT_V3_RUNTIME_V8_RESERVATION_PREFIX")
        expected_bind = q_bind_sha if idx == 1 else dev_bind_sha
        expected_modes = ("qualification",) if idx == 1 else (("development",) if idx == 2 else ("continuation",))
        if (
            row.get("binding_sha256") != expected_bind
            or row.get("previous_sha256") != previous
            or row.get("mode") not in expected_modes
            or (idx >= 2 and not _is_hex64(row.get("job_profile_sha256")))
            or row.get("attempt_id") in seen_attempts
            or closed.get("reservation_sha256") != sha256(start)
            or not closed.get("process_receipts_sha256")
            or closed.get("terminal_closure") != "VERIFIED"
            or type(closed.get("wall_ms")) is not int
            or not 0 <= closed["wall_ms"] <= MAX_JOB_MS
        ):
            raise ValueError("DEVELOPMENT_V3_CLOSURE_BINDING")
        if idx == 1 and row["attempt_id"] != profile["qualification_parent"]["attempt_id"]:
            raise ValueError("DEVELOPMENT_V3_Q21_ATTEMPT_MISMATCH")
        seen_attempts.add(row["attempt_id"])

        closure_rel = f"admissions/{name}/closure.json"
        if transported_closures.get(closure_rel) != sha256(end):
            op = safe(root.parent, "operations/" + row["attempt_id"])
            for phase, digest in closed["process_receipts_sha256"].items():
                receipt = strict_json(checked(read_controller_record(op, phase + "-supervisor.json"), digest))
                if not process_group_closed(receipt):
                    raise ValueError("DEVELOPMENT_V3_UNKNOWN_EXIT")

        job = {
            "attempt_id": row["attempt_id"],
            "phase": "qualification" if row["mode"] == "qualification" else "development",
            "wall_ms": closed["wall_ms"],
        }
        if idx == 1:
            calls = safe(root, "qualification/" + row["attempt_id"])
            if not calls.is_dir() or ({p.name for p in calls.iterdir()} - {"001", "002", "003"}):
                raise ValueError("DEVELOPMENT_V3_QUALIFICATION_SLOT_MEMBERSHIP")
            consumed = measured = ms = 0
            for s in slots[:3]:
                sample = calls / f"{s.ordinal:03}"
                members = list(sample.iterdir()) if sample.exists() else []
                legal = {"intent.json", "tokens.json", "raw.json", "failure.json"}
                for member in members:
                    partial = PENDING.fullmatch(member.name)
                    if member.name not in legal and not (
                        partial and partial[1] in ("intent", "tokens", "raw", "failure")
                    ):
                        raise ValueError("DEVELOPMENT_V3_QUALIFICATION_RECORD_MEMBERSHIP")
                    read_slot_record(sample, member.name)
                if sample.exists() and any(sample.iterdir()):
                    consumed += 1
                if (sample / "raw.json").exists():
                    raw_obj = strict_json(read_slot_record(sample, "raw.json"))
                    tokens_raw = read_slot_record(sample, "tokens.json")
                    tokens_obj = strict_json(tokens_raw)
                    _tokens(tokens_obj)
                    intent = strict_json(read_controller_record(sample, "intent.json"))
                    if (
                        intent.get("identity") != asdict(s)
                        or intent.get("attempt_id") != row["attempt_id"]
                        or raw_obj.get("tokens_sha256") != sha256(tokens_raw)
                        or raw_obj.get("raw_sha256") != sha256(raw_obj["raw_text"].encode("utf-8"))
                        or raw_obj["cost"]["generate_ms"] != round(tokens_obj["seconds"] * 1000)
                        or raw_obj["cost"]["output_tokens"]
                        != len(tokens_obj["returned_ids"][0]) - len(tokens_obj["input_ids"])
                    ):
                        raise ValueError("DEVELOPMENT_V3_QUALIFICATION_CUSTODY")
                    measured += 1
                    ms += raw_obj["cost"]["generate_ms"]
            if measured != 3 or consumed != 3:
                raise ValueError("DEVELOPMENT_V3_Q21_THREE_MEASURED_CALLS_REQUIRED")
            job["qualification"] = {
                "consumed_calls": consumed,
                "measured_calls": measured,
                "measured_generate_ms": ms,
            }
        jobs.append(job)
        previous = sha256(end)
    return jobs


def reserve_job_v3(root, profile, *, attempt_id, mode, cell_started, now):
    """Append unbounded (job 2..999) local serial reservation after immutable Q21 job 1."""
    if mode not in ("development", "continuation"):
        raise ValueError("DEVELOPMENT_V3_JOB_MODE")
    transition = validate_runtime_transition_profile(profile, mode=mode)
    if type(attempt_id) is not str or not ATTEMPT_RE.fullmatch(attempt_id):
        raise ValueError("DEVELOPMENT_V3_ATTEMPT_ID")
    root = Path(root)
    prior_jobs = measured_jobs_v3(root, profile)
    if mode == "development" and len(prior_jobs) != 1:
        raise ValueError("DEVELOPMENT_V3_DEVELOPMENT_REQUIRES_ONLY_Q21_PARENT")
    if mode == "continuation" and len(prior_jobs) < 2:
        raise ValueError("DEVELOPMENT_V3_CONTINUATION_REQUIRES_PRIOR_DEV_JOB")
    if any(j["attempt_id"] == attempt_id for j in prior_jobs):
        raise ValueError("DEVELOPMENT_V3_DUPLICATE_ATTEMPT")

    admissions = safe(root, "admissions")
    if len(prior_jobs) >= MAX_TECHNICAL_JOBS:
        raise ValueError("DEVELOPMENT_V3_TECHNICAL_JOB_FORMAT_BOUND")
    last_closure = read_controller_record(safe(admissions, f"{len(prior_jobs):03}"), "closure.json")
    profile_sha = sha256(json_bytes(profile))
    if transition:
        custody = strict_json(read_controller_record(safe(root, "custody"), f"{len(prior_jobs):03}.json"))
        if custody.get("child_profile_sha256") != profile_sha:
            raise ValueError("DEVELOPMENT_V3_RUNTIME_ACTIVE_CUSTODY")
    cutoffs = control.deadlines(cell_started, now)
    directory = safe(admissions, f"{len(prior_jobs) + 1:03}")
    directory.mkdir(exist_ok=False)
    publish_slot(
        directory / "reservation.json",
        {
            "attempt_id": attempt_id,
            "mode": mode,
            "binding_sha256": campaign_binding_sha256(profile),
            "job_profile_sha256": profile_sha,
            "previous_sha256": sha256(last_closure),
            "cell_started": cell_started,
            "job_deadline": cutoffs["job"],
            "reserved_wall_ms": control.JOB_SECONDS * 1000,
            **runtime_transition_binding(profile),
        },
    )
    return directory, cutoffs


@dataclass(frozen=True)
class FrozenScorerProjection:
    admissibility: str
    scientific_cost_cap_status: str
    job_count: int
    max_scientific_jobs: int
    ledger_sha256: str
    plan_sha256: str
    all_raw_retained: bool
    first_four_subsetting_forbidden: bool
    records_count: int
    attempt_costs: tuple
    jobs: tuple
    panel: LockedSuccessorPanel | None


def _validate_over_cap_ledger(plan_raw, ledger_raw, *, plan_sha256, ledger_sha256, source_commit):
    """Validate >4-job raw ledger truthfully without subsetting to first 4 jobs or mutating ct1_e2."""
    plan = strict_json(checked(plan_raw, plan_sha256).decode("utf-8"))
    version = plan.pop("successor_contract_version", 1)
    contract = checked_contract(version=version)
    if version in (2, 3, 4, 5) and plan["runtime_sha256"] != sha256(json_bytes(contract.runtime())):
        raise ValueError("SUCCESSOR_FORMAT_RUNTIME_HASH")
    slots = _plan_slots(plan, plan_sha256, contract)
    if plan["source_commit"] != source_commit:
        raise ValueError("SUCCESSOR_SOURCE_LOCK")
    ledger = strict_json(checked(ledger_raw, ledger_sha256).decode("utf-8"))
    fields(ledger, {"plan_sha256", "jobs", "records"})
    if ledger["plan_sha256"] != plan_sha256 or type(ledger["records"]) is not list or type(ledger["jobs"]) is not list:
        raise ValueError("DEVELOPMENT_V3_LEDGER_BINDING")

    jobs_by_id = {}
    for row in ledger["jobs"]:
        fields(row, {"attempt_id", "phase", "wall_ms"}, {"qualification"})
        if row["phase"] == "qualification":
            q = row.get("qualification")
            fields(q, set(QualificationCost.__dataclass_fields__))
            if (
                any(type(v) is not int or v < 0 for v in q.values())
                or q["measured_calls"] > q["consumed_calls"]
                or (q["measured_calls"] == 0 and q["measured_generate_ms"] != 0)
            ):
                raise ValueError("DEVELOPMENT_V3_QUALIFICATION_COST")
            job = Job(row["attempt_id"], row["phase"], row["wall_ms"], QualificationCost(**q))
        else:
            if "qualification" in row:
                raise ValueError("DEVELOPMENT_V3_QUALIFICATION_COST_ONLY_FOR_QUALIFICATION")
            job = Job(**row)
        if (
            job.attempt_id in jobs_by_id
            or job.phase not in ("development", "qualification", "retry")
            or type(job.wall_ms) is not int
            or not 0 <= job.wall_ms <= MAX_JOB_MS
        ):
            raise ValueError("DEVELOPMENT_V3_JOB_BINDING")
        jobs_by_id[job.attempt_id] = job

    rows_by_ord = {}
    prev = 0
    for rec in ledger["records"]:
        if type(rec) is not dict or type(rec.get("identity")) is not dict:
            raise ValueError("DEVELOPMENT_V3_RECORD_TYPE")
        ordinal = rec["identity"].get("ordinal")
        if type(ordinal) is not int or not prev < ordinal <= 240:
            raise ValueError("DEVELOPMENT_V3_RECORD_ORDER")
        rows_by_ord[ordinal] = rec
        prev = ordinal

    stages = []
    for slot in slots:
        stage, _ = _replay_slot(slot, rows_by_ord.get(slot.ordinal), jobs_by_id, contract)
        stages.append(stage)
    attempt_costs = _attempt_costs(jobs_by_id.values(), stages)
    return FrozenScorerProjection(
        admissibility="NOT_ADMISSIBLE_TO_FROZEN_SCORER",
        scientific_cost_cap_status="SCIENTIFIC_COST_CAP_EXCEEDED",
        job_count=len(jobs_by_id),
        max_scientific_jobs=SCIENTIFIC_MAX_JOBS,
        ledger_sha256=ledger_sha256,
        plan_sha256=plan_sha256,
        all_raw_retained=True,
        first_four_subsetting_forbidden=True,
        records_count=len(ledger["records"]),
        attempt_costs=tuple(attempt_costs),
        jobs=tuple(asdict(j) for j in jobs_by_id.values()),
        panel=None,
    )


def project_for_frozen_scorer(plan_raw, ledger_raw, *, plan_sha256, ledger_sha256, source_commit):
    """Project <=4 jobs directly to frozen ct1_successor.lock_panel; >4 jobs stay retained and blocked."""
    ledger = strict_json(checked(ledger_raw, ledger_sha256).decode("utf-8"))
    if type(ledger.get("jobs")) is not list:
        raise ValueError("DEVELOPMENT_V3_LEDGER_JOBS")
    if len(ledger["jobs"]) <= SCIENTIFIC_MAX_JOBS:
        panel = lock_panel(
            plan_raw,
            ledger_raw,
            plan_sha256=plan_sha256,
            ledger_sha256=ledger_sha256,
            source_commit=source_commit,
        )
        stages = [getattr(case, arm.lower()) for case in panel.projection.cases for arm in ("A", "D", "F")]
        attempt_costs = _attempt_costs(panel.projection.jobs, stages)
        return FrozenScorerProjection(
            admissibility="ADMISSIBLE_TO_FROZEN_SCORER",
            scientific_cost_cap_status="WITHIN_FOUR_JOB_ADMISSION_BOUND",
            job_count=len(panel.projection.jobs),
            max_scientific_jobs=SCIENTIFIC_MAX_JOBS,
            ledger_sha256=ledger_sha256,
            plan_sha256=plan_sha256,
            all_raw_retained=True,
            first_four_subsetting_forbidden=True,
            records_count=len(ledger["records"]),
            attempt_costs=tuple(attempt_costs),
            jobs=tuple(asdict(j) for j in panel.projection.jobs),
            panel=panel,
        )
    return _validate_over_cap_ledger(
        plan_raw,
        ledger_raw,
        plan_sha256=plan_sha256,
        ledger_sha256=ledger_sha256,
        source_commit=source_commit,
    )


def reconstruct_v3(root, profile):
    """Deterministically reconstruct full raw ledger and frozen-scorer projection for 1..N jobs."""
    root = Path(root)
    slots = journal_state_v3(root, profile)
    plan_raw = read_controller_record(root, "plan.json")
    contract = checked_contract(version=profile["successor_contract_version"])
    rows = measured_jobs_v3(root, profile)
    jobs_map = {}
    for row in rows:
        if row["phase"] == "qualification":
            jobs_map[row["attempt_id"]] = Job(
                row["attempt_id"], row["phase"], row["wall_ms"], QualificationCost(**row["qualification"])
            )
        else:
            jobs_map[row["attempt_id"]] = Job(row["attempt_id"], row["phase"], row["wall_ms"])

    claims = root / "claims"
    if claims.exists():
        expected = {f"{s.ordinal:03}.json": s for s in slots}
        for claim in claims.iterdir():
            if claim.name not in expected:
                raise ValueError("DEVELOPMENT_V3_CLAIM_MEMBERSHIP")
            slot = expected[claim.name]
            sample = safe(root, f"calls/{slot.ordinal:03}")
            value = strict_json(read_controller_record(claims, claim.name))
            if (
                set(value) != {"identity", "attempt_id"}
                or value["identity"] != asdict(slot)
                or value["attempt_id"] not in jobs_map
                or jobs_map[value["attempt_id"]].phase == "qualification"
                or (sample / "intent.json").exists()
                or not any(PENDING.fullmatch(p.name) for p in sample.iterdir())
            ):
                raise ValueError("DEVELOPMENT_V3_ORPHAN_CLAIM_BINDING")

    records = [r for s in slots if (r := _row(root, s, jobs_map, contract)) is not None]
    ledger = json_bytes({"plan_sha256": profile["plan_sha256"], "jobs": rows, "records": records})
    projection = project_for_frozen_scorer(
        plan_raw,
        ledger,
        plan_sha256=profile["plan_sha256"],
        ledger_sha256=sha256(ledger),
        source_commit=profile["native_source_commit"],
    )
    return projection, ledger


def _inventory_v3(root):
    root = Path(root)
    result = {}
    size = 0
    for path in root.rglob("*"):
        _no_alias(path)
        if path.is_dir():
            continue
        name = path.relative_to(root).as_posix()
        if not allowed_v3(name):
            raise ValueError("DEVELOPMENT_V3_TRANSPORT_MEMBER:" + name)
        raw = read_regular(path, 512 * 2**10)
        size += len(raw)
        if size > ARCHIVE_LIMIT or len(result) >= 4096:
            raise ValueError("DEVELOPMENT_V3_TRANSPORT_BOUND")
        result[name] = raw
    return result


def export_journal_v3(root, profile, archive):
    """Atomically export immutable v3 journal ZIP for any job count 1..N without crashing at >4 jobs."""
    root = Path(root)
    jobs = measured_jobs_v3(root, profile)
    profile_sha = sha256(json_bytes(profile))
    if len(jobs) >= 2:
        last_res = strict_json(read_controller_record(safe(root, f"admissions/{len(jobs):03}"), "reservation.json"))
        if last_res.get("job_profile_sha256") != profile_sha:
            raise ValueError("DEVELOPMENT_V3_EXPORT_JOB_PROFILE_MISMATCH")
    _, ledger = reconstruct_v3(root, profile)
    members = _inventory_v3(root)
    marker = {
        "schema": JOURNAL_SCHEMA_V3,
        "profile_sha256": profile_sha,
        "campaign_binding_sha256": campaign_binding_sha256(profile),
        "ledger_sha256": sha256(ledger),
        "members": {n: sha256(b) for n, b in members.items()},
    }
    archive = Path(archive)
    if archive.exists():
        raise FileExistsError(str(archive))
    partial = archive.with_name(archive.name + ".partial")
    with partial.open("xb") as out:
        with ZipFile(out, "w", compression=ZIP_DEFLATED) as z:
            for name, raw in sorted(members.items()):
                z.writestr(name, raw)
            z.writestr("transport.json", json_bytes(marker))
    if partial.stat().st_size > ARCHIVE_LIMIT:
        raise ValueError("DEVELOPMENT_V3_COMPRESSED_BOUND")
    digest = sha256(read_regular(partial, ARCHIVE_LIMIT))
    partial.rename(archive)
    return digest


def _check_single_basename(name, label):
    if (
        type(name) is not str
        or not name
        or "/" in name
        or "\\" in name
        or ":" in name
        or name in (".", "..")
        or PurePosixPath(name).name != name
    ):
        raise ValueError("DEVELOPMENT_V3_INVALID_BASENAME:" + label)
    return name


def write_parent_transport_b64(archive_path, destination_dir, *, parent_profile_sha256, expected_archive_sha256=None):
    """Encode an immutable parent ZIP as strict ASCII Base64 + versioned transport marker (non-archive for Kaggle)."""
    archive_path = Path(archive_path)
    for comp in (*reversed(archive_path.parents), archive_path):
        _no_alias(comp)
    raw = read_regular(archive_path, PARENT_ARCHIVE_COMPRESSED_LIMIT)
    if not raw or len(raw) > PARENT_ARCHIVE_COMPRESSED_LIMIT:
        raise ValueError("DEVELOPMENT_V3_PARENT_ARCHIVE_SIZE_BOUND")
    actual_sha = sha256(raw)
    if expected_archive_sha256 is not None and actual_sha != expected_archive_sha256:
        raise ValueError("DEVELOPMENT_V3_PARENT_ARCHIVE_SHA_MISMATCH")
    if not _is_hex64(parent_profile_sha256):
        raise ValueError("DEVELOPMENT_V3_PARENT_PROFILE_SHA_INVALID")
    with ZipFile(BytesIO(raw)) as zf:
        if zf.testzip() is not None:
            raise ValueError("DEVELOPMENT_V3_PARENT_ARCHIVE_CRC_INVALID")
    archive_name = _check_single_basename(archive_path.name, "archive")
    transport_name = _check_single_basename(archive_name + ".b64", "transport")
    encoded = base64.b64encode(raw)
    if len(encoded) != 4 * ((len(raw) + 2) // 3) or len(encoded) > PARENT_TRANSPORT_ENCODED_LIMIT:
        raise ValueError("DEVELOPMENT_V3_PARENT_TRANSPORT_SIZE_BOUND")
    manifest = {
        "schema": PARENT_TRANSPORT_SCHEMA,
        "encoding": PARENT_TRANSPORT_ENCODING,
        "archive": archive_name,
        "archive_bytes": len(raw),
        "archive_sha256": actual_sha,
        "transport": transport_name,
        "transport_bytes": len(encoded),
        "transport_sha256": sha256(encoded),
        "parent_profile_sha256": parent_profile_sha256,
    }
    dest = Path(destination_dir)
    dest.mkdir(parents=True, exist_ok=True)
    for comp in (*reversed(dest.parents), dest):
        if not stat.S_ISDIR(_no_alias(comp).st_mode):
            raise ValueError("DEVELOPMENT_V3_PARENT_TRANSPORT_DEST_INVALID")
    transport_dest = safe(dest, transport_name)
    marker_dest = safe(dest, PARENT_TRANSPORT_MARKER)
    with transport_dest.open("xb") as stream:
        stream.write(encoded)
    with marker_dest.open("xb") as stream:
        stream.write(json_bytes(manifest))
    return manifest


def resolve_parent_archive_bytes(
    parent_dir,
    parent_val,
    *,
    expected_archive_sha256,
    expected_profile_sha256,
    allow_raw_zip=True,
):
    """Strictly resolve parent archive bytes from ASCII Base64 transport or legacy raw ZIP; refuse ambiguity/extraction."""
    parent_dir = Path(parent_dir)
    for comp in (*reversed(parent_dir.parents), parent_dir):
        if not stat.S_ISDIR(_no_alias(comp).st_mode):
            raise ValueError("DEVELOPMENT_V3_PARENT_DIR_INVALID")
    if type(parent_val) is not dict:
        raise ValueError("DEVELOPMENT_V3_PARENT_MARKER_TYPE")
    archive_name = _check_single_basename(parent_val.get("archive"), "archive")
    if (
        parent_val.get("archive_sha256") != expected_archive_sha256
        or parent_val.get("profile_sha256") != expected_profile_sha256
        or not _is_hex64(expected_archive_sha256)
        or not _is_hex64(expected_profile_sha256)
    ):
        raise ValueError("DEVELOPMENT_V3_PARENT_IDENTITY_BINDING")

    # Refuse Kaggle backend auto-extracted directory (e.g. `<stem>/` containing loose files).
    extracted_stem = Path(archive_name).stem
    if extracted_stem and extracted_stem != archive_name:
        extracted_path = parent_dir / extracted_stem
        if os.path.lexists(extracted_path):
            raise ValueError("DEVELOPMENT_V3_PARENT_EXTRACTED_DIRECTORY_FORBIDDEN:" + extracted_stem)

    raw_path = parent_dir / archive_name
    marker_path = parent_dir / PARENT_TRANSPORT_MARKER
    has_raw = os.path.lexists(raw_path)
    has_marker = os.path.lexists(marker_path)
    b64_entries = sorted(p for p in parent_dir.iterdir() if p.name.endswith(".b64"))
    zip_entries = sorted(p for p in parent_dir.iterdir() if p.name.endswith(".zip"))

    if (has_raw or zip_entries) and (has_marker or b64_entries):
        raise ValueError("DEVELOPMENT_V3_AMBIGUOUS_PARENT_ARCHIVE_AND_TRANSPORT")

    if has_marker:
        _no_alias(marker_path)
        marker_raw = read_regular(marker_path, 65536)
        marker = strict_json(marker_raw)
        if type(marker) is not dict or set(marker) != PARENT_TRANSPORT_FIELDS:
            raise ValueError("DEVELOPMENT_V3_PARENT_TRANSPORT_SCHEMA")
        transport_name = _check_single_basename(marker.get("transport"), "transport")
        if (
            marker["schema"] != PARENT_TRANSPORT_SCHEMA
            or marker["encoding"] != PARENT_TRANSPORT_ENCODING
            or marker["archive"] != archive_name
            or marker["archive_sha256"] != expected_archive_sha256
            or marker["parent_profile_sha256"] != expected_profile_sha256
            or not transport_name.endswith(".b64")
            or transport_name in (archive_name, PARENT_TRANSPORT_MARKER)
            or type(marker["archive_bytes"]) is not int
            or type(marker["transport_bytes"]) is not int
            or not 0 < marker["archive_bytes"] <= PARENT_ARCHIVE_COMPRESSED_LIMIT
            or marker["transport_bytes"] != 4 * ((marker["archive_bytes"] + 2) // 3)
            or not _is_hex64(marker["transport_sha256"])
        ):
            raise ValueError("DEVELOPMENT_V3_PARENT_TRANSPORT_VALUES")
        if [p.name for p in b64_entries] != [transport_name]:
            raise ValueError("DEVELOPMENT_V3_PARENT_TRANSPORT_AMBIGUOUS_OR_MISSING_B64")
        transport_path = safe(parent_dir, transport_name)
        _no_alias(transport_path)
        # Use transport-sized bound (NOT 64 KiB controller cap!).
        encoded = read_regular(transport_path, PARENT_TRANSPORT_ENCODED_LIMIT)
        if len(encoded) != marker["transport_bytes"] or sha256(encoded) != marker["transport_sha256"]:
            raise ValueError("DEVELOPMENT_V3_PARENT_TRANSPORT_BYTES_OR_SHA")
        try:
            decoded = base64.b64decode(encoded, validate=True)
        except binascii.Error as error:
            raise ValueError("DEVELOPMENT_V3_PARENT_TRANSPORT_BASE64_INVALID") from error
        if len(decoded) != marker["archive_bytes"] or sha256(decoded) != expected_archive_sha256:
            raise ValueError("DEVELOPMENT_V3_PARENT_TRANSPORT_DECODED_SHA_MISMATCH")
        return decoded, "base64_transport", marker

    if b64_entries:
        raise ValueError("DEVELOPMENT_V3_ORPHAN_PARENT_TRANSPORT_WITHOUT_MARKER")

    if has_raw:
        if not allow_raw_zip:
            raise ValueError("DEVELOPMENT_V3_RAW_ZIP_DISALLOWED_TRANSPORT_REQUIRED")
        _no_alias(raw_path)
        raw = read_regular(safe(parent_dir, archive_name), PARENT_ARCHIVE_COMPRESSED_LIMIT)
        if sha256(raw) != expected_archive_sha256:
            raise ValueError("DEVELOPMENT_V3_PARENT_ARCHIVE_SHA_MISMATCH")
        return raw, "raw_zip", None

    raise FileNotFoundError("DEVELOPMENT_V3_PARENT_ARCHIVE_MISSING:" + archive_name)


@contextmanager
def _materialize_verified_archive_bytes(decoded, archive_name, *, scratch_root):
    scratch_root = Path(scratch_root)
    for comp in (*reversed(scratch_root.parents), scratch_root):
        if not stat.S_ISDIR(_no_alias(comp).st_mode):
            raise ValueError("DEVELOPMENT_V3_SCRATCH_ROOT_INVALID")
    archive_name = _check_single_basename(archive_name, "archive")
    with tempfile.TemporaryDirectory(prefix=".parent-v3-", dir=scratch_root) as owned_tmp:
        materialized = Path(owned_tmp) / archive_name
        with materialized.open("xb") as stream:
            stream.write(decoded)
        yield materialized


@contextmanager
def materialize_parent_archive(
    parent_dir,
    parent_val,
    *,
    scratch_root,
    expected_archive_sha256,
    expected_profile_sha256,
    allow_raw_zip=True,
):
    """Materialize verified parent ZIP into exclusive guarded temp scratch outside read-only Inputs."""
    decoded, source_kind, marker = resolve_parent_archive_bytes(
        parent_dir,
        parent_val,
        expected_archive_sha256=expected_archive_sha256,
        expected_profile_sha256=expected_profile_sha256,
        allow_raw_zip=allow_raw_zip,
    )
    with _materialize_verified_archive_bytes(decoded, parent_val["archive"], scratch_root=scratch_root) as materialized:
        yield materialized, source_kind, marker


def _read_and_validate_archive(archive, archive_sha256, *, expected_schema, expected_profile_sha256):
    """Validate outer SHA, member paths, sizes, CRCs, and transport manifest BEFORE extraction."""
    archive = Path(archive)
    _no_alias(archive)
    sealed = checked(read_regular(archive, ARCHIVE_LIMIT), archive_sha256)
    payload = {}
    total = 0
    with ZipFile(BytesIO(sealed)) as z:
        infos = z.infolist()
        if len(infos) > 4097:
            raise ValueError("DEVELOPMENT_V3_ARCHIVE_COUNT")
        for info in infos:
            name = info.filename
            p = PurePosixPath(name)
            if (
                name in payload
                or p.is_absolute()
                or ".." in p.parts
                or p.as_posix() != name
                or ":" in name
                or "\\" in name
                or info.is_dir()
                or stat.S_IFMT(info.external_attr >> 16) not in (0, stat.S_IFREG)
                or not (allowed_v3(name) or name == "transport.json")
                or info.file_size > 512 * 2**10
            ):
                raise ValueError("DEVELOPMENT_V3_ARCHIVE_MEMBER:" + name)
            total += info.file_size
            if total > ARCHIVE_LIMIT:
                raise ValueError("DEVELOPMENT_V3_EXPANDED_BOUND")
            payload[name] = z.read(info)  # Enforces ZIP CRC32 before extraction.
    if "transport.json" not in payload:
        raise ValueError("DEVELOPMENT_V3_MISSING_TRANSPORT")
    marker = strict_json(payload.pop("transport.json"))
    if (
        marker.get("schema") != expected_schema
        or marker.get("profile_sha256") != expected_profile_sha256
        or set(marker.get("members", {})) != set(payload)
        or any(sha256(payload[k]) != v for k, v in marker["members"].items())
        or "binding.json" not in payload
        or "plan.json" not in payload
    ):
        raise ValueError("DEVELOPMENT_V3_TRANSPORT_MANIFEST")
    return payload, marker


def restore_journal_v3(archive, archive_sha256, destination, profile, collection_raw, collection_sha256, *, mode):
    """Atomically restore Q21 parent (mode=development) or v3 parent (mode=continuation) with no overwrite."""
    if mode not in ("development", "continuation"):
        raise ValueError("DEVELOPMENT_V3_RESTORE_MODE")
    transition = validate_runtime_transition_profile(profile, mode=mode)
    first_transition = False
    if mode == "development":
        if archive_sha256 != profile["qualification_parent"]["archive_sha256"]:
            raise ValueError("DEVELOPMENT_V3_Q21_ARCHIVE_ANCHOR_MISMATCH")
    else:
        if archive_sha256 == profile["qualification_parent"]["archive_sha256"]:
            raise ValueError("DEVELOPMENT_V3_CONTINUATION_CANNOT_REPLAY_Q21")

    collection = strict_json(checked(collection_raw, collection_sha256))
    _reject_unapproved(collection, "collection")
    if (
        set(collection)
        != {
            "schema",
            "status",
            "archive_sha256",
            "parent_profile_sha256",
            "terminal_status",
            "old_session_stopped",
            "stop_session_verified",
            "operator_reference",
        }
        or collection["schema"] != "ct1-development-collection-v3"
        or collection["status"] != "OPERATOR_VERIFIED_TERMINAL"
        or collection["archive_sha256"] != archive_sha256
        or not _is_hex64(collection["parent_profile_sha256"])
        or collection["terminal_status"] not in ("COMPLETE", "ERROR", "CANCELLED")
        or collection["old_session_stopped"] is not True
        or collection["stop_session_verified"] is not True
        or type(collection["operator_reference"]) is not str
        or not collection["operator_reference"].strip()
    ):
        raise ValueError("DEVELOPMENT_V3_PARENT_TERMINAL_CUSTODY")

    if mode == "development":
        expected_parent_profile = profile["qualification_parent"]["profile_sha256"]
        if collection["parent_profile_sha256"] != expected_parent_profile:
            raise ValueError("DEVELOPMENT_V3_PARENT_TERMINAL_CUSTODY")
    else:
        expected_parent_profile = collection["parent_profile_sha256"]
        if expected_parent_profile == profile["qualification_parent"]["profile_sha256"]:
            raise ValueError("DEVELOPMENT_V3_PARENT_TERMINAL_CUSTODY")

    expected_schema = "ct1-development-journal-v2" if mode == "development" else JOURNAL_SCHEMA_V3
    payload, marker = _read_and_validate_archive(
        archive, archive_sha256, expected_schema=expected_schema, expected_profile_sha256=expected_parent_profile
    )
    if sha256(payload["binding.json"]) != profile["qualification_parent"]["binding_sha256"]:
        raise ValueError("DEVELOPMENT_V3_PARENT_Q21_BINDING")
    if sha256(payload["plan.json"]) != profile["plan_sha256"]:
        raise ValueError("DEVELOPMENT_V3_PARENT_PLAN")
    if mode == "development":
        if HANDOVER_RECORD in payload:
            raise ValueError("DEVELOPMENT_V3_Q21_MUST_NOT_HAVE_HANDOVER")
        if any(k.startswith("calls/") for k in payload):
            raise ValueError("DEVELOPMENT_V3_Q21_MUST_HAVE_ZERO_DEV_CALLS")
    else:
        if marker.get("campaign_binding_sha256") != campaign_binding_sha256(profile):
            raise ValueError("DEVELOPMENT_V3_CONTINUATION_CAMPAIGN_BINDING")
        if HANDOVER_RECORD not in payload or strict_json(payload[HANDOVER_RECORD]) != handover_record(profile):
            raise ValueError("DEVELOPMENT_V3_CONTINUATION_HANDOVER")
        adm_res_names = sorted(
            n for n in payload if re.fullmatch(r"admissions/[0-9]{3}/reservation\.json", n)
        )
        if len(adm_res_names) < 2:
            raise ValueError("DEVELOPMENT_V3_CONTINUATION_REQUIRES_PRIOR_DEV_JOB")
        last_res = strict_json(payload[adm_res_names[-1]])
        if last_res.get("job_profile_sha256") != expected_parent_profile:
            raise ValueError("DEVELOPMENT_V3_CONTINUATION_PARENT_PROFILE_MISMATCH")
        custody_names = sorted(n for n in payload if re.fullmatch(r"custody/[0-9]{3}\.json", n))
        if not custody_names:
            raise ValueError("DEVELOPMENT_V3_CONTINUATION_MISSING_CUSTODY")
        last_custody = strict_json(payload[custody_names[-1]])
        if last_custody.get("child_profile_sha256") != expected_parent_profile:
            raise ValueError("DEVELOPMENT_V3_CONTINUATION_CUSTODY_LINK_MISMATCH")
        if transition and len(adm_res_names) == 2:
            anchor = V8_TRANSITION_ANCHOR
            if (
                (archive_sha256, expected_parent_profile, collection_sha256, last_res.get("attempt_id"))
                != (anchor["archive_sha256"], anchor["profile_sha256"], anchor["collection_sha256"], anchor["attempt_id"])
                or marker.get("campaign_binding_sha256") != anchor["campaign_binding_sha256"]
                or sha256(payload[HANDOVER_RECORD]) != anchor["handover_sha256"]
                or custody_names != ["custody/001.json"]
                or sha256(payload[custody_names[0]]) != anchor["custody_sha256"]
            ):
                raise ValueError("DEVELOPMENT_V3_RUNTIME_FIRST_PARENT_ANCHOR")
            first_transition = True
        elif transition and (
            len(custody_names) != len(adm_res_names) - 1 or any(
                last_res.get(key) != value for key, value in runtime_transition_binding(profile).items()
            )
        ):
            raise ValueError("DEVELOPMENT_V3_RUNTIME_SUCCESSOR_PARENT")

    destination = Path(destination)
    if destination.exists():
        raise FileExistsError(str(destination))
    staging_parent = destination.parent
    staging_parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".restore-v3-", dir=staging_parent) as tmp:
        stage = Path(tmp) / "journal"
        stage.mkdir(exist_ok=False)
        for name, raw in sorted(payload.items()):
            target = safe(stage, name)
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(raw)
        if mode == "development":
            publish_slot(stage / HANDOVER_RECORD, handover_record(profile))
        closures = {
            n: sha256(b) for n, b in payload.items() if re.fullmatch(r"admissions/[0-9]{3}/closure\.json", n)
        }
        custody_dir = stage / "custody"
        custody_dir.mkdir(exist_ok=True)
        prior = sorted(custody_dir.iterdir())
        if [p.name for p in prior] != [f"{i:03}.json" for i in range(1, len(prior) + 1)] or len(
            prior
        ) >= MAX_TECHNICAL_JOBS:
            raise ValueError("DEVELOPMENT_V3_CUSTODY_PREFIX")
        publish_slot(
            custody_dir / f"{len(prior) + 1:03}.json",
            {
                "collection_sha256": collection_sha256,
                "parent_archive_sha256": archive_sha256,
                "parent_profile_sha256": expected_parent_profile,
                "child_profile_sha256": sha256(json_bytes(profile)),
                "mode": mode,
                "closures": closures,
                "previous_custody_sha256": sha256(prior[-1].read_bytes()) if prior else None,
                **_runtime_custody_fields(profile, len(prior) + 1),
            },
        )
        slots = admit(
            payload["plan.json"],
            plan_sha256=profile["plan_sha256"],
            source_commit=profile["native_source_commit"],
        )
        for s in slots:
            safe(stage, f"calls/{s.ordinal:03}").mkdir(parents=True, exist_ok=True)
        projection, ledger = reconstruct_v3(stage, profile)
        if sha256(ledger) != marker["ledger_sha256"]:
            raise ValueError("DEVELOPMENT_V3_REPLAY_MISMATCH")
        if first_transition:
            pending = control.pending_slots(slots, stage / "calls")
            first = pending[0] if pending else None
            anchor = V8_TRANSITION_ANCHOR
            if (
                len(pending) != anchor["pending_count"] or first is None
                or (first.ordinal, first.case_id, first.arm) != anchor["first_pending"]
                or tuple(s.ordinal for s in slots if s not in pending) != anchor["consumed_ordinals"]
                or any(not (stage / f"calls/{i:03}/raw.json").is_file() for i in range(1, 5))
                or not (stage / "calls/005/failure.json").is_file()
            ):
                raise ValueError("DEVELOPMENT_V3_RUNTIME_V8_PENDING_PREFIX")
        if mode == "development":
            if projection.job_count != 1 or projection.records_count != 0:
                raise ValueError("DEVELOPMENT_V3_Q21_PARENT_STATE")
        custody_v2.publish_directory(stage, destination)
    return projection


def inspect_q21_archive_readonly(archive, profile):
    """Read-only CPU inspection of a copied Q21 archive without claiming StopSession or modifying original."""
    qp = profile["qualification_parent"]
    payload, marker = _read_and_validate_archive(
        archive,
        qp["archive_sha256"],
        expected_schema="ct1-development-journal-v2",
        expected_profile_sha256=qp["profile_sha256"],
    )
    if sha256(payload["binding.json"]) != qp["binding_sha256"]:
        raise ValueError("DEVELOPMENT_V3_Q21_BINDING_MISMATCH")
    if sha256(payload["plan.json"]) != profile["plan_sha256"]:
        raise ValueError("DEVELOPMENT_V3_Q21_PLAN_MISMATCH")
    slots = admit(
        payload["plan.json"],
        plan_sha256=profile["plan_sha256"],
        source_commit=profile["native_source_commit"],
    )
    dev_call_files = sorted(k for k in payload if k.startswith("calls/"))
    qual_prefix = "qualification/" + qp["attempt_id"] + "/"
    qual_raw_files = sorted(k for k in payload if k.startswith(qual_prefix) and k.endswith("/raw.json"))
    closure = strict_json(payload["admissions/001/closure.json"])
    return {
        "schema": "ct1-q21-archive-readonly-inspection-v1",
        "archive_sha256": qp["archive_sha256"],
        "outer_and_crc_valid": True,
        "member_count": len(payload),
        "transport_schema": marker["schema"],
        "transport_ledger_sha256": marker["ledger_sha256"],
        "binding_sha256": sha256(payload["binding.json"]),
        "plan_sha256": sha256(payload["plan.json"]),
        "planned_slots": len(slots),
        "qualification_attempt_id": qp["attempt_id"],
        "qualification_raw_count": len(qual_raw_files),
        "development_call_files_count": len(dev_call_files),
        "admissions_001_wall_ms": closure["wall_ms"],
        "admissions_001_terminal_closure": closure["terminal_closure"],
        "collection_status": "STOP_SESSION_UNCONFIRMED_NOT_COLLECTED",
        "stop_session_claimed": False,
        "original_archive_modified": False,
    }


def budget_sensitivity_v3(*, remaining_slots=None, completed_jobs=1):
    """Metadata-only sensitivity report from Q21 N=1 measurements; never a fit guarantee or admission."""
    rem = {"A": 80, "D": 80, "F": 80} if remaining_slots is None else dict(remaining_slots)
    if set(rem) != {"A", "D", "F"} or any(type(v) is not int or not 0 <= v <= 80 for v in rem.values()):
        raise ValueError("DEVELOPMENT_V3_REMAINING_SLOTS")
    if type(completed_jobs) is not int or completed_jobs < 1:
        raise ValueError("DEVELOPMENT_V3_COMPLETED_JOBS")
    a_s = Q21_MEASURED_RUNTIME["call_ms"]["A"] / 1000.0
    d_s = Q21_MEASURED_RUNTIME["call_ms"]["D"] / 1000.0
    f_s = Q21_MEASURED_RUNTIME["call_ms"]["F"] / 1000.0
    q21_overhead = Q21_MEASURED_RUNTIME["closure_wall_seconds"] - (a_s + d_s + f_s)
    worker_cutoff = control.JOB_SECONDS - control.EXPORT_SECONDS  # 5275 s
    last_admission = worker_cutoff - control.CALL_SECONDS  # 4675 s
    net_q21 = max(1.0, last_admission - q21_overhead)
    net_conservative = max(1.0, last_admission - (600.0 + 240.0 + 900.0))  # 2935 s

    scenarios = []
    for sid, label, fa, fd, ff in (
        ("S0_q21_1x", "Q21 N=1 linear rate (F=37 tok / 23.5s; NOT an upper bound)", a_s, d_s, f_s),
        ("S1_f_100s", "Moderate multi-observation F (F=100s/image)", a_s, d_s, 100.0),
        ("S2_f_200s", "Dense or near-cap F (F=200s/image)", a_s, d_s, 200.0),
        ("S3_watchdog_600s", "Hard per-call watchdog ceiling (600s/call across all arms)", 600.0, 600.0, 600.0),
    ):
        total_gen = rem["A"] * fa + rem["D"] * fd + rem["F"] * ff
        jobs_q21 = math.ceil(total_gen / net_q21) if total_gen > 0 else 0
        jobs_cons = math.ceil(total_gen / net_conservative) if total_gen > 0 else 0
        scenarios.append(
            {
                "id": sid,
                "label": label,
                "forecast_generation_seconds": round(total_gen, 3),
                "additional_jobs_q21_overhead": jobs_q21,
                "additional_jobs_conservative_overhead": jobs_cons,
                "total_campaign_jobs_q21_overhead": completed_jobs + jobs_q21,
                "total_campaign_jobs_conservative_overhead": completed_jobs + jobs_cons,
                "exceeds_scientific_four_job_cap_q21_overhead": (completed_jobs + jobs_q21) > SCIENTIFIC_MAX_JOBS,
                "exceeds_scientific_four_job_cap_conservative": (completed_jobs + jobs_cons) > SCIENTIFIC_MAX_JOBS,
            }
        )
    return {
        "schema": "ct1-development-budget-sensitivity-v3",
        "measurement_basis": "ONE_IMAGE_Q21_ADF_F37_NOT_UPPER_BOUND",
        "fit_guarantee": False,
        "resource_admission": "NOT_GRANTED",
        "aggregate_job_count_policy": "OWNER_UNCAPPED",
        "scientific_cost_max_jobs": SCIENTIFIC_MAX_JOBS,
        "per_job_wall_seconds": control.JOB_SECONDS,
        "per_call_watchdog_seconds": control.CALL_SECONDS,
        "export_reserve_seconds": control.EXPORT_SECONDS,
        "net_admission_window_q21_overhead_seconds": round(net_q21, 3),
        "net_admission_window_conservative_seconds": round(net_conservative, 3),
        "f_q21_token_fraction_of_768_cap": round(37 / 768, 4),
        "unknown_new_run_latency_and_vram_beyond_3205_input": True,
        "remaining_slots": rem,
        "completed_jobs": completed_jobs,
        "scenarios": scenarios,
    }


def _orchestrate_v3(root, profile, *, attempt_id, mode, cell_started, launch, clock=time.monotonic):
    """Run one serial v3 development/continuation job with closed-process custody and orphan claims."""
    from safeshift.fulltrain.supervision import process_group_closed

    root = Path(root)
    journal_state_v3(root, profile)
    directory, cutoffs = reserve_job_v3(
        root, profile, attempt_id=attempt_id, mode=mode, cell_started=cell_started, now=clock()
    )
    op = safe(root.parent, "operations/" + attempt_id)
    op.mkdir(parents=True, exist_ok=False)
    receipts = {}
    failure = None
    for phase in ("setup", "probe", "worker"):
        cutoff = min(cutoffs["worker"], clock() + {"setup": 600, "probe": 240, "worker": 5400}[phase])
        if clock() >= cutoff:
            failure = "DEADLINE_BEFORE_" + phase
            break
        try:
            receipt = launch(phase, cutoff, min(cutoffs["worker"], clock() + 900), op)
            persisted = strict_json(read_controller_record(op, phase + "-supervisor.json"))
            if persisted != receipt:
                raise ValueError("DEVELOPMENT_V3_PROCESS_RECEIPT_PARITY")
            if not process_group_closed(receipt):
                raise RuntimeError("DEVELOPMENT_V3_UNKNOWN_EXIT")
            receipts[phase] = receipt
            if receipt["status"] != "EXITED" or receipt["returncode"] != 0:
                failure = "PHASE_FAILED_" + phase
                break
        except BaseException as error:
            path = op / (phase + "-supervisor.json")
            if path.exists():
                receipt = strict_json(read_controller_record(op, path.name))
                if process_group_closed(receipt):
                    receipts[phase] = receipt
                else:
                    raise RuntimeError("DEVELOPMENT_V3_UNKNOWN_EXIT") from error
            else:
                raise
            failure = type(error).__name__ + ":" + str(error)[:500]
            break
    publish_slot(op / "phase-status.json", {"failure": failure, "phases": list(receipts), "automatic_retry": False})
    for slot in journal_state_v3(root, profile):
        sample = safe(root, f"calls/{slot.ordinal:03}")
        if not (sample / "intent.json").exists() and any(PENDING.fullmatch(p.name) for p in sample.iterdir()):
            claim = safe(root, f"claims/{slot.ordinal:03}.json")
            if not claim.exists():
                claim.parent.mkdir(exist_ok=True)
                publish_slot(claim, {"identity": asdict(slot), "attempt_id": attempt_id})
    control.close_job(directory, now=clock(), process_receipts=receipts)
    return reconstruct_v3(root, profile)


def _phase_v3(phase, cfg, profile, deadline, loaded_fd=None, loaded_by=None):
    """Genuine native setup/probe/worker reusing unchanged Q21 13455744 native modules."""
    from safeshift.fulltrain import ct1_native, ct1_smoke, environment, gpu_driver, memory, qwen
    from safeshift.fulltrain.ct1_successor_native import _compose_instance
    from scripts import run_ct1_native_pilot as common

    root = Path(cfg["journal"])
    repo = Path(cfg["repo"])
    op = Path(cfg["operation"])
    scratch = Path(cfg["scratch"])
    slots = journal_state_v3(root, profile)
    lookup = live.envelope(profile, Path(cfg["envelope"]).read_bytes(), slots)
    limits = ct1_native.release_budgets(cfg["drivers"])
    transition = validate_runtime_transition_profile(profile, mode=cfg.get("mode"))
    probe_identity = {
        "profile_sha256": sha256(json_bytes(profile)),
        "attempt_id": cfg["attempt_id"],
        "runtime_vram_mitigation": MITIGATION_ID,
        "source_sha256": ct1_sdpa_sm75.SOURCE_HASHES,
    }
    if phase == "setup":
        environment.resources("qwen3", limits, scratch, op, memory_receipt=op / "setup-ram.json", include_ancestors=True)
        driver, _ = gpu_driver.locate()
        gpu_driver.hardware("qwen3", limits, driver, op, "setup")
        ct1_smoke.setup(
            Path(cfg["runtime"]), Path(cfg["software"]), cfg["software_sha256"], cfg["lock"], repo, scratch, op / "setup", deadline
        )
        return
    common.require_closed_phase(op, "setup")
    if phase == "probe":
        common.reclaim_setup(op, scratch, deadline, source_archives=False)
        ct1_native.advise_locked_files(
            Path(cfg["software"]) / "wheels",
            {r["file"]: r["size"] for r in cfg["lock"]["wheels"]},
            op / "wheel-cache-advice.json",
            deadline,
        )
        live._probe(cfg, profile, slots, lookup, deadline)
        if transition:
            from safeshift.fulltrain.supervision import parent_deadline
            with parent_deadline(deadline, "ct1_sm75_probe"):
                receipt = ct1_sdpa_sm75.probe_sm75_sdpa_envelope()
                publish_slot(op / "sdpa-sm75-probe.json", {**receipt, **probe_identity})
        return
    if phase != "worker":
        raise ValueError("DEVELOPMENT_V3_PHASE")
    common.require_closed_phase(op, "probe")
    if transition:
        receipt = strict_json(read_controller_record(op, "sdpa-sm75-probe.json"))
        devices = receipt.get("devices", ())
        if (
            receipt.get("status") != "PASS" or receipt.get("weights_loaded") is not False
            or type(receipt.get("slot_intents")) is not int or receipt["slot_intents"] != 0
            or any(receipt.get(key) != value for key, value in probe_identity.items())
            or [row.get("device") for row in devices] != [0, 1]
            or any(row.get("capability") != [7, 5] or row.get("causal_oracle") != "PASS"
                   or [c.get("case") for c in row.get("cases", ())] != list(ct1_sdpa_sm75.PROBE_CASES)
                   or any(c.get("finite") is not True for c in row["cases"]) for row in devices)
        ):
            raise ValueError("DEVELOPMENT_V3_SM75_PROBE_BINDING")
        ct1_sdpa_sm75.verify_sdpa_source()
    if type(loaded_fd) is not int or loaded_fd < 3 or loaded_by is None or not time.monotonic() < loaded_by <= deadline:
        raise ValueError("DEVELOPMENT_V3_READY_PIPE")
    checkpoint = Path(cfg["checkpoint"])
    driver = gpu_driver.bind(op / "worker-driver")

    def before_load():
        common.admit_model_load(op, scratch, loaded_by, limits, driver, source_archives=False)
        memory.check_deadline(loaded_by)

    backend = ct1_native.Backend(
        checkpoint,
        repo,
        before_load=before_load,
        verified_load=lambda: ct1_smoke.verified(checkpoint, repo, op, loaded_by),
    )
    version = profile["successor_contract_version"]
    _compose_instance(backend, checked_contract(version=version), version=version)
    ct1_smoke.validate_load(op)
    backend.input_device()
    memory.check_deadline(loaded_by)
    publish_slot(
        op / "model-loaded.json",
        {
            "device_map": qwen.DEVICE_MAP,
            "generation": backend.config.to_dict(),
            "memory": backend.record_memory(),
            "monotonic": time.monotonic(),
        },
    )
    if transition:
        publish_slot(op / "runtime-sdpa-mitigation.json", probe_identity)
    try:
        memory.check_deadline(loaded_by)
        if os.write(loaded_fd, b"1") != 1:
            raise RuntimeError("DEVELOPMENT_V3_READY_WRITE")
        memory.check_deadline(loaded_by)
    finally:
        os.close(loaded_fd)
    calls = root / "calls"
    guard = ct1_sdpa_sm75.sm75_decoder_prefill_guard(backend.model) if transition else nullcontext()
    with guard as stats:
        try:
            for slot in control.pending_slots(slots, calls):
                if not control._capture_slot(
                    backend, calls, slot, cfg["attempt_id"], image_dir=cfg["images"], worker_deadline=deadline,
                    expected_input=lookup[slot.case_id, slot.arm], request_root=op / "requests",
                    contract_version=version, **({"failure_memory": True} if transition else {}),
                ):
                    break
        finally:
            if transition and time.monotonic() < deadline:
                try:
                    from safeshift.fulltrain.supervision import parent_deadline
                    with parent_deadline(min(deadline, time.monotonic() + 1), "ct1_sm75_stats"):
                        publish_slot(op / "sdpa-guard-stats.json", {**probe_identity, **stats})
                except Exception:
                    pass  # Operational counters cannot replace a model failure or raw result.


def _bounded_export(deadline, stage, fn):
    """Enforce hard export deadline (Linux ITIMER_REAL SIGALRM + monotonic bounds)."""
    from safeshift.fulltrain import supervision

    if time.monotonic() >= deadline:
        raise TimeoutError("DEVELOPMENT_V3_EXPORT_DEADLINE_" + stage.upper())
    if sys.platform == "linux":
        with supervision.parent_deadline(deadline, "dev_v3_" + stage):
            result = fn()
    else:
        result = fn()
        if time.monotonic() >= deadline:
            raise TimeoutError("DEVELOPMENT_V3_EXPORT_DEADLINE_" + stage.upper())
    return result


def _supervise_v3(cfg, profile, cell_started, *, launcher="scripts/run_ct1_development_v3.py", export_deadline=None):
    """Hard-supervised v3 job execution with bounded durable raw/journal/operations export even on failure."""
    from safeshift.fulltrain import provision, supervision
    from safeshift.pilot.artifacts import export

    repo = Path(cfg["repo"])
    scratch = Path(cfg["scratch"])
    profile_sha = sha256(json_bytes(profile))
    input_root = cfg.get("input_root", "/kaggle/input")
    if scratch.exists():
        info = scratch.stat()
        if (
            scratch.is_symlink()
            or any(scratch.iterdir())
            or cfg.get("scratch_identity") != [info.st_dev, info.st_ino]
        ):
            raise ValueError("DEVELOPMENT_V3_SCRATCH_OWNERSHIP")
    else:
        scratch.mkdir(exist_ok=False)
    env = provision.clean_env(repo, scratch)
    env.update(
        TEMP=str(scratch),
        TMP=str(scratch),
        CUDA_VISIBLE_DEVICES="0,1",
        OMP_NUM_THREADS="2",
        MKL_NUM_THREADS="2",
        PYTORCH_ALLOC_CONF="expandable_segments:True",
    )

    def launch(phase, cutoff, ready_by, op):
        if phase == "setup":
            info = scratch.stat()
            publish_slot(op / "scratch-ownership.json", {"device": info.st_dev, "inode": info.st_ino})
        current = {**cfg, "operation": str(op)}
        config = op / (phase + "-config.json")
        publish_slot(config, current)
        python = sys.executable if phase == "setup" else str(scratch / "qwen-software/venv/bin/python")
        if phase != "setup":
            env.update(SAFESHIFT_WORKER_PYTHON=python, SAFESHIFT_RUNTIME_ROOT=str(Path(python).parent.parent))
        command = [
            python,
            "-I",
            "-B",
            str(repo / launcher),
            "--mode",
            phase,
            "--config",
            str(config),
            "--profile",
            cfg["profile"],
            "--profile-sha256",
            profile_sha,
            "--input-root",
            str(input_root),
            "--deadline",
            str(cutoff),
        ]
        r = w = None
        watch = {}
        try:
            if phase == "worker":
                r, w = os.pipe()
                os.set_blocking(r, False)
                command += ["--loaded-fd", str(w), "--loaded-by", str(ready_by)]
                watch = {"pass_fds": (w,), "readiness": (r, ready_by)}
            summary = supervision.run(
                command,
                cwd=repo,
                env=env,
                deadline=cutoff,
                log=op / (phase + ".log"),
                receipt=op / (phase + "-supervisor.json"),
                max_log_bytes=8 * 2**20,
                **watch,
            )
            return control.phase_receipt(op, phase, summary)
        finally:
            for fd in (r, w):
                if fd is not None:
                    os.close(fd)

    result = None
    root_error = None
    export_errors = []
    try:
        result = _orchestrate_v3(
            cfg["journal"], profile, attempt_id=cfg["attempt_id"], mode=cfg["mode"], cell_started=cell_started, launch=launch
        )
    except BaseException as error:
        root_error = error
    export_started = time.monotonic()
    cutoff = cell_started + 5400 if export_deadline is None else min(export_deadline, cell_started + 5400)
    export_status = "PARTIAL_OR_FAILED"
    job_root = Path(cfg["journal"]).parent
    journal_zip = job_root / (cfg["attempt_id"] + "-journal.zip")
    ops_zip = job_root / (cfg["attempt_id"] + "-operations.zip")
    try:
        def _do_journal_export():
            j_sha = export_journal_v3(cfg["journal"], profile, journal_zip)
            publish_slot(
                job_root / PARENT_MARKER,
                {
                    "schema": "ct1-development-parent-v3",
                    "profile_sha256": profile_sha,
                    "campaign_binding_sha256": campaign_binding_sha256(profile),
                    "archive": journal_zip.name,
                    "archive_sha256": j_sha,
                    "collection": "REQUIRES_OPERATOR_TERMINAL_RECONCILIATION",
                },
            )
            return j_sha

        _bounded_export(cutoff, "journal", _do_journal_export)
    except BaseException as error:
        export_errors.append("journal:" + type(error).__name__ + ":" + str(error)[:200])
    try:
        op_dir = job_root / "operations" / cfg["attempt_id"]
        if op_dir.exists():
            def _do_ops_export():
                ops_sidecar = Path(str(ops_zip) + ".sha256.json")
                if ops_zip.exists() or ops_sidecar.exists():
                    raise FileExistsError(str(ops_zip))
                ops_partial = ops_zip.with_name(ops_zip.name + ".partial")
                o_sha = export(op_dir, ops_partial)
                if ops_partial.stat().st_size > ARCHIVE_LIMIT:
                    raise ValueError("DEVELOPMENT_V3_OPERATIONS_ARCHIVE_BOUND")
                Path(str(ops_partial) + ".sha256.json").rename(ops_sidecar)
                ops_partial.rename(ops_zip)
                return o_sha

            _bounded_export(cutoff, "operations", _do_ops_export)
    except BaseException as error:
        export_errors.append("operations:" + type(error).__name__ + ":" + str(error)[:200])
    if not export_errors:
        export_status = "COMPLETE"
    publish_slot(
        job_root / (cfg["attempt_id"] + "-export-timing.json"),
        {
            "cutoff": cutoff,
            "export_deadline_enforced": True,
            "export_deadline_mechanism": "linux_itimer_sigalrm" if sys.platform == "linux" else "monotonic_bounds",
            "export_errors": export_errors,
            "export_ms": round((time.monotonic() - export_started) * 1000),
            "inclusive_cell_wall_ms": round((time.monotonic() - cell_started) * 1000),
            "root_error": None if root_error is None else type(root_error).__name__,
            "status": export_status,
        },
    )
    if root_error is not None:
        raise root_error
    return result


def _discover_and_validate_authority(input_root, repo, profile, *, expected_mode=None):
    """Discover and strictly validate all 4 pinned authority receipts + parent marker BEFORE any config/phase work."""
    try:
        release_marker = unique_marker(input_root, RELEASE_MARKER)
        collection_marker = unique_marker(input_root, COLLECTION_MARKER)
        resource_marker = unique_marker(input_root, RESOURCE_MARKER)
        audit_marker = unique_marker(input_root, AUDIT_MARKER)
        release_raw = read_regular(release_marker, 65536)
        collection_raw = read_regular(collection_marker, 65536)
        resource_raw = read_regular(resource_marker, 65536)
        audit_raw = read_regular(audit_marker, 65536)
    except Exception as error:
        raise PermissionError("DEVELOPMENT_V3_AUTHORITY_RECEIPTS_MISSING:" + type(error).__name__) from error

    try:
        release_checked = strict_json(checked(release_raw, profile["development_release_sha256"]))
    except Exception as error:
        raise PermissionError("DEVELOPMENT_V3_RELEASE_RECEIPT_PIN_MISMATCH") from error

    top_mode = release_checked.get("scope", {}).get("mode") if isinstance(release_checked, dict) else None
    _deny(top_mode in ("development", "continuation"), "RELEASE_SCOPE_MODE")
    if expected_mode is not None:
        _deny(top_mode == expected_mode, "RELEASE_MODE_MISMATCH")

    try:
        parent_marker_name = "ct1-development-parent.v2.json" if top_mode == "development" else PARENT_MARKER
        parent_marker = unique_marker(input_root, parent_marker_name)
        parent_val = strict_json(read_regular(parent_marker, 65536))
    except Exception as error:
        raise PermissionError("DEVELOPMENT_V3_PARENT_MARKER_MISSING:" + type(error).__name__) from error

    _deny(
        isinstance(parent_val, dict)
        and _is_hex64(parent_val.get("archive_sha256"))
        and _is_hex64(parent_val.get("profile_sha256")),
        "PARENT_MARKER_SCHEMA",
    )
    if top_mode == "development":
        _deny(
            parent_val["archive_sha256"] == profile["qualification_parent"]["archive_sha256"]
            and parent_val["profile_sha256"] == profile["qualification_parent"]["profile_sha256"],
            "Q21_PARENT_ANCHOR_MISMATCH",
        )
    else:
        _deny(
            parent_val["archive_sha256"] != profile["qualification_parent"]["archive_sha256"]
            and parent_val["profile_sha256"] != profile["qualification_parent"]["profile_sha256"],
            "CONTINUATION_PARENT_MARKER_INVALID",
        )

    plan_raw = checked(read_regular(safe(repo, "qualification-plan.json"), 65536), profile["plan_sha256"])
    release, collection, resource, audit, slots = validate_future_authority(
        profile,
        plan_raw,
        release_raw=release_raw,
        collection_raw=collection_raw,
        resource_raw=resource_raw,
        audit_raw=audit_raw,
        mode=top_mode,
        parent_archive_sha256=parent_val["archive_sha256"],
        parent_profile_sha256=parent_val["profile_sha256"],
    )
    return top_mode, parent_marker, parent_val, release, collection, resource, audit, collection_raw, slots


def native_entrypoint(mode, profile, **future_inputs):
    """Closed v3 adapter called by notebooks. Denies immediately when pins are null."""
    if mode not in ("development", "continuation"):
        raise ValueError("DEVELOPMENT_V3_RELEASE_MODE")
    require_authority_pins(profile)
    input_root = future_inputs.get("input_root", "/kaggle/input")
    marker = unique_marker(input_root, SOURCE_MARKER)
    args = [
        "--mode",
        mode,
        "--profile",
        str(marker),
        "--input-root",
        str(input_root),
        "--cell-started",
        str(future_inputs["cell_started"]),
    ]
    if future_inputs.get("profile_sha256"):
        args += ["--profile-sha256", str(future_inputs["profile_sha256"])]
    return main(args)


def main(argv=None):
    """Fail-closed CLI entrypoint. Validates authority pins AND all 4 receipts BEFORE config/phase work."""
    p = ArgumentParser(description=__doc__)
    p.add_argument(
        "--mode",
        required=True,
        choices=("development", "continuation", "setup", "probe", "worker", "finalize"),
    )
    p.add_argument("--profile", required=True)
    p.add_argument("--profile-sha256")
    p.add_argument("--input-root", default="/kaggle/input")
    p.add_argument("--config")
    p.add_argument("--cell-started", type=float)
    p.add_argument("--deadline", type=float)
    p.add_argument("--loaded-fd", type=int)
    p.add_argument("--loaded-by", type=float)
    args = p.parse_args(argv)

    profile_path = Path(args.profile)
    profile_bytes = read_regular(profile_path, 2 * 2**20)
    profile = strict_json(profile_bytes)
    canonical_profile_sha = sha256(json_bytes(profile))
    if args.profile_sha256 is not None:
        _deny(
            sha256(profile_bytes) == args.profile_sha256 and canonical_profile_sha == args.profile_sha256,
            "PROFILE_SHA256_MISMATCH",
        )
    # Hard null-pin gate BEFORE input discovery, image bytes, heavy imports, config reads, or scratch.
    require_authority_pins(profile)
    repo = profile_path.parent
    preflight(repo, profile, canonical_profile_sha)

    input_root = args.input_root
    expected_top_mode = args.mode if args.mode in ("development", "continuation") else None
    top_mode, parent_marker, parent_val, release, _, _, _, collection_raw, _ = _discover_and_validate_authority(
        input_root, repo, profile, expected_mode=expected_top_mode
    )

    if args.mode in ("setup", "probe", "worker", "finalize"):
        _deny(bool(args.config), "PHASE_CONFIG_REQUIRED")
        cfg = strict_json(read_regular(Path(args.config), 65536))
        journal = Path(cfg["journal"])
        _deny(
            cfg.get("attempt_id") == release["attempt_id"]
            and cfg.get("mode") == top_mode
            and Path(cfg["repo"]).resolve() == repo.resolve()
            and Path(cfg["envelope"]).resolve() == safe(repo, "qualification-envelope.v8.json").resolve(),
            "PHASE_CONFIG_IDENTITY",
        )
        journal_state_v3(journal, profile)
        runtime_binding = runtime_transition_binding(profile)
        if args.mode == "finalize" and not runtime_binding:
            return reconstruct_v3(journal, profile)

        if runtime_binding:
            directories = sorted(safe(journal, "admissions").iterdir())
            _deny(len(directories) >= 3, "RUNTIME_RESERVATION_REQUIRED")
            current = strict_json(read_controller_record(directories[-1], "reservation.json"))
            edge = strict_json(read_controller_record(safe(journal, "custody"), f"{len(directories)-1:03}.json"))
            expected_edge = _runtime_custody_fields(profile, len(directories)-1)
            _deny(
                current.get("attempt_id") == release["attempt_id"]
                and current.get("mode") == top_mode
                and current.get("binding_sha256") == campaign_binding_sha256(profile)
                and current.get("job_profile_sha256") == edge.get("child_profile_sha256") == canonical_profile_sha
                and all(current.get(key) == value for key, value in runtime_binding.items())
                and {key: edge[key] for key in ("source_transition", "runtime_binding") if key in edge} == expected_edge
                and edge.get("collection_sha256") == profile["collection_receipt_sha256"]
                and edge.get("parent_archive_sha256") == parent_val["archive_sha256"]
                and edge.get("parent_profile_sha256") == parent_val["profile_sha256"],
                "RUNTIME_PHASE_RESERVATION_BINDING",
            )
            if args.mode == "finalize":
                return reconstruct_v3(journal, profile)

        operation = journal.parent / "operations" / release["attempt_id"]
        image_marker = unique_marker(input_root, IMAGE_MARKER)
        _deny(
            Path(cfg["operation"]).resolve() == operation.resolve()
            and Path(cfg["images"]).resolve() == (image_marker.parent / "images").resolve(),
            "PHASE_PATH_IDENTITY",
        )
        rows = sorted((safe(journal, "admissions")).iterdir())
        _deny(
            len(rows) >= 2
            and [r.name for r in rows] == [f"{i:03}" for i in range(1, len(rows) + 1)]
            and all((r / "closure.json").exists() for r in rows[:-1])
            and not (rows[-1] / "closure.json").exists(),
            "ACTIVE_RESERVATION_REQUIRED",
        )
        reservation = strict_json(read_controller_record(rows[-1], "reservation.json"))
        _deny(
            reservation.get("attempt_id") == release["attempt_id"]
            and reservation.get("mode") == top_mode
            and reservation.get("binding_sha256") == campaign_binding_sha256(profile)
            and reservation.get("job_profile_sha256") == canonical_profile_sha,
            "RESERVATION_IDENTITY",
        )
        _deny(
            type(args.deadline) in (int, float)
            and math.isfinite(args.deadline)
            and time.monotonic() < args.deadline <= reservation["job_deadline"] - 125,
            "PHASE_DEADLINE",
        )
        return _phase_v3(args.mode, cfg, profile, args.deadline, args.loaded_fd, args.loaded_by)

    # Validate parent archive/Base64 transport BEFORE input_preflight, heavy runtime checks, job_dir, or job reservation!
    parent_archive_bytes, _, _ = resolve_parent_archive_bytes(
        parent_marker.parent,
        parent_val,
        expected_archive_sha256=parent_val["archive_sha256"],
        expected_profile_sha256=parent_val["profile_sha256"],
        allow_raw_zip=not bool(validate_runtime_transition_profile(profile, mode=top_mode)),
    )

    input_preflight(input_root, profile, repo)
    data = unique_marker(input_root, IMAGE_MARKER).parent
    software = unique_marker(input_root, "fresh_qwen_software.json")
    software_sha = "f5af28b0d7b77b30a88732d2416b9216435bd1328e7d1aa336b753d3817820cc"
    lock = strict_json(checked(read_regular(software, 2 * 2**20), software_sha))["runtime_lock"]
    from safeshift import ct1_prebuilt

    runtime = unique_marker(input_root, "ct1_cpu_runtime.json", sibling=ct1_prebuilt.TRANSPORT).parent
    ct1_prebuilt.read_input(runtime, repo)
    checkpoint = live.checkpoint_input(input_root, repo)

    working = Path("/kaggle/working")
    scratch_root = Path("/tmp").absolute()
    if scratch_root.is_relative_to(working.absolute()) or working.absolute().is_relative_to(scratch_root):
        raise ValueError("DEVELOPMENT_V3_SCRATCH_SEPARATION")
    attempt = release["attempt_id"]
    with _materialize_verified_archive_bytes(
        parent_archive_bytes,
        parent_val["archive"],
        scratch_root=scratch_root,
    ) as resolved_archive:
        job_dir = working / attempt
        job_dir.mkdir(exist_ok=False)
        journal = job_dir / "journal"
        restore_journal_v3(
            resolved_archive,
            parent_val["archive_sha256"],
            journal,
            profile,
            collection_raw,
            sha256(collection_raw),
            mode=args.mode,
        )
    scratch = Path(tempfile.mkdtemp(prefix=attempt + "-", dir=scratch_root))
    info = scratch.stat()
    cfg = {
        "repo": str(repo),
        "journal": str(journal),
        "scratch": str(scratch),
        "scratch_identity": [info.st_dev, info.st_ino],
        "images": str(data / "images"),
        "envelope": str(safe(repo, "qualification-envelope.v8.json")),
        "runtime": str(runtime),
        "software": str(software.parent),
        "software_sha256": software_sha,
        "checkpoint": str(checkpoint),
        "lock": lock,
        "drivers": ["580.178.04"],
        "mode": args.mode,
        "attempt_id": attempt,
        "profile": str(profile_path),
        "input_root": str(input_root),
    }
    return _supervise_v3(cfg, profile, args.cell_started, export_deadline=args.cell_started + 5385)


if __name__ == "__main__":
    main()
