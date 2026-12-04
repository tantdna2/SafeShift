"""Materialize the approved archived files and verified generated longtable on D."""
from pathlib import Path
import hashlib
import json
import os
import tarfile

from build_latex import default_allowed_output_roots
root = default_allowed_output_roots()[-1] / "thesis-writing-setup/hcmus-finalization"
lock = json.loads(Path("report/hcmus.lock.json").read_text(encoding="utf-8"))
if os.name == "nt" and root.drive.upper() != "D:":
    raise SystemExit("Expected finalization root on D")
out = root / "dependencies/overlay-4.25"
names = {
    "natbib": ["tex/latex/natbib/natbib.sty", "bibtex/bst/natbib/unsrtnat.bst"],
    "bookmark": ["tex/latex/bookmark/bookmark.sty", "tex/latex/bookmark/bkm-dvipdfm.def"],
}
payload = {}
for pkg, files in names.items():
    meta = lock["archives"]["packages"][pkg]
    archive = root / "dependencies" / f"{pkg}.r{meta['revision']}.tar.xz"
    data = archive.read_bytes()
    if hashlib.sha512(data).hexdigest() != meta["containerchecksum"]:
        raise SystemExit(f"Archive integrity failure: {archive}")
    with tarfile.open(archive) as tar:
        for member in files:
            item = tar.getmember(member)
            if not item.isfile():
                raise SystemExit(f"Unexpected archive member: {member}")
            name = Path(member).name
            payload[name] = tar.extractfile(item).read()
            if hashlib.sha256(payload[name]).hexdigest() != lock["overlay_sha256"][name]:
                raise SystemExit(f"Member integrity failure: {name}")
sty = root / "dependencies/longtable-4.25-generation/longtable.sty"
payload[sty.name] = sty.read_bytes()
if hashlib.sha256(payload[sty.name]).hexdigest() != lock["overlay_sha256"][sty.name]:
    raise SystemExit("Generated longtable digest mismatch")
if out.resolve() != out or out.drive.upper() != "D:":
    raise SystemExit("Unsafe overlay destination")
out.mkdir(exist_ok=False)
for name, data in payload.items():
    with (out / name).open("xb") as dest:
        dest.write(data)
