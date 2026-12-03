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
  engine invocations.
- Isolates MiKTeX UserConfig/UserData/UserInstall/fontconfig cache, empty local
  MIKTEX_REPOSITORY barrier, TEMP/TMP/TMPDIR, aux files, full logs and PDF
  output under an allowed project scratch directory on drive D; refuses
  existing non-empty output directories.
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
import platform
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

MIKTEX_DVIPDFMX_DRIVER = (
    "miktex-dvipdfmx.exe "
    "--miktex-disable-installer "
    "--miktex-disable-maintenance "
    "--miktex-disable-diagnose "
    "-q -E"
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
    return p if p.is_absolute() else (base / p).resolve()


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
        if not out_resolved.is_dir():
            errors.append(f"output_dir exists and is not a directory: {out_resolved}")
        elif any(out_resolved.iterdir()):
            errors.append(
                f"output_dir already exists and is non-empty (refusing overwrite to preserve evidence): {out_resolved}"
            )
    return errors


def discover_tool(name: str, tex_bin: Path | None) -> Path | None:
    exe_names = [f"{name}.exe", name] if os.name == "nt" else [name]
    if tex_bin is not None:
        for exe in exe_names:
            candidate = tex_bin / exe
            if candidate.is_file():
                return candidate
    env_bin = os.environ.get("SAFESHIFT_TEX_BIN")
    if env_bin:
        env_path = Path(env_bin)
        for exe in exe_names:
            candidate = env_path / exe
            if candidate.is_file():
                return candidate
    for exe in exe_names:
        found = shutil.which(exe)
        if found:
            return Path(found)
    return None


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
    if engine_name == "xelatex":
        cmd.append(f"-output-driver={MIKTEX_DVIPDFMX_DRIVER}")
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
    tex_bin: Path | None,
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
    env["BIBINPUTS"] = f"{source_dir}{sep}{report_dir}{sep}" + env.get("BIBINPUTS", "")
    env["TEXINPUTS"] = f"{source_dir}{sep}{report_dir}{sep}" + env.get("TEXINPUTS", "")
    if tex_bin is not None:
        env["PATH"] = f"{tex_bin}{sep}" + env.get("PATH", "")
    return env


def probe_miktex_toolchain(
    engine_path: Path,
    env: dict[str, str],
    logs_dir: Path,
) -> tuple[str, str, dict[str, Any]]:
    """Verify MiKTeX toolchain using guarded triple-flag probe; fail closed otherwise."""
    if infer_miktex_install_root(engine_path) is None:
        return (
            "unknown",
            "NOT_MIKTEX_LAYOUT",
            {
                "step": "probe_toolchain",
                "command": [],
                "returncode": -1,
                "error": "Engine binary is not inside a recognized MiKTeX installation layout; refusing unguarded probe.",
            },
        )
    cmd = build_miktex_probe_command(engine_path)
    step = run_step("probe_engine_version", cmd, cwd=logs_dir, env=env, logs_dir=logs_dir, timeout=30)
    stdout_text = Path(step["stdout_log"]).read_text(encoding="utf-8", errors="replace")
    stderr_text = Path(step["stderr_log"]).read_text(encoding="utf-8", errors="replace")
    combined = stdout_text + "\n" + stderr_text
    first_line = next((ln.strip() for ln in combined.splitlines() if ln.strip()), "")
    if step["returncode"] == 0 and "miktex" in combined.lower():
        return ("miktex", first_line, step)
    return ("unknown", first_line, step)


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
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    elapsed = round(time.monotonic() - t0, 3)
    stdout_path = logs_dir / f"{label}.stdout.log"
    stderr_path = logs_dir / f"{label}.stderr.log"
    stdout_path.write_text(proc.stdout or "", encoding="utf-8")
    stderr_path.write_text(proc.stderr or "", encoding="utf-8")
    return {
        "step": label,
        "command": cmd,
        "cwd": str(cwd),
        "returncode": proc.returncode,
        "elapsed_seconds": elapsed,
        "stdout_log": str(stdout_path),
        "stdout_sha256": sha256_file(stdout_path),
        "stdout_line_count": len((proc.stdout or "").splitlines()),
        "stderr_log": str(stderr_path),
        "stderr_sha256": sha256_file(stderr_path),
        "stderr_line_count": len((proc.stderr or "").splitlines()),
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
    rerun_warnings = [ln for ln in lines if "Rerun to get" in ln]
    c_style_err = re.compile(r"^.+:\d+:\s+.+")
    ignored_errors = [ln for ln in lines if ": ignored error:" in ln]
    fatal_errors = [
        ln
        for ln in lines
        if ": ignored error:" not in ln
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
        hard_failures.append("one or more child steps exited non-zero")
    if not pdf_exists:
        hard_failures.append("output PDF was not created")
    if log_summary.get("fatal_error_count", 1) != 0:
        hard_failures.append(f"fatal_error_count={log_summary.get('fatal_error_count')}")
    if log_summary.get("undefined_reference_count", 1) != 0:
        hard_failures.append(f"undefined_reference_count={log_summary.get('undefined_reference_count')}")
    if log_summary.get("undefined_citation_count", 1) != 0:
        hard_failures.append(f"undefined_citation_count={log_summary.get('undefined_citation_count')}")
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


def evaluate_automated_qa_status(qa_summary: dict[str, Any] | None) -> tuple[str, list[str]]:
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
    missing_probes = [k for k, v in probe_hits.items() if not v]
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="SafeShift guarded LaTeX build & PyMuPDF PDF QA runner (fail-closed, D-isolated)."
    )
    parser.add_argument("--source", default=str(DEFAULT_SOURCE), help="Path to main .tex file (repo-relative or absolute).")
    parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIR), help="New, empty Git-ignored output directory under project data/processed on D.")
    parser.add_argument("--engine", default="xelatex", choices=["xelatex", "lualatex", "pdflatex"], help="TeX engine (default: xelatex).")
    parser.add_argument("--bib-backend", default="auto", choices=["auto", "bibtex", "none"], help="Bibliography backend.")
    parser.add_argument("--tex-bin", default=None, help="Directory containing TeX binaries (optional; auto-discovered if omitted).")
    parser.add_argument("--scratch-dir", default=None, help="Override TEMP/TMP/TMPDIR directory (defaults to <output-dir>/_tmp).")
    parser.add_argument("--dpi", type=int, default=150, help="PNG render DPI for full-page PyMuPDF QA.")
    parser.add_argument("--qa", action="store_true", help="Run automated PyMuPDF font, text extraction and full-page PNG QA (gates final status).")
    parser.add_argument("--require-full-vi-probes", action="store_true", help="Require full synthetic Vietnamese diacritic + bibliography probes in QA.")
    parser.add_argument("--allow-overfull", action="store_true", help="Do not fail build on Overfull \\hbox warnings (default: strict 0 overfull).")
    args = parser.parse_args(argv)

    source_tex = resolve_path(args.source, REPO_ROOT)
    if not source_tex.is_file():
        print(f"ERROR: source .tex file not found: {source_tex}", file=sys.stderr)
        return 2

    output_dir = resolve_path(args.output_dir, REPO_ROOT)
    scratch_tmp = resolve_path(args.scratch_dir, REPO_ROOT) if args.scratch_dir else (output_dir / "_tmp")
    allowed_roots = default_allowed_output_roots(REPO_ROOT)
    path_errors = validate_output_and_scratch_paths(output_dir, scratch_tmp, allowed_roots)
    if path_errors:
        for err in path_errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 4

    tex_bin = Path(args.tex_bin).resolve() if args.tex_bin else None
    engine_path = discover_tool(args.engine, tex_bin)
    if engine_path is None:
        print(f"ERROR: TeX engine '{args.engine}' not found. Pass --tex-bin or set SAFESHIFT_TEX_BIN.", file=sys.stderr)
        return 3

    miktex_install_root = infer_miktex_install_root(engine_path)
    if miktex_install_root is None:
        print(
            f"ERROR: Fail-closed — '{engine_path}' is not in a recognized MiKTeX layout; refusing unguarded execution.",
            file=sys.stderr,
        )
        return 5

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
    output_dir.mkdir(parents=True, exist_ok=True)
    aux_dir.mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)
    sandbox_paths = prepare_miktex_d_sandbox(output_dir, scratch_tmp, miktex_install_root)

    report_dir = (REPO_ROOT / "report").resolve()
    env = make_isolated_env(sandbox_paths, miktex_install_root, source_tex.parent, report_dir, tex_bin)

    steps: list[dict[str, Any]] = []
    toolchain, engine_version, probe_step = probe_miktex_toolchain(engine_path, env, logs_dir)
    steps.append(probe_step)
    if toolchain != "miktex":
        print("ERROR: Fail-closed — guarded MiKTeX probe failed.", file=sys.stderr)
        return 5

    overall_ok = True
    job_name = source_tex.stem
    aux_file = aux_dir / f"{job_name}.aux"
    log_file = aux_dir / f"{job_name}.log"
    blg_file = aux_dir / f"{job_name}.blg"
    pdf_file = output_dir / f"{job_name}.pdf"

    # Guarded BibTeX version probe (only if bib_backend != none and bibtex exists)
    bibtex_version = "NOT_INVOKED"
    bibtex_path = discover_tool("bibtex", tex_bin) if args.bib_backend != "none" else None
    if bibtex_path is not None:
        bib_probe = run_step(
            "probe_bibtex_version",
            build_miktex_probe_command(bibtex_path),
            cwd=logs_dir,
            env=env,
            logs_dir=logs_dir,
            timeout=30,
        )
        steps.append(bib_probe)
        bib_out = Path(bib_probe["stdout_log"]).read_text(encoding="utf-8", errors="replace")
        bibtex_version = next((ln.strip() for ln in bib_out.splitlines() if ln.strip()), "UNKNOWN")
        overall_ok = overall_ok and (bib_probe["returncode"] == 0)

    # Step 0: Build xelatex.fmt directly offline with ALL guards so xelatex never spawns miktex-makefmt
    if overall_ok and args.engine == "xelatex":
        fmt_cmd = build_miktex_init_fmt_command(engine_path, "xelatex", "xelatex.ini", sandbox_paths["fmt_dir"])
        s0 = run_step("init_xelatex_fmt_offline", fmt_cmd, cwd=sandbox_paths["tmp"], env=env, logs_dir=logs_dir, timeout=180)
        steps.append(s0)
        overall_ok = overall_ok and (s0["returncode"] == 0) and (sandbox_paths["fmt_dir"] / "xelatex.fmt").is_file()

    engine_cmd = build_engine_command(engine_path, source_tex, aux_dir, output_dir, toolchain, args.engine)

    # Pass 1
    if overall_ok:
        s1 = run_step("engine_pass_1", engine_cmd, cwd=source_tex.parent, env=env, logs_dir=logs_dir)
        steps.append(s1)
        overall_ok = overall_ok and (s1["returncode"] == 0)

    # Bibliography pass
    ran_bibtex = False
    if overall_ok and args.bib_backend in ("auto", "bibtex"):
        need_bib = (args.bib_backend == "bibtex") or aux_requests_bibtex(aux_file)
        if need_bib:
            if bibtex_path is None:
                steps.append({"step": "bibtex", "returncode": 127, "error": "bibtex binary not found"})
                overall_ok = False
            else:
                bib_cmd = build_bibtex_command(bibtex_path, job_name, toolchain)
                sb = run_step("bibtex", bib_cmd, cwd=aux_dir, env=env, logs_dir=logs_dir)
                steps.append(sb)
                ran_bibtex = True
                overall_ok = overall_ok and (sb["returncode"] == 0)

    # Pass 2 & Pass 3
    if overall_ok:
        s2 = run_step("engine_pass_2", engine_cmd, cwd=source_tex.parent, env=env, logs_dir=logs_dir)
        steps.append(s2)
        overall_ok = overall_ok and (s2["returncode"] == 0)

    if overall_ok:
        s3 = run_step("engine_pass_3", engine_cmd, cwd=source_tex.parent, env=env, logs_dir=logs_dir)
        steps.append(s3)
        overall_ok = overall_ok and (s3["returncode"] == 0)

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
    qa_summary = run_pymupdf_qa(pdf_file, output_dir, args.dpi, required_probes) if args.qa else None

    tech_status, tech_reasons = evaluate_technical_build_status(
        overall_ok=overall_ok,
        pdf_exists=pdf_file.is_file(),
        log_summary=log_summary,
        log_audit=log_audit,
        c_watch_unchanged=c_watch_all_unchanged,
        allow_overfull=args.allow_overfull,
    )
    qa_status, qa_failures = evaluate_automated_qa_status(qa_summary)
    final_status, final_ok = evaluate_final_status(tech_status, qa_status, qa_requested=args.qa)

    receipt = {
        "schema_version": "safeshift.latex_build_receipt.v3",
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
            "xelatex_output_driver": MIKTEX_DVIPDFMX_DRIVER if args.engine == "xelatex" else None,
            "fail_closed_unknown_toolchain": True,
            "refuse_nonempty_output_dir": True,
            "no_poppler_wrappers_used": True,
            "ignored_tex_error_blocks_pass": True,
            "isolated_d_roots": {k: str(v) for k, v in sandbox_paths.items()},
        },
        "env_pinned": {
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
            "TEXINPUTS": env["TEXINPUTS"],
        },
        "tool_versions": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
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
