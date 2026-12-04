# Development80 — bàn giao release chính thức cho Owner, 04/12/2026

**READY_FOR_OWNER_DEVELOPMENT80_JOB2.** Owner đã xác nhận Q21 Stop Session,
không còn session chạy. Root tạo collection/resource thật, kích hoạt bằng
helper R2 và builder đã audit; audit độc lập actual-byte cuối PASS đủ6 checks.
Không còn blocker bàn giao trong phạm vi đã kiểm. Chưa upload hoặc chạy mới.

Job2 là **job development đầu tiên**, nối sau job qualification Q21 lịch sử.
Attempt `ct1-dev80-c01e51b461e0`; cả240 slots vẫn pending. Source chuẩn bị
`b46c9b9f77f6b25141302c8d1c7ba35419d3e870`, native25
`13455744fd36d5ed9c7620e8762118b9733d1b46`, scoring `01b30e5d` giữ nguyên.
Cohort80, prompt, revision, parser, policy19, metric/ngưỡng không đổi;
không qualification lại hay sửa F.

## Ba file chính thức trên D

Gốc tuyệt đối:
`D:/SafeShift/.worktrees/SafeShift/thesis-pr215/data/processed/ct1-development80-activation-20261204/r2/activated_job2/`.

| File tương đối từ gốc trên | SHA-256 |
| --- | --- |
| `builder_output/SafeShift_CT1_Development80_Q21_v3_development.ipynb` | `9274f1c72d0d43bcdacc9b43d7bd21590c8459a1b942b90d696381ed480549c3` |
| `input1-source-v3.zip` | `82487844fe8b809cefbbcc1f86da6e76f7d4f9aa83d0570f857591faee616e2b` |
| `input2-q21-handover-and-receipts.zip` | `93bfe38330e8b796eedaae24cb59c98f735830463d22495dc2e6416138a90ea1` |

Chỉ dùng ba file trên, không dùng thư mục `staged`, notebook `CONDITIONAL`
hay Source8 cũ. ZIP1 có345 file; ZIP2 có6 file ở gốc. Không thêm README/
metadata vào nội dung strict Inputs. Mô tả/attribution cho Dataset UI ở
`D:/SafeShift/.worktrees/SafeShift/thesis-pr215/data/processed/ct1-development80-activation-20261204/inputs/DATASET_METADATA_AND_ATTRIBUTION_VI.md`.

## Hướng dẫn Owner — tối đa ba bước mỗi thao tác

**Upload và chạy:**

1. Tạo hai **Private Dataset** từ đúng `input1-source-v3.zip` và
   `input2-q21-handover-and-receipts.zip` ở gốc trên; giữ cấu trúc file ZIP,
   dùng mô tả tương ứng trong metadata UI, không upload lại Dataset nặng.
2. Import notebook development chính thức trên; giữ Private, chọn **T4 x2**,
   **Internet OFF**, gắn hai Dataset mới cùng bốn Dataset `/1` bên dưới.
   Không gắn Source8, không chỉnh cell/code; gửi link notebook và hai Dataset
   để Coordinator kiểm readback đúng version, member SHA và binding sau upload.
3. Sau khi đối chiếu remote khớp, chạy **Run All một lần**. Không chạy notebook
   qualification hoặc preflight thành job riêng; cổng môi trường nằm trong
   chính job development. Kiểm readback là thao tác chỉ đọc, không job phụ.

Bốn Inputs tái sử dụng đúng phiên bản:

- `nguynanhtn/ct1-development80-assets-20261203/1`
- `nguynanhtn/ct1-qwen-checkpoint/1`
- `nguynanhtn/ct1-qwen-software/1`
- `nguynanhtn/ct1-qwen-cpu-runtime/1`

**Thu kết quả và tiếp tục nếu cần:**

1. Khi job kết thúc, bấm **Stop Session**; giữ và tải toàn bộ Output, đặc biệt
   `<attempt>-journal.zip`, `<attempt>-operations.zip`,
   `ct1-development-parent.v3.json`, `*-export-timing.json`.
2. Báo Coordinator notebook/version vừa chạy và xác nhận Stop Session.
   Coordinator đối chiếu toàn bộ raw/custody, consumed/uncertain/pending và
   ngân sách thực; Owner không phải sửa code hay chuyển báo cáo giữa agents.
3. Nếu còn slot pending, Coordinator dùng helper R2 đã audit để tạo/audit
   notebook continuation và hai Input version mới từ journal cha thật;
   Owner cập nhật Inputs/notebook rồi Run All. Không chạy lại consumed,
   orphan/uncertain hoặc failure slots. Nếu không còn pending, không tạo job mới.

Continuation đã có cơ chế chuẩn bị xác định tại
`D:/SafeShift/.worktrees/SafeShift/thesis-pr215/data/processed/ct1-development80-activation-20261204/r2/prepare_continuation_job_r2.py`
(SHA `20d7ded56a6d87fbd45ccab8f0ce5064232d0aebde094594e0099c4fada2d355`).
Không thể phát hành trước một notebook continuation gắn hash archive/profile
tương lai chưa tồn tại. Mỗi lần gắn parent tiếp theo nằm trong quyền campaign
đã cấp, không phải nghiên cứu mới hay yêu cầu qualification lại.

## Bằng chứng và giới hạn

- Audit thực tế: `data/processed/ct1-development80-activation-20261204/audit/FINAL_ACTUAL_ACTIVATION_AUDIT.json`,
  SHA `dc0d643c7bae969e57b49a5a9a1ff98f0670d89cfacef192712df160672a3747`.
  Notebook empty/compile/determinism;341 source blobs/native25;345/6 ZIP
  members/CRC; isolated CLI/CHILD; genuine receipts và original Q21 restore
  đúng0 development records/240 pending đều PASS. Không chạy GPU/model.
- Owner statement là bằng chứng thao tác Stop Session, không phải chứng từ
  billing/global provider session enumeration; thời điểm ghi xác nhận không
  bị bịa thành thời điểm click UI. Mọi UNCONFIRMED lịch sử vẫn giữ nguyên.
- Quyền dữ liệu/private-cloud/resource đã đối chiếu cho frozen80; bốn private
  Inputs sẵn có và attribution giữ nguyên. Raw quota lúc13:35:51UTC còn
 86125.424s danh nghĩa; đây là snapshot, không reservation hoặc cam kết fit.
  Không mở rộng quota tài khoản; same-job VM gates vẫn fail-closed trước model.
- Mỗi job5400s, watchdog600s/call, export reserve125s. Technical aggregate
  uncapped trong quota; scientific MAX_JOBS4 không đổi. Vượt4 vẫn giữ toàn bộ
  raw và báo cost không admissible, không cắt bốn job đầu để đạt tiêu chí.
  Q21 N=1/F37 không chứng minh full80 latency/VRAM, F768 không đảm bảo mọi output
  hợp lệ; giữ INVALID/lỗi, không retry để làm đẹp kết quả.
- Tác giả Neon63a0328a (local metadata Gemini4 Neon High); auditor độc lập
  Codex93115870 (prior requested Sol6.1 High, effective provider model/effort
  không công bố độc lập). Coordinator Codexd32a612b không suy metadata thiếu.
  Orca thật, skills đọc thủ công: orchestration, peer-review,
  scientific-critical-thinking, experimental-design. Không full-suite PASS claim.

Source/prompt/model/scoring/raw/GT/C1 không đổi; không TEST, agent upload/Run,
GPU/inference, quota expansion, tạo PR mới hoặc mergePR216 trong preparation.
