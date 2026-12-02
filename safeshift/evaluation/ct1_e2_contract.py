"""Technical CT1 E2 prompt, schema and generation contract; no model imports."""

import ast
import json
from collections import defaultdict
from pathlib import Path

from safeshift.data.saved_reports import checked, json_bytes, sha256
from safeshift.evaluation.ct1_contract import C1_END, REGIONS, prompt
from safeshift.evaluation.ct1_facts import (
    ASSESSMENT, INDUSTRIES, KIND_PART, MAX_DOMAINS, MAX_FACTS_BYTES, MAX_WITNESSES,
    REGISTRY_PATH, STATES, VISIBILITY, validate_registry,
)
from safeshift.evaluation.ct1_pilot import MODEL_ID, REVISION
from safeshift.fulltrain.qwen_semantics import PARSER_VERSION, strict_json

ROOT = Path(__file__).resolve().parents[2]
CONFIG = Path("configs/ct1_e2")
FREEZE = CONFIG / "spec_freeze.json"
FREEZE_SHA = "0ef3cb6ae29cd82297e6e8802f0b7e74277efd2817b2ef5656e1b058ad63e89e"
DIRECT = CONFIG / "direct_checklist.txt"
DIRECT_SHA = "f56634f921c580317dd8d03d2ad05b1f34116077abb1a95573ffc388370a8e7d"
FACTS_PROMPT = CONFIG / "facts_prompt.txt"
FACTS_PROMPT_SHA = "d9b818f6fef4f93d2338b10327c13c38511c9c3bc2b7ec8618655f9dc01f94d0"
ARMS = ("A", "D", "F")
DEVELOPMENT_N = 80
MAX_JOBS = 4
MAX_JOB_MS = 90 * 60 * 1000
COVERAGE = "BLOCKED_SCIENTIFIC_COVERAGE"
PILOT48_NATIVE = "safeshift/fulltrain/ct1_native.py"
PILOT48_LIMITS = {"MAX_INPUT": "4800", "MAX_NEW": "768", "MAX_PIXELS": "2560 * 1440"}


def _pilot48_generation(root):
    """Check the reviewed constants without importing the native runtime."""
    found = {}
    for node in ast.parse((root / PILOT48_NATIVE).read_bytes(), PILOT48_NATIVE).body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in PILOT48_LIMITS:
                    if target.id in found:
                        raise ValueError("CT1_E2_PILOT48_GENERATION_DRIFT")
                    found[target.id] = ast.unparse(node.value)
    if found != PILOT48_LIMITS:
        raise ValueError("CT1_E2_PILOT48_GENERATION_DRIFT")
    return {"max_input": 4800, "max_new_tokens": 768, "max_pixels": 2560 * 1440,
            "do_sample": False, "eos": "natural", "dtype": "float16", "attention": "sdpa"}


def _object(properties):
    return {"type": "object", "properties": properties,
            "required": list(properties), "additionalProperties": False}


def _enum(values):
    return {"enum": list(values)}


def facts_schema():
    # Cross-row identities and strict UTF-8 are additionally enforced by the parser.
    witness = _object({
        "subject": {"type": "integer", "minimum": 1, "maximum": MAX_WITNESSES},
        "kind": _enum(dict.fromkeys(kind for kind, _ in KIND_PART.values())),
        "part": _enum(dict.fromkeys(part for _, part in KIND_PART.values())),
        "predicate": _enum(KIND_PART), "region": _enum(REGIONS),
        "visibility": _enum(VISIBILITY), "state": _enum(STATES),
    })
    bindings = defaultdict(list)
    for name, binding in KIND_PART.items():
        bindings[binding].append(name)
    witness["oneOf"] = [
        {"properties": {"predicate": _enum(names), "kind": {"const": kind}, "part": {"const": part}}}
        for (kind, part), names in bindings.items()
    ]
    witness["allOf"] = [
        {"if": {"properties": {"state": _enum(STATES[:2])}},
         "then": {"properties": {"visibility": {"const": "clear"}, "region": _enum(REGIONS[:-1])}}}
    ]
    observation = _object({
        "domain": _enum(INDUSTRIES), "region": _enum(REGIONS[:-1]),
        "cue": {"type": "string", "minLength": 1, "maxLength": 80, "pattern": r"\S"},
        "visibility": _enum(VISIBILITY),
    })
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        **_object({
            "schema_version": {"const": 1},
            "witnesses": {"type": "array", "maxItems": MAX_WITNESSES, "uniqueItems": True, "items": witness},
            "domain_observations": {"type": "array", "maxItems": MAX_DOMAINS,
                                    "uniqueItems": True, "items": observation},
            "assessment": _object({name: {"type": "boolean"} for name in ASSESSMENT}),
        }),
    }


def load_contract(root=ROOT):
    freeze = strict_json(checked((root / FREEZE).read_bytes(), FREEZE_SHA))
    for path, digest in freeze["files"].items():
        checked((root / path).read_bytes(), digest)
    registry = (root / REGISTRY_PATH).read_bytes()
    validate_registry(registry)
    original = prompt("A", root)
    checklist = checked((root / DIRECT).read_bytes(), DIRECT_SHA)
    facts = checked((root / FACTS_PROMPT).read_bytes(), FACTS_PROMPT_SHA)
    original_body, marker, ending = original.rpartition(C1_END.encode("utf-8"))
    if not marker or ending.strip():
        raise ValueError("CT1_E2_C1_OUTPUT_MARKER")
    schema = facts_schema()
    compact_schema = json.dumps(schema, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    prompts = {
        "A": original,
        "D": original_body + checklist + b"\n" + marker + ending,
        "F": facts + b"\nFacts schema:\n" + compact_schema + b"\n",
    }
    return {
        "model_id": MODEL_ID, "revision": REVISION, "classification_parser": PARSER_VERSION,
        "prompts": prompts, "prompt_sha256": {arm: sha256(text) for arm, text in prompts.items()},
        "facts_schema": schema, "facts_schema_sha256": sha256(json_bytes(schema)),
        "policy_sha256": sha256(registry), "registry": registry,
        "generation": _pilot48_generation(root),
        "limits": {"images": DEVELOPMENT_N, "planned_slots": DEVELOPMENT_N * len(ARMS),
                   "jobs": MAX_JOBS, "job_ms": MAX_JOB_MS, "facts_bytes": MAX_FACTS_BYTES},
        "coverage": COVERAGE,
    }
