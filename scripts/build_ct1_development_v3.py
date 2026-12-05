"""Deterministic builder for conditional Q21-compatible Development80/continuation v3 notebooks and code capsule.

Produces TECHNICAL_PREPARED_NOT_RUN / NOT_GRANTED notebooks with null authority
pins (preflight, development, continuation; qualification intentionally absent).
Never embeds images, GT, or real live grants.
"""

from argparse import ArgumentParser
import ast
import builtins
import json
from pathlib import Path
from pprint import pformat
import re
import subprocess
import symtable
import sys

from safeshift.data.saved_reports import checked, git, json_bytes, sha256
from safeshift.evaluation.ct1_successor_contract import ROOT, SPEC_FILES, WIRE_V5_FREEZE, checked_contract
from safeshift.fulltrain import ct1_development_v3 as v3
from scripts.build_ct1_evidence_notebooks import notebook

MODES = ("preflight", "development", "continuation")
NOTEBOOK_PREFIX = "SafeShift_CT1_Development80_Q21_v3_"
BINDING_REL = "configs/ct1_e2/development_q21_v3_notebook_binding.v1.json"

CHILD_V3 = r"""import hashlib
from importlib.abc import MetaPathFinder
from importlib.machinery import ModuleSpec, SourceFileLoader
from importlib.util import spec_from_file_location
import json
import os
from pathlib import Path, PurePosixPath
import stat
import sys

repo_arg, profile, profile_sha256, inventory, executable = json.load(sys.stdin)
repo = Path(os.path.abspath(repo_arg))
if os.name == "nt" and repo.drive.upper() != "D:":
    raise ValueError("SafeShift workspace must be on D:")
encoded = (json.dumps(profile, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")
if hashlib.sha256(encoded).hexdigest() != profile_sha256:
    raise ValueError("CT1 Development v3 profile hash mismatch")
if set(profile["source_sha256"]) != set(inventory) or not set(executable) <= set(inventory):
    raise ValueError("CT1 Development v3 source inventory mismatch")

def no_alias(path):
    info = path.lstat()
    if (stat.S_ISLNK(info.st_mode) or
            getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)):
        raise ValueError("CT1 Development v3 source alias: " + str(path))
    return info

for component in (*reversed(repo.parents), repo):
    if not stat.S_ISDIR(no_alias(component).st_mode):
        raise ValueError("CT1 Development v3 source directory required")

verified = {}
limit = 2 * 1024 * 1024
for relative in sorted(inventory):
    posix = PurePosixPath(relative)
    if (posix.is_absolute() or not posix.parts or ".." in posix.parts
            or posix.as_posix() != relative or ":" in relative or "\\" in relative):
        raise ValueError("CT1 Development v3 source path rejected: " + relative)
    path = repo
    for component in posix.parts[:-1]:
        path = path / component
        if not stat.S_ISDIR(no_alias(path).st_mode):
            raise ValueError("CT1 Development v3 source directory required")
    path = path / posix.name
    before = no_alias(path)
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > limit:
        raise ValueError("CT1 Development v3 source file rejected: " + relative)
    with path.open("rb") as stream:
        opened = os.fstat(stream.fileno())
        if not os.path.samestat(before, opened):
            raise ValueError("CT1 Development v3 source replaced: " + relative)
        blob = stream.read(limit + 1)
    if len(blob) > limit or hashlib.sha256(blob).hexdigest() != profile["source_sha256"][relative]:
        raise ValueError("CT1 Development v3 source mismatch: " + relative)
    if relative in executable:
        verified[relative] = blob

class SealedLoader(SourceFileLoader):
    def get_code(self, fullname):
        relative = Path(self.path).relative_to(repo).as_posix()
        return self.source_to_code(verified[relative], self.path)

class SealedImports(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        top = fullname.split(".")[0]
        if top not in ("safeshift", "scripts"):
            return None
        base = fullname.replace(".", "/")
        package = base + "/__init__.py"
        relative = package if package in verified else base + ".py"
        if relative not in verified:
            if any(p.startswith(base + "/") for p in verified):
                spec = ModuleSpec(fullname, None, is_package=True)
                spec.submodule_search_locations = [str(repo / base)]
                return spec
            raise ImportError("CT1 Development v3 unsealed project import: " + fullname)
        name = str(repo / relative)
        return spec_from_file_location(fullname, name, loader=SealedLoader(fullname, name))

if any(name.split(".")[0] in ("safeshift", "scripts") for name in sys.modules):
    raise ValueError("CT1 Development v3 expected a fresh preflight interpreter")
sys.meta_path.insert(0, SealedImports())
from safeshift.fulltrain.ct1_development_v3 import preflight
receipt = preflight(repo, profile, profile_sha256)
print(json.dumps(receipt, sort_keys=True))
"""


def _source_inventory(repo, commit):
    if not re.fullmatch(r"[0-9a-f]{40}", commit) or git(repo, "rev-parse", commit).decode().strip() != commit:
        raise ValueError("EXACT_PREPARATION_SOURCE_COMMIT_REQUIRED")
    paths = git(repo, "ls-tree", "-r", "--name-only", commit).decode().splitlines()
    old = json.loads(git(repo, "show", f"{commit}:configs/ct1_e2/successor_source_inventory.v2.json"))["files"]
    freeze_v5 = json.loads(git(repo, "show", f"{commit}:{WIRE_V5_FREEZE}"))
    freeze_files = set(SPEC_FILES) | set(freeze_v5.get("files", {}))
    extra = {
        p
        for p in paths
        if (p.startswith(("safeshift/", "scripts/")) and p.endswith(".py"))
        or (p.startswith("configs/") and p.endswith((".json", ".txt")))
        or p == "docs/research/CT1_DEVELOPMENT80_Q21_V3_PREPARATION_20261204.md"
    }
    return sorted((set(old) | freeze_files | extra | set(v3.NATIVE_CLOSURE_25)) - {BINDING_REL})


def verify_static_and_lazy_import_closure(repo, commit, inventory):
    """Verify every local safeshift/scripts import (static and in-function lazy) is in inventory."""
    inv_set = set(inventory)
    missing = set()
    for rel in inventory:
        if not rel.endswith(".py"):
            continue
        raw = git(repo, "show", f"{commit}:{rel}").decode("utf-8")
        tree = ast.parse(raw, filename=rel)
        for node in ast.walk(tree):
            modules = []
            if isinstance(node, ast.Import):
                modules.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                if node.module == "scripts":
                    for alias in node.names:
                        if alias.name != "*":
                            modules.append(f"scripts.{alias.name}")
                else:
                    modules.append(node.module)
                    for alias in node.names:
                        if alias.name != "*":
                            modules.append(f"{node.module}.{alias.name}")
            for mod in modules:
                if not (mod == "safeshift" or mod.startswith("safeshift.") or mod == "scripts" or mod.startswith("scripts.")):
                    continue
                parts = mod.split(".")
                candidates = []
                for k in range(1, len(parts) + 1):
                    prefix = "/".join(parts[:k])
                    py = prefix + ".py"
                    init = prefix + "/__init__.py"
                    if py in inv_set or init in inv_set:
                        candidates.append(py if py in inv_set else init)
                if not candidates:
                    missing.add((rel, mod))
    if missing:
        raise ValueError("DEVELOPMENT_V3_INCOMPLETE_IMPORT_CLOSURE:" + repr(sorted(missing)))
    return True


def profile_v3(repo, commit, **transition):
    """Build conditional NOT_GRANTED profile binding exact Q21 anchor and 25-file native parity."""
    inventory = _source_inventory(repo, commit)
    verify_static_and_lazy_import_closure(repo, commit, inventory)
    source_sha = {p: sha256(git(repo, "show", f"{commit}:{p}")) for p in inventory}
    for rel, expected in v3.NATIVE_CLOSURE_25.items():
        if source_sha.get(rel) != expected:
            raise ValueError("DEVELOPMENT_V3_NATIVE_PARITY_BROKEN_AT_COMMIT:" + rel)
    contract = checked_contract(version=v3.CONTRACT_VERSION)
    if contract.implementation_sha256 != v3.Q21_ANCHOR["implementation_sha256"]:
        raise ValueError("DEVELOPMENT_V3_CONTRACT5_MISMATCH")
    if set(transition) - set(v3.RUNTIME_TRANSITION_FIELDS):
        raise ValueError("DEVELOPMENT_V3_PROFILE_TRANSITION_FIELDS")
    profile = {
        "schema": v3.SCHEMA,
        "release": "NOT_GRANTED",
        "preparation_source_commit": commit,
        "native_source_commit": v3.NATIVE_SOURCE_COMMIT,
        "successor_contract_version": v3.CONTRACT_VERSION,
        "implementation_sha256": contract.implementation_sha256,
        "plan_sha256": v3.Q21_ANCHOR["plan_sha256"],
        "envelope_sha256": v3.Q21_ANCHOR["envelope_sha256"],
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
            "attempt_id": v3.Q21_ANCHOR["attempt_id"],
            "source_commit": v3.Q21_ANCHOR["source_commit"],
            "profile_sha256": v3.Q21_ANCHOR["profile_sha256"],
            "binding_sha256": v3.Q21_ANCHOR["binding_sha256"],
            "archive_sha256": v3.Q21_ANCHOR["archive_sha256"],
            "history_snapshot_sha256": v3.Q21_ANCHOR["history_snapshot_sha256"],
        },
        "asset_binding": {
            "schema": "ct1-development-release-v2",
            "source_commit": v3.Q21_ANCHOR["asset_source_commit"],
            "plan_sha256": v3.Q21_ANCHOR["asset_plan_sha256"],
            "envelope_sha256": v3.Q21_ANCHOR["asset_envelope_sha256"],
        },
        "unchanged_heavy_inputs": list(v3.HEAVY_INPUT_DATASETS_UNCHANGED),
        "native_parity_sha256": dict(v3.NATIVE_CLOSURE_25),
        "source_sha256": source_sha,
        **transition,
    }
    if v3.validate_runtime_transition_profile(profile) and "safeshift/fulltrain/ct1_sdpa_sm75.py" not in source_sha:
        raise ValueError("DEVELOPMENT_V3_RUNTIME_SOURCE_INVENTORY")
    return profile


def render_notebook(profile, mode):
    """Render deterministic output-free closed notebook for preflight/development/continuation."""
    if mode not in MODES:
        raise ValueError("DEVELOPMENT_V3_NOTEBOOK_MODE:" + str(mode))
    transition = v3.validate_runtime_transition_profile(profile, mode=None if mode == "preflight" else mode)
    seal = sha256(json_bytes(profile))
    inventory = tuple(profile["source_sha256"])
    executable = tuple(p for p in inventory if p.endswith(".py"))
    discovery = f"""from pathlib import Path
import json, subprocess, sys
base = Path('/kaggle/input')
if not base.is_dir():
    raise ValueError('Kaggle mounted Inputs required; no downloads')
markers = []
pending = [(base, 0)]
visited = 0
while pending:
    p, depth = pending.pop()
    visited += 1
    if visited > 4096:
        raise ValueError('Discovery bound')
    if p.is_symlink():
        raise ValueError('Input alias')
    m = p / {v3.SOURCE_MARKER!r}
    if m.is_file():
        markers.append(m)
    if depth < 4:
        children = list(p.iterdir())
        if len(children) > 1024:
            raise ValueError('Discovery bound')
        pending.extend((c, depth + 1) for c in children if c.is_dir())
if len(markers) != 1:
    raise ValueError('Missing/duplicate source marker')
marker = markers[0]
if marker.is_symlink() or json.loads(marker.read_bytes()) != profile:
    raise ValueError('Source marker mismatch')
repo = marker.parent
subprocess.run(
    [sys.executable, '-I', '-B', '-c', child],
    input=json.dumps([str(repo), profile, seal, inventory, executable]),
    text=True,
    check=True,
    timeout=60,
)
"""
    if mode == "preflight":
        entry = (
            "\nfrom safeshift.fulltrain.ct1_development_v3 import budget_sensitivity_v3\n"
            "print(json.dumps(budget_sensitivity_v3(), sort_keys=True))\n"
        )
        timeout_expr = "60"
    else:
        # Null authority check executes BEFORE input discovery, image bytes, heavy imports, or scratch.
        entry = (
            "\nfrom safeshift.fulltrain.ct1_development_v3 import require_authority_pins, native_entrypoint\n"
            "require_authority_pins(profile)\n"
            f"native_entrypoint({mode!r}, profile, cell_started=cell_started, profile_sha256=profile_sha256)\n"
        )
        timeout_expr = "max(.001, cell_started + 5400 - time.monotonic())"

    if profile.get("release") == "OWNER_LIVE_PINNED":
        status_banner = "**OWNER_LIVE_PINNED (ACTIVATED FROM 4 VERIFIED RECEIPTS).**"
        pin_lines = (
            "- Pinned authority receipts:\n"
            f"  - `development_release_sha256`: `{profile['development_release_sha256']}`\n"
            f"  - `collection_receipt_sha256`: `{profile['collection_receipt_sha256']}`\n"
            f"  - `resource_admission_sha256`: `{profile['resource_admission_sha256']}`\n"
            f"  - `audit_receipt_sha256`: `{profile['audit_receipt_sha256']}`\n"
        )
    else:
        status_banner = "**TECHNICAL_PREPARED_NOT_RUN · NOT_GRANTED.**"
        pin_lines = (
            "- Authority pins (`development_release_sha256`, `collection_receipt_sha256`, `resource_admission_sha256`, `audit_receipt_sha256`) are `null`; "
            "entry denies BEFORE input discovery, image reads, heavy imports, or scratch.\n"
        )

    runtime_lines = ""
    if transition:
        runtime_lines = (
            f"- Campaign handover source: `{transition['campaign_handover_source_commit']}`\n"
            f"- Runtime mitigation: `{transition['runtime_vram_mitigation']}` (text decoder prefill only)\n"
            "- Native byte parity is checked. Bit-exact generation parity with the v8 prefix is unverified.\n"
        )
    intro = (
        f"# CT1 Development80 Q21-Compatible v3 · {mode}\n\n"
        f"{status_banner}\n\n"
        f"- Preparation source commit: `{profile['preparation_source_commit']}`\n"
        f"- Unchanged Q21 native closure commit: `{profile['native_source_commit']}` (25 files byte-identical, contract5 / wire-v5 / prompt v6)\n"
        f"- Q21 accepted parent: `{profile['qualification_parent']['attempt_id']}` (no qualification rerun)\n"
        f"{runtime_lines}{pin_lines}"
        "- Do NOT manually edit notebook cells to bypass guards. GT remains strictly local on D:.\n"
    )
    return notebook(
        [
            ("intro", "markdown", intro),
            (
                "binding",
                "code",
                f"import time\ncell_started = time.monotonic()\nprofile = {pformat(profile)}\n"
                f"seal = {seal!r}\ninventory = {inventory!r}\nexecutable = {executable!r}\nchild = {CHILD_V3!r}\n",
            ),
            ("source-preflight", "code", discovery),
            (
                "closed-entry",
                "code",
                "subprocess.run([sys.executable, '-I', '-B', '-c', child + ('\\ncell_started=' + repr(cell_started) + '\\n') + "
                + repr(entry)
                + "], input=json.dumps([str(repo), profile, seal, inventory, executable]), text=True, check=True, timeout="
                + timeout_expr
                + ")\n",
            ),
        ]
    )


def _check_child_program_bound_names(child_program):
    """Verify assembled isolated -I -B child script has ZERO unbound free names outside builtins."""
    ast.parse(child_program, filename="<closed-entry-child>")
    root_tbl = symtable.symtable(child_program, "<closed-entry-child>", "exec")
    builtin_names = set(dir(builtins))
    module_defined = {
        sym.get_name()
        for sym in root_tbl.get_symbols()
        if sym.is_assigned() or sym.is_imported() or sym.is_namespace()
    }
    unbound = set()

    def walk_table(tbl, enclosing_defined):
        local_defined = {
            sym.get_name()
            for sym in tbl.get_symbols()
            if sym.is_assigned() or sym.is_imported() or sym.is_parameter() or sym.is_namespace()
        }
        visible = enclosing_defined | local_defined | builtin_names
        for sym in tbl.get_symbols():
            name = sym.get_name()
            if sym.is_referenced() and name not in visible:
                unbound.add(name)
        child_enclosing = visible if tbl.get_type() != "class" else enclosing_defined
        for sub in tbl.get_children():
            walk_table(sub, child_enclosing)

    walk_table(root_tbl, module_defined)
    if unbound:
        raise ValueError("NOTEBOOK_CHILD_UNBOUND_NAMES:" + repr(sorted(unbound)))


def _verify_closed_entry_child_bindings(code_cells):
    """Extract rendered child + closed-entry suffix from notebook cells and verify zero unbound names."""
    if len(code_cells) != 3:
        raise ValueError(f"NOTEBOOK_EXPECTED_3_CODE_CELLS:{len(code_cells)}")
    binding_tree = ast.parse(code_cells[0], filename="cell_binding.py")
    child_src = None
    for stmt in binding_tree.body:
        if (
            isinstance(stmt, ast.Assign)
            and len(stmt.targets) == 1
            and isinstance(stmt.targets[0], ast.Name)
            and stmt.targets[0].id == "child"
            and isinstance(stmt.value, ast.Constant)
            and isinstance(stmt.value.value, str)
        ):
            child_src = stmt.value.value
            break
    if child_src is None:
        raise ValueError("NOTEBOOK_MISSING_CHILD_LITERAL")

    entry_tree = ast.parse(code_cells[2], filename="cell_closed_entry.py")
    entry_src = None
    for node in ast.walk(entry_tree):
        if (
            isinstance(node, ast.BinOp)
            and isinstance(node.op, ast.Add)
            and isinstance(node.right, ast.Constant)
            and isinstance(node.right.value, str)
        ):
            entry_src = node.right.value
            break
    if entry_src is None:
        raise ValueError("NOTEBOOK_MISSING_CLOSED_ENTRY_SUFFIX")

    assembled = child_src + "\ncell_started=0.0\n" + entry_src
    _check_child_program_bound_names(assembled)


def verify_notebook_bytes(raw_bytes):
    """Verify empty outputs, AST compilation for every code cell, and zero unbound names in rendered child."""
    doc = json.loads(raw_bytes.decode("utf-8"))
    code_cells = []
    for idx, cell in enumerate(doc["cells"]):
        if cell.get("cell_type") == "code":
            if cell.get("outputs") != [] or cell.get("execution_count") is not None:
                raise ValueError(f"NOTEBOOK_NONEMPTY_OUTPUTS_CELL_{idx}")
            src = "".join(cell["source"])
            ast.parse(src, filename=f"cell_{idx}.py")
            code_cells.append(src)
    _verify_closed_entry_child_bindings(code_cells)
    return True


def run_isolated_preflight(capsule_source, profile):
    """Run exact CHILD_V3 preflight in isolated `python -I -B` subprocess against capsule source."""
    seal = sha256(json_bytes(profile))
    inventory = tuple(profile["source_sha256"])
    executable = tuple(p for p in inventory if p.endswith(".py"))
    proc = subprocess.run(
        [sys.executable, "-I", "-B", "-c", CHILD_V3],
        input=json.dumps([str(capsule_source), profile, seal, inventory, executable]),
        text=True,
        capture_output=True,
        timeout=60,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"ISOLATED_PREFLIGHT_FAILED(rc={proc.returncode}): {proc.stderr.strip()}")
    return json.loads(proc.stdout.strip().splitlines()[-1])


def build_capsule(commit, output, *, plan_path=None, envelope_path=None, history_path=None, **transition):
    """Build deterministic code-only capsule and closed notebooks into output directory."""
    profile = profile_v3(ROOT, commit, **transition)
    out = Path(output)
    out.mkdir(parents=True, exist_ok=False)
    source = out / "source"
    source.mkdir()
    for rel, digest in profile["source_sha256"].items():
        raw = git(ROOT, "show", f"{commit}:{rel}")
        if sha256(raw) != digest:
            raise ValueError("SOURCE_CHANGED:" + rel)
        dest = source / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(raw)
    if plan_path is not None:
        (source / "qualification-plan.json").write_bytes(
            checked(Path(plan_path).read_bytes(), profile["plan_sha256"])
        )
    if envelope_path is not None:
        (source / "qualification-envelope.v8.json").write_bytes(
            checked(Path(envelope_path).read_bytes(), profile["envelope_sha256"])
        )
    if history_path is not None:
        (source / "qualification-history.v8.json").write_bytes(
            checked(Path(history_path).read_bytes(), profile["qualification_parent"]["history_snapshot_sha256"])
        )
    (source / v3.SOURCE_MARKER).write_bytes(json_bytes(profile))
    (out / "profile.json").write_bytes(json_bytes(profile))

    nb_info = []
    for mode in (("preflight", "continuation") if transition else MODES):
        raw_nb = render_notebook(profile, mode)
        raw_nb_2 = render_notebook(profile, mode)
        if raw_nb != raw_nb_2:
            raise ValueError("NOTEBOOK_NON_DETERMINISTIC:" + mode)
        verify_notebook_bytes(raw_nb)
        name = f"{NOTEBOOK_PREFIX}{mode}.ipynb"
        (out / name).write_bytes(raw_nb)
        nb_info.append({"mode": mode, "filename": name, "bytes": len(raw_nb), "sha256": sha256(raw_nb)})

    preflight_out = run_isolated_preflight(source, profile)
    return profile, nb_info, preflight_out


def write_tracked_notebooks_and_binding(commit, *, capsule_output=None, plan_path=None, envelope_path=None, history_path=None):
    """Write tracked conditional v3 notebooks + binding JSON without creating self-hash cycles."""
    profile = profile_v3(ROOT, commit)
    continuation_profile = profile
    if "safeshift/fulltrain/ct1_sdpa_sm75.py" in profile["source_sha256"]:
        continuation_profile = profile_v3(
            ROOT, commit, campaign_handover_source_commit=v3.V8_TRANSITION_ANCHOR["source_commit"],
            runtime_vram_mitigation=v3.MITIGATION_ID,
        )
    notebooks_meta = []
    for mode in MODES:
        selected = continuation_profile if mode == "continuation" else profile
        raw_nb = render_notebook(selected, mode)
        if raw_nb != render_notebook(selected, mode):
            raise ValueError("NOTEBOOK_NON_DETERMINISTIC:" + mode)
        verify_notebook_bytes(raw_nb)
        rel = f"notebooks/{NOTEBOOK_PREFIX}{mode}.ipynb"
        (ROOT / rel).write_bytes(raw_nb)
        notebooks_meta.append({"mode": mode, "path": rel, "bytes": len(raw_nb), "sha256": sha256(raw_nb),
                               "profile_sha256": sha256(json_bytes(selected)),
                               **v3.validate_runtime_transition_profile(selected)})

    preflight_receipt = None
    if capsule_output is not None:
        _, _, preflight_receipt = build_capsule(
            commit, capsule_output, plan_path=plan_path, envelope_path=envelope_path, history_path=history_path
        )

    binding = {
        "schema": "ct1-development-q21-v3-notebook-binding-v1",
        "status": "TECHNICAL_PREPARED_NOT_RUN",
        "release": "NOT_GRANTED",
        "preparation_source_commit": commit,
        "native_source_commit": v3.NATIVE_SOURCE_COMMIT,
        "successor_contract_version": v3.CONTRACT_VERSION,
        "implementation_sha256": profile["implementation_sha256"],
        "plan_sha256": profile["plan_sha256"],
        "envelope_sha256": profile["envelope_sha256"],
        "profile_sha256": sha256(json_bytes(profile)),
        "source_file_count": len(profile["source_sha256"]),
        "native_parity_file_count": len(v3.NATIVE_CLOSURE_25),
        "native_parity_verified": True,
        "import_closure_verified": True,
        "outputs_empty": True,
        "all_cells_compile": True,
        "deterministic_rebuild_verified": True,
        "null_authority_pins": {k: None for k in v3.AUTHORITY_PIN_FIELDS},
        "qualification_mode_absent": True,
        "qualification_parent": profile["qualification_parent"],
        "asset_binding": profile["asset_binding"],
        "unchanged_heavy_inputs": profile["unchanged_heavy_inputs"],
        "isolated_child_preflight": preflight_receipt,
        "notebooks": notebooks_meta,
    }
    (ROOT / BINDING_REL).write_bytes(json_bytes(binding))
    return binding


def activate_profile_v3(
    repo,
    commit,
    *,
    mode,
    plan_raw,
    release_raw,
    collection_raw,
    resource_raw,
    audit_raw,
    parent_archive_sha256,
    parent_profile_sha256,
    base_profile=None,
    **transition,
):
    """Deterministically pin 4 verified receipts onto a v3 profile; rejects unapproved/mismatched receipts."""
    if mode not in ("development", "continuation"):
        raise ValueError("DEVELOPMENT_V3_ACTIVATION_MODE:" + str(mode))
    if base_profile is not None and transition:
        raise ValueError("DEVELOPMENT_V3_AMBIGUOUS_BASE_PROFILE_TRANSITION")
    base = profile_v3(repo, commit, **transition) if base_profile is None else dict(base_profile)
    pinned = {
        **base,
        "release": "OWNER_LIVE_PINNED",
        "development_release_sha256": sha256(release_raw),
        "collection_receipt_sha256": sha256(collection_raw),
        "resource_admission_sha256": sha256(resource_raw),
        "audit_receipt_sha256": sha256(audit_raw),
    }
    release, collection, resource, audit, _ = v3.validate_future_authority(
        pinned,
        plan_raw,
        release_raw=release_raw,
        collection_raw=collection_raw,
        resource_raw=resource_raw,
        audit_raw=audit_raw,
        mode=mode,
        parent_archive_sha256=parent_archive_sha256,
        parent_profile_sha256=parent_profile_sha256,
    )
    return pinned, release, collection, resource, audit


def build_activated_capsule(
    commit,
    output,
    *,
    mode,
    plan_path,
    envelope_path,
    history_path,
    release_path,
    collection_path,
    resource_path,
    audit_path,
    parent_archive_sha256,
    parent_profile_sha256,
    **transition,
):
    """Build deterministic live-pinned capsule + notebooks into a non-tracked output dir after validating all 4 receipts."""
    plan_raw = Path(plan_path).read_bytes()
    envelope_raw = Path(envelope_path).read_bytes()
    history_raw = Path(history_path).read_bytes()
    release_raw = Path(release_path).read_bytes()
    collection_raw = Path(collection_path).read_bytes()
    resource_raw = Path(resource_path).read_bytes()
    audit_raw = Path(audit_path).read_bytes()

    profile, release, _, _, _ = activate_profile_v3(
        ROOT,
        commit,
        mode=mode,
        plan_raw=plan_raw,
        release_raw=release_raw,
        collection_raw=collection_raw,
        resource_raw=resource_raw,
        audit_raw=audit_raw,
        parent_archive_sha256=parent_archive_sha256,
        parent_profile_sha256=parent_profile_sha256,
        **transition,
    )
    out = Path(output)
    out.mkdir(parents=True, exist_ok=False)
    source = out / "source"
    source.mkdir()
    for rel, digest in profile["source_sha256"].items():
        raw = git(ROOT, "show", f"{commit}:{rel}")
        if sha256(raw) != digest:
            raise ValueError("SOURCE_CHANGED:" + rel)
        dest = source / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(raw)
    (source / "qualification-plan.json").write_bytes(checked(plan_raw, profile["plan_sha256"]))
    (source / "qualification-envelope.v8.json").write_bytes(checked(envelope_raw, profile["envelope_sha256"]))
    (source / "qualification-history.v8.json").write_bytes(
        checked(history_raw, profile["qualification_parent"]["history_snapshot_sha256"])
    )
    (source / v3.SOURCE_MARKER).write_bytes(json_bytes(profile))
    (out / "profile.json").write_bytes(json_bytes(profile))

    receipts_dir = out / "receipts"
    receipts_dir.mkdir()
    (receipts_dir / v3.RELEASE_MARKER).write_bytes(release_raw)
    (receipts_dir / v3.COLLECTION_MARKER).write_bytes(collection_raw)
    (receipts_dir / v3.RESOURCE_MARKER).write_bytes(resource_raw)
    (receipts_dir / v3.AUDIT_MARKER).write_bytes(audit_raw)

    nb_info = []
    for nb_mode in ("preflight", mode):
        raw_nb = render_notebook(profile, nb_mode)
        if raw_nb != render_notebook(profile, nb_mode):
            raise ValueError("NOTEBOOK_NON_DETERMINISTIC:" + nb_mode)
        verify_notebook_bytes(raw_nb)
        name = f"{NOTEBOOK_PREFIX}{nb_mode}.ipynb"
        (out / name).write_bytes(raw_nb)
        nb_info.append({"mode": nb_mode, "filename": name, "bytes": len(raw_nb), "sha256": sha256(raw_nb)})

    preflight_out = run_isolated_preflight(source, profile)
    return (
        profile,
        nb_info,
        preflight_out,
        {
            "attempt_id": release["attempt_id"],
            "mode": mode,
            "campaign_binding_sha256": v3.campaign_binding_sha256(profile),
            "profile_sha256": sha256(json_bytes(profile)),
            "authority_pins": {k: profile[k] for k in v3.AUTHORITY_PIN_FIELDS},
        },
    )


def main(argv=None):
    p = ArgumentParser(description=__doc__)
    p.add_argument("--commit", required=True)
    p.add_argument("--output", type=Path)
    p.add_argument("--write-tracked", action="store_true")
    p.add_argument("--plan", type=Path)
    p.add_argument("--envelope", type=Path)
    p.add_argument("--history", type=Path)
    p.add_argument("--activate-mode", choices=("development", "continuation"))
    p.add_argument("--release-receipt", type=Path)
    p.add_argument("--collection-receipt", type=Path)
    p.add_argument("--resource-receipt", type=Path)
    p.add_argument("--audit-receipt", type=Path)
    p.add_argument("--parent-archive-sha256")
    p.add_argument("--parent-profile-sha256")
    p.add_argument("--campaign-handover-source-commit")
    p.add_argument("--runtime-vram-mitigation")
    a = p.parse_args(argv)
    transition = {key: getattr(a, key) for key in v3.RUNTIME_TRANSITION_FIELDS if getattr(a, key) is not None}
    if a.activate_mode is not None:
        if a.write_tracked:
            raise ValueError("ACTIVATED_LIVE_BUILD_FORBIDDEN_IN_TRACKED_PATHS")
        missing = [
            flag
            for flag, val in (
                ("--output", a.output),
                ("--plan", a.plan),
                ("--envelope", a.envelope),
                ("--history", a.history),
                ("--release-receipt", a.release_receipt),
                ("--collection-receipt", a.collection_receipt),
                ("--resource-receipt", a.resource_receipt),
                ("--audit-receipt", a.audit_receipt),
                ("--parent-archive-sha256", a.parent_archive_sha256),
                ("--parent-profile-sha256", a.parent_profile_sha256),
            )
            if val is None
        ]
        if missing:
            raise ValueError("ACTIVATION_MISSING_REQUIRED_FLAGS:" + ",".join(missing))
        _, nb_info, pf, receipt_meta = build_activated_capsule(
            a.commit,
            a.output,
            mode=a.activate_mode,
            plan_path=a.plan,
            envelope_path=a.envelope,
            history_path=a.history,
            release_path=a.release_receipt,
            collection_path=a.collection_receipt,
            resource_path=a.resource_receipt,
            audit_path=a.audit_receipt,
            parent_archive_sha256=a.parent_archive_sha256,
            parent_profile_sha256=a.parent_profile_sha256,
            **transition,
        )
        print(json.dumps({"activation": receipt_meta, "notebooks": nb_info, "preflight": pf}, indent=2, sort_keys=True))
        return
    if a.write_tracked:
        if transition:
            raise ValueError("DEVELOPMENT_V3_TRACKED_TRANSITION_IS_FIXED")
        binding = write_tracked_notebooks_and_binding(
            a.commit,
            capsule_output=a.output,
            plan_path=a.plan,
            envelope_path=a.envelope,
            history_path=a.history,
        )
        print(json.dumps(binding, indent=2, sort_keys=True))
    else:
        if a.output is None:
            raise ValueError("--output required when not using --write-tracked")
        profile, nb_info, pf = build_capsule(
            a.commit, a.output, plan_path=a.plan, envelope_path=a.envelope, history_path=a.history, **transition
        )
        print(
            json.dumps(
                {
                    "profile_sha256": sha256(json_bytes(profile)),
                    "notebooks": nb_info,
                    "preflight": pf,
                },
                indent=2,
                sort_keys=True,
            )
        )


if __name__ == "__main__":
    main()
