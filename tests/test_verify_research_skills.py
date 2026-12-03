"""Reject changed payloads/locks and unreviewed extra executables."""
import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("verifier",ROOT/"scripts/verify_research_skills.py")
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

class SkillIntegrity(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        shutil.copytree(ROOT/".agents",self.root/".agents")
        (self.root/"docs/research").mkdir(parents=True)
        for name in ("research_skills.lock.json","thesis_writing_skills.lock.json"):
            shutil.copyfile(ROOT/"docs/research"/name,self.root/"docs/research"/name)
        shutil.copyfile(ROOT/"AGENTS.md",self.root/"AGENTS.md")

    def test_current_and_legacy_bundle(self):
        r=mod.verify(self.root);self.assertEqual((r["skills"],r["files"]),(11,22))
        (self.root/"docs/research/thesis_writing_skills.lock.json").unlink()
        shutil.rmtree(self.root/".agents/skills/safeshift-latex-writing")
        with self.assertRaisesRegex(ValueError, "extension lock"):
            mod.verify(self.root)
        r=mod.verify(self.root,legacy_only=True);self.assertEqual((r["skills"],r["payload_bytes"]),(10,35138))

    def test_changed_legacy_or_candidate_rejected(self):
        for name in ("safeshift-citation-management","safeshift-latex-writing"):
            p=self.root/".agents/skills"/name/"SKILL.md";original=p.read_bytes()
            p.write_bytes(original+b"x")
            with self.assertRaises(ValueError):mod.verify(self.root)
            p.write_bytes(original)
        p=self.root/"docs/research/thesis_writing_skills.lock.json"
        p.write_bytes(p.read_bytes()+b" ")
        with self.assertRaises(ValueError):mod.verify(self.root)

    def test_extra_executable_or_missing_license_rejected(self):
        p=self.root/".agents/skills/safeshift-latex-writing/run.py";p.write_text("pass")
        with self.assertRaises(ValueError):mod.verify(self.root)
        p.unlink();(p.parent/"LICENSE").unlink()
        with self.assertRaises(ValueError):mod.verify(self.root)

    def test_symlink_rejected_when_supported(self):
        p=self.root/".agents/skills/safeshift-latex-writing/SKILL.md"
        target=self.root/"original.md";target.write_bytes(p.read_bytes());p.unlink()
        try:p.symlink_to(target)
        except OSError as exc:self.skipTest(str(exc))
        with self.assertRaises(ValueError):mod.verify(self.root)

    def test_optimized_python_still_rejects_tamper(self):
        p=self.root/".agents/skills/safeshift-latex-writing/LICENSE";p.write_bytes(p.read_bytes()+b"x")
        code="import importlib.util,sys;from pathlib import Path;s=importlib.util.spec_from_file_location('v',sys.argv[1]);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);m.verify(Path(sys.argv[2]))"
        proc=subprocess.run([sys.executable,"-B","-O","-c",code,str(ROOT/"scripts/verify_research_skills.py"),str(self.root)],capture_output=True,text=True)
        self.assertNotEqual(proc.returncode,0);self.assertIn("Changed payload",proc.stderr)
