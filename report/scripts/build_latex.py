"""Guarded, reproducible LaTeX build and PyMuPDF PDF QA runner for SafeShift report/.

Design principles:
- Uses Python standard library for build orchestration and optional pre-installed
  PyMuPDF (`fitz`) for PDF inspection/rendering so NO MiKTeX Poppler wrappers
  (`pdftoppm`, `pdffonts`, `pdfinfo`, `pdftotext`, `chktex`) are invoked.
- Fail-closed toolchain verification: refuses unknown or unguarded toolchains
  instead of falling back to unguarded commands.
- Enforces MiKTeX common triple flags (`--miktex-disable-installer`,
  `--miktex-disable-maintenance`, `--miktex-disable-diagnose`, verified in
  MiKTeX/miktex commit 10f6b6ff48447dd84b51e65356892c76bd266d9c,
  `Libraries/MiKTeX/App/app.cpp` `ExamineArgs` lines 192-227) on EVERY MiKTeX
  executable call (probes, offline format init, engine passes, bibtex, and
  dvipdfmx output-driver), plus `--disable-installer --disable-write18` on TeX
  source-processing invocations (version probes use only the common flags).
- Isolates MiKTeX UserConfig/UserData/UserInstall/fontconfig cache, empty local
  MIKTEX_REPOSITORY barrier, TEMP/TMP/TMPDIR, aux files, full logs and PDF
  output under an allowed project scratch directory on drive D; refuses
  existing output directories.
- Captures FULL stdout/stderr for every child step and audits all child/MiKTeX
  logs for maintenance, downloader, installer or `--enable-installer` events.
- Treats `ignored error:` diagnostics as explicit `BLOCKED_IGNORED_TEX_ERROR`
  (never waives `ignored_error` to PASS).
- Separates technical build status, automated QA status (gated when `--qa` is
  requested), and human visual inspection status (`PENDING_MANUAL_INSPECTION`).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SOURCE = Path("report/fixtures/synthetic_thesis_fixture.tex")
DEFAULT_OUTPUT_DIR = Path("data/processed/thesis-build/run-new")

MIKTEX_COMMON_FLAGS: tuple[str, ...] = (
    "--miktex-disable-installer",
    "--miktex-disable-maintenance",
    "--miktex-disable-diagnose",
)

MIKTEX_ENGINE_EXTRA_FLAGS: tuple[str, ...] = (
    "--disable-installer",
    "--disable-write18",
)

MIKTEX_GUARD_SOURCE_COMMIT = "10f6b6ff48447dd84b51e65356892c76bd266d9c"
MIKTEX_GUARD_SOURCE_REF = (
    "MiKTeX/miktex commit 10f6b6ff48447dd84b51e65356892c76bd266d9c "
    "(2024-01-22T12:35:53Z), Libraries/MiKTeX/App/app.cpp ExamineArgs lines 192-227 "
    "(L204 --miktex-disable-installer, L212 --miktex-disable-maintenance, "
    "L220 --miktex-disable-diagnose): "
    "https://github.com/MiKTeX/miktex/blob/10f6b6ff48447dd84b51e65356892c76bd266d9c/"
    "Libraries/MiKTeX/App/app.cpp#L192-L227"
)

CORE_VIETNAMESE_PROBES: tuple[str, ...] = (
    "Mục lục",
    "Danh mục bảng",
    "Danh mục hình",
)

FULL_FIXTURE_VIETNAMESE_PROBES: tuple[str, ...] = (
    "ă â đ ê ô ơ ư",
    "Ă Â Đ Ê Ô Ơ Ư",
    "Mục lục",
    "Danh mục bảng",
    "Danh mục hình",
    "Tài liệu tham khảo",
)

C_WATCH_LIMITATION_NOTE = (
    "Best-effort file-count and latest-mtime heuristic on two known MiKTeX C-drive user "
    "directories only; NOT filesystem-wide proof, NOT OS read-only enforcement, and "
    "susceptible to unrelated concurrent writes or same-timestamp modifications."
)

# Patterns checked strictly against MiKTeX app logs and child stdout/stderr
CHILD_LOG_VIOLATION_PATTERNS: tuple[str, ...] = (
    "--enable-installer",
    "--miktex-enable-installer",
    "installing package",
    "going to install",
    "downloading ",
    "package-manifests",
    "miktex-update",
    "fndb refresh",
    "fontmaps configure",
    "miktex-makefmt",
    "formats build",
    "http://",
    "https://",
)

# Subset checked against TeX .log (avoids false positives on package banner URLs)
TEX_LOG_VIOLATION_PATTERNS: tuple[str, ...] = (
    "--enable-installer",
    "--miktex-enable-installer",
    "installing package",
    "going to install",
    "downloading ",
    "package-manifests",
)


def sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_path(path_arg: str, base: Path) -> Path:
    p = Path(path_arg)
    return (base / p).resolve()


def default_allowed_output_roots(repo_root: Path = REPO_ROOT) -> list[Path]:
    """Return allowed Git-ignored scratch roots (repo and parent SafeShift root if worktree)."""
    roots: list[Path] = [(repo_root / "data" / "processed").resolve()]
    parts_lower = [p.lower() for p in repo_root.parts]
    if ".worktrees" in parts_lower:
        idx = parts_lower.index(".worktrees")
        project_root = Path(*repo_root.parts[:idx])
        candidate = (project_root / "data" / "processed").resolve()
        if candidate not in roots:
            roots.append(candidate)
    return roots


def is_path_within(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def validate_output_and_scratch_paths(
    output_dir: Path,
    scratch_dir: Path,
    allowed_roots: list[Path],
    require_drive_d_on_windows: bool = True,
) -> list[str]:
    """Fail-closed validation of output and scratch locations."""
    errors: list[str] = []
    out_resolved = output_dir.resolve()
    scr_resolved = scratch_dir.resolve()

    for label, target in [("output_dir", out_resolved), ("scratch_dir", scr_resolved)]:
        if os.name == "nt" and require_drive_d_on_windows:
            if target.drive.upper() != "D:":
                errors.append(f"{label} must be on drive D: got {target}")
        if not any(is_path_within(target, root) for root in allowed_roots):
            roots_str = ", ".join(str(r) for r in allowed_roots)
            errors.append(f"{label} escapes allowed project scratch roots ({roots_str}): {target}")

    if out_resolved.exists():
        errors.append(f"output_dir already exists (empty or non-empty): {out_resolved}")
    if scr_resolved != out_resolved / "_tmp":
        errors.append("scratch_dir must be the private _tmp directory of this run")
    return errors


def resolve_miktex_bin(path: Path, need_bibtex: bool) -> tuple[Path, Path]:
    if not path.is_absolute():
        raise ValueError("MiKTeX bin must be absolute")
    path = path.resolve()
    if os.name == "nt" and path.drive.upper() != "D:":
        raise ValueError("MiKTeX bin must be on drive D")
    if re.search(r'[%!&|<>^"\r\n]', str(path)):
        raise ValueError("Unsupported shell metacharacter in output-driver path")
    root = infer_miktex_install_root(path / "xelatex.exe")
    if root is None or path not in (root / "miktex/bin", root / "miktex/bin/x64"):
        raise ValueError(f"Unrecognized MiKTeX bin layout: {path}")
    names = ["xelatex.exe", "miktex-dvipdfmx.exe"]
    if need_bibtex:
        names.append("bibtex.exe")
    for name in names:
        candidate = path / name
        if candidate.resolve() != candidate or not candidate.is_file():
            raise ValueError(f"Missing or redirected MiKTeX binary: {candidate}")
    return path, root


def infer_miktex_install_root(engine_path: Path) -> Path | None:
    """Infer MiKTeX installation root purely from filesystem structure (no subprocess)."""
    resolved = engine_path.resolve()
    for ancestor in resolved.parents:
        if (ancestor / "miktex" / "bin").is_dir() and (
            (ancestor / "tpm").is_dir() or (ancestor / "tex").is_dir()
        ):
            return ancestor
    return None


def build_miktex_probe_command(tool_path: Path) -> list[str]:
    """Build a guarded MiKTeX --version probe carrying all 3 common disable flags."""
    return [str(tool_path), *MIKTEX_COMMON_FLAGS, "--version"]


def build_miktex_init_fmt_command(
    engine_path: Path,
    fmt_name: str,
    ini_name: str,
    fmt_output_dir: Path,
) -> list[str]:
    """Build offline format dump command using xelatex -initialize (avoids miktex-makefmt)."""
    return [
        str(engine_path),
        *MIKTEX_COMMON_FLAGS,
        *MIKTEX_ENGINE_EXTRA_FLAGS,
        "-interaction=nonstopmode",
        "-halt-on-error",
        "-initialize",
        "-enable-etex",
        f"-job-name={fmt_name}",
        f"-output-directory={fmt_output_dir}",
        ini_name,
    ]


def build_engine_command(
    engine_path: Path,
    source_tex: Path,
    aux_dir: Path,
    output_dir: Path,
    toolchain: str,
    engine_name: str = "xelatex",
) -> list[str]:
    if toolchain != "miktex":
        raise ValueError(
            f"Fail-closed: unsupported or unverified toolchain '{toolchain}'. "
            "Only guarded MiKTeX execution is verified by this runner."
        )
    cmd = [
        str(engine_path),
        *MIKTEX_COMMON_FLAGS,
        *MIKTEX_ENGINE_EXTRA_FLAGS,
        "-interaction=nonstopmode",
        "-halt-on-error",
        "-recorder",
        "-c-style-errors",
        f"-aux-directory={aux_dir}",
        f"-output-directory={output_dir}",
    ]
    if engine_name != "xelatex":
        raise ValueError("Only XeLaTeX is supported")
    driver = engine_path.with_name("miktex-dvipdfmx.exe").as_posix()
    driver_command = subprocess.list2cmdline([driver, *MIKTEX_COMMON_FLAGS, "-q", "-E"])
    cmd.append(f"-output-driver={driver_command}")
    cmd.append(source_tex.name)
    return cmd


def build_bibtex_command(bibtex_path: Path, job_name: str, toolchain: str) -> list[str]:
    if toolchain != "miktex":
        raise ValueError(f"Fail-closed: unsupported toolchain '{toolchain}' for bibtex.")
    return [str(bibtex_path), *MIKTEX_COMMON_FLAGS, "--disable-installer", job_name]


def prepare_miktex_d_sandbox(
    output_dir: Path,
    scratch_tmp: Path,
    miktex_install_root: Path,
) -> dict[str, Path]:
    """Create isolated per-run MiKTeX roots and ASCII fontconfig on drive D."""
    sandbox = output_dir / "_miktex"
    paths = {
        "sandbox": sandbox,
        "user_config": sandbox / "config",
        "user_data": sandbox / "data",
        "user_install": sandbox / "install",
        "empty_repo": sandbox / "empty_repo",
        "fontcache": sandbox / "fontcache",
        "fmt_dir": sandbox / "data" / "miktex" / "data" / "le" / "xetex",
        "fontconfig_dir": sandbox / "data" / "fontconfig" / "config",
        "miktex_log_dir": sandbox / "data" / "miktex" / "log",
        "tmp": scratch_tmp,
    }
    for d in paths.values():
        d.mkdir(parents=True, exist_ok=True)

    # Secondary config barrier: disable AutoInstall in isolated per-run config
    cfg_dir = paths["user_config"] / "miktex" / "config"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    (cfg_dir / "miktex.ini").write_text("[MPM]\nAutoInstall=0\n", encoding="ascii")

    # ASCII (no-BOM) fontconfig pointing cache strictly to D and reading existing fonts
    fonts_conf = paths["fontconfig_dir"] / "fonts.conf"
    sys_fonts_dirs: list[str] = []
    win_dir = os.environ.get("WINDIR")
    if win_dir:
        sys_fonts_dirs.append((Path(win_dir) / "Fonts").as_posix())
    font_dirs = [
        *sys_fonts_dirs,
        (miktex_install_root / "fonts" / "opentype").as_posix(),
        (miktex_install_root / "fonts" / "truetype").as_posix(),
    ]
    dir_lines = "\n".join(f"  <dir>{d}</dir>" for d in font_dirs)
    fonts_conf.write_text(
        '<?xml version="1.0"?>\n'
        '<!DOCTYPE fontconfig SYSTEM "fonts.dtd">\n'
        "<fontconfig>\n"
        f"{dir_lines}\n"
        f"  <cachedir>{paths['fontcache'].as_posix()}</cachedir>\n"
        "</fontconfig>\n",
        encoding="ascii",
    )
    paths["fonts_conf"] = fonts_conf
    return paths


def make_isolated_env(
    sandbox_paths: dict[str, Path],
    miktex_install_root: Path,
    source_dir: Path,
    report_dir: Path,
    tex_bin: Path,
) -> dict[str, str]:
    env = os.environ.copy()
    tmp_str = str(sandbox_paths["tmp"])
    env["TEMP"] = tmp_str
    env["TMP"] = tmp_str
    env["TMPDIR"] = tmp_str

    # Supported MiKTeX per-process isolated D roots + existing D install as TEXMF root
    env["MIKTEX_USERCONFIG"] = str(sandbox_paths["user_config"])
    env["MIKTEX_USERDATA"] = str(sandbox_paths["user_data"])
    env["MIKTEX_USERINSTALL"] = str(sandbox_paths["user_install"])
    env["MIKTEX_COMMONINSTALL"] = str(miktex_install_root)
    env["MIKTEX_USERROOTS"] = str(miktex_install_root)
    env["MIKTEX_REPOSITORY"] = str(sandbox_paths["empty_repo"])

    # Isolate fontconfig & cache on D
    env["FONTCONFIG_FILE"] = str(sandbox_paths["fonts_conf"])
    env["FONTCONFIG_PATH"] = str(sandbox_paths["fontconfig_dir"])
    env["XDG_CACHE_HOME"] = str(sandbox_paths["fontcache"])

    sep = ";" if os.name == "nt" else ":"
    env["BIBINPUTS"] = f"{source_dir}{sep}{report_dir}{sep}"
    env["TEXINPUTS"] = f"{source_dir}{sep}{report_dir}{sep}"
    env["PATH"] = str(tex_bin)
    return env


def run_step(
    label: str,
    cmd: list[str],
    cwd: Path,
    env: dict[str, str],
    logs_dir: Path,
    timeout: int = 180,
) -> dict[str, Any]:
    logs_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    stdout_path = logs_dir / f"{label}.stdout.log"
    stderr_path = logs_dir / f"{label}.stderr.log"
    error = None
    with stdout_path.open("wb") as stdout, stderr_path.open("wb") as stderr:
        try:
            proc = subprocess.run(cmd, cwd=str(cwd), env=env, stdout=stdout,
                                  stderr=stderr, timeout=timeout)
            returncode = proc.returncode
        except (subprocess.SubprocessError, OSError, ValueError) as exc:
            error = f"{type(exc).__name__}: {exc}"
            returncode = -1
    elapsed = round(time.monotonic() - t0, 3)
    return {
        "step": label,
        "command": cmd,
        "cwd": str(cwd),
        "returncode": returncode,
        "error": error,
        "elapsed_seconds": elapsed,
        "stdout_log": str(stdout_path),
        "stdout_sha256": sha256_file(stdout_path),
        "stdout_line_count": len(stdout_path.read_bytes().splitlines()),
        "stderr_log": str(stderr_path),
        "stderr_sha256": sha256_file(stderr_path),
        "stderr_line_count": len(stderr_path.read_bytes().splitlines()),
    }


def aux_requests_bibtex(aux_path: Path) -> bool:
    if not aux_path.is_file():
        return False
    text = aux_path.read_text(encoding="utf-8", errors="replace")
    return ("\\bibdata{" in text) and ("\\citation{" in text)


def analyze_tex_log(log_path: Path) -> dict[str, Any]:
    if not log_path.is_file():
        return {"exists": False}
    text = log_path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    undefined_refs = [ln for ln in lines if "Reference `" in ln and "undefined" in ln]
    undefined_cites = [ln for ln in lines if "Citation `" in ln and "undefined" in ln]
    missing_chars = [ln for ln in lines if "Missing character:" in ln]
    overfull_hbox = [ln for ln in lines if "Overfull \\hbox" in ln]
    rerun_warnings = [ln for ln in lines if re.search(r"\b(?:rerun (?:to get|LaTeX)|(?:please|must) (?:\(re\)run|rerun))\b", ln, re.I)]
    c_style_err = re.compile(r"^.+:\d+:\s+.+")
    ignored_errors = [ln for ln in lines if "ignored error:" in ln.lower()]
    fatal_errors = [
        ln
        for ln in lines
        if "ignored error:" not in ln.lower()
        and (
            "Fatal error occurred" in ln
            or ln.startswith("! ")
            or "Emergency stop" in ln
            or c_style_err.match(ln)
        )
    ]
    return {
        "exists": True,
        "sha256": sha256_file(log_path),
        "line_count": len(lines),
        "fatal_error_count": len(fatal_errors),
        "fatal_errors": fatal_errors[:20],
        "ignored_error_count": len(ignored_errors),
        "ignored_errors": ignored_errors[:20],
        "undefined_reference_count": len(undefined_refs),
        "undefined_references": undefined_refs[:20],
        "undefined_citation_count": len(undefined_cites),
        "undefined_citations": undefined_cites[:20],
        "missing_character_count": len(missing_chars),
        "missing_characters": missing_chars[:20],
        "overfull_hbox_count": len(overfull_hbox),
        "overfull_hbox_samples": overfull_hbox[:15],
        "rerun_warning_count": len(rerun_warnings),
    }


def scan_child_logs_for_violations(
    step_logs_dir: Path,
    miktex_log_dir: Path,
    tex_log_path: Path | None = None,
    blg_path: Path | None = None,
) -> dict[str, Any]:
    """Scan FULL stdout/stderr, MiKTeX app logs, TeX log and blg for unsafe activity."""
    scanned_files: list[dict[str, Any]] = []
    violations: list[dict[str, Any]] = []

    def _scan_file(path: Path, patterns: tuple[str, ...], category: str) -> None:
        if not path.is_file():
            return
        text = path.read_text(encoding="utf-8", errors="replace")
        scanned_files.append(
            {
                "category": category,
                "path": str(path),
                "sha256": sha256_file(path),
                "bytes": path.stat().st_size,
            }
        )
        for lineno, line in enumerate(text.splitlines(), 1):
            low = line.lower()
            for pat in patterns:
                if pat in low:
                    violations.append(
                        {
                            "category": category,
                            "file": str(path),
                            "line": lineno,
                            "pattern": pat,
                            "text": line[:300],
                        }
                    )
                    break

    if step_logs_dir.is_dir():
        for lf in sorted(step_logs_dir.rglob("*.log")):
            _scan_file(lf, CHILD_LOG_VIOLATION_PATTERNS, "child_stdio")

    if miktex_log_dir.is_dir():
        for lf in sorted(miktex_log_dir.rglob("*.log")):
            _scan_file(lf, CHILD_LOG_VIOLATION_PATTERNS, "miktex_app_log")

    if tex_log_path is not None:
        _scan_file(tex_log_path, TEX_LOG_VIOLATION_PATTERNS, "tex_log")
    if blg_path is not None:
        _scan_file(blg_path, CHILD_LOG_VIOLATION_PATTERNS, "bibtex_blg")

    return {
        "scanned_file_count": len(scanned_files),
        "scanned_files": scanned_files,
        "violation_count": len(violations),
        "violations": violations[:50],
    }


def snapshot_directory_latest_mtime(root: Path) -> dict[str, Any]:
    """Best-effort read-only heuristic snapshot (NOT OS read-only enforcement)."""
    if not root.exists():
        return {"path": str(root), "exists": False, "file_count": 0, "latest_mtime_ns": 0}
    count = 0
    latest_ns = 0
    for item in root.rglob("*"):
        if item.is_file():
            count += 1
            try:
                m = item.stat().st_mtime_ns
                if m > latest_ns:
                    latest_ns = m
            except OSError:
                pass
    return {"path": str(root), "exists": True, "file_count": count, "latest_mtime_ns": latest_ns}


def run_pymupdf_qa(
    pdf_path: Path,
    output_dir: Path,
    dpi: int,
    required_probes: tuple[str, ...],
) -> dict[str, Any]:
    """Run automated PDF QA via PyMuPDF (`fitz`); avoids all MiKTeX Poppler wrappers."""
    qa: dict[str, Any] = {
        "qa_backend": "pymupdf_fitz_no_poppler_wrappers",
        "pdf_exists": pdf_path.is_file(),
        "required_vietnamese_probes": list(required_probes),
    }
    if not pdf_path.is_file():
        qa["error"] = "PDF file does not exist for QA."
        return qa

    try:
        import fitz  # type: ignore
    except ImportError as exc:  # pragma: no cover
        qa["error"] = f"PyMuPDF (fitz) unavailable: {exc}"
        return qa

    qa["pymupdf_version"] = getattr(fitz, "__doc__", "").splitlines()[0] if getattr(fitz, "__doc__", "") else "unknown"
    qa["pdf_sha256"] = sha256_file(pdf_path)
    qa["pdf_size_bytes"] = pdf_path.stat().st_size

    pages_dir = output_dir / "pages"
    pages_dir.mkdir(parents=True, exist_ok=True)
    rendered_pages: list[dict[str, Any]] = []
    all_text_parts: list[str] = []
    seen_fonts: dict[int, dict[str, Any]] = {}

    with fitz.open(str(pdf_path)) as doc:
        qa["page_count"] = doc.page_count
        qa["metadata"] = dict(doc.metadata or {})
        page_sizes = []
        for idx in range(doc.page_count):
            page = doc[idx]
            rect = page.rect
            page_sizes.append({"page": idx + 1, "width_pt": round(rect.width, 2), "height_pt": round(rect.height, 2)})
            all_text_parts.append(page.get_text("text"))

            for f in page.get_fonts(full=True):
                xref, ext, ftype, basefont, name, encoding = f[:6]
                if xref not in seen_fonts:
                    embedded = False
                    try:
                        fname, fext, fsubtype, content = doc.extract_font(xref)
                        embedded = bool(content) and len(content) > 0
                    except Exception:
                        embedded = False
                    seen_fonts[xref] = {
                        "xref": xref,
                        "name": basefont,
                        "type": ftype,
                        "ext": ext,
                        "encoding": encoding,
                        "embedded": embedded,
                    }

            pix = page.get_pixmap(dpi=dpi)
            out_png = pages_dir / f"page-{idx + 1:02d}.png"
            pix.save(str(out_png))
            rendered_pages.append(
                {
                    "page": idx + 1,
                    "path": str(out_png),
                    "width_px": pix.width,
                    "height_px": pix.height,
                    "sha256": sha256_file(out_png),
                }
            )
        qa["page_sizes_sample"] = page_sizes[:3]

    extracted_text = "\n\f\n".join(all_text_parts)
    extracted_txt_path = output_dir / f"{pdf_path.stem}.extracted.txt"
    extracted_txt_path.write_text(extracted_text, encoding="utf-8")

    fonts_list = sorted(seen_fonts.values(), key=lambda x: (x["name"], x["xref"]))
    qa["fonts_summary"] = {
        "font_count": len(fonts_list),
        "all_embedded": bool(fonts_list) and all(f["embedded"] for f in fonts_list),
        "fonts": fonts_list,
    }
    qa["extracted_text_path"] = str(extracted_txt_path)
    qa["extracted_text_sha256"] = sha256_file(extracted_txt_path)
    qa["extracted_char_count"] = len(extracted_text)
    qa["unresolved_question_marks_in_text"] = ("??" in extracted_text) or ("[?]" in extracted_text)
    qa["vietnamese_probe_hits"] = {
        probe: (probe in extracted_text) for probe in required_probes
    }
    qa["rendered_page_dpi"] = dpi
    qa["rendered_page_count"] = len(rendered_pages)
    qa["rendered_pages"] = rendered_pages
    return qa


def evaluate_technical_build_status(
    overall_ok: bool,
    pdf_exists: bool,
    log_summary: dict[str, Any],
    log_audit: dict[str, Any],
    c_watch_unchanged: bool = True,
    allow_overfull: bool = False,
) -> tuple[str, list[str]]:
    """Evaluate technical TeX build status separately from automated QA.

    Never waives `ignored_error`: returns explicit `BLOCKED_IGNORED_TEX_ERROR`
    when the only unresolved issue is TeX `ignored error:` diagnostics.
    """
    hard_failures: list[str] = []
    if not overall_ok:
        hard_failures.append("guarded step sequence did not complete")
    if not pdf_exists:
        hard_failures.append("output PDF was not created")
    if log_summary.get("fatal_error_count", 1) != 0:
        hard_failures.append(f"fatal_error_count={log_summary.get('fatal_error_count')}")
    if log_summary.get("undefined_reference_count", 1) != 0:
        hard_failures.append(f"undefined_reference_count={log_summary.get('undefined_reference_count')}")
    if log_summary.get("undefined_citation_count", 1) != 0:
        hard_failures.append(f"undefined_citation_count={log_summary.get('undefined_citation_count')}")
    if log_summary.get("rerun_warning_count", 0):
        hard_failures.append("final pass requested a rerun")
    if log_summary.get("missing_character_count", 1) != 0:
        hard_failures.append(f"missing_character_count={log_summary.get('missing_character_count')}")
    if (not allow_overfull) and log_summary.get("overfull_hbox_count", 1) != 0:
        hard_failures.append(f"overfull_hbox_count={log_summary.get('overfull_hbox_count')}")
    if log_audit.get("violation_count", 1) != 0:
        hard_failures.append(f"child_log_violation_count={log_audit.get('violation_count')}")
    if not c_watch_unchanged:
        hard_failures.append("watched C-drive MiKTeX directory changed during run (heuristic)")

    if hard_failures:
        return ("TECH_BUILD_FAIL", hard_failures)

    ignored_cnt = log_summary.get("ignored_error_count", 0)
    if ignored_cnt != 0:
        return (
            "BLOCKED_IGNORED_TEX_ERROR",
            [f"unresolved TeX ignored_error_count={ignored_cnt} (not waived)"],
        )
    return ("TECH_BUILD_PASS", [])


def evaluate_automated_qa_status(qa_summary: dict[str, Any] | None, required_probes=CORE_VIETNAMESE_PROBES) -> tuple[str, list[str]]:
    """Gate automated PyMuPDF QA results (font embedding, rendering, Vietnamese text, crossrefs)."""
    if qa_summary is None:
        return ("NOT_REQUESTED", [])

    failures: list[str] = []
    if not qa_summary.get("pdf_exists"):
        failures.append("pdf_exists is False")
    if qa_summary.get("error"):
        failures.append(f"qa_error: {qa_summary['error']}")

    page_count = qa_summary.get("page_count", 0)
    rendered_count = qa_summary.get("rendered_page_count", 0)
    if not isinstance(page_count, int) or page_count <= 0:
        failures.append(f"invalid page_count={page_count}")
    elif rendered_count != page_count:
        failures.append(f"rendered_page_count ({rendered_count}) != page_count ({page_count})")

    fonts_summary = qa_summary.get("fonts_summary") or {}
    if fonts_summary.get("font_count", 0) <= 0 or not fonts_summary.get("all_embedded", False):
        failures.append("font embedding check failed (all_embedded is not True)")

    if qa_summary.get("unresolved_question_marks_in_text", True):
        failures.append("unresolved '??' or '[?]' found in extracted text")

    probe_hits = qa_summary.get("vietnamese_probe_hits") or {}
    missing_probes = [key for key in required_probes if probe_hits.get(key) is not True]
    if set(probe_hits) != set(required_probes):
        failures.append("Vietnamese probes do not match the required key set")
    if missing_probes:
        failures.append(f"missing Vietnamese probes in extracted text: {missing_probes}")

    if failures:
        return ("AUTOMATED_QA_FAIL", failures)
    return ("AUTOMATED_QA_PASS", [])


def evaluate_final_status(
    technical_build_status: str,
    automated_qa_status: str,
    qa_requested: bool,
) -> tuple[str, bool]:
    """Combine technical build status and requested automated QA into final status + exit ok."""
    if technical_build_status == "BLOCKED_IGNORED_TEX_ERROR":
        return ("BLOCKED_IGNORED_TEX_ERROR", False)
    if technical_build_status != "TECH_BUILD_PASS":
        return ("BUILD_FAIL", False)
    if qa_requested:
        if automated_qa_status != "AUTOMATED_QA_PASS":
            return ("QA_FAIL", False)
        return ("BUILD_AND_QA_PASS", True)
    return ("BUILD_PASS", True)


def source_manifest(report_dir: Path) -> dict[str, str | None]:
    # Hash the complete local report input set, including both build entrypoints.
    return {p.relative_to(report_dir).as_posix(): sha256_file(p)
            for p in sorted(report_dir.rglob("*"))
            if p.is_file() and p.suffix.lower() in {".tex", ".bib", ".py", ".ps1", ".sty", ".cls", ".bst", ".json", ".png", ".pdf", ".def"}}


def embed_sample_font(original: bytes, spec: dict) -> tuple[bytes, dict]:
    """Repair the one pinned R Graphics sample while retaining its original content stream."""
    import fitz

    if (fitz.VersionBind, fitz.VersionFitz) != (spec["pymupdf_version"], spec["mupdf_version"]):
        raise ValueError("Unsupported PyMuPDF / MuPDF version for sample font repair")
    font_data = fitz.Font("helv").buffer
    if hashlib.sha256(font_data).hexdigest() != spec["font_sha256"]:
        raise ValueError("Unexpected bundled Helvetica substitute")
    with fitz.open(stream=original, filetype="pdf") as document:
        page = document[0]
        original_fonts = page.get_fonts()
        if len(document) != 1 or len(original_fonts) != 1 or original_fonts[0][3:5] != ("Helvetica", "F2"):
            raise ValueError("Unexpected sample figure font resources")
        words = page.get_text("words")
        content = page.read_contents()
        bounds = page.rect
        pixels = page.get_pixmap(dpi=300).samples
        old_font = original_fonts[0][0]
        encoding = document.xref_get_key(old_font, "Encoding")[1]
        resources = int(document.xref_get_key(page.xref, "Resources")[1].split()[0])
        embedded = page.insert_font(fontname="EmbeddedHelvetica", fontbuffer=font_data, set_simple=True)
        document.xref_set_key(embedded, "Encoding", encoding)
        document.xref_set_key(resources, "Font", f"<</F2 {embedded} 0 R>>")
        repaired = document.tobytes(garbage=4, deflate=True, no_new_id=True)
    digest = hashlib.sha256(repaired).hexdigest()
    if digest != spec["output_sha256"]:
        raise ValueError("Repaired sample figure digest mismatch")
    with fitz.open(stream=repaired, filetype="pdf") as result:
        page = result[0]
        fonts = page.get_fonts()
        if (page.rect != bounds or page.read_contents() != content or page.get_images()
                or page.get_text("words") != words or page.get_pixmap(dpi=300).samples != pixels
                or len(fonts) != 1 or fonts[0][3] != spec["font"]
                or result.extract_font(fonts[0][0])[3] != font_data):
            raise ValueError("Repaired sample failed fidelity or embedding checks")
    return repaired, {**spec, "input_sha256": hashlib.sha256(original).hexdigest(),
                      "bounds_pt": list(bounds), "unchanged_words_and_boxes": len(words),
                      "content_stream_sha256": hashlib.sha256(content).hexdigest(),
                      "rgb_sha256_at_300_dpi": hashlib.sha256(pixels).hexdigest(),
                      "differing_rgb_components": 0, "raster_images": 0}


def stage_hcmus_inputs(report, resources, output, source, upstream, repair_figure=False):
    """Copy only locked external inputs into the fresh run; never search the checkout."""
    lock = json.loads((report / "hcmus.lock.json").read_text(encoding="utf-8"))
    stage = output / "source"
    overlay = output / "overlay"
    stage.mkdir()
    overlay.mkdir()

    def copy_verified(root, rel, destination, digest):
        path = Path(rel)
        if path.anchor or ".." in path.parts:
            raise ValueError(f"Unsafe manifest path: {rel}")
        origin = root / rel
        if origin.resolve() != origin or not origin.is_file():
            raise ValueError(f"Missing or redirected input: {origin}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(origin, destination)
        if sha256_file(destination) != digest:
            raise ValueError(f"Input digest mismatch: {origin}")

    for rel, digest in lock["template_sha256"].items():
        if Path(rel).suffix in {".tex", ".cls", ".bib", ".png"} or rel == "figures/MOA_anova.pdf":
            if upstream or rel.startswith("logo/"):
                if repair_figure and rel == "figures/MOA_anova.pdf":
                    original = output / "original" / rel
                    copy_verified(resources / "upstream/template", rel, original, digest)
                    repaired, receipt = embed_sample_font(original.read_bytes(), lock["sample_figure_repair"])
                    (stage / rel).parent.mkdir(parents=True, exist_ok=True)
                    with (stage / rel).open("xb") as figure:
                        figure.write(repaired)
                    (output / "figure_repair.json").write_text(json.dumps(receipt, indent=2), encoding="utf8")
                else:
                    copy_verified(resources / "upstream/template", rel, stage / rel, digest)
    for rel, digest in lock["overlay_sha256"].items():
        copy_verified(resources / "dependencies/overlay-4.25", rel, overlay / rel, digest)
    if upstream:
        entry = stage / "main.tex"
    else:
        for candidate in report.rglob("*"):
            if candidate.is_file() and candidate.suffix in {".tex", ".cls", ".bib"}:
                rel = candidate.relative_to(report)
                copy_verified(report, rel, stage / rel, sha256_file(candidate))
        entry = stage / source.relative_to(report)
    return entry, stage, overlay


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="SafeShift guarded LaTeX build & PyMuPDF PDF QA runner (fail-closed, D-isolated)."
    )
    parser.add_argument("--source", default=str(DEFAULT_SOURCE), help="Path to main .tex file (repo-relative or absolute).")
    parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIR), help="New, empty Git-ignored output directory under project data/processed on D.")
    parser.add_argument("--engine", default="xelatex", choices=["xelatex"], help="TeX engine (default: xelatex).")
    parser.add_argument("--bib-backend", default="auto", choices=["auto", "bibtex", "none"], help="Bibliography backend.")
    parser.add_argument("--tex-bin", default=None, help="Directory containing TeX binaries (or set SAFESHIFT_TEX_BIN).")
    parser.add_argument("--scratch-dir", default=None, help="Private TEMP/TMP/TMPDIR directory (must equal <output-dir>/_tmp).")
    parser.add_argument("--dpi", type=int, default=150, help="PNG render DPI for full-page PyMuPDF QA.")
    parser.add_argument("--qa", action="store_true", help="Run automated PyMuPDF font, text extraction and full-page PNG QA (gates final status).")
    parser.add_argument("--require-full-vi-probes", action="store_true", help="Require full synthetic Vietnamese diacritic + bibliography probes in QA.")
    parser.add_argument("--allow-overfull", action="store_true", help="Do not fail build on Overfull \\hbox warnings (default: strict 0 overfull).")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--upstream-template", action="store_true", help="Build the locked, unmodified HCMUS example.")
    modes.add_argument("--repaired-upstream-template", action="store_true", help="Build HCMUS with the font-repaired example figure.")
    args = parser.parse_args(argv)

    source_tex = resolve_path(args.source, REPO_ROOT)
    report_dir = (REPO_ROOT / "report").resolve()
    if (not source_tex.is_file() or source_tex.suffix != ".tex" or not is_path_within(source_tex, report_dir)
            or (os.name == "nt" and source_tex.drive.upper() != "D:")):
        print(f"ERROR: expected a trusted report .tex file on D: {source_tex}", file=sys.stderr)
        return 2

    output_dir = resolve_path(args.output_dir, REPO_ROOT)
    scratch_tmp = resolve_path(args.scratch_dir, REPO_ROOT) if args.scratch_dir else (output_dir / "_tmp")
    allowed_roots = default_allowed_output_roots(REPO_ROOT)
    path_errors = validate_output_and_scratch_paths(output_dir, scratch_tmp, allowed_roots)
    if path_errors:
        for err in path_errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 4

    try:
        tex_bin, miktex_install_root = resolve_miktex_bin(
            Path(args.tex_bin or os.environ.get("SAFESHIFT_TEX_BIN", "")), args.bib_backend != "none")
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 3
    engine_path = tex_bin / "xelatex.exe"
    bibtex_path = tex_bin / "bibtex.exe"

    # Best-effort heuristic snapshot of two known MiKTeX C-drive dirs BEFORE subprocesses
    c_dirs_to_watch: list[Path] = []
    if os.name == "nt":
        local_app = os.environ.get("LOCALAPPDATA")
        roam_app = os.environ.get("APPDATA")
        if local_app:
            c_dirs_to_watch.append(Path(local_app) / "MiKTeX")
        if roam_app:
            c_dirs_to_watch.append(Path(roam_app) / "MiKTeX")
    c_before = [snapshot_directory_latest_mtime(p) for p in c_dirs_to_watch]

    # Create fresh D-drive output/aux/logs/sandbox
    aux_dir = output_dir / "aux"
    logs_dir = output_dir / "logs"
    try:
        output_dir.mkdir(parents=True, exist_ok=False)
        scratch_tmp.mkdir(exist_ok=False)
    except OSError as exc:
        print(f"ERROR: could not claim private run directories: {exc}", file=sys.stderr)
        return 4
    aux_dir.mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)
    sandbox_paths = prepare_miktex_d_sandbox(output_dir, scratch_tmp, miktex_install_root)

    original_entry = source_tex
    input_root = report_dir
    overlay = None
    upstream = args.upstream_template or args.repaired_upstream_template
    if upstream or source_tex in (report_dir / "main.tex", report_dir / "fixtures/synthetic_thesis_fixture.tex"):
        resources = allowed_roots[-1] / "thesis-writing-setup/hcmus-finalization"
        try:
            source_tex, input_root, overlay = stage_hcmus_inputs(
                report_dir, resources, output_dir, source_tex, upstream, args.repaired_upstream_template)
        except (OSError, ValueError) as exc:
            (output_dir / "build_receipt.json").write_text(
                json.dumps({"status": "BUILD_FAIL", "stage_error": str(exc)}, indent=2), encoding="utf-8")
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
    env = make_isolated_env(sandbox_paths, miktex_install_root, source_tex.parent, input_root, tex_bin)
    if overlay:
        env["TEXINPUTS"] = str(overlay) + os.pathsep + env["TEXINPUTS"]
        env["BSTINPUTS"] = str(overlay) + os.pathsep

    def inputs():
        manifest = source_manifest(report_dir)
        if overlay:
            for prefix, directory in (("staged", input_root), ("overlay", overlay)):
                manifest.update({f"{prefix}/{name}": digest for name, digest in source_manifest(directory).items()})
        return manifest

    source_before = inputs()
    steps: list[dict[str, Any]] = []
    job_name = source_tex.stem
    aux_file = aux_dir / f"{job_name}.aux"
    log_file = aux_dir / f"{job_name}.log"
    blg_file = aux_dir / f"{job_name}.blg"
    pdf_file = output_dir / f"{job_name}.pdf"
    fmt_dir = sandbox_paths["fmt_dir"]

    def checked(label, command, cwd, tex_log=None, bib_log=None, timeout=180):
        step = run_step(label, command, cwd, env, logs_dir, timeout)
        steps.append(step)
        archived = None
        if tex_log is not None and tex_log.is_file():
            archived = output_dir / "tex-logs" / f"{label}.log"
            archived.parent.mkdir(exist_ok=True)
            shutil.copyfile(tex_log, archived)
        app_logs = output_dir / "app-logs" / label
        shutil.copytree(sandbox_paths["miktex_log_dir"], app_logs)
        audit = scan_child_logs_for_violations(logs_dir, app_logs, archived, bib_log)
        step["audit"] = audit
        inspected = [Path(step["stdout_log"]), Path(step["stderr_log"])]
        if archived:
            inspected.append(archived)
        step["ignored_error_files"] = [str(path) for path in inspected if
            "ignored error:" in path.read_text(encoding="utf-8", errors="replace").lower()]
        return (step["returncode"] == 0 and audit["violation_count"] == 0
                and not step["ignored_error_files"] and (tex_log is None or archived is not None))

    def probe(label, binary, marker):
        ok = checked(label, build_miktex_probe_command(binary), logs_dir, timeout=30)
        lines = Path(steps[-1]["stdout_log"]).read_text(encoding="utf-8", errors="replace").splitlines()
        version = next((line for line in lines if line.strip()), "UNKNOWN")
        return ok and marker in version.lower(), version

    overall_ok, engine_version = probe("probe_engine_version", engine_path, "miktex-xetex")
    toolchain = "miktex" if overall_ok else "unknown"
    bibtex_version = "NOT_INVOKED"
    if overall_ok and args.bib_backend != "none":
        overall_ok, bibtex_version = probe("probe_bibtex_version", bibtex_path, "miktex-bibtex")
    if overall_ok:
        fmt_cmd = build_miktex_init_fmt_command(engine_path, "xelatex", "xelatex.ini", fmt_dir)
        overall_ok = checked("init_xelatex_fmt_offline", fmt_cmd, scratch_tmp, fmt_dir / "xelatex.log")
        overall_ok = overall_ok and (fmt_dir / "xelatex.fmt").is_file()

    ran_bibtex = False
    for number in range(1, 4):
        if not overall_ok:
            break
        engine_cmd = build_engine_command(engine_path, source_tex, aux_dir, output_dir, toolchain)
        overall_ok = checked(f"engine_pass_{number}", engine_cmd, source_tex.parent, log_file)
        if number == 1 and overall_ok and args.bib_backend != "none":
            if args.bib_backend == "bibtex" or aux_requests_bibtex(aux_file):
                ran_bibtex = True
                overall_ok = checked("bibtex", build_bibtex_command(bibtex_path, job_name, toolchain),
                                     aux_dir, bib_log=blg_file)

    c_after = [snapshot_directory_latest_mtime(p) for p in c_dirs_to_watch]
    c_watch = [
        {
            "path": b["path"],
            "exists": b["exists"],
            "unchanged_heuristic": (b["file_count"] == a["file_count"] and b["latest_mtime_ns"] == a["latest_mtime_ns"]),
            "before": b,
            "after": a,
        }
        for b, a in zip(c_before, c_after)
    ]
    c_watch_all_unchanged = all(item["unchanged_heuristic"] for item in c_watch)

    log_summary = analyze_tex_log(log_file)
    log_audit = scan_child_logs_for_violations(
        step_logs_dir=logs_dir,
        miktex_log_dir=sandbox_paths["miktex_log_dir"],
        tex_log_path=log_file,
        blg_path=blg_file if ran_bibtex else None,
    )
    blg_sha = sha256_file(blg_file) if ran_bibtex else None

    use_full_probes = args.require_full_vi_probes or ("synthetic_thesis_fixture" in source_tex.name)
    required_probes = FULL_FIXTURE_VIETNAMESE_PROBES if use_full_probes else CORE_VIETNAMESE_PROBES
    qa_summary = None
    if args.qa:
        try:
            qa_summary = run_pymupdf_qa(pdf_file, output_dir, args.dpi, required_probes)
        except (OSError, RuntimeError, ValueError) as exc:
            qa_summary = {"pdf_exists": pdf_file.is_file(), "error": str(exc)}

    tech_status, tech_reasons = evaluate_technical_build_status(
        overall_ok=overall_ok,
        pdf_exists=pdf_file.is_file(),
        log_summary=log_summary,
        log_audit=log_audit,
        c_watch_unchanged=c_watch_all_unchanged,
        allow_overfull=args.allow_overfull,
    )
    if any(step["ignored_error_files"] for step in steps) and not any(
            step["returncode"] or step["audit"]["violation_count"] for step in steps) and c_watch_all_unchanged:
        tech_status = "BLOCKED_IGNORED_TEX_ERROR"
        tech_reasons.append("Stopped on ignored error; see step log paths")
    source_after = inputs()
    if source_after != source_before:
        tech_status = "TECH_BUILD_FAIL"
        tech_reasons.append("project source manifest changed during run")
    qa_status, qa_failures = evaluate_automated_qa_status(qa_summary, required_probes)
    final_status, final_ok = evaluate_final_status(tech_status, qa_status, qa_requested=args.qa)

    receipt = {
        "schema_version": "safeshift.latex_build_receipt.v4",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "status": final_status,
        "technical_build_status": tech_status,
        "technical_build_reasons": tech_reasons,
        "automated_qa_status": qa_status,
        "automated_qa_failures": qa_failures,
        "human_visual_inspection_status": "PENDING_MANUAL_INSPECTION",
        "human_visual_inspection_note": (
            "Automated PNG rendering is NOT human visual inspection; every resulting PDF page "
            "must be visually inspected separately."
        ),
        "compliance_note": "Technical guarded build & automated QA only; NOT official school template compliance.",
        "guard_source_commit": MIKTEX_GUARD_SOURCE_COMMIT,
        "guard_source_reference": MIKTEX_GUARD_SOURCE_REF,
        "source_tex": str(source_tex),
        "source_mode": "upstream_font_repaired" if args.repaired_upstream_template else ("upstream" if upstream else "project"),
        "project_entry": None if upstream else str(original_entry),
        "source_manifest_before": source_before,
        "source_manifest_after": source_after,
        "format_sha256": sha256_file(fmt_dir / "xelatex.fmt"),
        "source_sha256": sha256_file(source_tex),
        "output_dir": str(output_dir),
        "aux_dir": str(aux_dir),
        "logs_dir": str(logs_dir),
        "pdf_path": str(pdf_file),
        "pdf_sha256": sha256_file(pdf_file),
        "log_path": str(log_file),
        "log_sha256": log_summary.get("sha256"),
        "blg_path": str(blg_file) if ran_bibtex else None,
        "blg_sha256": blg_sha,
        "engine": args.engine,
        "toolchain": toolchain,
        "miktex_install_root_texmf": str(miktex_install_root),
        "safeguards": {
            "miktex_common_flags_all_calls": list(MIKTEX_COMMON_FLAGS),
            "miktex_engine_extra_flags": list(MIKTEX_ENGINE_EXTRA_FLAGS),
            "xelatex_output_driver": str(tex_bin / "miktex-dvipdfmx.exe"),
            "fail_closed_unknown_toolchain": True,
            "refuse_nonempty_output_dir": True,
            "no_poppler_wrappers_used": True,
            "ignored_tex_error_blocks_pass": True,
            "isolated_d_roots": {k: str(v) for k, v in sandbox_paths.items()},
        },
        "env_pinned": {
            "PATH": env["PATH"],
            "TEMP": env["TEMP"],
            "TMP": env["TMP"],
            "TMPDIR": env["TMPDIR"],
            "MIKTEX_USERCONFIG": env["MIKTEX_USERCONFIG"],
            "MIKTEX_USERDATA": env["MIKTEX_USERDATA"],
            "MIKTEX_USERINSTALL": env["MIKTEX_USERINSTALL"],
            "MIKTEX_COMMONINSTALL": env["MIKTEX_COMMONINSTALL"],
            "MIKTEX_USERROOTS": env["MIKTEX_USERROOTS"],
            "MIKTEX_REPOSITORY": env["MIKTEX_REPOSITORY"],
            "FONTCONFIG_FILE": env["FONTCONFIG_FILE"],
            "FONTCONFIG_PATH": env["FONTCONFIG_PATH"],
            "XDG_CACHE_HOME": env["XDG_CACHE_HOME"],
            "BIBINPUTS": env["BIBINPUTS"],
            "BSTINPUTS": env.get("BSTINPUTS"),
            "TEXINPUTS": env["TEXINPUTS"],
        },
        "tool_versions": {
            "python": sys.version.split()[0],
            "platform": sys.platform,
            "engine": engine_version,
            "bibtex": bibtex_version,
            "qa_backend": "PyMuPDF (fitz)" if args.qa else "NOT_RUN",
        },
        "c_drive_watch_heuristic": {
            "limitation_note": C_WATCH_LIMITATION_NOTE,
            "all_watched_c_dirs_unchanged_heuristic": c_watch_all_unchanged,
            "watched_dirs": c_watch,
        },
        "steps": steps,
        "log_analysis": log_summary,
        "child_log_audit": log_audit,
        "qa": qa_summary,
    }

    receipt_path = output_dir / "build_receipt.json"
    receipt_path.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"STATUS={receipt['status']} TECH={tech_status} QA={qa_status} "
        f"PDF={pdf_file} RECEIPT={receipt_path}"
    )
    return 0 if final_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
