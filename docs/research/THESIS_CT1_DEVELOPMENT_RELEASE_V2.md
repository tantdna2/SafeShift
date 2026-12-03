# Development80 v2 — chuẩn bị adapter, chưa cấp native

`ct1_development_live` nối setup/probe/worker/finalize và supervisor hiện có.
`scripts/run_ct1_development.py` kiểm hash toàn source trước project import;
source inventory gồm mọi module Python và config JSON/TXT đã tracked, kể cả
`ct1_cpu_runtime.json`, `pip_bootstrap.json`, Qwen config và import lazy.
Mọi public entry vẫn gọi `require_native_release` trước tác động native.
Không có kiểu grant được tự tạo, cờ bool/env, backend giả hoặc quyền cũ.

Setup dùng `ct1_smoke.setup`, runtime/wheelhouse cũ; load trực tiếp dùng
`ct1_smoke.verified`/VerifiedCheckpoint, Backend nguyên bản rồi thay prompt
ở instance bằng `_compose_instance`. Không stage lại checkpoint, không gọi
admission/schedule/probe A/E/S lịch sử. Probe kiểm ABI/driver/RAM/storage,
processor một ảnh đầu manifest với đủ A/D/F; envelope CPU 240 hàng đã khóa
được kiểm trước intent và CheckedProcessor kiểm count/grid trước H2D.
FP16/SDPA/device map/greedy/4800/768/recipe/model revision giữ nguyên.

Job reserve bất biến trước setup; closure ghi wall đo sau khi các phase đã
thoát và có receipt process group. Trần inclusive từ code cell đầu là5400s,
setup≤600, probe≤240, readiness≤900, worker dừng trước125s export reserve.
Mỗi call cần600s còn lại trước intent và có watchdog; slot001–240 đã có bytes
không retry. Tokens rồi raw được fsync trước replay/parse. Native journal
riêng được project qua `_row` và public successor `lock_panel` sau closure;
không thay CPU journal/binding/append_jobs cũ. Qualification một ảnh đầu×ADF
nằm riêng và tiêu một trong bốn job, không lấp official240 bằng output smoke.

Transport journal riêng với operational capsule. Archive có SHA outer/member,
CRC, allowlist/type/path/size bounds; continuation không mang operational
process receipts của VM cũ. Custody nối append-only, cần collection hash gắn
archive/profile, terminal status và Stop Session. Đây là chứng từ cục bộ,
không tự xác thực Kaggle hay chống fork giữa các VM. Default native gate vẫn
đóng; Operator phải đối soát provider/ledger theo grant đúng source sau audit.
Development cần parent qualification đã thu; continuation chỉ pending slots.
Unknown/live process không được xuất như đã đóng. Giữ partial gốc khi lỗi.

Notebook profile v2 gắn source commit, plan và envelope SHA; hash-only preflight
tách khỏi entry. Input discovery có độ sâu/count bound, marker duy nhất,
thiếu/trùng/mismatch dừng. Source/code và notebook binding dùng commit riêng.
Không Owner sửa code/path/SHA. Ba Input nặng lịch sử tái dùng:
`nguynanhtn/ct1-qwen-checkpoint/1`, `ct1-qwen-software/1`,
`ct1-qwen-cpu-runtime/1`; availability hiện tại UNKNOWN. Marker checkpoint
`checkpoint-receipt.json` + `<revision>/`, software `fresh_qwen_software.json`, runtime
`ct1_cpu_runtime.json`. GT/support/custody giữ private local, không attach.

| Gate | Bằng chứng chuẩn bị | Chưa được xác nhận |
|---|---|---|
| G0 | Owner cho code/local TRAIN preparation;19 policy khóa | Quyền cloud/site, exact run grant, phê duyệt học vụ |
| G1 | Source/notebook hashes, cells compile/empty outputs | Independent exact-HEAD audit |
| G2 | Receipt CPU offline80×3 đã có, input max4412 | ABI/CUDA/loader thực trên VM mới |
| G3 | Synthetic phase/closure/custody/raw interruption tests | Kernel/ENOSPC/provider incidents thực |
| G4 | Code resource/driver/RAM/storage gates tái dùng | Live2×T4/RAM/VRAM/quota |
| G5 | Prospective first manifest image×ADF | Không chạy qualification mới |
| G6 | Hash-bound packet cho audit | Release/native/full240/scientific utility |

Quy trình tương lai, chỉ sau đúng grant và rights, mỗi operation≤3 bước:

1. Dataset: kiểm exact release/rights; upload private source và opaque input;
   giữ version/hash receipt. Không upload GT hoặc source dataset đầy đủ.
2. Qualification: import notebook bound và đủ Inputs; chạy một lần trong ledger;
   giữ journal/capsule/output và Stop Session rồi Operator thu/đối soát terminal.
3. Development: kiểm qualification/budget/grant; attach collected parent và
   Inputs rồi chạy notebook bound một lần; giữ đủ output, không retry lỗi.

Continuation: (1) Operator kiểm archive/collection/terminal và Stop Session;
(2) attach parent Output cùng collection marker đúng hash; (3) chạy notebook
đúng grant, chỉ slot chưa tiêu thụ. Handoff: (1) giữ ZIP/sidecar/log;
(2) ghi provider version/status; (3) Operator thu vào D và kiểm hashes.
Các bước này mô tả giao diện tương lai, không cấp quyền chạy/upload hiện tại.

Budget4×5400=21600s gồm qualification, lỗi và mọi overhead. Watchdog upper
bound243×600=145800s vượt trần; không chứng minh đủ ngân sách. D/F latency
UNKNOWN; A/E/S Pilot48 không đo D/F. Ví dụ F hợp lệ tổng hợp1646 token vượt
768 là rủi ro truncation chưa đo, không đổi schema/prompt/caps để cứu coverage.
Không drop arm/tăng budget. Wall closure hiện đo hết phase, export có reserve
riêng; thời gian export thực cần ghi thêm trong exact-source live qualification.

Skills đã áp dụng: experimental-design giữ pairing/80/240/E1–E5;
statistical-analysis giữ support/missingness/planned denominators, không CI giả;
critical-thinking tách hash disjoint và độc lập; citation-management giữ metadata
license≠site clearance; peer-review kiểm giả thuyết tamper/unknown exit;
ml-paper-writing tách inherited/CPU synthetic/prospective/blocked. Không nghiên
cứu phương pháp mới, không sửa19 policy/5SPEC/29freeze. 46/55 affected tests
lịch sử vẫn UNVERIFIED; focused tests không thay full-suite/audit độc lập.

Runtime nằm dưới scratch riêng `/tmp`,
ngoài `/kaggle/working`. Scratch được tạo exclusive, gắn inode/device và kiểm
ownership trước restore, không dọn tài nguyên dùng chung.

## R2 sau audit NEEDS_REVISION tại 9b12e270

Namespace `scripts` chỉ được importer nhận khi có descendant đã niêm phong;
module chưa niêm phong vẫn bị từ chối. Test isolated `python -I -B` import
chuỗi helper probe/worker thực tế, không Torch/Transformers/CUDA. Checkpoint
receipt phải khớp model/revision/full file hashes và cờ weight_bytes_verified;
metadata/pins được kiểm, actual shard hashing vẫn thuộc loader gate sau grant.

Mỗi call có request_root bắt buộc nằm ngoài journal. Sau raw durable và cleanup,
memory.json có biên64KiB giữ nguyên ct1-vram-phases-v1 trong operational requests;
telemetry lỗi giữ raw, ghi diagnostic riêng. Cleanup lỗi dừng call tiếp theo.
Qualification chỉ nhận intent/tokens/raw/failure và pending tương ứng ở001–003,
gắn đúng attempt/identity, đọc raw/token với512KiB bound. Unknown JSON, memory hay
operational receipt bị từ chối. Restore staging chỉ publish sau hash/custody/
membership/full replay; replay lỗi không để destination dở dang.

Development/continuation cần marker `ct1-development-budget.v1.json` khớp
collection SHA, profile SHA, chi phí qualification theo từng arm, số slot còn lại
và giả định forecast công khai. Thiếu số đo/giả định không hợp lệ → UNVERIFIED;
forecast vượt remaining_jobs×5400 → INSUFFICIENT. Within-cap chỉ là forecast
provisional từ một ảnh×ADF, chưa chứng minh240 fit. Cổng resource admission riêng
vẫn NOT_GRANTED, không nhận bool/caller-made grant; phải có contract Owner/Operator
đúng source trong release tương lai. Không đổi caps/arms/phương pháp hoặc gọi model.
