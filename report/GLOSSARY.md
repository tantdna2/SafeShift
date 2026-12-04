# SafeShift — Bảng thuật ngữ chuẩn EN–VI (`GLOSSARY.md`)

Bảng này thống nhất thuật ngữ tiếng Anh – tiếng Việt và ranh giới nghĩa bắt buộc trong toàn bộ Khóa luận SafeShift. Khi thuật ngữ tiếng Anh đã phổ biến trong ngành (ví dụ: *precision*, *recall*, *benchmark*), có thể giữ nguyên hoặc kèm giải nghĩa ở lần xuất hiện đầu tiên, nhưng phải nhất quán từ Chương 1 đến Chương 7.

## 1. Thuật ngữ lĩnh vực và mô hình

| Thuật ngữ tiếng Anh | Cách dùng thống nhất trong khóa luận | Ranh giới nghĩa và lỗi cần tránh |
| --- | --- | --- |
| AI / ML / CV | Trí tuệ nhân tạo / Học máy / Thị giác máy tính | Định nghĩa đầy đủ ở lần xuất hiện đầu tiên. |
| LLM / VLM | Mô hình ngôn ngữ lớn / Mô hình thị giác–ngôn ngữ | Phân biệt rõ VLM nhận đầu vào ảnh + văn bản với mô hình thị giác thuần túy. |
| Focal model | Mô hình trọng tâm | Trong CT2 hiện tại là `Qwen3 Composite V1`. Luôn nêu đúng tên sản phẩm nhãn. |
| Peer model | Mô hình đồng đẳng (hoặc mô hình kiểm tra chéo) | Trong CT2 hiện tại là `InternVL3.5 Grammar V2` hoặc `MiniCPM Normalization V1`. |
| Label product | Sản phẩm nhãn (đầu ra nhãn hoàn chỉnh kèm cấu hình và hậu xử lý) | Không gọi đơn giản là "mô hình" khi so sánh ba hệ thống có revision, decoder và hậu xử lý khác nhau. |
| Prompt / Rubric | Lời nhắc / Bộ tiêu chí phân mức | Trong CT1, C1 là lời nhắc bất biến gốc; phân biệt quy tắc chung với bảng tiêu chí theo ngành. |
| Precedence | Thứ tự ưu tiên giữa các tiêu chí | Trong CT1, kiểm tra quy tắc ưu tiên bảng ngành khi cùng một dấu hiệu nguy cơ bị hai mục xếp mức khác nhau. |

## 2. Nhãn, trạng thái thực thi và phép đo an toàn

| Thuật ngữ tiếng Anh | Cách dùng thống nhất trong khóa luận | Ranh giới nghĩa và lỗi cần tránh |
| --- | --- | --- |
| Canonical label (`Level01`–`Level04`) | Nhãn hợp lệ theo bộ bốn mức | **Không dùng cụm "nhãn chuẩn"** vì dễ nhầm với Ground Truth. Nhãn hợp lệ chỉ nói về định dạng, không đồng nghĩa dự đoán đúng. |
| Ground Truth (GT) | Nhãn tham chiếu (GT) | Nhãn gốc của InspecSafe-V1 dùng để chấm; giữ bất biến và tuyệt đối không dùng để chọn nguồn hay xếp hạng hàng đợi. |
| Hazard / Normal | Nguy cơ (`Level01`–`Level03`) / Bình thường (`Level04`) | Phép gom nhị phân phục vụ đánh giá bỏ sót nguy cơ và báo động giả. |
| False-safe / Hazard FNR | False-safe là biến cố dự đoán `Normal` cho GT `Hazard`; số false-safe là số ca; Hazard FNR là tỷ lệ | Hazard FNR = số false-safe / support GT Hazard (749 trên TRAIN). Không đồng nhất biến cố, số đếm và tỷ lệ; không lấy tổng N làm mẫu số. |
| Severe miss | Bỏ sót nguy cơ nghiêm trọng (`Level01` $\rightarrow$ `Level04`) | Tập con của false-safe; mẫu số là toàn bộ GT `Level01` (490 trên TRAIN). |
| False Positive Rate (FPR) | Tỷ lệ báo động giả (`Normal` $\rightarrow$ `Hazard`) | Mẫu số là toàn bộ GT Normal (3.014 trên TRAIN). |
| Precision / Recall / Coverage | Giữ nguyên *precision*, *recall*, *độ phủ nhãn hợp lệ (coverage)* kèm công thức | Precision lớp = TP lớp / số dự đoán lớp đó; recall lớp = TP lớp / support GT lớp trong planned, giữ ca lỗi/thiếu trong support; valid coverage = số nhãn hợp lệ / planned. Queue precision với false-safe = số false-safe vào hàng / K_used. Không dùng chung mẫu số planned cho mọi chỉ số. Mẫu số bằng 0: ghi UNDEFINED/N/A và lý do theo hợp đồng, không tự đổi thành 0 hay bỏ dòng. Không dịch precision thành accuracy. |
| `SUCCESS` / `INVALID` / `TECHNICAL_ERROR` / `NOT_ATTEMPTED` | Giữ nguyên mã trạng thái trong bảng kỹ thuật; giải nghĩa tiếng Việt ở thân bài | Không loại âm thầm ca `INVALID` hoặc ca lỗi khỏi mẫu số `planned` hoặc support GT. |
| Strict C1 sensitivity | Phân tích độ nhạy theo định dạng C1 nghiêm ngặt | Với MiniCPM, so sánh giữa bản chưa chuẩn hóa (còn 205 `INVALID`) và bản `Normalization V1`. |

## 3. Thuật ngữ thuật toán CT2, bất định và truy nguồn CT3

| Thuật ngữ tiếng Anh | Cách dùng thống nhất trong khóa luận | Ranh giới nghĩa và lỗi cần tránh |
| --- | --- | --- |
| Eligible set | Tập ứng viên đủ điều kiện xem xét mua peer / rà soát | Trong CT2 hiện tại là các ca mô hình trọng tâm dự đoán `Level04` (2.609 ca trên TRAIN). |
| Model-call budget ($M$) | Ngân sách lượt gọi mô hình (`M_cap` trần vs `M_used` thực dùng) | `M_used = N + số lượt peer thực mua <= M_cap`. Không ép đối chứng ngẫu nhiên tiêu hết `M_cap`. |
| Review budget ($K$) | Ngân sách hồ sơ rà soát của con người (`K_cap` trần vs `K_used` thực dùng) | Luôn báo song song `K_used` và số ca tồn đọng/quá tải nếu giao thức có nhánh lỗi. |
| Review queue / Capture | Hàng rà soát / Số hoặc tỷ lệ ca mục tiêu được đưa vào hàng | **Đưa vào hàng rà soát chưa đồng nghĩa với việc con người đã phát hiện và sửa đúng.** |
| Residual false-safe / severe | Ca bỏ sót nguy cơ / bỏ sót nghiêm trọng còn sót ngoài hàng rà soát | Phải báo cùng capture để thấy phần rủi ro còn lại ngoài ngân sách $K$. |
| Calibration vs Ranking | Hiệu chuẩn xác suất vs Xếp hạng thứ tự nguy cơ | AUROC cao phản ánh khả năng xếp hạng, **không** chứng minh xác suất đã được hiệu chuẩn hay an toàn. |
| HNLO (Hazard–Normal Label Log-Odds) | Điểm log-odds/tín hiệu nội tại của mô hình trọng tâm (giữ viết tắt HNLO kèm giải nghĩa theo hợp đồng Qwen3) | Chưa phải xác suất hiệu chuẩn; chỉ so trên cùng series hợp lệ, không gộp V4 và Recovery hay tạo điểm cho peer. |
| Provenance / Lineage | Thông tin truy nguồn / Quan hệ nguồn và dẫn xuất | Tránh dịch máy móc là "dòng dõi" khi làm câu tiếng Việt khó đọc. |
| Evidence status | Trạng thái bằng chứng (`verified`, `model-generated`, `unavailable`, `conflict`) | Áp dụng cho từng mục trong giao diện CT3; không suy vùng nguy cơ từ polygon vật thể. |

## 4. Mã trạng thái quản trị khoa học

| Mã trạng thái | Diễn đạt trong thân bài tiếng Việt | Ý nghĩa quản trị |
| --- | --- | --- |
| `PROVISIONAL_PRE_FINAL_ADMISSION` | Nguồn dữ liệu và sản phẩm nhãn đang ở trạng thái tạm thời trước bước tiếp nhận cuối cùng | Không được nâng cấp thành kết quả xác nhận cuối cùng khi chưa có quyết định Final Admission. |
| `EXPLORATORY_EXPOSED_TRAIN` | Phân tích thăm dò trên tập phát triển (TRAIN) đã được quan sát | Dùng để hình thành giả thuyết và sàng lọc ứng viên; không dùng để khóa siêu tham số hay thay thế validation độc lập. |
| `TEST_1250_CLOSED` | Tập kiểm tra 1.250 ảnh đang ở trạng thái đóng | Cấm truy cập hoặc báo cáo kết quả cho đến khi có quyền và giao thức đăng ký trước. |
| `UNRESOLVED` | Tham số học vụ hoặc kỹ thuật chưa có quyết định chính thức | Phải đánh dấu mở và không tự ấn định thay nhà trường hoặc Research Lead. |

`TEST_1250_CLOSED` là shorthand của bộ tài liệu report, không phải quyết định quản trị mới. M_used tính N lượt focal cộng tổng mọi lượt peer thực dùng/mô phỏng; không chỉ số peer khác nhau.
