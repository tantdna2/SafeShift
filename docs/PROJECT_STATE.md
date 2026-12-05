# SafeShift — PROJECT STATE

## Hiện hành — Development80 v10 (Job 3) COMPLETE: 0 OOM mới, 75 RETURNED, 164 pending, 05/12/2026

- [Kết quả Job 3 v10 đã kiểm chứng kép 36/36 điểm](research/CT1_DEVELOPMENT80_VERSION10_RESULTS_20261205.md):
  Kaggle `v10` (`attempt = ct1-dev80-eb27a7d83a4e`, source `0fde6ac3`) chạy liên tiếp
  **71 slots mới (`006/D..076/A`)** với cổng `sdpa-sm75-probe` PASS trên cả hai T4 SM75
  và **`0` lỗi CUDA OOM mới**, kể cả 6 slot F `4.765` input tokens và **`F013` chạm trọn
  envelope `4.765 + 768 = 5.533` tokens** (peak allocated/reserved GPU0 `8,375/8,461 GiB`,
  GPU1 `9,191/9,361 GiB`; giảm `~5,3 GiB` trên GPU0 so với mức nổ OOM của v8).
- Cộng dồn 240 slots: **75 `RETURNED`** (**58 `SUCCESS`**, **17 `INVALID`**), **1**
  `TECHNICAL_ERROR` lịch sử (`005/F` v8 giữ nguyên, không retry), **0** uncertain/orphan,
  còn **164 `NOT_ATTEMPTED`** (`A54/D55/F55`), `first_pending` tại **`077/F` (`p-6405f9556251`)**.
  Worker đóng sạch tại `4.686,5s / 5.400s` đúng cổng `600s` watchdog + `125s` export.
- Trong 23 F mới ở Job 3: `17` `INVALID` (`7` chạm cap `768` đứt JSON + `10` lỗi wire/enum)
  và `6` valid đều `unknown`/rỗng (cộng dồn `7/7` valid F rỗng; `P/R01/AF` chưa nâng mức ca
  nào so với `A` trên 26 ca đủ dữ liệu; chưa mở GT/ảnh/TEST). Đã dùng `3/4` jobs trong
  `MAX_JOBS = 4` (`panel_cost_status = UNVERIFIED`); 164 pending còn lại dự kiến cần 2–3 jobs
  nữa (`OWNER_UNCAPPED`, vượt 4 sẽ báo `SCIENTIFIC_COST_CAP_EXCEEDED` và giữ trọn raw).
- Stop Session của `v10` đang `UNCONFIRMED_NOT_INFERRED_FROM_STATUS`; chờ Owner xác nhận
  Stop Session và chỉ đạo đóng gói tiếp Job 4 hay đánh giá trước.

## Hồ sơ trước run v10 — Development80 OOM recovery, Job 3 v9 Quick Save NO RUN, 05/12/2026

- [Bản sửa, gói phát hành và hướng dẫn Job 3](research/CT1_DEVELOPMENT80_OOM_RECOVERY_20261205.md).
  Efficient SDPA chỉ áp dụng prefill text decoder từ `006/D`. Giữ
  `DEVICE_MAP`, 25/25 file native, prefix Q21 và 001–005. Còn **235 slot**
  A78/D79/F78. F005 giữ TECHNICAL_ERROR, không retry.
- Source `0fde6ac32fdaa87094ff02cb32acbc4d9e890426`, notebook conditional
  `beec5a5b45aa015503ddb881b50fdeafd23ce4be`. CPU smoke và kiểm thử mục
  tiêu PASS trong phạm vi Windows. Neon audit exact source và final-byte
  **PASS, 0 BLOCKER, 0 MAJOR**. Chưa chứng minh VRAM fit trên 2×T4 hoặc
  bit-exact parity với token của v8. Probe sống chạy trước model load và intent slot.
- Theo chỉ thị mới của Owner, đã phát hành tuần tự không-chạy (`no_run=True` /
  `QUICK_SAVE` enum `3`, `0` Run): `ct1-development80-source-20261205/4` (346 file),
  `ct1-development80-q21-parent-20261205/4` (7 file Base64, 0 nested ZIP, decode
  đúng v8 `88155391…`) và notebook `nguynanhtn/safeshift-ct1-development80-20261205`
  **version 9** (`kernelId: 149631541`, attempt `ct1-dev80-eb27a7d83a4e`, gắn
  `source/4`, `parent/4` và bốn heavy `/1`, Private/T4×2/Internet OFF, giữ `v1–v8`).
  Neon tải mới và đối soát chỉ-đọc độc lập **PASS, 0 BLOCKER, 0 MAJOR, 0 MINOR**.
  Chưa Run/session/GPU; Owner trực tiếp bấm **Run All** trên v9. Giữ 5400 s/job,
  scientific MAX4 và full ledger.

## Hiện hành — Development80 v8 PARTIAL, OOM F005,235 pending, 05/12/2026

- [Kết quả đã kiểm chứng kép](research/CT1_DEVELOPMENT80_VERSION8_RESULTS_20261205.md):
  v8Kaggle COMPLETE nhưng worker CUDAOOM ở call005/F4765tokens;4/240RETURNED
  parserSUCCESS,1consumedTECHNICAL_ERROR,0INVALID/uncertain,235pending(A78/D79/F78).
  Không retry001..005. Firstpending006/D; chưa build/upload/run continuation.
- Launcher/custody/closure/export PASS,82outputs943946bytes nguyên SHA; raw/token/
  intent/failure/Q21prefix đầy đủ. Neon tính độc lập rồi so collector25/25 khớp.
  Không GT/ảnh/WSL/runtime trial hoặc inference mới khi hậu kiểm/resume.
- OOM là resource thực tế, không schemaF hay lỗiseal v6; còn23pendingF cùng4765
  tokens và24D4215tokens chưa đo. **Chưa bàn giao continuation nguyên cấu hình**
  trước xử lý VRAM; không suy Q21/CPU/load/RAM PASS thành full80GPUfit.
- Một F returned vẫnunknown/rỗng và trùng ví dụ prompt; utility/copyingcause chưa
  thiết lập. Costledger2jobs trongMAX4 nhưng panelcostUNVERIFIED vì1OOMcost chưa đo;
  cancelledv2-v5usage/billingUNKNOWN, không first4subset/refund.
- Owner xác nhận StopSession riêngv8; collection append đúng actualparentarchive/
  profile, hồ sơUNCONFIRMED cũ giữ nguyên. Source/native/scoring/method không đổi.

## Hồ sơ trước run v8 — Sửa launcher v6, notebook v7 NO RUN, 05/12/2026

- [Bản sửa và hồ sơ](research/CT1_DEVELOPMENT80_LAUNCHER_FIX_20261205.md): v6ERROR
  do generatedchild dùng undefinedseal trước nativeentry; source `df8e0d9a`
  dùng child-localprofile_sha256, thêm staticguard/exactrenderedcell regression.
  Hai reviewer Codex/Neon audit và đọc chéo/finalbytecheck PASS; không WSL/Linux,
  không thử runtime sau audit theo Owner. Native/runtime/scoring/science giữ nguyên.
- Notebook `nguynanhtn/safeshift-ct1-development80-20261205` **version7** đã
  no_run=True QUICK_SAVE, source/3,parent/3 và4heavy/1, Private/T4/InternetOFF.
  Chưa Run bản sửa; dùng v7 thayv6. Attempt mới `ct1-dev80-f029a94b1262`,240pending.
- Raw/log/source v6 và lịch sửv2-v5cancel giữ nguyên, cancelledusage/billingUNKNOWN.
  Owner xác nhận StopSession riêngv6. Không qualification lại/Fmethodchange,
  retryconsumed/uncertain, TEST,quotaexpansion hoặc merge.

## Hồ sơ trước lỗi v6 — Development80 đã upload/attach6, NO RUN, 05/12/2026

- Theo yêu cầu Owner mới, hai Private Dataset source/2 và parent/2 cùng notebook
  development v1 đã phát hành, gắn đủ6 Inputs, chỉ no_run=True QUICK_SAVE enum3.
  [Links, SHA và hồ sơ](research/CT1_DEVELOPMENT80_PUBLICATION_NO_RUN_20261205.md).
  Notebook `nguynanhtn/safeshift-ct1-development80-20261205`, kernel149631541;
  Private/T4 GPU ON/Internet OFF. **Chưa Run/session/GPU/inference.**
- Parent/1 Kaggle tự giải nén nestedZIP; giữ lỗi và dừng trước SaveKernel.
  Source repair `6c050e7f`, conditional HEAD `63874b15` thêm bounded Base64 transport;
  code/finalbinding audit độc lập PASS, source345 và parent7 file remote khớp SHA,
  decode exact Q21 ZIP; native25/scoring/science không thay đổi.
- Actual attempt `ct1-dev80-aa71fd81c0ae`,240 pending; old attempt chưa chạy được
  supersede giữ lịch sử. Bốn heavy Inputs `/1` giữ nguyên; không qualification lại.
  Tiếp tục theo quyền đã cấp khi Owner chạy, chỉ pending, không consumed/uncertain.
- Cổng5400s/job/600s-call/125s-export, scientificMAX4 và mọi metric giữ nguyên;
  không suy CPU/readback PASS thành GPUfit/utility. Latest instruction là chưa chạy.

## Hồ sơ trước sửa transport — Development80 Job2 READY cho Owner upload/run, 04/12/2026

- Owner đã xác nhận Q21 Stop Session và không còn session chạy. Collection/resource
  thật được append, không sửa hồ sơ UNCONFIRMED cũ. Helper R2 và builder `b46c9b9f`
  tạo release actual; audit độc lập đủ6 binding checks PASS:
  **READY_FOR_OWNER_DEVELOPMENT80_JOB2**, không phải GPU/model/scientific PASS.
- [Bàn giao chính thức](research/CT1_DEVELOPMENT80_OWNER_HANDOFF_20261204.md)
  có đường dẫn D, SHA notebook/two ZIP,6 Inputs và hướng dẫn tối đa3 bước.
  Attempt `ct1-dev80-c01e51b461e0`,240 slots pending; không qualification lại.
  Source/native25/scoring/cohort/prompt/revision/parser/policy19/metric giữ nguyên.
- Owner trực tiếp upload/run. Chưa có agent upload/Run/GPU/inference/TEST.
  Same-job VM gates fail-closed; technical uncapped trong quota,5400s/job,
  scientific MAX4 không đổi và không subset. Chưa đo full80 VRAM/latency/utility.
- Continuation mechanism đã audit; sau mỗi job cần actual journal/profile/
  collection để bind/audit notebook tiếp theo, chỉ pending, không retry
  consumed/uncertain/failure. Không phát hành continuation với parent giả định.

## Hồ sơ trước xác nhận — Owner cấp Development80; activation chờ Stop Session Q21, 04/12/2026

- Owner đã chấp nhận hậu kiểm Q21 và hai CPU PASS, cấp official240 slots A/D/F
  cùng pending-only continuation trên Kaggle; Owner trực tiếp upload/run.
  Không cần cấp lại quyền chung hoặc qualification lại.
- [Trạng thái activation](research/CT1_DEVELOPMENT80_ACTIVATION_STATUS_20261204.md):
  helper R2 đạt PREACTIVATION_PACKAGE_PASS_PENDING_OPERATOR_FACT, đóng ACT-01..03;
  source `b46c9b9f`, native25 `13455744`, scoring `01b30e5d` không thay đổi.
- **BLOCKED_PENDING_Q21_STOP_SESSION_CONFIRMATION**: official Q21 COMPLETE,
  archive/closure verified nhưng chưa có xác nhận thao tác Stop Session thật.
  Chưa tạo collection/resource receipt thật hay live-pinned notebook; hai Inputs
  mới chỉ staged. Sau xác nhận mới activation và audit final-byte rồi Owner upload.
- Quyền private-cloud/data/resource hiện hành đã đối chiếu; bốn heavy Inputs `/1`
  còn sẵn. Quota raw lúc13:35:51UTC còn86125.424s danh nghĩa, không là reservation
  hay full80 GPU fit guarantee. Không mở rộng quota; job5400s, scientific MAX4 giữ nguyên.
- Chưa upload/run/GPU/inference/TEST trong task activation. Cohort/prompt/model/
  parser/policy19/metric/ngưỡng và240 slot chưa thực hiện vẫn giữ nguyên.

## Hồ sơ trước activation — Q21 hậu kiểm và Development80 CPU preparation, 04/12/2026

- [Báo cáo tổng hợp](research/CT1_Q21_POSTCHECK_AND_DEVELOPMENT80_READINESS_20261204.md):
  Owner chấp nhận Q21 TECHNICAL_QUALIFICATION_PASS; audit ảnh mù đúng một ảnh
  không xác minh hazard/rule HIT bị F bỏ sót. Unknown/observation rỗng hợp lệ;
  trùng121 byte ví dụ prompt là quan sát, chưa chứng minh nguyên nhân sao chép.
  Utility trên80 ảnh chưa đo, không tự đổi phương pháp hay yêu cầu qualification lại.
- Scoring `01b30e5d` đạt CPU_SCORING_BINDING_PASS sau sửa/audit F1..F5:
  contract1..5, public scoring/cost/replay80/240 và tamper thật trên đĩa;
  freeze, metric và công thức cũ giữ nguyên. Không gọi full-suite PASS;
  lỗi lịch sử DECISIONS freeze_v2 và giới hạn kiểm thử được giữ trong báo cáo.
- Source chuẩn bị `b46c9b9f`, notebook HEAD `8e2689ef` đạt
  CPU_DEVELOPMENT_PREPARATION_PASS; PREP-01..05 và bounded export đã audit lại.
  Ba notebook Q21_v3/capsule341 file là TECHNICAL_PREPARED_NOT_RUN / NOT_GRANTED,
  bốn authority pin null. Native25 từ `13455744` và Scoring R2 giữ nguyên byte.
- **Development80 live BLOCKED / NOT_GRANTED**: chờ collection/StopSession Q21,
  quyền live đúng phạm vi và resource admission, exact-source activation/binding,
  rồi hai Input nhỏ mới theo quyền upload. Chưa upload, chạy GPU/inference/Kaggle
  hay mở TEST. Cohort80/240 NOT_ATTEMPTED, policy19, Qempty BLOCKED_SPEC giữ nguyên.
- Technical job count theo Owner là uncapped; job5400s và scientific MAX_JOBS4
  giữ nguyên. Chuỗi >4 giữ raw nhưng không admissible với frozen scorer, không subset.
  N=1 F37 không chứng minh budget/VRAM full80; không suy CPU PASS thành GPU fit.
- Các mục02/12 và trước bên dưới là hồ sơ lịch sử, không thay trạng thái hiện hành.

## Lịch sử — CT1 successor · SPEC R3 PASS, ứng viên CPU, 02/12/2026

- Owner đã chốt D01 B, cabinet literal, D02–D05 A; Neon audit R3 đúng5 hash
  xác nhận SCIENTIFIC_SPEC_PASS_FOR_CPU_IMPLEMENTATION, thay trạng thái chờ
  audit successor trước đó. Năm file SPEC R3 và29 sealed v1 giữ nguyên byte.
- [CPU successor](research/THESIS_CT1_SUCCESSOR_CPU.md) triển khai parser/
  registry joins19 scoped paths01/02/03, public ADF80/240 replay, exactA,
  scorer v1 projection, journal/raw-before-parse và instance composition.
  Ba generic PPE/foreign/small vẫn chặn; Q full scoring vẫn bị từ chối.
- Audit triển khai R1 đúng `0b2e245` là NEEDS_REVISION; candidate R2 sửa sáu
  blocker về partial restore/job-prefix/parser/pending/preflight/raw custody,
  bổ sung closure CPU và API đọc; kết quả re-audit R2 ghi ở mục tiếp theo.
- Neon R2 tại `5dd49c3` đã xác nhận đóng đủ11 phát hiện R1, nhưng tìm lỗi
  trần64 KiB trên token record hợp lệ. Candidate R3 tách slot-data512 KiB khỏi
  controller64 KiB, expanded ZIP96 MiB/nén32 MiB, thêm token-boundary roundtrip
  và bốn kiểm tra phòng thủ; chờ focused Neon R3 exact-HEAD audit.
- Notebook successor R3 chuẩn bị PREPARED_NOT_RUN, source-commit/hash-bound,
  inventory253 file và config Qwen3; commit notebook tách source.
  Kiểm toàn import closure trước project import. Code/native composition/
  notebook còn chờ audit độc lập đúng HEAD. Không chạy model/ảnh/GT/TEST,
  GPU/Kaggle/upload hay cấp execution grant; CPU reachability là synthetic.
- Phần v1 và giới hạn full-suite/selected baseline bên dưới là lịch sử giữ nguyên;
  không dùng BLOCKED metadata v1 để mô tả coverage successor19 luật.

## CT1 E2 · SPEC_PASS và ứng viên CPU, 02/12/2026, Draft PR #216

- [Quyết định Owner](research/DECISIONS.md#dec-20261202-owner-ct1-spec-gate)
  cấp triển khai CPU sau SPEC_PASS. Neon xác nhận đúng ba hash R2 trong
  [freeze](../configs/ct1_e2/spec_freeze.json).
- Ứng viên triển khai parser F, executor subset, replay/anchor A và bộ
  chấm development. Bản sửa theo audit bổ sung đối soát thời lượng job,
  điều kiện dùng AF làm đối chứng, thứ tự cổng chính và kiểm hash trước
  import toàn bộ mã CPU của notebook.
  [Hướng dẫn tái lập và giới hạn](research/THESIS_CT1_E2_CPU.md).
  [Notebook chuẩn bị](../notebooks/SafeShift_CT1_E2_CPU_PREPARATION.ipynb)
  ở trạng thái PREPARED_NOT_RUN. Neon R2 đã xác nhận CPU_CODE_PASS_FOR_PREPARATION
  trên `6a6dc2b1`; receipt đã đối soát. [Coverage v2](research/THESIS_CT1_E2_COVERAGE.v2.md)
  bổ sung evidence register/diagnostic, không activation; audit exact HEAD
  của delta coverage mới còn chờ.
- Full-suite trên ứng viên trước bản sửa đã chạy một lượt CPU. Phân hoạch
  1.701 test cấp cha gồm 1.414 PASS, 232 SKIP và 55 có FAIL/ERROR ngoài CT1.
  Unittest ghi 235 sự kiện SKIP, 20 FAIL và 61 ERROR vì có subtest.
  Đối chứng Neon selected9 tại `99b753b0`/`6a6dc2b1`: 0/9 lỗi quy cho CT1 E2,
  7 stale-pin predates và 2 environment-specific; 46/55 affected còn chưa
  xác minh riêng. Merge `08b88514` có dịch một số hash; không suy kết quả
  selected panel sang toàn PR hoặc gọi full-suite PASS.
- V1 chỉ kích hoạt ba luật phổ quát Level01, nên P và R01 trùng nhãn.
  Chiến dịch đủ mức giữ BLOCKED_SCIENTIFIC_COVERAGE. Q chưa có hợp đồng
  nhãn cho nhánh không có hit. Quyền chạy, cohort, TEST và release vẫn đóng.

## Hiện hành — CT1 Pilot48 khoa học CPU, 01/12/2026, Draft PR #216

- Base thực nghiệm `5156f23eac308060100e085a02ce9c274ef6fb0a`; ZIP cuối
  `f29db40e4395a551c6c1220fa4dd37c37f4e2e14cec69697e78e3824fed4533d`.
  Kỹ thuật **144/144 RETURNED**, 140 SUCCESS và 4 INVALID giữ nguyên.
  Không retry, sửa raw/parser/GT, không mở TEST hoặc chạy thêm Kaggle/GPU.
- Owner cho đánh giá CPU đúng 48 TRAIN. Codex Sol6.1 High/Hydrogen High
  xem ảnh độc lập, khóa trước claim; khóa 92 phiếu E/S hợp lệ trước phân
  xử và mở GT. Đây là AI review có giới hạn, không chuyên gia con người.
- Kết quả planned A/E/S: Accuracy 25/26/27 trên48; recall01 4/6/7 trên20;
  Hazard→Normal 4/9/6 trên32; severe01→04 1/4/2 trên20. E tăng một số điểm
  nhưng gây suy giảm an toàn và chưa hơn đối chứng S. **Chưa đủ bằng chứng
  chọn E thay A hoặc gọi CT1 thành công khoa học.**
- [Báo cáo, confusion, evidence, ví dụ và chi phí](research/THESIS_CT1_PILOT48_SCIENTIFIC_RESULTS.md).
  Hydrogen audit code/nguồn/số học PASS, không lệch số/hash/custody; giữ
  biên nhận final HEAD riêng. Owner/ChatGPT chốt giữ/sửa development/dừng; pilot160,
  Full-TRAIN, TEST, khoa học mới và merge PR216 chưa được tự mở.

## Lịch sử — Chuẩn bị CT1–CT3 sau PR #136, 27/11/2026

- **PR #136 MERGED / hậu kiểm PASS.** Merge `77d625ad6b9f1bd52c1cc3b3bdc4e60aebf3251a`
  có hai parent `c238f841fb766db430df83ba22967e6b03713952` và
  `19d345d8fa7e381a4109ac5d909d51c8c6f69cb4`. Tree
  `4a6f1d465d9de2ebef4963e094531b2f1ffe6304` khớp HEAD đã audit.
  [PASS re-audit và hòa giải](https://github.com/tantdna2/SafeShift/pull/136#issuecomment-7208189828).
- **CT1** ưu tiên Qwen3. Audit hỗ trợ bằng AI đã khóa đủ 16 ảnh TRAIN và
  phản biện mù 8 ca. Đối chiếu sau khóa xác minh SHA-256 của 32 JSON/TXT
  và cả 16 liên kết ảnh. TXT và GT theo thư mục cùng mức ở 16/16, cùng
  miền ở 15/16. Căn cứ ghi trong nguồn gồm dấu hiệu nhỏ, PPE ngoài
  khung, khói rõ, loại làn chưa xác minh và một bất nhất miền. Chưa
  xác nhận precedence giải thích các lỗi 01→02. Đã triển khai bộ CPU A/E/S cho
  Evidence-based Reasoning. [Hợp đồng pilot](research/THESIS_CT1_EVIDENCE_PILOT.md)
  gồm parser và bộ chấm evidence tách GT. [Native candidate](research/THESIS_CT1_NATIVE_RUNBOOK.md)
  chuẩn bị 48 TRAIN development và 144 lượt A/E/S, chờ live preflight và Owner.
  Đa tỉ lệ là ablation và domain-aware chờ nguồn miền vận hành. Báo cáo và biên nhận nằm cục bộ dưới
  `data/processed/CT1-AI-audit-16/` tính từ gốc dự án. [Kế hoạch CT1](research/THESIS_CT123_PREPARATION.md#đối-chiếu-annotation-và-ưu-tiên-ct1-sau-audit).
  A/B/C, hồ sơ validation, biên khoa học, quota và quyền chạy vẫn có
  điều kiện. Chưa chạy inference SafeShift mới. TEST giữ khóa.
- **CT2** là hướng thuật toán riêng. Sàng lọc ba sản phẩm nhãn Full-TRAIN
  bằng CPU trên 3.763 TRAIN đã phơi nhiễm hoàn tất lưới M/K với 240 ô
  seed/budget. Hai lượt cho cùng output/receipt SHA256. Biên nhận và
  [số gộp theo ngân sách](research/THESIS_CT123_PREPARATION.md#kết-quả-screening-train)
  thuộc `EXPLORATORY_EXPOSED_TRAIN`, nguồn giữ `PROVISIONAL_PRE_FINAL_ADMISSION`.
- **CT3** hỗ trợ audit mù, truy nguồn và review CT1/CT2. Study người dùng cần
  quyền, reviewer và chuẩn chấm riêng. HNLO theo nguồn và calibration vẫn có
  điều kiện. TEST 1.250 giữ khóa. Final Admission và học vụ tiếp tục theo
  phạm vi tương ứng.
- [Quyết định Owner](research/DECISIONS.md#dec-20261127-owner-ct123-implementation)
  và [hợp đồng chuẩn bị](research/THESIS_CT123_PREPARATION.md). Thay đổi này
  đi trong một Draft PR triển khai riêng sau #136.

## Lịch sử — Benchmark First trước merge #136, 27/11/2026

- Main xác minh trên GitHub tại `c238f841fb766db430df83ba22967e6b03713952`.
  Tiếp tục cùng [Draft PR #136](https://github.com/tantdna2/SafeShift/pull/136)
  với lịch sử merge main thông thường. Audit FAIL tháng 10 là hồ sơ lịch sử.
  Bản sửa và extension trên HEAD mới cần review và audit riêng.
- Owner đã chốt Qwen3 Composite V1, InternVL3.5 Grammar V2 và MiniCPM
  Normalization V1 để so nhãn trên cùng TRAIN, giữ MiniCPM C1 làm sensitivity.
  [Quyết định Benchmark First](research/DECISIONS.md#dec-20261127-owner-benchmark-first).
- Benchmark đo đủ 3.763 ID cho cả ba sản phẩm dưới trạng thái
  `PROVISIONAL_PRE_FINAL_ADMISSION` theo quyền Owner mới. Bảng lớp/miền,
  ma trận và đối chiếu cặp đã hoàn thành. Cả 205 conversion MiniCPM là
  GT Normal. Bộ kiểm số học độc lập đạt 3.204 phép đối chiếu.
  Final Admission của các route vận hành và score chung vẫn riêng.
  [Báo cáo kết quả](research/FULL_TRAIN_BENCHMARK_V1.md).
- Đã truy nguyên các nhóm lỗi A–E từ 24 ID có nguồn, GT và output đã kiểm.
  Ba phương án CT1–CT3 là audit rubric/severity, triage có giới hạn workload
  và viewer truy bằng chứng. Bằng chứng visual, validation độc lập và
  phương pháp chờ quyết định theo phạm vi áp dụng. Rubric dùng E1 cùng protocol, E2 ablation,
  E3 stress test, E4 error analysis và E5 tái lập. Scope hiện hành là CPU
  và kết quả đã lưu. TEST, GPU và Kaggle nằm ngoài phạm vi.
- Đã quy cả 46 mục FAIL/ERROR của lần discovery trước về lỗi tái hiện trên
  main. Không thấy hồi quy PR trong nhóm đã kiểm. Draft chờ xác nhận review
  chính thức và quyền merge riêng theo quy trình hiện hành.

## Hiện hành — MiniCPM-V-4 Full-TRAIN đã hoàn thành — 26/11/2026

| Trạng thái | Bằng chứng và phạm vi |
| --- | --- |
| `EXECUTION_COMPLETED_OWNER_CONFIRMED` | Owner xác nhận đã chạy xong Full-TRAIN MiniCPM-V-4. Serial 23 xử lý 669 ảnh cuối, gồm 611 `SUCCESS` và 58 `INVALID`. [Bản ghi Owner](research/DECISIONS.md#dec-20261126-owner-minicpm3763-execution-completed). |
| `OFFLINE_VERIFIED_PROVISIONAL` | Fast PR #212 kiểm hai bản journal cục bộ. Có đủ **3.763/3.763** ID TRAIN, mỗi ID một lần, đúng ordinal 0–3762. Có **3.558 `SUCCESS`, 205 `INVALID`, 0 `TECHNICAL_ERROR`, 0 `NOT_ATTEMPTED`**. Phân bố dự đoán Level01/02/03/04 là **145 / 206 / 286 / 2.921**. Tổng `overhead_seconds` và `call_seconds` của 13 lượt có kết quả là **56.648,2 giây**. [Bằng chứng cục bộ và cách đối chiếu](research/MINICPM_FULLTRAIN_INVALID_REVIEW_20261126.md#đối-chiếu-full-train). |
| MiniCPM Full-TRAIN Normalization V1 | Owner trực tiếp duyệt chuyển 205 đầu ra C1 `INVALID` có đúng cụm mô tả Normal sang `Level04` bằng CPU. Bản dẫn xuất cục bộ đủ **3.763/3.763** nhãn hợp lệ và giữ đủ 3.558 dự đoán `SUCCESS` gốc. Phân bố Level01/02/03/04 là **145 / 206 / 286 / 3.126**. [Quyết định Owner](research/DECISIONS.md#dec-20261126-owner-minicpm-fulltrain-normalization-v1), [báo cáo, receipt và hướng dẫn tái kiểm](research/MINICPM_FULLTRAIN_NORMALIZATION_V1.md). |
| `FINAL_ADMISSION` / `SCIENTIFIC_QUALIFICATION` | **PENDING.** Fast trả về `PENDING_FINAL_RECONCILIATION`. Final Admission còn cần đối soát provider của Owner, phê duyệt gắn hash, certificate và `official-report`. Quyền sử dụng trong phân tích khoa học theo quyết định O2–O6 áp dụng. [Quy trình Final Admission](MINICPM_OFFLINE_CONTINUATION.md). |

Replay cục bộ cả 205 đầu ra xác nhận một nhóm lỗi duy nhất. MiniCPM điền
cụm mô tả Normal có trong prompt vào trường `safety_level`. Parser C1 trả
`INVALID` đúng hợp đồng vốn yêu cầu mã định danh. Kết quả strict C1 vẫn là
bản ghi thực thi với độ phủ 94,55%. Normalization V1 ghi độ phủ 100% của bản
dẫn xuất riêng dưới `data/processed/minicpm-fulltrain-normalization-v1/`.
[Phân tích nguyên nhân, phương án và kiểm thử](research/MINICPM_FULLTRAIN_INVALID_REVIEW_20261126.md).

## Lịch sử — MiniCPM-V-4 sau Serial 22 — 24/11/2026

| Phạm vi | Trạng thái và bằng chứng |
| --- | --- |
| Nguồn | Main `f520688adef4c73a142a69d1542a630a147854ac`, PR #211 đã merge. V5 gốc cho Serial 9–19, runtime PR #211 từ Serial 20. |
| Serial 22 | Operator báo kernel `147046083` bị hard deadline ở admit sau 600,06 giây rồi được đóng bằng companion PR #211. Journal đến event #28, `FAILED_PRE_NATIVE_NO_USABLE_RESULTS`. Operator xác nhận chữ ký closure. Codex chưa nhận Output hoặc hai mirror production. |
| Tiến độ | Operator báo 2.947 SUCCESS, 147 INVALID, 669 NOT_ATTEMPTED, `next_ordinal=3094`. Serial 23 chưa reserve. |
| Draft | Admit 1.800 giây, giới hạn launch và export, tái sử dụng lịch sử đã xác minh và đường release nguồn thứ ba. Serial 23 cần release, ticket, quota và Input thật qua Operator. [Ngân sách và runbook](MINICPM_SERIAL22_RECOVERY.md). |

## Lịch sử — MiniCPM-V-4 Serial 19 — 23/11/2026

| Phạm vi | Trạng thái và bằng chứng |
| --- | --- |
| Nguồn đối chiếu | Main `57fb693648a03469eb25778e7a63f5be4ac0f501`. PR #210 đã merge. [Release Operator PR #210](https://github.com/tantdna2/SafeShift/pull/210#issuecomment-7063393426). |
| Serial 19 | Operator báo kernel `146811245`, CPU `HARD_DEADLINE` sau 600,06 giây, mã thoát −9 và chỉ có supervisor ZIP. Báo cáo 2.559 SUCCESS, 118 INVALID, 1.086 NOT_ATTEMPTED. Chứng cứ Output và hai mirror production chưa có trong workspace Codex. Closure production chưa được xác minh. |
| Sửa runtime và companion | Trần CPU riêng 1.200 giây với chính sách hiện hành. Kiểm SHA tại stage dùng dữ liệu, giảm replay và ghi thời gian từng phần. `close-pre-native` dùng chứng từ và event V5 hiện có. [Runbook và hồ sơ nguồn](MINICPM_SERIAL19_RECOVERY.md). |
| Serial 20 | Chờ review, audit, merge được cấp riêng, hậu kiểm, hai release xác thực và gate quota/Input hiện thời. Giữ cùng journal, khóa Operator, lịch sử và các hold. |

## Lịch sử — MiniCPM-V-4 sau Serial 11 — 21/11/2026

| Phạm vi | Trạng thái và bằng chứng |
| --- | --- |
| Nguồn GitHub | PR #209 đã merge vào `main` tại `6bad2ead3ea57134f3665703fb87563acc49a708`. Đây là base của PR tối ưu. SHA256 của release trong registration khớp comment Owner trên GitHub. [PR #209](https://github.com/tantdna2/SafeShift/pull/209), [release V5](https://github.com/tantdna2/SafeShift/pull/209#issuecomment-7033394502). |
| Tiến độ do Operator báo cáo | Serial 11 đạt `OFFLINE_VERIFIED_PROVISIONAL`, 808 `SUCCESS` và 2.955 `NOT_ATTEMPTED`. Operator báo `accept` thành công sau restart. Owner chưa xác nhận kết quả cuối của `forecast` cho Serial 12. |
| Đối chiếu local chỉ đọc | Primary và mirror cùng có sáu event nối hash. Event 5 giữ reservation Serial 11 và event 6 ghi `OFFLINE_VERIFIED_PROVISIONAL` với đúng các số trên. Hai head cùng SHA256 `e106270e971683ee18509bcc5c5bd862673483506accae22d63287533e67475f`. Sáu tệp dưới `custody/11` trùng SHA256 giữa hai bản. |
| Serial 12 | Trong snapshot local, cả hai journal dừng ở Serial 11. Không thấy reservation, ticket hay `handoffs/12`. Trạng thái capsule, kernel và quota ở provider chưa xác minh. Owner gate vẫn bắt buộc. |
| Companion tối ưu | Kiểm thử CPU synthetic. Chờ review trực tiếp, audit độc lập, merge được cấp riêng, hậu kiểm và release Operator ràng buộc đúng prefix. Cả 808 ảnh vẫn ở trạng thái tạm thời. [Runbook MiniCPM](MINICPM_OFFLINE_CONTINUATION.md). |

## Hiện hành — InternVL3.5 Full-TRAIN đã hoàn thành — 19/11/2026

| Trạng thái | Bằng chứng và phạm vi |
| --- | --- |
| `EXECUTION_COMPLETED_OWNER_CONFIRMED` | Owner xác nhận đã chạy xong trên toàn bộ **3.763 ảnh InspecSafe-V1 TRAIN gốc**, kết quả đã lưu cục bộ và được Owner chấp nhận về mặt thực thi. Nguồn là xác nhận trực tiếp trong cuộc trò chuyện giao task ngày 19/11/2026, được lưu trong [bản ghi Owner](research/DECISIONS.md#dec-20261119-owner-internvl3763-execution-completed). |
| `LOCAL_ARTIFACTS_VERIFIED` | Báo cáo Codex ngày 15/11 ghi nhận 3.763/3.763 ID có kết quả, đủ ordinal 0–3762, mỗi sample ID xuất hiện một lần và cả 3.763 nhãn hợp lệ. Phân bố dự đoán Level01/02/03/04 là **245 / 598 / 1.418 / 1.502**. Kiểm tra SHA256, CRC và checksum theo từng thành viên áp dụng cho 25 ZIP còn lưu trong chuỗi custody. Nguồn cục bộ tại `data/processed/independent-train3763-audit-20261115/01_DATA_INTEGRITY.md` và `run-20261115-095439/coverage.json` trong cùng thư mục. |
| `FORMAL_RECONCILIATION` / `SCIENTIFIC_QUALIFICATION` | **PENDING.** Còn thiếu xác minh lịch sử và chứng từ provider, xử lý thẩm quyền ghi journal, final certificate và bản xuất `official-report`. Việc sử dụng InternVL cho báo cáo khoa học còn cần xác minh quyền và điều kiện phân tích áp dụng. Các điều kiện này độc lập với trạng thái hoàn thành thực thi và kiểm tra cục bộ. [Quy trình đối soát](TRAIN3763_DEFERRED_RECONCILIATION.md). |

**Attempt 23.** Owner giải thích lượt đầu gặp lỗi và Owner chủ động chạy lại để
lấy kết quả. Hai lượt chạy/kernel trong hồ sơ là hệ quả của lần chạy lại sau
lỗi. Kết quả chạy lại nằm trong ZIP mà journal continuation tham chiếu ở
`event-000025.json`. Giữ nguyên lịch sử lượt đầu và SHA256, log, receipt của cả
hai lượt. Lịch sử phiên bản và chứng từ Kaggle vẫn cần đối soát chính thức.
[Bản ghi Owner và tham chiếu cục bộ](research/DECISIONS.md#dec-20261119-owner-internvl3763-execution-completed).

**Tiếp nối.** Các phiên ChatGPT, Codex và Antigravity dùng xác nhận trên, không
hỏi lại Owner về độ phủ 3.763 ảnh hoặc lý do chạy lại Attempt 23. Chỉ mở lại câu
hỏi về nguyên nhân khi có bằng chứng mới, cụ thể và mâu thuẫn với giải thích đã
ghi. Trạng thái `PARTIAL` hoặc `NOT_ATTEMPTED` trong báo cáo GitHub/ledger cũ và
việc thiếu bảng metric chính thức đều không phải căn cứ yêu cầu chạy lại.

**Việc tiếp theo cho phân tích TRAIN.** Đối chiếu các chứng từ còn thiếu cho
InternVL, ưu tiên so sánh nhãn Qwen3 Composite V1 và InternVL3.5 trên đúng cùng
3.763 ID khi đủ điều kiện theo giao thức đã duyệt. Qwen3 Composite V1 có đủ
3.763 nhãn hợp lệ và đã được Owner duyệt cho phân tích nhãn TRAIN trong phạm vi
quyết định riêng. Loại `train3763_final_metrics.json` cũ khỏi bảng chính thức vì
sai quy ước nhị phân. Giao thức khóa dùng Level01–Level03 là Hazard và Level04
là Normal. [Quyết định Qwen3](research/DECISIONS.md#dec-20261115-owner-qwen3-full-train-composite-v1)
và [giao thức Seminar](research/SEMINAR_PROTOCOL.md).

## Historical / MiniCPM after Serial 8 / 20 November 2026

Local custody verifies successful admit/setup/reclaim/CPU, then a supervised
GPU-stage failure at `nvidia-smi` exit 12. Only the supervisor ZIP and sidecar
are present. There were zero native loads or calls, all **3,763 TRAIN IDs**
remain `NOT_ATTEMPTED`, and the reservation is **10,826 calls / 8 jobs /
230,400 physical GPU-seconds**. Read-only GetKernel v1 and latest returned
private kernel **145987007**, version 1, COMPLETE at the signed slug. Its
reported original slug was `nguynanhtn/notebook1358a4d09b`. Both responses
matched the signed code and five attachment names and reported GPU enabled,
machine shape `NvidiaTeslaT4`. The sealed failure precedes CUDA. Container
allocation, mounted NVML and the specific cause of exit 12 remain unverified.
The versioned Output had 246 files and one supervisor ZIP/sidecar pair.
Both downloads matched the originals. Local CPU replay verified the signed
projection and decoded 3,763 images (3,724 JPEG and 39 PNG).

Serial 9 is blocked pending direct HEAD review, independent audit, authorized
merge, postmerge verification, the Owner's provider closure and a fresh
source-bound release. The original Operator will use new mirrored custody
and a new slug, private capsule and ticket, with all eight reservations carried
forward. [Serial 8 closure and Serial 9 runbook](MINICPM_OFFLINE_CONTINUATION.md#serial-8-gpu-stage-closure-and-serial-9--20-november-2026).

### Historical status after Serial 7 / 19 November 2026

The Serial 7 supervisor sealed successful admit/setup/reclaim stages and a
CPU child failure during GitHub authority lookup. The local evidence shows
zero native loads and calls, no attempt ZIP and 3,763 `NOT_ATTEMPTED`. Holds
remain 10,726 calls / 7 jobs / 201,600 physical GPU-seconds. Provider closure
awaits read-only verification. The Serial 8 source uses a GitHub-pinned
supporting proof with live release and PR checks at every stage. Serial 8
requires direct review, independent audit, authorized merge, postmerge
verification and a fresh source-bound release. [Serial 7 evidence and Serial 8 transition](MINICPM_SERIAL8_AUTHORITY.md).

### Historical status after Serial 6

Local signed custody and the supervisor ZIP confirm a reclaim-stage RAM failure
before native execution. All 3,763 original TRAIN IDs remain NOT_ATTEMPTED.
Reservation totals are 10,626 calls / 6 jobs / 172,800 physical GPU-seconds.
The PR205 revision addresses the independent audit's call accounting,
same-stage TRAIN reads and directory traversal findings. The revised source
awaits direct HEAD review, independent re-audit, authorized merge, postmerge
verification and a fresh Serial 7 release. The Serial 6 evidence remains
\`LOCAL_DOWNLOAD_ONLY\`. [Incident and memory measurements](MINICPM_V5_RAM_REPAIR.md)
and [source transition](MINICPM_OFFLINE_CONTINUATION.md).

### Historical status through PR204

## CURRENT — Issue202 V7: Owner final approval, initial100, release30 days — 17/11/2026

[Owner decision6954626555](https://github.com/tantdna2/SafeShift/issues/202#issuecomment-6954626555)
supersedes PR203's second GitHub account requirement. New Codex task/branch
`codex/issue202-v7-owner-final` starts from main
`0f598f1f4f67619edbf8948492ac9b12af119edd`; one Draft PR, then STOP.

Offline delegation/release/ticket/final markers are version2. Old V1 grants and
`offline.review_logins` are rejected. Final admission needs ONE authentic Owner
Issue202 comment binding full ordered3763 manifest and Owner-obtained per-job
provider report; no second account or CLI admission locator. Source-stage four
approvals, exact source/tool subject hashes, signatures, all historical holds,
mirrored create-only custody, duplicate/replay guards and official-report
revalidation remain mandatory. SUCCESS/INVALID stay durable; technical failures
STOP. `scientific_qualified:false`, scientific selection PENDING.

`offline.unmeasured_calls=100` is only the first-job ceiling; time/quota can lower
signed max_calls. No measured throughput or completion promise. Job cap4h and
adaptive pre-call/export guards remain. Release expiry must equal actual
`issued_unix + 30*24*3600`; unsigned templates clear both timestamps. Fresh quota
and four fixed Inputs are checked per stage, fifth Private Capsule after upload,
all five before Owner Run. No reuse of old source grants.

Original Operator session stays `0b1d115c-c002-44e8-b22e-087226f6dc73`, with original
key/host. Only UNSIGNED offline preparation is allowed before merged-source
review/audit, separately authorized merge/postmerge and new exact-source release.
No real signing, init/stage, Kaggle/GPU, production journal writes or results in
this task. PR201 RAM/native, model/science/precision/parser and TRAIN/TEST bytes
remain unchanged. Validation evidence is recorded in
[V7 Owner approval acceptance](research/MINICPM_V7_OWNER_APPROVAL_20261117.md).
At code/tests commit `826b3f83ed358ee7ca59cdd594fce737124d199a`, **100 distinct
test IDs PASS** across Windows/Linux: Windows 90 PASS/5 platform SKIP, Linux 24
offline/full3763 PASS and 23 RAM/collection/supervision/adaptive PASS. All five
skips passed on Linux; overlapping IDs/subTests are not summed. No unresolved
FAIL/ERROR; subsequent delivery edits are documentation only. This is author CPU
validation, with direct review and independent audit still pending.

## HISTORICAL — PR203 MiniCPM offline serial continuation — 17/11/2026

PR203 [post-audit correction6943496144](https://github.com/tantdna2/SafeShift/pull/203#issuecomment-6943496144)
requires changes in the SAME branch/session/Draft PR. Earlier final-admission
checks distinguished comment IDs but allowed one Owner account in both roles;
the old positive fixture reproduced that flaw. The correction requires a
different authorized GitHub account by stable positive integer user.id AND
case-insensitive login, excludes Owner from the delegated reviewer allowlist,
and rechecks this at admission and official reading. Synthetic positives now
use a distinct mock reviewer; no real reviewer is designated. Missing genuine
independent reviewer authority remains BLOCKED. No prior source/audit PASS is
treated as approval of the corrected source; direct review and focused re-audit
remain required. Historical91-case execution evidence below is not proof of the
previously missing identity separation; corrected evidence is appended to its
[acceptance record](research/MINICPM_OFFLINE_ACCEPTANCE_20261117.md).
Correction tested at `babbac8e8b7858337417a74b9f25539a4e7f03a6`:97 distinct
CPU test IDs PASS across Windows/Linux, including full3763 self-admission
rejection and valid independent mock admission; no unresolved errors or
unexercised skips. [Per-ID OS matrix](research/MINICPM_OFFLINE_REVIEWFIX_TEST_MATRIX_20261117.csv)
and log hashes distinguish these author runs from the still-pending independent
audit accounting addendum. Current runtime SHA256
`32aabc133f7ebb9638863207398ab8c905f00bf75ca99d67aa19becc0ba0fd85`;
tool-manifest SHA256 `6accf28ddef2635c71eb0c5538ec04fe88ccb6e1a3fb16c29fd3e8e1dde47924`.
PR201 RAM/native/parser/Owner verifier bytes remain unchanged from the reviewed
delivery; no production data, journal, key, budget or authority was modified.

[Owner task202](https://github.com/tantdna2/SafeShift/issues/202) starts a NEW
Codex session/branch `codex/issue202-minicpm-offline-chain` from verified main
`e713d56d62a5a649a2078f2c2376fde6d025b978` (PR201 MERGED). One Draft PR, then
STOP for direct ChatGPT review and a NEW independent Antigravity audit session;
only separately authorized merge/postmerge and authentic exact-source release
can activate the route. No production journal, signing/publication, GPU/Kaggle
job, TEST or scientific result is produced by this coding task.

[Vietnamese runbook](MINICPM_OFFLINE_CONTINUATION.md) documents the new source-
bound delegation, offline Operator tools, Owner-only online verifier and <=3
Owner actions per turn. The implementation reuses PR196's provisional/final
separation and PR201's unchanged native controller/RAM pipeline, with a new
release marker/delegation and signed ticket schema. Separate mirrored create-only
journal, legacy writer fence, preserved originals, single active job, exact
terminal/download proof and strict local ZIP/raw/native/history verification
precede every continuation. Local SUCCESS/INVALID remain provisional; technical
error/unknown/partial/extra version STOP without refund or automatic repair.

Initial calls require an explicit reviewed conservative cap; subsequent sizing
uses only verified same-source MiniCPM timing, actual pending IDs, overhead,
export/storage/resource guards, finite caps, fresh Owner quota/Input observation
and expiry. No InternVL throughput, fixed200/174 or promised job count. Owner
alone uploads/runs/downloads each job; Antigravity prepares/accepts offline with
the original delegated private key. No per-job GitHub attestation/release/audit
cycle. Full provider checks of each new job, notebook, five Inputs, every capsule
member and both ZIP pairs happen at campaign end, with failed technical custody
and retired uncertainty preserved. One authentic Owner/reviewer final admission
enables official-report rows/history/lineage/budget; earlier official use BLOCKED.

Pre-Serial6 holds remain10526 calls/5 jobs/144000 physical GPU-seconds; derived
ceilings14163169/3766/108460800 are unchanged reservations, not billing or current
weekly quota. Serial6 starts ordinal0/history=[], no inherited predictions.
RAM floor16384MiB, admit/setup/reclaim/cpu/gpu/native, cgroup/OOM/RSS/process-group
snapshots and owned-only cache advice remain. No historical notebook, journal,
ticket, model/precision/parser/C1/cohort/GT/TEST/scientific decision is changed.

CPU acceptance at source/tools commit
`6d8ea362b93fca415480870cbde515a17d401b5e`: **91 distinct test IDs PASS** across
Windows pinned-SDK mocks and POSIX Linux, zero unresolved failures/errors and
no unexercised skips. Full3763 synthetic multi-job/tail/admission, unchanged
RAM/native/historical notebook bytes, signed limits, mirrored crash handling and
official-reader fences are covered. [Commands, OS, log SHA256 and file list](research/MINICPM_OFFLINE_ACCEPTANCE_20261117.md)
record overlap without double-counting. Runtime85-file SHA256
`e3620934ef1662886bb723ac47d13accdfda4bc5362d6e5359112b79390e41ee`;
11-tool manifest SHA256 `88c6939d03add8456e352ac676b3193eb418d33ccc661a46c587d5ad381ecbac`.
Delivery-only documentation leaves those source bytes unchanged.

**ACTIVATION BLOCKED:** original MiniCPM Operator UUID is still unconfirmed;
`a5fa95c9...` is the excluded InternVL Attempt4 session. Existing private key/host
custody, authentic offline route release/source approvals, signed initial cap/
expiry and fresh Owner quota/Input proof remain external gates. No new session,
key, permission or real SUCCESS is fabricated. CPU validation evidence is tracked
in the same PR; it cannot establish final-source Kaggle fit or completion.

## HISTORICAL — V5 CPU RAM failure / source repair — 17/11/2026

[Owner6937169950](https://github.com/tantdna2/SafeShift/pull/200#issuecomment-6937169950)
starts one new Codex branch/Draft PR from PR200 merge
`006105080fc9b240e6ffff31618d325adac41522`. [RAM repair runbook](MINICPM_V5_RAM_REPAIR.md)
and [evidence](research/MINICPM_V5_RAM_EVIDENCE_20261117.md) describe the new route.
Delivery: [Draft PR201](https://github.com/tantdna2/SafeShift/pull/201), branch
`fix/minicpm-v5-owned-ram-20261117`; runtime/test commit02ddbf4,84-file runtime
SHA256 `20c2440e2048830f9143ba5548c20b54637c277e6f9e9246f9602f699a6bc5b8`.

Actual official SDK read-only custody verifies V5 version1/kernel145520728,
COMPLETE with admit/setup returned, CPU HOST_OR_CGROUP_RAM, exhaustive supervisor-
only Output, signed ticket and ZIP/sidecar. No native attempt/result/load/call
claim: FAILED_PRE_NATIVE_NO_USABLE_RESULTS, never COLLECTED/refunded. Admit RAM
21102653440 bytes; exact failure RAM/stat/events/RSS were not recorded. Cache vs
anonymous-process cause is UNRESOLVED; Issue173's proven cache recovery is a
separate actual VM observation, not a reconstructed V5 cause.

Prepared source adds isolated post-setup advice of owned venv file pages, strict
ownership/alias/scan/deadline checks, unchanged16GiB RAM floor and RAM/disk evidence
across admit/setup/reclaim/cpu/gpu/native/processor/weights/every call. Process-group
survivors or missing cleanup evidence stop. Scientific native sources/configuration
remain unchanged. [CPU acceptance](research/MINICPM_V5_RAM_EVIDENCE_20261117.md):
177 distinct cases covered across Linux broad/follow-up/collection and Windows
SDK/focused logs, no unresolved errors. The original173-case Linux log records
one old-fixture error (missing new explicit RAM output directory); test-only
fix888dd15 and full23-case module rerun PASS, unchanged runtime SHA. All3763
synthetic controller/export/import/resume checks PASS; no real inference claim.

Actual source/byte identity comparison changes only implementation SHA; model,
configuration, prompt/parser/generation/preprocessing/checkpoint/runtime identity
fields match V5 exactly. Real read-only rehearsal rechecked all3763 authentic
original copies/SHA/PIL/RGB (3724 JPEG/39 PNG-at-JPG), no TEST body or image copy.
Current exact Input versions and both terminal technical predecessors were read
again. New blocked V6 candidate reproduced twice with heavy/provider imports and
network forbidden. No old notebook is changed.

Prepared V5 closure/source transition preserves V4-4 and V5 custody in the same
mirrored journal. Holds remain10526 calls/5 jobs/144000 physical GPU-seconds;
fresh serial6 would add its full reservation without refund/reset or predictions.
No production closure/rebind/signature/publication/Owner Run occurred. Quota last
read27490/108000 used,0 reserved; refresh for any later ticket. Resumed historical
CLI session confirmed it holds InternVL Attempt4, not MiniCPM V5. Actual MiniCPM
Operator conversation ID remains missing; no new Operator/session or operation
is substituted. Codex authenticated the provider evidence read-only independently.

**DRAFT SOURCE REVIEW REQUIRED / NEW OWNER RUN BLOCKED.** Direct ChatGPT review,
independent audit, separately authorized merge/verified postmerge and authentic
new source release/ticket precede the SAME old Operator's <=3-step Owner handoff.
No Codex submit/live observer, standalone GPU smoke or TEST. CPU tests cannot
guarantee real model fit or whole-cohort completion.

## HISTORICAL — V4-4 real Input and source repair — 17/11/2026

[Owner6922725439](https://github.com/tantdna2/SafeShift/pull/199#issuecomment-6922725439)
starts one new Codex task/branch/Draft PR from PR199 merge
`92e7af41b3102cac16609908c88688f4049b4cc1` (verified GitHub main). The previous
postmerge review missed real Input rehearsal; synthetic acceptance did not prove
the new original-Master path. [Reference comparison](research/MINICPM_V44_REFERENCE_COMPARISON_20261117.md)
opens actual downloaded successful Kaggle version1 notebook payloads, not just
their reports. The old160-image pilot first image differs from Full-TRAIN ordinal0.

Current delivery: [Draft PR200](https://github.com/tantdna2/SafeShift/pull/200),
branch `fix/minicpm-v44-real-input-recovery`. Private review handoff and unsigned
PR200 release proposal are prepared under `data/processed/minicpm-v44-repair/`;
they cannot activate a notebook. The authentic old release is rejected against
this new source at `MINICPM_REVIEWED_NATIVE_SOURCE` before private Input access.

[CPU acceptance](research/MINICPM_V44_ACCEPTANCE_20261117.md) at runtime/test
commit `debec82c3a80ab8d08d135cbdd4393919bbd317b`: Linux98 tests/91 PASS/7 SDK
SKIP; Windows97 completed distinct cases/96 PASS/1 Linux-only SKIP across two
hash-bound logs,0 errors/failures. Full3763 synthetic controller/export/import
PASS is from Linux; its duplicate Windows run was interrupted and is explicitly
not counted as PASS. All98 cases are covered between platforms. Runtime81-file
SHA256 `3054352804cebd536b048389e01849344aacc6f5a6f2a76eb830500df9da185c`;
committed V5 notebook builder reproduction passes. These are CPU checks, distinct
from the real-data admission evidence below and from GPU qualification.

Read-only current provider evidence confirms nested Master, exact original TRAIN
tree and all3763 paths/sizes, flat Python/capsule and19-file checkpoint layout.
Downloaded Master SHA is frozen; repaired admission, all3763 SHA checks and native
PIL/RGB CPU decode pass on authentic original copies.73 images were independently
downloaded from current Kaggle version1; the other3690 bytes come from originals
and match frozen SHA/current listing. The attempted full remote download stopped
on transport errors; this is not3763 new remote-byte verifications. All partials
remain. No synthetic data replaces real checks. Decode found3724 JPEG and39 PNG
at original `.jpg` locators; preflight now follows the proven native still-image
PIL/RGB loader, preserving bytes/configuration. Python payload/decoded archive,
checkpoint marker/index and old capsule ticket were independently checked.
Current full weights are not rehashed/loaded; final-source GPU/model-fit NOT_RUN.

Authenticated V4-4: provider COMPLETE, kernel145432984, supervisor BLOCKED/admit,
exact launch/admit claims, reaped child, exhaustive145-file inventory and only
supervisor ZIP pair. It is FAILED_PRE_NATIVE_NO_USABLE_RESULTS, native calls0,
not COLLECTED. This differs from the three older provider-uncertain retired jobs.
All real journals/mirrors/tickets/registrations remain unchanged in this task.

[Source-repair contract/handoff](MINICPM_V44_REPAIR.md) implements one authenticated
source transition in the same mirrored journal, preserving old holds and adding
no predictions. Serial5 starts from6763 call reservations/4 jobs/115200 physical
GPU-seconds, all3763 NOT_ATTEMPTED at ordinal0, same finite project caps and fresh
actual quota gate. The exact previous release/ticket/source, authentic new
directive, closure receipt, journal head, new implementation PR/source and fresh
review/audit/merge/postmerge approvals are bound. Supervisor-only closure is never
false COLLECTED/refund; duplicate/unknown/native/partial custody blocks.

**DRAFT SOURCE REVIEW REQUIRED / OWNER RUN BLOCKED.** Genuine production closure,
new final-source release/signature/publication and Owner Run have not occurred.
Code/CPU validation and real read-only evidence are distinct from independent
audit, merge and GPU/scientific qualification. ChatGPT reviews the new Draft HEAD;
after remaining gates the SAME historical Antigravity Operator session publishes
the valid current notebook/private capsule and <=3 Owner steps. Codex does not
submit or monitor live. FP16 weights/FP32 resampler/C1/HNLO N/A/TEST remain fixed.

## HISTORICAL — PR199 Owner UI restart from ordinal0 — 16/11/2026

[Owner decision6918902424](https://github.com/tantdna2/SafeShift/pull/199#issuecomment-6918902424)
supersedes automatic Codex submit, remote-terminal recovery of deleted/unavailable
old jobs, and the separate recurring72000 project-cap amendment loop. Continue
same session/branch/Draft PR199; BASE remains merged507e981. Earlier review
[6916816471](https://github.com/tantdna2/SafeShift/pull/199#issuecomment-6916816471)
requested F1/F2; the unused self-submit/live-observer path is removed. Terminal
collection stays strict and checks exact remote `NvidiaTeslaT4` and both ZIP pairs.

The three named old attempts are RETIRED_NO_USABLE_RESULTS by Owner decision.
All original tickets, source locks, journals/mirrors, logs and sealed local ZIPs
remain unchanged. Historical reservation is still3000 calls/3 jobs/86400 physical
GPU-seconds. `historical_status=PROVIDER_UNAVAILABLE_NOT_VERIFIED_DELETED`; zero
native calls are Owner/local-log reported, not independently authenticated current
provider custody. Their PUBLISHED mismatch remains explicit. No old SUCCESS,
INVALID, errors or predicted labels enter the new execution series.

V4 Owner-UI-only release uses new `mcpm4-restart-v1` execution /
`fresh171-minicpm4-owner-restart-v1` series, same original3763 IDs/JPG hashes and
scientific configuration, first ordinal0. One create-only restart binding appends
to the SAME V3 Operator journal, keeps historical serials/counters and uses global
serial4 for the first new job. Only verified new-series results feed continuation.

The reviewed budget policy is derived from at most3763 new serial jobs, each
with at most3763 pending-ID reservations /14400 seconds /2 physical T4s /1 load.
Inclusive immutable historic holds, ceilings are14163169 reserved call slots,
3766 jobs and108460800 reserved physical GPU-seconds. This is a finite worst-case
scheduler envelope, **not** the native-call count, a throughput guarantee, weekly
Kaggle quota or numbers the Owner explicitly typed. Actual new image calls remain
<=3763 via pending-only history. No refund/reset. Every job separately requires
fresh actual account quota, no active accelerator reservation and no duplicate
current/new-series job. Use the legitimate account; quota exhaustion waits for
reset or separately authorized compute, never account switching.

[V4 runbook](MINICPM_RUN1_RECOVERY.md) covers local retirement/hash custody,
authentic exact-source release, inherited original rights plus Owner-derived
budget, five nested pinned Inputs, current signed ticket, publication proof and
downloadable notebook/handoff with Asia/Ho_Chi_Minh expiry. No production ticket,
publication, Owner Run, GPU/inference, audit or merge has occurred in this coding
task. Source review/re-review, independent audit, authorized merge/postmerge and
genuine final-source release remain required; old72000 is historical, not a new
request for Owner to repeat budget consent. Live native results remain NOT_RUN.

[V4 CPU acceptance](research/MINICPM_OWNER_UI_RESTART_20261116.md): Windows85 run /
84 PASS /1 Linux-only skip; Linux18/18 PASS; exact80-file notebook reproduction,
ordinal0/3763/empty-history metadata and preservation PASS at code ffda8b6.
Runtime SHA256 `4b4f6bcccaaaa1793da3240bf9f4640e7a0796c9d1b615db0a627d4965a356c9`.
The real SDK50-character dataset-name limit is now enforced; current execution
ID is `mcpm4-restart-v1`. [Append-only decision](research/DECISIONS.md#dec-20261116-owner-minicpm-train3763-ui-restart)
records Owner result retirement, derived finite policy and UI workflow.

## HISTORICAL — PR199 initial one-Codex-launch proposal — 16/11/2026

Verified GitHub PR198 merge/main: `507e9817b91054fa7af324c6a915c35d56b5acf1`.
[Owner directive6914854993](https://github.com/tantdna2/SafeShift/pull/198#issuecomment-6914854993)
authorizes a new coding session/one Draft PR, then one Codex Kaggle submission
after direct review, independent Antigravity audit, separately authorized merge,
verified postmerge and authentic final-source release. This is one ongoing task;
the older Draft/CPU-only headings below are historical snapshots.

Local evidence: Run1 supervisor failed `UNIQUE_ORIGINAL_MOUNT_REQUIRED` at admit;
the original direct binding mismatched nested Kaggle datasets. V2 job log failed
`MINICPM_STALE_PROVIDER_BEFORE_LAUNCH` before a launch claim. Three original
journal/mirror pairs match: original and V2 each RESERVED/PUBLISH_INTENT/PUBLISHED;
V3 remains RESERVED. Each holds1000 calls/1 job/28800 physical GPU-seconds.
Combined reservation is3000 calls/3 jobs/**86400 GPU-s**, above the existing72000
project ceiling. These are conservative reservations, **not measured billing**.
No reservation is refunded, released or rewritten by this task.

Read-only official pinned SDK observations: account quota used26745/reserved0/
total108000 GPU-seconds; complete paginated owned inventory189 notebooks. None
of the three production slugs is present, and direct version/status reads return
`kernels.get` denied. This conflicts with retained local Run1/V2 logs. Published
job absence is ambiguous, never EXPIRED_UNPUBLISHED or proof of zero native calls.
No current terminal custody or unused-grant assertion is made from these facts.

[Recovery V3 contract and operations](MINICPM_RUN1_RECOVERY.md) implement exact
five nested mounts, authentic final-source release/approval graph, historical
grant/ticket/journal binding, truthful FAILED_PRE_NATIVE receipts, no-refund
cross-campaign accounting and one durable SDK push intent without automatic retry.
The same native backend/model/config/parser is used. Positive returned preflight
receipts and durable actual model.generate-start observations are forwarded live
from the supervised child. Only exact source/ticket/TRAIN ID/SHA plus provider
RUNNING qualify for native-start handoff; terminal success is not required.
Antigravity can collect both sealed ZIP pairs in the same journal and continue
signed NOT_ATTEMPTED-only Owner UI jobs; Codex has no second launch capability.

**EXECUTION BLOCKED / NATIVE NOT VERIFIED.** Required: resolve missing historical
provider jobs/capsule versions with authentic account evidence, retain full old
reservations, obtain an explicit project cap amendment if needed (the old72000
cannot contain86400 already reserved), then new-source review/audit/merge/
postmerge/release and fresh five Input/quota/ticket checks. Old UI-only grants
cannot authorize this changed source or Codex API submission. No upload, submit,
GPU, inference, TEST, production journal mutation, audit approval or merge has
been performed. DONE remains first real native call + running job + handoff.

CPU acceptance and exact source/log hashes are recorded in the recovery runbook
and its linked receipt; synthetic tests do not establish live model-fit or PASS.
Final runtime80-file SHA256 is
`dfc3a043e7b65f68726b9dfc7e0368c9a4f38f2ef4d5667f92bbd62ffd23df0d`.
Focused regression67/67 PASS; recovery16 run/15 PASS on each Windows/Linux with
complementary platform/SDK skips. [Acceptance](research/MINICPM_RUN1_RECOVERY_20261116.md)
records exact code commit b788f3f, notebook reproduction and test limitations.

## HISTORICAL — PR198 expanded MiniCPM execution release V2 — 16/11/2026

[Owner/ChatGPT directive6907347740](https://github.com/tantdna2/SafeShift/pull/198#issuecomment-6907347740)
supersedes the fragmented dossier-only scope. Continue the same session/branch/
Draft PR198; no new PR. Review6907210268 only accepted the old bounded CPU
dossier, not this expanded implementation. The [correction6907239054](https://github.com/tantdna2/SafeShift/pull/198#issuecomment-6907239054)
withdraws every fixed200/19-job assumption. BASE remains merged PR195
`6744c319152743f399c79f6c8b16acb527d5acb4`.

V2 now implements a conditional executable route over PR195: authentic live
GitHub exact-source release; reviewed Owner-delegated signing key; signed finite
serial tickets; mirrored create-only operator reservations before publication;
fresh provider/Input/version/Private/quota checks; fixed VM launch/stage/load/call
claims; integrated preflight and bounded adaptive call/export timing; original
raw/C1/FP32/ZIP/history verification; terminal collection and pending-only resume.
There is no unconditional authorize removal and no kernel-push/submit endpoint.
Default, missing, forged, stale or ambiguous evidence stays closed. Existing
historical notebooks/source locks/results and PR196/197 science remain preserved.

Output retention verifies sealed archive/tree bytes before moving unpacked raw
and restored ancestry into scratch. ZIP pairs/sidecars stay in Output; small
claims/control remain bounded under the existing collector's inventory cap.
Clock starts before bootstrap/authority/history overhead. Adaptive pre-call disk
or time stops preserve true NOT_ATTEMPTED; technical/nonfinite/unknown errors
stay separate. Final export reserve failure never produces a false completion.

[Release/operations V2](MINICPM_FULLTRAIN_RELEASE.md) and [three Owner steps](MINICPM_FULLTRAIN_OWNER_UI.md)
describe the implementation, no-refund budget, unknown-vs-measured MiniCPM sizing,
offline package recovery and upload ambiguity. Native adapter, strict C1,
FP32 resampler/FP16 weights, HNLO N/A and3763 original TRAIN IDs remain unchanged;
new runtime source identity is versioned explicitly, never passed off as PR195.

[Expanded CPU acceptance](research/MINICPM_FULLTRAIN_EXECUTION_20261116.md) and
[exact receipts/logs](research/evidence/minicpm_execution_20261116/index.json):
final full Linux core149/149 PASS; pinned SDK135 PASS/1 Windows symlink SKIP
(same case1/1 PASS on Linux); child CLI2/2 PASS; separate Linux supervision5/5
PASS at identical runtime bytes. Full3763 synthetic controller/raw/C1/claims/ZIP/
empty-workspace import passes and completed history schedules zero repeats.
No FAIL/ERROR in final accepted runs; fixed Windows native-import and Linux
statvfs fixture failures and interrupted development logs are retained separately, never pooled as acceptance.
Runtime source SHA256 `7c76a2c331aef2383e9d8f2fe236f0c4302cabb587a759925b5d3dadae206b5c`
(79 files). Exact-ref V2 notebook byte/syntax reproduction passes; historical
notebook/config/native/science bytes remain unchanged from BASE. Per-receipt
commits/file hashes distinguish runtime HEADd710a0f and subsequent test-only commits;
delivery after acceptance changes only docs/evidence. This is no live Kaggle,
weights/model-fit/inference/export, audit, merge or scientific PASS.

**ACTIVATION / OWNER RUN BLOCKED:** after expanded direct review, independent
Antigravity audit, separately authorized merge and verified postmerge, the one
external handoff is an authentic V2 release record binding final source/projection/
O2–O6/caps/window/resource policy/public key/host and approval locators. Current
provider facts are then acquired by the authorized operator, not guessed or
requested as throughput numbers from Owner. No release/rights/caps are fabricated.
Final-source live environment/weights/inference/export remain NOT_RUN. Codex
performs only code/synthetic CPU tests, no provider/Kaggle/GPU/model/TEST,
production writes, activation, audit or merge. Stop at this same Draft for fresh
ChatGPT review of the expanded diff; the older sections below are snapshots.

## HISTORICAL — PR198 initial dossier preparation — 16/11/2026

PR195 is MERGED at verified BASE `6744c319152743f399c79f6c8b16acb527d5acb4`;
Owner reports ChatGPT postmerge PASS. One new isolated branch
`feat/minicpm-fulltrain-release` prepares a single Draft PR. Earlier PR195 Draft
headings below are preserved historical snapshots, not the current merge status.

[Release dossier and missing evidence](MINICPM_FULLTRAIN_RELEASE.md) and
[short Owner flow](MINICPM_FULLTRAIN_OWNER_UI.md) reuse PR195's complete capsule,
original Inputs/checkpoint/Python, supervised native FP32/C1/raw/two-ZIP/history
pipeline. New external CPU companion re-creates exact notebook bytes, binds all
source/tool/Input/policy/package hashes, validates proposed authenticated Owner
records without granting execution, replays every prior attempt/supervisor ZIP
and conservatively sums calls/jobs/physical GPU-seconds without refunds. A forged
PASS planning receipt cannot conceal a failed native attempt. No new model loop,
runtime/lock/notebook edits, data uploads, campaign mutation or grant transfer.

**EXECUTION BLOCKED.** Authentic MiniCPM campaign rights/O2–O6/caps/window,
current provider/Input/version/quota/no-outstanding-VM and reviewed source
activation remain missing. Offline export replay never authenticates its origin;
the tool always reports BLOCKED and cannot remove `contract.authorize`.
Final-source environment/ABI/VRAM/load/inference/export remain NOT_RUN. Future
authorized jobs integrate the mandatory preflight before native consumption;
no additional default smoke rounds or promise that one job fits all3763 IDs.
Strict C1, FP32 resampler/FP16 weights, HNLO N/A, original3763 and TEST closure stay.

[CPU acceptance](research/MINICPM_FULLTRAIN_RELEASE_20261116.md) records actual
checks and limits: final134 run,129 PASS,5 existing Linux-only SKIP,0 FAIL/ERROR;
new release16/16 PASS. All76 runtime files and the MiniCPM notebook match BASE
byte-for-byte. No full-discovery or fresh Linux/native live PASS is claimed.
No Kaggle/provider API/GPU/real inference/TEST/production write,
audit, approval, merge or activation in this task. Stop at the new Draft PR for
ChatGPT direct GitHub review and its independent-audit/merge/release decisions.

## PR195 F1/F2 review follow-up — 16/11/2026, same branch and Draft PR

[Review6896803837](https://github.com/tantdna2/SafeShift/pull/195#issuecomment-6896803837)
is addressed on `fix/qwen-minicpm-fulltrain-20261112`. Normal merge
`9d417864112a0e4a958703ea3fc42b8d3b689601` has parents reviewed HEAD8b9570f
and main `89088dbc57d629933ab1462171019cd0125c2869`. ARCHITECTURE/PROJECT_STATE
conflicts retain both PR195 and PR196/197. Main's Qwen3 Composite V1 decision,
amendment, code and evidence remain unchanged; prior snapshots below do not
override its approved scope. No new branch, rebase, force push or PR merge.

F2 uses the original builder/source inventory from each notebook's exact Git
runtime in a bounded isolated CPU snapshot. Complete notebook/payload membership,
bytes, source digest/ref, syntax and empty outputs are verified; bad/extra/missing/
duplicate sources and wrong commits fail. The default current-source builder
remains strict. All historical notebook bytes, locked source, capsule/raw/history
and execution fences are unchanged. No notebook/hash/source-lock regeneration.

Fresh complete per-suite runs at code HEAD
`1e24192eff5f8ba96f36ab33f733e2d47729a80f`: Fresh notebooks5/5, Full-TRAIN PREP3/3,
MiniCPM notebooks9/9, Full-TRAIN24/24, fresh controller23/23, fresh revision23 PASS
and5 Linux-only skips, original Inputs8/8, Owner UI11/11, SDK transport3/3,
manual collector107/107, Python Input21 PASS/1 Windows symlink skip, Qwen Composite
23/23, continuation40/40 and official results11/11. Corresponding Linux process
and symlink cases6/6 PASS. No final FAIL/ERROR, network attempt, GPU/Kaggle/real
inference/TEST or production mutation. These are individual suite runs, not the
older269-case pooled coverage statement or a GitHub Actions/full-discovery PASS.

[Follow-up and reproduction](research/PR195_F12_REVIEW_20261116.md) and
[per-suite receipts](research/evidence/pr195_f12_20261116/suites.json) retain exact
tested commit/file/source/log hashes, skips and the original15/11 FAIL/PASS evidence.
Runtime SHA remains `1ae53f138508c35e2863367f052d3268c862b944294be810e23600d675948335`;
MiniCPM notebook SHA remains
`de604979761211127728229240af7c91fe104f263c71e9f6dc66f8911ba96922`.
Delivery changes only docs/evidence after testing. Source release/activation,
rights/caps/live verification remain BLOCKED/NOT_RUN. Stop at the same Draft for
ChatGPT re-review; independent Antigravity audit and authorized PR merge are pending.


## CURRENT - Qwen3 Full-TRAIN Composite V1 - 15/11/2026

BASE 044b53059e7a9615d54f07a4ce8a44308b47e56a; one new branch
feat/qwen3-full-train-composite-v1 and one Draft PR.
[Owner decision6889519264](https://github.com/tantdna2/SafeShift/issues/171#issuecomment-6889519264)
approves use of QWEN3_FULL_TRAIN_COMPOSITE_V1 for project TRAIN derived label
analyses, narrowly superseding prior no-pooling directions for this product.

Implemented CPU reader/CLI, full per-record provenance, original/recovery ledgers,
sealed JSON/CSV, metrics and downstream verified consumer are documented in
[the composite contract](research/QWEN3_FULL_TRAIN_COMPOSITE_V1.md). Actual local
artifacts were found and verified: 3763 unique original TRAIN IDs,3539 V4 SUCCESS
plus 224 Recovery SUCCESS, exact original GT/domain/image hashes and rehashed
3763 local TRAIN image files. Original V4 status remains 3539/1/223. No GT-based
selection or discarded errors. 44 exact-content pairs are retained (3719 SHA256).

Actual recomputation: Accuracy 2932/3763; Macro-F1 0.45315720192557896; four-level
Balanced Accuracy 0.6448991518858818; Hazard Recall 711/749; False-Safe 38/749;
False-Alarm 443/3014; severe Level01 misses 14/490. Composite HNLO AUROC=N/A pending
independent scale/token/decision compatibility evidence; saved-score V4-success
0.9527927338600111 and Recovery 0.9545189504373177 are separately reproduced.
Label analyses are authorized and verified independently of that HNLO limit.

Private artifacts remain under data/processed/qwen3-composite-v1/. The
[acceptance receipt](research/evidence/qwen3_composite_20261115/acceptance.json)
records final output seal, tests, environment, commands and limits. The protocol
gets an appended amendment; old frozen config, grants, ledgers and historical
certificates remain unchanged. TRAIN exposure/source identity/duplicate-content/
Level03/cross-model limits remain explicit. No GPU, Kaggle, inference, TEST or
production mutation. Direct ChatGPT review, mandatory independent Antigravity
audit and separately authorized merge remain PENDING; stop at the single Draft PR.

Final artifacts: `data/processed/qwen3-composite-v1/release-v1/`; manifest SHA256
`7e7793073eb639a2d0bd22e84c11cd773be7fdb86e7e1f5f59e3baf0dd0c98de`.
Source `67278dbae0a42774c74d0af16b97550220312e4e`; both sealed-reader validations
PASS, second-build core JSON/CSV byte-identical, numerical oracle 980 checks PASS,
71 relevant CPU tests PASS. Inherited notebook source/runtime failures were
reproduced on untouched BASE (2 failed/6 errored subtests). Full discovery was
interrupted during unrelated long-running synthetic batch tests; no full PASS.

The following CURRENT headings are preserved historical snapshots of earlier
work and do not override this scoped Owner composite decision.

## CURRENT — PR196 R1 official downstream reader — 12/11/2026

[ChatGPT direct review6817877168](https://github.com/tantdna2/SafeShift/pull/196#issuecomment-6817877168)
requested changes at HEAD1247511 because legacy consumption paths could not see
the complete deferred campaign. Same branch/session/Draft PR196 now adds
`train3763_results.py` and `train3763_continuation ... official-report`. It
revalidates the actual final event, authentic account records/release, immutable
ZIP/raw/history/capsule custody and exact resource proofs before returning the
versioned authoritative handoff for all3763 observations and every Attempt.

The reader independently adds actual original INTENT and deferred reservations.
The full synthetic fixture proves28 jobs/3768 calls/316800 physical GPU-seconds
reserved (17 new jobs), retains INVALID and all abort/FAIL histories, and leaves
legacy summary/budget at their original323 results/528 calls/11 jobs/72000 GPU-s.
Those are test values and a historical baseline, **not a claim that the real
campaign has finished**. Before a valid final release, official output is BLOCKED.
Operational `status` marks event presence unverified and directs consumers to
`official-report`; it cannot promote provisional results by event kind alone.

No legacy ledger/runtime/notebook/science changes or invented COLLECTED/MEASURED.
Legacy readers are historical-only; old writers remain excluded from the new
route. The official-results schema is the supported research observation handoff;
direct legacy analysis adapters remain BLOCKED until separately reviewed for the
same schema/protocol. No GT joins, metric calculations, scientific qualification
or new permissions. Missing telemetry remains explicit; reservations are not
measured provider billing. See [consumer contract](TRAIN3763_DEFERRED_RECONCILIATION.md).

Current direct Owner task explicitly authorizes Codex's GitHub review read and
push/update of PR196. Antigravity operations remain offline and Owner-assisted;
no Kaggle API, job, GPU/inference, TEST or production mutation in this revision.
Authenticated GitHub account authorship is not proof of who clicked `gh` or Run.
Fresh ChatGPT review, independent Antigravity audit, authorized merge/postmerge
verification and exact changed-tool release are still required. **NOT READY.**

[R1 acceptance](research/TRAIN3763_DEFERRED_REVIEW_R1_20261112.md): official
reader/provider11/11, continuation40/40 and inherited158/158 PASS with zero skips;
targeted budget/full-handoff2/2 PASS after final output hardening. Code-only
synthetic/mocked evidence, not a live campaign result or independent audit.

## INITIAL DRAFT SNAPSHOT — deferred offline continuation — 12/11/2026

Owner [6816197123](https://github.com/tantdna2/SafeShift/issues/180#issuecomment-6816197123)
directs one Draft PR from `341ab626ff2af7ef79ced0d9c3119794eea4a820`, branch
`feat/train3763-offline-continuation`. [New runbook](TRAIN3763_DEFERRED_RECONCILIATION.md)
defines a separate versioned mirrored custody/planning journal, provisional local
completion, unchanged notebook/capsule export and one final authenticated aggregate
verification/admission workflow. No per-shard Owner GitHub attestation, Tool Release,
production COLLECTED or MEASURED cycle on the released new route.

Read-only local inspection confirms **35 journals**, INTENT35 open, no36/37.
Attempt11 ZIP SHA `a06f6714e4755a084af66312d06cf06fe7ea04456e807c71daaa875b07969ea0`:
8264 members /200 calls /200 SUCCESS ordinal323..522; full CPU bundle/native custody/
sealed lineage PASS, quick Input/checkpoint/Python/handoff checks PASS. Provider was
**not queried** and no COLLECTED was appended. Ledger still formally incorporates
323 images; remaining3240 is conditional on validated transition/baseline11.
[Inspection receipt](research/evidence/train3763_deferred_20261112/baseline-inspection.json).

Reservations remain528 calls /11 jobs /72000 physical GPU-s. Effective O5 cap430000
leaves3972 calls /89 jobs /358000 GPU-s. Unchanged source MEASURED34 permits200 calls
per7200s job. Conditional17-job remainder (16×200 +40) fits caps at316800 cumulative
reserved GPU-s,3768 calls,28 jobs. Weekly quota/Input availability and time window
remain Owner UI gates; this is not a population latency or completion guarantee.

Migration appends a truthful admission after exact35 and keeps INTENT35 immutable
and open as a fence against legacy staging. Future reservations and locally
verified outputs remain in the distinct mirrored journal. Final aggregate event
contains every original intent/attempt/proof in chronological order; it does not
invent legacy SUBMITTED/COLLECTED/MEASURED events. Legacy status tools intentionally
remain fenced and do not summarize the new route. Missing/partial/conflicting ZIP,
job, source, history, authority, caps or mirror means STOP/read-only reconciliation.

Antigravity performs offline work only. Owner personally performs all external
operations, including the explicit online exporter/verifier; offline commands
have no SDK/network fallback. Authenticated Owner export trust is documented;
reviewers verify originals independently. No production mutation, activation,
GPU/Kaggle API/submit/inference/TEST or scientific decision occurs in this task.
Original operator checkout, frozen runtime/notebooks/science and historical bytes
remain unchanged. Direct ChatGPT review, independent Antigravity audit, separately
authorized merge, postmerge verification and exact new route release are still
required. **NOT READY / NOT ACTIVATED.**

[CPU acceptance](research/TRAIN3763_DEFERRED_ACCEPTANCE_20261112.md): new route40/40
PASS; inherited158 run (156 PASS, two SDK opt-in skips covered by separate2/2
PASS); targeted hardening10/10 and custody6/6 PASS. Combined author CPU evidence,
no unresolved failure, not independent audit or live service verification.

## MiniCPM Full-TRAIN Owner UI continuation — 15/11/2026, same Draft PR #195

Continues branch `fix/qwen-minicpm-fulltrain-20261112` from PR195 HEAD18351f8;
no new PR, no modification of the root Qwen checkout or InternVL Operator.
[Vietnamese Owner UI handoff and exact Inputs](MINICPM_FULLTRAIN_OWNER_UI.md)
uses the existing fresh171 native controller/FP32/C1/raw/history/export pipeline.
Added source-bound private capsule packaging, explicit complete ancestor restore,
shared offline CPython Input selection without GitHub Python fallback, read-only
provider/two-pair ZIP verification, and bounded resume preparation for pending IDs.
Shared InternVL collector defaults retain their one-pair checks; MiniCPM explicitly
selects two nested pairs without relaxing pagination/URL/hash/replay guards.

Retained local InternVL23 request binds TRAIN/master Dataset versions1; retained
MiniCPM preparation metadata binds Private checkpoint Output version1. These are
historical local evidence, not fresh provider observations or execution authority.
No Dataset/checkpoint reupload or download was made. Capsule publication and
actual source/science/caps/rights/provider/live release remain separate gates.
`contract.authorize` remains closed before Input/provider/raw I/O; package status
is CANDIDATE_RELEASE_BLOCKED, final-source live checks NOT_RUN. O2–O6 where missing
remain pending. Current task performs zero Kaggle/API/GPU/model/TEST operations,
no production-ledger writes, approval, audit or merge. Stop at this same Draft
for ChatGPT direct review and mandatory independent Antigravity audit.

CPU validation and final artifact hashes for this continuation are recorded in
[the continuation receipt](research/evidence/minicpm_owner_ui_20261115/README.md).
269 distinct CPU cases have a PASS across the recorded runs. The first operator
run's two historical snapshot assertion failures remain visible; both corrected
at their exact original BASE without changing frozen digest constants, with
additional native/configuration/source-delta checks. All six Windows-only skips
have matching Linux PASS evidence. Final native CPU19/19 and notebook9/9 PASS.

## Qwen3 / MiniCPM full-TRAIN technical candidate — 12/11/2026

New isolated branch from GitHub-verified main
`341ab626ff2af7ef79ced0d9c3119794eea4a820`; one Draft PR, no merge or submit.
[Review, Inputs and runbook](QWEN_MINICPM_FULLTRAIN_REVIEW.md) records the supplied
untracked Antigravity notebook's simulated FP32/parser/history/completion defects
and its replacement with the reviewed shared native adapter/controller. The new
MiniCPM notebook is **BLOCKED_NOT_LIVE_VERIFIED**, label-only/HNLO N/A. Explicit
original-mount admission avoids image copying/reupload and preserves frozen
3,763 TRAIN IDs/order/SHA. Dataset versions/projection/release/caps still need
authenticated admission; no defaults or Owner-science approvals are fabricated.

Qwen V4 ORIGINAL remains `3539 SUCCESS + 1 TECHNICAL_ERROR + 223 NOT_ATTEMPTED`;
Recovery224 remains separate `224 SUCCESS`. No fresh-Qwen completion evidence was
found in the reviewed tracked dossier. MiniCPM Candidate160 `155 SUCCESS + 5 INVALID`
and Issue173 v3's single native SUCCESS remain historical, never fresh predictions.
O2–O6 where missing, final-source live verification, ChatGPT review, independent
Antigravity audit and separately authorized merge/activation remain pending.
No `operator-asus-win` session or production ledger was touched. CPU receipt and
exact file hashes are linked from the review; CPU is not model READY or science PASS.
Final focused acceptance: Windows core101 PASS/5 Linux-only SKIP, pinned native
CPU19/19 PASS, Linux supervisor5/5 PASS; zero FAIL/ERROR. The five skips are covered
on Linux. [Receipts/logs/source and notebook hashes](research/evidence/qwen_minicpm_20261112/summary.json).

## HISTORICAL — Attempt9 output pagination correction, same integrated task — 11/11/2026

[Directive6792693343](https://github.com/tantdna2/SafeShift/issues/180#issuecomment-6792693343)
continues the same Attempt9 collection/measurement → Attempt10 Owner-run task.
PR193 is MERGED; exact BASE is `630fa486af8a418c644859b0c7280b56489be8ab`.
One focused branch `fix/attempt9-output-pagination`, one Draft PR, then STOP for
ChatGPT's direct GitHub review. Changes are limited to the external collector,
its existing synthetic tests, this state file and the existing runbook.

The collector now exhausts official `ApiListKernelSessionOutputRequest` pages
with fixed `page_size=256` and returned `next_page_token` → `page_token`.
Caps are 64 pages / 16,384 metadata entries, not a hardcoded 34-page limit.
It checks every page's names, unique names across pages, nonempty page, bounded
tokens without repeats/cycles, and bounded consistent provider log before any
output GET. Only exactly the expected ZIP and sidecar may be selected; extra
ZIPs/sidecars on late pages block. Both selected HTTPS URLs pass the existing
allowlist before either download. SDK optional token/log storage is type-checked
because its public getters can hide counterfeit falsy values. Later empty logs
or identical repeated logs are allowed; a changed nonempty log blocks.
Download/time/space/hash/sidecar/source/authority/Input/raw/native/trace/ordinal,
lock/mirror/replay/create-only and check-only gates remain unchanged.

**Evidence limits:** Operator reports 34 pages / 8,470 files for Attempt9, with
the ZIP pair on page1 and 8,468 unpacked files. This code task does not retrieve
the real provider inventory or independently verify those production facts.
No notebook/runtime/model/science/data/labels/metric changes, GPU, Kaggle submit,
production ledger append or measurement. Original Operator checkout and released
reviewed-tools files remain untouched at their existing identities.

Final focused CPU suite: **107/107 PASS**, zero failures/errors/skips,
475.141s, process-wide **zero socket construction attempts during tests**.
Existing CPython3.11.9 / Windows, kaggle2.2.5, kagglesdk0.1.38,
requests2.34.2, urllib3 2.8.0; no dependency changes. Real SDK serialization/
HTTP-adapter fixtures verify 34 pages/8,470 metadata entries and exactly two
anonymous GETs, targets on page34, late extra/conflicting ZIPs/sidecars, exact
64-page/16,384-entry boundary and rejection before page65, token/type/cycle/name/
log/URL/page/timeout/partial failures, unchanged V1, V2 PREPARED/BLOCKED check-only
and no append/overwrite on failure. Existing source/native200-ordinal/sidecar/
authority/provider/mirror/replay regressions all pass. This is author CPU
validation, not independent audit or real provider verification.

Final companion SHA256
`2fcc4a5bef27d7f5fce183511d21bc660b79912f47901fac26b6b7a1b4371d60`;
test file SHA256
`c59b47793de6bcf351b86228424682f17c9876567b0868fc5104330d2d5ddde7`.
Both files were unchanged throughout the final run. All 92 runtime manifest files
and 37 notebooks match BASE byte-for-byte; original Operator remains tracked-clean
at `4407dc9`, and deployed PR193 script remains byte-identical to its released hash.
Original-checkout direct-file CLI help/import and `git diff --check` PASS.
Reproduce from the tools checkout with the existing pinned SDK interpreter:
`python -B -m unittest discover -s tests -p test_train3763_manual.py -v`.
Private full log/receipt, development-check summary and scope proof are ignored
under `data/processed/attempt9-pagination-validation/`. The historical broader
13-suite qualification below was not rerun for this external collector-only fix;
no new full-repository, GPU, TEST or live-provider PASS is claimed.

**Same-task gates remain PENDING:** direct ChatGPT review; new independent
Antigravity audit session distinct from `operator-asus-win`; specifically
authorized normal merge in that audit session; ChatGPT postmerge verification
and a new exact V2 reviewer release tied to the authentic unchanged Owner V2
record6790846059. PR193 release6792239710 is historical and cannot authorize the
modified script. Then original `operator-asus-win` performs a fresh genuine V2
check-only; actual READ_ONLY_VERIFIED/no ledger change precedes ChatGPT's separate
exact production-admission authorization. Only then one COLLECTED plus unchanged
Ledger.measure, immediately followed by genuine Attempt10 notebook/capsule/five
Inputs for the maximal safe contiguous batch starting at203 (aim203..402 only
if actual measured limits permit). Owner alone presses Save & Run All once.
The integrated task is not DONE at Draft/merge. See the
[current runbook](TRAIN3763_MANUAL_RECONCILIATION.md).

## Historical PR193 — Attempt9 PREPARED admission → Attempt10 Owner-run handoff — 11/11/2026

[Single-task directive6791205044](https://github.com/tantdna2/SafeShift/issues/180#issuecomment-6791205044),
BASE `01130527c341fef9f01dbe383032da0b624593a5` (PR192 MERGED), branch
`fix/attempt9-prepared-handoff`. One integrated task and one new Draft PR only.
Codex fixes `handoff_snapshot` and focused tests/docs, then stops for ChatGPT's
direct GitHub review. The collector admits genuine PREPARED-only/no-report
handoffs only on V2, verifies their original request and initial event, preserves
and verifies genuine existing BLOCKED reports, and rejects ambiguous submission,
extra events/orphan reports or fake status. V1 keeps its original behavior.
All source/authority/provider/Input/capsule/archive/raw/trace/ordinal/ledger,
anti-replay and fresh-directory/check-only gates remain; no frozen runtime or
notebook/model/science/data/labels/metric change.

Existing Owner V2 record6790846059 and PR192 audit/tool release are immutable.
Changed tool bytes need direct review, a focused independent Antigravity audit
in a new auditor session distinct from `operator-asus-win`, separately authorized
two-parent merge, postmerge verification and a **new V2 tool release** binding the
merged script/audit and existing Owner locator. No fake BLOCKED workaround;
no new Owner factual record unless actual facts change (STOP for reassessment).
See [current runbook and same-task continuation](TRAIN3763_MANUAL_RECONCILIATION.md).

**Remaining phases of this same task, PENDING:** original `operator-asus-win`
read-only V2 verification of journal29/29 mirrors and Attempt9's reported 200
results; ChatGPT admission verdict/exact production authorization; one real
COLLECTED and separate unchanged Ledger.measure without duplicates; then
Attempt10 resume/INTENT/private capsule/five pinned Inputs and verified ready
Owner-run notebook URL or importable file with simple Vietnamese UI steps.
Ordinals203..402 are conditional on measured safe_calls>=200 and time/budget/O5/
quota/expiration/disk gates; otherwise one maximal contiguous safe batch from203.
No claim of actual 203 collected successes or a ready Attempt10 is made here.
**The integrated task is not DONE when the code phase ends.** Owner alone runs
Kaggle; Antigravity does not GPU-submit. Original Operator checkout stays at
`4407dc939e045d115f4147e2d1d49605ec8b2f7a`.

Final CPU validation: **117/117 PASS**, zero failures/errors/skips, 476.840s:
102 manual-collector cases (all 69 existing plus 33 PREPARED/adversarial cases)
and 15 handoff cases. Existing pinned SDK HTTP doubles and exact 200-ordinal
synthetic raw/trace replay are included. The process-wide guard recorded zero
socket construction attempts during tests. CPython3.11.9/Windows;
kaggle2.2.5, kagglesdk0.1.38, requests2.34.2, urllib3 2.8.0; no new dependencies.
Script/test bytes stayed identical before/after the suite and match this PR:

- Collector SHA256: `900b2ff80d4120ba59ba72e9bbfb0df8c47ca88f72e346eff60780fba76f49a8`.
- Test SHA256: `e40a2f5912fc8b79826193913a537f04d23383ec0ae69fc0c57ff01abbff63bc`.
- Test log SHA256: `2e0ceca279a6eef38d5416802a0345d960d7cfc76b688b8f71c5631943f24b3f`.

Local ignored evidence: `data/processed/prepared-handoff-validation/focused-r1/`
and `static-proof.json` in the tools checkout. Reproduce with the existing SDK
interpreter: `python -B -m unittest discover -s tests -p test_train3763_manual.py -v`
and the same command with `-p test_kaggle_handoff.py`. AST comparison confirms
only `handoff_snapshot` changes among collector definitions. All 92 runtime files
and 37 notebooks match BASE byte-for-byte; source/science hashes remain
`f062f170c38f2f70c21c6f7462d9408e5a5ea6862b923a40cf9e58b75489239d` /
`ea03e1b716d46399032283137da073df899df427eef7dddf3d2d090b1a748f50`.
Direct-file `--approved-repo` help/import compatibility and `git diff --check`
PASS. These are author CPU checks, not independent audit or live verification;
the broader qualifier/full repo suite was not rerun for this focused correction.
No production journal/mirror/handoff, private result, Kaggle job/version,
GPU/inference or TEST is modified in this phase.

## HISTORICAL — PR192 Attempt9 same-slug implementation snapshot — 11/11/2026

[Owner directive6789215420](https://github.com/tantdna2/SafeShift/issues/180#issuecomment-6789215420),
BASE `4c68728cbcc26c0722520731d351cbe3fc23b6be` (PR191 MERGED), branch
`fix/attempt9-same-slug-collection`. One new Draft PR extends only the external
`scripts/reconcile_train3763_manual.py`, focused tests and documentation.
The original approved Operator checkout stays clean at
`4407dc939e045d115f4147e2d1d49605ec8b2f7a`; no protected runtime/source manifest,
notebook, model/checkpoint/data/labels/parser/HNLO/metric or scientific decision changes.

Explicit `SAME_SCHEDULED_SLUG_V2` requires the actual Owner-run job to equal the
scheduled job. It authenticates a new exact Owner V2 factual record, original
ledger head/count/request/plan/IDs/Input bindings and a separately merged/audited
V2 tool release pinning both script bytes and that exact Owner locator. It rejects
ledger PUSH_INTENT/SUBMITTED, ambiguous handoff SUBMISSION_INTENT/submission files,
unknown provider activity/version, partial scheduled completion and attribution
replay. All original bundle/raw/native/trace/Input/capsule/history gates remain.
Inventory checks actual manual/API predecessors without fabricating submission
events. Full scheduled SUCCESS/INVALID results are retained. Provider ZIP and
preserved sidecar bytes must agree; original ZIP/sidecar/log are never overwritten.
`--check-only` verifies into fresh isolated evidence without a ledger append;
actual collection repeats every gate before one truthful mirrored COLLECTED.
Default V1 preserves Attempt8 distinct-slug schemas/guards and historical records;
prior tool releases continue to pin only their original script bytes.
See [schemas, reconciliation gates and future operations](TRAIN3763_MANUAL_RECONCILIATION.md).

**Operator-reported only:** Attempt9 kernel144292982/version1, PRIVATE COMPLETE,
same scheduled `nguynanhtn/safeshift-train3763-ivl35-train3763-9`, 200 calls /
SUCCESS on ordinals3..202, saved ZIP SHA256
`e26dcec9b26cd12554bec208d49a74616fe4f8bb5af0ab145a3351de9092c895`, 705975856 bytes,
8264 members. Canonical journal29 INTENT reportedly remains open, digest
`ed136cc40da8b417399fee80bbfed6d1cf5e607f4f7898c99604c0c7ecbcf314`.
These private facts/provider/capsule/custody have **not** been independently
verified by this programming task. There are 3 formally collected successes;
203 successful images / 3560 remaining remain conditional, not ledger counts or
accuracy/scientific qualification.

Runtime source SHA256 stays
`f062f170c38f2f70c21c6f7462d9408e5a5ea6862b923a40cf9e58b75489239d`;
science SHA256 stays
`ea03e1b716d46399032283137da073df899df427eef7dddf3d2d090b1a748f50`;
approved notebook SHA256 stays
`c2e574c132c1305efccde569bac63c027eeafe8814285ebaf092701cb3f033e7`.

Final focused CPU suite: **69/69 PASS**, zero errors/failures/skips, 330.584s.
This includes all 44 original Attempt8 cases, same-slug orchestration and negative
cases, real installed SDK HTTP doubles, and exact 200-ordinal synthetic controller
replay retaining an INVALID. A process-wide guard records **zero socket
construction attempts during tests**; one urllib3 import-time IPv6 capability
probe was blocked separately. No real provider request or credential is used.
The private evidence harness's initial SSL-import/loopback restrictions and the
new fixture's HTTP callback/path collision were corrected; unsuccessful and
interrupted local test logs remain preserved. These are author CPU checks, not
the independent Antigravity audit.

Environment: existing CPython3.11.9 / Windows, kaggle2.2.5, kagglesdk0.1.38,
requests2.34.2, urllib3 2.8.0; no dependency changes. Final companion SHA256
`c6fe00b1203ce6119d8083c03a9ea087a3720c4441bf8a66bf9e18f7d0412718`;
focused test file SHA256
`5e3ffedf442c4dc056ff7b35424ba3f4ee4c1a13b8489aa2502faf73abb81b91`.
Both files remained byte-identical throughout the final suite. All **92 runtime
manifest files and 37 notebooks** match BASE. Direct-file `--approved-repo` help
imports from the original checkout without ledger access; `git diff --check` PASS.
Receipts/logs are Git-ignored under `data/processed/attempt9-final-focused-r3/`.
Reproduce: `python -B -m unittest discover -s tests -p test_train3763_manual.py -v`
using the existing isolated Operator SDK interpreter from this tools checkout.

The broader 13-suite TRAIN3763 CPU qualifier set with SDK opt-in completed
**349 cases: 338 PASS, 11 skips, zero failures/errors**, 1190.225s. Skips:
6 opt-in CPU torch/transformers, 3 missing CPU torch/tokenizers native-grammar
E2E dependencies, 1 Linux process-group check and 1 Windows symlink permission.
This broader harness allowed localhost witness HTTP while denying external
socket connections; zero forbidden connection attempts occurred. Both final
script/test hashes match the focused run. Receipts and complete logs are ignored
under `data/processed/attempt9-final-broad-r3/`. The equivalent reproducible suite
entrypoint is `scripts.qualify_internvl3763 --output <fresh-relative-directory>`
with `SAFESHIFT3763_SDK_CPU=1`, using `python -B -m`; no native opt-in or weights.
These are the 13 relevant qualifier suites, not all repository test modules.

**Still PENDING / NOT_RUN:** direct ChatGPT exact-head review, independent
Antigravity audit in a new session separate from `operator-asus-win`, separately
authorized merge and postmerge verification, authentic new Owner/tool/audit
records, actual provider reobservation and read-only check-only collection,
production COLLECTED and subsequent unchanged Ledger.measure. Zero Kaggle
submit/version/run, GPU, real model/image inference, TEST or production ledger
write in this task. No Attempt10 or automatic next shard, no scientific upgrade.

## HISTORICAL — PR191 real CDN token self-review — 10/11/2026

Same branch `fix/manual-kaggle-cdn`, same [Draft PR191](https://github.com/tantdna2/SafeShift/pull/191),
continuing the Owner's direct self-review instruction. Actual read-only v1 output
listing shows a five-part dotted token with an empty second field; the earlier
simple-token fixture/regex missed it. The companion now accepts exactly that
observed shape alongside simple opaque tokens and signed GCS. Origin/path/name,
no redirect/retry/ambient auth, byte/SHA, original authority and provenance gates
remain strict. A TLS socket watchdog bounds slow response headers/body; SDK
verbose/debug token leaks and Content-Length inconsistencies are also covered.

The changed companion directly downloaded the existing ZIP **5646071 bytes**,
sidecar **92 bytes** and provider log **2315 bytes** into a new private directory.
ZIP SHA256 remains `3b30e0bcff7f5aa986b411c5a5d85798c7f63b7aa3e5302cc3a6d3c4867c7493`.
Original bundle/raw/trace/native-custody/TRAIN3763/checkpoint/Python receipts PASS.
These are read-only technical checks of saved results: no new inference, GPU,
submit, production COLLECTED or MEASURED. Original imports/exact clean Operator
HEAD `4407dc939e045d115f4147e2d1d49605ec8b2f7a`, authentic execution/grant/O5/Owner
records and 26 journal + 26 mirror entries pass the read-only compatibility check.

Runtime source SHA256 remains
`f062f170c38f2f70c21c6f7462d9408e5a5ea6862b923a40cf9e58b75489239d`;
science SHA256 remains
`ea03e1b716d46399032283137da073df899df427eef7dddf3d2d090b1a748f50`.
No runtime/notebook, TRAIN IDs/data/split/labels, checkpoint, rights/caps or old
BLOCKED/partial evidence changes. [Continuation acceptance and final hashes](research/TRAIN3763_MANUAL_CDN_REVIEW_20261110.md)
record the final CPU/custody evidence. Stop at this Draft PR for direct ChatGPT
review, a short independent security/provenance audit, separate merge permission
and a new authentic tool release; the old PR190 locator cannot authorize new bytes.
Deployment/production collection/measurement and scientific qualification remain
PENDING. See [safe distinct rollout paths](TRAIN3763_MANUAL_RECONCILIATION.md).
Final focused suite **44/44 PASS**, zero failures/errors/skips and zero sockets
created during CPU tests. Broad qualifier with SDK CPU opt-in **324 cases: 313
PASS, 11 native/OS skips, zero failures/errors**. Real ZIP/sidecar/log download
and saved provenance replay PASS on companion SHA256
`5df9d3ffae01a007e94521d322622473868b3b951189c0f1b7d96bbe40e787be`.
All **519 original production/evidence files**, 92 runtime files and 37 notebooks
remain byte-identical; no actual URL/token appears in the public diff.

## HISTORICAL — Attempt8 CDN URL collection fix — 09/11/2026

[Task6739558259](https://github.com/tantdna2/SafeShift/issues/180#issuecomment-6739558259),
BASE `519cb16a8f0e66ab03d5a1b0f1ed3981261ca6f6` (PR190 MERGED), branch
`fix/manual-kaggle-cdn`. One Draft PR changes only the external collection
companion, synthetic CPU tests and documents. It accepts the exact reported
`www.kaggleusercontent.com/kf/<numeric-run>/<opaque-token>/<exact-filename>`
route without query and retains signed GCS support, with strict origin/path/name,
anonymous GET, redirect/timeout/byte/SHA gates. See [runbook and rollout gates](TRAIN3763_MANUAL_RECONCILIATION.md).

The original Operator remains at `4407dc939e045d115f4147e2d1d49605ec8b2f7a`.
All 92 runtime manifest files and 37 tracked notebooks match BASE. Runtime source
SHA256 `f062f170c38f2f70c21c6f7462d9408e5a5ea6862b923a40cf9e58b75489239d`
and science SHA256 `ea03e1b716d46399032283137da073df899df427eef7dddf3d2d090b1a748f50`
are unchanged. No TRAIN/science, O5 caps, old evidence or production journal is
modified. Attempt8 collection/measurement remain pending; the reported CDN HTTP200
and matching sidecar are Operator reports, not live verification by this task.

The old PR190 release pins old script bytes. Activation requires direct ChatGPT
GitHub review, focused independent Antigravity security/provenance audit,
separate merge permission, postmerge SHA/parents/tree verification and a new
authentic collection-tool release. Preserve old BLOCKED/partial evidence and
collect into a fresh create-only directory only after those gates. Existing Owner
factual attestation remains valid unless facts changed; never rerun ordinal2.
No GPU, Kaggle submit, real inference, TEST, production COLLECTED/MEASURED,
scientific qualification or 200-image release is performed or claimed.

CPU acceptance and final hashes are recorded in
[the CDN fix acceptance](research/TRAIN3763_MANUAL_CDN_ACCEPTANCE_20261109.md).
Focused suite **36/36 PASS**, including the additional process-wide socket-guard
run (zero socket attempts during tests). Broad CPU qualifier **316 cases: 301 PASS,
15 native/opt-in/OS skips, zero failures/errors**. Final before/after inventory
proves all **519 protected production/evidence files** unchanged, including old
BLOCKED/partial evidence and both 26-journal copies. This is software evidence,
not independent audit or accepted production collection/measurement.

## HISTORICAL — Owner UI result reconciliation preparation — 09/11/2026

BASE `4407dc939e045d115f4147e2d1d49605ec8b2f7a` (PR189 MERGED), branch
`feat/train3763-owner-manual-reconciliation`. [Official directive6736965547](https://github.com/tantdna2/SafeShift/issues/180#issuecomment-6736965547)
requires a single Draft PR, CPU-only, no Kaggle/GPU/inference/TEST or production
ledger mutation. See [exact gates, commands and Owner UI workflow](TRAIN3763_MANUAL_RECONCILIATION.md).

The external collection companion keeps every runtime manifest file/notebook
unchanged. Runtime source SHA256 remains
`f062f170c38f2f70c21c6f7462d9408e5a5ea6862b923a40cf9e58b75489239d`;
science SHA256 remains
`ea03e1b716d46399032283137da073df899df427eef7dddf3d2d090b1a748f50`.
Original operator HEAD must still equal 4407dc9, independently of source hash;
the new tool's reviewed/audited merge is separate collection-only authority.

Local read-only evidence confirms 26 journals with Attempt8 INTENT and an immutable
BLOCKED handoff, no Attempt8 COLLECTED/MEASURED. Owner/operator reports actual
`nguynanhtn/notebook4e07cfa2d0` v1, one ordinal2 SUCCESS and ZIP SHA256
`3b30e0bcff7f5aa986b411c5a5d85798c7f63b7aa3e5302cc3a6d3c4867c7493`.
This task does not promote that report into accepted history: live provider
identity/absence/output proof and authentic Owner/tool attestations remain
NOT_VERIFIED. The saved ZIP passed read-only CPU hash/CRC/raw/trace/native-claim
verification (105 members, one SUCCESS on ordinal2); no production append or
measurement occurred. All 512 existing campaign/supplied-output files are preserved.
Attempts1–8 retain 28800 physical GPU-seconds reserved, 401200 remaining of 430000,
conditional on the 26-event history; no refund or new reservation occurs here.

After direct ChatGPT PR review, mandatory independent Antigravity audit,
separately authorized merge and verified collection, a truthful mirrored
COLLECTED with OWNER_UI_MANUAL provenance can feed original histories/measure.
Only then may ordinal2 be retained and resume start ordinal3. The 213 estimate
is provisional; a first 200-call notebook needs a new specific ChatGPT release.
O2–O6/scientific/học vụ statuses are not upgraded by this software work.

[CPU acceptance](research/TRAIN3763_MANUAL_ACCEPTANCE_20261109.md): final manual
collection suite 26/26 PASS with real SDK HTTP doubles/no sockets; unchanged
runtime regression 265 PASS/15 Windows or native/opt-in skips. Source/science and
all 512 existing custody files remain byte-identical. Evidence is combined, not
a claim of one final-source broad run or independent audit/provider PASS.

## HISTORICAL — append-only O5 extension implementation — 09/11/2026

BASE `ff8963aa1c4a2cfea2a813ff3d02e2aa4f583c2f`, new branch
`feat/train3763-o5-extension`. [Owner decision6733033003](https://github.com/tantdna2/SafeShift/issues/180#issuecomment-6733033003)
approves the aggregate reservation ceiling **80000 → 430000 physical GPU-seconds**,
keeping **7200 wall seconds/job** and every other cap/rights/science constraint.
One Draft PR implements exact pinned GitHub authority, one mirrored append-only
`O5_EXTENSION` event, cumulative original+future accounting and source-bound
separate execution release. See [runbook](TRAIN3763_O5_EXTENSION.md).

Original grant SHA256 `1f672fb601006c7898be271e59f74fb341d7311fc60794a9ed6a332f430395c6`,
24 journals, registration/host guard/mirror/history/archives and Attempts1–7 are
preserved. Local pre-change custody fingerprint covers401 existing files:
`8b90b6fa34ee65bd214342c028e7e2b78777eaaa4f4b0165deca6ca63708e66c`.
Reported/verified ledger reservation is seven calls / seven jobs /25200 physical
GPU-seconds. Ordinal0/1 SUCCESS leaves3761 NOT_ATTEMPTED. Production extension
has **not** been applied: original80000 cap remains in that ledger;404800 is the
expected remainder only after authenticated postmerge append.

`status`/ledger-backed `forecast` inspect original/effective caps offline. Planning,
measurement and operator submit reauthenticate extension authority; every future
intent/request binds the extension. Resource approval alone cannot activate
Attempt8. Original science SHA256 remains
`ea03e1b716d46399032283137da073df899df427eef7dddf3d2d090b1a748f50`.
Changed protected source/notebooks need fresh AUDIT_V1/TECHNICAL_V1, independent
security/provenance audit, direct ChatGPT review, separately authorized exact-HEAD
merge and postmerge verification, then separate O5_EXECUTION_V1 release. First
authorized changed-source measurement resumes ordinal2, one call; historical
safe_calls205 is not silently inherited. GPU, Kaggle operations, real inference,
TEST and Attempt8 creation are **NOT_RUN** in this programming task. No new
scientific qualification or result selection is claimed.

[Final CPU acceptance](research/TRAIN3763_O5_ACCEPTANCE_20261109.md): clean native
Windows qualifier280 tests (278 PASS, two OS skips covered on Linux); O5 alone17/17
PASS on both OSes; Linux30 tests (24 PASS, six SDK/native skips covered on Windows)
plus symlink1/1; notebook/smoke5/5 PASS. All84 inherited source files and401
existing campaign files match BASE/pre-change checksums. No unresolved failure.
The acceptance records final source/notebook hashes and retains production STOP.

## HISTORICAL — opaque CPython transport preparation — 09/11/2026

[Owner task6731108968](https://github.com/tantdna2/SafeShift/pull/187#issuecomment-6731108968)
starts branch `fix/train3763-opaque-python-transport` from merged PR187/main
`a89c8f7313328460368145cec96f26873fb29640`. One Draft PR replaces recognizable
raw-tar publication with deterministic canonical Base64 `.bin` plus strict v2
manifest. Original CPython3.11.9 archive length/SHA and notices stay unchanged.

Local original archive SHA/length and case-colliding terminfo pairs were directly
verified. Packaging/restore passed locally. Provider proof checks actual private
v1 members and downloads, transport SHA/length and restored original SHA/length;
worker repeats restore before frozen extraction/probe/isolated venv selection.
Staging/submit gates remain before INTENT/PUSH_INTENT; Python network fallback
remains forbidden. See [runbook](TRAIN3763_PYTHON_INPUT.md) and
[acceptance](research/TRAIN3763_OPAQUE_PYTHON_ACCEPTANCE_20261109.md).

Final stable-source qualification: **263 broad CPU/SDK tests (261 PASS, two
Windows OS skips covered on Linux)**; Linux Input19 PASS/three SDK skips covered
on Windows, Linux setup5/5 PASS, notebook rebuild3/3 PASS, smoke2/2 PASS. No
unresolved failures; exact commands, environment and hashes are in acceptance.

**DATASET_BYTE_PASS / Kaggle preservation of Base64 remain NOT_VERIFIED.** No
Kaggle operation/upload/create/version, Attempt7, GPU, inference or TEST occurs
in this task. One-time publication exception is consumed; new publication needs
fresh reconciliation and separate authorization after review. The operator stays
STOP. This PR does not grant audit/merge/execution or scientific qualification.

Science SHA remains `ea03e1b716d46399032283137da073df899df427eef7dddf3d2d090b1a748f50`.
Frozen inherited source, original data/IDs, ordinal0 success, Attempts1–6, O5 and
all scientific decisions remain immutable. New runtime/notebook/manifest hashes
require direct ChatGPT review, independent security/provenance audit, separately
authorized merge, postmerge verification and technical requalification.

## HISTORICAL — PR187 private CPython Input implementation — 09/11/2026

[Owner task6720571990](https://github.com/tantdna2/SafeShift/pull/186#issuecomment-6720571990)
starts branch `feat/train3763-offline-python-input` from merged PR186/main
`f88a152f481691bf678ad721ec6d2f25f95084bf`. One Draft PR prepares the complete
TRAIN3763 private CPython3.11.9 Input route; see the
[publication/verification runbook](TRAIN3763_PYTHON_INPUT.md).

Campaign admission requires original pinned Inputs, one private Python Dataset v1
and one private capsule. Operator checks real provider metadata and independently
downloaded bytes before reservation and again before submit. The supervised setup
child checks the read-only mount, manifest, size/SHA, bounded safe extraction and
interpreter, then uses that Python through unchanged inherited venv/package setup.
Historical Python download fallback is forbidden inside this child. Pinned
pip/package downloads remain unchanged.

The required `nguynanhtn/safeshift-cpython3119-20240726/1` is a proposed publication
identity, **not an assertion that it exists**. Actual upload/license review/provider
verification/worker execution remain **NOT_RUN / NOT_VERIFIED**. The Gemini3.8 Flash
Operator handles publication after code/path review; offline PASS is separate.

Science SHA remains `ea03e1b716d46399032283137da073df899df427eef7dddf3d2d090b1a748f50`.
Inherited science/locks, data, methods and Attempts1–6 ledger/mirror are unchanged.
No Kaggle API/upload/submit, GPU, weights, real-image inference, TEST or Attempt7
creation occurs here. The Owner comment supplies conditional Attempt7 accounting:
1 image ordinal1 / 1800s adds 3600 physical GPU-s, reaching 25200/80000 reserved,
54800 remaining. This is not a new ledger audit or resource allocation.
New runtime/notebook hashes need direct ChatGPT review, independent audit, separately
authorized merge and new AUDIT_V1 + TECHNICAL_V1 before future operation.

[Final acceptance](research/TRAIN3763_PYTHON_INPUT_ACCEPTANCE_20261109.md) and
[machine-readable evidence](research/TRAIN3763_PYTHON_INPUT_ACCEPTANCE_20261109.json)
record 252 broad tests (three initial regression failures corrected by three
PASS reruns), 28 final E2E/Input tests (26 PASS, two OS skips covered on Linux),
13 Linux Input PASS + five Linux setup PASS, and five notebook/smoke PASS.
No unresolved failure remains; this is combined evidence, not a claim of one
clean full-suite rerun. All 84 inherited files match BASE. The following PR186
section retains its original historical accounting.

## HISTORICAL — PR186 takeover, real cgroup contract and final offline verification — 08/11/2026

Draft [PR #186](https://github.com/tantdna2/SafeShift/pull/186), branch
`feat/train3763-gpu-budget-optimization`, BASE `109be1ab33ef2c86a2604e1c1bc1a894464e17a2`.
Codex continues the existing work and addresses the [latest direct review](https://github.com/tantdna2/SafeShift/pull/186#issuecomment-6715482039).
Takeover found GitHub at `f87b2cc`, local HEAD `893f5b6`, and two unpushed Argon commits
(`7d8d4ec` memory/telemetry guards; `893f5b6` tests/notebooks). Both are retained. There
were no tracked uncommitted changes; unrelated untracked work remains untouched.

Both native memory consumers now share validation of the **real snapshot schema**:
top-level status/errors, nested cgroup v2 numeric current/max/stat/events and host/process
telemetry. At least 512 MiB must remain. Low RAM stops before another image; OOM prevents
MEASURED admission. INCOMPLETE, missing/malformed fields and unsupported v1 stop safely.
Unlimited v2 requires observed host headroom and valid events; missing optional peak alone
is allowed. Tests call actual snapshot() against synthetic proc/cgroup trees and verify
worker-to-ZIP-to-collection-to-ledger behavior. No cgroup-v1 support is claimed.

The adjacent review retained the enforced 180s pre-call reserve, 75s launch headroom,
modeled 5 MiB/s export allowance, 10-step / 151,936 full-logit capture, INVALID fallback,
raw/trace/SHA/CRC preservation, disk/log guards and exact resume/repair custody. Inherited
fixes also reject duplicate/nonfinite JSON and absent disk telemetry and preserve the
conservative INVALID capture envelope in `forecast --directory`.

Codex found two further accounting/reporting errors: the quoted 426,102 GPU-s contingency
actually used **4 job overheads + 100 repair calls**, and weekly quota estimates omitted
parent ZIP export. Both inputs and export assumptions are now explicit and regression tested.
The rebuilt execution notebook describes ordinal1 remeasurement after Attempt4, never a
rerun of completed ordinal0. No historical MEASURED certification applies to new source.

Runtime commit `855473d61c72e97d2837f34c201e47ba89408a5e`; source SHA256
`a4b21fd409b418d314a59ff881f5bf33cab1ab18a44782faaceecb4e59ee89cb`; immutable science SHA256
`ea03e1b716d46399032283137da073df899df427eef7dddf3d2d090b1a748f50`.
Only two of the 90 manifest files differ from BASE; all 84 inherited runtime files and
all locked model/revision/FP16/C1/prompt/parser/grammar/data/labels/HNLO files match BASE.
Notebook/source/code hashes and final test evidence are in
[summary.json](research/evidence/train3763_gpu_budget_20261107/summary.json).

| Modeled schedule for 3,762 remaining images | Images/job | Future jobs | Future / total reserved physical GPU-s | Shortfall vs active 80,000 | Conditional session quota incl. modeled ZIP |
| --- | ---: | ---: | ---: | ---: | ---: |
| Current 7,200s job cap, incl. one new-source measurement | 174 | 23 | 316,116 / 330,516 | 250,516 | 80,660s (22.41h) |
| Optional **unapproved** 10,800s job cap | 264 | 16 | 288,480 / 302,880 | 222,880 | 74,545s (20.71h) |

Active O5 remains **80,000 GPU-s**; Attempts1–4 retain **14,400 reserved GPU-s**, leaving
65,600. The unapproved proposal **430,000** covers the default modeled 1.25x latency
case with 4/100 contingency (**426,102**), but 5/200 requires **437,450**. At 1.00x / 1.50x,
default totals with contingency are 352,308 / 511,566; expanded totals are 362,256 / 524,514.
These are conditional projections from **one** observed ordinal0 at 13.42s, not measured
whole-cohort performance, population bounds or assurance against arbitrary timeout failures.
The 5 MiB/s ZIP allowance and weekly quota availability require future live verification.

No live Kaggle API, upload, GPU, real inference, TRAIN alteration, TEST access, Attempt5
staging/submission or actual campaign-ledger/mirror mutation occurred. Attempt1–4 history
and all budgets remain immutable. Final offline checks are recorded in the acceptance
receipt; they do not constitute Kaggle PASS or independent audit.

Final acceptance: **241 focused tests (240 PASS, one Windows process-group SKIP covered
on Linux), 3/3 notebook tests, 100 PR177 tests (88 PASS, 12 Windows platform SKIPs covered
on Linux), 2/2 foundation smoke tests, and 27/27 Linux tests PASS**. All ten opt-in PR177
native CPU tests actually ran. No final failures/errors remain. Test groups ran on clean
tracked trees at `ac8793d8fea5110728315b5af29f6a1f4d86e989` and
`bb9505de8421482f0bf4ef173fe694ddc7e03c9f`; only the affected E2E timestamp test changed
between those commits and its entire suite was rerun at the latter. Runtime/notebooks
and all group test-file hashes match final source. The sanitized
[test transcript](research/evidence/train3763_gpu_budget_20261107/validation.txt) and
receipt preserve the exact per-group identities and explain corrected validation failures.

Remaining operational gates: ChatGPT direct GitHub review, independent Antigravity audit,
separately authorized merge and source-bound AUDIT_V1/TECHNICAL_V1 attestations. Only after
separate execution authorization may ordinal1 be measured (`resume`, one call, 1,800s)
before multi-call shards. Full modeled completion requires an Owner O5 budget decision;
430,000 is not active. O2–O6/academic/scientific selection remain PENDING where evidence
is missing. See [current runbook](TRAIN3763_CAMPAIGN.md).

## Historical — TRAIN3763 PR177-parity end-to-end repair and Attempt3 FAIL collection — 07/11/2026

BASE `9f86424d14507fcc2fa08c2bf4a2f9a56e7dd481` (PR184 merged), branch
`fix/train3763-pr177-e2e-repair`. [Official task](https://github.com/tantdna2/SafeShift/issues/180#issuecomment-6686823873)
(with verified root cause [#6686513890](https://github.com/tantdna2/SafeShift/issues/180#issuecomment-6686513890))
authorizes code repairs, end-to-end offline synthetic/SDK/native-CPU/Linux-process
integration tests, rebuilt TRAIN3763 notebooks, runbook updates and one Draft PR
only. Zero live Kaggle API calls/probes/downloads/uploads/submissions, zero GPU or
real model/image inference, zero TEST access, zero Attempt4 creation and zero
mutation of `data/processed/train3763*` occur in this task. PR177's 04/11/2026
ordinal0 `Level02` `SUCCESS` (`nguynanhtn/safeshift-internvl-v2-6626498951-j1/1`,
kernel `142669354`, dispatch HEAD `c67d41ab424fa6a4eb3baf61056a8e4e5b77ac66`,
runtime `0553fe56c884eac9b0031e4a96e7a14568606f4f`) serves strictly as an
engineering reference benchmark and is **never** imported or backfilled.

**Root causes repaired and proactive end-to-end hardening:**
1. **`setup.log` producer collision:** `scripts/internvl3763.py::launch()` wrote its
   stage supervisor log to `setup/"setup.log"` (`"xb"`), colliding with child
   `safeshift/candidates/train_runtime.py::prepare_runtime()` opening the same path
   `"xb"`. `run_stage()` now writes `setup/"setup-supervisor.log"` (`"xb"`), monitors
   stage `.log` files via `os.path.samestat` without double-counting, retains Linux
   `PDEATHSIG`/`SIGKILL` group termination and enforces `stage_deadline = deadline - 60`
   so archive export always retains margin.
2. **`GetKernel` unversioned metadata slugs vs pinned `/N` refs:** Kaggle's
   `GetKernel` metadata returns unversioned `owner/slug` lists in
   `dataset_data_sources` and `kernel_data_sources`, which caused post-submit
   `Train3763Operator.identity()` to fail with `REMOTE_ACCELERATOR_OR_INPUT_DRIFT`
   when compared against `owner/slug/N`. `verify_kernel_metadata_inputs()` now checks
   exact duplicate-free `owner/slug` bijection, empty `competition_data_sources` and
   `model_data_sources`, `machine_shape == "NvidiaTeslaT4"`, `is_private is True`,
   `type(current_version_number) is int and current_version_number == 1`, and exact
   committed-notebook `code_hash`, without treating unversioned `GetKernel` metadata
   as proof of `/1`; all `/N` version pins remain enforced at `input_sources()`,
   `verify_private_inputs()`, `verify_execution_input()` and `kernel-metadata.json`.
3. **Attempt3 terminal `FAIL` custody, worker deadline and recovery hardening:**
   `launch()` passes `worker_deadline = deadline - 75` into `worker(..., deadline=...)`
   so multi-call shards stop cleanly before supervisor `SIGKILL`; `verify_bundle()`
   validates `terminal.json["status"] == result["status"]`, present supervisor
   receipts (`automatic_retry is False`) and explicit failure diagnostics on `FAIL`;
   `accept_report()` validates terminal `FAIL` reports without converting `FAIL` to
   `PASS` or refunding budget; `_invoke_agy(..., resume=True, recover=True)` forces a
   fresh read-only `collect` conversation when the saved conversation is unavailable.

**Read-only operational custody state (`data/processed/train3763*` untouched — 76 files, aggregate SHA256 `23d65d299fb373c8d510c282ab3001093fe8b9b5d6e01aa5448f2c54126b4f5a`):**
Attempts 1 and 2 are `ABORTED_PRE_SUBMIT`; Attempt3 (`nguynanhtn/safeshift-train3763-ivl35-train3763-3/1`,
kernel `142976950`) has `PUSH_INTENT` + `SUBMITTED` (cumulative reservation `3`
calls / `3` jobs / `10,800` physical GPU-s, zero refund), finished on Kaggle as
`COMPLETE` with worker `FAIL` at `setup.log` (`FileExistsError`), `0` model calls,
`3,763` `NOT_ATTEMPTED` and preserved archive
`ivl35-train3763-3-e93478acca244e71a5194ddf1084d0f0.zip` (`2,070,012` bytes, SHA256
`38bb2698d11e23de93c71405ecbf6283437b573c53a6b624f0d26220d66fc60b`, `17` members).
Per [historical runbook](TRAIN3763_CAMPAIGN.md#historical-pr177-vs-train3763-end-to-end-repair-and-attempt3-fail-collection--07112026),
after review/independent audit/authorized merge, the operator collects Attempt3 as
terminal `FAIL` (`COLLECTED` in mirrored ledger, never `abort-pre-submit`), obtains
authentic new `AUDIT_V1` + `TECHNICAL_V1` attestations on the merged PR, and stages
Attempt4 with `--mode resume --calls 1 --seconds 1800` (neither `initial` nor
`repair` is admissible once Attempt3's 0-call history entry is sealed).

**Offline E2E & regression acceptance:** clean tested commit
`f98cb79a15197bd5bbf9be3f9882791457c7a7e8` (`tracked_dirty = false`), runtime commit
`f2346fae68022d0e032868b73e923458d8e55b2e`, `source_sha256`
`deef3c26eb55e5fb7196cba96220a79a92a058f028cf957a390fad9e010d14ad`, unchanged
`science_sha256` `ea03e1b716d46399032283137da073df899df427eef7dddf3d2d090b1a748f50`:
**`224` focused CPU/SDK/native-CPU tests (`223` PASS, `0` failures, `0` errors, `1`
Linux-only skip covered `5/5 PASS` with `0` skips in WSL2 Linux
`LauncherSupervisorSetupCompositionTests`), `3/3` notebook tests PASS, and `100`
distinct PR177 regression tests PASS (`88` Windows native-CPU + `22/22` WSL2 Linux
process/memory/streaming tests).** All `84` inherited files and `86` unchanged
manifest files match BASE; PowerShell AST parsing passes on all `3` wrapper scripts
and `9` runbook blocks. [Acceptance receipt](research/evidence/train3763_e2e_repair_20261107/summary.json)
binds exact hashes, logs and limitations. Direct ChatGPT GitHub review, independent
Antigravity audit, separately authorized merge, Attempt3 post-merge collection,
Attempt4 final-source live measurement and O2–O6/academic decisions remain PENDING.

## Historical — TRAIN3763 signed capsule HTTPS443 repair — 06/11/2026

BASE `46f0a318a2b822745e3e561869fa69570ac0c220` (PR183 merged), branch
`fix/train3763-capsule-https443`. [Official task](https://github.com/tantdna2/SafeShift/issues/180#issuecomment-6666341490)
permits code/offline CPU/installed-SDK tests and one Draft PR only. No real Kaggle
probe/upload/abort/staging/submit, GPU/model/image inference, TEST or science change.

`capsule_http()` accepts only exact HTTPS authorities `storage.googleapis.com`
and `storage.googleapis.com:443`. Other ports/hosts/userinfo, malformed Locations
and chains remain blocked. One anonymous GET, no credential forwarding, TLS,
timeouts/deadline/byte bounds, zero retry, SHA256/ZIP/exact Input proof before
PUSH_INTENT and duplicate-submit protections remain intact. The old test's
rejection of443 is replaced with installed pinned SDK/adapter positive coverage
for both URL forms, including the actual submit boundary and preserved failures.
These are offline synthetic tests, not real-provider proof.

**Current operational state supplied by Antigravity via the official task:**
Attempt1 ABORTED_PRE_SUBMIT, never submitted; Attempt2 INTENT with private capsule
`nguynanhtn/safeshift-capsule-ivl35-attempt2/1`, no PUSH_INTENT or submit reported.
Reserved2 calls/2 jobs/7200 physical GPU-s; reported actual GPU consumption0.
Codex has not freshly queried provider or modified actual local campaign custody.
Keep original PR181 grant/O2-O6, all attempts/raw/errors/context/capsules/journals;
no reset, refund or reuse of Attempt2 under changed source.

[Historical recovery/preflight runbook](TRAIN3763_CAMPAIGN.md#historical-signed-https443-capsule-repair-and-attempt2-recovery):
after review/independent audit/authorized merge/postmerge verification and genuine
new technical/audit attestations, the same Antigravity operations session must
freshly prove Attempt2 has no PUSH_INTENT, expected job2 truly absent, no active
job/quota/history ambiguity. Only then close Attempt2 without refund and stage
a unique Attempt3/context/capsule with new source, original ordinal0,1 call/1800s,
expected job `nguynanhtn/safeshift-train3763-ivl35-train3763-3`. Cumulative
reservation becomes3 calls/3 jobs/10800 physical GPU-s inside the unchanged grant.
Real-provider signed-download/full-byte proof must pass in a separate temporary
proof directory immediately after new capsule staging/upload, before any job
POST/PUSH_INTENT. Earlier possible read-only gates run before staging. Old
Attempt2 cannot supply new-source capsule proof. Offline PASS is not this proof.

Runtime and both notebooks acquire new identities through the unchanged
committed-source builder; science SHA256 must remain
`ea03e1b716d46399032283137da073df899df427eef7dddf3d2d090b1a748f50`.
[Acceptance receipt](research/evidence/train3763_capsule443_20261106/summary.json)
records exact tested source, hashes, commands, results and remaining gates in
this same PR. Final-source live verification, direct ChatGPT GitHub review,
independent audit, merge and real Attempt2/Attempt3 operations remain pending.
Academic/final scientific selection stays PENDING; no new qualification claimed.

**CPU acceptance:213/213 PASS, notebooks3/3 PASS, zero skips/failures/errors** on
clean tested commit `8803a5583d62d06760fb9bc5e9fb19e453d8ab4f`, including20 capsule
transport tests. Runtime `e51211cbeda58a2ed4bea65c700adf36b743b973`, source SHA256
`95857891faf5e8da623ea408f580c899430e4bc464665d128f086575cea76f37`.
All84 inherited files and all89 other manifest files match BASE. Both notebook
payloads differ only in the operator module. New runbook PowerShell parsing and
its embedded Python synthetic SDK rehearsal PASS, without journal mutation/push.
Subsequent receipt publication changes only documentation/evidence. No whole-repo
smoke or CI PASS is claimed; the linked receipt preserves scope and limitations.

## Historical — TRAIN3763 pinned GetKernel HTTP404 repair — 06/11/2026

BASE `bce8725047753415aa65ed28fc79ef04131fe366` (PR182 merged), branch
`fix/train3763-kaggle-version-label`. [Exact task](https://github.com/tantdna2/SafeShift/issues/180#issuecomment-6664802285)
permits one new Draft PR and offline CPU/installed-SDK tests only. No live
Kaggle/provider probes, uploads, submit, GPU, model/image inference or TEST.

Both explicit `ApiGetKernelRequest.version_label` assignments now use the same
strict positive-integer serializer: `1` or `"1"` becomes `"v1"`. Versioned Input
and status references remain `user/slug/1`; no field omission, latest fallback,
404 suppression or retry. Wrong/missing version, ref, private metadata or terminal
state remains blocking. The existing latest-version observations of prior
campaign jobs/collection remain separate drift checks; an unexpected version2
cannot masquerade as version1. [Historical runbook](TRAIN3763_CAMPAIGN.md#historical-pinned-getkernel-http404-repair)
records the SDK tests, rebuilding and later operations gates in this same PR.

The original PR181 grant/O2–O6, actual Attempt1 INTENT, mirrored ledger/guard,
capsule and all reserved calls/jobs/3600 GPU-seconds are preserved. No actual
abort, Attempt2 staging, refund or new grant. Science fingerprint must remain
`ea03e1b716d46399032283137da073df899df427eef7dddf3d2d090b1a748f50`.
Only operator source and derived committed-runtime/PREP/execution notebook
identities change; exact clean merged-HEAD admission is retained.

Acceptance results and identities are recorded in the
[HTTP404 receipt](research/evidence/train3763_versionlabel404_20261106/summary.json).
**206/206 focused CPU/SDK tests PASS, zero skips/failures/errors; notebook3/3 PASS**
on clean tested commit `39c5d231bc5a8f72879229e4a3cc2c401e1ba244`. This includes
17 version regressions (15 installed-SDK transport,2 pure serializer). Runtime
`734be541899e1ac59738efef196e5e858ec5b1ea`, source SHA256
`ed3b696b8fd76c542df4424e382fc35ac43c5f7b5581c10394a3ea4c584d4667`.
All84 inherited manifest files match BASE. The17 original campaign metadata
files have identical before/after aggregate SHA256; Attempt1 remains INTENT-only.
A preliminary run's one exact-source error during source editing is preserved
and excluded from acceptance; the final run used fixed committed source.
No repository-wide/CI or live-provider PASS is claimed. Final-source live
verification and checkpoint/provider reconciliation are NOT_RUN; direct ChatGPT
GitHub review, independent Antigravity audit, separately authorized merge and
authentic new technical/audit attestations remain pending under the same grant.
Later operations belong to the existing Antigravity operator session.

## Historical — TRAIN3763 capsule HTTP302 repair — 05/11/2026

BASE `2484095e7b29c3c1d5ad79f18523cfa8dd6a0cac` (PR181 merged), branch
`fix/train3763-capsule-302-recovery`. [Official task](https://github.com/tantdna2/SafeShift/issues/180#issuecomment-6662845867)
requires one Draft PR, code/CPU tests only, no Kaggle/provider probe/upload/submit,
GPU, real model/image inference or TEST. Unrelated local files are preserved.

[Historical contract/recovery runbook](TRAIN3763_CAMPAIGN.md#historical-capsule-http302-repair-and-attempt1-recovery):
one exact SDK capsule-download302 may become one anonymous TLS storage GET.
The shared no-redirect transport is unchanged. Zero retry, finite timeout/byte/
elapsed bounds, exact version/private owner/file/bytes/ZIP/SHA checks remain before
PUSH_INTENT. Existing staging directories/partials are retained; new attempt/new
capsule required. Pre-submit abort now requires fresh complete read-only provider
absence evidence under lock and preserves every reservation without refund.

Local original root/mirror/guard verified intact: one INTENT, no PUSH_INTENT,
reserved1 call/1 job/3600 GPU-s; capsule5,630,833 bytes. Actual ledger/context/
grant/capsule remain untouched. Provider absence is **NOT VERIFIED** in this
no-Kaggle task, so actual Attempt1 abort and Attempt2 staging remain BLOCKED.
The PR181 campaign grant remains the authority within its unchanged finite caps;
no renewed Owner grant for this diagnosed technical fix. New technical review/
independent audit/authorized merge/attestations on the repair PR are mandatory.
The new source cannot reuse Attempt1's source/capsule/technical revision.

Science SHA remains `ea03e1b716d46399032283137da073df899df427eef7dddf3d2d090b1a748f50`;
source/runtime/notebooks must acquire new identities through the committed-source
builder, with exact merged source admission intact. No prompt/parser/grammarV2/
checkpoint/data/metric change. O2/O3 academic/final selection remain PENDING;
Owner's [scoped engineering O2–O6 decision](https://github.com/tantdna2/SafeShift/issues/180#issuecomment-6657871236)
does not grant external/academic authority or scientific qualification.

Checkpoint lock, Attempt1 request and historical #173 byte receipt agree on
InternVL3_5-4B-HF revision6bd4487 and both approved shards. The report's
InternVL-Chat-V1-5 label contradicts those records; a current exact private
provider source snapshot was not read here, so typo versus provider drift remains
an explicit reconciliation gate before any later submit. No model substitution.

**CPU acceptance:189/189 PASS, zero skips/failures/errors; notebooks3/3 PASS**
on clean tested HEAD `d961d3c04f0b36f110ff5954f23e60e9ee021829`.
Runtime `216e94bc1a57d7a6715183300ed8088496868417`, new source SHA256
`649102f0a4c2a13d87044f3a4c9a7316d9b6d9dee71ebc3ddbacfd196c816934`.
[Repair receipt and logs](research/evidence/train3763_capsule302_20261105/summary.json)
bind exact dependencies/commands/test/notebook identities. Full repository smoke
is incomplete:600s requested stop, initial sandbox denial, verified test process
terminated at about703s. Official-FP329 tests (1 failure/9 errors) and historical
Candidate160-notebook4 tests (1 failure/1 error) reproduce identically on pristine
exact BASE and this branch. Old scientific/source/notebook locks are preserved.
No whole-repository green; GitHub Actions has0 configured workflows, no CI PASS.
Real provider
recovery, final-source live verification, ChatGPT review, independent audit and
merge are NOT_RUN / PENDING. Historical snapshots below are not current authority.

## Historical — Issue180 campaign implementation after PR179 MERGED — 05/11/2026

BASE/main `300fc4e305ffa6f1fed9b86ebfedbc996bc9dde2` includes merged PR178/179.
New isolated branch `feat/train3763-campaign-180`; unrelated local files and
historical PR177–179 records remain unchanged. [Issue180](https://github.com/tantdna2/SafeShift/issues/180)
requests one cohesive implementation PR, no live Kaggle/GPU/TEST in this task.

[Campaign contract/runbook](TRAIN3763_CAMPAIGN.md) replaces current notebook
admission with one authentic finite campaign grant, reviewed technical source
and serial local mirrored journal. No HTTPS witness deployment or per-job Owner
approval is required on this route. The old release/witness remain compatibility
code with their own tests and historical grants; none migrates into this campaign.
Every intent reserves calls/jobs/physical-GPU seconds without refund before push;
ambiguous submission, unknown provider state, active job, journal rollback/loss,
missing custody or corrupt ZIP blocks scheduling. A second host is blocked.
This is single-operator serial exclusion, not global exactly-once.

Resume excludes every consumed SUCCESS/INVALID/TECHNICAL_ERROR. Separate repair
binds exact failed record hashes, diagnosis, reviewed source fix and regression.
All prior outcomes and each attempt's3763 statuses/raw remain in sealed custody.
Technical revisions can continue under the same grant after source review/audit,
without renewed Owner execution permission. Scientific identity freezes original
3763 IDs/order/SHA, grammarV2, checkpoint/C1/parser/FP16/eager/HNLO N/A. Historical
Qwen2.5/Qwen3/InternVL shards are engineering precedents, never imported predictions.
Campaign Input admission reuses #173's original master and `inspecsafe-v1-kaggle`
TRAIN locators via the unchanged byte verifier; no fresh3763-image bundle or
dataset/checkpoint reupload is required. Master hash is checked before image
access; no annotation sidecar/TEST enumeration or GT-dependent label rescue.

Antigravity retains the existing SDK/conversation/report lifecycle and <=15-minute
monitor. RUNNING_UNVERIFIED ends the AI turn while Kaggle continues; later same-
conversation collection verifies exact terminal/version/source/log/ZIP/SHA/CRC/
raw/lineage before closing the campaign intent. The next shard is staged explicitly
inside remaining caps. Final-source ordinal0 qualification/measurement remains
NOT_RUN; larger shards require measured time/VRAM/RAM/raw/ZIP evidence.

**READY_FOR_CODE_REVIEW_ONLY after recorded CPU acceptance.** No campaign grant,
finite budget or new execution release has been issued. Actual O2–O6/third-party
evidence, review/independent audit/merge and final-source Kaggle G0–G6 remain
PENDING / BLOCKED / NOT_RUN as applicable. Supplied Antigravity read-only account
PASS and PR177 ordinal0 PASS remain historical evidence; no new connectivity
probe, upload, submit, GPU/model call, private raw or TEST access was performed.
Final test counts/hashes and limitations are recorded in this PR's acceptance
receipt; the snapshots below describe previous tasks, not current readiness.

**Final CPU acceptance:** runtime `8a0a26e103230946f24bc3b01e69c7d244f20bb5`,
tested source/notebook HEAD `c7130768caecfae039b2323f2fd9fcac5879c6ee`,
**172/172 PASS, zero skips/errors/
failures** including installed native CPU GenerationMixin and official SDK
serialization/capsule/private-version checks. Notebook3/3 PASS; PowerShell3
scripts plus6 runbook blocks parse PASS and actual identity/report wrappers PASS
on synthetic-only custody. All84 inherited files match BASE; native generation,
backend/image preparation, trace binding and configuration AST are unchanged.
[Acceptance receipt](research/evidence/internvl3763_campaign_20261105/summary.json)
binds source/notebook/test/log hashes and limitations. Full repository smoke
timed out at600s and is incomplete; the unchanged official-FP32 suite reproduces
the same1 failure/9 errors in9 tests on pristine exact BASE and this branch.
No whole-repository green, live GPU/inference, audit or scientific PASS is claimed.

## Historical snapshot — TRAIN3763 execution candidate after PR178 MERGED

GitHub verified PR178 **MERGED**, merge/main BASE
`1d161546b93fdf1ae3f80d6baebccdf0d6a6106d`. New isolated branch
`feat/internvl3763-execution`; no continuation of the PR178 implementation session.
PR177/178 source, grants, evidence and unrelated local files remain historical.

**Kaggle read-only connectivity: PASS, supplied verified evidence from Antigravity**
on Windows: account `nguynanhtn`, historical private job
`nguynanhtn/safeshift-internvl-v2-6626498951-j1`, version1 COMPLETE;
metadata/log/ZIP/SHA256 retrieval verified, no submit/GPU consumption.
Owner reports Python3.13/kagglesdk0.1.23/kagglehub1.0.1 and no kaggle.exe in PATH.
These checks were not repeated. This Codex shell independently has Python3.11.9;
an isolated operator venv installs unchanged approved Kaggle2.2.5/SDK0.1.38/
requests2.34.2. Pin/software checks are separate from account connectivity.

[Execution design/runbook](INTERNVL3763_EXECUTION.md): candidate notebook uses
the supervised controller with exact authentic new-release admission and remote
permanent submit/launch/worker/load/call claims. A separately deployed durable
HTTPS witness is required for cross-machine exclusion; its hosting/TLS/storage
is **NOT PROVISIONED / BLOCKED**. No local flag opens `authorize()`.
Resource caps, versioned Inputs, original cohort custody and separate approvals
must be bound by the Owner's new exact release; none is issued by this task.
Source-bound attempts preserve all3763 statuses, raw and sealed history; no
automatic next attempt, consumed-ID retry, scientific union or label rescue.
Antigravity retains the PR178 conversation/report lifecycle and <=15-minute
initial monitor; later collection verifies actual terminal/version/source,
ZIP/SHA/CRC/full raw vector members/sample accounting and remote consumption.

Current work is CPU synthetic implementation/verification in one unified Draft
PR. **READY_FOR_CODE_REVIEW_ONLY**; exact execution approval, O2–O6 evidence,
live final-source environment/weights/inference/export and scientific qualification
remain **BLOCKED / NOT_RUN / NOT_VERIFIED**. No new Kaggle job, real inference,
full TRAIN or TEST is run. ChatGPT direct GitHub review, audit decision and
separately authorized merge remain pending. Final runtime/source commit
`c07121c6a33539fdf4bbb098ba66e3aa999eb28b`: **118/118 CPU synthetic tests PASS,
zero skips/failures/errors**, including actual native GenerationMixin with scripted
logits and installed official-SDK request serialization; notebook3/3 and
PowerShell syntax2/2 PASS. All84 inherited runtime files match BASE. Candidate
notebook SHA256 `1e206b5599ec75c38a861118567013a673464a72a25f79f7ccf9c862b35f76c1`.
Actual agy1.5.0 on final source: one simulated submission, two AI turns, explicit
same-conversation resume, RUNNING_UNVERIFIED -> process exit -> simulated COMPLETE
-> ZIP/log/SHA256/CRC/members/bindings PASS, zero denied_actions. No background AI
between turns, no Kaggle/model/image call. [Sanitized receipt](research/evidence/internvl3763_execution_20261105/summary.json).
Full repository suite was not run in this task; PR178's historical NOT_GREEN
record remains unchanged. Operational rehearsal is not independent audit.

## Historical snapshot — PR178 preparation and Antigravity handoff (now MERGED)

Direct Owner task starts a new branch from main
`7633dca168f7bb9fdff84f38a3d374cdbaff5b5a`, after PR177 merged. The old worktree,
branch and unrelated local files remain untouched. One unified Draft PR; no
reuse of PR177's execution grant or its completed technical series.

[Design and operator instructions](INTERNVL3763_ANTIGRAVITY.md) were committed
before implementation. `internvl3763.py` prepares a distinct complete-cohort
3763-ID/order/hash plan, bounded controller, separate native adapter using the
approved V2 capture/replay, immutable attempt/status records and sealed ZIPs.
HNLO stays null/N/A; strict C1/parser/FP16/eager/checkpoint/grammar bytes remain.
Resume schedules only NOT_ATTEMPTED in that exact series; no historical/smoke
backfill, favorable selection or completion union. Repair remains a separate
scientific/execution decision. Public worker/load/call/submit/preflight paths
are fenced before private Input/GPU/credentials. Caps and execution release
remain absent. Full-vocabulary capture/storage/export require bounded attempts;
one-image success does not prove full-cohort storage/time/quality.

`kaggle_handoff.py` persists immutable hash-linked requests/events/reports,
OS process locks, exact job/version/source bindings and explicit `--conversation`.
Antigravity runs one narrowly allowed deterministic operation per turn;
monitoring ends at RUNNING_UNVERIFIED without cancelling the job, then terminal
collection resumes after the user's message. A submit intent precedes external
submission; unknown states cannot trigger another submit. Recovery is read-only.
Reports check ZIP/SHA256/CRC/members, source/plan/runtime and sample/call custody;
Codex rehashes the returned evidence without repeating routine download/replay.

Synthetic controller and CLI/provider tests plus real agy1.5.0 conversation
continuation/collection have been exercised. All simulated jobs are local;
no Kaggle submission, model inference, real TRAIN/GT/private raw or TEST access.
Headless agy can emit SUCCESS with denied_actions: those turns are BLOCKED,
and both reports and history are retained. Per-turn exact-command permissions
preserve configured deny/ask; no skip-permissions or global settings edits.
Validation counts/hashes and final notebook identity are recorded in the same
PR's final receipt. Live final-source G0–G6 remain BLOCKED/NOT_VERIFIED. This is
PREP / READY_FOR_CODE_REVIEW_ONLY, never READY_FOR_KAGGLE or scientific PASS.

Stop for ChatGPT's direct GitHub review. Independent Antigravity audit has not
been performed by these operational turns; audit and separate merge authority
are still required. No full3763/TEST execution authority is granted here.

Final runtime `8bff3f3d7f2dff326091e62954e5e81e83716685`; PREP notebook SHA256
`69e2bb152608a3451ef84ae844761f45f297b0e7ed4391fdd0dbb27c36fa2bd6`.
Focused CPU87 (84 PASS/3 native skips), pinned CPU-native87/87 PASS, notebook2/2
PASS; overlapping old V2 regression160 (138 PASS/22 skips), no selected errors.
Real agy/PowerShell v5 rehearsal: RUNNING_UNVERIFIED -> process exit -> same
conversation resume -> simulated COMPLETE -> ZIP/log/SHA/CRC PASS. No Kaggle
job, real data/model call or audit. All84 inherited runtime files match main.
Broad smoke is NOT_GREEN/incomplete; the Candidate160 official-FP329-test suite
has the same1 failure/9 errors on pristine main and this branch (fixed config
digest drift), preserved without changing historical locks. See
[machine receipt](research/evidence/internvl3763_agy_20261105/summary.json) and
[verification details](INTERNVL3763_ANTIGRAVITY.md#final-source-verification--05112026).

## Historical snapshot — Original TRAIN ordinal0 native inference VERIFIED (PR177 now merged)

Under [Owner6626498951](https://github.com/tantdna2/SafeShift/pull/177#issuecomment-6626498951)
and [exact release6626992475](https://github.com/tantdna2/SafeShift/pull/177#issuecomment-6626992475),
private [new campaign j1](https://www.kaggle.com/code/nguynanhtn/safeshift-internvl-v2-6626498951-j1)
version1 is **COMPLETE / SUCCESS**: one real load, one native generation on the
original TRAIN ordinal0, strict parser **Level02**, HNLO N/A. Actual raw was saved
before parse; ten full-vocabulary PRE-grammar vectors and ten masked vectors
(151,936 entries each) replayed locally **PASS / TRACE_CONSISTENT**. No new
inference was used for replay. This establishes technical execution for this
one image, not GT correctness, full-cohort fit or scientific qualification.

Runtime commit `0553fe56c884eac9b0031e4a96e7a14568606f4f`; dispatched clean HEAD
`c67d41ab424fa6a4eb3baf61056a8e4e5b77ac66`. Final evidence-only handoff commits
leave executed runtime and notebook bytes unchanged. Source manifest and original
image identities match the release. ZIP SHA256
`79c7901108b92a17cf458fb6085565ca6befce1ce38ba75b84803f0cd06509e9`,
107 members, CRC/member hashes/sidecar PASS; full private raw/logits/logs retained.

The streamed checkpoint repair kept every SHA256 check and unchanged16GiB floor.
Preload headroom **22.4346GiB**, repeated loader gate **22.2359GiB**. First hash
file-accounting growth523,272,192 bytes versus historical Job2 growth9,552,867,328;
loader hash growth16,384 bytes. Two physical T4s, onlyGPU0 native; peak allocated
13.1642GiB, reserved13.5586GiB. Setup268.407s, worker370.185s, each EXITED0.
One1800s job reserves3600 physical-GPU seconds without refund; observed account
quota delta677.143s is separate telemetry, not physical GPU-time proof.

All164 distinct focused CPU/notebook checks covered PASS across Windows/Linux;
authority UTF-8 pin correction additionally passed50/55 tests (5 Linux-only skips)
and4 notebook checks. Unused release6626931045 failed authentication before any
submission because a local PowerShell pipe substituted Unicode; exact UTF-8 hash
was corrected with append-only provenance. No science/config relaxation.

[Consolidated report](INTERNVL_V2_VERIFIED_ORDINAL0_20261104.md),
[summary](research/evidence/internvl_v2_continuous_6626498951/summary.json),
[custody](research/evidence/internvl_v2_continuous_6626498951/custody.json),
[resources](research/evidence/internvl_v2_continuous_6626498951/resources.json),
[replay](research/evidence/internvl_v2_continuous_6626498951/replay.json),
[ledger](research/evidence/internvl_v2_continuous_6626498951/ledger.json).
No active submission; no j2 in the new namespace. Historical twelve j1/j2 refs,
failed ZIPs and2400 reserved seconds remain unchanged. **STOP SUBMITTING** after
success. ChatGPT direct GitHub review and independent Antigravity audit remain
PENDING_POST_RESULT before any merge/use. No TEST/full TRAIN/new PR/merge.

## Historical — Job2 real preflight failed16GiB gate; native not admitted

Under [Owner directive6625594194](https://github.com/tantdna2/SafeShift/pull/177#issuecomment-6625594194),
the session implemented and tested the distinct authenticated pre-audit trial
mode, then actually dispatched private job2/version1 on exact clean HEAD
`bc2b4224608739e596a5a84756478bb784b28f00` with fresh Owner release6625863523.
No pre-run audit handoff occurred. INDEPENDENT_AUDIT=PENDING_POST_TRIAL;
RESEARCH_SCIENTIFIC_QUALIFICATION=NOT_ESTABLISHED. Notebook runtime/source is
`542edfebc973fecf443e442c7d4684d873d2debb`. CPU146 selected: Windows139 PASS/7
Linux-only SKIP, Linux136 PASS/10 native-only SKIP; notebook4/4 PASS.

Private [job2](https://www.kaggle.com/code/nguynanhtn/safeshift-internvl-v2-6622148168-j2)
is terminal **ERROR / TECHNICAL_ERROR**. Setup EXITED0 in323.956s; worker failed
in129.879s. The isolated processor child EXITED0 in11.749s. CPU/ABI/checkpoint/
CUDA/grammar checks produced receipts, but final RAM remained below16GiB.
Real before/after failure observations agree at14,597,996,544 available bytes
(13.5954GiB), short by2,581,872,640 bytes. The gate's separate internal read is
not fabricated. Cgroup limit32,212,254,720 bytes, current17,614,258,176 bytes,
anon605,327,360 bytes and file16,661,553,152 bytes were observed near the gate.
Across checkpoint verification, file accounting grew9,552,867,328 bytes while
anon grew only2,211,840 bytes. The processor child released its anonymous memory;
owned-library advice covered30 files/5,293,504,871 bytes with no deletion and
improved headroom by4,972,584,960 bytes, still insufficient. No threshold or
available-memory formula was loosened and no shared-cache deletion was attempted.

Job2 ZIP CRC/member hashes/sidecar and live external `finished` ledger reconcile
exactly: **ZERO_CALL_CONFIRMED, zero load reservations, zero model calls, no image
dataset attached/read**. SHA256
`ab379d6b24eba8db3f7b58a3844b7356500f73aff1bcca549a73733baf1913c4`,49 members.
Full ZIP/logs remain private in job2 Outputs and ignored local custody. No real
raw response/logits/tokens/parser result exists. Job1 artifacts remain immutable.

Budget: two submitted jobs,2400/3600 physical-GPU seconds reserved, no refund;
one slot/1200 reservation capacity remains. Job2 account quota delta489.244s
settled at12945.311 used seconds; this is account telemetry, not physical-
allocation proof. A read-only native admission check replayed both terminal
archives and correctly raised `SAME_SOURCE_REQUEST_LIVE_PREFLIGHT_REQUIRED`.
Job3 was not released, reserved or submitted. With no COMPLETE preflight, the
required new-preflight-then-native sequence needs two slots and cannot fit the
one remaining slot. This is the terminal resource/prerequisite limit under the
current scope. No job4, second campaign, fake preflight PASS or native call.

[Consolidated outcome](research/evidence/internvl_v2_job2_6625594194/summary.json),
[actual RAM analysis](research/evidence/internvl_v2_job2_6625594194/memory-analysis.json),
[native admission block](research/evidence/internvl_v2_job2_6625594194/native-admission-block.json),
[custody](research/evidence/internvl_v2_job2_6625594194/custody.json),
[ledger](research/evidence/internvl_v2_job2_6625594194/ledger.json),
[quota](research/evidence/internvl_v2_job2_6625594194/quota.json).
Real inference remains NOT_RUN, technical SUCCESS not achieved, science not
established. Final source/result review and independent post-result audit now
remain pending before merge or scientific use. Same Draft PR177; no merge/TEST/
full TRAIN. Docs/receipt HEAD moves only after terminal reconciliation, invalidating
old grants for further dispatch.

## Historical — Owner delegates technical execution before final audit

[Owner directive6625594194](https://github.com/tantdna2/SafeShift/pull/177#issuecomment-6625594194)
supersedes the pre-run source-review/Antigravity stop for this bounded technical
campaign. The separate versioned `OWNER_PREAUDIT_TECHNICAL_TRIAL_V1` mode verifies
the authentic Owner comment/body digest and fresh exact-source grant, plus the
immutable job1 finished zero-call digest. Only slot2/preflight and slot3/native
are eligible. Receipts explicitly retain INDEPENDENT_AUDIT=PENDING_POST_TRIAL and
RESEARCH_SCIENTIFIC_QUALIFICATION=NOT_ESTABLISHED; no earlier audit PASS is reused.
Final review/audit remain required before merge or scientific use.

Job1 remains ERROR/zero calls/1200 reserved seconds spent. Current work tests and
packages the delegated mode, then runs job2 and, only after verified COMPLETE
preflight, job3. RAM16GiB, exact grammar/checkpoint/C1/parser/HNLO/ordinal0 and
three-job/3600-reservation/one-load/one-generate ceilings remain unchanged.

## Historical — RAM repair and now-superseded pre-run audit gate

[Owner directive6625040124](https://github.com/tantdna2/SafeShift/pull/177#issuecomment-6625040124)
authorizes the same session/branch/PR to diagnose, repair and test the RAM issue,
refresh notebook/source hashes and seek one fresh source review + independent
audit gate before remaining jobs. Implementation isolates the synthetic processor
in a bounded CPU subprocess, observes cgroup/host/RSS before/after each relevant
stage and on failure, and restricts advisory clean-page reclaim to this scratch's
owned venv libraries. No global cache deletion, GC assumption or16GiB relaxation.
The final resource gate remains mandatory; low/missing evidence blocks native.

Job1 evidence, terminal zero-call ledger and1200 budget charge remain immutable.
No Job2/3, new execution permit, load or model call is created by this repair.
The next exact request/source/notebook hashes differ; prior HEAD review/audit
cannot authorize execution. Direct source review and independent audit must PASS
for the new HEAD. Tool discovery currently has no supported Antigravity audit
API/CLI: the installed desktop package has no documented headless audit command
or connected audit tool. Codex CPU validation is not an independent audit.
Complete review packet and exact availability evidence are recorded below when
finalized; no self-issued audit or inherited PASS is allowed.

RAM repair source/test commit `ab61368af74f60cd06659973969aa7645f93413e`:
Windows138 selected =131 PASS/7 Linux-only SKIP; Linux138 =128 PASS/10 native-only
SKIP; notebook4/4 PASS. All142 distinct selected tests covered, no final errors.
Actual CPU public-tokenizer processor child peaked486,920,192 bytes and exited;
parent RSS grew only212,992 bytes. This is CPU lifetime evidence, not Kaggle RAM
PASS. New request digest `0bf4d66ef3d95a2f65d9ced3e8527ea5ed251ff0e2414aa5066870be1b5a8a60`
binds changed runtime bytes while preserving exact original image identity.

[Review packet](research/evidence/internvl_v2_ram_6625040124/review-packet.json),
[validation](research/evidence/internvl_v2_ram_6625040124/validation.json),
[memory measurements](research/evidence/internvl_v2_ram_6625040124/cpu-memory.json),
[Job1 immutable-history replay](research/evidence/internvl_v2_ram_6625040124/history-replay.json),
[independent-audit access blocker](research/evidence/internvl_v2_ram_6625040124/audit-availability.json).
No Kaggle job/permit was issued in this repair; remaining budget2 jobs/2400
reserved physical-GPU seconds/one load/one generate remains intact. New source
review and independent audit are PENDING for the final HEAD. Inference remains
NOT_RUN, technical one-image SUCCESS has not been achieved.

## Historical — PR177 live job1 TECHNICAL_ERROR, zero native calls, 04/11/2026

[Owner autonomous delegation6624359404](https://github.com/tantdna2/SafeShift/pull/177#issuecomment-6624359404)
replaced the per-step human release workflow. Existing Codex session dispatched
the unchanged audited HEAD `cf54dc487deb87a937e5d2e700d695a2d461faad` using fresh
[mechanical job1 release6624618714](https://github.com/tantdna2/SafeShift/pull/177#issuecomment-6624618714),
after verifying ChatGPT review6622971708 and independent audit attestation6623259455.

Private [Kaggle job1](https://www.kaggle.com/code/nguynanhtn/safeshift-internvl-v2-6622148168-j1),
version1, is conclusively **ERROR / TECHNICAL_ERROR**. Setup EXITED0 in243.218s;
worker CHILD_FAILURE1 in106.370s. Checkpoint/source bytes, original ordinal0
metadata binding, pinned software/compiled ABI, physical2xT4/driver580.178.04,
GPU0 CUDA FP16 and synthetic tokenizer/grammar40 mask steps produced receipts.
The final pre-load RAM gate failed `HOST_OR_CGROUP_RAM` after processor checks.
Exact available RAM at failure was not recorded; it must not be invented.
Initial cgroup headroom was31,772,712,960 bytes, before worker checks19,979,001,856;
the required floor remains17,179,869,184 bytes (16GiB).

**One job submitted, zero load reservations, zero weights loaded, zero native
calls, zero TRAIN/TEST image reads.** Positive sealed start/end/log ledgers and
immutable GitHub `finished` record reconcile exactly. Global load/call permits
remain absent. ZIP CRC/member SHA256/sidecar PASS; archive SHA256
`52371fb757e2152e08da471d618b77817f11c269feb0ae5cc770c381a2c64bd3`.
The private archive/logs are preserved locally and in job1 Outputs; only
sanitized receipts are committed. No raw/tokens/logits/parser result exists
because no native call was made. HNLO remains null/N/A.

Budget charges1200 reserved physical-GPU seconds, no refund; slots2/3 were not
submitted. Account used quota was12074 whole seconds before dispatch and
12456.067 seconds after, stable in two terminal observations; before value was
floored by the audited inventory, so the difference has <1s quantization.
No contradiction was observed, but actual physical allocation and full provider
timeout overhead remain unverified. Read-only log reconnect budget exhausted
during silence; terminal reconciliation still completed and sealed zero-call
evidence. No duplicate push or permit write occurred.

**BLOCKED:** no demonstrated environmental correction can be applied through
the unchanged reviewed entrypoint. Speculatively repeating the same RAM failure
would spend another slot without a proven remedy. RAM diagnostics/reclamation
would require a runtime change, which this delegation expressly does not allow.
No source was patched and no second release/job was issued. Any future repair
must preserve the16GiB floor, all consumed ledger records and require appropriate
source review; this report does not grant another call or reset the campaign.

[Final verified report](research/evidence/internvl_v2_execution_6624359404/summary.json),
[environment](research/evidence/internvl_v2_execution_6624359404/environment.json),
[private custody hashes](research/evidence/internvl_v2_execution_6624359404/custody.json),
[quota observations](research/evidence/internvl_v2_execution_6624359404/quota.json).
This evidence/doc update moves PR HEAD after execution; old permits must never
be reused on the new HEAD. Draft PR177 remains open; no merge/full TRAIN/TEST.

## Historical — PR177 exact-release preparation before delegated job1

[Direct ChatGPT review6622648900](https://github.com/tantdna2/SafeShift/pull/177#issuecomment-6622648900)
rejected `dc6b67a93c89072a8adeed9a3d455b1f897736c5`: failed Kaggle jobs could
supply a preflight PASS, and cumulative GPU seconds were not enforced.
The same PR now repairs both gates. Positive outcomes require COMPLETE and
consistent successful worker/environment receipts; ERROR/CANCELLED retain the
internal status but are technical failure. GPU scheduling reserves600 wall
seconds x2 physical T4s per job, no refund, total1200/2400/3600 for slots1/2/3.
Missing or inconsistent budget/history evidence blocks. This is a conservative
server-timeout bound, not measured provider usage or a quota-delta estimate.
Runtime/notebook/scientific bytes are unchanged in this repair; only local
dispatch/reconciliation, tests and documentation change. New final HEAD must be
reviewed again, then independently audited, before any execution release.

Repair verification at `03a115dd6bc8a75193908d4718be1ed0f19fff3e`:
Windows125 =122 PASS/3 Linux-only SKIP; Linux125 =115 PASS/10 native-only SKIP;
notebook4/4 PASS. All129 distinct selected tests covered; eight new blocker
regressions PASS within34 campaign tests. No failures/errors, no full-repository
suite claim. [Blocker evidence](research/evidence/internvl_v2_repair_6622648900/blockers.json)
and [new review packet](research/evidence/internvl_v2_repair_6622648900/review-packet.json)
supersede the rejected checkpoint operationally. No runtime/notebook/request
hash change, Kaggle activity, weights, real image or private metadata access.

[Owner/ChatGPT directive 6622148168](https://github.com/tantdna2/SafeShift/pull/177#issuecomment-6622148168)
authorizes preparation of a separate one-image V2 technical campaign on the
existing `feat/internvl-grammar-v2-native` branch / Draft PR177. The next boundary
is **new committed HEAD review + independent Antigravity audit + a separate
exact job-specific release**. No Kaggle activity is authorized before that gate.
`REVIEWED_EXECUTION_GRANT=NOT_YET`; real preflight/weights/inference remain
**NOT_RUN / NOT VERIFIED**, scientific qualification false. No merge/full TRAIN/TEST.

Implemented: external HEAD/notebook/request/review binding; create-only GitHub
campaign/phase tag ledger; local official-SDK coordinator, bounded private
dispatch and terminal ZIP/log reconciliation. Three jobs total,600 server seconds/job
(within the1800s grant ceiling),
one cumulative load/call reservation, original TRAIN ordinal0 only. Explicit
zero-call sealed evidence and terminal ledger are required before any next job;
missing/ambiguous evidence never grants replay. Original metadata identity is
projected locally from the checksum-pinned master and prior InternVL sealed
archive without image access or importing predictions. C1/checkpoint/FP16/eager,
strict parser, grammar bytes, four labels and HNLO N/A remain unchanged.

[Current runbook and release schema](INTERNVL_V2_CAMPAIGN.md). CPU/notebook
receipts for this continuation are recorded separately from the initial PR177
snapshot below; neither is live Kaggle evidence or an independent audit.

Historical CPU evidence preceding the two rejected gates, runtime/test commit `7a890a9e96ebffdd04793159197bb90803340f3c`:
Windows117 selected =114 PASS/3 Linux-only SKIP; Linux117 =107 PASS/10 native-only
SKIP; notebook4/4 PASS. All121 distinct selected tests covered; no final failures
or errors. [Review packet and exact request](research/evidence/internvl_v2_campaign/review-packet.json)
and [validation/file hashes](research/evidence/internvl_v2_campaign/validation.json)
are sanitized. No Kaggle API/job or remote ledger mutation occurred. The next
release must name the final pushed PR HEAD; the embedded runtime commit alone
is not an execution approval.

## Historical PR177 snapshot — initial CPU-only implementation

PR #176 **MERGED / hậu merge PASS**, main/base
`4578c175e0011783c3573d0003fc5341eaf3ef72`, đã đối chiếu GitHub live với
[bàn giao ChatGPT](https://github.com/tantdna2/SafeShift/pull/176#issuecomment-6621575815).
Nhánh mới `feat/internvl-grammar-v2-native` triển khai native capture/controller,
preflight và notebook trong **một Draft PR**; chưa audit hoặc được phép merge.
[Runbook V2](INTERNVL_GRAMMAR_V2_RUNTIME.md) ghi lệnh tái lập, receipts và giới hạn.
Descriptor/grammar #176 giữ nguyên bytes đã duyệt. Đường mới label-only/HNLO N/A,
series kỹ thuật riêng, không import kết quả InternVL lịch sử. Native entrypoints
vẫn code-fenced; không flag/JSON approval nào tự mở quyền. Không Kaggle/GPU,
weights, ảnh TRAIN/TEST hoặc private raw trong task này.

CPU nghiệm thu tại `110ec3f08bdfbe7ca880bff7cc038dcef0ad9a5a`:
Windows native **88 PASS/3 Linux-only SKIP**, Linux stdlib **81 PASS/10 native-only
SKIP** (91 tests mỗi môi trường); notebook **4/4 PASS**. Tổng95 test khác nhau
đều được thực thi PASS trên ít nhất một môi trường, không failure/error; không
claim full-repository suite hoặc CI/audit độc lập. Notebook nhúng runtime
`01256505ecf4597d1eea4dd4d97325e98ee766cf`, bytes bằng runtime đã kiểm.
[Receipts](research/evidence/internvl_v2_native/validation.json) giữ source/test/
notebook hashes, command/environment và các lần CPU lỗi trước sửa. Native
processor/image packing/generation dùng ảnh và logits tổng hợp; weights thật,
Kaggle preflight, inference/quality vẫn **NOT_RUN / NOT VERIFIED**.

## APPROVED METHOD — Owner phê duyệt khoa học grammar V2, PR #176 merged

**OWNER_PROJECT_METHOD_APPROVED:** Owner đã duyệt grammar V2 cho InternVL3.5
như một phương pháp **label-only có series riêng, HNLO N/A**, đồng thời chấp
nhận phân tích nhãn giữa ba hệ thống có chính sách sinh khác nhau (không coi
HNLO tương đương). Nguồn [quyết định Owner trên PR #176](https://github.com/tantdna2/SafeShift/pull/176#issuecomment-6621440702)
và mục append-only
[DEC-20261104-OWNER-APPROVE-INTERNVL-GRAMMAR-V2-LABEL-ONLY](research/DECISIONS.md#dec-20261104-owner-approve-internvl-grammar-v2-label-only).
Phê duyệt này chỉ ở phạm vi phương pháp khoa học của dự án, **không cấp quyền
Kaggle/GPU/inference/full TRAIN/TEST hoặc activation production**.
[Scientific dossier](research/INTERNVL_GRAMMAR_SCIENCE_V1.md) and
[versioned descriptor](../configs/grammar/internvl35_v2.json) define the exact
four-label JSON method, proof/counterexample for HNLO, evidence limits and
three-model comparison. Same-prefix mask cancellation does not establish
equivalence after a forced prefix. No replacement numeric score is activated.

PR #175 is **MERGED / technical Issue173 COMPLETE**, merge/main verified at
`5ff62212434034f29123e266377f041641c09302`; see
[ChatGPT post-merge verification and task handoff](https://github.com/tantdna2/SafeShift/pull/175#issuecomment-6620752693).
Its previous OPEN/DRAFT/audit-pending statements below are historical snapshots.
Original smoke Qwen1/InternVL1/Mini1 is execution coverage; InternVL v5 remains
INVALID, Mini stays label-only. No more original smoke calls are authorized.

The new branch `feat/internvl-grammar-science-v1` implements an isolated proposed
callback/CPU trace verifier, with synthetic tests and inherited receipt checks.
C1/parser/HNLO/production adapters, old raw/attempts and notebooks remain unchanged.
No new Kaggle/model calls, TRAIN/TEST or private raw reads. No three-model HNLO
comparison is available under the proposal. Future label comparisons require
exact new series on the same3763 IDs, full status accounting and O2–O6 approval;
no selected-INVALID repair or pooling of old successes with grammar outputs.

PR #176 đã được ChatGPT review trực tiếp và Antigravity audit PASS cho phạm vi
đề xuất; Owner tiếp đó phê duyệt phương pháp qua quyết định dẫn ở trên.
Chỉ phần hồ sơ quyết định/trạng thái được bổ sung sau audit, không đổi mã,
config hoặc tests đã kiểm. PR #176 đã **MERGED và được ChatGPT xác minh hậu merge**
tại SHA dẫn trên; ghi chú OPEN/DRAFT trước đây đã hết hiệu lực. Phần tích hợp V2
đang được kiểm trong PR mới, chưa activation production hoặc chạy mô hình V2 thật;
các cổng O2–O6, GT/TEST và full TRAIN tiếp tục đóng.

Verification at implementation `cfeaadefcb31c2bb29b4e59d232aa2a3ef52d702`:
**58/58 CPU tests PASS** on Windows and Linux, zero skips/errors; pinned native
tokenizer/Transformers processor **8/8 scripted traces (80 steps) PASS** plus tie
rule. Four9-token paths match PR175's digest; decision position7 has four distinct
tokens, followed by canonical suffix/EOS. This is CPU software evidence, not
V2 live-model verification. [Receipts and reproduction](research/INTERNVL_GRAMMAR_SCIENCE_V1.md#reproduction-and-audit).

## HISTORICAL — Mini original TRAIN smoke SUCCESS; handoff 04/11/2026

Under [Owner6602848993](https://github.com/tantdna2/SafeShift/pull/175#issuecomment-6602848993)
and [new-session handoff6603028889](https://github.com/tantdna2/SafeShift/pull/175#issuecomment-6603028889),
the remaining MiniCPM-V-4 original TRAIN ordinal0 smoke completed **SUCCESS**.
[Private Kaggle v3](https://www.kaggle.com/code/nguynanhtn/safeshift-issue173-minicpm-original-train-once-v3),
kernel142510493/version1, is **COMPLETE**: **one new job, one model load, one native
TRAIN call**. The shared campaign call slot is consumed; no v4/v5 submission.
Original smoke accounting is now Qwen1/InternVL1/Mini1. InternVL's historical
INVALID remains unchanged; this is execution coverage, not three valid labels.

Executed clean source HEAD `140f6d895a4f9acdf5a83f8c60391441c59f2ac2`;
embedded runtime `171b1b1d369368232d29eeb1aa49750ac8bc6292`.
[Terminal verification](research/evidence/issue173/mini-once/execution-v3.json)
binds source, notebook, all seven dispatch/campaign records, raw/parser and
resources. ZIP SHA256
`d3174b858e734e8de748cacb15ae7ef6fb43365cc34b3f52b6fb1f1d99f6d6da`;
59 members, 58 payload hashes, sidecar and CRC verified. Private raw SHA256
`b72a21a2c30b9ac2716fd697ed8e101d2214b87ce8c00db6b02e13236323e123`.
Raw was saved before strict parsing; all11 captured steps were finite and matched
native greedy IDs. Recorded worker tokenizer replay PASS. HNLO remains **N/A,
LABEL_ONLY_OWNER_DECISION**. No scientific quality or accuracy claim.

Transport now retains sanitized exceptions, handles short/partial/heartbeat/log
replay events, and allows at most four read-only connections in one coordinator.
V3 actually recovered three idle read timeouts and issued launch/load/call once.
After the final EOF preceded Kaggle's terminal-status update, the stream budget
was exhausted; that error is retained. The existing read-only terminal fallback
then confirmed COMPLETE, downloaded and verified the SUCCESS archive, and created
the finished record. No coordinator restart, manual permit or resubmission.
V2's missing original exception remains UNKNOWN, not retroactively inferred.

Pre-load available RAM24,390,733,824B; peak GPU0 allocation9,736,494,592B;
two physical T4s, GPU1 unused for inference, final reserved quota0. Actual native
generation3.425s; setup192.244s/native child140.750s include preparation and waits.
C1/checkpoint/revision/FP16/eager/FP32 resampler/ordinal0 and strict parser remain
locked. All v2 records and nine historical smoke/diagnostic archives are retained.

Final Linux CPU suite:102 PASS/1 SDK-only skip out of103; official SDK parser
separately passed in the installed Windows environment. UTF-8 subprocess and
terminal EOF/status-race regressions pass. [CPU receipt](research/evidence/issue173/mini-once/transport-v3-final-cpu.json).
Two earlier local admission failures (HTTP403 and Windows UTF-8 decoding) occurred
before any reservation/submission; their receipts remain alongside v3 evidence.

**Engineering outcome complete; PR175 subsequently MERGED and verified.**
The original pre-merge review/audit hold was superseded by the linked04/11
post-merge handoff. No more Mini calls, full TRAIN or TEST. The separate grammar
science task is now authorized only within the CURRENT scope above.

## HISTORICAL — approved Mini Kaggle job failed before model load, 03/11/2026

[Release6600633032](https://github.com/tantdna2/SafeShift/pull/175#issuecomment-6600633032)
was executed once at approved clean HEAD
`ff749ec7b61b59f909e2380455e012bec84f30ec`. The real private Kaggle job
`nguynanhtn/safeshift-issue173-minicpm-original-train-once-v2`, kernel142487590,
version1, was submitted and terminated **ERROR / TECHNICAL_ERROR**. This is
an actual job result, but **TRAIN inference NOT_RUN: zero loads and zero calls**.

The local coordinator stopped with `LIVE_LOG_TRANSPORT_ERROR_NO_RETRY` after
issuing the launch permit. Its stream exception details were not retained, so
the underlying transport cause remains UNKNOWN. The native worker passed its
environment gates, then timed out after150 seconds waiting for the load permit
(`REMOTE_PERMIT_TIMEOUT_NO_RETRY`). No load reservation or model backend was
reached. Pre-load available RAM24,405,426,176B exceeded the unchanged17,179,869,184B
floor; no OOM was recorded. This is not evidence of a RAM/checkpoint/model defect.

[Verified terminal receipt](research/evidence/issue173/mini-once/execution-6600633032.json)
binds the exact source/grant, archive, all34 payload hashes, resources and counters.
ZIP SHA256 `06ed278b2e9973c6186695c6a8327d4522fa9e02b010baac2cd90484b100e03e`.
The ZIP and logs remain private; no model raw exists because no model was called.
Submission/submitted/launch records remain immutable; load/call/finished records
are absent. No coordinator restart, second push or manual permit was performed.

Original smoke remains **Qwen1/InternVL1/Mini0 =2/3**; all five old attempts and
four diagnostic archives (4loads/5calls) are preserved. GPU quota observed delta
349.906 platform seconds, final reserved0. No fresh171/TEST/scientific change.
The unused model call does **not** authorize another submission: the explicit
post-submission no-retry rule applies. Stop at Draft PR175 for ChatGPT review;
no successful TRAIN inference, independent audit or merge is claimed.

This update changes only documentation/evidence. ZIP/sidecar/member checksums,
source/grant bindings, submitted code equality and terminal ledger reconciliation
PASS. Prior Linux90/90 Issue173,55/55 fulltrain and34/34 stage-fix receipts retain
their recorded source snapshots; no redundant CPU or model tests were rerun.

## HISTORICAL — approved Mini invocation failed before submission, 03/11/2026

[Exact release6599953246](https://github.com/tantdna2/SafeShift/pull/175#issuecomment-6599953246)
was invoked **once** at approved clean HEADf983fdb. All pre-submit admission
checks passed, then `stage.mkdir(exist_ok=False)` raised `FileNotFoundError`
because the prescribed stage's parent directory was absent. This is an operator
program defect, not a model, checkpoint, data or RAM failure.

**Kaggle submissions0 / loads0 / native calls0.** Read-only reconciliation after
the failure confirms target job absent across157 owned jobs, all11 existing
Input/Output jobs COMPLETE/version1, all six remote dispatch records absent,
quota reserved0. Original smoke remains Qwen1/InternVL1/Mini0 =2/3. No job output
ZIP exists because no job started. [Failure receipt](research/evidence/issue173/mini-once/operator-6599953246-pre-submit-error.json).

The local submitter now creates missing parent directories while preserving
exclusive creation of the final stage (`parents=True, exist_ok=False`). The
regression reproduces the original failure, then checks successful staging and
no resubmission after an uncertain push. Embedded runtime/notebook and every
scientific/model/history lock remain unchanged. **No automatic retry occurred.**
The grant specified one invocation at exact HEADf983fdb; execution of the revised
HEAD requires a new exact Owner/ChatGPT release. Stop at the same Draft PR175;
no merge or future grammar work.

Fix verification: **34/34 Mini-only Linux CPU tests PASS**, zero skips/errors,
at sourcef21e7c5; [receipt](research/evidence/issue173/mini-once/cpu-linux-submit-stage-fix.json).
The earlier90/90 Issue173 and55/55 fulltrain receipts remain historical; unchanged
model/runtime code was not requalified. No native or Kaggle retry was performed.

## HISTORICAL — PR175 Mini-only executable prepared for exact source review, 03/11/2026

[Owner/ChatGPT directive6598989252](https://github.com/tantdna2/SafeShift/pull/175#issuecomment-6598989252).
Same session, branch `verify/issue173-real-checkpoints`, Draft PR175; no new PR.
[Executable/run contract](ISSUE173_DIAGNOSTICS.md#mini-only-operator-contract-for-the-exact-review).

New `minicpm173_train_once.py` + builder/notebook + local submission coordinator
implement the remaining original ordinal0 path. The unchanged Mini adapter owns
real weight loading, C1/FP16/eager/FP32 resampler and raw generation; the new
parent/children enforce bounded setup/native stages, resources, original custody,
one load/call, raw-before-strict-parser and error/partial ZIP/SHA export. Mini
remains label-only; no fresh171 enrollment or scientific result pooling.

Replay exclusion uses durable create-only submission/launch/load/call records
on the same PR branch, issued by the local coordinator for fresh process nonces
observed in the exact private Kaggle version's logs. VM readers hold no uploaded
credentials. Duplicate/unknown submission, new VM/process, conflicting nonce,
missing history or transport failure cannot automatically retry. Old Qwen,
InternVL, v5, diagnostic and review-only routes remain closed and unchanged.

Read-only reconciliation: five exact original archives preserved, consumed
**Qwen1/InternVL1/Mini0 = 2/3**; four diagnostics remain4loads/5calls, separate.
Existing Kaggle Inputs/Outputs are COMPLETE/version1, new job absent, quota
reserved0 at the recorded check. No new Kaggle job, model load or inference in
this implementation pass. Earlier RAM/weights/data/software PASS evidence is
reused; actual next-VM admission gates remain mandatory.

**STOP FOR EXACT REVIEW:** execution requires a new Owner/ChatGPT PR175 approval
bound to reviewed HEAD, embedded runtime, notebook hash, fixed Mini job/version,
expiry and max1 load/call. No approval exists yet. The prepared path is CPU
validated, **not live TRAIN verified**. Live log/remote-permit integration and the
last TRAIN outcome remain NOT_RUN. No model calls occur merely by publishing it.
Independent audit/merge remain separate. InternVL grammar work starts only in a
future session after Mini completion and authorized, verified PR175 merge.

Validation: **90/90 Linux Issue173 PASS** at code snapshot
`40a7b400825cb28e01fbce601373cada32078770` (34 Mini-only tests);
**55/55 Linux fulltrain PASS** at40fcf82 with identical shared source manifest.
No skips/errors. Exact embedded runtimebf6fbe2; deterministic notebook +82-file
source/compile checks and isolated CPU missing-review gate PASS. Full positive
flow is CPU synthetic, not real TRAIN inference. [Six receipts and hashes](research/evidence/issue173/mini-once/).

## HISTORICAL — PR175 final InternVL format recommendation, 03/11/2026

[Final Owner/ChatGPT directive6598354864](https://github.com/tantdna2/SafeShift/pull/175#issuecomment-6598354864),
same branch/session/Draft PR175. [Decision and sources](ISSUE173_DIAGNOSTICS.md#final-format-recommendation--03112026).

**KHUYẾN NGHỊ: KHÔNG NÊN ÁP DỤNG thay đổi sang P2.1 hoặc grammar lúc này.**
**PHƯƠNG ÁN ĐƯỢC CHỌN: giữ C1 / parser JSON thuần đã khóa cho InternVL3.5.**
Historical P2.1 is a strict, versioned shared acceptance policy for historical
InternVL3-2B-hf, not proof of current InternVL3.5 HNLO equivalence or authority
for fresh171. It avoids changing generation but changes INVALID/support, and
accepting fences alone cannot align current HNLO's complete bare-JSON token
continuations. Grammar changes generation and fails the existing no-processor
HNLO contract. Neither has sufficient scientific evidence for adoption now.

HNLO remains qualified only per existing replay rules; v5 INVALID/HNLO unavailable
is preserved. MiniCPM remains label-only/HNLO N/A. Current Qwen already retains
its historical P2.1 exception: keeping C1 does not imply identical acceptance or
validated three-model score comparability. No scientific improvement is inferred
from synthetic format SUCCESS or projected onto the same3,763 TRAIN images.

One bounded CPU synthetic suite **5/5 PASS**, zero model calls; no Kaggle, private
raw, TEST or additional inference in this decision pass. Only docs/test/receipt
added; official parser/prompt/generation/HNLO/source locks unchanged. No historical
result revised and no remaining MiniCPM TRAIN call consumed. Smoke remains2/3.

**Next action:** ChatGPT reviews the recommendation to retain the frozen method
in PR175. Any later P2.1/grammar adoption requires explicit versioned scientific
approval, comparability and HNLO terms; no further generic investigation requested.
Full TRAIN, MiniCPM's remaining call, audit and merge are not released. Earlier
sections below are historical snapshots, not new execution instructions.

## HISTORICAL — PR175 model diagnostics completed, 03/11/2026

[Owner/ChatGPT directive6592812806](https://github.com/tantdna2/SafeShift/pull/175#issuecomment-6592812806),
same session/branch/Draft PR175. [Complete dossier](ISSUE173_DIAGNOSTICS.md),
[sealed cumulative ledger](../configs/issue173/diagnostic_custody.json).

**InternVL: real native strict JSON demonstrated.** Unchanged C1 baseline and
PROPOSED reminder both pass on synthetic gray (no causal improvement claim).
A separate canonical JSON grammar passes real pinned native generation on a
procedural scene, with actual PrefixConstrainedLogitsProcessor and no response
cleanup/prefill. Grammar changes generation: scientific adoption remains
**BLOCKED_REQUIRES_SCIENTIFIC_DECISION**. Original v5 INVALID/raw/unavailable HNLO
is unchanged; no historical TRAIN call repeated.

**MiniCPM: actual pinned weights load and inference PASS on synthetic scene.**
Original C1/greedy/FP16/eager/FP32 resampler/label-only preserved. Earlier gray
input produced a descriptive noncanonical value: INVALID preserved, no OOM or
capture error. Fresh scene job loads once/calls once and generates valid canonical
JSON; pre-load RAM24,335,233,024B exceeds unchanged16GiB floor; peak allocated
VRAM8,391,736,320B. This proves technical execution, not TRAIN-wide validity.

Four diagnostic jobs COMPLETE,4loads/5calls, zero original TRAIN calls; all raw,
failures and five original ZIPs preserved. Original smoke still Qwen1/InternVL1/
Mini0 =2/3. All four diagnostic current notebooks/CLI/worker/builder terminal;
exact historical executable source/notebooks remain immutable. Production and
fresh171 fences/scientific contracts untouched. Prepared Mini-only original
ordinal0 TRAIN code and notebook remain **REVIEW HOLD before I/O**; direct ChatGPT
review of exact dispatch/cumulative ledger is required before the final call.
No merge, no Antigravity audit claim. Earlier sections below are historical.


## CURRENT — PR175 review repair, 03/11/2026

[ChatGPT CHANGES_REQUIRED6584783261](https://github.com/tantdna2/SafeShift/pull/175#issuecomment-6584783261),
same session/branch `verify/issue173-real-checkpoints` and Draft PR175.
[Review repair dossier](ISSUE173_REVIEW_REPAIR.md): current smoke notebook/code
are permanently terminal after v5, including direct launch/worker/factory/CLI
on empty fresh-VM paths. Original v5 source/notebook hashes and all five attempts
remain immutable; Qwen/InternVL consumed1 each, MiniCPM0. No replay has occurred.

Saved InternVL diagnosis proves the output fence was generated natively, not
introduced by decode/template/capture;14 argmax IDs/EOS, exact C1/config/source
and independent decode match. Strict INVALID and HNLO unavailable are preserved;
no prompt/parser/generation/preprocessing change or InternVL rerun is authorized.

MiniCPM has a separate mini-only review-hold identity and complete five-attempt
custody admission. Native launch/worker remain hard BLOCKED_PENDING_CHATGPT_REVIEW.
Fresh MiniCPM-only no-inference Kaggle preflight COMPLETE/PASS, source3fd0b8a:
actual pinned software/processor/synthetic packing/CUDA FP16, complete31,776-file
owned scan, no deletions, no surviving child. Before weights24,321,982,464 bytes
available versus unchanged17,179,869,184-byte floor. Named cgroup file/anon/RSS
stages and555 observations in [new RAM evidence](research/evidence/issue173/review/minicpm-only-ram-preflight.json).
Weights/load/inference NOT_RUN;0 new calls; total remains2/3. The unused MiniCPM
call remains hard BLOCKED until ChatGPT's direct anti-replay/resource review.
Linux snapshot1c40ff8: Issue17341/41 +fulltrain55/55 PASS, no skips/errors.
All five original attempts and v5 submitted notebook bytes rehashed unchanged.
No unused call will be consumed before direct review. Merge/audit remain unapproved. Prior handoff below is a
historical snapshot; its active v5 executable route is superseded by the terminal
fence, not by deletion or rewriting of the actual historical evidence.

## CURRENT — Issue #173 continuation: actual TRAIN/checkpoint bytes, updated03/11/2026

**DRAFT REVIEW HANDOFF: RIGHTS/TRAIN3763/ALL8 SHARDS VERIFIED; QWEN INFERENCE
PASS, INTERNVL INFERENCE VERIFIED WITH INVALID, MINICPM RAM BLOCKED; 2/3 CALLS.** New session/worktree from
verified main `33e9f3cc4daf00c37a31b2347c143444d6add0bb` (PR174 merged).
[Owner continuation](https://github.com/tantdna2/SafeShift/issues/173#issuecomment-6580770922),
one branch `verify/issue173-real-checkpoints`, [Draft PR #175](https://github.com/tantdna2/SafeShift/pull/175), no merge.
[Runbook and actual evidence](KAGGLE_CHECKPOINTS_173.md): original master SHA,
all3763 original TRAIN JPG hashes/order/mapping,0 missing/changed/duplicate;
Qwen4, InternVL2, MiniCPM2 shards with streamed size/SHA256, exact source/marker/
index and bounded safetensors header/tensor checks on existing Kaggle Inputs.
CPU notebook version1 COMPLETE; ZIP/sidecars/CRC/member hashes verified locally.
No dataset/weights downloaded or copied; no GPU/model load/inference in that job.

Public CC BY4.0 declaration rechecked at the exact original dataset revision,
combined with historical rights evidence and Owner's current confirmation;
no redundant blanket confirmation requested. Private projection/seal remains
outside Git. PR174 pinned software evidence and offline Qwen archive are reused.
Dedicated smoke is separate from fresh171. All5 attempt ZIPs/sidecars/CRC/member
hashes checked; no model called twice. Qwen v2/sourceae5b488: actual weights,
one native call, strict SUCCESS, HNLO_VALIDATED. InternVL v5/source1e744d9:
actual weights, one native call, strict INVALID preserved, HNLO unavailable
(NO_VALID_GENERATED_LABEL). MiniCPM: checkpoint PASS, pinned setup/software/decode
PASS, then available-RAM gate BLOCKED before load/CUDA/call; last measured
13,950,664,704 bytes versus unchanged17,179,869,184-byte floor. Advisory scan
reached its50,000-file bound; no full-reclamation claim. Exact value at the
later failing imported worker is unrecorded. No MiniCPM inference PASS/fit claim.

The same branch fixes owned setup-cache retention, exclusive-log collision,
and actual NVML loader isolation. Original shared runtime files and six PREP
notebooks remain byte-identical to BASE. Final isolated driver binding is
smoke-local, with no Python LD path change and all ABI/driver/CUDA/RAM gates
retained. All failures/INVALID and private source/image/raw custody remain.
Final runtime1e744d9: Linux39/39 Issue173 +55/55 fulltrain tests PASS; earlier
FAIL/partial receipts retained. [Final per-model evidence](research/evidence/issue173/final-native-evidence.json).
All Kaggle jobs terminal, GPU reserved0; no additional job is running.
MiniCPM remains BLOCKED and needs separately reviewed resource-lifecycle or
single-model-VM verification before its unused call can be considered. No
further automatic attempts or full TRAIN authorized. Existing model/source/config/parser/HNLO locks,
production fences and scientific decisions remain unchanged. O2–O6/full TRAIN,
TEST, scientific selection/pooling and independent review/audit remain separate.

The following PR174 section is preserved as the earlier snapshot; its outstanding
TRAIN/checkpoint byte verification is superseded only by this bounded evidence.

## CURRENT — Issue #173: bounded live Kaggle verification, 02/11/2026

**KAGGLE CONNECTED; THREE PINNED SOFTWARE/PROCESSOR AND CUDA TENSOR CHECKS PASS;
SMOKE/FULL TRAIN BLOCKED.** [Issue173](https://github.com/tantdna2/SafeShift/issues/173),
base `50d0c910319a6e93354a3d27887418aeb320709f`, branch
`feat/issue173-kaggle-preflight`; [Draft PR #174](https://github.com/tantdna2/SafeShift/pull/174), no merge.
[Runbook and evidence](KAGGLE_PREFLIGHT_173.md) record the actual no-Input Kaggle
environment run and first public-software preflight. InternVL3.5 and MiniCPM
passed pinned CPU software/native processor/meta checks and isolated-worker
CUDA FP16 tensor checks. Qwen built CPython3.12.13/zlib1.2.11 and resolved 48
Linux dependencies, then stopped on an incomplete public download host list.
The exact candidate URLs/versions/hashes were sealed and the official hosts
admitted with negative tests. Version 2 passed all three models' setup/CPU/GPU
tensor stages on source `e192fea82c02061dc6dbd1ae0f7ca59b9f1ae2f1`:
Qwen offline 48-wheel install, pip check, exact installed/source/native ABI and
28/28 tokenizer cases with the actual processor PASS, CUDA12.8 on both T4s.
Both peers passed again on isolated CPython3.11.9/cu124, eight synthetic shapes
and GPU0 tensors. Kaggle version 2 is **COMPLETE**. Evidence ZIP/SHA256 and the
4.21 GB public-software bundle were downloaded and verified locally: exact
51 members, all 48 wheels, both build sources and marker hashes match.
Linux CPU snapshot: 604 run, 563 PASS/41 SKIP; Issue173 focused 8/8 PASS.

These checks load no checkpoint or real image and perform no model inference:
**0/3 calls consumed**. Existing model/config/source locks, strict C1, MiniCPM
FP32 resampler/label-only, Qwen semantics and all three `fresh171-*` series are
unchanged. Original TRAIN/cloud rights/custody, approved Input/checkpoint seals
and model-load/fit/inference remain unverified; no production fence is removed.
O2–O6 and scientific qualification remain separate. ChatGPT direct review and
independent Antigravity audit are required before separately authorized merge.

The Issue171 section below is the preserved preparation snapshot, superseded
only for the bounded technical Kaggle scope explicitly authorized by Issue173.

## CURRENT - Issue #171: fresh full TRAIN, 02/11/2026

**OWNER_FRESH_FULLTRAIN_ONLY; REVISED CPU CHECKS PASS; LIVE RELEASE BLOCKED.**
[Issue #171](https://github.com/tantdna2/SafeShift/issues/171), branch
`feat/issue171-fresh-fulltrain`, BASE `1acb3ef7c0deadbbde7da0b1c63b71296e3950e5`.
First commit: documents only. [Decision](research/DECISIONS.md#dec-20261102-owner-fresh-fulltrain-only)
requires one new series per candidate on the same 3,763 TRAIN IDs/order/image
SHA, without historical predictions/completions. 11,289 planned initial calls
have not been executed. O2 comparability/science, O3 final roster, O4 custody/
rights, O5 caps and O6 grant remain PENDING/BLOCKED. CPU/notebook preparation
is authorized; GPU/inference/TEST/private raw are not. ChatGPT review and
independent Antigravity audit precede separately authorized merge.
The Issue169 section below is preserved as a historical snapshot.

Fresh implementation/release matrix: [Issue171 runbook](FRESH_FULLTRAIN_171.md).
The separate source package reuses planner/controller/native peer adapters and
raw custody, adds three fresh series, rejects foreign history/unreconciled
reservations, and prepares six exact-source notebooks. The follow-up to
[ChatGPT FAIL review6572757952](https://github.com/tantdna2/SafeShift/pull/172#issuecomment-6572757952)
adds an offline Qwen native adapter, exact public source/checkpoint inventory,
original V4 P2.1/raw HNLO function bodies and CPU tokenizer28-case evidence.
Qwen retains two-GPU/max32/SDPA; peer strict C1 and MiniCPM label-only are unchanged.
The fresh admission/setup/CPU/GPU/native composition now has isolated provisioning
and Linux process-group deadlines/parent-death control. All public routes remain
fenced. Pinned-native/live execution is not verified. Original
private3763 projection and image custody are NOT_VERIFIED. O2–O6/B1–B6/G0–G6
are explicitly listed in the runbook. [Draft PR #172](https://github.com/tantdna2/SafeShift/pull/172)
contains [revised CPU evidence and limits](research/evidence/issue171/review2/README.md).
Full Linux and focused Windows checks both ran from immutable final source/
notebook/test snapshot `a3264770138525d2d3e4acd760bd516df9f21d6c`:
Linux 597 run, 556 PASS / 41 SKIP / 0 FAIL / 0 ERROR;
Windows 55 run, 50 PASS / 5 SKIP / 0 FAIL / 0 ERROR.
All five Linux process-control tests ran there; Windows skips them. Native
opt-ins remain disabled and their skips explicit. Public Qwen tokenizer T1 is
28/28 PASS on host CPU, not a target processor/runtime qualification.
The [first submission's evidence](research/evidence/issue171/README.md), including
the old Linux full FAIL and 7/7 targeted correction, remains intact. New receipts
record a separate complete rerun, not a relabeling. Runtime payload is
`70825d24ad4e18877321f7134f773e592e051ff8`; subsequent evidence/docs do not alter
the tested code/notebooks. The six notebooks are non-consuming preparation/
diagnostic artifacts, not production-ready notebooks. Qwen's complete sealed
cp312 wheelhouse is not supplied; CPython/zlib build, pinned native ABI/processor
checks, original private custody, actual Kaggle/model-fit/load/inference/export
and release authority remain BLOCKED/NOT_VERIFIED for the reasons in the runbook.
ChatGPT's review FAIL at `542e4dd` is historical; only fresh external review can
change it. No Antigravity audit or merge permission is claimed. No historical
notebooks, parser/HNLO, source/checkpoint or science contracts were changed.
No inference, GPU, TEST or private artifacts accessed.


## CURRENT — Issue #169: hồ sơ nguồn full TRAIN, 02/11/2026

**DOCUMENTATION DONE FOR DRAFT REVIEW; SCIENCE/AUTHORITY PENDING; EXECUTION BLOCKED.**
[Issue169](https://github.com/tantdna2/SafeShift/issues/169), branch mới duy nhất
`docs/issue169-fulltrain-source-decision`, BASE
`afc932b2a43cf829db12f53d6ac3d578c6123eec`.
GitHub xác nhận [PR168 MERGED/hậu merge PASS](https://github.com/tantdna2/SafeShift/pull/168#issuecomment-6570735120);
snapshot #167 và các chỉ thị tiếp tục branch cũ bên dưới được giữ làm lịch sử,
không còn là task đang làm. Engineering #167 chỉ CPU synthetic, chưa native release.

[T4 successor v2](research/T4_O2_SELECTION_DOSSIER_20261101.md#issue169-successor-full-train)
là **PROPOSED_FOR_OWNER_REVIEW**: bốn Qwen V4 ORIGINAL; đúng InternVL3.5
official RECOVERY; MiniCPM FP32 INITIAL label-only. Giữ3539/1/223 Qwen,
135/25 InternVL và155/5 MiniCPM; peers còn3603 ngoài pilot. HNLO MiniCPM0/155.
Chung đích3763 TRAIN, kế thừa có điều kiện, resume chỉ pending, repair gắn
failed-outcome/diagnosis/fix/regression, rerun series mới; original bất biến.
Không pooling hoặc chọn output theo metric, không bịa legacy series/config.

**O1 hướng Owner đã chọn; học vụ còn PENDING. O2–O6 chưa được phê duyệt.**
Ma trận hiện hành trong T4 nối L1–L4/B1–B6: còn exact selection/comparability,
Qwen legacy representation, peer report seals/InternVL ancestor graph, paired
ledger và projection3763/custody/rights, final roles, budget/stop/precision,
per-run grant và final-source G0–G6. Không quay lại bốn peers, tuyển thứ tư,
đổi nhãn/parser/HNLO/metric; E1–E5 là yêu cầu thiết kế, chưa kết quả xác nhận.

[Kiểm chứng/reproduction](research/evidence/issue169_source_checks.md): chỉ
metadata tracked, hashes/identity/counts, links/privacy và bảo toàn snapshots;
không mở HANDOFF local/ảnh/GT/raw/TEST hoặc chạy model/Kaggle/GPU. Full unit/
native tests NOT_RUN vì chỉ sửa docs; không dùng kết quả #167 làm checks mới.
Một Draft PR rồi dừng cho ChatGPT review GitHub và quyết định audit độc lập
Antigravity trước quyền merge riêng. Sau đủ decisions/chứng từ mới giao task
native fulltrain/history bridge/preflight; chưa mở task phụ hoặc quyền chạy.

## Issue #167 — CPU full TRAIN readiness/repair implementation, 02/11/2026

Cùng branch `thesis/fulltrain-3763-repair-20261102`, kế thừa commit tài liệu
`ff64958c22684e8713b428b439521f8f3cb1222a` trên BASE
`0295172783dcf82426923d1af621dde9db8ed42c`.
[Runbook/API](FULLTRAIN_REPAIR_167.md): kiểm exact3763 IDs/order/hash chung,
phân loại lỗi và repair theo outcome/fix/regression hashes, resume/rerun riêng,
version/series fence, append-only raw/attempt/checkpoint/ZIP và history custody.
Tái dùng engine/Store/parser/archive/lease; không đổi recovery160 cũ.

**CPU synthetic implementation; REAL EXECUTION BLOCKED, NOT VERIFIED.**
Controller chỉ nhận synthetic byte fixtures; notebook preparation xuất release
receipt BLOCKED, không đọc Input/provision/GPU. Chưa mở fulltrain native release
hoặc legacy Qwen mapping/import thật. G0/O2/O3/O4/O5/O6 còn thiếu; G2/G4/G5/G6
chưa có bằng chứng final runtime. MiniCPM label-only, không mở HNLO. Không thay
dataset/split/nhãn/metric/protocol/final roster hoặc claim3763 SUCCESS.

27 tests mới PASS (24 planner/journal/preflight +3 notebook/CLI).
Windows focused54:50 PASS/4 SKIP. Linux snapshot cố định542:500 PASS/41 SKIP,
1 lỗi setup do test Phi cần thư mục ignored trống; đúng test đó chạy lại PASS
trên cùng source. Không gọi full invocation là PASS. [Receipt, hashes và giới
hạn](research/evidence/issue167_cpu_validation.md) ghi cả các lượt FAIL/harness.
Không chạy Kaggle/GPU/inference/TEST hoặc
private data. Một Draft PR cho ChatGPT kiểm GitHub và audit độc lập trước
merge được cấp quyền riêng; không tự gọi audit PASS hay merge.

Mục CURRENT OWNER SCOPE bên dưới là snapshot document-first, đã được phần
implementation này nối tiếp; không còn là chỉ thị mở task/branch tài liệu mới.

## CURRENT OWNER SCOPE — Khóa luận: full TRAIN 3.763 và sửa lỗi (02/11/2026)

[Issue #167](https://github.com/tantdna2/SafeShift/issues/167) và [DEC-20261102-OWNER-THESIS-FULLTRAIN-REPAIR](research/DECISIONS.md#dec-20261102-owner-thesis-fulltrain-repair) ghi quyết định Owner. **GHI TÀI LIỆU TRƯỚC TRIỂN KHAI; CODE CHƯA THỰC HIỆN tại commit này.** Mỗi mô hình được chọn phải chuẩn bị xử lý cùng 3.763 TRAIN IDs; pilot160 chỉ kiểm kỹ thuật. Phấn đấu 3.763 nhãn hợp lệ, không hứa 100% hoặc loại các trường hợp lỗi khỏi kết quả. INVALID/TECHNICAL_ERROR/NOT_ATTEMPTED phải được điều tra và có kế hoạch sửa/chạy bổ sung an toàn theo quyền mới.

**Trạng thái gốc:** Qwen3 V4 3539 SUCCESS + 1 TECHNICAL_ERROR + 223 NOT_ATTEMPTED trên 3763; InternVL3.5 135 SUCCESS/25 INVALID trên 160, còn3603 ngoài pilot; MiniCPM FP32 155 SUCCESS/5 INVALID, còn3603 ngoài pilot, label-only, HNLO 0/155. Không tự gộp Qwen Recovery224/peers nhiều series hoặc sửa dữ liệu gốc. Đã có quyết định 01/11 tạm dừng tuyển model thứ tư; final roster vẫn O3 PENDING.

**Tiếp theo:** Codex **session mới** tiếp tục branch `thesis/fulltrain-3763-repair-20261102`, hoàn thành code CPU synthetic readiness/repair/resume, notebooks/preflight, tests và cập nhật PROJECT_STATE trong cùng task/PR; không mở PR tài liệu riêng. O2/O3/O4/O5/O6 và học vụ riêng còn chờ, **không chạy Kaggle/GPU/model forward/TEST hoặc đọc dữ liệu private ngoài grant**. TRAIN chỉ development/thăm dò; không đánh đồng số lượng output với accuracy hay kết quả xác nhận.

**Hậu merge trước:** PR #166 `MERGED` và hậu merge PASS, main `0295172783dcf82426923d1af621dde9db8ed42c`; Issue #165 CLOSED, kết luận HNLO 0/155. Phần snapshot #166 bên dưới giữ nguyên văn bản tiền merge, không còn trạng thái hoạt động.

## Issue #165 / Draft PR #166 — quyết định Owner hiện hành, 02/11/2026

Theo [quyết định Owner](https://github.com/tantdna2/SafeShift/pull/166#issuecomment-6567502211)
và [yêu cầu đối chiếu của ChatGPT](https://github.com/tantdna2/SafeShift/pull/166#issuecomment-6568226996),
**Owner đã quyết định dừng tìm HNLO cho MiniCPM-V-4; cuộc điều tra đã kết thúc
với kết quả âm theo Method A: 0/155 HNLO hợp lệ.** Giữ MiniCPM-V-4 làm
**mô hình chỉ dùng nhãn (label-only peer candidate) cho Khóa luận**.
Mục tiêu thu numeric HNLO không đạt; không tiếp tục ép tạo điểm hoặc đổi phương pháp.

**AUDIT_HOLD=NO; INDEPENDENT_AUDIT_REQUESTED=YES; đang chờ kiểm toán cuối.**
**MERGE_AUTHORIZED=NO** cho đến khi ChatGPT kiểm trực tiếp HEAD cuối và cấp quyền.
Báo cáo audit trước còn phải đối chiếu theo comment6568226996; chưa ghi audit PASS.
Antigravity cần kiểm lại phần thay đổi chỉ gồm tài liệu trong cùng phiên audit,
gắn với code basis `0bc6535d3735484ade77ef54bfc93f9d2939c721` và custody đã có.

O2/T4 exact-source selection và các gate L1–L4 vẫn chờ phê duyệt riêng; quyết định
label-only không duyệt lựa chọn nguồn hoặc nâng trạng thái khoa học. Sau khi PR #166
được audit, merge có phép và xác minh hậu merge mới tiếp tục kế hoạch Khóa luận hiện có.
Giữ nguyên công thức HNLO, receipt, quyết định lịch sử và 160 kết quả gốc
(155 SUCCESS/5 INVALID). Không thay mã nguồn hoặc chạy lại dữ liệu thật trong cập nhật này.

Các mục dưới là **snapshot lịch sử trước quyết định Owner hiện hành**; những trường
`AUDIT_HOLD=YES` và chỉ thị chờ trước audit trong đó đã được quyết định trên thay thế.

## Issue #165 / Draft PR #166 — điều tra tiếp nối, 02/11/2026

**HARD_BLOCKED_EXISTING_ARCHIVE; VALID_HNLO=0/155; numeric goal chưa hoàn thành.**
[Chỉ thị Owner](https://github.com/tantdna2/SafeShift/pull/166#issuecomment-6561913353)
thay bàn giao audit trước đó: **AUDIT_HOLD=YES; MERGE_AUTHORIZED=NO**.
Tiếp tục đúng branch `verify/minicpm-hnlo-165`, đúng Draft PR #166; không task/PR mới.
[Bằng chứng và điều kiện gỡ chặn](MINICPM_HNLO_NATIVE_INVESTIGATION_165.md),
[receipt tiếp nối](research/evidence/issue165_hnlo/continuation_receipt.json).

- Source MiniCPM đúng revision/hash tạo Llama LM head toàn vocabulary và gọi
  native greedy generation; BPE encoder không giới hạn miền output. Hai ID mỗi
  nhãn đều non-special, không phải EOS, không bị processor/suppression loại bỏ.
- 155/155 fresh full-input/incremental-prefix/EOS witnesses, hai decoder độc lập,
  packet dựng lại từ archive gốc khớp proof exhaustive trước. Đây là chứng minh
  hai ứng viên tại actual prefix, không khẳng định suffix phản thực sẽ được sinh.
- 1.760 bước có đúng bốn sparse coordinates; bốn alias còn lại không lưu.
  Inventory lịch sử 4.297 output phân loại đầy đủ:4.211 members của archive,
  55 source,25 bytecode,4 marker,ZIP+sidecar. Bản extract có đúng4.211 files cùng
  checksum, không vector bổ sung. Không dùng logit khác prefix/run để điền thiếu.
- Ngay cả full-vocabulary logits cũng không giải quyết tính duy nhất của Method A
  cho các path này. Muốn thay cách định nghĩa token-event phải có quyết định khoa
  học riêng; thu thêm logits/inference tự nó không cấp quyền đổi mapping/metric.
  Không tự chạy acquisition, teacher forcing, Kaggle/GPU hoặc thay phương pháp.
- 160 kết quả gốc và archive bất biến. Method A, parser, HNLO, bridge và generation
  không đổi ở lần tiếp nối. Chỉ thêm diagnostic CPU có thể tái lập,7 synthetic
  adversarial tests và tài liệu. **140/140 focused tests PASS**; final-HEAD receipt
  và test-log hash ghi tại PR. Không nhận CI/full-suite mới hoặc audit PASS.

Chờ **ChatGPT kiểm trực tiếp GitHub và quyết định bước tiếp theo**, chưa chuyển
Antigravity. Các mục dưới là snapshot trước chỉ thị mới, không phải current approval.

## Issue #165 — MiniCPM official160 saved HNLO, 02/11/2026

**RESULT: KHÔNG — 0/155 SUCCESS; 0/160 planned**, theo Method A hiện hành.
[Báo cáo kiểm thật](MINICPM_SAVED_HNLO_165.md) và
[public receipt](research/evidence/issue165_hnlo/public_receipt.json).
Đây là kết luận kỹ thuật Codex, **PENDING_CHATGPT_REVIEW_AND_INDEPENDENT_AUDIT**;
không tự chấp nhận khoa học, merge hoặc đổi O2/L1–L4/selection/T2/T3.

- [Issue165](https://github.com/tantdna2/SafeShift/issues/165) cấp quyền đọc đúng
  official FP32 INITIAL. BASE/main đã kiểm GitHub
  `41e25fe4de37f2049e81ce978710ad80e682e740`; không Kaggle/GPU/inference/weights,
  không ảnh/GT/TEST thật hay raw model khác.
- Archive đúng SHA `46a41359c3ab2978b9ee4ac010518e49a74141641d9334c29035bdc0c8eac877`;
  đủ4.210 payload checksum, exact run/series/attempt/config/source/runtime.
  Cả155 SUCCESS qua custody/parser/native alignment,73.448 vocabulary IDs
  đối chiếu Rust0.21.1 và Python decoder độc lập;1.760 native steps kiểm bản riêng.
- Cả155 có hai token cho mỗi label tại cùng decision step. Independent full
  vocabulary/context/EOS enumeration xác nhận `AMBIGUOUS_TOKEN_BRANCH`155/155.
  Sparse logits không có các alias thay thế; không chọn nhánh theo logit sẵn có.
  Bốn tọa độ đã lưu qua3 công thức số học155/155, nhưng không đủ proof duy nhất;
  numeric HNLO hợp lệ0. Không missing custody/resource bound/technical FAIL.
- Toàn160 gốc giữ nguyên:155 SUCCESS/5 INVALID, original HNLO0. Derived packets,
  negative proofs, per-member SHA và null results riêng ở
  `data/processed/issue165/run03/`; private-record SHA
  `fa544e077faf8048029060946636f8d028977eea69ac79e913f23bb14e15684c`.
  Không backfill/pooling/metric analysis hoặc cứu5 INVALID.
- Chỉ thêm CPU archive bridge/CLI, exact structural cache và independent
  negative verifier. Giữ MAX_TRIALS2.000.000, original parser/HNLO/generation.
  Cache không bỏ kiểm custody/steps/logits/arithmetic từng record;8 searches
  độc lập cho4 exact path/context signatures,302 structural cache hits.

Windows CPython3.11.9/tokenizers0.21.1: **133/133 tests PASS** (34 Method A,
20 bridge/cache/decoder/privacy tests,8 HNLO cũ,71 T2/T3). Fixture viết tay,
không raw thật commit. Lệnh: `PYTHONPATH=tests` tương ứng shell đang dùng,
`python -B -m unittest test_hnlo_method_a test_minicpm_saved_hnlo
test_pilot.HNLOTests test_triage test_triage_adapter -v`; thêm local pinned
tokenizers path theo runbook để chạy cả Rust/Python synthetic comparison.
Full Linux và kiểm final HEAD được ghi trong Draft PR. Log/receipt ignored
tại `data/processed/issue165/`; hash proof-source được public receipt khóa.

**Bàn giao:** đúng một Draft PR cho ChatGPT kiểm GitHub và tổ chức Antigravity
audit độc lập. Không merge hoặc gọi kết quả khoa học VERIFIED. Các mục cũ bên
dưới giữ nguyên như snapshot lịch sử, bao gồm task163 chỉ CPU synthetic.

## Issue #163 — HNLO Method A, CPU synthetic engineering

[Owner authorization](https://github.com/tantdna2/SafeShift/issues/163#issuecomment-6555995581)
cho triển khai đường proof/evaluation riêng từ BASE/main
`c2fb0fadef0cfc855c3f164ed1f662e9de623d58`, trong một Draft PR mới.
**CPU synthetic engineering COMPLETE FOR DRAFT REVIEW; real MiniCPM qualification UNVERIFIED.**
Không thay trạng thái O2/O3/O4/O5/L1–L4; MiniCPM giữ peer label-only.
Các mục T4/T3/T2 bên dưới là snapshot lịch sử, không được nâng trạng thái.

- [API và hợp đồng](HNLO_METHOD_A.md): builder giữ actual token IDs, thử một
  token tại từng bước trên toàn vocabulary đã seal; verifier độc lập dựng lại
  divergence, kiểm exact actual path, context/EOS và tính duy nhất. Không thay
  4788 bằng10354, không dùng sparse logit keys làm toàn bộ miền tìm token.
- Chỉ lấy bốn raw logits cùng bước đã chứng minh. Gọi nguyên `hnlo/oracle`
  cũ với tolerance1e-10; mọi thiếu/mâu thuẫn/mơ hồ trả null có lý do. Không sửa
  parser, generation, production capture/replay, notebook, T2/T3 hay metric.
- API in-memory/stdlib, scope CPU_SYNTHETIC_ONLY, decoder/seal được inject.
  Seal phải đến từ nguồn độc lập; checksum do caller tự tạo và hai callable
  khác tên không chứng minh custody/decoder independence. Chưa có bridge đọc
  archive thật hoặc kiểm runtime tokenizer MiniCPM; xem hợp đồng trust boundary.
- Source runtime `c3c223bc69edd253d57bbba9344e0633b65b3de4` so với BASE: ba
  file `pilot/hnlo.py`, `candidates/backend.py`, `candidates/train_run.py` giống
  bytes. Release/T4 identities chỉ được đối chiếu từ tài liệu Git đã tracked.

Windows CPython3.11.9, `Windows-10-10.0.26200-SP0`, không dependency mới:
**34 Method A +8 HNLO cũ +71 T2/T3 =113 PASS,0 FAIL**.
Native candidate discovery: **15 SKIP** vì thiếu opt-in public snapshot/stack;
không gọi đó là native tokenizer PASS. Các lệnh tái lập ở HNLO_METHOD_A.
Full Windows không chạy lại trong task này; giới hạn INCOMPLETE/MAX_PATH lịch
sử ở T3 bên dưới giữ nguyên, không tuyên bố đã khắc phục.

Log/receipt tổng hợp local ignored: `data/processed/hnlo-method-a/`.
Windows log SHA256 `21c210c408d8b2757f4ba7531608d0cf1f2bd89768aa77d28fc10833c7fc188e`.
Source module SHA256 `4662d31c6d8a6de56240be8de7b366925a64d259bde1fd755a4145b35394bd9c`;
test SHA256 `07747a6a903719dacede49212e114a633b77872b04768d9cc651438d0faa3e75`.
Seed arithmetic163; fixture token/logit hoàn toàn viết tay.

Linux WSL2 x86_64/glibc2.43, CPython3.14.4, stdlib:
full `python3 -B -m unittest discover -s tests -v` **486 tests =446 PASS,
40 SKIP,0 FAIL/ERROR**,428,689s. Lượt này dùng snapshot trước hai chốt cuối
(native/EOS IDs phải integer và từ chối generation fields lạ): module SHA256
`1d6fa326c9d63a593a2b2be22bb628f39b930706df235bd12ff26df1a66369ef`,
tests `9bfeab014ebcecce3a8ad061a4056e0dbd7eac02c32133e1a1208712dc1d471b`.
Full log SHA256 `a42f01538227406752780667fda95d53e966ad5c4eb12620d8498aa12340caf8`.
Đây không phải claim full-suite trên final bytes.

Final bytes đúng hai hash mới ở trên đã kiểm lại trên Linux: **113/113 PASS**,
1,979s, gồm34 Method A +8 HNLO +71 T2/T3; Windows final113 cũng PASS.
Lệnh Linux: `PYTHONPATH=tests python3 -B -m unittest test_hnlo_method_a
test_pilot.HNLOTests test_triage test_triage_adapter -v`.
Final Linux log SHA256 `8632dbaae9c13eccbb18caa8b5d2bc98fba1c4ef8acc7244bb093c9e9beaa4e9`.
Mỗi checkout Linux lấy BASE và overlay đúng hai file mới, kiểm SHA trước chạy;
không copy dữ liệu local hay cài dependency. Full regression không lặp lại
sau hai chốt validation riêng đã có tests âm tính; native opt-in vẫn SKIP.

Không đọc private raw/logits/tokenizer/ảnh/GT/TEST, không Kaggle/GPU/inference/
weights. Giữ nguyên160 kết quả; khả năng tính HNLO cho155 SUCCESS vẫn
**UNVERIFIED**, không suy coverage từ tests tổng hợp. Việc kiểm dữ liệu lưu
thật cần quyền riêng và custody/artifact đúng danh tính trong tài liệu.

**NEXT:** dừng ở một Draft PR để ChatGPT kiểm GitHub trực tiếp; bắt buộc audit
độc lập trước hợp nhất. Không tự merge, gọi Antigravity hoặc backfill scores.

## T4 — hồ sơ lựa chọn kết quả O2, 01/11/2026

**T4 dossier COMPLETE FOR REVIEW; selection PROPOSED; phân tích thật BLOCKED.**
BASE/main kiểm trực tiếp GitHub `f10bac7dea054c8e199a807dadd768517579e164`,
T3 đã merge theo [Owner START T4](https://github.com/tantdna2/SafeShift/pull/161#issuecomment-6554558701).
Task/nhánh T4 mới, không tiếp tục triển khai T3. Các mục dưới là snapshot lịch sử.

[Hồ sơ T4-O2-SELECTION-v1](research/T4_O2_SELECTION_DOSSIER_20261101.md)
khuyến nghị khóa bốn Qwen3 V4 ORIGINAL và đúng official attempt mỗi peer trước
phân tích ghép đôi tiếp theo, giữ lỗi/missing và không pooling/thay thế.
InternVL3.5 official là **RECOVERY** được định danh, cần quyết định O2 chấp
nhận rõ; MiniCPM official FP32 là INITIAL, label-only, không numeric HNLO.
Không chọn theo latest/SUCCESS/metric hoặc gọi lựa chọn hồi cứu là chưa phơi nhiễm.

- Qwen3 giữ3763 planned/3539 SUCCESS/1 TECHNICAL_ERROR/223 NOT_ATTEMPTED;
  trên160 giữ148 SUCCESS/12 NOT_ATTEMPTED và4 false-safe/1 severe kế thừa T0.
- InternVL3.5 giữ135 SUCCESS/25 INVALID; MiniCPM giữ155/5. Không dùng toàn35
  lỗi Qwen làm support có hai peer hoặc suy peer đã phát hiện lỗi Qwen.
- [Receipt T4](research/evidence/t4_o2_metadata_20261101.json): **18 checker T1
  PASS +10 metadata cross-checks PASS,0 FAIL**; chỉ hashes/metadata, không
  archive/raw/per-image prediction recount. Full unit/native/GPU suite SKIP
  vì chỉ tài liệu/receipt; không thay T2/T3/code/tests/protocol.
- Blockers L1–L4: approval selection; Qwen legacy series/config representation;
  peer report/config/implementation binding và InternVL ancestor seals;
  paired ledger/access. UNKNOWN giữ nguyên, không tự đặt ID/hash/chữ ký.

**NEXT duy nhất:** Owner/người duyệt có thẩm quyền trả lời chấp thuận có điều
kiện hoặc từ chối quy tắc và exact sources tại T4 §8 sau ChatGPT review trực
tiếp một Draft PR. Hồ sơ đủ để quyết định, không phải O2 đã đóng hay GO chạy
phân tích; O3 final roster, O4/B1–B4, O5/B5–B6 và học vụ còn riêng. Không TEST,
ảnh/saved predictions/raw, Kaggle/GPU/inference, ranker hoặc hiệu quả mới.
Không merge, không gọi Antigravity; các quyền vận hành cũ không cấp selection.

## T3 — synthetic provenance adapter, 01/11/2026

**T3 CPU engineering COMPLETE / READY FOR DRAFT REVIEW; real-data activation
UNAVAILABLE.** Linux full-suite PASS với SKIP; full Windows INCOMPLETE.
BASE/main đã kiểm GitHub `7026c6fe687bada36a824b36dc1997e7ff844ae7`,
[PR160 MERGED](https://github.com/tantdna2/SafeShift/pull/160).
[Owner START T3](https://github.com/tantdna2/SafeShift/pull/160#issuecomment-6553995227)
cấp task code CPU synthetic, không mở science/real-data authority. Phần T2/T1
bên dưới là snapshot trước merge tương ứng; mục này cập nhật phạm vi hiện hành.

- `safeshift/evaluation/triage_adapter.py` xác minh manifest, opaque planned
  cohort, identity bảy trường từng model, report/row/input SHA256 và ledger
  lựa chọn đúng source/run/series/attempt; không tự chọn/pool kết quả.
- HNLO focal VALID cần evidence fixture gắn đúng identity/sample/input/value;
  peer HNLO bị từ chối. INVALID/TECHNICAL_ERROR/NOT_ATTEMPTED giữ nhãn null;
  thiếu rows giữ MISSING qua T2, thiếu source/selection bắt buộc thì dừng.
- Chỉ chín fixture tổng hợp có seal cố định trong source; không có file reader,
  real-data switch hoặc quyền từ JSON `approved`. T2 không đổi; adapter trả
  nguyên `ModelResults`/`ClassifiedResult` cùng immutable provenance receipt.
- [Hướng dẫn/API/checksum contract](TRIAGE_ADAPTER.md), demo CPU adapter→T2,
  33 tests mới với oracle độc lập, negative cases, no-I/O, immutable inputs,
  permutations và GT exclusion. Không dependency mới.

Windows AMD64 `Windows-10-10.0.26200-SP0`, CPython **3.11.9**:
`python -B -m unittest discover -s tests -p "test_triage*.py" -v`
→ **71 PASS (38 T2 +33 T3), 0 FAIL, 0 ERROR, 0 SKIP**, 2,903s.
`python -B -m unittest discover -s tests -v` trên Linux/WSL x86_64,
CPython **3.14.4**, kernel6.18.33.2/glibc2.43: **454 tests =414 PASS,
0 FAIL, 0 ERROR, 40 SKIP**, 563,093s. Checkout local đúng source commit
`68e8396f54a19967a5f84eb22701fa68b3cc6669`, có Git history cho `git show` và
thư mục `data/processed/` rỗng để tests tạo scratch. Không copy dữ liệu local.
Các commit sau chỉ cập nhật tài liệu; SHA256 adapter/demo/tests được đối chiếu
với source cuối, không thay code để vượt test.

SKIP: Torch CPU3, opt-in candidate stack/snapshot15, pinned worker/bundle1,
MiniCPM native4, Phi native6, Smol native9, real-network pip1, Windows junction1.
Không bật opt-in/tải dependencies/model. Đây là CPU engineering, không audit
độc lập, GPU/model-fit hoặc scientific qualification.

Full Windows đã chạy đúng lệnh nhưng dừng sau2057,625s tại
`test_oom_then_resume_then_noop_and_explicit_full_rerun_both_models`:
81 methods PASS,4 SKIP,1 đang chạy khi dừng; chưa đến phần còn lại.
**INCOMPLETE, không full Windows PASS.** Chưa quan sát FAIL/ERROR trong phần
đã kết thúc;8 subtest FAIL/MAX_PATH của PR160 là thông tin được cung cấp,
không tái hiện hoặc kết luận đã sửa ở lượt này. Code/tests recovery giữ nguyên.
Không suy lỗi mới T3 từ báo cáo lịch sử, không che giới hạn Windows.

Lưu cả lỗi chuẩn bị môi trường: lượt WSL archive thiếu Git history dừng sau
hai notebook ERROR (126,688s, không full-suite result); lượt checkout đầu có
413 PASS/1 ERROR/40 SKIP (498,640s), ERROR test Phi do thiếu `data/processed/`.
Tạo scratch rỗng rồi test Phi8/8 PASS (0,624s), full-suite cuối ở trên PASS.
Một lần tiếp tục checkout `/tmp` không còn bị chặn trước tests bởi hash check;
tạo checkout mới đúng commit, không thay source hoặc xóa log lỗi.

Demo CLI cuối `python -B -m scripts.demo_triage_adapter_cpu --budget 2
--tie-seed public-demo`: exit0/strict JSON PASS. Planned4/C3/M0/E3/K2,
HNLO-only review `[…01,…02]`, peer-only/combined `[…02,…01]`, backlog1.
Fixture hash `9fcdcf4a31e14be7ac259c7514c3a2cfc39e70cd9edd08c8f4ed1ffeed4e9b87`.
Không GT hoặc kết quả cải thiện thật. `git diff --check` PASS.

Source SHA256 (bytes, chung Windows/Linux):

| File | SHA256 |
| --- | --- |
| `safeshift/evaluation/triage_adapter.py` | `6fb368fc7713fe2a00160861bf4faab7f0ce37474e089ae30764c496744bcb7f` |
| `scripts/demo_triage_adapter_cpu.py` | `80846462261e472441e655ba28c89396a8180c1c3a3691bdbb21b260d12413ab` |
| `tests/test_triage_adapter.py` | `25cc8ffee8e1a9e41701a5c1d9bb80b843183c81c795f789a72190595bf5ade3` |

Full Linux log SHA256
`917c42131d486d6fa3d6162596db5d4e7442840e78d2e4eb41c8d35eb3499218`;
Windows partial log SHA256
`fab8a054160df23d593267cd280fc22bafc54170d5e3ad77d5fee391c7149f3b`.
Artifacts synthetic/log/receipt local ignored tại `data/processed/t3-synthetic-20261101/`;
không commit logs chứa đường dẫn máy hoặc dữ liệu riêng tư.

Giới hạn giữ nguyên: **O2 PENDING**, series-selection thực tế chưa duyệt;
**O4 PENDING/BLOCKED** về nguồn/quyền/custody V/T; **O5 PENDING** về budget,
gain/CI/precision/sample size. Không đọc TRAIN160/private reports/raw/ảnh/TEST,
không GPU/Kaggle/inference/model download/ranker/metric mới. Demo không chứng
minh cải thiện false-safe thật. Không thay M1/M2/T1 hoặc cấp quyền bên thứ ba.

**NEXT:** [Draft PR161](https://github.com/tantdna2/SafeShift/pull/161) duy nhất
để ChatGPT review GitHub trực tiếp. Chưa merge/audit độc lập; không yêu cầu
Antigravity audit/merge trong task T3.

## T2 — CPU synthetic triage, 01/11/2026

**T2 CPU engineering COMPLETE / READY FOR DRAFT REVIEW; khoa học chưa frozen.**
BASE/main xác minh `bf231c8d9c2c7fd9a46d1707095ac8e0177a34bb`,
[PR159 MERGED / T1 COMPLETE](https://github.com/tantdna2/SafeShift/pull/159).
[Owner T2](https://github.com/tantdna2/SafeShift/pull/159#issuecomment-6552925324)
cho triển khai phần mềm bằng fixture tổng hợp; thay NEXT TASK trong snapshot
T1 bên dưới cho phạm vi CPU engineering này, không tự duyệt khoa học.

- `safeshift/evaluation/triage.py`: planned opaque IDs, focal + tối đa hai peers,
  nhãn/status riêng, HNLO focal có eligibility tường minh; không sửa
  PredictionRecord, parser, HNLO, metrics hoặc protocol/config lịch sử.
- Ba mode không học HNLO-only/peer-only/combined; C/M/E/K theo phương án T0.
  Focal lỗi và feature bắt buộc thiếu vào M; mandatory + ranked dùng chung K,
  có backlog/OVERLOAD, coverage theo nguồn và lý do từng ca. Key bên ngoài,
  thứ tự độc lập input, GT không thuộc API xếp hạng.
- `compare_review_queues` trả operational M/E riêng và signal-control common
  M/E có cờ artificial workload; không chọn best baseline/fit weights. Demo
  chỉ dùng đáp án viết tay sau khi tạo queue, routing không là human detection
  hoặc correction. [API/contract và lệnh chạy](ARCHITECTURE.md#t2-cpu-synthetic-triage--01112026).
- Output luôn `SYNTHETIC_ONLY / PROPOSED_NOT_FROZEN /
  NOT_SCIENTIFICALLY_QUALIFIED`; không có kết quả cải thiện false-safe thật.

Validation hiện tại: Windows AMD64, CPython3.11.9, standard library; targeted
`python -B -m unittest discover -s tests -p test_triage.py -v`: **38 PASS,
0 FAIL/ERROR, 0 SKIP**. Demo CLI chạy bằng `python -S -B` với public seed
`public-demo`, K=0/1/3/99 và strict JSON PASS. K=3: planned6/C4/M2/E3,
slots3, backlog2; K=0/1 OVERLOAD, K=99 slots5/unused94. Đây là số fixture,
không kết quả nghiên cứu.

Full `python -B -m unittest discover -s tests -v` trên snapshot source cuối,
Linux/WSL CPython3.14.4: **421 tests = 381 PASS, 0 FAIL/ERROR, 40 SKIP**, 536,282s.
SKIP: Torch CPU3; opt-in candidate stack/snapshot15; pinned worker/bundle1;
MiniCPM native4; Phi native6; Smol native9; real-network pip1; Windows junction1.
Không bật opt-in hoặc tải dependency/model để đổi SKIP thành PASS. Source/test/
demo SHA256 snapshot được đối chiếu với file cuối; AST3, UTF-8 docs3,
`git diff --check` và strict JSON PASS. Lượt full-suite Windows ban đầu được
dừng để dùng lượt Linux source cuối, **không tính là full Windows PASS**;
38/38 T2 Windows là lượt targeted đã hoàn tất. Đây là kiểm tra của Codex,
không CI/independent audit, không model/GPU/scientific qualification.
Artifacts tổng hợp local ignored: `data/processed/t2-synthetic/`; fixture và
source được version control trong PR, không dataset/private output/secret.

**NEXT:** ChatGPT kiểm trực tiếp exact HEAD của một Draft PR và quyết định
audit/merge. Chưa audit độc lập hoặc merge. Dữ liệu thật TRAIN160 vẫn BLOCKED
đến O2 và series-selection; O4/O5, final roster/qualification, quyền nguồn/GT/
V/T và học vụ vẫn PENDING. Không đọc real TRAIN160/private saved reports/raw/
ảnh/TEST, không Kaggle/GPU/model download/inference, train hoặc pooling
Recovery224. T2 không tạo quyền khoa học hay yêu cầu thêm model thứ tư.

## T1 — kiểm quyền/nguồn và khả thi dữ liệu, 01/11/2026

**T1 assessment hoàn tất để review; thực nghiệm xác nhận BLOCKED.**
[Hồ sơ T1](research/THESIS_DATA_PROTOCOL.md) và
[receipt metadata](research/evidence/t1_feasibility_20261101.json) ghi nguồn,
quyền, exposure H/D/V/T, GO/BLOCKED/NO-GO, checklist custodian và quy trình
chốt budget/gain/severe/coverage/uncertainty/cost; chưa đặt giá trị được duyệt.

GitHub live xác nhận [PR158 MERGED](https://github.com/tantdna2/SafeShift/pull/158),
main `a113ef707970c50a7420c84e8a8e46fa2dc3db01`.
[Owner relay6552710543](https://github.com/tantdna2/SafeShift/pull/158#issuecomment-6552710543)
chấp nhận hướng false-safe/review, Q3 focal có điều kiện và hai peer ứng viên
InternVL3.5/MiniCPM resampler FP32, tạm dừng model thứ tư.
[Quyết định append-only](research/DECISIONS.md#dec-20261101-t1-owner-false-safe-direction)
chỉ ghi đúng phần này cùng E1–E5/T1 authorization; O2/O4/O5, phần còn lại
O1/O3, final qualification/roster và quyền/học vụ chưa được xác minh vẫn PENDING.

TRAIN/TRAIN160 đã phơi nhiễm: H và D thăm dò có điều kiện, không V/T độc lập.
T1 kiểm hash hai receipt/hai manifest160 và consistency số T0; không recount
archive/raw mới. Giữ Q3 V4 gốc 3763 planned/3539 SUCCESS/35 false-safe trên 2455
Normal; metadata160 148 SUCCESS/12 NOT_ATTEMPTED,4 false-safe/1 severe.
InternVL3.5 có 135 SUCCESS/25 INVALID; MiniCPM 155/5,0 HNLO số. Không pooling
Recovery224/composite, không metric/utility mới hoặc qualification tự động.

**GO:** kiểm hồ sơ, thăm dò saved TRAIN trong scope, chuẩn bị hợp đồng/CPU
synthetic. Phương pháp thật trên TRAIN160 còn O2/series/paired ledger;
learned ranker và xác nhận nguồn độc lập **BLOCKED**. Không có registry,
rights/custody V/T, nguồn/events/precision đủ bằng chứng. Giữ TEST đóng.

**NEXT TASK duy nhất:** hoàn thiện gói chứng từ nguồn/custody và quyết định
O2/O4/O5 theo checklist B1–B6 của T1, để kiểm hồ sơ được người có quyền cung
cấp; không mở T2 GPU/annotation/training/target. Dừng một Draft PR cho ChatGPT
review GitHub và quyết định audit, không merge. Các snapshot phía dưới giữ
nguyên; trạng thái T0 trước Owner relay không thay quyết định mới ở mục này.


## T0 false-safe — đề xuất trình giảng viên, 01/11/2026

**PROPOSED / O1–O5 PENDING; xác nhận thực nghiệm BLOCKED.**
[Thiết kế T0](research/T0_FALSE_SAFE_DESIGN_20261101.md) dựa trên báo cáo tư vấn
Owner đính kèm, đối chiếu main `89d886356c15064b5f1cc2021aa5d614e7e7f53f`.
Đề nghị chuyển primary của kế hoạch bốn peers/Macro-F1 sang phát hiện thêm
false-safe cùng ngân sách review; cần Owner/Research Lead quyết định và giảng
viên xác nhận CT1/chuẩn Khóa luận. Chưa áp dụng thay đổi khoa học.

Panel **ứng viên**, chưa final roster: Qwen3-VL-8B-Instruct focal có điều kiện,
InternVL3.5-4B-HF và MiniCPM-V-4 đúng resampler FP32 đã định danh làm peers.
Baseline/peer-only/combo HNLO hợp lệ, không học và learned optional được tách;
không mặc định ba model qualified hoặc MiniCPM có HNLO số. Giữ nguyên roster
Seminar, M1/M2/DECISIONS/protocol/config lịch sử. Không khóa review20%, gain10
điểm, CI95% hoặc giá trị thực nghiệm mới; có fallback trước target.

[Evidence/reproduction](research/T0_FALSE_SAFE_EVIDENCE_20261101.md) có recount
saved reports Q3 V4 gốc:3.763 planned =3.539 SUCCESS+1 error+223 not attempted;
35 false-safe/2.455 predicted Normal, gồm13 Level01/22 Level02, không recovery
pooling. Không raw audit mới. Chưa có verified source registry/V/T kín hoặc
precision/events đủ bằng chứng; H/TRAIN160 chỉ hồi cứu/thăm dò, TEST vẫn đóng.

**Cập nhật sự kiện #157, không hồi tố snapshot bên dưới:**
[GitHub hậu merge xác minh](https://github.com/tantdna2/SafeShift/pull/157#issuecomment-6546464187)
xác nhận PR157 MERGED, đúng main tham chiếu, đã audit/reconcile/merge được phép
và official TRAIN160 acquisition hoàn tất theo
[Owner đổi thứ tự run→audit→merge](https://github.com/tantdna2/SafeShift/pull/157#issuecomment-6545287909).
MiniCPM160:155 SUCCESS/5 INVALID/0 error/0 pending, HNLO số0/160; ZIP SHA256
`46a41359c3ab2978b9ee4ac010518e49a74141641d9334c29035bdc0c8eac877`.
InternVL160 theo receipt local:135 SUCCESS/25 INVALID, HNLO số135; không tự
nhận audit mới ở T0. Scientific selection/pooling, final thesis roster và
học vụ vẫn PENDING. Các đoạn NOT_RELEASED/NOT_RUN/chờ merge bên dưới là lịch
sử tiền sự kiện, không trạng thái hiện hành; giữ nguyên evidence/decision bytes.

Task này chỉ tài liệu/bằng chứng tổng hợp và kiểm tra CPU đọc báo cáo/metadata;
không code thuật toán, dataset/TEST/raw-logit replay, Kaggle/GPU, dữ liệu mới
hoặc UI. Dừng tại **một Draft PR** cho ChatGPT kiểm, không merge/tự duyệt.

## MiniCPM FP32 adoption implementation —31/10/2026

**READY_FOR_TECHNICAL_REVIEW / NOT_RELEASED.** Owner adopted the exact effective implementation
and authorized Codex to operate official original TRAIN160 after the new activation
PR is reviewed, independently audited, merged and verified by ChatGPT. Decision:
[Owner6544285481](https://github.com/tantdna2/SafeShift/pull/156#issuecomment-6544285481).
This supersedes the historical adoption BLOCKED status below; no separate Lead/
faculty signature is claimed. Scientific selection/pooling remains PENDING.

Activation pins effective config `5b85504f…`, descriptor `2fe99272…`, MiniCPM and
the original160 TRAIN manifest in trusted source policy. Numerical adapter bytes
remain unchanged; source/runtime have new source SHA256 `b1d6d821…`, runtime
`c3c223bc…` and final-source Kaggle verification. Direct workers also enforce
adoption/config/scope binding.
Default production notebook remains bounded engineering; no official run yet.

Local exact-export Linux suite:343 PASS/40 SKIP/0 FAIL/ERROR; native numerical8/8
PASS and both real pinned production CPU workers PASS. Final-source private
Kaggle `nguynanhtn/safeshift-minicpm4-adoption-qa-20261031/1` COMPLETE: one first
locked TRAIN image,1 load/1 call,11 finite logits steps, parser SUCCESS; HNLO
unaligned/null retained. ZIP SHA256/CRC/all74 members, raw/native tokenizer/
strict parser/HNLO replay and source inventory independently rechecked locally.
Technical only, no official history consumed. No queue cancellation/retry: first
check after Owner's conditional instruction observed RUNNING, then COMPLETE.

[Report and receipts](research/MINICPM4_FP32_OFFICIAL_ADOPTION_20261031.md) record
identities, retained errors, skips and private artifact locations. Stop at one
new Draft PR for ChatGPT exact-HEAD GitHub review and independent Antigravity
audit; PR156's waiver does not apply. Official160, real160 artifact verification
and actual complete-series no-call resume remain NOT_RUN. Synthetic INVALID160
ZIP/resume/no-load is locally verified; this is not a real160 completion claim.
No TEST or Accuracy/Macro-F1/model-choice analysis. Older entries remain historical.

## Hai production routes đã kiểm Kaggle thật —31/10/2026

**READY_FOR_TECHNICAL_REVIEW cả hai; MiniCPM official FP32 vẫn
BLOCKED_PENDING_SCIENTIFIC_DECISION. Chưa READY_FOR_OWNER.** Giữ Draft PR156,
chờ fresh ChatGPT exact-HEAD review, Antigravity audit độc lập và quyền merge
riêng. Không full160/TEST/kết quả khoa học chính thức trong task này.

Hai notebook mới `SafeShift_CANDIDATE160_PRODUCTION_internvl35.ipynb` và
`SafeShift_CANDIDATE160_PRODUCTION_minicpm4_FP32.ipynb` đã chạy đúng source/
cell bytes trên Kaggle private,3 ảnh TRAIN định trước0/15/111 mỗi model,
1 load/3 calls mỗi job. Cùng production entrypoint/child/controller/history;
raw/ZIP/SHA256/cleanup và import sealed ZIP sang workspace mới rồi resume
zero-load/zero-call đều PASS. Profile kỹ thuật/config/campaign/series tách
official, FP16 và FP32; metrics excluded, no pooling.

InternVL:38/38 logits steps hữu hạn; parser INVALID/SUCCESS/INVALID. Hai
INVALID do native model sinh code fence, independent decode khớp; không sửa
parser/prompt. Ảnh15 (chốt trước theo diện tích nhỏ nhất) có HNLO thực
7.301041903017601, native branch và Decimal oracle PASS; hai ảnh kia unaligned.
MiniCPM:33/33 steps hữu hạn,3 SUCCESS; HNLO vẫn unaligned vì native continuation
khác segmentation đã prove dù decoded JSON giống nhau. Không thay token/score.

Runtime `b5448d031b287bc7adabd58ec36d98e671449b9d`, tested export
`2a062e5d0896bd789a7c27db9876fe6406ae2bb6`, source
`09d94fd27a6a5260526c981a55854e8217536e0499824400ea9df5d213fb2d08`.
Final Linux374 =334 PASS/40 SKIP/0 FAIL/ERROR; native numerics8/8 PASS;
hai production CPU subprocess PASS, đủ160 images/8 processor sizes mỗi model.
Giữ lỗi setup/401/download và mọi evidence cũ. [Báo cáo chi tiết](research/CANDIDATE160_PRODUCTION_ENGINEERING_20261031.md)
ghi notebook/source/config/ZIP SHA, receipts, giới hạn và cách Owner chạy.

Quyết định hẹp còn thiếu: Owner/Lead có dùng
`minicpm4-resampler-attention-fp32-v1` làm baseline official TRAIN160 hay không.
Gate fail-closed trước consumption/load; không mở bằng notebook flag/approval
giả. Chưa chứng minh forced VM kill, global lock/cross-VM concurrency hoặc
full160/12-hour resource behavior. Các mục dưới là lịch sử, không verdict mới.

## MiniCPM ngoại lệ hẹp: Kaggle technical smoke PASS —31/10/2026

**READY FOR REVIEW cho trial kỹ thuật, vẫn Draft PR156. Không READY FOR OWNER/
baseline khoa học/full160.** Owner cấp ngoại lệ trong quyết định mới bên dưới;
HOLD/FP16 BLOCKED phía sau giữ nguyên như lịch sử, không bị xóa hay hồi tố.

Runtime `0fa13ee610244a56d4d999cc5d73841267a28306`, Git export kiểm local
`0bb1b71f58818ed1e5c85aafa942f63ee9c72279`; source
`ae94d0033e8215fb3cf1e192c0ef0b5c0e5d76cc8eb904558dc4d9a26186ab7b`.
Effective ID `minicpm4-resampler-attention-fp32-v1`, digest
`2fe992725df4340f910934b5846278e34968196a9dff3fc4171fb4279bfaf5da`;
effective config SHA256 `5b85504ff24ff42d4d629dbf00feb0c484022cfef3a7d57b571eaae99d1c8b00`.
Config FP16 gốc/hash/locks giữ nguyên. Full Linux365 =326 PASS/39 SKIP/0 lỗi;
8 native CPU tests PASS riêng (gồm oracle scalar thêm sau Git export), production
effective `--check-only` PASS thật,4 baseline notebook tests PASS Windows.

Kaggle private `nguynanhtn/safeshift-minicpm4-fp32-trial-20261031/1`:1 ảnh0
TRAIN160 gốc,1 load/1 native call; weights4.059.533.040 tham số FP16, eager,
T4x2/GPU0. Score/softmax/value product FP32 hữu hạn, output về FP16, logits
11/11 steps hữu hạn, parser SUCCESS. HNLO **RAW_LOGITS_AVAILABLE_BUT_UNALIGNED**,
numeric HNLO chưa được chứng minh; không sửa parser/prompt/continuation hoặc
chọn ảnh khác để lấy score. Raw/native/tokenizer/config custody, cleanup và
ZIP/sidecar được kiểm lại độc lập trên CPU. ZIP SHA256
`0c1fe3b00a56314cd3688465f59f0ccb8dce09761c349e1724ec0d242c175337`.
[Bằng chứng mới](research/evidence/minicpm_resampler_fp32_20261031/index.json)
giữ hash của5 archive trước nguyên vẹn; raw/private images/weights không commit.

NEXT: ChatGPT kiểm GitHub exact HEAD/notebook/effective implementation/receipts,
rồi quyết định Antigravity audit độc lập. Không tự merge hoặc chạy160/TEST.
Notebook effective chỉ kỹ thuật, không route full/resume/history; scientific
result selection vẫn PENDING, pooling=false.4 notebook baseline được rebuild
payload do source supervisor đổi; bằng chứng Kaggle cũ không tự qualify lại
chúng. Trial mới này chỉ chứng minh đúng notebook/effective route đã chạy.

## Owner mở lại thử kỹ thuật ngoại lệ hẹp —31/10/2026, PR156

Owner cấp **AUTHORIZED_FOR_BOUNDED_TECHNICAL_TRIAL** cho MiniCPM resampler
score/softmax/value product FP32, output về dtype gốc trước out_proj; weights
giữ FP16 và tất cả model/checkpoint/revision/TRAIN160/C1/eager/parser/HNLO/
scientific locks giữ nguyên. [Quyết định mới](research/DECISIONS.md#dec-20261031-minicpm-resampler-fp32-technical-exception)
thay HOLD chỉ trong phạm vi thử kỹ thuật này; không baseline khoa học/full160/
TEST/result selection/merge. Tiếp tục cùng session/branch/Draft PR156.

Effective implementation mới `minicpm4-resampler-attention-fp32-v1` gắn chỉ vào
instance resampler bằng method dẫn xuất từ source gốc đã hash-verify, thay đúng
4 expressions (2 nhánh score, softmax, value product). Không sửa snapshot/locks
gốc, không global monkeypatch, không đổi projection/query scaling/weights.
Config/hash/series/output/new smoke notebook riêng; raw custody khóa effective
ID và counter của cả3 phép FP32 hữu hạn. Chặn full-run action cho ngoại lệ.

CPU native regression đã tái hiện overflow lớp attention gốc rồi kiểm finite/
mask/dtype/weights/class/source không đổi. **KAGGLE SMOKE CHƯA KIỂM CHỨNG cho
implementation mới** cho tới receipt thật cuối. Bằng chứng FP16 cũ giữ nguyên;
không tự coi InternVL/legacy notebook được qualify lại sau thay embedded source.
[Hồ sơ trial mới](research/MINICPM4_FP32_ATTENTION_TECHNICAL_20261031.md).

## Owner xác nhận HOLD —31/10/2026, PR #156

Owner đã chọn **phương án1: giữ BLOCKED**, chưa cho phép thay precision hoặc
effective source. [Đánh giá GitHub của ChatGPT](https://github.com/tantdna2/SafeShift/pull/156#issuecomment-6540368755)
được đọc trực tiếp; đánh giá sơ bộ tại HEAD `51f6eec3be1e1c3eb6a69346e9bd1571be7c87d1`
không phải final review PASS, independent audit hoặc quyền merge. Nhận xét dựa
trên committed receipts, không phải kiểm độc lập private raw ZIP Kaggle.

Giữ Draft PR156, toàn bộ evidence và lỗi FP16; không merge, không chạy lại
cấu hình MiniCPM chưa sửa, không chạy chính thức160 ảnh. Ngoại lệ FP32 vẫn
**PENDING / NOT AUTHORIZED / NOT APPLIED**. Chờ quyết định Owner riêng về phạm
vi thay đổi số học rồi tiếp tục đúng session/branch/PR156. Quyết định này chỉ
ghi trạng thái HOLD; không sửa runtime/notebook/locks/receipts hoặc nâng trạng
thái khoa học. [Bản ghi append-only](research/DECISIONS.md#dec-20261031-owner-hold-minicpm-numerics).

## Khôi phục Kaggle và quy trình kiểm chứng thật —31/10/2026, PR #156

Session mới xác minh remote: PR156 OPEN/DRAFT, branch
`fix/candidate160-recovery-20261031`, HEAD ban đầu `b1a56d0ce3fbd484820f56fa921bfbba9ec7f1d9`,
main `6252a7de91d9d98bd68a33b9bc13ae9888f2b9da`. Tiếp tục cùng worktree/PR,
không tạo PR mới, force-push hoặc sửa lịch sử. Nguồn quy tắc toàn dự án:
[Owner directive](https://github.com/tantdna2/SafeShift/pull/156#issuecomment-6539523161),
đã bổ sung append-only vào AGENTS. Các đoạn “task chỉ CPU”/Owner chạy diagnostic
bên dưới là snapshot cũ; task mới cho phép Codex bounded smoke trên TRAIN đã khóa.

Đã xác minh archive InternVL lỗi cũ SHA256
`aee7f4b782c6eb31c780afc8f3d7756c5f91e30a5d9eab506417c2817c818e8c`,
28 member checksums khớp; `cpu_native_and_images`,160 NOT_ATTEMPTED,
native calls0/consumed=false. Giữ nguyên archive. Đã tái hiện cùng str/lstat
ở cả hai production worker subprocess thật với pins Linux3.11.9/cu124,
locked source và bundle thật; sau chuẩn hóa Path, cả hai CPU CLI PASS.
Không mock native_setup/verify_snapshot/worker trong regression này.

Kaggle CLI2.2.5 cài trong environment local riêng; authenticated read-only
kernels/datasets/status/Output download PASS. Không ghi secrets vào Git.
Smoke mới dùng cùng production supervisor/worker, manifest160 nguyên vẹn,
chỉ ordinal0/1 call/3600 giây, evidence riêng, không production reservation/
history hoặc scientific metrics. Notebook mặc định technical_smoke để tránh
tự chạy full160. **KAGGLE INFERENCE NOT VERIFIED** cho tới receipt thật cuối.
Xem [runbook](CANDIDATE160_KAGGLE.md) và [bằng chứng task mới](research/CANDIDATE160_KAGGLE_VERIFICATION_20261031.md).

NEXT: local final suite + exact notebook Kaggle smoke từng model; giữ FAIL/PASS,
cập nhật receipt/source/notebook SHA; ChatGPT kiểm GitHub và Antigravity audit
độc lập trước merge. Scientific selection PENDING/pooling=false, TEST đóng.
Không tự tuyên bố READY FOR OWNER hoặc chạy chính thức160 thay Owner.

**Cập nhật thực thi cùng session:** full Linux Git export `c9c2f24680e4eb21290dbf2e3b8fb308a5c8bf2e`
PASS354 tests =321 PASS/33 SKIP/0 lỗi; source `c7a48bc8479137ca29647c94cfb71d2e7a867b8b7d7ab394776cf5c0105764f4`.
Hai CPU worker CLI cuối cùng PASS. Kaggle InternVL version1 đã nạp weights,
inference1 ảnh/1 call, ZIP/raw/checksum PASS; response có code fence nên parser
giữ INVALID và HNLO unaligned, chưa chứng minh numeric HNLO/quality. Kaggle
MiniCPM version1 đã load weights và gọi1 ảnh nhưng raw_nonfinite ở64/64 steps,
controller STOP/receipt BLOCKED; không OOM, peak allocated khoảng9,74GB.
Archive FAIL SHA256 `7d9e1947e8316dd2586feaa44bcdbc52fa7dcabe52bc8aaf95050c4de333c939`
được giữ nguyên. **Toàn gói vẫn BLOCKED**, không READY FOR OWNER.
Đang thêm một diagnostic chỉ quan sát weights/module outputs trên đúng ảnh0,
giữ nguyên FP16/eager/C1/checkpoint và dừng tại nonfinite đầu tiên; không sửa
hoặc tắt validation, không chọn ảnh khác để tìm output đẹp. Diagnostic không
qualification hoặc production run. Artifact thật/raw/weights vẫn private/ignored.

**Blocker đã đo trên Kaggle, sau2 diagnostic một ảnh/call:** toàn bộ4.059.533.040
tham số FP16 hữu hạn; Q/K/V hữu hạn, mask0/không hàng fully masked. Native
resampler `baddbmm` FP16 sinh60.522 +Inf, softmax kế tiếp sinh569.800 NaN.
Không đổi model/source/checkpoint/precision để vượt lỗi. ZIP probe cuối:
`f4c27ff30bc9eb9132a5d9d736b18bbce45f42464d91ca38a943ffe3335c3b5c`.
Đường nạp/mã nguồn đã sửa; MiniCPM chưa finite inference PASS. Dừng retry cùng
cấu hình đã chứng minh lỗi. [Đề xuất sửa tính toán attention — PENDING](research/MINICPM4_NUMERICS_PENDING_DECISION_20261031.md)
chỉ để review, chưa áp dụng. Cần Owner quyết định ngoại lệ hẹp cho precision/
effective source trước triển khai; mục9 task hiện tại cấm tự thay. Quy tắc
chọn kết quả khoa học vẫn PENDING; không pooling/metric/test hoặc full160.

**Kiểm cuối:** Git export `7bb353529f2ad29bee56620ab94586aaf87fdcea` PASS358
tests =322 PASS/36 SKIP/0 lỗi;4 native tracer CPU tests PASS riêng trong stack
3.11.9/cu124. Hai production `--check-only` CLI PASS thật. Cả4 Kaggle jobs
(InternVL smoke1, Mini smoke1, Mini diagnostic1/2) đã COMPLETE, tổng4 native
calls kỹ thuật, không phải kết quả khoa học. COMPLETE không biến Mini thành PASS.
Runtime/embedded source vẫn `ad6c6ed23d33d218fd199d77c817f002a3ec0944`/
`c7a48bc8479137ca29647c94cfb71d2e7a867b8b7d7ab394776cf5c0105764f4`.
[Index bằng chứng cuối](research/evidence/candidate160_kaggle_20261031/index.json)
giữ đủ FAIL/PASS/checksums,41 file frozen và2 prefix append-only. NEXT duy nhất
để sửa Mini: review/phê duyệt hoặc từ chối đề xuất numerical policy PENDING;
không chạy lại cùng FP16 lỗi, không tự merge hoặc báo READY FOR OWNER.

## Task retry/resume Candidate160 —31/10/2026

Base mới từ remote main `6252a7d` (PR155 đã merge). Một Draft PR mã nguồn thay
khóa vĩnh viễn bằng run/attempt/series riêng, snapshot lịch sử SHA256, resume
ảnh chưa hoàn thành từ Outputs directory/ZIP và rerun toàn bộ có truy vết.
Các marker BLOCKED_RESERVED_NO_RETRY/CONSUMED/replacement1 giữ nguyên bytes.
[Quyết định mới](research/CANDIDATE160_RECOVERY_DECISION_20261031.md) bổ sung
append-only; [runbook hiện hành](CANDIDATE160_KAGGLE.md) ghi thao tác và giới hạn.

Scientific result selection **PENDING**, pooling_allowed=false; không tự ghép
baseline/recovery hoặc chọn output. Không đổi160 TRAIN, revisions/locks, C1,
HNLO, metric/nhãn/protocol hoặc quyền dữ liệu. Không GPU/Kaggle/weights/private
data/attempt thực nghiệm trong task. **CPU CODE PASS:** exact Git export
`afbf0307178b2ecfb1d81b7ec2504628bacaaaf0`:347 tests =315 PASS/32 SKIP/0 lỗi,
10 notebook khớp builder;15 recovery tests mới PASS. Windows11 focused/notebook/
prefix checks PASS;49 file bất biến và2 prefix append-only đã đối chiếu.
Runtime `0f0d272c60c3a574814c1b0d3dc4a73ee169b30c`, source SHA256
`f2b6af6d23869acea7ed7e6ee35162f7d2d1b9c83bc24c06d3040f1bfc2439cb`.
[Báo cáo nghiệm thu](research/CANDIDATE160_RECOVERY_CPU_20261031.md) và
[receipts](research/evidence/candidate160_recovery_20261031/index.json) giữ cả
full run đầu2 assertion lỗi và full run cuối đã sửa, không waive. Native opt-ins,
live pip, full Windows suite và GPU/model-fit/inference chưa chạy trong task.

NEXT: ChatGPT kiểm exact Draft HEAD/diff/notebooks/receipts, Antigravity audit
độc lập trước merge, quyền merge riêng và hậu merge. Không tự nhận DONE audit,
GPU hoặc khoa học. Các mục bên dưới là snapshot lịch sử, không thủ tục retry
hiện hành hoặc chứng nhận HEAD mới.

Cập nhật **31/10/2026 (Asia/Bangkok)** trong cùng Draft PR #155, theo chỉ thị environment-first.
Main đã kiểm remote: `39ec489403753ada10f4924c4b0d6077e027f5e1`.
Đây là snapshot trạng thái, không quyền thực nghiệm; mở task mới phải kiểm GitHub lại.

## PROJECT IDENTITY

- SafeShift nghiên cứu độ tin cậy của VLM khi phân loại nguy cơ công nghiệp, kiểm tra chéo và ưu tiên người kiểm tra.
- Owner chuyển thẳng sang Khóa luận ngày 27/10; không tự đánh dấu Seminar/M3–M5 hoàn thành hoặc hủy lịch sử.
- [Kế hoạch Khóa luận](research/THESIS_EXECUTION_PLAN_2026.md) đề xuất bốn peers: phân loại độc lập → focal rotation → ensemble và review, hai endpoint cuối tách riêng.
- Thiết kế/primary/metric/final roster/nguồn mới vẫn **PROPOSED; O1–O8/T0 PENDING**. HNLO optional theo từng model, không xác suất nguy cơ hoặc confidence đã hiệu chuẩn.

## CURRENT STATUS

- **Yêu cầu environment-first 31/10 — IMPLEMENTED IN DRAFT / chưa COMPLETE.**
  [Chỉ thị Owner](https://github.com/tantdna2/SafeShift/pull/155#issuecomment-6533181366)
  được ghi append-only trong `AGENTS.md`. Cùng branch/PR155, không PR mới.
  Preflight v2 thêm inventory kernel/ABI/OS/RAM/cgroup/visibility, software
  qualification child riêng, receipt binding/đủ evidence, các mức PASS riêng,
  deadline từ đầu và final result fail-closed khi export/sidecar/cleanup lỗi.
  [Runbook](CANDIDATE160_KAGGLE.md) ghi facts OWNER_REPORTED và cách Owner chạy
  diagnostic với cùng Inputs/settings; còn thiếu bằng chứng Kaggle thực tế.
  Không đổi khoa học/model revision/metric/cohort hoặc cơ chế chống retry.
  Chưa chạy Kaggle/GPU/weights/private data/attempt hoặc merge ở Codex.
  Chỉ COMPLETE khi final HEAD được ChatGPT kiểm GitHub, Antigravity audit độc
  lập, merge được cấp quyền riêng và hậu merge xác minh quy tắc trên main.
  Các kiểm thử/bằng chứng30/10 bên dưới là snapshot cũ, không tự nâng HEAD mới.
  **CPU CODE PASS31/10:** runtime `f679e3153a1418cd521d1875cfa797b5aded8570`,
  tested snapshot `0363db4976f39f8c4249ab84a7c54986f41e1e99`;
  full Linux332 =300 PASS/32 SKIP/0 lỗi,10 notebook khớp builder;
  Windows focused43 =38 PASS/5 SKIP/0 lỗi. Hai actual worker CLI đều qua
  exact3.11.9/cu124 pins/NMS ABI/source-bound envelope +8 synthetic sizes,
  có guards cấm CUDA/weights/real-forward. Source/hash lịch sử được đối chiếu
  bằng Git objects; không sửa locks. [Receipts mới](research/evidence/candidate160_envfirst_20261031/index.json).
  LIVE_GPU_PREFLIGHT/WEIGHTS_LOADED/INFERENCE/SCIENTIFIC vẫn chưa được chứng minh
  trên Kaggle. Final HEAD mới phải được review/audit lại, không tự merge.

- **Snapshot bàn giao30/10 Candidate160 environment repair — DRAFT / chưa GPU PASS.**
  Thêm bounded Notebook Output discovery riêng cho Candidate160; giữ pilot cũ.
  CPython3.11.9 standalone20240726 đã tải/kiểm29.713.170 bytes/SHA upstream;
  venv copies cần libpython cùng SHA trong venv/lib. Preflight notebook riêng
  không execution/slot/attempt/weights/model call; receipt từng gate không suy READY.
  Ngoại lệ một replacement1 chỉ cho sealed incident InternVL checkpoint_source
  FOUND_0 có160 NOT_ATTEMPTED/attempts0/native_calls0 và consumed=false; giữ
  campaign/slot/marker cũ, chặn partial/consumed/unknown và lần thay thế thứ hai.
  [Quyết định/giới hạn](research/CANDIDATE160_KAGGLE_ENV_DECISION_20261030.md),
  [runbook](CANDIDATE160_KAGGLE.md). Bằng chứng Kaggle cũ chỉ OWNER_REPORTED;
  chưa có original private archive để xác nhận đủ điều kiện replacement.
  ChatGPT kiểm GitHub và Antigravity audit độc lập vẫn bắt buộc trước merge.
  Không GPU/private TRAIN/GT/TEST/weights hoặc merge trong task này.
  **CPU CODE PASS:** exact export `2306aecb280acfedd1dd11523f14b60f892c771f`,
  324 tests =292 PASS/32 SKIP/0 lỗi;10 notebook khớp builder. Windows focused
  13 tests =9 PASS/4 symlink SKIP;4 notebook tests PASS. Cả hai production
  CPython3.11.9/cu124 stacks qua exact pins/ABI/native meta +8 synthetic sizes.
  Native exact-export suite15/15 PASS/model, gồm160 ảnh tổng hợp/model qua
  production cu124 software với scripted logits; không model predictions thật.
  [Receipts](research/evidence/candidate160_env_20261030/index.json) và runbook
  ghi BASE-reproduced stale AGENTS assertion, correction và các giới hạn thật.

- **PR #153 MERGED**, GitHub `merged=true`, merge `fc1e454212455685e1775601ebfd6aab9535c932`.
  Owner đã trực tiếp yêu cầu bỏ thủ tục phê duyệt lặp lại cho một lượt/model
  InternVL3.5/MiniCPM-V-4, ≤160 TRAIN, dùng bundle/checkpoint Owner đã upload.
  [Record chỉ thị và phạm vi](research/CANDIDATE160_OWNER_DECISION_20261030.md),
  [runbook mới](CANDIDATE160_KAGGLE.md), [CPU acceptance](research/CANDIDATE160_OWNER_CPU_20261030.md).
  Hai notebook dùng Save & Run All làm kích hoạt, tự sinh run/attempt/slot và
  consumption log; không grant/reservation/CONTINUE thủ công hoặc approval ref giả.
  Cần ChatGPT kiểm GitHub và audit độc lập trước merge Draft PR này; task chỉ
  synthetic CPU, không GPU, real weights hoặc private TRAIN/GT/TEST.

  Technical errors/NaN/Inf/raw/custody/resources/time vẫn dừng; behavior và GT
  support chỉ ghi để review sau run vì chưa quyết định scientific thresholds.
  Đây là thay đổi chính sách dừng công khai trong PR, không silent approval.
  Giữ parser/HNLO/C1/model/checkpoint/cohort/order và mọi giới hạn160/no-retry/
  no-resume/no-overwrite. Không mở quyền bên thứ ba/TEST/FULL TRAIN/khác scope.
  Khóa fixed slot chống duplicate trong cùng output root và attached Outputs
  chuẩn; không distributed/global exactly-once cho VM mới thiếu lịch sử.
  Actual Kaggle Python/CUDA/T4/VRAM/weights/behavior/HNLO vẫn UNVERIFIED.
  **CPU CODE PASS:** exact-export310 tests =273 PASS/37 SKIP,0 failures/errors;
  native Windows67 tests/model =64 PASS/3 symlink SKIP,15/15 native PASS gồm
  đúng160 ảnh tổng hợp/model qua Owner path. Linux3/3 activation/scope/atomic
  slot PASS. [Receipts/checksum index](research/evidence/candidate160_owner_20261030/index.json).
  Tested snapshot `f427e59c90f15c5bb87db26ff1aad5e038310af8`; runtime
  `93bc2f110822c3cfd3c910da8f8adb11a0d9ac1f`; sau đó chỉ docs/receipts.

- **PR #152 MERGED**, GitHub `merged=true`, merge `f79f7bddeac62e8fb8378d6798c25387f45f0f37`.
  Gói batch #153 lịch sử **CODE PASS / execution BLOCKED** theo cơ chế cũ.
  [CPU report/receipts](research/CANDIDATE160_BATCH_CPU_20261030.md); quyền batch
  chưa duyệt, real weights/GPU/runtime/behavior UNVERIFIED.

- **PR #151 MERGED**, GitHub `merged=true`, merge `95eb4e8801ea746e1a760b9d529920bffb3c26cb`, xác minh live trong task này. Adapter CPU READY trong phạm vi #151; không cấp GPU/data/grant hoặc scientific qualification.

- **PR #150 MERGED**, merge `bbbd351e19e404f1108413578c7ed024f92e814d`, xác minh GitHub `merged=true` và origin/main trước task này. Findings CPU của #150 là baseline lịch sử; không phải kết luận về adapter mới bên dưới.

- **PR #137 MERGED**, merge `1488dcb5212164e2946a15055d1da6e8be9096d2`; [ChatGPT hậu merge PASS](https://github.com/tantdna2/SafeShift/pull/137#issuecomment-6488172066). Hoàn tất phạm vi repository/technical của #137, không scientific approval hoặc GPU readiness.
- **PR #149 MERGED**, merge `6342b15b0d70c27b28f4bcb5e53f04f6951d6171`. Shortlist report hoàn tất phạm vi tài liệu; CPU G2/G3 mới có kết quả riêng bên dưới, không scientific approval/qualification.
- [Issue #148 cập nhật 29/10](https://github.com/tantdna2/SafeShift/issues/148) bỏ ON HOLD **chỉ cho public research/metadata/CPU không weights và shortlist report**. Dòng #137 DRAFT/#148 ON HOLD trong các tài liệu cũ là snapshot đã bị live evidence này thay thế trong phạm vi tương ứng.
- **M1 EFFECTIVE cấp dự án / M2 v1 FROZEN** theo [DECISIONS](research/DECISIONS.md), hai SHA và [hậu merge #135](https://github.com/tantdna2/SafeShift/pull/135#issuecomment-6409830030). Không sửa bytes protocol/config để cập nhật cờ cũ.
- DEC-PA3-011 lịch sử giữ PROPOSED; successor M1 chỉ thay phần đã được duyệt của D9R22. Grant cũ không chuyển sang thesis/model/source mới.
- **M3 IN_PROGRESS:** [#136](https://github.com/tantdna2/SafeShift/pull/136) giữ OPEN/DRAFT/audit FAIL theo hồ sơ hậu merge #137; lỗi metadata R3/R4, chưa COMPLETE. Không sửa PR này trong #148.
- [#147 OPEN](https://github.com/tantdna2/SafeShift/issues/147) đã kiểm live: chẩn đoán Phi/Smol riêng, chưa chốt model-vs-integration causes.

## VERIFIED COMPLETED WORK

| Sản phẩm đã merge | Bằng chứng và giới hạn |
| --- | --- |
| Foundation V1, saved-score/source feasibility | [#130](https://github.com/tantdna2/SafeShift/pull/130), [#131](https://github.com/tantdna2/SafeShift/pull/131); records/exact join/CPU sensitivity, không raw audit mới cho mọi model. |
| Hướng/Execution Plan và M1/M2 | [#133](https://github.com/tantdna2/SafeShift/pull/133), [#134](https://github.com/tantdna2/SafeShift/pull/134), [#135](https://github.com/tantdna2/SafeShift/pull/135); M2 hiệu lực đúng hash/scope lịch sử. |
| Pilot PREP, storage, worker runtime và pip bootstrap | [#138](https://github.com/tantdna2/SafeShift/pull/138)–[#141](https://github.com/tantdna2/SafeShift/pull/141); không đồng nghĩa behavior PASS. |
| Phi attention/shared loader, Smol native/dependency rehearsal | [#142](https://github.com/tantdna2/SafeShift/pull/142), [#144](https://github.com/tantdna2/SafeShift/pull/144), [#146](https://github.com/tantdna2/SafeShift/pull/146); actual outcomes ở dưới. |
| Thesis plan PROPOSED, failure register và CPU release checker | [#137](https://github.com/tantdna2/SafeShift/pull/137), merge `1488dcb5212164e2946a15055d1da6e8be9096d2`; [hậu merge](https://github.com/tantdna2/SafeShift/pull/137#issuecomment-6488172066). Không có thesis ensemble/triage/viewer engine đã nghiệm thu. |

Tests trước đây thuộc receipts/PR tương ứng; không nhận là đã tái chạy trong task nghiên cứu #148.

Các merge SHA, audit links và bundle receipts chi tiết vẫn được lưu trong [snapshot PROJECT_STATE tại BASE](https://github.com/tantdna2/SafeShift/blob/1488dcb5212164e2946a15055d1da6e8be9096d2/docs/PROJECT_STATE.md); snapshot đó có trạng thái #137/#148 cũ, không thay trạng thái hiện tại ở trên.

## PILOT EVIDENCE — KHÔNG TÁI AUDIT PRIVATE ARTIFACT

- Bundle lịch sử: 160 TRAIN IDs, 80 L04/48 L01/24 L02/8 L03; không TEST. [Quyền/receipt gốc](https://github.com/tantdna2/SafeShift/pull/138#issuecomment-6460760653), [runbook](KAGGLE_THREE_VLM_PILOT.md); không tái mở ZIP/GT trong #148.
- **Phi a6 CONSUMED / NO_GO_FULL_TRAIN:** [aggregate ChatGPT](https://github.com/tantdna2/SafeShift/pull/144#issuecomment-6480224537), 160 native calls, 0/160 C1 valid, 8 sequences/142 lần lặp một sequence, HNLO validated 0. first 12 technical PASS không là classification PASS.
- **Smol a2 CONSUMED / NO_GO_FULL_TRAIN:** [aggregate ChatGPT](https://github.com/tantdna2/SafeShift/pull/146#issuecomment-6485519647), 160 calls, 107 valid đều Level01, 53 INVALID, 2 responses, HNLO validated 0; frozen-continuation mismatch không giải thích căn nguyên collapse.
- Phi a1/a2/a4/a5 consumed; a3 FAILED_PRELEDGER/nonconsumed. Smol a1 RESERVED/NOT_EXECUTED lịch sử không là quyền source mới. [Incident/gate register](KAGGLE_FAILURES_AND_RELEASE_GATES.md) giữ chi tiết.
- **Gemma BLOCKED_SOURCE_TOKENIZER_AUDIT_INCOMPLETE:** 10 config/tokenizer 401 ở audit cũ. #148 kiểm anonymous 7 metadata requests cũng 401; không phải GPU failure, không tự tạo lock/grant.
- `OWNER_SELECTED_CANDIDATES` Gemma/Phi/Smol ngày 27/10 là sự kiện lịch sử, chưa qualified ba peers. Không cứu parser/C1/HNLO surfaces hoặc tiêu attempt tiếp.

## TUYỂN CHỌN #148/#149 — SNAPSHOT PHẠM VI LỊCH SỬ

- Báo cáo [THESIS_VLM_CANDIDATE_SCREENING_20261029](research/THESIS_VLM_CANDIDATE_SCREENING_20261029.md) đã **[MERGED PR #149](https://github.com/tantdna2/SafeShift/pull/149)**, gồm bổ sung R3. Các bullet dưới đây ghi checks/quyền của task docs-only #148/#149, không nhận là native CPU status mới. [Review R1/R2](https://github.com/tantdna2/SafeShift/pull/149#issuecomment-6489345290) giữ phạm vi lịch sử; merge không tự qualified model.
- Đã đọc InspecSafe arXiv v2, publisher, Figure 6, Table 3, S2/S3 và repo tác giả pinned; phân biệt paper benchmark với strict C1 JSON và TRAIN lịch sử.
- Giữ longlist **12 ứng viên gốc**, bổ sung so sánh C01-HF và truy nguồn custom không hậu tố. Ưu tiên nghiên cứu mới: **(1) `OpenGVLab/InternVL3_5-4B-HF` @ `6bd4487402110ef9889ba50eb7aefeb302526fed`, (2) `openbmb/MiniCPM-V-4` @ `6f69a8235885be89608f3a71ffd40695b379e1e7`; vị trí 3 VACANT**.
- R1: native HF giảm remote loader/manual preprocessing/hidden decode cleanup, nhưng khác training stage với `-Instruct`; tensor/inference parity **UNVERIFIED**. CPU qualification tương lai ưu tiên source Transformers 4.55.4; không sửa lock hoặc chạy native trong lần này.
- R2: LLaVA lợi hơn Idefics3/Llama3 về FP16/parameter/KV; Idefics3 là comparator non-Qwen chính, có câu hỏi license/instruction và BF16→FP16. Cả hai cần sharding hai T4 chưa kiểm; chưa có paired hazard/shared-error evidence để chốt slot 3. Không coi khác backbone là lỗi độc lập.
- R3: InternVL3-2B-hf lịch sử đúng **164/3.763 (4,36%)**, **3.014/3.014 Normal→Anomaly**; HNLO **0,8861824613751756** là saved-score, không raw-logit PASS. CUDA SONAME lookup thất bại ở child worker, cuInit chưa gọi; không suy driver cũ hoặc bản 3.5 đã sửa. Hai bản đều native HF, ba processor/template files trùng hash; image token 151667→151671 khác.
- Giữ InternVL #1 **chỉ qualification CPU đọc nguồn/không weights**, MiniCPM #2; prior behavioral risk lớn, chưa có bằng chứng chất lượng hơn MiniCPM. **Thứ tự Kaggle PENDING O3**, không kế thừa thứ tự CPU. G2 đúng token/template/raw, G4 actual isolated-child CUDA loader, G5 GT Normal/hazard đa miền + strict C1/repetition/early stop phải được duyệt trước 160/full; thresholds/GT/grants còn PENDING.
- R3 thực kiểm: sáu public metadata/template files 2B đúng revision, HTTP200/hash khớp audit, năm JSON; ba hash chung và arithmetic aggregate được đối chiếu, không raw/GT/HNLO recomputation. R1/R2 không nghiên cứu lại.
- QA R3: 20 bảng, 21 relative links/reference definitions, sáu source links mới HTTP200; scope đúng hai docs và nội dung R1/R2 giữ nguyên. C1/protected files không đổi; checks do Codex chạy, không independent audit/CI.
- **0 ứng viên mới qualified**; classification thật/peer utility/HNLO của shortlist **UNVERIFIED**, quyền execution **BLOCKED**. Không sửa official roster hoặc tự thay Qwen3.
- CPU nhẹ ở bản trước review, **Codex-reported, không independent/CI**: 13 Hub records; 114 source/config/card files + 9 tokenizer files đọc/hash; 123 hash checks, 69 JSON parses, 27 AST parses; 5 MiniCPM config cross-checks, token-ID checks và 2 text-stage Jinja/C1 checks. Đây không native processor/tokenizer/model PASS.
- Bổ sung R1/R2 thực chạy inline: 17 pinned source hashes/HTTP200, 6 HF JSON, 8 Python AST không import; HF text-stage Jinja/C1/image-token consistency PASS. Có bảng hash/link công khai; native processor/tokenizer/model **NOT_RUN**, không independent audit. Không tạo script mới.
- QA R1/R2: 19 bảng, 21 relative links, 19 source links HTTP200; kiểm lại identity/revision/hash lịch sử và KV arithmetic PASS. C1/protected files không đổi; chỉ hai tài liệu trong diff.
- Không cài Torch/Transformers, tải weights, inference/GPU/Kaggle/TEST/private artifacts, tạo grant/notebook hoặc sửa khoa học. Chỉ 2 file tài liệu trong PR; BASE/HEAD/validation nằm trong PR body và bàn giao.
- Ranking là ưu tiên kiểm chứng theo nguồn, không accuracy đã đo. T4×2 không pooled 32 GB; FP16/attention/tiles/native wrapper và per-GPU memory còn phải G2/G4/G5.
- Báo cáo so A cũ fixed-Q3+auxiliary với B peers hiện proposed; tách classifier, cross-check, fusion/review và HNLO optional; không đặt numerical thresholds hoặc phê duyệt ensemble rule.

## MERGED #151 — HAI CANDIDATE, TÍCH HỢP CPU TRƯỚC KAGGLE

- **CPU READY trong phạm vi phần mềm đã kiểm thử; GPU release BLOCKED.** [Báo cáo/tái lập](research/CANDIDATE_INTEGRATION_CPU_20261029.md), [receipts](research/evidence/candidate_integration_20261029/index.json), code commit `65640ddf91bd0ce75e594c372af098ecb59194eb`, nhánh `implement/candidate-integration-20261029`, từ main sau #150. PR #151 đã merge ở SHA phía trên; các receipts dưới đây là snapshot CPU của #151, không bằng chứng GPU hoặc scientific approval.
- `safeshift/candidates/` cung cấp hai adapter với source public đúng revision, native loader/processor, C1/generation cố định, explicit eager, raw IDs trước decode và bounded raw logits. Tái dùng runner/Store/parser/replay/archive qua tests; không ghi candidate vào registry/grants của pilot cũ.
- **InternVL3.5 HF:** `OpenGVLab/InternVL3_5-4B-HF` @ `6bd4487402110ef9889ba50eb7aefeb302526fed`; native HF 4.55.4, image ID151671/256 tokens/view; 36+24 attention layers và 841 tensor keys qua native key conversion. Prefix phải khớp trước lấy continuation.
- **MiniCPM-V-4:** `openbmb/MiniCPM-V-4` @ `6f69a8235885be89608f3a71ffd40695b379e1e7`; native 4.51.3,32+27 layers/741 tensor keys. Sửa ambiguity RGB1×1 bằng trục HWC tường minh, giữ native resize/slices/normalize; dùng `generate(decode_text=False)` giữ generation contract/logits, continuation-only và hai EOS native. Native chat lỗi vẫn được tái lập, không dùng nó để classify.
- Kiểm native tensor/image plumbing với scripted towers, image bounds/shape/dtype/context, exact spatial parity, bốn nhãn/whitespace/INVALID/EOS/max64, lỗi load/decode/ENOSPC và raw-before-parse/tail/archive. Loader meta và file safetensors rỗng chỉ chứng minh phần mềm/cấu hình, không deserialization weights thật.
- Snapshot guard #150 giữ exact flat allowlist/no aliases; bổ sung kiểm dedicated remote cache trước import, implementation/version lock, checkpoint index/LFS metadata lock, protected science/source lock và verifier cho receipts. Không đổi public source lock13/15 file, CPU requirements hoặc C1.
- Mỗi model **Windows65=62 PASS+3 symlink SKIP**, **Linux65=64 PASS+1 Windows-junction SKIP**, không failure/error. Cả13 native tests PASS trên từng stack/OS. Full exact-export suite **Windows266=231 PASS+35 SKIP**, **Linux266=236 PASS+30 SKIP**; sáu notebook byte/builder/compile PASS, không execute cells. Skip details/phạm vi trong receipts; không nâng Phi/Smol native chưa rerun thành PASS. Bằng chứng do Codex thực chạy, không CI hoặc independent audit.
- Giữ pilot source digest `1d76c3a4e5cf9c5fe32d6fd94b846a2879eca268a6023ce34203794dc801d884`; sáu notebooks không sửa. Không chạy notebook, weights, inference/GPU/CUDA/Kaggle, private TRAIN/TEST/GT/archive, không cấp grant, chọn model thứ tư hoặc đổi giao thức để đạt PASS.
- **GPU release BLOCKED**: cần ChatGPT review, G0/G1 đăng ký execution release/source/runtime/grant mới; G4 Linux/CUDA isolated-child/device/memory và G5 finite first image/quality/utility/HNLO bằng quyền riêng. O1–O8/T0/O3 PENDING, peer slot3 VACANT,0 candidates qualified.
- [CPU G2/G3 lịch sử #150](research/CPU_G2_G3_CANDIDATES_20261029.md) và receipts cũ giữ nguyên: MiniCPM native1×1/chat FAIL và InternVL tổng thể BLOCKED ở code cũ. Kết quả adapter mới không sửa hồi tố findings hay reviewer status của #150.

## MERGED #152 — HAI NOTEBOOK CANDIDATE160 PREP

- **PR #152 MERGED**, merge `f79f7bddeac62e8fb8378d6798c25387f45f0f37`,
  [GitHub](https://github.com/tantdna2/SafeShift/pull/152), verified30/10/2026.
  Các bullet bên dưới là bằng chứng CPU và giới hạn tại #152; trạng thái chờ merge
  trong snapshot cũ đã được thay bởi mục này. Không chuyển grants sang source mới.

- Task Owner mới: chuẩn bị tối đa160 ảnh/model, không dataset/weights/GPU/Kaggle execution. Nhánh/worktree riêng từ đúng SHA sau #151; dừng ở **một Draft PR**.
- [Runbook](CANDIDATE160_KAGGLE.md), [biên bản CPU](research/CANDIDATE160_CPU_20261029.md); hai notebook riêng [InternVL](../notebooks/SafeShift_CANDIDATE160_internvl35.ipynb) và [MiniCPM](../notebooks/SafeShift_CANDIDATE160_minicpm4.ipynb), builder tái lập và source/ref/config pins.
- Cùng manifest lịch sử SHA `f1ec6a202c3bba05d91cb3c507d5aa16d9aa3ded2418fa84bd62e77c05522995`, đúng160 ID/order và quota80/48/24/8 theo receipt metadata công khai #138. Không mở private manifest/ảnh/TEST, không selector hoặc supplement; actual bundle bytes chưa được reverify trong task này.
- Tái dùng adapter #151, runner execute/Store/parser/HNLO/metrics/archive; giữ nguyên source runtime/pilot và sáu notebook cũ. First-image/early behavior nằm trong160, review gắn hash checkpoint; thiếu quyết định dừng/NOT_ATTEMPTED tail, no retry/resume/overwrite.
- `configs/candidate160/preparation.json` giữ grant=null, G0/T0/O3/runtime/driver/stop thresholds/mốc review PENDING. Không tự lấy numerical thresholds hoặc grants Phi/Smol/Gemma. CUDA tuple mới là PREP cần review; không claims VRAM fit hoặc quality/HNLO PASS.
- [Review ChatGPT #152](https://github.com/tantdna2/SafeShift/pull/152#issuecomment-6501983735) yêu cầu sửa metadata Phi kế thừa và provenance hai hash tại HEAD `65da8a3…`. Cùng PR đã sửa config/grant v2: tách legacy transport snapshot khỏi effective candidate; `legacy_transport_config_sha256` khác `candidate_execution_config_sha256`, đối soát raw trước parse và recovery, không đổi pilot/adapter/science/stop policy.
- Runtime #152 `820200bba7c6f5796961acb64befef0c651772b3`, notebook/release commit `c75113f4a62d8d30303269f4a8bd72fc71040c15`, source SHA `3b63d9cf92df66042cbd201861c50ab8f0cfd0b4d1a57d194493faf33c24524e`. Snapshot CPU mỗi model Windows64=61 PASS+3 SKIP, Linux64=63 PASS+1 SKIP; cả15 native tests PASS/model/OS, gồm160 scripted calls kiểm hai hash/request. Full exact-export Windows293=256 PASS+37 SKIP, Linux293=261 PASS+32 SKIP, không FAIL/ERROR; tám notebook kiểm PASS, candidate cells không grant CPU vẫn BLOCKED. Actual weights/CUDA/GPU/behavior **UNVERIFIED**; merge không nâng các bằng chứng này.
- External ledger snapshot không là chữ ký số/distributed one-shot enforcement; fresh reservation/current ledger và phương thức giao review vào saved VM cần review/approval riêng. Không vì code CPU PASS mà tự mở release.

## ACTIVE WORK — GÓI BATCH CANDIDATE160 SAU #152 (30/10/2026)

- Một nhánh/Draft PR từ đúng main `f79f7bd…`; hoàn thiện cả notebook, runtime,
  authority worksheets/checker, tests và handoff trong cùng phạm vi. Không Kaggle,
  GPU, tải weights hoặc truy cập private TRAIN/TEST trong task này.
- [Batch authority PROPOSED](research/CANDIDATE160_BATCH_DECISION_20261030.md):
  máy chỉ AUTO_CONTINUE khi Lead cho phép rõ đúng policy/execution binding và
  mọi điều kiện đạt. Missing approval chặn trước call; EXTERNAL review giữ được.
  Không giả CONTINUE, không tự duyệt chính sách khoa học hoặc numerical limits.
- Child CUDA FP16 preledger rồi kiểm lại trong worker; Linux NVIDIA/Triton pins
  đầy đủ từ official wheel metadata; RAM/cgroup/disk/GPU0 runtime headroom theo
  policy. Không đổi adapter/source/checkpoint locks #151, C1/parser/HNLO/generation,
  manifest/order160 hoặc sáu notebook cũ. Model/real weights/T4 fit còn UNVERIFIED.
- [Runbook và checklist duy nhất](CANDIDATE160_KAGGLE.md#checklist-bàn-giao-duy-nhất)
  nêu từng quyền, threshold/mốc/driver/resource limits, grants/reservations/Inputs
  thật còn thiếu. `preparation.json` giữ null/BLOCKED, không EXPERIMENT READY.
- [Nghiệm thu CPU mới](research/CANDIDATE160_BATCH_CPU_20261030.md): mỗi model
  Windows73=70 PASS+3 SKIP, Linux73=72 PASS+1 SKIP; cả15 native tests PASS/model/OS,
  gồm160 synthetic images qua native processor/generation và batch. Full immutable
  export Windows302=265 PASS+37 SKIP, Linux302=270 PASS+32 SKIP, không FAIL/ERROR.
  SKIP không tính PASS; tám notebook/source/builder/cells/archives kiểm PASS.
  Source `5189a456b62e5dbef631b712eb0b377044bc84066d6ffd190976e3ee26901e1d`,
  runtime `04090aeb182883da25726a12cbd6371d3d6c9913`. Không dùng receipts #152
  chứng nhận source mới. Dừng ở Draft PR cho ChatGPT kiểm exact HEAD và quyết
  định audit/merge; chưa independent audit, quyền thực nghiệm hoặc EXPERIMENT READY.

## KEY DECISIONS / LIMITS GIỮ NGUYÊN

- Roster lịch sử: Qwen2.5-VL-3B-Instruct, Qwen3-VL-8B-Instruct, InternVL3-2B-hf, Moondream2. Shortlist #148 không thay roster này.
- Owner chấp nhận Moondream2 HNLO TRAIN N/A cấp dự án; không suy ngoại lệ học vụ hoặc thesis final selection.
- Q25/IVL3 full 3.763; Q3 V4 gốc: 3.763 planned = 3.539 SUCCESS + 1 error + 223 not attempted. Recovery 224 riêng, không pooling; common panel đúng 3.539 original IDs.
- Q3 HNLO AUROC 0,9527927338600111 là saved-score verification đúng cohort, không raw PASS mới/generalization. [Results/limitations](RESULTS_AND_LIMITATIONS.md).
- False-safe V4-only phải đếm đúng original IDs; không dùng 38 hoặc khoảng 30–38 từ composite làm số chính thức. IVL3/Q3 saved-score verification không phải raw audit mới.
- B01/B02/B05 giữ 19 placeholders (12 atoms/7 groups), continuous controls N/A, mismatch/proxy BLOCKED; giữ 5 folder_domain, không source independence/causal claim.
- B03 provenance/raw limits chưa khép bởi receipt saved-score; không yêu cầu raw replay mới ngoài quyền chỉ vì có đường dẫn artifact.
- M2 hai hash và quyết định hiệu lực giữ nguyên; PENDING/frozen=false trong bytes cũ không được sửa để đổi cờ.
- H1 strict-majority vs dev-best single, 4 focal review, metric/guardrails/multiplicity đều đề xuất chờ O1/O2/O5; target phải kín và độc lập, không TRAIN đã lộ hoặc TEST.

## NEXT STEP / BLOCKERS

1. **ChatGPT review đúng một Draft PR batch160 mới sau #152 MERGED**: exact HEAD/diff/source/notebooks/receipts và CPU scope; không dùng CPU hoặc review adapter thay G0/G1/G4/G5 mới.
2. Sau review, cân nhắc independent methodology audit và Owner/giảng viên O1–O8/T0; O3 chốt bounded qualification sequence/attempt cap trước thực nghiệm, final roster sau evidence.
3. G0–G6 theo [runbook](KAGGLE_FAILURES_AND_RELEASE_GATES.md): CPU chỉ đúng phạm vi có receipt; real weights/CUDA, execution release và behavior/HNLO vẫn BLOCKED/NOT_RUN. G4/G5 cần quyền mới; CPU không vượt behavior gate.
4. Thiếu nguồn/GT/custody/reviewers/precision/quota hoặc không đủ 4 qualified → NO-GO thiết kế xác nhận; giảm scope cần quyết định, không mở model zoo hoặc target thay thế.

## REFERENCES / UPDATE RULES

- [AGENTS](../AGENTS.md), [README](../README.md), [ROADMAP](ROADMAP.md), [ARCHITECTURE](ARCHITECTURE.md); các snapshot premerge phải đối chiếu GitHub live.
- [Thesis plan/O1–O8](research/THESIS_EXECUTION_PLAN_2026.md), [DECISIONS](research/DECISIONS.md), [source gate](SOURCE_FEASIBILITY_GATE_20261024.md), [HISTORY](HISTORY.md).
- Cập nhật trạng thái trong cùng PR task, không PR phụ; giữ file ngắn, không raw/credentials hoặc toàn bộ chat.
- Tách DONE sản phẩm, audit/merge và khoa học/thực nghiệm. Codex không nhận Draft đã merged; ChatGPT xác minh hậu merge.
- Không sửa protocol/labels/split/metric/roster/legacy refs, không chuyển grant cũ; raw-before-parse khi có quyền chạy, derived local ở `data/processed/`, không commit weights/data.
