# SafeShift — Khu vực quản trị viết Khóa luận (`report/`)

Bản nháp dùng mẫu công khai HCMUS đã ghim, gồm bìa, phụ bìa, hai tóm tắt, bảy chương, tài liệu tham khảo và phụ lục. Chương 4 đã được soạn từ hai bản độc lập, các chương khác còn placeholder. [Hồ sơ Chương 4](../docs/research/THESIS_CHAPTER4_DRAFT.md) ghi lựa chọn, phản biện và vị trí các sản phẩm cục bộ. Owner xác nhận Khoa Toán - Tin, ngành Khoa học dữ liệu. Hai bìa dùng tên sinh viên, MSSV, giảng viên hướng dẫn, bậc cử nhân chương trình chuẩn và năm bảo vệ 2027 theo Owner. Tên đề tài Việt/Anh, chuyên ngành và từ khóa còn chờ xác nhận. Quyền phân phối logo, chấp thuận mẫu cho khóa luận cụ thể và chính sách AI của trường đang chờ xác nhận. Xem [hướng dẫn chuẩn bị tài nguyên và build](BUILD.md).

## 1. Cấu trúc tách lớp của `report/`

Các tệp class, style, commands và cover ở gốc report. Frontmatter chứa phụ bìa và các mục đầu quyển. Bảng dưới đây định vị nội dung và sổ quản trị còn lại.

```text
report/
├── README.md                   # Tổng quan kiến trúc, trạng thái và quy tắc vận hành
├── STYLE_GUIDE.md              # Quy chuẩn văn phong học thuật tiếng Việt và kiểm định thực chất
├── GLOSSARY.md                 # Bảng thuật ngữ chuẩn EN–VI và ranh giới khái niệm SafeShift
├── THESIS_OUTLINE.md           # Mục lục cấp 3 (7 chương, ~67 trang linh hoạt) kèm luận điểm/nguồn/trạng thái
├── CLAIM_EVIDENCE.md           # Sổ truy vết khẳng định ↔ bằng chứng ↔ trạng thái ↔ giới hạn (CT1–CT3, E1–E5)
├── CITATION_LEDGER.md          # Sổ kiểm chứng trích dẫn 3 trạng thái (Metadata / Support / Unresolved)
├── NUMBERS_LEDGER.md           # Sổ truy nguồn cơ học từng con số tổng hợp kèm SHA256 nguồn
├── AI_USE_LOG.md               # Quy trình làm chủ nội dung Mục 8.3 và mẫu nhật ký sử dụng công cụ AI
├── BUILD.md                    # Hướng dẫn biên dịch LaTeX tái lập trên ổ D và QA PDF
├── REVIEW_CHECKLIST.md         # Checklist kiểm định hai vòng (Vĩ mô và Vi mô)
├── main.tex                    # Tệp chủ HCMUS và các chương
├── references.bib              # Các nguồn khoa học đã qua CITATION_LEDGER
├── format/
│   └── preamble.tex            # Macro cho mã trạng thái và đoạn placeholder
├── chapters/
│   ├── ch01.tex                # Placeholder Chương 1 — Giới thiệu
│   ├── ch02.tex                # Placeholder Chương 2 — Cơ sở và nghiên cứu liên quan
│   ├── ch03.tex                # Placeholder Chương 3 — Phương pháp nghiên cứu
│   ├── ch04.tex                # Bản thảo Chương 4 — Thiết lập thực nghiệm
│   ├── ch05.tex                # Placeholder Chương 5 — Kết quả
│   ├── ch06.tex                # Placeholder Chương 6 — Thảo luận
│   └── ch07.tex                # Placeholder Chương 7 — Kết luận và hướng tiếp tục
├── fixtures/
│   ├── synthetic_thesis_fixture.tex  # Fixture tổng hợp dữ liệu hư cấu để kiểm chứng chuỗi build LaTeX
│   └── synthetic_refs.bib            # Mục trích dẫn tổng hợp hư cấu (không có DOI thật/giả)
└── scripts/
    ├── build_latex.py          # Điểm vào biên dịch và QA PDF tái lập (Python stdlib, repo-relative)
    └── build_latex.ps1         # Vỏ bọc PowerShell mỏng gọi build_latex.py và ghim TEMP trên ổ D
```

## 2. Nguồn sự thật khoa học và ràng buộc bất biến

Mọi nội dung đưa vào khóa luận phải tuân thủ tuyệt đối các tài liệu nghiên cứu gốc của SafeShift:

- Kế hoạch tổng thể và khung E1–E5: `docs/research/THESIS_EXECUTION_PLAN_2026.md`
- Chuẩn bị và hợp đồng CT1–CT3: `docs/research/THESIS_CT123_PREPARATION.md`
- Protocol chia dữ liệu và chống rò rỉ: `docs/research/THESIS_DATA_PROTOCOL.md`
- Benchmark hồi cứu Full-TRAIN V1: `docs/research/FULL_TRAIN_BENCHMARK_V1.md`
- Nhật ký quyết định append-only: `docs/research/DECISIONS.md`

Các ranh giới không được phép vi phạm:
1. **CT1:** Dùng cùng một revision Qwen3 cho ba nhánh A/B/C; primary endpoint duy nhất là hiệu `B − A` trên recall Level01 toàn bộ GT Level01 trong `planned`; audit ảnh mù hoàn tất trước khi đề xuất inference mới; không mặc định bắt buộc Cohen's $\kappa$ khi chưa khóa thang đo và quy tắc xử lý thiếu.
2. **CT2:** Tách bạch trần ngân sách với mức thực dùng (`M_used <= M_cap`, `K_used <= K_cap`); nhãn tham chiếu (GT) chỉ tham gia chấm sau khi hàng đợi đã khóa; giữ nguyên ba sản phẩm nhãn dị thể và phân tích độ nhạy MiniCPM strict C1; không ghép series HNLO không tương thích.
3. **CT3:** Tách bạch kiểm chứng chức năng truy nguồn với đánh giá người dùng (study cần quyền và thiết kế duyệt riêng).
4. **Trạng thái nguồn và dữ liệu:** Bảo toàn cờ `PROVISIONAL_PRE_FINAL_ADMISSION` và `EXPLORATORY_EXPOSED_TRAIN`; giữ `TEST 1.250` ở trạng thái đóng (`CLOSED`) cho tới khi đủ quyền và giao thức đăng ký trước.

## 3. Các tham số còn mở cần Owner / GVHD xác nhận

| Tham số | Trạng thái hiện tại | Nơi cập nhật sau khi xác nhận |
| --- | --- | --- |
| Mẫu định dạng chính thức của nhà trường (khổ giấy, lề, font, cỡ chữ, giãn dòng, bìa, kiểu trích dẫn, quy tắc số thập phân) | `UNRESOLVED` | `report/format/preamble.tex`, `report/STYLE_GUIDE.md` |
| Bậc đào tạo và định mức trang thân bài (tham khảo ĐH `~67` trang vs ThS `~88` trang) | `UNRESOLVED` | `report/THESIS_OUTLINE.md` |
| Chính sách khai báo và giới hạn sử dụng công cụ AI của nhà trường / hội đồng | `UNRESOLVED` | `report/AI_USE_LOG.md` |
| Quyền xem ảnh audit CT1, quyền reviewer, nguồn validation độc lập và điều kiện mở `TEST 1.250` | `BLOCKED_PENDING_RIGHTS` | `report/CLAIM_EVIDENCE.md`, `report/THESIS_OUTLINE.md` |

## 4. Lệnh kiểm thử nhanh chuỗi biên dịch (chỉ chạy trên fixture tổng hợp)

Xem chi tiết điều kiện môi trường, cách ly ổ D và bước QA PDF tại `report/BUILD.md`. Lệnh chuẩn xuất ra thư mục Git-ignored:

```powershell
python -B report/scripts/build_latex.py `
  --source report/fixtures/synthetic_thesis_fixture.tex `
  --tex-bin $env:SAFESHIFT_TEX_BIN `
  --output-dir data/processed/thesis-build/synthetic-check `
  --qa
```

Kết quả PASS của lệnh trên chỉ xác nhận **chuỗi biên dịch LaTeX/font/tiếng Việt trên máy hiện tại hoạt động**, hoàn toàn không thay thế nghiệm thu mẫu định dạng của nhà trường.

Luôn truyền `--tex-bin` trỏ bản cài đã có (ví dụ quản trị máy trong BUILD.md). Runner chỉ hỗ trợ MiKTeX đã xác minh, dùng common triple flags và QA PyMuPDF; không probe thủ công không guard.
