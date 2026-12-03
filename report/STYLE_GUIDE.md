# SafeShift — Quy chuẩn văn phong học thuật tiếng Việt (`STYLE_GUIDE.md`)

Tài liệu này quy định tiêu chuẩn hành văn, phân tầng khẳng định và kiểm định chất lượng thực chất cho các chương tiếng Việt của Khóa luận SafeShift. Các quy tắc về hình thức trình bày (cỡ chữ, lề, định dạng dấu thập phân) thuộc quyền mẫu chính thức của nhà trường và chỉ dùng giá trị mặc định tạm thời khi mẫu trường còn `UNRESOLVED`.

## 1. Cấu trúc đoạn văn theo vai trò của từng chương

Mỗi đoạn văn chỉ mang **một ý trung tâm** có câu chủ đề rõ ràng. Không ép mọi đoạn vào khuôn số câu cứng và không lặp máy móc các câu mở đầu kiểu *"Điều này cho thấy..."* hay *"Kết quả chỉ ra rằng..."*.

| Chương / Phần | Mạch lập luận khuyến nghị trong từng đoạn | Điều cần tránh |
| --- | --- | --- |
| **Tổng quan (Ch. 2)** | Luận điểm tổng hợp $\rightarrow$ đối chiếu nhiều công trình theo tiêu chí $\rightarrow$ giải thích điểm chung/khác $\rightarrow$ nối về khoảng trống của SafeShift. | Tóm tắt nối đuôi kiểu *"A làm X. B làm Y. C làm Z."* không tổng hợp; chép con số SOTA khác giao thức. |
| **Phương pháp (Ch. 3)** | Lựa chọn thiết kế $\rightarrow$ lý do gắn với RQ $\rightarrow$ giả định và điều kiện áp dụng $\rightarrow$ cách kiểm chứng hoặc giới hạn. | Trình bày công thức/quy tắc mà không giải thích vì sao chọn thay vì phương án đơn giản hơn. |
| **Kết quả (Ch. 5)** | Đối tượng và phép đo $\rightarrow$ giá trị kèm tử số/mẫu số và độ bất định (nếu có) $\rightarrow$ dẫn chiếu bảng/hình cụ thể. | Chèn suy đoán nguyên nhân chưa kiểm chứng vào đoạn báo số. |
| **Thảo luận (Ch. 6)** | Tóm ngắn phát hiện $\rightarrow$ ý nghĩa đối chiếu với công trình trước $\rightarrow$ giải thích cạnh tranh (rival explanations) $\rightarrow$ giới hạn phạm vi suy luận. | Lặp nguyên văn toàn bộ bảng số từ Ch. 5; mở rộng kết luận vượt quá cohort đã đo. |

## 2. Ranh giới giữa Kết quả và Thảo luận

- **Tại Chương 5 (Kết quả):** Chỉ báo cáo những gì đã quan sát và đo lường được từ tệp nguồn có receipt hợp lệ.
  - *Sai (lẫn nguyên nhân chưa chứng minh):* "Qwen3 hạ 303/490 ảnh Level01 xuống Level02 vì xung đột tiêu chí PPE trong prompt."
  - *Đúng (tách quan sát và giả thuyết):* Ch. 5 ghi nhận số ca 303/490 từ nguồn benchmark đã niêm phong; Ch. 6 nêu xung đột giữa ví dụ PPE chung và bảng ngành là một giả thuyết cạnh tranh cần kiểm chứng qua audit ảnh mù và phép thử đối chứng A/B/C.
- **Tại Chương 6 (Thảo luận):** Diễn giải ý nghĩa trong đúng giới hạn phép so. Với CT2, phát hiện đo được là số ca **được đưa vào hàng rà soát** ở từng cặp `(M, K)` trên cohort cụ thể; không viết thành *"CT2 cải thiện an toàn vận hành"* khi chưa đo tác động xử lý của con người.

## 3. Phân tầng ngôn ngữ khẳng định (Hedging) theo mức bằng chứng

| Mức bằng chứng | Trạng thái trong sổ | Cách diễn đạt tiếng Việt chuẩn | Từ ngữ bị cấm dùng ở mức này |
| --- | --- | --- | --- |
| Quan sát hồi cứu trên TRAIN đã phơi nhiễm | `EXPLORATORY_EXPOSED_TRAIN` / `PROVISIONAL_PRE_FINAL_ADMISSION` | *"Hồ sơ hồi cứu ghi nhận..."*, *"Trên tập phát triển đã quan sát (3.763 ảnh)..."*, *"Kết quả thăm dò cho thấy..."* | *"Chứng minh"*, *"Khẳng định tổng quát"*, *"Tối ưu vận hành"* |
| Giả thuyết cơ chế chưa qua phép thử nhân quả | `HYPOTHESIS_UNVERIFIED` | *"Một cơ chế có thể là..."*, *"Cần kiểm chứng độc lập bằng..."* | *"Nguyên nhân là do..."*, *"Bắt nguồn trực tiếp từ..."* |
| Kết quả đối chứng có kiểm soát đúng giao thức | `CONFIRMED_CONTROLLED` | *"Trong điều kiện đối chứng X, phương pháp Y thay đổi chỉ số Z thêm..."* (kèm support và CI) | *"Vượt trội tuyệt đối"*, *"Giải quyết triệt để"* |
| Phần chưa chạy hoặc chưa đủ quyền | `NOT_MEASURED` / `BLOCKED_PENDING_RIGHTS` | *"Nằm ngoài phạm vi đo hiện tại"*, *"Chưa có dữ liệu kiểm chứng do..."* | Mọi câu mô phỏng như thể đã thực nghiệm xong |

## 4. Văn phong tiếng Việt tự nhiên và kỷ luật biên tập

1. **Chủ thể và động từ cụ thể:** Tránh danh hóa nặng nề kiểu văn dịch (*"Việc thực hiện sự chuẩn hóa đầu ra cho phép nâng cao tỷ lệ nhãn hợp lệ"* $\rightarrow$ *"Bước chuẩn hóa chuyển 205 đầu ra không khớp định dạng sang nhãn hợp lệ trên tập TRAIN"* khi đúng nguồn).
2. **Từ nối mang quan hệ logic thật:** Chỉ dùng *"tuy nhiên"*, *"ngược lại"*, *"vì vậy"*, *"do đó"* khi giữa hai mệnh đề có quan hệ tương phản hoặc hệ quả thực sự.
3. **Hạn chế dấu câu gượng và khuôn dẫn lặp:** Hạn chế lạm dụng dấu gạch ngang dài (`—`) để nhồi mệnh đề phụ và tránh lối mở đầu bằng nhãn lặp đi lặp lại giữa các đoạn (*"Nhận xét: ..."*, *"Kết luận: ..."*, *"Ý nghĩa: ..."*). Không cấm máy móc dấu gạch ngang ở nơi bảng/tiêu đề cần phân tách rõ.
4. **Trừu tượng hóa phù hợp người đọc (Publication-Facing Abstraction):** Trong thân bài, diễn đạt khái niệm bằng tiếng Việt học thuật dễ hiểu (ví dụ: *"tập phát triển đã được quan sát trước đó"*, *"nguồn đang chờ bước tiếp nhận cuối cùng"*). Đặt các mã trạng thái kỹ thuật (`PROVISIONAL_PRE_FINAL_ADMISSION`, `EXPLORATORY_EXPOSED_TRAIN`), mã revision và chuỗi SHA256 trong bảng phương pháp, chú thích bảng và phụ lục để bảo đảm truy nguyên đầy đủ mà không làm nặng câu văn.
5. **Bảo toàn ngữ nghĩa khi biên tập:** Sau mọi lượt rút gọn hoặc chỉnh câu, đối chiếu trực tiếp bản trước–sau về: con số, tử/mẫu số, đơn vị, phủ định, điều kiện áp dụng, mã revision, độ bất định và phạm vi cohort.

## 5. Quy tắc định dạng số, ký hiệu và bảng biểu

- **Dấu thập phân và phân cách hàng nghìn:** Quyền quyết định thuộc mẫu chính thức của nhà trường (`UNRESOLVED`). Mặc định tạm thời cho văn bản tiếng Việt là dấu phẩy cho phần thập phân (`77,92%`) và dấu chấm cho hàng nghìn (`3.763`), **nhưng tuyệt đối không đổi hàng loạt trong mã nguồn, lệnh CLI, JSON, mã TikZ/PGFPlots hoặc đường dẫn tệp**.
- **Luôn đi kèm mẫu số / support:** Không báo tỷ lệ phần trăm trần trụi ở các nhóm nhỏ (như `Level03` chỉ có 8 ảnh hoặc miền luyện kim chỉ có 9 Hazard / 8 Level01). Khi mẫu số bằng 0, ghi rõ `không xác định (undefined)`.
- **Viết tắt:** Mọi chữ viết tắt (AI, ML, CV, LLM, VLM, GT, FNR, FPR, PPE, HNLO...) phải được giải nghĩa đầy đủ ở lần xuất hiện đầu tiên trong thân bài và thống nhất với `report/GLOSSARY.md`.

- Phân biệt số ca với tỷ lệ và phần trăm với điểm phần trăm: 3 hồ sơ khác 3/10; 75,68% lên 81,13% là +5,45 điểm phần trăm. Không đổi đơn vị khi rút gọn.

## 6. Bốn bài kiểm chất lượng thực chất (không dùng AI detector)

Các công cụ phát hiện văn bản AI (AI detector) không đo được tính đúng đắn khoa học, khả năng truy nguồn hay mức độ am hiểu của tác giả, do đó **không dùng điểm số AI detector làm tiêu chí đạt/không đạt**. Chất lượng bản thảo được kiểm theo bốn tiêu chí thực chất:

1. **Truy nguồn từng câu khẳng định:** Mọi con số, kết quả và phát biểu về công trình trước phải nối ngược được về `NUMBERS_LEDGER.md`, `CLAIM_EVIDENCE.md` và `CITATION_LEDGER.md`.
2. **Mạch lập luận nhất quán:** Mỗi chương và từng đoạn phục vụ đúng câu hỏi nghiên cứu (RQ) trong `THESIS_OUTLINE.md`, không trôi phạm vi hoặc mâu thuẫn giữa Ch. 1, Ch. 3, Ch. 5 và Ch. 6.
3. **Độ chính xác khái niệm và mẫu số:** Không nhầm lẫn giữa nhãn định dạng hợp lệ và nhãn đúng, giữa hàng rà soát được đưa vào và ca được con người sửa đúng, giữa ranking và calibration.
4. **Quyền làm chủ của Owner (Mục 8.3):** Tác giả phải giải thích được lý do thiết kế, nguồn số liệu, giới hạn và các giải thích cạnh tranh của mọi đoạn văn đưa vào bản nộp (xem `report/AI_USE_LOG.md`).
