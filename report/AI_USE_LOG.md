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
| `SETUP-COORD` | `2026-12-03`–`2026-12-04` | Quản trị `report/`, ứng viên skill và fixture tổng hợp | Orca; Coordinator Codex session `61c3551c-7cab-4f28-b4d7-d7992d340d09`; yêu cầu Sol High, serving/effort chưa xác minh độc lập | Điều phối chuẩn bị, kiểm nguồn, tích hợp và sửa ledgers; không viết lập luận khoa học chính thức | Owner đã cấp task setup; nghiệm thu nội dung và đề cương cuối còn chờ |
| `SETUP-WORKERS` | `2026-12-03`–`2026-12-04` | Hướng dẫn skill, hạ tầng LaTeX, biên tập ghi chú **tổng hợp** | Codex yêu cầu Astra High, Antigravity yêu cầu Neon High; receipt Orca được lưu trong hồ sơ setup; serving chưa xác minh độc lập | Chuẩn bị hướng dẫn, kiểm thử T1–T6 và PDF hư cấu, phản biện; không dùng đầu ra fixture làm nội dung nghiên cứu | Hash, đầu vào/đầu ra và giới hạn trong báo cáo setup; Owner chưa duyệt sử dụng trong bản nộp |

Khi bắt đầu hiệu đính bản thảo thật, bổ sung phiên/ngày, mục được xử lý, công cụ/profile có bằng chứng, loại sửa và quyết định Owner. Không ghi đã được Owner xác minh nếu mới chỉ có kiểm tra của agent. Công cụ AI không được ghi thành đồng tác giả.
