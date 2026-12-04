# SafeShift — Hướng dẫn biên dịch LaTeX cô lập ổ D và QA PDF (`BUILD.md`)

## Bản mẫu HCMUS đã ghim

**Build A kiểm font.** Thêm `--repaired-upstream-template` (PowerShell dùng `-RepairedUpstreamTemplate`) cho lệnh A bên dưới **thay cho** `--upstream-template`. Chế độ gốc tiếp tục sao nguyên byte ví dụ upstream. Chế độ đã sửa giữ bản gốc ở `original/figures/MOA_anova.pdf`, xác minh digest trong lock rồi tạo bản dẫn xuất ở `source/figures/MOA_anova.pdf` trong thư mục build mới. Hai chế độ loại trừ nhau.

PyMuPDF/MuPDF 1.25.2 đã có sẵn. Runner lấy chương trình font NimbusSans-Regular mà MuPDF dùng để hiển thị Helvetica chuẩn. Nó nhúng các byte đó vào PDF, giữ mã hóa WinAnsi cùng bảng Differences và trỏ resource F2 tới font đã nhúng. Lock ghim version, font và SHA256 đầu ra. Runner mở lại hình để kiểm font trích được, kích thước trang, stream vẽ, văn bản và tọa độ từ, số ảnh raster và từng thành phần RGB ở 300 DPI. Kết quả được lưu ở `figure_repair.json`. Giấy phép URW Base 35 cho phép nhúng font trong tài liệu PDF hiển thị bằng font đó. Quyền phân phối hình ví dụ và logo được ghi riêng. [Giấy phép font](https://github.com/ArtifexSoftware/urw-base35-fonts/blob/master/LICENSE)

Bản B đi thẳng từ phụ bìa sang lời cam đoan. Thư mục tham khảo giữ một mục ghi công mẫu bằng `\nocite{hcmusTemplate}`; thân bài không dẫn mục này.

Mẫu công khai của toduckhanh tại revision `0782f49171c7952fdfe425361a0eca5d76ff7968` cung cấp class, style, commands, bìa và phụ bìa nguyên byte. Bản quyền 2026 toduckhanh, giấy phép MIT lưu ở HCMUS-LICENSE. README upstream nêu latexmkrc nhưng tree tại revision này không chứa latexmkrc hay .latexmkrc. XeLaTeX/BibTeX dùng runner bên dưới. [Nguồn mẫu](https://github.com/toduckhanh/HCMUS_Thesis_Template/tree/0782f49171c7952fdfe425361a0eca5d76ff7968)

`report/.gitattributes` tắt chuyển đổi text cho sáu file upstream nguyên bản (class, style, commands, cover, title-page và LICENSE), giữ đúng CRLF cùng SHA256 trong Git blob. Không sửa khoảng trắng kế thừa chỉ để làm sạch diff: `thesis.cls` có dòng trắng chứa dấu cách và `commands.tex` có dòng trắng cuối file. Đây là ngoại lệ toàn vẹn upstream đã kiểm bằng hash; các file SafeShift khác vẫn kiểm whitespace bình thường.

Class nạp book 11pt, A4, hai mặt, Times New Roman và TeX Gyre Termes Math. Style đặt lề thân bài 2,5 cm, giãn dòng 1,5 và thụt đầu dòng 1,25 cm. Bìa đặt lề 2 cm. Giữ nguyên `secnumdepth=3`, `tocdepth=2`: với book, chương là mức 0, section mức 1, subsection mức 2 nên mục lục hiện đủ ba cấp chương–mục–tiểu mục; secnumdepth còn cho phép đánh số subsubsection nếu được dùng. Entry kế thừa chuyển cleardoublepage sang clearpage. Thư mục tham khảo dùng natbib, BibTeX và unsrtnat. B dùng một trích dẫn kỹ thuật công khai cho nguồn template trong template-source.bib. Sổ và bibliography khoa học vẫn dành cho Owner. C dùng toàn bộ dữ liệu và hai trích dẫn hư cấu đã ghi nhãn.

**Chuẩn bị tài nguyên cục bộ.** Đặt thư mục hcmus-finalization dưới data/processed/thesis-writing-setup ở gốc dự án D. Clone public upstream vào upstream/template và checkout --detach đúng revision với core.autocrlf=false. Chạy git clone --no-checkout với URL và đích trên D, rồi git -C <checkout> -c core.autocrlf=false checkout --detach 0782f49171c7952fdfe425361a0eca5d76ff7968. Hai logo giữ nguyên byte trong checkout. Tài liệu chưa xác nhận quyền phân phối từng logo của trường/khoa hoặc hình MOA_anova.pdf, vì vậy các asset chỉ được materialize cục bộ từ checkout đã ghim. Dùng font Windows đã có tại chỗ. Không đưa logo, hình mẫu, font hoặc PDF kết xuất vào Git.

**Overlay đã duyệt.** Khóa hcmus.lock.json ghi URL nguồn metadata TeX Live 2025 đóng băng, revision, SHA512 archive và SHA256 từng file. Dưới dependencies giữ nguyên natbib.r77677.tar.xz và bookmark.r77677.tar.xz tải từ archive/ của base URL trong lock. Kiểm SHA512 trước khi đọc. Chỉ lấy bốn regular member sau; kiểm SHA256 từng tệp theo overlay_sha256 rồi sao vào dependencies/overlay-4.25. Natbib 8.31b cung cấp natbib.sty, unsrtnat.bst (LPPL). Bookmark 1.31 cung cấp bookmark.sty, bkm-dvipdfm.def (LPPL 1.3c). Tệp thứ năm là longtable.sty v4.25 sinh qua docstrip từ commit aa504b624100863ec5809a8a0e037521a4cbec11 của latex3/latex2e. Hai SHA nguồn nằm ở trường longtable.source_sha256. Dùng phần đầu tools.ins từ đầu đến hết endpreamble để giữ nguyên license, rồi gọi SimplePackage{longtable} và endbatchfile. Thao tác provisioning này dùng XeLaTeX với toàn bộ guard và format đã kiểm, không biên dịch toàn tools bundle. Sau khi kiểm SHA256 của tệp sinh, đặt nó cùng bốn tệp trên ở dependencies/overlay-4.25. Script tái lập và receipt nằm trong specs/generate_longtable.py và dependencies/longtable-4.25-generation của vùng finalization. Đây là bản sửa chính thức cho lỗi co vô hạn khi chia bảng. [Commit sửa upstream](https://github.com/latex3/latex2e/commit/aa504b624100863ec5809a8a0e037521a4cbec11)

Runner chép từng tệp được ghim từ nguồn cục bộ vào thư mục mới, dùng TEXINPUTS và BSTINPUTS riêng, kiểm digest trước khi gọi MiKTeX. A chỉ đọc các input mẫu cần biên dịch, bỏ main.pdf có sẵn trong checkout. B và C dùng input dự án, logo materialize cho bìa. Cả ba giữ nguyên bản nguồn và mọi lần chạy trước đó.

### Tái tạo từ checkout sạch trên Windows

Chạy tại gốc worktree trên D với Python hiện có và thư mục tài nguyên mới. Các bước tải chỉ diễn ra khi chuẩn bị môi trường. Giữ nguyên thư mục và biên bản của các lần chạy trước. Đoạn sau áp dụng cho máy SafeShift đã có D:/Latexx và các font nêu trên.

```powershell
$root = 'D:/SafeShift/data/processed/thesis-writing-setup/hcmus-finalization'
$deps = Join-Path $root 'dependencies'
$src = Join-Path $deps 'longtable-4.25-src'
$up = Join-Path $root 'upstream/template'
$lock = Get-Content -Raw report/hcmus.lock.json | ConvertFrom-Json
foreach ($dir in @("$root/scratch","$root/upstream",$src)) {
    New-Item -Type Directory -Force -Path $dir | Out-Null
}
$env:TEMP = $env:TMP = $env:TMPDIR = "$root/scratch"
$env:SAFESHIFT_TEX_BIN = 'D:/Latexx/miktex/bin/x64'
if (Test-Path $up) { throw 'Checkout destination exists' }
git clone --no-checkout $lock.repository $up
if ($LASTEXITCODE) { throw 'Clone failed' }
git -C $up -c core.autocrlf=false checkout --detach $lock.revision
if ($LASTEXITCODE -or (git -C $up rev-parse HEAD) -ne $lock.revision) { throw 'Revision mismatch' }
foreach ($p in $lock.template_sha256.psobject.Properties) {
    if ((Get-FileHash -LiteralPath (Join-Path $up $p.Name)).Hash -ne $p.Value) { throw $p.Name }
}
foreach ($p in $lock.archives.packages.psobject.Properties) {
    $name = "$($p.Name).r$($p.Value.revision).tar.xz"
    $dest = Join-Path $deps $name
    if (Test-Path $dest) { throw "Destination exists $name" }
    curl.exe -fL "$($lock.archives.base)archive/$name" -o $dest
    if ($LASTEXITCODE -or (Get-FileHash $dest -Algorithm SHA512).Hash -ne $p.Value.containerchecksum) { throw $name }
}
foreach ($p in $lock.longtable.source_sha256.psobject.Properties) {
    $dest = Join-Path $src $p.Name
    if (Test-Path $dest) { throw "Destination exists $dest" }
    curl.exe -fL "https://raw.githubusercontent.com/latex3/latex2e/$($lock.longtable.revision)/required/tools/$($p.Name)" -o $dest
    if ($LASTEXITCODE -or (Get-FileHash $dest).Hash -ne $p.Value) { throw $dest }
}
```

Chạy đoạn Python dưới đây tại gốc repo bằng `python -B` để tạo format riêng rồi sinh gói bằng docstrip. Giá trị mặc định của thư mục đích là `dependencies/longtable-4.25-generation`. Kế tiếp chạy `python -B report/scripts/materialize_hcmus_overlay.py` từ cùng cwd để kiểm bốn member của archive và tệp sinh trước khi tạo overlay mới.

```python
from pathlib import Path
import hashlib, json, os, sys
sys.path.insert(0, str(Path("report/scripts").resolve()))
import build_latex as runner

lock = json.loads(Path("report/hcmus.lock.json").read_text())
root = runner.default_allowed_output_roots()[-1] / "thesis-writing-setup/hcmus-finalization"
src = root / "dependencies/longtable-4.25-src"
out = root / "dependencies" / os.environ.get("HCMUS_GENERATION_DIR", "longtable-4.25-generation")
tmp = out / "_tmp"
errors = runner.validate_output_and_scratch_paths(out, tmp, [root / "dependencies"])
if errors or out.resolve() != out:
    raise SystemExit(errors or "Unsafe destination")
for name, digest in lock["longtable"]["source_sha256"].items():
    if runner.sha256_file(src / name) != digest:
        raise SystemExit("Source digest mismatch: " + name)
tex_bin, install = runner.resolve_miktex_bin(Path(os.environ["SAFESHIFT_TEX_BIN"]), False)
out.mkdir()
sandbox = runner.prepare_miktex_d_sandbox(out, tmp, install)
env = runner.make_isolated_env(sandbox, install, out, out, tex_bin)
engine = tex_bin / "xelatex.exe"
fmt = sandbox["fmt_dir"]
def checked(name, cmd, log):
    step = runner.run_step(name, cmd, out, env, out/"logs")
    audit = runner.scan_child_logs_for_violations(out/"logs", sandbox["miktex_log_dir"], log)
    analysis = runner.analyze_tex_log(log)
    issues = any("ignored error:" in Path(step[key]).read_text(errors="replace").lower()
                 for key in ("stdout_log", "stderr_log"))
    (out/(name+".json")).write_text(json.dumps(dict(step=step,audit=audit,analysis=analysis),indent=2))
    if step["returncode"] or audit["violation_count"] or issues or not log.exists() or analysis["fatal_error_count"] or analysis["ignored_error_count"]:
        raise SystemExit("Failed " + name)
checked("init", runner.build_miktex_init_fmt_command(engine,"xelatex","xelatex.ini",fmt), fmt/"xelatex.log")
if not (fmt/"xelatex.fmt").is_file():
    raise SystemExit("Missing local format")
(out/"longtable.dtx").write_bytes((src/"longtable.dtx").read_bytes())
ins = (src/"tools.ins").read_bytes()
end = b"\\endpreamble"
entry = out/"generate.tex"
entry.write_bytes(ins[:ins.index(end)+len(end)]+b"\n\\SimplePackage{longtable}\n\\endbatchfile\n")
checked("docstrip",runner.build_engine_command(engine,entry,out,out,"miktex"),out/"generate.log")
if runner.sha256_file(out/"longtable.sty") != lock["overlay_sha256"]["longtable.sty"]:
    raise SystemExit("Generated package digest mismatch")
```

## 1. Điểm vào biên dịch tái lập (repo-relative, fail-closed)

Dự án cung cấp hai điểm vào:
- **Python 3 (chuẩn thư viện + PyMuPDF `fitz` sẵn có cho QA):** `report/scripts/build_latex.py`
- **PowerShell wrapper (Windows):** `report/scripts/build_latex.ps1`

Mọi đường dẫn mặc định trong mã dùng chung là **tương đối từ thư mục gốc repo**. Đường dẫn máy cục bộ chỉ truyền qua tham số CLI (`--tex-bin`, `--output-dir`, `--scratch-dir`). Mỗi lượt chạy bắt buộc chỉ định một **thư mục đích chưa tồn tại** dưới `data/processed/` trên ổ D; runner tạo độc quyền thư mục này và thư mục tạm riêng `_tmp` bên trong. Nếu truyền `--scratch-dir`, đường dẫn sau resolve phải trùng với `<output-dir>/_tmp`. Source và cwd xử lý TeX phải thuộc cây `report/` trên D.

### Ví dụ chạy

```powershell
# A: giữ nguyên main.tex và nội dung minh họa của upstream (chỉ thử kỹ thuật)
python -B report/scripts/build_latex.py --upstream-template --output-dir data/processed/thesis-build/upstream-check-01 --tex-bin D:/Latexx/miktex/bin/x64 --qa

# B: kiểm chứng khung chủ placeholder (report/main.tex)
python -B report/scripts/build_latex.py `
  --source report/main.tex `
  --output-dir data/processed/thesis-build/main-check-01 `
  --tex-bin D:/Latexx/miktex/bin/x64 `
  --bib-backend auto `
  --qa

# C: fixture đủ 46 hàng với release longtable được chọn tường minh
python -B report/scripts/build_latex.py `
  --source report/fixtures/synthetic_thesis_fixture.tex `
  --output-dir data/processed/thesis-build/fixture-check-01 `
  --tex-bin D:/Latexx/miktex/bin/x64 `
  --qa
```

## 2. Hàng rào bảo vệ MiKTeX, cô lập ổ D và nguồn kiểm soát đã ghim

### 2.1. Ba cờ chung MiKTeX cho MỌI lệnh thực thi (Fail-Closed)
Theo mã nguồn MiKTeX đã xác minh tại **commit `10f6b6ff48447dd84b51e65356892c76bd266d9c`** (`2024-01-22T12:35:53Z`), tệp `Libraries/MiKTeX/App/app.cpp`, hàm `ExamineArgs` dòng 192–227 (`https://github.com/MiKTeX/miktex/blob/10f6b6ff48447dd84b51e65356892c76bd266d9c/Libraries/MiKTeX/App/app.cpp#L192-L227`), mọi ứng dụng dùng MiKTeX Application Framework xử lý và loại bỏ ba cờ chung trước đối số công cụ:

1. `--miktex-disable-installer` (dòng 204)
2. `--miktex-disable-maintenance` (dòng 212)
3. `--miktex-disable-diagnose` (dòng 220)

`build_latex.py` áp dụng bắt buộc:
- **Mọi lệnh gọi MiKTeX** (kể cả `--version` probe, khởi tạo định dạng `xelatex.fmt` offline, các lượt `xelatex`, `bibtex` và `-output-driver=miktex-dvipdfmx.exe ...`) đều phải mang đủ ba cờ chung trên.
- Chỉ hỗ trợ XeLaTeX. Lượt tạo format và các pass xử lý nguồn mang thêm `--disable-installer` và `--disable-write18`. Probe `--version` của engine và BibTeX chỉ dùng ba cờ chung.
- Chọn thư mục bin tuyệt đối qua `--tex-bin` hoặc `SAFESHIFT_TEX_BIN`. Engine, driver và BibTeX (khi backend cần) phải là tệp trong cùng bin MiKTeX đã kiểm trên D. PATH của child chỉ chứa bin đó. Đối số output-driver chỉ đích danh executable bằng đường dẫn tuyệt đối.
- **Tránh hoàn toàn Poppler wrappers của MiKTeX:** Toàn bộ QA tự động (metadata, kích thước trang, kiểm font nhúng qua `doc.extract_font`, trích xuất tiếng Việt UTF-8 và kết xuất ảnh 150 DPI) dùng trực tiếp **PyMuPDF (`fitz`)** đã cài sẵn — không gọi `pdftoppm.exe`, `pdffonts.exe`, `pdfinfo.exe`, `pdftotext.exe` hay `chktex.exe`.

### 2.2. Cô lập thư mục gốc MiKTeX trên ổ D và giới hạn của bộ quan sát ổ C
Mỗi lượt chạy tạo hộp cát mới dưới `<output-dir>/_miktex/` trên ổ D và ghim:
- `MIKTEX_USERCONFIG` (kèm `miktex.ini` đặt `[MPM] AutoInstall=0`), `MIKTEX_USERDATA`, `MIKTEX_USERINSTALL` $\rightarrow$ trên ổ D.
- `MIKTEX_COMMONINSTALL` và `MIKTEX_USERROOTS` $\rightarrow$ gốc cài MiKTeX hiện có trên ổ D để nạp các gói TEXMF sẵn có.
- `MIKTEX_REPOSITORY` $\rightarrow$ thư mục cục bộ rỗng trên ổ D (rào cản thứ hai).
- `FONTCONFIG_FILE`, `FONTCONFIG_PATH`, `XDG_CACHE_HOME` $\rightarrow$ tệp `fonts.conf` ASCII không BOM trên ổ D, cache ghi vào `<output-dir>/_miktex/fontcache`.
- `TEMP`, `TMP`, `TMPDIR`, `-aux-directory`, `-output-directory` $\rightarrow$ trên ổ D.
- **Khởi tạo định dạng offline (`init_xelatex_fmt_offline`):** Chạy `xelatex.exe -initialize` với đủ 3 cờ chung + `--disable-installer --disable-write18` để tạo `xelatex.fmt` trực tiếp trên ổ D, ngăn `xelatex` gọi `miktex-makefmt`.
- **Giới hạn bộ quan sát ổ C (`c_drive_watch_heuristic`):** Runner chụp best-effort số lượng tệp và `latest_mtime_ns` của hai thư mục `LOCALAPPDATA\MiKTeX` và `APPDATA\MiKTeX` trước–sau khi chạy. Đây **chỉ là kiểm tra heuristic**, **KHÔNG PHẢI** bằng chứng toàn hệ thống tệp, **KHÔNG PHẢI** cơ chế cưỡng chế read-only ở mức hệ điều hành, và có thể bị nhiễu nếu tiến trình khác bên ngoài ghi đồng thời hoặc sửa tệp trong cùng độ phân giải dấu thời gian.

### 2.3. Lưu trọn log và quét vi phạm
Mỗi bước ghi stdout và stderr trực tiếp xuống đĩa, kể cả khi timeout. Trước bước kế, runner lưu bản chụp log ứng dụng MiKTeX và log TeX của format/pass, quét dấu hiệu installer, downloader và maintenance. Các mẫu URL chỉ áp dụng cho stdio, log ứng dụng và BibTeX vì banner gói trong TeX log có thể chứa URL. Khi phát hiện vi phạm hoặc ignored error ở format/pass, runner dừng chuỗi lệnh và ghi receipt. Cảnh báo cite/ref hoặc yêu cầu chạy lại trong các pass trung gian có thể tự hết. Pass cuối còn cite/ref chưa giải quyết hay yêu cầu rerun sẽ chặn PASS. Phép quét chỉ quan sát các nhật ký thu được. Chính sách mạng và quyền ghi toàn hệ thống nằm ngoài phép đo này.

Lưu ý không chặn từ audit `42206624` (NEW-01): trường `child_log_audit` cấp cao nhất là lượt quét cuối; để kiểm cả snapshot format/pass phải đọc thêm từng `steps[].audit` và `steps[].ignored_error_files`. Khi dừng do ignored error, biên bản hiện tại giữ lý do kỹ thuật và thêm lý do dừng. Chi tiết có ở `log_analysis`, `automated_qa_failures` và log từng bước. Không suy `child_log_audit.violation_count=0` đơn lẻ thành toàn bộ run PASS. Cơ chế chặn từng bước vẫn có hiệu lực. Chưa đổi cấu trúc receipt trong task này; giữ ghi chú để tránh đọc thiếu chứng cứ.


## 3. Hồ sơ lịch sử trước tích hợp HCMUS — sổ gói thiếu và trạng thái `BLOCKED_IGNORED_TEX_ERROR` của `longtable` v4.24

| Gói bị thiếu hoặc lỗi upstream | Tác động khi giữ nguyên gói cài đặt hiện tại | Phương án tối thiểu / Trạng thái |
| --- | --- | --- |
| `logreq.sty` | `biblatex.sty` (dòng 42) gọi `\RequirePackage{logreq}` nên không biên dịch được khi tắt installer | Dùng **BibTeX chuẩn** (`bibtex.exe` kèm 3 cờ chung + `--disable-installer`) với `\bibliographystyle{ieeetr}` hoặc `unsrt`. |
| `biblatex-ieee.bbx`, `csquotes.sty` | Không nạp được style `biblatex-ieee` và `csquotes` | Dùng `ieeetr.bst` với BibTeX và dấu ngoặc Unicode chuẩn trong XeLaTeX. |
| `siunitx.sty` | Không có kiểu cột số `S` | Dùng `booktabs` + căn phải `r`. |
| `algorithm2e.sty` | Không biên dịch được `algorithm2e` | Dùng `algorithm` + `algpseudocode` (`algorithmicx`, có sẵn). |
| `natbib.sty`, `pdfpages.sty`, `bookmark.sty`, `minted.sty` | Không có mặt trong bản cài hiện tại | Dùng `\cite` chuẩn, `hyperref`, `tikz`/`pgfplots`, `listings`. |
| **Upstream `longtable 2025-10-13 v4.24` + `LaTeX2e <2025-11-01>`** | Ngay cả bảng `longtable` tối giản nhất khi ngắt qua 2 trang vẫn phát `ignored error: Infinite glue shrinkage found in box being split` (do dòng 498/510 của `longtable.sty` v4.24 đặt `\copy\LT@foot\vss` trước `\@expl@@@mark@update@singlecol@structures@@`). | **Không vá tay macro nội bộ gói upstream và không bỏ qua gate `ignored_error`.** Fixture nhiều trang dùng `longtable` mang trạng thái trung thực **`BLOCKED_IGNORED_TEX_ERROR`**. Giải pháp tối thiểu khi được cấp quyền: cập nhật `latex-tools`/`longtable` lên bản sửa lỗi upstream sau v4.24, hoặc dùng `tabularray` (`longtblr`, đã có sẵn) cho bảng nhiều trang khi mẫu trường không bắt buộc gói `longtable`. |

`tabularray.sty` có mặt nhưng chưa đủ dependency: phép build độc lập ngày 04/12/2026 dừng tại `ninecolors.sty` bị thiếu. Vì vậy `longtblr` cũng **BLOCKED_DEPENDENCY**, chưa phải phương án đã build đạt. Không tự cài gói; cần chọn một trong hai hướng sau khi có mẫu trường: bổ sung dependency tối thiểu được duyệt hoặc cập nhật upstream theo quyền riêng. Source thử, log thất bại và receipt được giữ tại vùng Git-ignored `data/processed/thesis-writing-setup/latex/coordinator-compatible-table/`.

Bằng chứng lịch sử trước sửa audit tại HEAD 6455b916: `coordinator-final-main/main.pdf` có 18 trang, technical và automated QA PASS; `coordinator-final-fixture/synthetic_thesis_fixture.pdf` có 11 trang, automated QA PASS nhưng technical `BLOCKED_IGNORED_TEX_ERROR`. Các đường dẫn đều dưới `D:/SafeShift/data/processed/thesis-writing-setup/latex/`. Render không thay thế kiểm thị giác; xem ledger audit riêng. Bảy placeholder chương được chuẩn hóa CRLF sang LF sau build để khớp Git; nội dung không đổi, ghi riêng receipt EOL. Các báo cáo V1/V2 từng dùng bản vá nội bộ longtable chỉ là lịch sử thử, không chứng minh PASS cho nguồn hiện tại đã bỏ bản vá.

## 4. Tách biệt trạng thái và cổng kiểm định trong `build_receipt.json` (schema v4)

Hai trường `source_manifest_before` và `source_manifest_after` ghi SHA256 của các nguồn TeX, bibliography, format/preamble và script build trong report. Thay đổi tập file hoặc digest làm technical build thất bại. Receipt còn ghi SHA256 của format đã tạo.

Lượt sau sửa audit, dưới `D:/SafeShift/data/processed/thesis-writing-setup/latex/`: `post-audit-main-01` đạt technical/automated QA PASS (18 trang); `post-audit-fixture-01` dừng ngay ở pass 1 khi gặp ignored longtable error, trạng thái `BLOCKED_IGNORED_TEX_ERROR`, automated QA FAIL (PDF chẩn đoán 10 trang còn tham chiếu chưa ổn định, chưa có bibliography). Không tiếp tục các pass để lấy bản PDF đẹp sau khi đã chạm blocker. Hai manifest 14 file trước/sau khớp nguồn đã frozen. Kết quả xem trang của worker triển khai và audit độc lập sau commit được lưu riêng, không tự đặt human_visual_inspection_status trong receipt thành PASS.

Biên bản JSON lưu **ba trạng thái tách biệt** và gộp thành `status` cuối cùng:

1. **`technical_build_status`:** `TECH_BUILD_PASS`, `BLOCKED_IGNORED_TEX_ERROR` (khi còn `ignored_error_count > 0`, không bao giờ nâng thành PASS), hoặc `TECH_BUILD_FAIL`.
2. **`automated_qa_status`:** `NOT_REQUESTED`, `AUTOMATED_QA_PASS` (đủ trang kết xuất PNG, `all_embedded == true`, không còn `??`/`[?]`, đạt đủ chuỗi kiểm thử tiếng Việt bắt buộc), hoặc `AUTOMATED_QA_FAIL`.
3. **`human_visual_inspection_status`:** Luôn khởi tạo là `PENDING_MANUAL_INSPECTION` vì kết xuất ảnh PNG tự động **không thay thế kiểm tra trực quan bằng mắt trên từng trang**.
4. **`status` tổng hợp (và mã thoát):**
   - `BLOCKED_IGNORED_TEX_ERROR` (exit `1`) nếu `technical_build_status == BLOCKED_IGNORED_TEX_ERROR`.
   - `BUILD_FAIL` (exit `1`) nếu `technical_build_status == TECH_BUILD_FAIL`.
   - `QA_FAIL` (exit `1`) nếu bật `--qa` mà `automated_qa_status != AUTOMATED_QA_PASS`.
   - `BUILD_AND_QA_PASS` (exit `0`) khi bật `--qa` và cả `TECH_BUILD_PASS` lẫn `AUTOMATED_QA_PASS` đều đạt (`BUILD_PASS` nếu không bật `--qa`).
