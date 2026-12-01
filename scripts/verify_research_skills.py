"""Verify the pinned guidance-only research skill payload; stdlib, no network."""
from __future__ import annotations

import hashlib
import json
import re
import stat
from pathlib import Path


def check_plain(path: Path) -> None:
    assert not path.is_symlink(), f"Symlink disallowed: {path}"
    attrs = getattr(path.stat(), "st_file_attributes", 0)
    assert not attrs & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400), path


def verify(root: Path) -> dict:
    root = root.resolve()
    lock = json.loads((root / "docs/research/research_skills.lock.json").read_text(encoding="utf-8"))
    assert lock["schema_version"] == 1
    assert lock["bundle_version"] == "1.0.0"
    entries = lock["skills"]
    names = {entry["name"] for entry in entries}
    assert len(entries) == len(names) == 10, "Expected ten unique skills"
    skill_root = root / ".agents/skills"
    check_plain(root / ".agents")
    check_plain(skill_root)
    assert {p.name for p in skill_root.iterdir()} == names
    total = 0
    for entry in entries:
        assert re.fullmatch(r"safeshift-[a-z-]+", entry["name"])
        assert re.fullmatch(r"[0-9a-f]{40}", entry["upstream_commit"])
        assert re.fullmatch(r"[0-9a-f]{64}", entry["upstream_skill_sha256"])
        assert entry["license"] == "MIT" and entry["local_version"] == "1.0.0"
        folder = skill_root / entry["name"]
        check_plain(folder)
        assert {p.name for p in folder.iterdir()} == {"SKILL.md", "LICENSE"}
        assert len(entry["files"]) == 2
        assert {f["path"] for f in entry["files"]} == {
            (folder / name).relative_to(root).as_posix() for name in ("SKILL.md", "LICENSE")
        }
        for record in entry["files"]:
            path = root / record["path"]
            assert path.resolve().is_relative_to(skill_root.resolve())
            check_plain(path)
            payload = path.read_bytes()
            payload.decode("utf-8")
            assert b"\r" not in payload, "Payload must match repository LF policy"
            assert len(payload) == record["bytes"], record["path"]
            assert hashlib.sha256(payload).hexdigest() == record["sha256"], record["path"]
            total += len(payload)
        text = (folder / "SKILL.md").read_text(encoding="utf-8")
        assert text.startswith("---\n")
        header = text.split("---", 2)[1]
        assert f"name: {entry['name']}\n" in header
        assert re.search(r"^description: \S", header, re.M)
        assert "```" not in text, "Guidance payload must not embed runnable blocks"
        assert "## SafeShift scope" in text
        assert "MIT License" in (folder / "LICENSE").read_text(encoding="utf-8")
    agents = (root / "AGENTS.md").read_bytes()
    assert len(agents) <= 20_000
    assert agents.decode("utf-8").rstrip().endswith(
        "Dấu kiểm cuối chỉ thị SafeShift — quyền chạy theo exact source và task."
    )
    return {"status": "PASS", "skills": len(entries), "files": 20,
            "payload_bytes": total, "agents_bytes": len(agents),
            "scope": "local payload integrity only; no scientific or upstream security certification"}


if __name__ == "__main__":
    print(json.dumps(verify(Path(__file__).resolve().parents[1]), ensure_ascii=True))
