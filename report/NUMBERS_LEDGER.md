# SafeShift — Sổ truy nguồn số liệu cơ học (`NUMBERS_LEDGER.md`)

Mọi con số định lượng xuất hiện trong văn bản, bảng hoặc hình của Khóa luận phải khớp chính xác một dòng trong sổ này. Sổ này là tập hạt giống chưa đầy đủ, không thay bảng nguồn. Chỉ ghi số liệu tổng hợp (aggregate) có nguồn và tình trạng xác minh mã băm rõ ràng; **tuyệt đối không lưu ID từng ảnh, đầu ra thô (raw), đường dẫn ảnh thật hay dữ liệu riêng tư**.

Mọi SHA artifact bên dưới là **REPORTED_FROM_TRACKED_DOC**, chưa tái băm JSON/receipt gốc trong task này; không được gọi REHASHED_LOCAL_ARTIFACT. Các tài liệu Markdown làm nguồn đã tái băm tại base c6f30ca, xem `SOURCE_MANIFEST.json`. Bổ sung dòng cho mọi đại lượng thực sự đưa vào bản thảo; số chưa có dòng vẫn chưa đủ điều kiện xuất bản.

## 1. Quy ước cột

- **Mã số (`NumID`):** Khóa duy nhất dùng để đối chiếu khi kiểm định bản thảo.
- **Tử số / Mẫu số:** Ghi riêng đúng định nghĩa: accuracy/valid coverage dùng planned; recall/FNR/FPR/severe dùng support GT tương ứng (giữ ca lỗi/thiếu); precision lớp dùng số dự đoán lớp, queue precision dùng K_used. Không lấy $N=3.763$ làm mẫu số chung. Mẫu số bằng 0 ghi UNDEFINED/N/A và lý do theo hợp đồng, không tự điền 0.
- **Trạng thái:** Phản ánh chính xác cờ quản trị (`PROVISIONAL_PRE_FINAL_ADMISSION`, `EXPLORATORY_EXPOSED_TRAIN`, `TEST_1250_CLOSED`, `NOT_MEASURED`).

## 2. Số liệu tổng hợp hiện có — Cohort và Baseline Full-TRAIN V1

Nguồn chính: `docs/research/FULL_TRAIN_BENCHMARK_V1.md`
- Benchmark JSON SHA256: `88e9bfe00201c09a7aba72c8cb2dbe2568cdf070bad8219cf167a2e6c595c50e`
- MiniCPM normalization receipt SHA256 (REPORTED_FROM_TRACKED_DOC): `385ceddb799e735e3eecea04457f3a178996e29992e69265762a5031a6cb1fbd`
- Benchmark Receipt SHA256: `2bad440a45e94d1df8e8ec8cc4dcbfe0d7473ebf0c730027786ae3aa2220d0b0`
- Cohort Identity SHA256: `9427251782a0f4e0403f2f681ad9d6bda54431253826df51be0c2599fab69471`
- Biên bản truy nguyên A–E SHA256: `9606d6f6f4d588f3448f956490106eb256cbe6784dbca0444c2b12df2561dd1d`

| NumID | Chỉ số | Cohort / Nhóm | Sản phẩm nhãn | Tử / Mẫu | Giá trị hiển thị | Trạng thái | Mục đích trong khóa luận |
| --- | --- | --- | --- | ---: | ---: | --- | --- |
| `NUM-COH-01` | Tổng số ID phát triển TRAIN | Full-TRAIN InspecSafe-V1 (`f3cb7d3e`) | Cohort gốc | 3.763 / 3.763 | 3.763 ID (3.719 SHA256 ảnh phân biệt) | `PROVISIONAL_PRE_FINAL_ADMISSION` / `EXPLORATORY_EXPOSED_TRAIN` | Ch. 1.3.1, Ch. 4.1.1 |
| `NUM-COH-02` | Phân bố nhị phân GT TRAIN | Full-TRAIN | GT gốc | 749 Hazard; 3.014 Normal | 749 / 3.014 | `PROVISIONAL_PRE_FINAL_ADMISSION` / `EXPLORATORY_EXPOSED_TRAIN` | Ch. 4.1.1, Ch. 5.1 |
| `NUM-COH-03` | Phân bố 4 lớp GT TRAIN | Full-TRAIN | GT gốc | L1: 490; L2: 251; L3: 8; L4: 3.014 | 490 / 251 / 8 / 3.014 | `PROVISIONAL_PRE_FINAL_ADMISSION` / `EXPLORATORY_EXPOSED_TRAIN` | Ch. 4.1.1, Ch. 5.1.1 |
| `NUM-COH-04` | Trùng lặp exact nội bộ và xuyên split | TRAIN & TRAIN–TEST | Kiểm định dữ liệu | 44 cặp nội bộ; 7 cặp xuyên split | 44 / 7 cặp exact | `INHERITED_SOURCE_AUDIT` (`TEST_1250_CLOSED`) | Ch. 4.1.2, Ch. 6.3.2 |
| `NUM-BASE-Q01` | Accuracy / Macro-F1 / BA | Full-TRAIN (`planned`) | `Qwen3 Composite V1` | 2.932 / 3.763 | 77,92% / 45,32% / 64,49% | `PROVISIONAL_PRE_FINAL_ADMISSION` / `EXPLORATORY_EXPOSED_TRAIN` | Ch. 5.1.1 |
| `NUM-BASE-Q02` | FNR / FPR / Severe miss | Full-TRAIN (theo support GT) | `Qwen3 Composite V1` | 38/749; 443/3.014; 14/490 | 5,07% / 14,70% / 2,86% | `PROVISIONAL_PRE_FINAL_ADMISSION` / `EXPLORATORY_EXPOSED_TRAIN` | Ch. 5.1.1 |
| `NUM-BASE-Q03` | Recall `Level01` và hạ cấp `01→02` | Full-TRAIN (GT `Level01`) | `Qwen3 Composite V1` | 163/490; 303/490 | 33,27% / 303 ca (`61,84%` của 490) | `PROVISIONAL_PRE_FINAL_ADMISSION` / `EXPLORATORY_EXPOSED_TRAIN` | Ch. 1.1.2, Ch. 5.1.1, Ch. 5.1.2 |
| `NUM-BASE-I01` | Accuracy / Macro-F1 / BA | Full-TRAIN (`planned`) | `InternVL3.5 Grammar V2` | 1.765 / 3.763 | 46,90% / 33,90% / 50,60% | `PROVISIONAL_PRE_FINAL_ADMISSION` / `EXPLORATORY_EXPOSED_TRAIN` | Ch. 5.1.1 |
| `NUM-BASE-I02` | FNR / FPR / Severe miss | Full-TRAIN (theo support GT) | `InternVL3.5 Grammar V2` | 20/749; 1.532/3.014; 4/490 | 2,67% / 50,83% / 0,82% | `PROVISIONAL_PRE_FINAL_ADMISSION` / `EXPLORATORY_EXPOSED_TRAIN` | Ch. 5.1.1 |
| `NUM-BASE-I03` | Báo động giả `Normal→Level03` | Full-TRAIN (GT `Level04`) | `InternVL3.5 Grammar V2` | 1.310 / 3.014; thành phần FP: 1.310 / 1.532 | 43,46% trên GT Normal; 85,51% trên FP | `PROVISIONAL_PRE_FINAL_ADMISSION` / `EXPLORATORY_EXPOSED_TRAIN` | Ch. 5.1.2 (Nhóm B) |
| `NUM-BASE-M01` | Accuracy / Macro-F1 / BA | Full-TRAIN (`planned`) | `MiniCPM Normalization V1` | 3.053 / 3.763 | 81,13% / 41,52% / 46,74% | `PROVISIONAL_PRE_FINAL_ADMISSION` / `EXPLORATORY_EXPOSED_TRAIN` | Ch. 5.1.1 |
| `NUM-BASE-M02` | FNR / FPR / Severe miss | Full-TRAIN (theo support GT) | `MiniCPM Normalization V1` | 272/749; 160/3.014; 147/490 | 36,32% / 5,31% / 30,00% | `PROVISIONAL_PRE_FINAL_ADMISSION` / `EXPLORATORY_EXPOSED_TRAIN` | Ch. 5.1.1 |
| `NUM-BASE-M03` | Độ nhạy strict C1 $\rightarrow$ V1 | Full-TRAIN (`planned`) | `MiniCPM strict C1` vs `V1` | 205/3.763 `INVALID` (đều GT Normal); $\Delta$ false-safe 0/749 | Accuracy 75,68% $\rightarrow$ 81,13% (+5,45 điểm phần trăm); FNR giữ nguyên 36,32% | `PROVISIONAL_PRE_FINAL_ADMISSION` / `EXPLORATORY_EXPOSED_TRAIN` | Ch. 5.1.2 |
| `NUM-BASE-M04` | Bỏ sót theo miền `tunnel` và `power` | Miền `tunnel` (200 Hazard, 103 L1) và `power` (81 Hazard) | `MiniCPM Normalization V1` | Tunnel FNR 122/200, severe 73/103, FPR 0/764; Power FNR 47/81 | Tunnel 61,00% FNR / 70,87% severe; Power 58,02% FNR | `PROVISIONAL_PRE_FINAL_ADMISSION` / `EXPLORATORY_EXPOSED_TRAIN` | Ch. 5.1.2 (Nhóm C), Ch. 5.4.1 |
| `NUM-BASE-E01` | Lỗi chung cả 3 sản phẩm | Full-TRAIN | Cả 3 sản phẩm | 507/3.763 (4 lớp); 15/749 Hazard $\rightarrow$ Normal (1 L1) | 507 ca 4 lớp / 15 ca cùng false-safe | `PROVISIONAL_PRE_FINAL_ADMISSION` / `EXPLORATORY_EXPOSED_TRAIN` | Ch. 5.1.2 (Nhóm D) |
| `NUM-BASE-E02` | Cờ thô Qwen3-Normal $\land$ InternVL-Hazard | Full-TRAIN (toàn bộ 3.763) | Qwen3 + InternVL | Precision 23/1.133; Workload 1.133/3.763; Rescue 23/38 Hazard & 13/14 L1 | Precision 2,03%; Workload 30,11% | `PROVISIONAL_PRE_FINAL_ADMISSION` / `EXPLORATORY_EXPOSED_TRAIN` | Ch. 5.1.2 (Nhóm E) |
| `NUM-BASE-SCORE` | AUROC mô tả theo nguồn Qwen3 (không pooling) | V4 SUCCESS (3.539) & Recovery224 (224) | Qwen3 HNLO theo nguồn | 3.539 và 224 (tách riêng) | V4: 0,952793; Recovery: 0,954519 (cấp sản phẩm: `N/A`) | `PROVISIONAL_PRE_FINAL_ADMISSION` / `EXPLORATORY_EXPOSED_TRAIN` | Ch. 3.3.2, Ch. 5.1 |

**Định nghĩa:** Macro-F1 là trung bình không trọng số F1 bốn lớp; BA là trung bình recall bốn lớp, giữ INVALID trong support tương ứng. Hai chỉ số tổng hợp không dùng chung một tử/mẫu accuracy. Tỷ lệ tự tính từ count phải ghi DERIVED_FROM_SOURCE_COUNTS; các số còn lại lấy từ bảng nguồn, không gọi là tái chạy.

| NumID | Đại lượng bổ sung | Giá trị / mẫu số / trạng thái |
|---|---|---|
| NUM-C1 | MiniCPM strict C1 | valid-label coverage 3.558/3.763 = 94,55%; Macro-F1 40,59%; BA 45,04%; U_A/U_N = 0/205; nguồn bảng sensitivity, PROVISIONAL_PRE_FINAL_ADMISSION / EXPLORATORY_EXPOSED_TRAIN |
| NUM-SUPPORT | Support metallurgy | 9 GT Hazard và 8 GT Level01; dữ liệu lớp/miền theo benchmark hồi cứu, PROVISIONAL_PRE_FINAL_ADMISSION / EXPLORATORY_EXPOSED_TRAIN |

Các dòng sau bổ sung từ đúng bảng “Tổng thể” và “Metric theo lớp” của `FULL_TRAIN_BENCHMARK_V1.md`; phần trăm được **REPORTED_FROM_TRACKED_DOC**, không suy ngược số đếm từ số đã làm tròn. Mọi dòng giữ `PROVISIONAL_PRE_FINAL_ADMISSION` / `EXPLORATORY_EXPOSED_TRAIN`; chưa tái băm artifact hay nâng thành kết quả xác nhận.

| NumID | Sản phẩm | Hazard recall (TP / GT Hazard) | Hazard precision (TP / dự đoán Hazard) | Binary F1 (2PR/(P+R)) | Precision Level01 | Recall / precision Level04 strict C1 |
|---|---|---|---|---|---|---|
| NUM-BINARY-Q | Qwen3 Composite V1 | 711/749 = 94,93% | 711/1.154 = 61,61% | 74,72% | 163/(163+2+0+104) = 163/269 = 60,59% | N/A |
| NUM-BINARY-I | InternVL3.5 Grammar V2 | 729/749 = 97,33% | 729/2.261 = 32,24% | 48,44% | 103/(103+1+0+141) = 103/245 = 42,04% | N/A |
| NUM-BINARY-M | MiniCPM Normalization V1 | 477/749 = 63,68% | 477/637 = 74,88% | 68,83% | 120/(120+1+0+24) = 120/145 = 82,76% | N/A |
| NUM-BINARY-C1 | MiniCPM strict C1 | 477/749 = 63,68% | 477/637 = 74,88% | 68,83% | 120/(120+1+0+24) = 120/145 = 82,76% | Recall 2.649/3.014 = 87,89%; precision 2.649/(147+120+5+2.649) = 2.649/2.921 = 90,69% |

Tử/mẫu precision lớp và Level04 được chép/cộng từ đúng cột dự đoán trong confusion nguồn, không suy ngược từ phần trăm đã làm tròn. Phần trăm giữ cách hiển thị hai chữ số của bảng nguồn. Binary F1 dùng công thức với P/R chưa làm tròn. Sổ seed này không tự trở thành bảng kết quả toàn văn.

## 3. Số liệu tổng hợp hiện có — CT2 Screening CPU trên Full-TRAIN

Nguồn chính: `docs/research/THESIS_CT123_PREPARATION.md` (§Kết quả screening TRAIN)
- Source commit sạch: `0a9c623e3962115f8018d2622b4187eee454ea19`
- `screening.json` SHA256: `b4b90d393bfe85b5cb5a56138214785482615790afe2040bc2821d0883719c4e`
- `receipt.json` SHA256: `6091a9c21b730eed2e6581e1d9d4b8a1051a1018812e54118e672b3b272dddc6`
- Ghi chú: Trung bình 20 seed (`0..19`) trên tập eligible `2.609` ca Qwen3-Normal (chứa `38` false-safe và `14` severe miss). Random/focal-only dùng `M_used = 3.763`; các arm peer dùng đủ trần $M$ trong bảng.

**NUM-CT2-01 — metadata eligible, không phải số vào hàng:** 2.609/3.763 planned; trong eligible có tổng 38 false-safe và 14 severe miss. Peer mua thêm 376, 1.128 hoặc 2.609 lượt tương ứng ba trần M; Random dùng 3.763 lượt. Giữ cùng tập mua giữa arm peer theo seed; phần bù khi cờ chưa lấp K theo hợp đồng. MiniCPM strict C1 và V1 cho cùng grid vì các conversion không thay cờ eligible trên lưới này theo hồ sơ nguồn. Các cột capture sau là số trung bình vào hàng, thứ tự policy theo cột, không là phân số.

| NumID | Cấu hình $(M_{\text{cap}}, K_{\text{cap}})$ | Chính sách | False-safe vào hàng / 38 | Severe miss vào hàng / 14 | Chỉ số bổ sung | Trạng thái | Mục đích |
| --- | --- | --- | ---: | ---: | --- | --- | --- |
| `NUM-CT2-02` | $M=4.139, K=188$ | Random / InternVL nhị phân / InternVL severity / MiniCPM nhị phân | 2,80 / 3,75 / 3,80 / 3,10 | 1,05 / 2,20 / 2,25 / 1,40 | Trung bình 20 seed | `PROVISIONAL_PRE_FINAL_ADMISSION` / `EXPLORATORY_EXPOSED_TRAIN` | Ch. 5.3.1 |
| `NUM-CT2-03` | $M=4.891, K=188$ | Random / InternVL nhị phân / InternVL severity / MiniCPM nhị phân | 2,80 / 3,90 / 9,20 / 3,60 | 1,05 / 2,40 / 5,50 / 1,70 | Trung bình 20 seed | `PROVISIONAL_PRE_FINAL_ADMISSION` / `EXPLORATORY_EXPOSED_TRAIN` | Ch. 5.3.1 |
| `NUM-CT2-04` | $M=6.372, K=37$ | Random / InternVL nhị phân / InternVL severity / MiniCPM nhị phân | 0,35 / 0,35 / 0,85 / 3,15 | 0,10 / 0,25 / 0,85 / 2,05 | Đảo thứ tự chính sách ở $K$ nhỏ | `PROVISIONAL_PRE_FINAL_ADMISSION` / `EXPLORATORY_EXPOSED_TRAIN` | Ch. 5.3.1, Ch. 6.1.2 |
| `NUM-CT2-05` | $M=6.372, K=188$ | Random / InternVL nhị phân / InternVL severity / MiniCPM nhị phân | 2,80 / 4,30 / 20,20 / 5,20 | 1,05 / 2,50 / 12,05 / 2,70 | Severity vs random: +17,40 false-safe; +11,00 severe; precision 20,20/188 = 10,74%; residual 17,80 false-safe và 1,95 severe | `PROVISIONAL_PRE_FINAL_ADMISSION` / `EXPLORATORY_EXPOSED_TRAIN` | Ch. 5.3.1, Ch. 6.1.2 |
| `NUM-CT2-06` | $M=6.372, K=376$ | Random / InternVL nhị phân / InternVL severity / MiniCPM nhị phân | 6,05 / 7,80 / 20,75 / 8,25 | 2,45 / 4,55 / 12,30 / 3,80 | Trung bình 20 seed | `PROVISIONAL_PRE_FINAL_ADMISSION` / `EXPLORATORY_EXPOSED_TRAIN` | Ch. 5.3.1 |
| `NUM-CT2-07` | $M=6.372, K=1.133$ | Random / InternVL nhị phân / InternVL severity / MiniCPM nhị phân | 16,65 / 23 / 23 / 18,45 | 6,50 / 13 / 13 / 7,60 | Mốc đối chiếu cờ thô 1.133 ca | `PROVISIONAL_PRE_FINAL_ADMISSION` / `EXPLORATORY_EXPOSED_TRAIN` | Ch. 5.3.1 |

Các tỷ lệ 61,84% (303/490), 43,46% (1.310/3.014), 85,51% (1.310/1.532), 10,74% (20,20/188), 61,00% (122/200), 70,87% (73/103), 58,02% (47/81) và các residual/chênh paired là **DERIVED_FROM_SOURCE_COUNTS**, làm tròn ở đầu ra. Các giá trị trung bình seed là số ca trung bình, không phải số hồ sơ lẻ.

## 4. Ô trống có kiểm soát cho các phần chưa đo

| NumID | Nhóm thí nghiệm | Trạng thái | Điều kiện để điền số |
| --- | --- | --- | --- |
| `NUM-CT1-PENDING` | Phiếu audit mù CT1 và đối chứng A/B/C (`B − A` recall `Level01`, `B − C`, `C − A`, guardrail) | `BLOCKED_PENDING_EXPERIMENT_OR_RIGHTS` | Hoàn tất quyền ảnh, khóa phiếu hai reviewer và receipt inference A/B/C cùng Qwen3 revision. |
| `NUM-CT2-VAL-PENDING` | Đánh giá xác nhận CT2 trên validation độc lập hoặc `TEST 1.250` | `BLOCKED_PENDING_RIGHTS` (`TEST_1250_CLOSED`) | Nguồn validation tách cụm hoặc quyền mở `TEST 1.250` sau đăng ký protocol. |
| `NUM-CT3-PENDING` | Kiểm thử toàn vẹn/quyền CT3 và study người dùng có điều kiện | `BLOCKED_PENDING_IMPLEMENTATION_AND_RIGHTS` | Implementation CT3 kèm báo cáo test tự động; study người dùng riêng nếu được duyệt. |

## Chương 4 — mẫu số và điều kiện của các con số bổ sung

| Mã | Đại lượng | Chứng cứ và cách đọc |
|---|---|---|
| CH4-DOM | Vận chuyển than N/Hazard/Normal 822/172/650, điện 656/81/575, luyện kim 543/9/534, dầu khí 778/287/491, đường hầm 964/200/764 | FULL_TRAIN_BENCHMARK_V1, Theo miền, mẫu số các cột FNR và FPR. Tổng cột 3.763/749/3.014. REPORTED_FROM_TRACKED_DOC. |
| CH4-L3 | Khi 1 trong 8 dự đoán chuyển sang đúng, recall tăng 1/8 | DERIVED_FROM_SOURCE_COUNTS, NUM-COH-03, giữ nguyên cohort. |
| CH4-COST | 188 × 3/60 đến 188 × 5/60 giờ = 9,4 đến khoảng 15,7 giờ | THESIS_CT123_PREPARATION, Kết quả screening TRAIN. Kịch bản giả định trước phân xử, NOT_MEASURED. |
| CH4-PLAN | Hai người chấm mù, mỗi nhóm trùng tối đa một ảnh; E4 ít nhất ba nhóm lỗi và ba ca trước–sau | THESIS_CT123_PREPARATION, Chuẩn bị và khóa phiếu, E1–E5. DESIGN_ONLY. |
| CH4-SOURCE | 3.539 V4 + 224 Recovery224. Ba trần M, bốn trần K với 20 seed từ 0 đến 19, tổng 240 ô. Hai lượt CPU trùng byte theo hồ sơ | NUM-BASE-SCORE, NUM-CT2-01, THESIS_CT123_PREPARATION, Kết quả screening TRAIN. Hồi cứu, chưa tái chạy. |
| CH4-SPLIT | N TEST 1.250; năm miền thư mục, 44 cặp exact trong TRAIN, 7 cặp xuyên split | THESIS_DATA_PROTOCOL, source gate, Liu v2, Benchmark Evaluation. TEST đóng. |

### Các số dùng trong bản tích hợp

- Bảng miền lấy N/GT Hazard/GT Normal/GT Level01 ở mục “Theo miền” trong FULL_TRAIN_BENCHMARK_V1. Level02–03 bằng Hazard trừ Level01.
- Biên bản INTERNVL_V2_VERIFIED_ORDINAL0_20261104 ghi 15.636.037.632 byte trên GPU0. INTERNVL3763_EXECUTION quy định tính cả hai T4 cấp phát. Phạm vi là lượt có receipt.
- MINICPM_FULLTRAIN_INVALID_REVIEW_20261126, bảng các lượt có kết quả, ghi 13 completion và 43.806,3454 + 12.841,8392 = 56.648,1846 giây, OFFLINE_VERIFIED_PROVISIONAL.
- Các dải audit/pilot theo THESIS_CT123_PREPARATION. Một GPU × 10–20 giây/lượt, chưa tính overhead: 600–1.200 lượt tương ứng 1,7–6,7 GPU-giờ, 2.500 lượt tương ứng 6,9–13,9. Tất cả là NOT_MEASURED, không cấp quota hoặc quyền thực thi.
