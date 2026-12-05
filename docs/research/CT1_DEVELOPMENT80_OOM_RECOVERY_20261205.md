# Development80 — khắc phục OOM và chuẩn bị Job 3, 05/12/2026

**Gói continuation đã tạo và kiểm chứng local.** Còn vòng kiểm tra final-byte và
final-HEAD trước bàn giao Owner. Chưa upload, Run, chạy GPU hoặc push. Job 3 chỉ
tiếp tục **235 slot** (A78/D79/F78) theo lịch, từ **ordinal006/D**. Q21 và năm
slot 001–005 vẫn nguyên byte, gồm bốn RETURNED và lỗi đã tiêu thụ F005.

## Nguyên nhân và thay đổi runtime

V8 dừng ở call005/F (4765 token, grid 1×90×160, cap 768). Trace xác nhận CUDA
OOM trong SDPA của text decoder trên GPU0 khi cần thêm 694 MiB. GPU0 có
14,56 GiB tổng, 13,66 GiB Torch allocated và 99,01 MiB reserved-unallocated.
Kích thước yêu cầu gần khớp tensor boolean của Math SDPA tại prefill
(692,91 MiB trước làm tròn). Đây là suy luận từ code và telemetry, còn thiếu
trace kernel/phase của F005 và bằng chứng về fragmentation hoặc leak.
Pending còn 23 F tại 4765 token và 24 D tại 4215 token. [Hậu kiểm v8](CT1_DEVELOPMENT80_VERSION8_RESULTS_20261205.md).

Sol và Neon phân tích độc lập rồi phản biện chéo. Hai bên chọn
`sdpa_efficient_text_prefill_sm75_v1` (S1/PA1) để giảm workspace bậc hai.
Chỉ prefill của 36 text attention layers mở K/V từ 8 lên 32 head sau cập
nhật cache, rồi buộc PyTorch chọn Efficient SDPA. Vision, decode, FP16,
`DEVICE_MAP` và đủ 25 file của Q21 `13455744fd36d5ed9c7620e8762118b9733d1b46`
giữ nguyên. Cân lại map thuần túy chỉ chuyển áp lực sang GPU kia. Offload
embedding là thay đổi riêng với chi phí và placement cần đo. Giảm ảnh,
precision hoặc token cap sẽ thay hợp đồng khoa học. Math SDPA chia query
(S2/PA4a) là dự phòng nếu cần, có review/release riêng và không tự chuyển
giữa job. Khác thứ tự tính dấu phẩy động có thể đổi token greedy, EOS và chi
phí. Hồ sơ ghi nhận chuyển cơ chế từ 006/D, chưa có bằng chứng bit-exact
parity với 001–004.

`C_source` `0fde6ac32fdaa87094ff02cb32acbc4d9e890426` giữ campaign v8
`df8e0d9a14392d56e24b5d31a55b86496684acbf` và ghi source mới append-only
ở `custody/002.json` cùng `admissions/003`. Collection v8 được copy nguyên
byte sau xác nhận Stop Session. `memory-failure.json` ghi telemetry best-effort
sau khi failure bền vững, trong hạn còn lại của call. `C_notebooks`
`beec5a5b45aa015503ddb881b50fdeafd23ce4be` ghim ba notebook tracked
`NOT_GRANTED` với bốn authority pins null. Giữ model/revision, cohort, prompt,
ảnh, parser, policy19, metrics, cap khoa học và raw custody.

Probe sẽ chạy synthetic tensors trên cả hai SM75 khi Owner chạy notebook.
Nó kiểm pin runtime, Efficient prefill đến 4800 token, decode đến 5533,
vision 14.400 patch và các mask kiểm thử trước model load hoặc intent slot.
Nếu probe fail, worker dừng và giữ hồ sơ. Admission job đã tạo trước probe
nên có thể tính vào ledger dù không tiêu slot. Giữ 5400 s/job, watchdog
600 s/call, reserve xuất 125 s và scientific `MAX_JOBS=4`. Q21 và v8 đã
chiếm hai job, cost F005 vẫn chưa đo. Không cắt ledger khi vượt cap.

## Bằng chứng Windows CPU và audit

- Sol xác minh 25/25 native files, 12/12 kiểm thử tập trung, smoke 114 PASS
  và 20 SKIP. Toàn bộ pattern CT1 có 358 PASS, 48 SKIP và 13 lỗi kiểm hash
  freeze v2 đã tái hiện đúng trên base `477d27a355d6084bff7578aeb85ace0ae436d9cd`.
- Neon audit độc lập exact source + notebooks **PASS, 0 BLOCKER, 0 MAJOR,
  3 MINOR**. Core 29 PASS/2 SKIP và related 91 PASS/11 SKIP. Giữ helper
  R5 đúng SHA đã audit. Hai giới hạn runtime còn lại là probe có số đo
  nhưng chưa áp hard peak ceiling cho từng ca và mask additive FP32 chưa
  có ca probe riêng. Effective SDPA không fallback âm thầm khi không hỗ trợ.
- R5 kiểm gói được kích hoạt trên mount mô phỏng, so 235 identity và giữ
  byte toàn prefix. Notebook actual compile, symtable và kiểm outputs rỗng,
  chạy ba code cell trên Windows CPU đến sentinel sau authority gate và
  decode Base64. Điểm dừng nằm trước discovery Input nặng, model load hoặc
  reservation. Đây là bằng chứng đường khởi chạy local, chưa xác nhận
  kernel, VRAM, latency hoặc throughput trên 2×T4.

## Gói Job 3 và thao tác Owner

Attempt **`ct1-dev80-eb27a7d83a4e`**. Gốc gói trên D:
`D:/SafeShift/.worktrees/SafeShift/thesis-pr215/data/processed/ct1-development80-oom-recovery-20261205/activated-continuation-job3/`.

| File tính từ gốc gói | SHA-256 |
| --- | --- |
| `builder_output/SafeShift_CT1_Development80_Q21_v3_continuation.ipynb` | `51ceaad6e55fa9aba0ba03e584b9fad3acafbb24cdfd9056bdcb3bec6bd3712c` |
| `input1-source-v3.zip` | `774805e6104597334045c63b58901a84a82de6def05cd22c63c1dcc1daea5f60` |
| `input2-continuation-handover-and-receipts.zip` | `7c16920db084f09b3e3d3f37330c50eaeac22bb912c0c62dca63290ecc892975` |

Input #2 có đúng 7 file, gồm marker, journal `.zip.b64`, manifest transport
và bốn receipt. Số nested binary `.zip` là 0. Giữ đúng sáu Kaggle Inputs:

| Input | Version cần gắn |
| --- | --- |
| `nguynanhtn/ct1-development80-source-20261205` | Version mới của source ZIP ở trên |
| `nguynanhtn/ct1-development80-q21-parent-20261205` | Version mới của parent ZIP ở trên chứa parent v8 |
| `nguynanhtn/ct1-development80-assets-20261203` | `/1` |
| `nguynanhtn/ct1-qwen-checkpoint` | `/1` |
| `nguynanhtn/ct1-qwen-software` | `/1` |
| `nguynanhtn/ct1-qwen-cpu-runtime` | `/1` |

1. Sau final-byte và final-HEAD PASS, upload hai ZIP thành version mới của
   hai Private Datasets source và parent.
2. Upload notebook continuation đã kích hoạt, gắn đúng sáu version, đặt
   Private, GPU **T4×2**, Internet OFF và TPU OFF.
3. Chọn **Run All**. Khi terminal, giữ toàn bộ Output, chọn Stop Session và
   báo version cùng xác nhận Stop Session để thu thập. Nếu probe hoặc worker
   lỗi, giữ log và ledger của attempt đó trước khi xét continuation tiếp.
