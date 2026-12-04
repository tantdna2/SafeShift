# Bản thảo Chương 4 — 04/12/2026

Owner cấp soạn nội dung thiết lập thực nghiệm dựa trên dữ kiện, phương pháp
và lập luận đã xác lập. Hai worker nhận cùng spec khóa từ main
`ae3d1da96d425a8a4e2040b081ce884bc7cba141`, trên hai worktree riêng.
Quyền dữ liệu, thực nghiệm và học vụ theo protocol tiếp tục áp dụng.

## Nguồn và cách đánh giá

- Hai spec cùng SHA256
  `ad05638329f1e2f674998f02fee5038b2d365a89ddb269cc2801a0de29b17f3b`.
- Rubric được khóa trước bản thảo, SHA256
  `76b8bfea456330b05820fae29e2ef0791a8f28a87c3753f7097e8d9484885cbc`.
- Cấu hình launch của A là Codex GPT-6.2 Astra High, B là Antigravity
  Gemini 4 Neon High. Cả hai đọc cùng 11 skill ghim. Serving identity
  chưa được chứng thực độc lập. Nhật ký AI ghi sai khác cấu hình điều phối.
- Hai gói đầu tiên khóa trước phản biện chéo. Coordinator biết ánh xạ
  model trước chấm, nên kết quả có giới hạn của đánh giá không mù và
  thiên lệch AI chấm AI. Điểm khóa là A 81,00 và B 84,75 trên 100.

## Lựa chọn và sửa nội dung

A được dùng làm nền văn xuôi vì mạch giải thích, mẫu số và giới hạn suy luận.
B cung cấp cấu hình, phân bố miền và minh họa phong phú hơn, nhưng cổng khoa
học chưa đạt ở quy tắc suy từ hiệu ứng chưa rõ sang bác bỏ giả thuyết CT1.
Phản biện sau khóa còn xác minh B gán một parser cho cả ba sản phẩm dù Qwen3
lịch sử dùng P2.1, khác peer strict C1. Tổng điểm không bù các lỗi này.

Phản biện Neon xác minh A thiếu thông tin môi trường, ngoại lệ resampler
FP32, thống kê miền và nguồn tham khảo, cùng mâu thuẫn trong citation ledger.
Astra tích hợp các phần có căn cứ từ B, giữ văn xuôi A và sửa những vấn đề
trọng yếu. Bảng xử lý ghi riêng từng phát hiện, căn cứ và quyết định.

Chương tích hợp trình bày dữ liệu và mẫu số, tính dị thể của sản phẩm nhãn,
thiết kế CT1 còn điều kiện, ngân sách và biên sử dụng GT của CT2, truy nguồn
CT3 và hồ sơ tái lập. Ba bảng và một sơ đồ phục vụ giải thích thiết lập.
Nguồn HNLO giữ riêng theo chuỗi. Số liệu TRAIN là hồi cứu và tạm thời,
TEST 1.250 tiếp tục đóng. Không phát sinh inference hoặc thí nghiệm mới.

## Hồ sơ cục bộ và nghiệm thu

Các sản phẩm ở vùng Git-ignored
`data/processed/thesis-chapter4-dual-draft/` tại gốc dự án.

| Thành phần | Đường dẫn dưới vùng dẫn xuất |
| --- | --- |
| Bản độc lập A, PDF 30 trang | `SAFESHIFT-CHAPTER4-DRAFT-A/` |
| Bản độc lập B, PDF 38 trang | `SAFESHIFT-CHAPTER4-DRAFT-B/` |
| Rubric, điểm và lựa chọn | `RUBRIC_CHAPTER4_FROZEN_VI.md`, `evaluation/` |
| Hai phản biện | `cross-reviews/` |
| Nguồn tích hợp và xử lý phát hiện | `integrated-candidate/` |
| Build lại từ worktree điều phối | `coordinator-build-01/` |
| Audit độc lập | `final-audit/` |
| Receipt Orca và chuyển nguồn | `receipts/` |
| Báo cáo tổng hợp cho Owner | `REPORT_CHAPTER4_DUAL_DRAFT_SYNTHESIS_VI.md` |

Bản tích hợp của tác giả và bản build lại trên worktree Coordinator đều đạt
guarded build và QA tự động, 32 trang. Neon audit độc lập PASS sáu cổng,
không còn lỗi chặn. Auditor xem đủ 32 trang và xác minh text/pixel trùng
32/32 trang giữa hai PDF. Chương 4 ở trang PDF 19–26, tức trang in 7–14.

PDF bàn giao có SHA256
`00d9004edbc1ca5823964b957ce903372928aa6094ea9000c57a325678ef844b`.
Nguồn `report/chapters/ch04.tex` trước chuẩn hóa LF khi đưa vào Git có SHA256
`3925351f77c1fc641996b75d5495c777bd1ea7e5429df777efdca4b0fbb26b34`.
Liên kết giữa bytes local, Git và PDF được lưu trong manifest bàn giao.
Audit ghi bốn điểm không chặn gồm câu khung cũ trong citation ledger cho
Chương 2, dòng nối đoạn sau hai bảng ở trang 20, mũi tên đứng ngắn ở hình
trang 24 và hai cách gọi miền vận chuyển than. Nguồn được audit được giữ
để Owner hiệu đính. Báo cáo tổng hợp cục bộ ghi exact HEAD và Draft PR.
Các chương ngoài Chương 4 còn placeholder. Sinh viên cần đọc, kiểm nguồn,
chỉnh sửa, xác nhận lập luận và khai báo AI theo mục 8.3 trước khi nộp.
Task dừng ở một Draft PR chờ Owner đọc và thẩm quyền duyệt tiếp theo.
