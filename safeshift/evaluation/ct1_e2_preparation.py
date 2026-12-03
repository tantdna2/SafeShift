"""Read-only profile admission for the CT1 E2 preparation notebook."""

from safeshift.ct1_pilot import read_regular
from safeshift.data.saved_reports import checked, confined, json_bytes, sha256
from safeshift.evaluation.ct1_e2 import OID
from safeshift.evaluation.ct1_e2_contract import (
    ARMS, COVERAGE, DEVELOPMENT_N, DIRECT, FACTS_PROMPT, FREEZE, PILOT48_NATIVE, load_contract,
)
from safeshift.evaluation.ct1_facts import REGISTRY_PATH
from safeshift.evaluation.full_train_benchmark import is_sha256
from safeshift.fulltrain.qwen_semantics import fields

PROFILE = "safeshift-ct1-e2-cpu-preparation-v1"
STATUS = "PREPARED_NOT_RUN"
# Include package initializers and dependencies of preparation, replay and scoring.
CPU_IMPORT_FILES = (
    "safeshift/__init__.py", "safeshift/ct1_pilot.py",
    "safeshift/data/__init__.py", "safeshift/data/saved_reports.py",
    "safeshift/data/schema.py", "safeshift/data/validation.py",
    "safeshift/evaluation/__init__.py", "safeshift/evaluation/ct1_contract.py",
    "safeshift/evaluation/ct1_e2.py", "safeshift/evaluation/ct1_e2_contract.py",
    "safeshift/evaluation/ct1_e2_preparation.py", "safeshift/evaluation/ct1_e2_scoring.py",
    "safeshift/evaluation/ct1_facts.py", "safeshift/evaluation/ct1_pilot.py",
    "safeshift/evaluation/full_train_benchmark.py", "safeshift/evaluation/qwen_composite.py",
    "safeshift/evaluation/sensitivity.py", "safeshift/fulltrain/__init__.py",
    "safeshift/fulltrain/qwen_semantics.py",
)
SOURCE_FILES = tuple(sorted((*CPU_IMPORT_FILES, DIRECT.as_posix(), FACTS_PROMPT.as_posix(),
    FREEZE.as_posix(), REGISTRY_PATH, "configs/pilot/classification_c1.txt",
    "docs/research/DECISIONS.md", "docs/research/THESIS_CT1_E2_SPEC.md", PILOT48_NATIVE,
    "scripts/build_ct1_e2_notebook.py", "scripts/build_ct1_evidence_notebooks.py")))
CONTRACT_FIELDS = ("model_id", "revision", "classification_parser", "prompt_sha256",
                   "facts_schema_sha256", "policy_sha256", "generation", "limits", "coverage")


def _profile(profile, expected_sha256):
    checked(json_bytes(profile), expected_sha256)
    fields(profile, {"schema", "status", "source_commit", "source_sha256", "contract"})
    if (profile["schema"] != PROFILE or profile["status"] != STATUS
            or type(profile["source_commit"]) is not str or not OID.fullmatch(profile["source_commit"])):
        raise ValueError("CT1_E2_PREPARATION_PROFILE")
    fields(profile["source_sha256"], set(SOURCE_FILES))
    fields(profile["contract"], set(CONTRACT_FIELDS))
    if not all(is_sha256(sha) for sha in profile["source_sha256"].values()):
        raise ValueError("CT1_E2_PREPARATION_SOURCE_HASH")
    if profile["contract"]["coverage"] != COVERAGE:
        raise ValueError("CT1_E2_PREPARATION_COVERAGE")
    return profile["contract"]


def preflight(repo, profile, expected_sha256):
    """Verify the reviewed files before reading the technical preparation contract."""
    contract = _profile(profile, expected_sha256)
    for path, seal in profile["source_sha256"].items():
        checked(read_regular(confined(repo, path), 2 * 1024 * 1024), seal)
    effective = load_contract(repo)
    if json_bytes(contract) != json_bytes({name: effective[name] for name in CONTRACT_FIELDS}):
        raise ValueError("CT1_E2_PREPARATION_CONTRACT_MISMATCH")
    return {"status": STATUS, "coverage": COVERAGE, "source_commit": profile["source_commit"],
            "profile_sha256": sha256(json_bytes(profile)), "contract": contract,
            "native": "NOT_RUN_UNVERIFIED", "release": "NOT_GRANTED"}


def native_entrypoint(profile, expected_sha256, request=None, *, grant=None):
    """Closed v1 admission seam. A new audited executable release must replace it."""
    contract = _profile(profile, expected_sha256)
    if request is None:
        raise ValueError("CT1_E2_INPUT_MANIFEST_REQUIRED")
    fields(request, {"source_commit", "profile_sha256", "input_manifest_sha256", "series_id",
                     "attempt_id", "image_count", "planned_slots", "jobs_used", "job_ms"})
    if request["source_commit"] != profile["source_commit"] or request["profile_sha256"] != expected_sha256:
        raise ValueError("CT1_E2_REQUEST_SOURCE_MISMATCH")
    if (not is_sha256(request["input_manifest_sha256"])
            or any(type(request[k]) is not str or not request[k].strip() for k in ("series_id", "attempt_id"))):
        raise ValueError("CT1_E2_INPUT_MANIFEST_REQUIRED")
    limits = contract["limits"]
    if (any(type(request[k]) is not int for k in ("image_count", "planned_slots", "jobs_used", "job_ms"))
            or request["image_count"] != DEVELOPMENT_N
            or request["planned_slots"] != DEVELOPMENT_N * len(ARMS)
            or not 0 <= request["jobs_used"] < limits["jobs"]
            or not 0 < request["job_ms"] <= limits["job_ms"]):
        raise ValueError("CT1_E2_ATTEMPT_CAP")
    if grant is None:
        raise ValueError("CT1_E2_EXACT_GRANT_REQUIRED")
    # No verifier or release route exists for this prepared profile. An arbitrary
    # grant, a Pilot48 grant, or a request claiming authority cannot fall through.
    raise ValueError("CT1_E2_NO_RELEASED_NATIVE_ROUTE")
