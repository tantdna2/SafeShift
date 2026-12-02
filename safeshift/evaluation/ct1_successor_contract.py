"""Pinned successor scientific inputs; no model, private file or network access."""

from dataclasses import dataclass
from pathlib import Path

from safeshift.ct1_pilot import read_regular
from safeshift.data.saved_reports import checked, sha256
from safeshift.evaluation.ct1_e2_contract import ARMS, DEVELOPMENT_N, MAX_JOBS, MAX_JOB_MS, _pilot48_generation
from safeshift.evaluation.ct1_pilot import MODEL_ID, REVISION
from safeshift.fulltrain.qwen_semantics import strict_json, PARSER_VERSION

ROOT = Path(__file__).resolve().parents[2]
FACTS_PARSER = "ct1-successor-facts-v2.1"
SPEC_FILES = {
    "docs/research/THESIS_CT1_E2_SUCCESSOR_SPEC.v2.md": "c6a91c250901649d65a186a5400b6762437a1f318b953b0a8c701970d6dbf2cc",
    "configs/ct1_e2/successor_rules.v2.json": "c098a21d2544bf437bfd6d137893a7e576770756bf1b01db091774634e6dbb98",
    "configs/ct1_e2/successor_facts.schema.v2.json": "721abd5e8217d424ae5b75aa528ab50d7cd2eb3b95b62914fb26d87314abe51d",
    "configs/ct1_e2/successor_rubric_fixtures.v2.json": "412748ec4036924e9d18e168b7b893308978e043c7b85d95610be4b60b205b0a",
    "configs/ct1_e2/successor_spec_freeze.v2.json": "be8f4f67b2c7c49cf295ecb1634031d00c6c8dc300742d9e27891161d8ea5363",
}
IMPLEMENTATION_FREEZE = "configs/ct1_e2/successor_implementation_freeze.v1.json"
# Generated from the separate prompt/science freeze, never a self-hash of source.
IMPLEMENTATION_SHA = '1d9afc159f2849e81738c50c342fb53a41539bc2d6f46a1359abe7b4c5756d64'


@dataclass(frozen=True)
class Contract:
    registry: bytes
    schema: bytes
    prompts: tuple[tuple[str, bytes], ...]
    implementation_sha256: str

    def runtime(self):
        prompts = dict(self.prompts)
        return {"model_id": MODEL_ID, "revision": REVISION, "classification_parser": PARSER_VERSION,
                "prompt_sha256": {a: sha256(p) for a, p in prompts.items()},
                "policy_sha256": sha256(self.registry), "facts_schema_sha256": sha256(self.schema),
                "generation": _pilot48_generation(ROOT)}


def _read(path, digest, limit=2**20):
    # All callers use compiled, relative names. read_regular rejects aliases.
    return checked(read_regular(ROOT / path, limit), digest)


def load_successor_contract():
    """No root/policy/domain override; local ignored provenance is never opened."""
    for path, digest in SPEC_FILES.items():
        _read(path, digest)
    freeze = strict_json(_read(IMPLEMENTATION_FREEZE, IMPLEMENTATION_SHA))
    if freeze["status"] != "PREPARED_NOT_RUN" or freeze["release"] != "NOT_GRANTED":
        raise ValueError("SUCCESSOR_RELEASE_CONTRACT")
    for path, digest in freeze["files"].items():
        if path.startswith("data/") or ".." in Path(path).parts or Path(path).is_absolute():
            raise ValueError("SUCCESSOR_RUNTIME_PATH")
        _read(path, digest)
    prompts = tuple((a, _read(p["path"], p["sha256"])) for a, p in freeze["prompts"].items())
    if tuple(a for a, _ in prompts) != ARMS:
        raise ValueError("SUCCESSOR_ARMS")
    return Contract(_read("configs/ct1_e2/successor_rules.v2.json", SPEC_FILES["configs/ct1_e2/successor_rules.v2.json"]),
                    _read("configs/ct1_e2/successor_facts.schema.v2.json", SPEC_FILES["configs/ct1_e2/successor_facts.schema.v2.json"]),
                    prompts, IMPLEMENTATION_SHA)


def checked_contract(contract=None):
    pinned = load_successor_contract()
    if contract is not None and (type(contract) is not Contract or contract != pinned):
        raise ValueError("SUCCESSOR_PINNED_CONTRACT_REQUIRED")
    return pinned
