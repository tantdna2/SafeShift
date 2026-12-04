# SafeShift — Trách nhiệm tác giả theo Mục 8.3 và nhật ký hỗ trợ AI

> **Trạng thái chính sách học vụ:** Quy định cụ thể của nhà trường và hội đồng về khai báo và giới hạn sử dụng công cụ AI hiện ở trạng thái **`UNRESOLVED`**. Khi có văn bản chính thức của trường, mọi giới hạn chặt hơn của nhà trường sẽ lập tức ghi đè hướng dẫn bên dưới.

## 1. Nguyên tắc làm chủ khoa học (Owner-Owned Authorship)

Khóa luận là công trình chịu trách nhiệm học thuật hoàn toàn bởi Owner. Công cụ AI chỉ đóng vai trò hỗ trợ kỹ thuật và biên tập có kiểm soát; mọi luận điểm, quyết định thiết kế, diễn giải kết quả và câu chữ trong bản nộp cuối cùng phải được Owner đọc, kiểm chứng bằng nguồn gốc và bảo vệ trực tiếp trước hội đồng.

| Vai trò của công cụ AI | Được phép / Cấm | Điều kiện kiểm chứng bắt buộc bởi Owner |
| --- | --- | --- |
| Thiết lập khung quản trị viết, sổ truy nguồn, script build LaTeX, kiểm lỗi cú pháp LaTeX/PDF | **Được phép** | Kiểm mã nguồn, chạy lệnh tái lập và đọc log/ảnh PDF thực tế. |
| Rà soát câu văn tiếng Việt do Owner viết (ngữ pháp, tính súc tích, chống lặp từ, kiểm đối chiếu thuật ngữ với `GLOSSARY.md`) | **Được phép** | Kiểm diff trước–sau để bảo đảm không thay đổi số liệu, mẫu số, phủ định, phạm vi hay mức độ khẳng định (`hedging`). |
| Phản biện cấu trúc, chỉ ra lỗ hổng lập luận, giải thích cạnh tranh bị bỏ sót hoặc lỗi vi phạm `CLAIM_EVIDENCE.md` | **Được phép** | Owner tự quyết định chấp nhận hay bác bỏ từng góp ý và tự chỉnh sửa lập luận. |
| Tự viết toàn bộ lập luận khoa học, đoạn kết quả/thảo luận thay Owner để chép thẳng vào bản nộp | **Cấm** | Vi phạm quyền làm chủ nội dung (Mục 8.3). |
| Sinh trích dẫn BibTeX/DOI chưa kiểm nguồn gốc, bịa số liệu hoặc nâng cấp trạng thái bằng chứng | **Cấm** | Mọi trích dẫn phải qua `CITATION_LEDGER.md`, mọi số liệu phải qua `NUMBERS_LEDGER.md`. |
| Tải ảnh thật, raw output, dữ liệu riêng tư hay khóa truy cập lên dịch vụ AI bên ngoài | **Cấm** | Tuân thủ `AGENTS.md` và `docs/DATA_AND_ETHICS.md`. |

## 2. Lưu ý về minh bạch mô hình và giới hạn kiểm chứng

- Khi ghi nhật ký, phân biệt profile yêu cầu, thông tin giao diện/receipt và bằng chứng serving thực tế. Trong task setup này, Orca xác nhận phiên/workspace và profile yêu cầu; chưa có bằng chứng độc lập xác nhận backend serving và effort hiệu lực.
- **Không dùng công cụ AI detector** để "chứng minh" hay "viết lại cho giống người" (xem `report/STYLE_GUIDE.md` §6). Bốn bài kiểm thực chất (truy nguồn, mạch lập luận, độ chính xác khái niệm/mẫu số và khả năng bảo vệ trực tiếp của Owner) là tiêu chuẩn duy nhất.

## 3. Mẫu nhật ký phục vụ mục "Tuyên bố sử dụng công cụ AI"

Ghi bổ sung một dòng cho mỗi phiên hỗ trợ có tác động tới cấu trúc, biên tập hoặc hạ tầng biên dịch của khóa luận (không ghi nội dung nhạy cảm hay dữ liệu riêng tư):

| Mã phiên | Ngày | Phần khóa luận / Tệp liên quan | Công cụ và cấu hình hiển thị | Mục đích sử dụng cụ thể | Cách Owner kiểm chứng và quyết định cuối cùng |
| --- | --- | --- | --- | --- | --- |
| `SETUP-COORD` | `2026-12-03`–`2026-12-04` | Quản trị report/, skill và fixture | Coordinator Codex, yêu cầu Sol High; serving/effort chưa xác minh độc lập | Điều phối, tích hợp, sửa ledgers; không viết lập luận khoa học chính thức | Owner cấp task; nghiệm thu cuối còn chờ |
| `SETUP-CANDIDATES` | `2026-12-03` | Bốn ứng viên guidance-only ở scratch | Worker chuẩn bị Codex, yêu cầu Astra High | Chuyển thể nguồn ghim, giữ LICENSE và hash, không xem đầu ra đánh giá | Kiểm hash/nguồn/giấy phép; chọn một skill có điều kiện, Owner chưa duyệt bản nộp |
| `SETUP-REPORT-RUNNER` | `2026-12-03`–`2026-12-04` | Docs report/, neutral preamble, placeholder, runner | Worker tác giả Antigravity, yêu cầu Neon High | Soạn hạ tầng kỹ thuật, build/render fixture, sửa guard; không viết khoa học thay Owner | Audit chỉ ra lỗi runner/placeholder; Coordinator sửa và tái kiểm, không kế thừa PASS cũ |
| `SETUP-EDITING-ARMS` | `2026-12-03`–`2026-12-04` | Scratch A1/A2/B1/B2 và ablation T6 | Worker độc lập Codex Astra High / Antigravity Neon High theo nhánh | Biên tập sáu tác vụ hư cấu; không dùng văn bản này làm kết quả nghiên cứu | Giữ mọi đầu ra, oracle và review; ghi cả incident và lỗi khoa học |
| `SETUP-REVIEW-AUDIT` | `2026-12-04` | Blind review, docs/skills, exact-HEAD/PDF audit | Reviewer Codex / auditor Antigravity và Codex; yêu cầu High | Kiểm độc lập ý nghĩa, số, provenance, license, code và trang in | Findings và trạng thái PASS/FAIL/BLOCKED lưu trong báo cáo setup; Owner chưa nghiệm thu |
| `SETUP-DISCOVERY` | `2026-12-04` | Skill catalog và tình huống tổng hợp | Phiên mới Codex Sol Medium / Antigravity Neon Medium | Kiểm discovery/manual load, sentinel và payload | Codex PASS; Antigravity retry phiên mới PASS ngày04/12, catalog11/22 và tình huống đã kiểm; receipt trong hồ sơ setup |

Khi bắt đầu hiệu đính bản thảo thật, bổ sung phiên/ngày, mục được xử lý, công cụ/profile có bằng chứng, loại sửa và quyết định Owner. Không ghi đã được Owner xác minh nếu mới chỉ có kiểm tra của agent. Công cụ AI không được ghi thành đồng tác giả.

## 4. Tích hợp template HCMUS — 04/12/2026

| Vai trò | Công cụ/profile yêu cầu | Phạm vi hỗ trợ | Kiểm chứng và trạng thái |
|---|---|---|---|
| Coordinator | Orca/Codex Sol High | Đối chiếu quyền, duyệt đúng danh sách dependency D-only, metadata Khoa Toán–Tin/ngành Khoa học dữ liệu do Owner cung cấp, tích hợp PR218 | Không viết lập luận khoa học; ghi receipt và giới hạn template/logo; Owner chưa duyệt bản nộp |
| Worker triển khai | Codex Astra High | Giữ lõi HCMUS ghim, chuyển bảy chương placeholder, bootstrap overlay, build/render A/B/C tổng hợp | Profile dispatch, serving/effort thực chưa kiểm độc lập; snapshot/hash/log, audit đúng commit riêng |
| Auditor độc lập | Antigravity Neon High | Tiền kiểm nguồn/license/dependency, đối chiếu source và PDF cuối | Chỉ đọc; không tự sửa hay duyệt học vụ; mọi finding và receipt lưu trong báo cáo finalization |

Không dùng AI để tạo luận điểm, số liệu, kết quả CT1–CT3 hoặc trích dẫn khoa học chưa kiểm. Hai tóm tắt chỉ là placeholder. Task này không xác nhận chính sách AI riêng của trường.

Ngày 04/12/2026, Owner cung cấp metadata bìa cho hai sinh viên, giảng viên hướng dẫn, chương trình và năm bảo vệ. Worker Codex được giao cập nhật bìa, bỏ toàn bộ trang ghi chú bản nháp, sửa font hình mẫu trong bản kiểm kỹ thuật A và kiểm các PDF. Bản ghi công cụ và biên bản ở `thesis-writing-setup/hcmus-finalization/font-metadata/` trên D. Tên đề tài Việt/Anh, chuyên ngành và từ khóa chờ Owner xác nhận.

## Bản thảo độc lập Chương 4 ngày 04/12/2026

Orca/Codex đã hỗ trợ soạn toàn bộ câu chữ của Chương 4 từ hồ sơ phương pháp và kết quả hồi cứu có trước, đối chiếu nguồn, tích hợp BibTeX và kiểm PDF. Dispatch tiếp nối yêu cầu gpt-6.2-astra, effort high. Danh tính mô hình đang phục vụ chưa được xác thực độc lập. Hướng dẫn viết Thesis mục 8.3 (trang PDF 31) yêu cầu sinh viên tự chịu trách nhiệm lập luận, kiểm từng trích dẫn và khai báo công cụ, phiên bản, mục đích, phần áp dụng. Sinh viên cần tự đối chiếu, viết lại các phần lập luận theo hiểu biết của mình, xác nhận quy định áp dụng với khoa và bổ sung tuyên bố trong lời cam đoan hoặc phụ lục khi nộp. Bản ghi này mô tả hỗ trợ thực tế; việc xác nhận của sinh viên và xét duyệt học vụ còn chờ.

## Tích hợp Chương 4 sau phản biện, 04/12/2026

Owner cấp quyền cho Orca/Codex trực tiếp soạn câu chữ Chương 4 trên các dữ kiện, phương pháp và lập luận đã xác lập. Phạm vi gồm chỉnh hai bản phản biện, kiểm nguồn, biên dịch và đọc các trang PDF. Quy định mục 8.3 về trách nhiệm lập luận của sinh viên tiếp tục áp dụng. Sinh viên cần tự kiểm, xác nhận nội dung và đưa tuyên bố về công cụ, phiên bản, mục đích và phần được hỗ trợ vào cam đoan hoặc phụ lục trước khi nộp. Các phần giữ chỗ của khóa luận còn chờ tác giả hoàn thiện.

Hai bản độc lập dùng cấu hình Orca yêu cầu và ghi nhận là Codex
`gpt-6.2-astra` High và Antigravity `gemini-4-neon` High. Hai bên đọc cùng
11 skill SafeShift đã ghim, tự nghiên cứu, viết LaTeX, build và xem PDF
trước khi khóa hash. Sau đó hai bên phản biện chéo. Astra chỉnh bản tích hợp,
Neon thực hiện audit độc lập. Bản độc lập, phản biện, manifest và receipt
được giữ riêng trong vùng dẫn xuất `data/processed/thesis-chapter4-dual-draft/`.
Thông tin cấu hình launch không phải chứng thực độc lập danh tính máy phục vụ.

Coordinator kiểm nguồn và số, chấm rubric đã khóa, quyết định nền và xử lý
bất đồng, chuyển nguồn, build lại và kiểm PDF trước PR. Phiên điều phối
được yêu cầu GPT-6.2 Sol High. Trong các lượt phục hồi, chỉ thị runtime
của phiên gốc báo `gpt-6.1-sol`; effort của lượt hiện hành chưa có phép đo
độc lập. Sai khác này được khai báo trong báo cáo tổng hợp. Điểm đánh giá
do AI thực hiện, biết ánh xạ model và chỉ xét một chương nên có giới hạn
thiên lệch. Sinh viên cần xem cả bản độc lập và bản tích hợp trước khi duyệt.
