# Development80 version10 (Job 3) — khắc phục OOM thành công, 71 RETURNED, 164 pending, 05/12/2026

**Đã kiểm chứng kép 36/36 điểm định lượng (`PASS_EXACT_MATCH`, `0` sai lệch).**
Notebook Private `nguynanhtn/safeshift-ct1-development80-20261205` (`kernelId: 149631541`),
**version 10** (`COMPLETE`, chạy từ Quick Save `v9`, attempt `ct1-dev80-eb27a7d83a4e`,
source `0fde6ac32fdaa87094ff02cb32acbc4d9e890426`, profile `6d3dcd0ae6b116f1522e9b07a634f131875eacf88637ec87055c293a3a700709`).
Collector Sol tải và niêm phong `434/434` Output files (`8.362.718` bytes, `0` lỗi, `0` mutations);
reviewer Neon tự tính mù độc lập và khóa `INDEPENDENT_DERIVED_RESULT.json` trước khi
đối chiếu với báo cáo collector, khớp tuyệt đối `36/36` chỉ số.

## 1. Tiến độ 240 Slots (Cộng dồn Q21 + v8 + Job 3 v10)

| Arm | Planned | RETURNED | Parser SUCCESS | INVALID | Consumed TECHNICAL_ERROR | Uncertain/orphan | Pending (`NOT_ATTEMPTED`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 80 | 26 | 26 | 0 | 0 | 0 | 54 |
| D | 80 | 25 | 25 | 0 | 0 | 0 | 55 |
| F | 80 | 24 | 7 | 17 | 1 (`005/F` v8) | 0 | 55 |
| **Tổng** | **240** | **75** | **58** | **17** | **1** | **0** | **164** |

- Riêng **Job 3 (`v10`)** chạy liên tiếp **71 slots mới** từ `ordinal006/D` (`p-d5a5f5678b93`) tới `ordinal076/A` (`p-6405f9556251`), gồm `A=24, D=24, F=23` RETURNED (`0` lỗi kỹ thuật mới).
- Prefix lịch sử từ Q21 và `v8` (`31/31` members, gồm `001..005` và lỗi đã tiêu thụ `005/F`) giữ nguyên 100% theo từng byte, không retry.
- Slot chờ tiếp theo (`first_pending`): **`ordinal077 / F`**, case `p-6405f9556251`.

## 2. Kết quả thực nghiệm khắc phục VRAM trên 2×Tesla T4 SM75

- Cổng `sdpa-sm75-probe.json` **PASS** trên cả hai GPU SM75 trước khi nạp weights và trước mọi slot intent (`prefill-4765-None`: `186,1 / 202 MiB`, `prefill-4800-None`: `187,5 / 202 MiB`, `decode-5533`: `333,0 / 342 MiB`, `vision-14400`: `490,6 / 542 MiB`).
- Guard `sdpa_efficient_text_prefill_sm75_v1` chặn chính xác `2.556` lượt text-prefill (`71 × 36` layers, `mask_present_calls = 0`), ủy quyền nguyên bản `327.348` lượt decode và `1.917` lượt vision (`71 × 27` blocks).
- **`0` lỗi CUDA OOM mới** xuyên suốt cả 71 slots, bao gồm **6 slot `F` ở độ dài cực đại `4.765` input tokens** (`013, 023, 031, 045, 059, 070`), **7 slot `D` ở `4.215` tokens**, **7 slot `A` ở `4.149` tokens**, và đặc biệt **`F013` chạy trọn kịch trần envelope của toàn cohort (`4.765 input + 768 output = 5.533 tokens`)**:
  - **GPU0 peak allocated / reserved (toàn Job 3 & `F/4765`):** **`8,375 GiB` / `8,461 GiB`** (còn dư **`6,101 GiB`** so với `14,562 GiB` tổng T4; giảm `~5,285 GiB` so với mức `13,66 GiB` lúc nổ OOM ở `v8 F005`).
  - **GPU1 peak allocated / reserved (toàn Job 3 & `F/4765`):** **`9,191 GiB` / `9,361 GiB`** (còn dư **`5,201 GiB`** so với `14,562 GiB` tổng T4; ở `A/4149` giảm từ `13,157 GiB` của `v8 A004` xuống `9,113 GiB`).

## 3. Thời gian thực thi, Ngân sách Job và Quan sát Hợp đồng F

- **Thời gian & đóng tiến trình:** Setup `123,800s`, probe `26,328s`, model-loaded tại `442,628s` từ đầu cell; worker + load `4.504,079s`; closure `003` `VERIFIED` tại `4.686,478s` (ngừng nhận slot `077` đúng cổng bảo vệ `600s` watchdog + `125s` export reserve trước trần `5.400s`); export `1,753s` (`0` lỗi), tổng cell `4.689,626s`; cả 3 pha `NO_LIVE_MEMBERS`.
- **Phân bố generate (`4.207,133s`, `9.164` output tokens):**
  - Arm `A` (`n=24`): mean `8,980s` (`5,340–12,875s`), cả 24 ca đều `10` tokens (`0` chạm cap).
  - Arm `D` (`n=24`): mean `9,012s` (`5,262–13,796s`), cả 24 ca đều `10` tokens (`0` chạm cap).
  - Arm `F` (`n=23`): mean **`164,145s`** (`19,823–365,315s`, chiếm **`89,7%`** tổng thời gian generate!), output mean `377,6` tokens (`p50 = 339`, `7` ca chạm trần `768` thiếu EOS).
- **Ngân sách `MAX_JOBS = 4`:** Đã dùng **3 jobs** đo được (`Q21 + v8 + Job 3 v10`), `panel_cost_status = UNVERIFIED` (do `F005` chưa đo cost). Với 164 pending slots còn lại (gồm 55 F), ngoại suy tuyến tính cần khoảng `~10.009s` riêng generate (tương đương **2–3 jobs nữa**, tức tổng 5–6 jobs sẽ vượt `MAX_JOBS = 4` sang `SCIENTIFIC_COST_CAP_EXCEEDED` dưới chính sách `OWNER_UNCAPPED`, giữ đủ raw và không cắt 4 job đầu).
- **Quan sát hợp đồng F & Replay công khai (chưa mở GT/ảnh/TEST):**
  - Trong 23 F trả về ở Job 3: **`17` `INVALID`** (`7` ca chạm cap `768` thiếu EOS làm đứt JSON + `5` `WIRE_V5_CONFLICTING_ENTITY_KIND` + `3` `WIRE_V5_SUBJECT_REF` + `2` `SCHEMA_ENUM`) và **`6` parser `SUCCESS`** đều có `domain = unknown`, `observations = []` (cộng dồn `7/24` valid F đều `unknown`/rỗng).
  - Trên 26 ca đã đủ A/D/F: `P`, `R01` và `AF` cho cùng phân bố `26 SUCCESS` (`L01=3, L02=11, L03=2, L04=10`), `54 NOT_ATTEMPTED`, `0` ca nâng mức so với `A` (`P/R01`: `19 AUX_FAILURE / 7 KEEP_A`; `AF`: `1 AUX_FAILURE / 25 KEEP_A`); `Q` bị chặn đúng hợp đồng.

## 4. Hồ sơ và Điều kiện Tiếp theo

Gốc bằng chứng trên D:
`D:/SafeShift/.worktrees/SafeShift/thesis-pr215/data/processed/ct1-development80-run-after-v9-20261205/`

| Hồ sơ | SHA-256 |
| --- | --- |
| `RAW_COLLECTION_SHA256.json` | `c1488f94640f7bbd73504fb2b1a89ec2a5147d2ec85f8993b62436bcdf2413d4` |
| `v10-source.ipynb` | `fc726c236e0047745b8dcf9070bee6494b948e432d6b38c4bd8f7066d55827d1` |
| Output journal ZIP (`ct1-dev80-eb27a7d83a4e-journal.zip`) | `3404768ba358a7fc30c25805590df48e92f1659c9b3b6f221d0295b55ab7e63a` |
| Output operations ZIP (`ct1-dev80-eb27a7d83a4e-operations.zip`) | `72d93fda0164c0f477ef46a2066e93899ca08ff6621a5b57c4d20290c4b0328d` |
| `VERIFIED_RESULT.json` | `7ef835aaeefacfde04de3543c71691f5f736ba7476b3dd7d1a66cbb7a3ed7fec` |
| `audit-neon/INDEPENDENT_DERIVED_RESULT.json` | `f981805de6858bb7a939099ca55b565597087c4688a9bad2a26ad458569f24b3` |
| `audit-neon/INDEPENDENT_RESULT_REVIEW.json` | `a652008b280cc625fff22cc913080fea0e91529892e33b55c44683b9571e5296` |

- **Stop Session của `v10`:** Hiện ghi trung thực `UNCONFIRMED_NOT_INFERRED_FROM_STATUS` (chưa tạo `ct1-development-collection.v3.json` mới cho `v10`).
- **Bước kế tiếp chờ quyết định của Owner:** Xác nhận đã Stop Session `v10`, và chọn hướng xử lý cho **164 pending slots còn lại** (tiếp tục đóng gói & Quick Save Job 4 continuation bắt đầu từ `077/F` trên cùng source `0fde6ac3`, lưu ý nguy cơ tổng chuỗi vượt 4 jobs và tỷ lệ F `INVALID`/rỗng cao đã ghi nhận).
