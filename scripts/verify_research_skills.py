"""Verify pinned guidance payloads; stdlib, no network or installed-code execution."""
from __future__ import annotations
import argparse
import hashlib
import json
import re
import stat
from pathlib import Path

LEGACY_LOCK_SHA256 = "750d020d5d86a87530e27de7cdc31cbd6650fd70e06678d9cda5b572548fa237"
EXTENSION_LOCK_SHA256 = "a011e40d69670aa9a8adf783dfce77021cc2b6694a4228567a01c6f1bf4dcd8d"
SELECTED = {"safeshift-latex-writing"}

def require(ok, message):
    if not ok: raise ValueError(message)

def check_plain(path: Path, directory=None):
    require(not path.is_symlink(), f"Symlink disallowed: {path}")
    info=path.stat()
    require(not getattr(info,"st_file_attributes",0) & getattr(stat,"FILE_ATTRIBUTE_REPARSE_POINT",0x400), f"Reparse disallowed: {path}")
    if directory is not None:
        require(stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode),f"Wrong file type: {path}")

def unique_object(pairs):
    obj={}
    for key,value in pairs:
        require(key not in obj,f"Duplicate JSON key: {key}")
        obj[key]=value
    return obj

def read_lock(path,pin):
    check_plain(path,False)
    require(hashlib.sha256(path.read_bytes()).hexdigest()==pin,f"Unreviewed lock: {path}")
    return json.loads(path.read_text(encoding="utf-8"),object_pairs_hook=unique_object)

def verify(root: Path, *, legacy_only=False):
    root=root.resolve()
    for part in ("docs","docs/research",".agents",".agents/skills"):
        check_plain(root/part,True)
    legacy=read_lock(root/"docs/research/research_skills.lock.json",LEGACY_LOCK_SHA256)
    require(legacy["schema_version"]==1 and legacy["bundle_version"]=="1.0.0","Unexpected legacy schema")
    entries=legacy["skills"]
    legacy_names={e["name"] for e in entries}
    require(len(entries)==len(legacy_names)==10,"Expected original ten")
    ext_path=root/"docs/research/thesis_writing_skills.lock.json"
    if legacy_only:
        require(not ext_path.exists(), "Legacy mode requires an original-ten fixture")
    else:
        require(ext_path.is_file(), "Missing required extension lock")
        ext=read_lock(ext_path,EXTENSION_LOCK_SHA256)
        require(ext["schema_version"]==1 and ext["bundle_version"]=="1.1.0","Unexpected extension schema")
        require(ext["legacy_lock_sha256"]==LEGACY_LOCK_SHA256,"Legacy provenance changed")
        extra=ext["selected"]
        require(len(extra)==len(SELECTED) and {e["name"] for e in extra}==SELECTED,"Unreviewed selection")
        require(not SELECTED & legacy_names,"Legacy overwrite")
        entries=entries+extra
    skill_root=root/".agents/skills"
    require({p.name for p in skill_root.iterdir()}=={e["name"] for e in entries},"Unexpected/missing skill directory")
    total=files=0
    for entry in entries:
        name=entry["name"];old=name in legacy_names
        require(re.fullmatch(r"safeshift-[a-z-]+",name) is not None,"Invalid skill name")
        version=entry["local_version"] if old else entry["version"]
        require(version==("1.0.0" if old else "0.1.0") and entry["license"]=="MIT","Unreviewed version/license")
        if not old:
            require(len(entry["sources"])==2,"Expected two MIT sources")
            for source in entry["sources"]:
                require(source["license"]=="MIT" and re.fullmatch(r"[0-9a-f]{40}",source["commit"]),"Invalid source")
                paths=set()
                for record in source["files"]:
                    require(record["path"] not in paths,"Duplicate source record")
                    paths.add(record["path"])
                    require(re.fullmatch(r"[0-9a-f]{64}",record["sha256"]) and f"/blob/{source['commit']}/" in record["url"],"Unpinned source")
                require("LICENSE" in paths,"Source notice missing")
        folder=skill_root/name;check_plain(folder,True)
        require({p.name for p in folder.iterdir()}=={"SKILL.md","LICENSE"},f"Unexpected payload: {name}")
        records=entry["files"]
        expected={f".agents/skills/{name}/{leaf}" for leaf in ("SKILL.md","LICENSE")}
        require(len(records)==2 and {r["path"] for r in records}==expected,"Invalid payload paths")
        for record in records:
            # Exact allowlist rejects absolute/traversal/ADS/Windows aliases before open.
            path=root/record["path"];check_plain(path,False)
            data=path.read_bytes();data.decode("utf-8")
            require(not data.startswith(b"\xef\xbb\xbf") and b"\r" not in data,"Expected UTF-8 LF without BOM")
            require(len(data)==record["bytes"] and hashlib.sha256(data).hexdigest()==record["sha256"],f"Changed payload: {record['path']}")
            total+=len(data);files+=1
        text=(folder/"SKILL.md").read_text(encoding="utf-8")
        require(text.startswith("---\n"),"Missing frontmatter")
        header=text.split("---",2)[1]
        require(f"name: {name}\n" in header and re.search(r"^description: \S",header,re.M),"Invalid discovery metadata")
        require("```" not in text and "## SafeShift scope" in text,"Expected scoped guidance only")
        notice=(folder/"LICENSE").read_text(encoding="utf-8")
        require("MIT License" in notice,"MIT notice missing")
        if not old:
            require(notice.count("MIT License")==2 and "2026 AMICW" in notice and "awesome-latex-skills contributors" in notice,"Both upstream notices required")
    agents=(root/"AGENTS.md").read_bytes()
    require(len(agents)<=20000 and agents.decode("utf-8").rstrip().endswith("Dấu kiểm cuối chỉ thị SafeShift — quyền chạy theo exact source và task."),"AGENTS boundary/sentinel changed")
    return {"status":"PASS","skills":len(entries),"files":files,"payload_bytes":total,"legacy_skills":10,"legacy_files":20,"extension_skills":len(entries)-10,"agents_bytes":len(agents),"scope":"local payload integrity only; no scientific or upstream security certification"}

if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--legacy", action="store_true")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    print(json.dumps(verify(args.root, legacy_only=args.legacy),ensure_ascii=True))
