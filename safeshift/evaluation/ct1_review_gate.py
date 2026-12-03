"""Validate local AI-review seals before a caller opens scientific GT.

These checks attest file custody and declared chronology, not OS isolation,
provider-internal identity, human expertise or an external timestamp witness.
"""
from datetime import datetime, timezone
from safeshift.data.saved_reports import json_bytes,sha256,strict_json
from .ct1_contract import LEVELS
from .ct1_pilot import _review_index

ROLES = ("codex_images", "hydrogen_images", "codex_claims", "hydrogen_claims",
         "codex_notes", "hydrogen_notes", "adjudication", "adjudication_notes")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def _utc(value):
    require(type(value) is str, "review time must be text")
    if value.endswith(" UTC"):
        t = datetime.strptime(value, "%Y-%m-%d %H:%M:%S UTC").replace(tzinfo=timezone.utc)
    else:
        t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(t.tzinfo is not None and t.utcoffset().total_seconds() == 0, "review time must be UTC")
    return t


def verify_gate(gate, artifacts, plan, packet, tokens, *, plan_sha256, runs_sha256):
    require(gate["schema"] == "ct1-ai-review-pre-gt-v1"
            and gate["phase"] == "BOTH_AI_FORMS_AND_ADJUDICATION_LOCKED"
            and gate["reviewer_kind"] == "AI_NOT_HUMAN_EXPERT", "pre-GT review gate is not locked")
    require(gate["plan_sha256"] == plan_sha256 and gate["runs_sha256"] == runs_sha256
            and gate["packet_sha256"] == sha256(json_bytes(packet)), "review input seal mismatch")
    require(set(gate["artifacts"]) == set(artifacts) == set(ROLES), "all independent review/adjudication artifacts required")
    decoded = {}
    for role, raw in artifacts.items():
        require(len(raw) <= 16 * 2**20 and sha256(raw) == gate["artifacts"][role]["sha256"],
                "review artifact changed: " + role)
        decoded[role] = strict_json(raw)
    moments = gate["chronology"]
    image_times = [_utc(moments[r + "_image_lock_utc"]) for r in ("codex", "hydrogen")]
    release = _utc(moments["claims_release_utc"])
    claim_times = [_utc(moments[r + "_claims_lock_utc"]) for r in ("codex", "hydrogen")]
    adjudicated = _utc(moments["adjudication_lock_utc"])
    require(max(image_times) <= release <= min(claim_times) <= max(claim_times) <= adjudicated,
            "claims/GT blinding chronology is invalid")
    images = {r["case_id"]: r["image_sha256"] for r in plan["cases"]}
    packet_ids = {r["review_id"] for r in packet["cases"]}
    independent = {}
    for reviewer in ("codex", "hydrogen"):
        form = decoded[reviewer + "_images"]
        require(form["phase"] == "IMAGE_ONLY_BEFORE_MODEL_CLAIMS"
                and form["reviewer_kind"] == "AI_NOT_HUMAN_EXPERT", "wrong image-only form phase")
        rows = form["cases"]
        require(len(rows) == len(images) and {r["case_id"] for r in rows} == set(images),
                "independent image review must cover every planned image")
        for row in rows:
            require(row["image_sha256"] == images[row["case_id"]] and row["viewed_original"] is True
                    and type(row["view_tool"]) is str and row["view_tool"].strip()
                    and row["visual_level"] in (*LEVELS, None)
                    and type(row["rationale"]) is str and row["rationale"].strip(), "invalid image-only observation")
            require(_utc(row["viewed_utc"]) <= image_times[("codex", "hydrogen").index(reviewer)],
                    "image observation after image lock")
        independent[reviewer] = {r["case_id"]: r["visual_level"] for r in rows}
        claims = decoded[reviewer + "_claims"]
        indexed = _review_index(claims, packet, tokens)
        require(len(indexed) == len(packet_ids), "incomplete locked claim review")
        require(all(row["visual_level"] == independent[reviewer][case]
                    for (case, arm), row in indexed.items()), "independent visual level changed after claims")
        notes = decoded[reviewer + "_notes"]
        require(notes["packet_sha256"] == gate["packet_sha256"] and len(notes["cases"]) == len(packet_ids)
                and {r["review_id"] for r in notes["cases"]} == packet_ids,
                "missing claim rationales or omission notes")
        require(all(type(r.get("rationale")) is str and r["rationale"].strip() for r in notes["cases"]),
                "independent claim rationale required")
    final = _review_index(decoded["adjudication"], packet, tokens)
    require(len(final) == len(packet_ids), "incomplete adjudication")
    notes = decoded["adjudication_notes"]
    require(notes["packet_sha256"] == gate["packet_sha256"] and len(notes["cases"]) == len(packet_ids)
            and {r["review_id"] for r in notes["cases"]} == packet_ids,
            "adjudication journal missing planned cases")
    require(all(type(r.get("rationale")) is str and r["rationale"].strip() for r in notes["cases"]),
            "adjudication rationale required")
    return {"status": "LOCAL_AI_REVIEW_CUSTODY_AND_CHRONOLOGY_VERIFIED",
            "reviewed_image_count_per_AI": len(images), "reviewed_packet_count_per_AI": len(packet_ids),
            "adjudicated_packet_count": len(final), "GT_opened_by_gate": False,
            "human_expert_review": False, "OS_enforced_blinding": False,
            "external_timestamp_witness": False, "adjudication_lock_utc": moments["adjudication_lock_utc"]}
