"""Unit tests for SafeShift thesis report management and guarded LaTeX build runner."""

from __future__ import annotations

import importlib.util
import json
import subprocess
from unittest.mock import patch
import os
import re
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = REPO_ROOT / "report"
BUILD_SCRIPT = REPORT_DIR / "scripts" / "build_latex.py"

EXPECTED_COMMON_FLAGS = (
    "--miktex-disable-installer",
    "--miktex-disable-maintenance",
    "--miktex-disable-diagnose",
)


def load_build_module():
    spec = importlib.util.spec_from_file_location("safeshift_build_latex", BUILD_SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestThesisReportStructure(unittest.TestCase):
    def test_required_management_docs_exist(self) -> None:
        required = [
            "README.md",
            "STYLE_GUIDE.md",
            "GLOSSARY.md",
            "THESIS_OUTLINE.md",
            "CLAIM_EVIDENCE.md",
            "CITATION_LEDGER.md",
            "NUMBERS_LEDGER.md",
            "AI_USE_LOG.md",
            "BUILD.md",
            "REVIEW_CHECKLIST.md",
            "main.tex",
            "references.bib",
            "format/preamble.tex",
            "fixtures/synthetic_thesis_fixture.tex",
            "fixtures/synthetic_refs.bib",
            "scripts/build_latex.py",
            "scripts/build_latex.ps1",
        ]
        for rel in required:
            self.assertTrue((REPORT_DIR / rel).is_file(), f"Missing report file: {rel}")

    def test_seven_placeholder_chapters_exist(self) -> None:
        for idx in range(1, 8):
            ch_path = REPORT_DIR / "chapters" / f"ch0{idx}.tex"
            self.assertTrue(ch_path.is_file(), f"Missing chapter placeholder: {ch_path}")
            content = ch_path.read_text(encoding="utf-8")
            self.assertIn("OWNER_CONTENT_PLACEHOLDER", content)

    def test_no_binary_pdfs_committed_under_report(self) -> None:
        pdfs = list(REPORT_DIR.rglob("*.pdf"))
        self.assertEqual(pdfs, [], f"Binary PDFs must not reside under report/: {pdfs}")

    def test_preamble_does_not_hand_patch_upstream_longtable(self) -> None:
        preamble = (REPORT_DIR / "format" / "preamble.tex").read_text(encoding="utf-8")
        self.assertNotIn("\\patchcmd", preamble)
        self.assertNotIn("\\LT@output", preamble)

    def test_synthetic_fixture_clearly_marked_fictional_and_no_fake_doi(self) -> None:
        tex_text = (REPORT_DIR / "fixtures" / "synthetic_thesis_fixture.tex").read_text(encoding="utf-8")
        bib_text = (REPORT_DIR / "fixtures" / "synthetic_refs.bib").read_text(encoding="utf-8")
        self.assertIn("DỮ LIỆU HƯ CẤU", tex_text)
        self.assertIn("KHÔNG PHẢI KẾT QUẢ", tex_text)
        self.assertIn("SYNTHETIC TEST REFERENCE", bib_text)
        self.assertIsNone(
            re.search(r"^\s*doi\s*=", bib_text, flags=re.IGNORECASE | re.MULTILINE),
            "Synthetic bibliography must not define a fake DOI field.",
        )

    def test_shared_code_and_tex_have_no_hardcoded_machine_paths(self) -> None:
        targets = [
            REPORT_DIR / "main.tex",
            REPORT_DIR / "format" / "preamble.tex",
            REPORT_DIR / "fixtures" / "synthetic_thesis_fixture.tex",
            REPORT_DIR / "scripts" / "build_latex.py",
            REPORT_DIR / "scripts" / "build_latex.ps1",
        ]
        abs_win = re.compile(r"(?<![A-Za-z])[A-Za-z]:(?:\\(?![sSdDwWbBnrt])|/)")
        for path in targets:
            text = path.read_text(encoding="utf-8")
            self.assertIsNone(
                abs_win.search(text),
                f"Shared file {path.relative_to(REPO_ROOT)} contains hardcoded Windows drive path.",
            )


class TestGuardedMiKTeXRunner(unittest.TestCase):
    def setUp(self) -> None:
        self.mod = load_build_module()

    def test_hcmus_core_payload_matches_upstream_lock(self):
        pins = json.loads((REPORT_DIR / "hcmus.lock.json").read_text(encoding="utf8"))
        for name in ("thesis.cls", "style.tex", "cover.tex", "commands.tex", "frontmatter/title-page.tex"):
            self.assertEqual(self.mod.sha256_file(REPORT_DIR / name), pins["template_sha256"][name])
        self.assertEqual(self.mod.sha256_file(REPORT_DIR / "HCMUS-LICENSE"), pins["template_sha256"]["LICENSE"])
        self.assertFalse((REPORT_DIR / "logo/logo_maths.png").exists())

    def test_hcmus_entrypoints_use_intended_template_and_fixture(self):
        main = (REPORT_DIR / "main.tex").read_text(encoding="utf8")
        fixture = (REPORT_DIR / "fixtures/synthetic_thesis_fixture.tex").read_text(encoding="utf8")
        self.assertIn(r"\documentclass{thesis}", main)
        self.assertIn(r"\input{frontmatter/abstract-en}", main.split(r"\begin{document}")[1].splitlines())
        self.assertIn("KHOA TOÁN - TIN", main)
        self.assertIn("NGÀNH KHOA HỌC DỮ LIỆU", main)
        self.assertNotIn("=v4.13", fixture)
        self.assertIn("longtable.sty", json.loads((REPORT_DIR / "hcmus.lock.json").read_text())["overlay_sha256"])
        self.assertEqual(re.findall(r"SYN-CASE-(\d{3})", fixture), [f"{i:03}" for i in range(1, 47)])
        self.assertIn(r"\endhead", fixture)
        self.assertIn(r"\endfoot", fixture)
        self.assertIn(r"\usepackage[chapter]{algorithm}", fixture)

    def test_confirmed_cover_metadata_and_absence_of_draft_note(self):
        main = (REPORT_DIR / "main.tex").read_text(encoding="utf8")
        self.assertIn(r"Nguyễn Anh Tấn -- 23280083 \\ Trần Quốc Đạt -- 23280045", main)
        self.assertIn("supervisor={TS. Trần Anh Tuấn}", main)
        self.assertIn("year={2027}", main)
        self.assertIn("degree={Cử nhân chương trình chuẩn}", main)
        self.assertNotIn("Ghi chú bản nháp", main)
        self.assertNotIn(r"\citep{hcmusTemplate}", main)
        self.assertIn(r"\input{frontmatter/title-page}" + "\n" + r"\input{frontmatter/declaration}", main)

    def test_figure_derivation_is_explicit_and_keeps_original(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            relative = Path("figures/MOA_anova.pdf")
            source = root / "upstream/template" / relative
            source.parent.mkdir(parents=True)
            source.write_bytes(b"synthetic original")
            (root / "hcmus.lock.json").write_text(json.dumps({
                "template_sha256": {relative.as_posix(): self.mod.sha256_file(source)},
                "overlay_sha256": {}, "sample_figure_repair": {}}))
            for repaired in (False, True):
                output = root / str(repaired)
                output.mkdir()
                with patch.object(self.mod, "embed_sample_font", return_value=(b"derived", {})) as embed:
                    self.mod.stage_hcmus_inputs(root, root, output, root / "main.tex", True, repaired)
                    self.assertEqual(embed.call_count, int(repaired))
                self.assertEqual((output / "source" / relative).read_bytes(),
                                 b"derived" if repaired else b"synthetic original")
                self.assertEqual((output / "figure_repair.json").exists(), repaired)
                self.assertEqual(source.read_bytes(), b"synthetic original")

    def test_staging_rejects_tampered_upstream_before_launch(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            checkout = root / "upstream/template"
            checkout.mkdir(parents=True)
            (checkout / "main.tex").write_text("substituted")
            stage = root / "run"
            stage.mkdir()
            # Use one known bad SHA to exercise the actual pre-build copy.
            (root / "hcmus.lock.json").write_text(json.dumps({
                "template_sha256": {"main.tex": "0" * 64}, "overlay_sha256": {}}))
            with self.assertRaisesRegex(ValueError, "digest mismatch"), patch.object(subprocess, "run") as child:
                self.mod.stage_hcmus_inputs(root, root, stage, root / "main.tex", True)
            child.assert_not_called()

    def test_staging_rejects_parent_path_in_lock(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            stage = root / "run"
            stage.mkdir()
            (root / "hcmus.lock.json").write_text(json.dumps({
                "template_sha256": {"../escaped.tex": "0" * 64}, "overlay_sha256": {}}))
            with self.assertRaisesRegex(ValueError, "Unsafe manifest path"):
                self.mod.stage_hcmus_inputs(root, root, stage, root / "main.tex", True)
            self.assertFalse((stage / "escaped.tex").exists())

    def test_guard_source_commit_is_pinned_40_char_hex(self) -> None:
        self.assertRegex(self.mod.MIKTEX_GUARD_SOURCE_COMMIT, r"^[0-9a-f]{40}$")
        self.assertIn(self.mod.MIKTEX_GUARD_SOURCE_COMMIT, self.mod.MIKTEX_GUARD_SOURCE_REF)

    def test_probe_command_carries_all_three_common_miktex_flags(self) -> None:
        cmd = self.mod.build_miktex_probe_command(Path("xelatex.exe"))
        self.assertEqual(cmd[1:4], list(EXPECTED_COMMON_FLAGS))
        self.assertEqual(cmd[-1], "--version")

    def test_init_fmt_command_carries_all_guards_offline(self) -> None:
        cmd = self.mod.build_miktex_init_fmt_command(
            engine_path=Path("xelatex.exe"),
            fmt_name="xelatex",
            ini_name="xelatex.ini",
            fmt_output_dir=Path("out/_miktex/data/miktex/data/le/xetex"),
        )
        self.assertEqual(cmd[1:4], list(EXPECTED_COMMON_FLAGS))
        self.assertIn("--disable-installer", cmd)
        self.assertIn("--disable-write18", cmd)
        self.assertIn("-initialize", cmd)

    def test_engine_command_enforces_common_flags_extra_flags_and_guarded_dvipdfmx(self) -> None:
        cmd = self.mod.build_engine_command(
            engine_path=Path("xelatex.exe"),
            source_tex=Path("synthetic_thesis_fixture.tex"),
            aux_dir=Path("out/aux"),
            output_dir=Path("out"),
            toolchain="miktex",
            engine_name="xelatex",
        )
        self.assertEqual(cmd[1:4], list(EXPECTED_COMMON_FLAGS))
        self.assertIn("--disable-installer", cmd)
        self.assertIn("--disable-write18", cmd)
        driver_args = [a for a in cmd if a.startswith("-output-driver=")]
        self.assertEqual(len(driver_args), 1)
        for flag in EXPECTED_COMMON_FLAGS:
            self.assertIn(flag, driver_args[0])
        spaced_bin = (REPO_ROOT / "bin with spaces").resolve()
        quoted = self.mod.build_engine_command(
            spaced_bin / "xelatex.exe", Path("main.tex"), Path("aux"), Path("out"), "miktex")
        self.assertIn(f'-output-driver="{spaced_bin.as_posix()}/miktex-dvipdfmx.exe" ', quoted[-2])


    def test_bibtex_command_carries_all_three_common_flags_and_disable_installer(self) -> None:
        cmd = self.mod.build_bibtex_command(Path("bibtex.exe"), "job", toolchain="miktex")
        self.assertEqual(cmd[1:4], list(EXPECTED_COMMON_FLAGS))
        self.assertIn("--disable-installer", cmd)

    def test_fail_closed_for_unknown_toolchain_and_unsafe_probe_omission(self) -> None:
        with self.assertRaises(ValueError):
            self.mod.build_engine_command(
                Path("xelatex"), Path("a.tex"), Path("aux"), Path("out"), toolchain="unknown"
            )
        with self.assertRaises(ValueError):
            self.mod.build_bibtex_command(Path("bibtex"), "job", toolchain="unknown")

        src = BUILD_SCRIPT.read_text(encoding="utf-8")
        self.assertNotIn('[str(engine_path), "--version"]', src)

    def test_d_root_escape_and_nonempty_output_refused(self) -> None:
        allowed = [Path("D:/SafeShift/data/processed")]
        if os.name == "nt":
            c_errs = self.mod.validate_output_and_scratch_paths(
                output_dir=Path("C:/Temp/safeshift-out"),
                scratch_dir=Path("C:/Temp/safeshift-out/_tmp"),
                allowed_roots=allowed,
                require_drive_d_on_windows=True,
            )
            self.assertTrue(any("must be on drive D" in e for e in c_errs))

        escape_errs = self.mod.validate_output_and_scratch_paths(
            output_dir=REPO_ROOT / "report" / "bad-out",
            scratch_dir=REPO_ROOT / "report" / "bad-out" / "_tmp",
            allowed_roots=allowed,
            require_drive_d_on_windows=False,
        )
        self.assertTrue(any("escapes allowed project scratch roots" in e for e in escape_errs))

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            nonempty = td_path / "run-01"
            nonempty.mkdir()
            (nonempty / "existing.txt").write_text("keep", encoding="utf-8")
            ne_errs = self.mod.validate_output_and_scratch_paths(
                output_dir=nonempty,
                scratch_dir=nonempty / "_tmp",
                allowed_roots=[td_path],
                require_drive_d_on_windows=False,
            )
            self.assertTrue(any("non-empty" in e for e in ne_errs))

            fresh = td_path / "run-02"
            ok_errs = self.mod.validate_output_and_scratch_paths(
                output_dir=fresh,
                scratch_dir=fresh / "_tmp",
                allowed_roots=[td_path],
                require_drive_d_on_windows=False,
            )
            self.assertEqual(ok_errs, [])

    def test_isolated_env_pins_all_miktex_d_roots_and_empty_repo(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            out_dir = base / "run-01"
            tmp_dir = out_dir / "_tmp"
            fake_install = base / "Latexx"
            (fake_install / "fonts" / "opentype").mkdir(parents=True)
            sandbox = self.mod.prepare_miktex_d_sandbox(out_dir, tmp_dir, fake_install)
            env = self.mod.make_isolated_env(
                sandbox, fake_install, Path("report/fixtures"), Path("report"), tex_bin=base / "bin"
            )
            self.assertEqual(env["PATH"], str(base / "bin"))
            self.assertEqual(env["TEMP"], str(tmp_dir))
            self.assertEqual(env["TMP"], str(tmp_dir))
            self.assertEqual(env["TMPDIR"], str(tmp_dir))
            self.assertEqual(env["MIKTEX_USERCONFIG"], str(sandbox["user_config"]))
            self.assertEqual(env["MIKTEX_USERDATA"], str(sandbox["user_data"]))
            self.assertEqual(env["MIKTEX_USERINSTALL"], str(sandbox["user_install"]))
            self.assertEqual(env["MIKTEX_COMMONINSTALL"], str(fake_install))
            self.assertEqual(env["MIKTEX_USERROOTS"], str(fake_install))
            self.assertEqual(env["MIKTEX_REPOSITORY"], str(sandbox["empty_repo"]))
            self.assertTrue(sandbox["fonts_conf"].is_file())
            self.assertFalse(sandbox["fonts_conf"].read_bytes().startswith(b"\xef\xbb\xbf"))

    def test_maintenance_and_installer_log_detection(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            step_logs = base / "logs"
            miktex_logs = base / "miktex_logs"
            step_logs.mkdir()
            miktex_logs.mkdir()

            (step_logs / "engine_pass_1.stdout.log").write_text(
                "Normal line\nDownloading https://ctan.example/pkg.tar.lzma\n", encoding="utf-8"
            )
            (miktex_logs / "miktex.log").write_text(
                "INFO miktex - start process: miktex --enable-installer --quiet fndb refresh\n"
                "INFO miktex - Installing package foo\n",
                encoding="utf-8",
            )
            tex_log = base / "job.log"
            tex_log.write_text("Package note: ok\nInstalling package bar...\n", encoding="utf-8")

            audit = self.mod.scan_child_logs_for_violations(step_logs, miktex_logs, tex_log, None)
            self.assertEqual(audit["scanned_file_count"], 3)
            self.assertGreaterEqual(audit["violation_count"], 4)
            cats = {v["category"] for v in audit["violations"]}
            self.assertIn("child_stdio", cats)
            self.assertIn("miktex_app_log", cats)
            self.assertIn("tex_log", cats)

    def test_ignored_error_returns_blocked_and_never_passes(self) -> None:
        clean_log = {
            "fatal_error_count": 0,
            "ignored_error_count": 0,
            "undefined_reference_count": 0,
            "undefined_citation_count": 0,
            "missing_character_count": 0,
            "overfull_hbox_count": 0,
        }
        clean_audit = {"violation_count": 0}
        tech_ok, _ = self.mod.evaluate_technical_build_status(True, True, clean_log, clean_audit, True, False)
        self.assertEqual(tech_ok, "TECH_BUILD_PASS")

        with_ignored = dict(clean_log, ignored_error_count=1)
        tech_blocked, reasons = self.mod.evaluate_technical_build_status(True, True, with_ignored, clean_audit, True, False)
        self.assertEqual(tech_blocked, "BLOCKED_IGNORED_TEX_ERROR")
        self.assertTrue(reasons)

        final_st, ok = self.mod.evaluate_final_status(tech_blocked, "AUTOMATED_QA_PASS", qa_requested=True)
        self.assertEqual(final_st, "BLOCKED_IGNORED_TEX_ERROR")
        self.assertFalse(ok)

    def test_bin_never_falls_back_to_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            binary_dir = root / "miktex/bin/x64"
            binary_dir.mkdir(parents=True)
            (root / "tex").mkdir()
            for name in ("xelatex.exe", "miktex-dvipdfmx.exe"):
                (binary_dir / name).touch()
            (root / "bibtex.exe").touch()
            with patch.dict(os.environ, PATH=str(root), SAFESHIFT_TEX_BIN=str(root)):
                with self.assertRaisesRegex(ValueError, "bibtex.exe"):
                    self.mod.resolve_miktex_bin(binary_dir, True)
            if os.name == "nt":
                with self.assertRaisesRegex(ValueError, "drive D"):
                    self.mod.resolve_miktex_bin(Path("C:/outside"), False)

    def test_unsupported_engines_rejected_before_subprocess(self):
        for engine in ("pdflatex", "lualatex"):
            with self.assertRaises(SystemExit), patch.object(subprocess, "run") as run:
                self.mod.main(["--engine", engine])
            run.assert_not_called()

    def test_existing_empty_output_and_shared_tmp_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            existing = root / "empty"
            existing.mkdir()
            self.assertTrue(self.mod.validate_output_and_scratch_paths(existing, existing / "_tmp", [root]))
            self.assertTrue(self.mod.validate_output_and_scratch_paths(root / "new", existing, [root]))

    def test_output_claim_lost_after_preflight(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / "run"
            original_mkdir = Path.mkdir

            def mkdir_with_race(path, *args, **kwargs):
                if path == out:
                    original_mkdir(path)
                    (path / "evidence").write_bytes(b"original")
                return original_mkdir(path, *args, **kwargs)

            with (patch.object(self.mod, "default_allowed_output_roots", return_value=[root]),
                  patch.object(self.mod, "resolve_miktex_bin", return_value=(root, root)),
                  patch.object(Path, "mkdir", mkdir_with_race),
                  patch.object(subprocess, "run") as run):
                self.assertEqual(self.mod.main(["--output-dir", str(out)]), 4)
                run.assert_not_called()
            self.assertEqual(list(out.iterdir()), [out / "evidence"])
            self.assertEqual((out / "evidence").read_bytes(), b"original")

    def test_source_outside_report_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            outside = Path(tmp) / "outside.tex"
            outside.write_text("fixture")
            with patch.object(subprocess, "run") as run:
                self.assertEqual(self.mod.main(["--source", str(outside)]), 2)
                run.assert_not_called()

    def test_synthetic_guarded_sequence(self):
        for scenario, terminal in [
            ("timeout", "probe_engine_version"), ("launch", "probe_engine_version"),
            ("format", "init_xelatex_fmt_offline"), ("early", "engine_pass_1"),
            ("violation", "engine_pass_1"), ("final rerun", "engine_pass_3"),
            ("changed source", "engine_pass_3"), ("clean", "engine_pass_3"),
        ]:
            with self.subTest(scenario=scenario), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                report = root / "report"
                report.mkdir()
                source = report / "entry.tex"
                source.write_text("fixture")
                out = root / "data/processed/run"
                binary = root / "miktex/bin/x64"
                binary.mkdir(parents=True)
                (root / "tex").mkdir()
                for name in ("xelatex.exe", "miktex-dvipdfmx.exe"):
                    (binary / name).touch()

                def simulate(command, *, cwd, stdout, stderr, **kwargs):
                    label = Path(stdout.name).name.split(".")[0]
                    if label == "probe_engine_version":
                        stdout.write(b"MiKTeX-XeTeX mock")
                        stderr.write(b"captured stderr")
                        if scenario == "timeout":
                            raise subprocess.TimeoutExpired(command, 30)
                        if scenario == "launch":
                            raise OSError("process creation failed")
                    elif label.startswith("init_"):
                        fmt = out / "_miktex/data/miktex/data/le/xetex"
                        (fmt / "xelatex.log").write_text("ignored error: test" if scenario == "format" else "ok")
                        (fmt / "xelatex.fmt").touch()
                    else:
                        final = label == "engine_pass_3"
                        diag = "Rerun to get cross-references right."
                        if scenario == "early":
                            diag = "ignored error: test"
                        elif scenario == "violation":
                            stderr.write(b"installing package example")
                        elif final and scenario != "final rerun":
                            diag = "done"
                        (out / "aux/entry.log").write_text(diag)
                        if final:
                            (out / "entry.pdf").touch()
                            if scenario == "changed source":
                                source.write_text("changed")
                    return subprocess.CompletedProcess(command, 0)

                with patch.object(self.mod, "REPO_ROOT", root), patch.object(subprocess, "run", side_effect=simulate):
                    result = self.mod.main(["--source", str(source), "--tex-bin", str(binary),
                                            "--output-dir", str(out), "--bib-backend", "none"])
                receipt = json.loads((out / "build_receipt.json").read_text(encoding="utf8"))
                self.assertEqual(result, 0 if scenario == "clean" else 1)
                last = receipt["steps"][-1]
                self.assertEqual(last["step"], terminal)
                if scenario in ("early", "format"):
                    self.assertEqual(receipt["status"], "BLOCKED_IGNORED_TEX_ERROR")
                    self.assertTrue(last["ignored_error_files"])
                if scenario == "timeout":
                    self.assertIn("TimeoutExpired", last["error"])
                    self.assertEqual(Path(last["stderr_log"]).read_bytes(), b"captured stderr")
                if scenario == "final rerun":
                    self.assertIn("final pass requested a rerun", receipt["technical_build_reasons"])

    def test_requested_qa_failures_gate_final_status(self) -> None:
        good_qa = {
            "pdf_exists": True,
            "page_count": 11,
            "rendered_page_count": 11,
            "fonts_summary": {"font_count": 15, "all_embedded": True},
            "unresolved_question_marks_in_text": False,
            "vietnamese_probe_hits": dict.fromkeys(self.mod.CORE_VIETNAMESE_PROBES, True),
        }
        qa_st, failures = self.mod.evaluate_automated_qa_status(good_qa)
        self.assertEqual(qa_st, "AUTOMATED_QA_PASS")
        self.assertEqual(failures, [])
        self.assertEqual(
            self.mod.evaluate_final_status("TECH_BUILD_PASS", qa_st, qa_requested=True),
            ("BUILD_AND_QA_PASS", True),
        )

        # Missing Vietnamese probe must fail QA and block final PASS
        bad_probe = dict(good_qa, vietnamese_probe_hits={"Mục lục": True, "ă â đ ê ô ơ ư": False})
        qa_st2, failures2 = self.mod.evaluate_automated_qa_status(bad_probe)
        self.assertEqual(qa_st2, "AUTOMATED_QA_FAIL")
        self.assertTrue(any("Vietnamese probes" in f for f in failures2))
        self.assertEqual(
            self.mod.evaluate_final_status("TECH_BUILD_PASS", qa_st2, qa_requested=True),
            ("QA_FAIL", False),
        )

        for incomplete in ({}, {"Mục lục": True}):
            status, _ = self.mod.evaluate_automated_qa_status(dict(good_qa, vietnamese_probe_hits=incomplete))
            self.assertEqual(status, "AUTOMATED_QA_FAIL")

        # Missing embedded font must fail QA
        bad_font = dict(good_qa, fonts_summary={"font_count": 15, "all_embedded": False})
        qa_st3, _ = self.mod.evaluate_automated_qa_status(bad_font)
        self.assertEqual(qa_st3, "AUTOMATED_QA_FAIL")
        self.assertEqual(
            self.mod.evaluate_final_status("TECH_BUILD_PASS", qa_st3, qa_requested=True),
            ("QA_FAIL", False),
        )

        # Render count mismatch must fail QA
        bad_render = dict(good_qa, rendered_page_count=10)
        qa_st4, _ = self.mod.evaluate_automated_qa_status(bad_render)
        self.assertEqual(qa_st4, "AUTOMATED_QA_FAIL")
        self.assertEqual(
            self.mod.evaluate_final_status("TECH_BUILD_PASS", qa_st4, qa_requested=True),
            ("QA_FAIL", False),
        )


if __name__ == "__main__":
    unittest.main()
