# SafeShift — Mục lục cấp 3 và Dàn ý lập luận (`THESIS_OUTLINE.md`)

Tài liệu này khóa dàn ý đề nghị gồm **7 chương, phân cấp tối đa mức 3** kế thừa từ bản tổng hợp nghiên cứu đã duyệt. Mọi mục đều gắn rõ **luận điểm cần trình bày**, **nguồn bằng chứng tham chiếu** và **trạng thái sẵn sàng** để ngăn việc viết vượt quá dữ liệu hiện có.

## 1. Quy ước trạng thái sẵn sàng

- `READY_RETROSPECTIVE`: Đã có nguồn tổng hợp hoặc hồ sơ truy nguyên được niêm phong trên tập phát triển TRAIN (giữ nguyên cờ `PROVISIONAL_PRE_FINAL_ADMISSION` và `EXPLORATORY_EXPOSED_TRAIN`).
- `DESIGN_ONLY`: Đã có hợp đồng thiết kế, câu hỏi nghiên cứu hoặc khung phương pháp đã chốt, nhưng chưa có số liệu thực nghiệm xác nhận.
- `BLOCKED_PENDING_EXPERIMENT_OR_RIGHTS`: Chỉ được điền số liệu khi hoàn tất thực nghiệm được cấp quyền (audit ảnh mù, inference A/B/C, validation độc lập, study người dùng, hoặc mở `TEST 1.250`).
- `WRITE_LAST`: Chỉ hoàn thiện bản cuối sau khi các chương kết quả đạt đủ bằng chứng và Owner chốt diễn giải cuối cùng.

- `PENDING_LITERATURE_VERIFICATION`: chờ đọc toàn văn/kiểm citation, không phụ thuộc quyền inference hay ảnh riêng.

## 2. Dự toán phân bổ trang thân bài (linh hoạt, không phải luật trường)

Phân bổ sau dùng làm mốc cân đối nội dung cho thân bài (không tính phần đầu, tài liệu tham khảo và phụ lục). Tỷ lệ chính thức sẽ điều chỉnh theo mẫu và bậc đào tạo do nhà trường xác nhận (`UNRESOLVED`).

| Chương | Tiêu đề | Tham khảo Đại học (`~67` trang) | Tỷ lệ ước lượng (ĐH) | Phương án dự phòng Thạc sĩ (`~88` trang) |
| --- | --- | ---: | ---: | ---: |
| Ch. 1 | Giới thiệu | 6 | 9,0% | 8 |
| Ch. 2 | Cơ sở và nghiên cứu liên quan | 15 | 22,4% | 20 |
| Ch. 3 | Phương pháp nghiên cứu | 15 | 22,4% | 20 |
| Ch. 4 | Thiết lập thực nghiệm | 9 | 13,4% | 11 |
| Ch. 5 | Kết quả | 13 | 19,4% | 17 |
| Ch. 6 | Thảo luận | 7 | 10,4% | 10 |
| Ch. 7 | Kết luận và hướng tiếp tục | 2 | 3,0% | 2 |
| **Tổng thân bài** | **7 chương** | **67** | **100,0%** | **88** |

**Phần đầu đề nghị:** Bìa theo mẫu trường, lời cam đoan và tuyên bố sử dụng công cụ AI (theo `AI_USE_LOG.md`), tóm tắt tiếng Việt/tiếng Anh (`WRITE_LAST`), từ khóa, mục lục, danh mục bảng/hình/viết tắt/ký hiệu.
**Phần cuối đề nghị:** Tài liệu tham khảo (chỉ lấy từ mục đã xác minh trong `CITATION_LEDGER.md`), phụ lục prompt/cấu hình/định nghĩa chỉ số, bảng mở rộng, phụ lục truy nguồn và tái lập (không chứa ảnh thật, raw hoặc secrets).

---

## 3. Dàn ý chi tiết cấp 3 (Luận điểm — Nguồn bằng chứng — Trạng thái)

### Chương 1. Giới thiệu (`~6` trang)

| Mục | Luận điểm cần trình bày | Nguồn bằng chứng tham chiếu | Trạng thái |
| --- | --- | --- | --- |
| **1. Giới thiệu** | Sai mức nguy cơ trong giám sát an toàn công nghiệp đặt ra đồng thời ba yêu cầu: chất lượng phân mức, kiểm soát chi phí rà soát và khả năng kiểm chứng quyết định. | `docs/research/THESIS_EXECUTION_PLAN_2026.md`; `docs/research/FULL_TRAIN_BENCHMARK_V1.md` | `DESIGN_ONLY` |
| 1.1 Bối cảnh và vấn đề nghiên cứu | Phân loại nguy cơ có hậu quả sai lầm bất đối xứng nên cần đánh giá vượt khỏi một chỉ số tổng hợp duy nhất. | `docs/research/FULL_TRAIN_BENCHMARK_V1.md`; `CITATION_LEDGER.md` (InspecSafe-V1) | `READY_RETROSPECTIVE` |
| 1.1.1 Nhiệm vụ và đầu vào–đầu ra | SafeShift đánh giá ảnh công nghiệp theo bốn mức nhãn (`Level01`–`Level04`) ở cấp ảnh kèm trạng thái hợp lệ. | `docs/research/FULL_TRAIN_BENCHMARK_V1.md`; `configs/pilot/classification_c1.txt` | `READY_RETROSPECTIVE` |
| 1.1.2 Vấn đề từ baseline | Quan sát baseline hồi cứu cho thấy các mẫu lỗi lớn và bất đối xứng, tạo động lực thiết kế phép thử nhưng chưa xác định được nguyên nhân thị giác. | `docs/research/FULL_TRAIN_BENCHMARK_V1.md` (Nhóm lỗi A–E); `NUMBERS_LEDGER.md` | `READY_RETROSPECTIVE` |
| 1.2 Mục đích, RQ và mục tiêu | Ba câu hỏi nghiên cứu bám trục CT1–CT3 đòi hỏi ba dạng bằng chứng tách biệt: đối chứng chất lượng, sàng lọc có ngân sách và truy nguồn kiểm toán. | `docs/research/THESIS_CT123_PREPARATION.md`; `docs/research/DECISIONS.md` | `DESIGN_ONLY` |
| 1.2.1 Mục tiêu chung và cụ thể | Mỗi mục tiêu xác định rõ đối tượng, phép so sánh, chỉ số chính và tiêu chí có thể kiểm tra. | `docs/research/THESIS_CT123_PREPARATION.md`; `docs/research/THESIS_EXECUTION_PLAN_2026.md` | `DESIGN_ONLY` |
| 1.2.2 Ma trận truy vết | Mỗi RQ được ánh xạ tường minh tới phương pháp, bảng kết quả và giới hạn, kể cả phần chưa đủ bằng chứng. | `report/CLAIM_EVIDENCE.md`; `docs/research/THESIS_CT123_PREPARATION.md` | `DESIGN_ONLY` |
| 1.3 Phạm vi và đóng góp dự kiến | Phạm vi hồi cứu, đối chứng có điều kiện và truy nguồn xác định ranh giới của mọi kết luận có thể đạt. | `docs/research/THESIS_DATA_PROTOCOL.md`; `docs/research/THESIS_CT123_PREPARATION.md` | `DESIGN_ONLY` |
| 1.3.1 Phạm vi dữ liệu và quyền | TRAIN 3.763 ảnh đã phơi nhiễm phục vụ phân tích hồi cứu; đánh giá xác nhận có vai trò riêng và TEST 1.250 còn khóa. Không suy hai split độc lập: hồ sơ kế thừa có 7 cặp exact xuyên split; giữ full split planned, freeze và sensitivity overlap qua custodian theo protocol/quyền. | `docs/research/THESIS_DATA_PROTOCOL.md`; `docs/PROJECT_STATE.md` | `READY_RETROSPECTIVE` |
| 1.3.2 Đóng góp và điều kiện nghiệm thu | Đóng góp thực nghiệm (CT1), thuật toán (CT2) và công cụ truy nguồn (CT3) chỉ được xác nhận khi hoàn tất bằng chứng tương ứng. | `docs/research/THESIS_CT123_PREPARATION.md`; `report/CLAIM_EVIDENCE.md` | `WRITE_LAST` |
| 1.4 Cấu trúc khóa luận | Bảy chương liên kết liên tục từ vấn đề, nền tảng, phương pháp, thiết lập, phát hiện đến thảo luận và hướng tiếp tục. | `report/THESIS_OUTLINE.md` | `WRITE_LAST` |

### Chương 2. Cơ sở và nghiên cứu liên quan (`~15` trang)

| Mục | Luận điểm cần trình bày | Nguồn bằng chứng tham chiếu | Trạng thái |
| --- | --- | --- | --- |
| **2. Cơ sở và nghiên cứu liên quan** | Khoảng trống nghiên cứu phải được xác lập qua tổng hợp thiết kế và giao thức bằng chứng, không liệt kê tác giả rời rạc. | `report/CITATION_LEDGER.md` | `DESIGN_ONLY` |
| 2.1 Khái niệm trực tiếp phục vụ phương pháp | Nền tảng về VLM, nhãn có cấu trúc và phép đo an toàn cần đủ chặt để đọc hiểu giao thức SafeShift. | `report/GLOSSARY.md`; `report/CITATION_LEDGER.md` | `DESIGN_ONLY` |
| 2.1.1 VLM và đầu ra có cấu trúc | Quá trình sinh nhãn, ràng buộc bộ giải mã (decoder) và bộ phân tích cú pháp (parser) cùng cấu thành sản phẩm nhãn được chấm. | `docs/research/FULL_TRAIN_BENCHMARK_V1.md`; `docs/research/INTERNVL_GRAMMAR_SCIENCE_V1.md`; `docs/research/MINICPM_FULLTRAIN_NORMALIZATION_V1.md` | `READY_RETROSPECTIVE` |
| 2.1.2 Lỗi an toàn, xếp hạng và hiệu chuẩn | Phát hiện lỗi, xếp hạng mức độ rủi ro và xác suất được hiệu chuẩn là ba đại lượng riêng biệt với giả định kiểm chứng khác nhau. | `CITATION_LEDGER.md` (Guo 2017; Geifman & El-Yaniv 2017; Ovadia 2019); `docs/research/THESIS_CT123_PREPARATION.md` | `DESIGN_ONLY` |
| 2.2 Nhận diện nguy cơ bằng CV/VLM | Các công trình trước cần được so sánh đồng thời theo nhiệm vụ, hệ nhãn, nguồn dữ liệu và giao thức đánh giá. | `report/CITATION_LEDGER.md` (cần mở rộng và xác minh toàn văn) | `PENDING_LITERATURE_VERIFICATION` |
| 2.2.1 Dữ liệu và tiêu chí mức nguy cơ | Quy tắc gán nhãn, cấu trúc phân cấp mức độ và miền ảnh quyết định tính so sánh giữa các bộ chuẩn. | `CITATION_LEDGER.md` (InspecSafe-V1 Liu 2026); `docs/research/THESIS_DATA_PROTOCOL.md` | `PENDING_LITERATURE_VERIFICATION` |
| 2.2.2 Đánh giá và phân tích lỗi | Chỉ các phép so giữ cùng điều kiện mới tách biệt được điểm mạnh và cơ chế sai của mô hình. | `report/CITATION_LEDGER.md`; `docs/research/FULL_TRAIN_BENCHMARK_V1.md` | `PENDING_LITERATURE_VERIFICATION` |
| 2.3 Sàng lọc và kiểm toán quyết định | Tín hiệu đồng đẳng (peer) và hệ thống truy nguồn cần được đánh giá gắn với chi phí thực và nhiệm vụ kiểm tra cụ thể. | `CITATION_LEDGER.md` (Geifman & El-Yaniv 2017; Jacovi & Goldberg 2020) | `DESIGN_ONLY` |
| 2.3.1 Bất đồng và review có ngân sách | Một tín hiệu hữu ích về mặt xếp hạng tổng thể chưa tự bảo đảm lợi ích tối ưu dưới mọi cặp ngân sách $(M, K)$. | `docs/research/THESIS_CT123_PREPARATION.md`; `report/CITATION_LEDGER.md` | `DESIGN_ONLY` |
| 2.3.2 Chứng cứ và vai trò người rà soát | Thông tin truy nguồn là điều kiện cần để kiểm toán quyết định nhưng không đồng nghĩa với giải thích thị giác trung thực. | `CITATION_LEDGER.md` (Jacovi & Goldberg 2020); `docs/research/THESIS_CT123_PREPARATION.md` | `DESIGN_ONLY` |
| 2.4 Tổng hợp và khoảng trống | Ma trận công trình chỉ rõ khoảng trống mà CT1–CT3 trực tiếp giải quyết và những chiều chưa thể so sánh thẳng. | `report/CITATION_LEDGER.md`; `report/CLAIM_EVIDENCE.md` | `PENDING_LITERATURE_VERIFICATION` |

### Chương 3. Phương pháp nghiên cứu (`~15` trang)

| Mục | Luận điểm cần trình bày | Nguồn bằng chứng tham chiếu | Trạng thái |
| --- | --- | --- | --- |
| **3. Phương pháp nghiên cứu** | Mỗi lựa chọn thiết kế được biện minh bằng câu hỏi nghiên cứu tương ứng và điều kiện kiểm chứng phản bác được. | `docs/research/THESIS_EXECUTION_PLAN_2026.md`; `docs/research/THESIS_CT123_PREPARATION.md` | `DESIGN_ONLY` |
| 3.1 Khung đánh giá và sản phẩm nhãn | Các sản phẩm nhãn dị thể cần được định danh rõ cấu hình và hậu xử lý trước khi diễn giải bất kỳ khác biệt nào. | `docs/research/FULL_TRAIN_BENCHMARK_V1.md`; `docs/research/QWEN3_FULL_TRAIN_COMPOSITE_V1.md` | `READY_RETROSPECTIVE` |
| 3.1.1 Bốn mức, status và mẫu số | Nhãn hợp lệ về định dạng tách biệt với dự đoán đúng; ca lỗi/thiếu (`INVALID`, `TECHNICAL_ERROR`, `NOT_ATTEMPTED`) được giữ trong mẫu số `planned`. | `docs/research/FULL_TRAIN_BENCHMARK_V1.md`; `report/GLOSSARY.md` | `READY_RETROSPECTIVE` |
| 3.1.2 Benchmark và truy nguyên hồ sơ | Đối chiếu trên cùng danh sách ID và kiểm tra nguyên trạng đầu ra lưu tạo nền tảng sạch cho giả thuyết can thiệp. | `docs/research/FULL_TRAIN_BENCHMARK_V1.md` (3.204 đối chiếu số học, 24 ID truy nguyên) | `READY_RETROSPECTIVE` |
| 3.2 CT1: audit mù và đối chứng A/B/C | Phép thử sửa quy tắc ưu tiên bảng ngành chỉ có ý nghĩa khoa học sau khi audit ảnh mù xác nhận cơ chế và giữ nguyên mọi yếu tố khác. | `docs/research/THESIS_CT123_PREPARATION.md` (§CT1) | `DESIGN_ONLY` |
| 3.2.1 Lấy mẫu, reviewer và khóa phiếu | Quy trình làm mù và khóa phiếu theo hash tách nhận xét trực quan trên ảnh khỏi GT, dự đoán mô hình và kết luận của reviewer khác. | `docs/research/THESIS_CT123_PREPARATION.md` (§Chuẩn bị và khóa phiếu) | `DESIGN_ONLY` |
| 3.2.2 Can thiệp, endpoint và guardrail | Giữ cùng Qwen3 revision cho A (C1 gốc), B (ưu tiên bảng ngành) và C (đối chứng trung tính); `B − A` trên recall `Level01` là primary duy nhất, đi kèm các guardrail kiểm nâng mức quá tay và chi phí. | `docs/research/THESIS_CT123_PREPARATION.md` (§Thiết kế A/B/C) | `DESIGN_ONLY` |
| 3.3 CT2: thuật toán có ngân sách M/K | Lợi ích của sàng lọc có chọn lọc phải được đánh giá đồng thời theo lượt gọi mô hình thực dùng ($M$) và số hồ sơ người đọc ($K$). | `docs/research/THESIS_CT123_PREPARATION.md` (§CT2) | `READY_RETROSPECTIVE` |
| 3.3.1 Eligible và mua peer | Tập ứng viên đủ điều kiện và tập mua peer được chốt theo seed trước khi quan sát nhãn peer; GT tuyệt đối không tham gia lựa chọn. | `docs/research/THESIS_CT123_PREPARATION.md` (§CT2); `scripts/screen_full_train_triage.py` | `READY_RETROSPECTIVE` |
| 3.3.2 Ranking, đối chứng và trường hợp lỗi | Hàng đợi được khóa trước khi chấm GT; các đối chứng (random, focal-only, HNLO phụ theo nguồn) và nhánh lỗi/overload tuân theo giao thức đã định trước. | `docs/research/THESIS_CT123_PREPARATION.md` (§CT2); `report/GLOSSARY.md` | `DESIGN_ONLY` |
| 3.4 CT3: truy nguồn và trạng thái chứng cứ | Hồ sơ kiểm toán phải phân biệt rõ dữ liệu gốc đã xác minh, nhãn sinh bởi mô hình, dữ liệu dẫn xuất và phần thiếu căn cứ. | `docs/research/THESIS_CT123_PREPARATION.md` (§CT3) | `DESIGN_ONLY` |
| 3.4.1 Dữ liệu và quyền truy cập | Kiểm soát quyền theo từng mục dữ liệu, xác minh digest và nhật ký sự kiện append-only; dừng hiển thị mục khi sai hash/nguồn. | `docs/research/THESIS_CT123_PREPARATION.md` (§CT3) | `DESIGN_ONLY` |
| 3.4.2 Kiểm chức năng và đánh giá người có điều kiện | Kiểm thử toàn vẹn/quyền (phạm vi chức năng) và thí nghiệm người dùng đối chứng trả lời hai câu hỏi khác nhau và được thiết kế tách biệt. | `docs/research/THESIS_CT123_PREPARATION.md` (§CT3) | `DESIGN_ONLY` |
| 3.5 Giao thức E1–E5 và bất định | Năm trục E1 (đối chứng cùng giao thức), E2 (ablation), E3 (stress), E4 (phân tích ca) và E5 (tái lập) cùng bảo đảm tính phản bác cho từng RQ. | `docs/research/THESIS_EXECUTION_PLAN_2026.md`; `docs/research/THESIS_CT123_PREPARATION.md` | `DESIGN_ONLY` |

### Chương 4. Thiết lập thực nghiệm (`~9` trang)

| Mục | Luận điểm cần trình bày | Nguồn bằng chứng tham chiếu | Trạng thái |
| --- | --- | --- | --- |
| **4. Thiết lập thực nghiệm** | Mọi thông số để tái lập được công bố kèm ranh giới nguồn dữ liệu, quyền truy cập và phân biệt rõ phần đã chạy với phần dự kiến. | `docs/research/THESIS_CT123_PREPARATION.md`; `docs/research/THESIS_DATA_PROTOCOL.md` | `DESIGN_ONLY` |
| 4.1 Dữ liệu và phân vai | Số lượng mẫu, phân bố lớp $\times$ miền và lịch sử phơi nhiễm xác định chính xác phạm vi đánh giá được phép. | `docs/research/FULL_TRAIN_BENCHMARK_V1.md`; `docs/research/THESIS_DATA_PROTOCOL.md` | `READY_RETROSPECTIVE` |
| 4.1.1 Thống kê và nhãn tham chiếu | Phân bố mất cân bằng mạnh (749 Hazard vs 3.014 Normal; 8 `Level03`) chi phối trực tiếp support và độ tin cậy của từng chỉ số. | `docs/research/FULL_TRAIN_BENCHMARK_V1.md`; `report/NUMBERS_LEDGER.md` | `READY_RETROSPECTIVE` |
| 4.1.2 Nguồn, trùng lặp và giới hạn tiếp cận | 44 cặp exact duplicate trong TRAIN, 7 cặp xuyên split và các nhóm nguồn chưa biết giới hạn giả định độc lập và yêu cầu grouped validation/TEST. | `docs/research/THESIS_DATA_PROTOCOL.md`; `docs/research/THESIS_CT123_PREPARATION.md` | `READY_RETROSPECTIVE` |
| 4.2 Mô hình, prompt và môi trường | Revision mô hình, prompt, cấu hình sinh, parser và runtime định danh duy nhất từng sản phẩm và từng nhánh thí nghiệm. | `docs/research/FULL_TRAIN_BENCHMARK_V1.md`; `configs/analysis/full_train_benchmark.v1.json` | `READY_RETROSPECTIVE` |
| 4.2.1 Cấu hình đã có | Mô tả chính xác cấu hình, bộ giải mã, bộ chuẩn hóa và chuỗi nguồn của ba sản phẩm baseline và MiniCPM strict C1. | `docs/research/QWEN3_FULL_TRAIN_COMPOSITE_V1.md`; `docs/research/MINICPM_FULLTRAIN_NORMALIZATION_V1.md`; `docs/research/INTERNVL_GRAMMAR_SCIENCE_V1.md` | `READY_RETROSPECTIVE` |
| 4.2.2 Cấu hình đối chứng khi được duyệt | Các prompt B/C và cấu hình chạy mới chỉ được chuyển từ trạng thái dự kiến sang đã thực thi khi có receipt đúng nguồn. | `docs/research/THESIS_CT123_PREPARATION.md` (§Thiết kế A/B/C) | `BLOCKED_PENDING_EXPERIMENT_OR_RIGHTS` |
| 4.3 Ngân sách, đối chứng và chi phí | Phân biệt chặt chẽ giữa trần ngân sách kế hoạch, lượt gọi thực dùng và thời gian/tài nguyên thực đo. | `docs/research/THESIS_CT123_PREPARATION.md` (§CT2, §Tài nguyên) | `READY_RETROSPECTIVE` |
| 4.3.1 Screening M/K và seed | Lưới thăm dò gồm 3 trần $M$ (`4.139; 4.891; 6.372`), 4 trần $K$ (`37; 188; 376; 1.133`) và 20 seed (`0..19`, tạo 240 tổ hợp seed/M/K) đo độ nhạy chính sách trên cùng cohort. | `docs/research/THESIS_CT123_PREPARATION.md`; `report/NUMBERS_LEDGER.md` | `READY_RETROSPECTIVE` |
| 4.3.2 Chi phí, lỗi và điều kiện dừng | Công bố đầy đủ dự toán GPU/reviewer, các lượt thất bại, tồn đọng quá tải và phần tài nguyên chưa được đo trực tiếp. | `docs/research/THESIS_CT123_PREPARATION.md` | `BLOCKED_PENDING_EXPERIMENT_OR_RIGHTS` |
| 4.4 Kiểm thử CT3 và hồ sơ tái lập | Fixture tổng hợp phục vụ kiểm thử chức năng được định danh, chấm và báo cáo tách biệt hoàn toàn với study người dùng thật. | `docs/research/THESIS_CT123_PREPARATION.md` (§CT3); `report/BUILD.md` | `DESIGN_ONLY` |

### Chương 5. Kết quả (`~13` trang)

| Mục | Luận điểm cần trình bày | Nguồn bằng chứng tham chiếu | Trạng thái |
| --- | --- | --- | --- |
| **5. Kết quả** | Phát hiện được sắp xếp theo đơn vị bằng chứng và câu hỏi nghiên cứu, giữ ranh giới nghiêm ngặt với phần diễn giải nguyên nhân. | `report/STYLE_GUIDE.md`; `report/NUMBERS_LEDGER.md` | `READY_RETROSPECTIVE` |
| 5.1 Baseline hồi cứu | Benchmark Full-TRAIN (trạng thái tạm thời) mô tả định lượng cấu trúc lỗi và tính dị thể của ba sản phẩm đã lưu. | `docs/research/FULL_TRAIN_BENCHMARK_V1.md` (benchmark SHA256 `88e9bfe0...`) | `READY_RETROSPECTIVE` |
| 5.1.1 Kết quả lớp/miền và cặp | Ma trận nhầm lẫn 4×5 (gồm `INVALID`), support từng lớp/miền và đối chiếu cặp cho thấy sai sót tập trung không đồng đều. | `docs/research/FULL_TRAIN_BENCHMARK_V1.md`; `report/NUMBERS_LEDGER.md` | `READY_RETROSPECTIVE` |
| 5.1.2 Sensitivity và truy nguyên A–E | Độ nhạy MiniCPM strict C1 $\rightarrow$ V1 (+5,45 điểm phần trăm accuracy từ 205 Normal, 0 đổi false-safe) và hồ sơ 24 ID truy nguyên 5 nhóm A–E làm rõ giới hạn so sánh. | `docs/research/FULL_TRAIN_BENCHMARK_V1.md` (biên bản truy nguyên SHA256 `9606d6f6...`) | `READY_RETROSPECTIVE` |
| 5.2 CT1 | Kết quả audit ảnh mù và phép so A/B/C chỉ được công bố sau khi có đủ quyền và hoàn tất thực nghiệm có receipt. | `docs/research/THESIS_CT123_PREPARATION.md` (§CT1) | `BLOCKED_PENDING_EXPERIMENT_OR_RIGHTS` |
| 5.2.1 Phiếu và đồng thuận | Báo cáo số phiếu, support từng nhóm nguyên nhân, tỷ lệ thiếu căn cứ và mức đồng thuận/bất đồng theo mẫu số đúng nhóm. | Chờ hồ sơ khóa phiếu audit CT1 | `BLOCKED_PENDING_EXPERIMENT_OR_RIGHTS` |
| 5.2.2 Primary và guardrail | Báo cáo bảng đối chiếu cặp cho primary `B − A` recall `Level01`, các đối chiếu `01→02`, `B − C`, `C − A`, guardrail và độ bất định theo giao thức. | Chờ receipt inference A/B/C | `BLOCKED_PENDING_EXPERIMENT_OR_RIGHTS` |
| 5.3 CT2 | Kết quả screening hồi cứu trên TRAIN và kết quả xác nhận độc lập (nếu có) mang nhãn trạng thái tách biệt. | `docs/research/THESIS_CT123_PREPARATION.md` (§Kết quả screening TRAIN) | `READY_RETROSPECTIVE` |
| 5.3.1 Screening theo M/K | Báo cáo đủ cả ngân sách thuận lợi lẫn bất lợi, cho thấy khả năng đảo thứ tự chính sách theo $K$ (ví dụ $K=37$ so với $K=188$). | `docs/research/THESIS_CT123_PREPARATION.md` (`screening.json` SHA256 `b4b90d39...`) | `READY_RETROSPECTIVE` |
| 5.3.2 Đánh giá xác nhận nếu có | Chỉ nguồn validation độc lập hoặc tập kiểm tra được cấp phép mới bổ sung bằng chứng xác nhận cho ứng viên chọn từ screening. | Chờ nguồn validation độc lập / quyền mở `TEST 1.250` | `BLOCKED_PENDING_EXPERIMENT_OR_RIGHTS` |
| 5.4 Độ bền, chi phí và ca lỗi | Các kiểm tra E3/E4 và chi phí thực đo bổ sung ranh giới thực tế cho hiệu năng tổng hợp. | `docs/research/THESIS_CT123_PREPARATION.md` (§E1–E5) | `BLOCKED_PENDING_EXPERIMENT_OR_RIGHTS` |
| 5.4.1 Nhóm, thiếu dữ liệu và workload | Phân tích theo miền/lớp nhỏ, tình huống thiếu tín hiệu peer và trạng thái quá tải hàng đợi không bị che khuất bởi trung bình gộp. | `docs/research/FULL_TRAIN_BENCHMARK_V1.md` (theo miền); chờ stress mới cho CT1/CT2 | `BLOCKED_PENDING_EXPERIMENT_OR_RIGHTS` |
| 5.4.2 Ca trước–sau và chi phí | Báo cáo cân bằng các ca tốt lên, không đổi và xấu đi cùng chi phí tính toán/rà soát có chứng từ thực đo. | Chờ dữ liệu E4 trước–sau và receipt tài nguyên | `BLOCKED_PENDING_EXPERIMENT_OR_RIGHTS` |
| 5.5 CT3 | Độ đúng chức năng truy nguồn và tác động tới người rà soát được báo cáo bằng hai hệ kiểm chứng riêng. | `docs/research/THESIS_CT123_PREPARATION.md` (§CT3) | `BLOCKED_PENDING_EXPERIMENT_OR_RIGHTS` |
| 5.5.1 Kiểm toàn vẹn và quyền | Kết quả kiểm thử chức năng xác định rõ các lỗi sai hash, thiếu nguồn, sai quyền và cờ bằng chứng mà hệ thống phát hiện được. | Chờ implementation và test thật của CT3 | `BLOCKED_PENDING_EXPERIMENT_OR_RIGHTS` |
| 5.5.2 Study có điều kiện | Thời gian và độ chính xác rà soát của con người chỉ được báo cáo nếu có study đủ quyền và thiết kế đã duyệt. | Chờ phê duyệt và thực hiện study CT3 | `BLOCKED_PENDING_EXPERIMENT_OR_RIGHTS` |

### Chương 6. Thảo luận (`~7` trang)

| Mục | Luận điểm cần trình bày | Nguồn bằng chứng tham chiếu | Trạng thái |
| --- | --- | --- | --- |
| **6. Thảo luận** | Ý nghĩa khoa học và thực tiễn của từng phát hiện được giới hạn chặt theo thiết kế thí nghiệm, nguồn dữ liệu và điều chưa đo. | `report/CLAIM_EVIDENCE.md`; `report/STYLE_GUIDE.md` | `WRITE_LAST` |
| 6.1 Câu trả lời theo RQ và nghiên cứu trước | Đặt phát hiện của CT1 và CT2 trong đúng phép so sánh và bối cảnh công trình liên quan đã tổng hợp ở Chương 2. | Ch. 2, Ch. 5; `report/CLAIM_EVIDENCE.md` | `WRITE_LAST` |
| 6.1.1 CT1 và giải thích cạnh tranh | Tách bạch bằng chứng giữa xung đột tiêu chí (rubric), tín hiệu thị giác khó thấy, sai ngành và đặc thù GT gốc. | `docs/research/FULL_TRAIN_BENCHMARK_V1.md`; kết quả audit & A/B/C khi có | `WRITE_LAST` |
| 6.1.2 CT2 và đánh đổi chi phí | Phân tích sự đánh đổi giữa lượt gọi peer ($M$), tải đọc của con người ($K$), rủi ro còn sót và lý do chính sách tối ưu thay đổi theo $K$. | `docs/research/THESIS_CT123_PREPARATION.md` (§Kết quả screening TRAIN) | `WRITE_LAST` |
| 6.2 CT3 và ý nghĩa ứng dụng | Truy nguồn và cờ trạng thái là điều kiện tối thiểu cho kiểm toán an toàn, nhưng chưa thay thế được đánh giá quyết định thực tế của con người. | `docs/research/THESIS_CT123_PREPARATION.md` (§CT3) | `WRITE_LAST` |
| 6.3 Mối đe dọa tính hợp lệ | Hệ thống hóa các mối đe dọa từ phơi nhiễm TRAIN, tính dị thể giữa ba sản phẩm, trùng lặp nguồn và support hiếm. | `docs/research/THESIS_DATA_PROTOCOL.md`; `docs/research/FULL_TRAIN_BENCHMARK_V1.md` | `DESIGN_ONLY` |
| 6.3.1 Internal và construct validity | Phân tích tác động của thiết kế đối chứng, định nghĩa nhãn/mẫu số và sự tách biệt giữa "đưa vào hàng" với "xử lý an toàn". | `docs/research/THESIS_CT123_PREPARATION.md`; `report/CLAIM_EVIDENCE.md` | `DESIGN_ONLY` |
| 6.3.2 External và conclusion validity | Phân tích giới hạn khái quát hóa do số nguồn/miền, sự phụ thuộc cụm ảnh trùng và độ rộng khoảng bất định ở lớp hiếm (`Level03`, luyện kim). | `docs/research/THESIS_DATA_PROTOCOL.md`; `report/NUMBERS_LEDGER.md` | `DESIGN_ONLY` |
| 6.4 Đạo đức, tài nguyên và giới hạn còn mở | Nêu rõ giới hạn bản quyền/quyền truy cập ảnh, trách nhiệm phê duyệt của con người trong bài toán an toàn và chi phí triển khai. | `docs/DATA_AND_ETHICS.md`; `docs/research/THESIS_CT123_PREPARATION.md` | `DESIGN_ONLY` |

### Chương 7. Kết luận và hướng tiếp tục (`~2` trang)

| Mục | Luận điểm cần trình bày | Nguồn bằng chứng tham chiếu | Trạng thái |
| --- | --- | --- | --- |
| **7. Kết luận và hướng tiếp tục** | Khép lại từng câu hỏi nghiên cứu bằng phân định rõ phần đã có căn cứ và phần còn bỏ ngỏ. | Ch. 1, Ch. 5, Ch. 6; `report/CLAIM_EVIDENCE.md` | `WRITE_LAST` |
| 7.1 Trả lời RQ và đóng góp thực đạt | Tóm tắt súc tích các kết quả thực đạt, không đưa thêm phát hiện mới và không nâng cấp kết quả tạm thành kết quả xác nhận. | `report/CLAIM_EVIDENCE.md`; Ch. 5 | `WRITE_LAST` |
| 7.2 Hướng tiếp tục có điều kiện | Mỗi bước mở rộng (validation độc lập, mở `TEST 1.250`, calibration đủ điều kiện, study CT3) gắn rõ nguồn dữ liệu, quyền và phép kiểm bắt buộc. | `docs/research/THESIS_CT123_PREPARATION.md`; `docs/research/THESIS_DATA_PROTOCOL.md` | `WRITE_LAST` |
