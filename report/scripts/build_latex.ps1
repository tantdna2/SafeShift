param(
    [string]$Source = "report/fixtures/synthetic_thesis_fixture.tex",
    [string]$OutputDir = "data/processed/thesis-build/run-new",
    [ValidateSet("xelatex", "lualatex", "pdflatex")]
    [string]$Engine = "xelatex",
    [ValidateSet("auto", "bibtex", "none")]
    [string]$BibBackend = "auto",
    [string]$TexBin = "",
    [string]$ScratchDir = "",
    [int]$Dpi = 150,
    [switch]$Qa,
    [switch]$AllowOverfull
)

$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$resolvedOut = if ([System.IO.Path]::IsPathRooted($OutputDir)) { $OutputDir } else { Join-Path $repoRoot $OutputDir }

# Fail closed before creating anything if target output directory already contains files
if ((Test-Path $resolvedOut) -and ((Get-ChildItem -Path $resolvedOut -Force | Measure-Object).Count -gt 0)) {
    throw "Refusing to overwrite non-empty output directory: $resolvedOut"
}

$resolvedTmp = if ($ScratchDir -ne "") {
    if ([System.IO.Path]::IsPathRooted($ScratchDir)) { $ScratchDir } else { Join-Path $repoRoot $ScratchDir }
} else {
    Join-Path $resolvedOut "_tmp"
}

$pyArgs = @(
    "-B",
    (Join-Path $PSScriptRoot "build_latex.py"),
    "--source", $Source,
    "--output-dir", $OutputDir,
    "--engine", $Engine,
    "--bib-backend", $BibBackend,
    "--scratch-dir", $resolvedTmp,
    "--dpi", $Dpi.ToString()
)

if ($TexBin -ne "") {
    $pyArgs += @("--tex-bin", $TexBin)
}
if ($Qa) {
    $pyArgs += "--qa"
}
if ($AllowOverfull) {
    $pyArgs += "--allow-overfull"
}

& python @pyArgs
exit $LASTEXITCODE
