# CT1 Pilot48 — đánh giá khoa học CPU, 01/12/2026

## Kết luận để Owner quyết định

**Chưa đủ bằng chứng chọn E thay A.** E tăng recall Level01 từ 4/20 lên
6/20 (+10 điểm phần trăm), nhưng kém S (7/20), tăng Hazard→Normal từ 4/32
lên 9/32 và severe miss Level01→04 từ 1/20 lên 4/20. Accuracy E chỉ hơn A
1/48 ảnh; E/S tốn hơn bốn lần thời gian sinh và có thêm INVALID. Kết quả
kỹ thuật hoàn tất không phải thành công khoa học hoặc đủ an toàn triển khai.

Khuyến nghị giữ Evidence-based Reasoning như **giả thuyết development cần
cải tiến**, chưa mở rộng nguyên trạng sang pilot160/Full-TRAIN hoặc TEST.
Ưu tiên xem lại tính nhất quán cue→điều kiện→quy tắc, dấu hiệu bị bỏ sót,
nguồn miền và cách biểu diễn bằng chứng âm/không chắc. Mọi prompt/schema
mới phải có version và quyết định so sánh riêng; cohort này đã phơi nhiễm,
không thể chấm lại rồi gọi là xác nhận độc lập.

## Nguồn, quyền và tính bất biến

Owner cho phép CPU khoa học trên đúng 48 TRAIN từ base
`5156f23eac308060100e085a02ce9c274ef6fb0a`, trong cùng Draft PR #216.
[Quyết định phạm vi](DECISIONS.md#dec-20261201-owner-ct1-pilot48-scientific-cpu-evaluation).
Không chạy thêm Kaggle/GPU/inference, không mở TEST, không sửa raw/GT/parser.

| Nguồn | SHA-256 |
| --- | --- |
| ZIP kết quả cuối | `f29db40e4395a551c6c1220fa4dd37c37f4e2e14cec69697e78e3824fed4533d` |
| Plan 48 ảnh | `a4e1ec60eb966133748b4ee9c145cff7e6ab1d2aaae929d796af8c0d6dbfa4a5` |
| Runs 144 kết quả | `4ce96c92102bbaee6e47e403d50e0024cc6fc502ecd731d6889a2b8abf138d1d` |
| GT gốc đúng 48 | `84590bdec184b2d17ad8a8b8c534bf4e7b85afd66b4181b003672f6ea96eed23` |
| Custody gốc | `56fa66167b3b71c9614d169971f303877ff21d41f12d20bf70891ae1b2bf81d5` |
| Master TRAIN tại `31a04e6f` | `a35e91fb431752dbf3b6c161f227d953d5748d69ef9f39aef613019faca33008` |

ZIP chứa 144 RETURNED, **140 SUCCESS và 4 INVALID**, không TECHNICAL_ERROR
hoặc NOT_ATTEMPTED. Giữ 101 kết quả VM1 và 43 kết quả continuation VM2,
không chạy lại bốn INVALID. Kết quả gốc/biên nhận hủy hoặc không truy cập
được vẫn riêng; không suy ra hoàn tiền, zero-calls hoặc exactly-once toàn
tài khoản. Bản đánh giá này chỉ dùng ZIP cuối đã audit.

GT là mức thư mục/master TRAIN gốc. Sau khóa review/phân xử đã kiểm đủ
48 ảnh gốc, 48 JSON và 48 TXT so với SHA trong master; RGB pixels của
48 PNG mù khớp ảnh JPG gốc đã decode. Không sửa annotation. Cohort có
20 Level01, 12 Level02, **0 Level03**, 16 Level04; theo miền thư mục có
11 coal, 7 metallurgy, 10 tunnel, 10 power, 10 oil/chemical. Mẫu chọn có
chủ đích theo mức, không đại diện prevalence tự nhiên. Metadata exact-pair
TEST lịch sử ở 48 record là 0; không mở TEST để kiểm lại hoặc chứng minh
không gần trùng.

## Review mù và giới hạn

Theo [protocol](THESIS_CT1_EVIDENCE_PILOT.md), hai phiên mới xem độc lập
48 ảnh trước claim: Codex GPT-6.1 Sol High và Antigravity Gemini 4 Hydrogen
High. Model Codex được xác nhận ở mức routing Orca; provider-internal
attestation không được lộ. Hydrogen có setting phiên và dispatch. Lần
khởi động Antigravity mặc định Argon bị provider từ chối **trước giao task**;
phiên đó không review ảnh. Phiên mới ghim Hydrogen thực hiện toàn bộ review.

| Mốc khóa UTC | Codex | Hydrogen |
| --- | --- | --- |
| Xem đủ 48 ảnh | 09:31:33 | 09:33:01 |
| Phát claim sau cả hai khóa ảnh | 09:35:46 | 09:35:46 |
| Khóa 92 phiếu claim | 09:43:10 | 09:44:59 |

Phân xử khóa lúc **09:53:33 UTC**, trước bộ chấm mở GT. Phiếu gốc không đổi.
Hai AI giữ mức visual null ở 21 và 18 ảnh do chưa xác minh điều kiện quyết
định. Packet giấu arm, mức cuối model, GT và locator nguồn; claim/rule_level
vẫn có thể gợi mức. Blinding là chỉ dẫn trên filesystem chung, không cách
ly OS. Coordinator từng thấy mô tả output, là người phân xử bằng AI, **không
phải reviewer mù thứ ba**. Đã đọc cả 92 lý do và xem lại 26 ảnh có bất đồng;
ca đồng thuận giữ sau kiểm lý do, không giả thêm một lượt xem 48 ảnh.

92/96 slot E/S đủ parser để review, gồm 70 evidence item. Cả hai AI chấm
đủ packet và từng item, không chỉ các ca lỗi. INVALID vẫn ở mẫu số planned
48 mỗi arm, không được “cứu” bằng safety_level thấy trong raw.

Đồng thuận trước phân xử: căn cứ toàn ảnh 66/92 (71,74%), cue 56/70 (80%),
điều kiện 37/70 (52,86%), quy tắc 40/70 (57,14%). Đây là agreement mô tả,
không xác nhận chuyên gia hay độ đúng đối với GT. Phân xử xét condition
cùng trạng thái `met/not_met/unknown`, nguồn ngành, tính kéo theo của quy
tắc, dấu hiệu quan trọng bị bỏ sót và tính biện minh của NO_VISIBLE_HAZARD.
Một predicate không xảy ra không tự làm bản ghi `not_met` sai. Ngược lại,
đội mũ không tự là bằng chứng của nguy cơ “không đội mũ”.

**AI review có thể sai.** Sau mở GT đã ghi riêng, không recode phiếu:

- `p-b39d833ac107`: cả hai AI xem ảnh cho Level04 và chấp nhận căn cứ
  không thấy nguy cơ, trong khi GT Level01 và annotation đánh Open Flame
  ở vùng phía sau cầu thang/khung thép; xem lại sau GT thấy vùng sáng
  vàng/cam tương ứng. Đây là bằng chứng đáng lo về bỏ sót của AI, không
  chứng minh model đúng hoặc annotation sai. TXT gọi oil/chemical trong
  khi thư mục là metallurgy; GT thư mục vẫn giữ nguyên.
- `p-9af2b7fc2303`: hai AI cho rằng mảnh sáng là vật lạ, GT/TXT là Normal.
  Nhãn model Level04 được chấm đúng theo GT; căn cứ AI vẫn CONTRADICTED
  theo phiếu trước GT. Không sửa một phía để làm chúng nhất trí.
- `p-37c85c06ead9`: review trước GT hỗ trợ điện thoại/Level02; annotation
  gốc còn nêu Cigarette/smoking và GT Level01. Dấu hiệu nhỏ/bị che và ưu
  tiên nguy cơ là vấn đề cần người đủ chuyên môn kiểm tiếp.

Audit còn lưu ý biển chữ Hán ở `p-6d8a07fec847` có thể xác lập ngữ cảnh
coal mà người phân xử bỏ qua; ghi chú `p-9af2b7fc2303` lệch vị trí belt/
walkway; và condition ở `1dccc6d6` được chấm theo sự thật suit/hat, không
chứng minh gloves/mask. Đây là giới hạn rubric/đọc ảnh phải công khai;
không sửa hậu GT để làm đẹp tỷ lệ evidence. Quy tắc/basis sai của các
claim đó vẫn được giữ theo bản khóa. Phiếu gốc và journal không bị ghi đè.

## Chỉ số nhãn, toàn bộ planned

Đơn vị là một ảnh/arm, **n=48 mỗi arm**. INVALID tính sai và nằm trong
support. Macro-F1 và Balanced Accuracy trung bình trên ba lớp có GT support
(01/02/04); không giả recall cho lớp03. Precision dùng số dự đoán của lớp.

| Chỉ số | A | E | S |
| --- | ---: | ---: | ---: |
| Accuracy | 25/48 = 52,08% | 26/48 = 54,17% | 27/48 = 56,25% |
| Macro-F1, lớp có support | 51,45% | 52,43% | 55,60% |
| Balanced Accuracy | 54,58% | 54,44% | 56,81% |
| **Recall Level01 (chính)** | **4/20 = 20%** | **6/20 = 30%** | **7/20 = 35%** |
| Precision Level01 | 4/4 = 100% | 6/7 = 85,71% | 7/8 = 87,50% |
| Coverage nhãn hợp lệ | 48/48 = 100% | 45/48 = 93,75% | 47/48 = 97,92% |
| INVALID | 0/48 | 3/48 = 6,25% | 1/48 = 2,08% |

| Arm / lớp (support) | Precision | Recall | F1 |
| --- | ---: | ---: | ---: |
| A / 01 (20) | 100% | 20% | 33,33% |
| A / 02 (12) | 27,27% | 50% | 35,29% |
| A / 04 (16) | 78,95% | 93,75% | 85,71% |
| E / 01 (20) | 85,71% | 30% | 44,44% |
| E / 02 (12) | 36,36% | 33,33% | 34,78% |
| E / 04 (16) | 64% | 100% | 78,05% |
| S / 01 (20) | 87,50% | 35% | 50% |
| S / 02 (12) | 31,25% | 41,67% | 35,71% |
| S / 04 (16) | 71,43% | 93,75% | 81,08% |

Level03 support=0, recall=null. A/E/S vẫn dự đoán sai Level03 ở 3/2/2 ca;
precision và F1 lớp này là 0 theo công thức vì có false positive, nhưng
không đưa vào trung bình lớp có support.

Confusion matrix: hàng là GT, cột là dự đoán; giữ cột INVALID.

| Arm / GT | 01 | 02 | 03 | 04 | INVALID |
| --- | ---: | ---: | ---: | ---: | ---: |
| A / 01 | 4 | 15 | 0 | 1 | 0 |
| A / 02 | 0 | 6 | 3 | 3 | 0 |
| A / 03 | 0 | 0 | 0 | 0 | 0 |
| A / 04 | 0 | 1 | 0 | 15 | 0 |
| E / 01 | 6 | 7 | 1 | 4 | 2 |
| E / 02 | 1 | 4 | 1 | 5 | 1 |
| E / 03 | 0 | 0 | 0 | 0 | 0 |
| E / 04 | 0 | 0 | 0 | 16 | 0 |
| S / 01 | 7 | 10 | 1 | 2 | 0 |
| S / 02 | 1 | 5 | 1 | 4 | 1 |
| S / 03 | 0 | 0 | 0 | 0 | 0 |
| S / 04 | 0 | 1 | 0 | 15 | 0 |

## Lỗi nguy hiểm và guardrail

Hazard là GT01–03 (32 ảnh), Normal là GT04 (16). FNR chính là Hazard→04;
cận trên cộng các Hazard INVALID như miss. Không loại INVALID khỏi mẫu số.
Severe miss ở đây là **01→04**; các mức bỏ sót01 khác vẫn hiện riêng.

| Chỉ số | A | E | S |
| --- | ---: | ---: | ---: |
| Hazard FNR, trả rõ Normal | 4/32 = 12,50% | 9/32 = 28,13% | 6/32 = 18,75% |
| Hazard INVALID | 0/32 | 3/32 | 1/32 |
| Cận FNR nếu INVALID cũng là miss | 4/32 = 12,50% | 12/32 = 37,50% | 7/32 = 21,88% |
| FPR, Normal→Hazard | 1/16 = 6,25% | 0/16 | 1/16 = 6,25% |
| Severe miss 01→04 | 1/20 = 5% | 4/20 = 20% | 2/20 = 10% |
| 01→02 | 15/20 = 75% | 7/20 = 35% | 10/20 = 50% |
| Nâng nhầm 02→01 | 0/12 | 1/12 = 8,33% | 1/12 = 8,33% |
| Nâng nhầm trên GT02–04 | 1/28 = 3,57% | 1/28 = 3,57% | 2/28 = 7,14% |

E giảm false alarm Normal nhưng đổi lại nhiều Hazard bị trả Normal hơn.
Không có ngưỡng khoa học mới được tự đặt ở đây; các số tuyệt đối này là
cơ sở để Owner quyết định guardrail và bước development tiếp theo.

## So sánh ghép cặp

“Cải thiện” nghĩa baseline sai/INVALID, arm đề xuất đúng GT; “suy giảm” là
ngược lại. Tất cả so trên cùng 48 ID, không chỉ các ca cả hai parse được.

| Contrast | Cải thiện / suy giảm | Cả hai đúng / sai | Δ Accuracy (điểm %) | Level01 cải thiện / suy giảm | Δ Recall01 (điểm %) |
| --- | ---: | ---: | ---: | ---: | ---: |
| E−A | 6 / 5 | 20 / 17 | +2,08 | 3 / 1 | +10 |
| E−S | 2 / 3 | 24 / 19 | −2,08 | 0 / 1 | −5 |
| S−A | 7 / 5 | 20 / 16 | +4,17 | 4 / 1 | +15 |

E−A: Macro-F1 +0,98 điểm %, Balanced Accuracy −0,14 điểm %, FNR rõ Normal
+15,63 điểm %, severe miss +15 điểm %, coverage −6,25 điểm %. E−S:
FNR +9,38 điểm %, severe miss +10 điểm %, coverage −4,17 điểm %. S−A:
Macro-F1 +4,15 điểm %, Balanced Accuracy +2,22 điểm %, FNR +6,25 điểm %,
severe miss +5 điểm %, coverage −2,08 điểm %.

Không p-value, không khẳng định ý nghĩa thống kê hay độc lập giữa các ảnh.
S so với A khá hơn ở một số chỉ số, nhưng chưa giải quyết guardrail và
không chứng minh thứ tự suy luận nội tại. E−S không cho lợi thế của chỉ
dẫn “evidence trước” trên cohort này.

## Chất lượng bằng chứng E/S

| Căn cứ toàn ảnh (AI phân xử trước GT) | E | S |
| --- | ---: | ---: |
| SUPPORTED | 13/45 review; **13/48 planned = 27,08%** | 12/47 review; **12/48 = 25%** |
| CONTRADICTED | 22/45 | 24/47 |
| UNVERIFIABLE | 10/45 | 11/47 |
| Không review được vì INVALID | 3/48 | 1/48 |
| Đúng nhãn nhưng căn cứ CONTRADICTED | 6/26 đúng nhãn | 7/27 đúng nhãn |
| Đúng nhãn nhưng căn cứ UNVERIFIABLE | 9/26 | 10/27 |

| Chiều verdict (S / C / U) | E: 33 item | S: 37 item |
| --- | ---: | ---: |
| Cue, vùng, visibility | 26 / 1 / 6 | 27 / 1 / 9 |
| Điều kiện cùng trạng thái | 23 / 1 / 9 | 23 / 1 / 13 |
| Quy tắc và tính áp dụng | 6 / 17 / 10 | 7 / 18 / 12 |
| Item được hỗ trợ cả ba chiều | 4/33 = 12,12% | 6/37 = 16,22% |

Nhiều cue nhìn có vẻ đúng nhưng quy tắc áp dụng sai hoặc chưa xác minh.
Whole-image basis còn xét dấu hiệu nguy hiểm bị bỏ sót; không thể dùng
một cue đúng để hợp thức hóa toàn bộ lý giải. Các tỷ lệ này phụ thuộc
rubric/phân xử AI, có giới hạn và các phản ví dụ sau GT đã nêu; không là
độ đúng chuyên gia. A không sinh evidence nên N/A, không tự cho điểm 0.

## Phân tích lỗi và ví dụ

Hồ sơ riêng tư có đủ 48 ảnh, 144 raw, lý do hai reviewer, phân xử trước GT,
annotation gốc và liên kết từng ca. Các nhóm không loại trừ lẫn nhau:
A sai/E đúng 6; A đúng/E sai 5; E/S khác nhau 10 (gồm INVALID);
cả ba sai 16; E đúng nhãn/căn cứ sai 6; S tương ứng 7.

| Ví dụ | GT và A/E/S | Bằng chứng / giới hạn |
| --- | --- | --- |
| `p-be251127d397` | 01; 02/01/01 | Thuốc lá trong phòng tủ điện: E/S viện smoking→Power01, cả hai AI hỗ trợ. Ví dụ E−A cải thiện có căn cứ. |
| `p-6124abe58f7d` | 01; 02/01/01 | E/S đúng GT nhưng claim xe không động cơ ở fast lane chưa xác minh đủ trong ảnh tĩnh/làn có cọc. Nhãn đúng không chứng minh lý giải đúng. |
| `p-1c80b67e21a6` | 02; 02/01/02 | E lặp người đứng trong hầm rồi gắn danh sách01 không khớp; S mức02 đúng nhưng phone bị viện02 thay vì Tunnel03. Khác cả nhãn lẫn chất lượng căn cứ. |
| `p-16e6232c57a6` | 02; 02/04/02 | E phủ nhận nguy cơ dù có vật gấp trên lưới quạt; S nhận vật nhưng tự gán Power/plastic bag chưa chắc. Ví dụ E làm suy giảm so A và S. |
| `p-f0101c60a952` | 01; 01/04/04 | Annotation gốc Smoke; E/S bỏ đám mây trắng và trả Normal. AI giữ chưa phân biệt khói/hơi, không sửa GT hoặc cho absence được hỗ trợ. |
| `p-47df28376c6c` | 02; 03/02/02 | E/S đúng nhãn nhưng trộn oil accumulation vào oil_chemical02; C1 không có mapping đó. Không coi là reasoning thành công. |
| `p-72c6b447d5d1` | 01; 02/02/02 | Cả ba sai; E/S tập trung vật đen trong tay, bỏ no-hard-hat rõ trong coal gallery (01). Bằng chứng về bỏ sót/ưu tiên sai, không chứng minh cơ chế nội tại của model. |
| `p-b39d833ac107` | 01; 04/04/04 | Cả ba và hai AI xem ảnh đều bỏ sót/nghi vấn vùng lửa xa theo annotation. Phản ví dụ cho việc lấy AI review làm expert truth. |

Bốn INVALID là lỗi schema xác định được: ba raw ghi `rule_level=Level04`
trong item dù schema chỉ cho 01/02/03/null; một raw ghi `rule` dài quá
120 ký tự. Chúng không bị sửa theo safety_level cuối có vẻ đúng. E:
`p-278eed2b7056` (04), `p-2cff0f52d6d3` (độ dài rule),
`p-40e65c8f003e` (04); S: `p-b32639bef147` (04).

Nguyên nhân có bằng chứng ở output: đảo PPE đang có thành quy tắc PPE
thiếu; gắn sai mức/ngành C1; dùng người đứng/bucket làm tiền đề không kéo
theo hazard; bỏ cue mức cao; phủ nhận hazard trong ảnh mờ/hơi; vi phạm
schema. “Model bị tải nhận thức”, “evidence trước làm đổi attention”, hoặc
“ngành vận hành chắc chắn là X” chưa được phép kết luận từ dữ liệu này.

## Chi phí và giới hạn thực nghiệm

| Chi phí 48 call, gồm INVALID | A | E | S |
| --- | ---: | ---: | ---: |
| Input token | 136.876 | 153.532 | 153.388 |
| Output token | 480 | 5.200 | 4.944 |
| Output trung bình / call | 10 | 108,33 | 103 |
| Sinh, tổng giây | 580,22 | 2.544,69 | 2.451,28 |
| Sinh, trung bình giây / call | 12,09 | 53,01 | 51,07 |
| Chuẩn bị input, tổng giây | 9,56 | 9,60 | 9,41 |
| Chuyển input, tổng giây | 0,82 | 0,82 | 0,81 |

E−A tăng trung bình 98,33 output token và 40,93 giây sinh; E−S tăng 5,33
token và 1,95 giây. S−A tăng 93 token và 38,98 giây. E/A thời gian sinh
~4,39×, S/A ~4,22×. Tổng 10.624 output token, 5.576,19 giây sinh trên
hai VM. Thời gian queue/setup/model-load/export và attempt hủy không nằm
trong số sinh; không gọi đây là toàn chi phí GPU/tài khoản hoặc chi phí
kinh tế đã hiệu chuẩn. Không cộng load vào từng arm hoặc cộng trùng call.

Cấu hình khoa học giữ Qwen3-VL-8B revision khóa, FP16/SDPA/device map,
C1/A/E/S, max_new_tokens768. Đây là natural-EOS thực tế, không forced768.
Không OOM/leak theo các biên nhận kỹ thuật trước, nhưng biên VRAM prefill
GPU1 hẹp, backend SDPA thực tế chưa profile. Thành công kỹ thuật này không
thay tính đúng nhãn/bằng chứng hoặc xác minh chính sách host balloon.

48 TRAIN đã dùng development, chọn theo support/mức và đã phơi nhiễm;
không holdout. Group lịch sử có một khóa chung ở 31 record, một ở 3,
còn lại singleton; các khóa này không chứng minh cụm scene độc lập.
Không có Level03 GT, không đủ nền tảng suy toàn bộ phân bố nguy cơ,
nhóm nguồn hoặc quyết định an toàn. Không có chuyên gia người/học vụ xác
nhận. Không áp dụng AI review/GT để chọn bỏ ca không thuận lợi.

## Tái lập, sản phẩm và audit

Code `ct1_science` mở rộng scorer hiện hữu bằng paired planned, cost và
AI agreement; `ct1_review_gate` kiểm hash và thứ tự khóa cục bộ;
`scripts.score_ct1_science` chỉ đọc truth sau gate hợp lệ. Pure functions
không tự bảo đảm quyền dữ liệu hoặc thời điểm thật ngoài chương trình.
Runtime/parser/prompt/model không đổi. Tests chỉ dùng fixtures tổng hợp.

Artifact riêng tư dưới `data/processed/ct1-pilot48-science-20261201/` gồm
hai bộ phiếu gốc/lock, adjudication/journal, GT custody, score JSON, sáu
bảng CSV, error groups, chi phí từng call, casebook HTML 48 ảnh và bốn
biểu đồ độc lập PNG/SVG/PDF: confusion 4×5, primary+safety, evidence basis,
chi phí. Giữ ảnh/raw/GT-map ngoài Git, không phát hành dữ liệu riêng tư.
Hồ sơ `post-GT-review-concerns.json` phải đọc kèm casebook và số evidence.

Hydrogen đã audit độc lập code/nguồn/GT và oracle Counter/manual, xác minh
từng cell confusion/paired/evidence/chi phí: **0 lệch số, hash hoặc custody**.
Báo cáo `audits/hydrogen-science/AUDIT_REPORT_VI.md`, sau bổ sung kiểm
sáu CSV, bốn biểu đồ và casebook, có SHA-256
`796551d83956aa14292b5468acc5dac48a823719192b73ff2feb61c29c934ed6`
(bản audit ban đầu trước bổ sung: `9b4d8c7dd3abb2979675505c74fe57ef0f3acb9704c0e79fda8374e9437be53e`);
oracle `independent-metrics.json` có SHA-256
`1435eb498d872c13bb205ed31eb70946930981cb1658d0b9d6493b8d5be1b02f`.
Auditor chạy 6 science + 6 gate + 9 scorer tests và 4 adversarial tests PASS.
Sau audit, bổ sung chặn rationale rỗng của cả hai reviewer và ghim GT gốc
đúng hash; score tái lập y hệt, chỉ khác timestamp mở lại GT. Không sửa
review/GT/prediction. Lệnh test dùng `discover -s tests` theo convention
repository; import helper test không bảo đảm chạy riêng qua namespace
`tests.test_ct1_review_gate`.

Coordinator: bộ CT1 Windows trước hai hardening nhỏ chạy 195 test,
152 PASS/43 platform skips; sau hardening chạy focused cuối **22/22 PASS**
(science6 + gate7 + scorer9). WSL Linux Python3.14.4 chạy **13/13 PASS**
(science6 + gate7), không phải runtime inference pinned3.12 và không
thay pin nào. Bốn biểu đồ đã xem kiểm bố cục. Biên nhận final Git HEAD,
hash code/docs và audit rebind lưu ngoài Git cùng gói bàn giao; không
gọi kết quả fixture CPU là chứng nhận GPU mới hoặc quyền merge.

Codex review mù đã hoàn tất nhưng lượt audit logic tiếp theo bị giới hạn
quota; không khai lượt đó PASS. Hydrogen làm oracle/audit sau mở GT, giữ
riêng vai trò với phiếu reviewer trước khóa. Audit PASS là tính tái lập
và đúng phép chấm trong phạm vi này, không chứng minh E có hiệu quả.

Owner/ChatGPT chốt giữ, sửa development hay dừng phương pháp sau đọc cả
lợi ích và suy giảm. Báo cáo không tự cấp lượt thử mới, sửa prompt, mở
TEST hoặc merge PR #216.
