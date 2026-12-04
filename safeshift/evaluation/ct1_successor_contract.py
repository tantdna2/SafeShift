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
WIRE_V3_PARSER = "ct1-successor-facts-v3-wire"
WIRE_V4_PARSER = "ct1-successor-facts-v4-wire"
WIRE_V5_PARSER = "ct1-successor-facts-v5-wire"
SPEC_FILES = {
    "docs/research/THESIS_CT1_E2_SUCCESSOR_SPEC.v2.md": "c6a91c250901649d65a186a5400b6762437a1f318b953b0a8c701970d6dbf2cc",
    "configs/ct1_e2/successor_rules.v2.json": "c098a21d2544bf437bfd6d137893a7e576770756bf1b01db091774634e6dbb98",
    "configs/ct1_e2/successor_facts.schema.v2.json": "721abd5e8217d424ae5b75aa528ab50d7cd2eb3b95b62914fb26d87314abe51d",
    "configs/ct1_e2/successor_rubric_fixtures.v2.json": "412748ec4036924e9d18e168b7b893308978e043c7b85d95610be4b60b205b0a",
    "configs/ct1_e2/successor_spec_freeze.v2.json": "be8f4f67b2c7c49cf295ecb1634031d00c6c8dc300742d9e27891161d8ea5363",
}
IMPLEMENTATION_FREEZE = "configs/ct1_e2/successor_implementation_freeze.v1.json"
# Generated from the separate prompt/science freeze, never a self-hash of source.
IMPLEMENTATION_SHA = 'c76d980defe77f7fd3fbdfec69db242dbebe6dd628c575ed9adf72bca3841523'


@dataclass(frozen=True)
class Contract:
    registry: bytes
    schema: bytes
    prompts: tuple[tuple[str, bytes], ...]
    implementation_sha256: str
    version: int = 1
    facts_parser: str = FACTS_PARSER
    wire_schema: bytes | None = None

    def runtime(self):
        prompts = dict(self.prompts)
        base = {"model_id": MODEL_ID, "revision": REVISION, "classification_parser": PARSER_VERSION,
                "prompt_sha256": {a: sha256(p) for a, p in prompts.items()},
                "policy_sha256": sha256(self.registry), "facts_schema_sha256": sha256(self.schema),
                "generation": _pilot48_generation(ROOT)}
        if self.version in (3, 4, 5):
            base["facts_parser"] = self.facts_parser
            base["facts_wire_schema_sha256"] = sha256(self.wire_schema)
        return base


def _read(path, digest, limit=2**20):
    # All callers use compiled, relative names. read_regular rejects aliases.
    return checked(read_regular(ROOT / path, limit), digest)


def load_successor_contract(*, version=1):
    """No root/policy/domain override; local ignored provenance is never opened."""
    for path, digest in SPEC_FILES.items():
        _read(path, digest)
    if version not in (1, 2, 3, 4, 5) or type(version) is not int:
        raise ValueError('SUCCESSOR_CONTRACT_VERSION')
    freezes = {1: (IMPLEMENTATION_FREEZE, IMPLEMENTATION_SHA), 2: (FORMAT_FREEZE, FORMAT_SHA), 3: (WIRE_V3_FREEZE, WIRE_V3_SHA), 4: (WIRE_V4_FREEZE, WIRE_V4_SHA), 5: (WIRE_V5_FREEZE, WIRE_V5_SHA)}
    path, freeze_digest = freezes[version]
    freeze = strict_json(_read(path, freeze_digest))
    if freeze["status"] != "PREPARED_NOT_RUN" or freeze["release"] != "NOT_GRANTED":
        raise ValueError("SUCCESSOR_RELEASE_CONTRACT")
    for path, digest in freeze["files"].items():
        if path.startswith("data/") or ".." in Path(path).parts or Path(path).is_absolute():
            raise ValueError("SUCCESSOR_RUNTIME_PATH")
        _read(path, digest)
    prompts = tuple((a, _read(p["path"], p["sha256"])) for a, p in freeze["prompts"].items())
    if tuple(a for a, _ in prompts) != ARMS:
        raise ValueError("SUCCESSOR_ARMS")
    wire_schema = None
    facts_parser = FACTS_PARSER
    if version in (3, 4, 5):
        expected_parser = {3: WIRE_V3_PARSER, 4: WIRE_V4_PARSER, 5: WIRE_V5_PARSER}[version]
        if freeze.get("facts_parser") != expected_parser:
            raise ValueError("SUCCESSOR_WIRE_PARSER_CONTRACT")
        ws = freeze.get("facts_wire_schema")
        if type(ws) is not dict or set(ws) != {"path", "sha256"}:
            raise ValueError("SUCCESSOR_WIRE_SCHEMA_CONTRACT")
        wire_schema = _read(ws["path"], ws["sha256"])
        facts_parser = expected_parser
    return Contract(_read("configs/ct1_e2/successor_rules.v2.json", SPEC_FILES["configs/ct1_e2/successor_rules.v2.json"]),
                    _read("configs/ct1_e2/successor_facts.schema.v2.json", SPEC_FILES["configs/ct1_e2/successor_facts.schema.v2.json"]),
                    prompts, freeze_digest, version=version, facts_parser=facts_parser, wire_schema=wire_schema)


def checked_contract(contract=None, *, version=1):
    pinned = load_successor_contract(version=version)
    if contract is not None and (type(contract) is not Contract or contract != pinned):
        raise ValueError("SUCCESSOR_PINNED_CONTRACT_REQUIRED")
    return pinned

FORMAT_FREEZE = 'configs/ct1_e2/successor_implementation_freeze.v2.json'
FORMAT_SHA = 'ff4a6f29a674af42c32d9b13e60ad16d4ca928c4fbe0354ef85b46e74b15ab4b'
WIRE_V3_FREEZE = 'configs/ct1_e2/successor_implementation_freeze.v3.json'
WIRE_V3_SHA = 'bb94811ab24180e311abcec7f41a9c3478a0c3ef1e16e4a344e7ef85194f4b70'
WIRE_V4_FREEZE = 'configs/ct1_e2/successor_implementation_freeze.v4.json'
WIRE_V4_SHA = '6c23ff02ad9ad17b5c79ae033120b682b6928dbad276e280bdc029dc5a34db4f'
WIRE_V5_FREEZE = 'configs/ct1_e2/successor_implementation_freeze.v5.json'
WIRE_V5_SHA = '633ff271603f7e786c9bcb1f860a32b8323e2e5d5f354b94f668e885e376b532'
