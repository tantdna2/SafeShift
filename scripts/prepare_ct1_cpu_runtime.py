"""Prepare an opaque private CT1 interpreter Input locally. No provider calls."""

from argparse import ArgumentParser
import base64
from hashlib import sha256
from pathlib import Path
import re

from safeshift.candidates.source import ROOT, require, snapshot_stat
from safeshift.data.saved_reports import json_bytes
from safeshift import ct1_prebuilt
from safeshift.fulltrain import qwen
from safeshift.pilot.artifacts import write_bytes


BASE = "242cd8898b33ea806ef5f13b1076ed7c76f9f989d18384452f7166692438ff1a"


def prepare(archive, elf_report, output):
    require(0 < snapshot_stat(archive).st_size <= ct1_prebuilt.ARCHIVE_LIMIT, "CT1_RUNTIME_ARCHIVE_SIZE")
    binary = archive.read_bytes()
    require(0 < len(binary) <= ct1_prebuilt.ARCHIVE_LIMIT, "CT1_RUNTIME_ARCHIVE_SIZE")
    report = elf_report.read_text(encoding="utf-8")
    versions = [tuple(map(int, match)) for match in re.findall(r"\bGLIBC_(\d+)\.(\d+)", report)]
    require(versions and (2, 17) <= max(versions) <= (2, 35), "CT1_RUNTIME_ELF_GLIBC")
    transport = base64.b64encode(binary)
    pin = qwen.reference(ROOT)
    descriptor = {
        "schema": ct1_prebuilt.SCHEMA, "python": pin["software"]["python"], "zlib": pin["software"]["zlib"],
        "python_source_sha256": pin["python_source"]["sha256"], "zlib_source_sha256": pin["zlib_source"]["sha256"],
        "base_image_sha256": BASE, "glibc_min": list(max(versions)),
        "archive_sha256": sha256(binary).hexdigest(), "archive_bytes": len(binary),
        "transport_sha256": sha256(transport).hexdigest(), "transport_bytes": len(transport),
    }
    output.mkdir(exist_ok=False)
    write_bytes(output / ct1_prebuilt.MARKER, json_bytes(descriptor))
    write_bytes(output / ct1_prebuilt.TRANSPORT, transport)
    print(json_bytes(descriptor).decode("utf-8").strip())


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--elf-report", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    prepare(args.archive, args.elf_report, args.output)


if __name__ == "__main__":
    main()
