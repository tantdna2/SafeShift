"""Standalone hash/import-closed CLI launcher for Development80/continuation v3.

Works under `python -I -B` with no PYTHONPATH or package installation.
Verifies profile-pinned source hashes and mounts a sealed MetaPathFinder for
both `safeshift` and `scripts` (including namespace package `scripts`) before
importing `safeshift.fulltrain.ct1_development_v3.main`.
"""

from argparse import ArgumentParser
import hashlib
from importlib.abc import MetaPathFinder
from importlib.machinery import ModuleSpec, SourceFileLoader
from importlib.util import spec_from_file_location
import json
import os
from pathlib import Path, PurePosixPath
import stat
import sys

LIMIT = 2 * 1024 * 1024
MODES = ("development", "continuation", "setup", "probe", "worker", "finalize")


def _no_alias(path):
    info = Path(path).lstat()
    if stat.S_ISLNK(info.st_mode) or (
        getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    ):
        raise ValueError("DEVELOPMENT_V3_SOURCE_ALIAS:" + str(path))
    return info


def _read_regular_bounded(path, limit=LIMIT):
    before = _no_alias(path)
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > limit:
        raise ValueError("DEVELOPMENT_V3_SOURCE_BOUND:" + str(path))
    with Path(path).open("rb") as stream:
        opened = os.fstat(stream.fileno())
        if not os.path.samestat(before, opened):
            raise ValueError("DEVELOPMENT_V3_SOURCE_REPLACED:" + str(path))
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("DEVELOPMENT_V3_SOURCE_SIZE:" + str(path))
    return raw


def sealed_imports(profile_path, expected_profile_sha256=None):
    """Verify profile + source_sha256 and install sealed finder for `safeshift` and `scripts`."""
    profile_path = Path(os.path.abspath(str(profile_path)))
    repo = profile_path.parent
    for component in (*reversed(repo.parents), repo):
        if not stat.S_ISDIR(_no_alias(component).st_mode):
            raise ValueError("DEVELOPMENT_V3_SOURCE_DIR:" + str(component))
    profile_raw = _read_regular_bounded(profile_path, LIMIT)
    if expected_profile_sha256 is not None:
        actual_raw_sha = hashlib.sha256(profile_raw).hexdigest()
        if actual_raw_sha != expected_profile_sha256:
            raise ValueError("DEVELOPMENT_V3_PROFILE_SHA_MISMATCH")
    profile = json.loads(profile_raw.decode("utf-8"))
    if not isinstance(profile, dict) or not isinstance(profile.get("source_sha256"), dict):
        raise ValueError("DEVELOPMENT_V3_INVALID_PROFILE")
    if expected_profile_sha256 is not None:
        canonical = (
            json.dumps(profile, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n"
        ).encode("utf-8")
        if hashlib.sha256(canonical).hexdigest() != expected_profile_sha256:
            raise ValueError("DEVELOPMENT_V3_PROFILE_CANONICAL_SHA_MISMATCH")

    verified = {}
    for name, digest in sorted(profile["source_sha256"].items()):
        relative = PurePosixPath(name)
        if (
            not isinstance(name, str)
            or not name
            or relative.is_absolute()
            or ".." in relative.parts
            or relative.as_posix() != name
            or ":" in name
            or "\\" in name
        ):
            raise ValueError("DEVELOPMENT_V3_SOURCE_PATH:" + str(name))
        path = repo
        for component in relative.parts[:-1]:
            path = path / component
            if not stat.S_ISDIR(_no_alias(path).st_mode):
                raise ValueError("DEVELOPMENT_V3_SOURCE_DIR:" + str(path))
        path = path / relative.name
        raw = _read_regular_bounded(path, LIMIT)
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("DEVELOPMENT_V3_SOURCE_SHA:" + name)
        if name.endswith(".py"):
            verified[name] = raw

    class SealedLoaderV3(SourceFileLoader):
        def get_code(self, fullname):
            rel = Path(self.path).relative_to(repo).as_posix()
            return self.source_to_code(verified[rel], self.path)

    class SealedImportsV3(MetaPathFinder):
        def find_spec(self, fullname, path=None, target=None):
            top = fullname.split(".")[0]
            if top not in ("safeshift", "scripts"):
                return None
            base = fullname.replace(".", "/")
            package = base + "/__init__.py"
            rel = package if package in verified else base + ".py"
            if rel not in verified:
                if any(p.startswith(base + "/") for p in verified):
                    spec = ModuleSpec(fullname, None, is_package=True)
                    spec.submodule_search_locations = [str(repo / base)]
                    return spec
                raise ImportError("DEVELOPMENT_V3_UNSEALED_IMPORT:" + fullname)
            location = str(repo / rel)
            return spec_from_file_location(fullname, location, loader=SealedLoaderV3(fullname, location))

    if any(n.split(".")[0] in ("safeshift", "scripts") for n in sys.modules):
        raise ValueError("DEVELOPMENT_V3_PREIMPORTED_PROJECT")
    sys.meta_path.insert(0, SealedImportsV3())
    return profile


def _build_parser():
    p = ArgumentParser(
        prog="run_ct1_development_v3.py",
        description="Fail-closed standalone launcher for CT1 Development80/continuation v3.",
    )
    p.add_argument("--mode", required=True, choices=MODES)
    p.add_argument("--profile", required=True)
    p.add_argument("--profile-sha256")
    p.add_argument("--input-root", default="/kaggle/input")
    p.add_argument("--config")
    p.add_argument("--cell-started", type=float)
    p.add_argument("--deadline", type=float)
    p.add_argument("--loaded-fd", type=int)
    p.add_argument("--loaded-by", type=float)
    return p


def main(argv=None):
    raw_args = list(sys.argv[1:] if argv is None else argv)
    parsed = _build_parser().parse_args(raw_args)
    sealed_imports(parsed.profile, expected_profile_sha256=parsed.profile_sha256)
    from safeshift.fulltrain.ct1_development_v3 import main as entry

    return entry(raw_args)


if __name__ == "__main__":
    main()
