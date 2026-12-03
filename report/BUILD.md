# SafeShift — Hướng dẫn biên dịch LaTeX cô lập ổ D và QA PDF (`BUILD.md`)

> **Lưu ý trạng thái:** Cấu hình hiện tại dùng engine **XeLaTeX** mặc định với bộ gói **đã có sẵn** trong bản cài MiKTeX cục bộ trên ổ D và khung trình bày nháp trung lập `report/format/preamble.tex` (**KHÔNG PHẢI** mẫu định dạng chính thức của nhà trường). Không cài đặt thêm gói hay bản phân phối LaTeX mới khi chưa có quyền và không vá tay macro nội bộ của gói upstream.

## 1. Điểm vào biên dịch tái lập (repo-relative, fail-closed)

Dự án cung cấp hai điểm vào:
- **Python 3 (chuẩn thư viện + PyMuPDF `fitz` sẵn có cho QA):** `report/scripts/build_latex.py`
- **PowerShell wrapper (Windows):** `report/scripts/build_latex.ps1`

Mọi đường dẫn mặc định trong mã dùng chung là **tương đối từ thư mục gốc repo**. Đường dẫn máy cục bộ chỉ truyền qua tham số CLI (`--tex-bin`, `--output-dir`, `--scratch-dir`). Mỗi lượt chạy bắt buộc chỉ định một **thư mục đích chưa tồn tại** dưới `data/processed/` trên ổ D; runner tạo độc quyền thư mục này và thư mục tạm riêng `_tmp` bên trong. Nếu truyền `--scratch-dir`, đường dẫn sau resolve phải trùng với `<output-dir>/_tmp`. Source và cwd xử lý TeX phải thuộc cây `report/` trên D.

### Ví dụ chạy

```powershell
# Kiểm chứng khung chủ placeholder (report/main.tex)
python -B report/scripts/build_latex.py `
  --source report/main.tex `
  --output-dir data/processed/thesis-build/main-check-01 `
  --tex-bin D:/Latexx/miktex/bin/x64 `
  --bib-backend none `
  --qa

# Chạy trên fixture tổng hợp (hiện trả BLOCKED_IGNORED_TEX_ERROR do upstream longtable v4.24)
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

Lưu ý không chặn từ audit `42206624` (NEW-01): trường `child_log_audit` cấp cao nhất là lượt quét cuối; để kiểm cả snapshot format/pass phải đọc thêm từng `steps[].audit` và `steps[].ignored_error_files`. Khi dừng do ignored error, `technical_build_reasons` được rút gọn về lý do dừng; các lỗi khác vẫn ở `log_analysis`, `automated_qa_failures` và log từng bước. Không suy `child_log_audit.violation_count=0` đơn lẻ thành toàn bộ run PASS. Cơ chế chặn từng bước vẫn có hiệu lực. Chưa đổi cấu trúc receipt trong task này; giữ ghi chú để tránh đọc thiếu chứng cứ.


## 3. Sổ gói thiếu và trạng thái `BLOCKED_IGNORED_TEX_ERROR` của `longtable` v4.24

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
