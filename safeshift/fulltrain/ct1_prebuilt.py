"""Byte-pinned relocatable CPython for the checkpoint-only CT1 CPU route."""

import base64
import binascii
from hashlib import sha256
import os
from pathlib import Path
import platform
import re

from safeshift.candidates.source import require, snapshot_stat
from safeshift.data.saved_reports import strict_json
from safeshift.pilot.artifacts import write_bytes
from safeshift.pilot.contract import require_hash

from . import provision, qwen


LOCK = "configs/fulltrain/ct1_cpu_runtime.json"
MARKER = "ct1_cpu_runtime.json"
TRANSPORT = "ct1-cpu-runtime-base64.bin"
ARCHIVE_LIMIT = 64 * 2**20
SCHEMA = "ct1-cpu-prebuilt-runtime-v1"
SLUG = "ct1-qwen-cpu-runtime"
FIELDS = {"schema", "python", "zlib", "python_source_sha256", "zlib_source_sha256",
          "base_image_sha256", "glibc_min", "archive_sha256", "archive_bytes",
          "transport_sha256", "transport_bytes"}


def read_lock(repo):
    raw = (Path(repo) / LOCK).read_bytes()
    require(0 < len(raw) <= 4096, "CT1_RUNTIME_LOCK_SIZE")
    lock = strict_json(raw)
    pin = qwen.reference(repo)
    require(type(lock) is dict and set(lock) == FIELDS and lock["schema"] == SCHEMA
            and lock["python"] == pin["software"]["python"] and lock["zlib"] == pin["software"]["zlib"]
            and lock["python_source_sha256"] == pin["python_source"]["sha256"]
            and lock["zlib_source_sha256"] == pin["zlib_source"]["sha256"], "CT1_RUNTIME_LOCK")
    for field in ("base_image_sha256", "archive_sha256", "transport_sha256"):
        require_hash(lock[field])
    sizes = lock["archive_bytes"], lock["transport_bytes"]
    require(all(type(size) is int for size in sizes) and 0 < sizes[0] <= ARCHIVE_LIMIT
            and sizes[1] == 4 * ((sizes[0] + 2) // 3), "CT1_RUNTIME_LOCK_SIZE")
    glibc = lock["glibc_min"]
    require(type(glibc) is list and len(glibc) == 2 and all(type(n) is int and n >= 0 for n in glibc)
            and glibc[0] == 2, "CT1_RUNTIME_GLIBC_LOCK")
    return raw, lock


def read_input(mount, repo):
    raw, lock = read_lock(repo)
    snapshot_stat(mount, directory=True)
    inventory = set()
    for path in mount.iterdir():
        require(path.name in (MARKER, TRANSPORT), "CT1_RUNTIME_INPUT_INVENTORY")
        inventory.add(path.name)
    require(inventory == {MARKER, TRANSPORT}, "CT1_RUNTIME_INPUT_INVENTORY")
    marker, transport = mount / MARKER, mount / TRANSPORT
    require(snapshot_stat(marker).st_size == len(raw) and marker.read_bytes() == raw, "CT1_RUNTIME_INPUT_LOCK")
    require(snapshot_stat(transport).st_size == lock["transport_bytes"], "CT1_RUNTIME_TRANSPORT_SIZE")
    return transport, lock


def require_abi(lock):
    require(platform.system() == "Linux" and platform.machine() == "x86_64", "CT1_RUNTIME_HOST_ABI")
    version = re.fullmatch(r"glibc (\d+)\.(\d+)(?:\.\d+)?", os.confstr("CS_GNU_LIBC_VERSION") or "")
    require(version is not None and tuple(map(int, version.groups())) >= tuple(lock["glibc_min"]),
            "CT1_RUNTIME_HOST_ABI")
    return tuple(map(int, version.groups()))


def restore(mount, repo, runtime):
    transport, lock = read_input(mount, repo)
    glibc = require_abi(lock)
    with transport.open("rb") as stream:
        encoded = stream.read(lock["transport_bytes"] + 1)
    require(len(encoded) == lock["transport_bytes"] and sha256(encoded).hexdigest() == lock["transport_sha256"],
            "CT1_RUNTIME_TRANSPORT_SHA")
    try:
        decoded = base64.b64decode(encoded, validate=True)
    except binascii.Error as error:
        raise ValueError("CT1_RUNTIME_TRANSPORT_ENCODING") from error
    require(len(decoded) == lock["archive_bytes"] and sha256(decoded).hexdigest() == lock["archive_sha256"],
            "CT1_RUNTIME_ARCHIVE_SHA")
    archive = runtime / "prebuilt-runtime.tar.gz"
    write_bytes(archive, decoded)
    prefix = runtime / "cpython"
    provision.extract_source(archive, prefix)
    interpreter = prefix / "bin/python3.12"
    snapshot_stat(interpreter)
    require(os.access(interpreter, os.X_OK), "CT1_RUNTIME_INTERPRETER")
    return interpreter, {**lock, "host_glibc": glibc}
