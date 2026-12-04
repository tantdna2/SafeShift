# Development80 — quyền chính thức và trạng thái activation, 04/12/2026

**Owner đã cấp official Development80 và pending-only continuation cho toàn bộ
240 slots.** Không thiếu quyền campaign chung. **Release hiện vẫn BLOCKED vì
chưa có xác nhận thao tác Stop Session Q21**, nên chưa tạo collection/resource
receipt thật hay notebook live-pinned. Không upload hoặc chạy các bản staged.

Gói chuẩn bị/helper R2 đã qua audit độc lập:
`PREACTIVATION_PACKAGE_PASS_PENDING_OPERATOR_FACT`. Ba lỗi ACT-01..03 đã đóng:
cấm attempt cũ/đặt chỗ, neo parent marker vào đúng archive và không để lại
active output khi không còn pending. Kiểm continuation hai bước bằng fixture
CPU giữ raw và lần lượt148/138 pending; không phải inference thật.

Source builder vẫn `b46c9b9f77f6b25141302c8d1c7ba35419d3e870`, native25 vẫn
`13455744fd36d5ed9c7620e8762118b9733d1b46`, scoring vẫn `01b30e5d`.
Không đổi cohort80, prompt/model revision/parser, policy19, metric hay ngưỡng;
không qualification lại. Technical job count uncapped trong quota tài khoản,
5400s/job; scientific MAX_JOBS4 không đổi, không subset bốn job đầu.

## Đối chiếu Q21, dữ liệu và resource

- Official read-only metadata: Q21 latest21 COMPLETE; original archive/custody
  và process-group closure khớp. COMPLETE hoặc quota reserved0 không chứng
  minh Owner đã bấm Stop Session; không tự điền collection verified.
- Quyền data-custody/private-cloud/resource đúng frozen80 được Owner cấp mới;
  bốn private heavy Inputs `/1` còn sẵn, giữ attribution và phạm vi private.
  Không tìm thấy cấm đoán bên ngoài cụ thể trong hồ sơ đã đối chiếu; license
  không được diễn giải thành bảo đảm privacy/site clearance toàn diện.
- Raw GPU quota tại13:35:51 UTC:108000s allowed,21874.576s used,0 reserved,
  còn86125.424s danh nghĩa. SDK `to_dict` làm mất phần ngày; không dùng21600s.
  Đây là snapshot, không reservation, quota expansion hoặc full80 fit guarantee.

## Hồ sơ và sản phẩm trên D

Gốc: `D:/SafeShift/.worktrees/SafeShift/thesis-pr215/data/processed/ct1-development80-activation-20261204/`.

| Artifact tương đối từ gốc trên | SHA-256 |
| --- | --- |
| `r2/ACTIVATION_CANDIDATE_R2.json` | `ee2d03e1736f1d58dbd369a36859da2ca2577277bd4b2fd7fdc69e3dabecaff7` |
| `audit/ACTIVATION_PACKAGE_AUDIT_R2.json` | `686c7eae7f1548f52dc3e39be9232f2ead8f98c39c71efc0500ad9850fd3ce3a` |
| `r2/finalize_activation_on_stop_session_r2.py` | `8ae3ed7205beaae0020446d92097b16c1a79d72787028c0f62673a5545c22803` |
| `r2/prepare_continuation_job_r2.py` | `20d7ded56a6d87fbd45ccab8f0ce5064232d0aebde094594e0099c4fada2d355` |
| `inputs/input1-source-v3-staged.zip` | `d8b4b76640c2c4abef367d201f8391d7124457327607b6b74d7640096fca0b24` |
| `inputs/input2-q21-handover-and-receipts-staged.zip` | `e1d2af1a57807d64af8b8092b361211cf52b920e77eeb6b6c8a1abba65866c2a` |

Hai ZIP trên **chỉ staged, chưa dùng upload/run**. Input1 có345 file, marker
chưa live-pinned; Input2 có4 file thật, còn thiếu collection/resource. Notebook
development/continuation conditional trong `notebooks/` có tên chỉ rõ chưa
activated/runnable; không gửi chúng như release chính thức. Khi đủ điều kiện,
finalizer R2 tạo `r2/activated_job2/` cùng notebook và hai ZIP cuối với SHA mới.
Không gắn trước continuation vào archive/profile tương lai chưa tồn tại.

Tái sử dụng bốn Inputs, không copy/upload lại:

- `nguynanhtn/ct1-development80-assets-20261203/1`
- `nguynanhtn/ct1-qwen-checkpoint/1`
- `nguynanhtn/ct1-qwen-software/1`
- `nguynanhtn/ct1-qwen-cpu-runtime/1`

Không gắn Source8 cũ cùng source Input mới. Hướng dẫn cuối sau activation sẽ
gồm hai Inputs nhỏ mới và bốn Inputs trên, Private/T4x2/Internet OFF; kiểm môi
trường trong cùng job, không qualification/preflight job phụ. Các cổng VM
ABI/driver/atomicFS/RAM/VRAM/loader còn fail-closed; CPU không bảo đảm GPU fit.

## Sự kiện còn thiếu và trình tự hoàn tất

Owner chỉ cần xác nhận thực tế đã **Stop Session** notebook
`nguynanhtn/safeshift-ct1-qualification-only-20261203` dùng cho version21 hay chưa.
Đây là sự kiện thao tác, không phải xin lại quyền. Coordinator đã gửi câu hỏi
bất đồng bộ; chưa nhận được câu trả lời lúc khóa trạng thái này.

Sau xác nhận có căn cứ, Coordinator tạo collection thật gắn đúng archive/profile,
resource receipt từ quyền đã cấp, chạy finalizer R2 đúng builder, kiểm receipt/
Inputs/notebook và audit độc lập exact-byte lần cuối. Owner không sửa code/cell.
Lúc đó mới bàn giao thao tác tối đa ba bước: upload hai Private Inputs; upload
notebook và gắn sáu Inputs; Run All rồi Stop Session/thu Output sau job.
Các job tiếp theo chỉ chọn pending, giữ consumed/uncertain và lỗi, không retry.

Tác giả: Neon session63a0328a (local metadata Gemini4 Neon High); auditor độc
lập: Codex93115870 (requested Sol6.1 High, provider effective model/effort không
được công bố độc lập). Orca Run `run_cbc037248eac`; skills đã đọc thủ công:
orchestration, peer-review, scientific-critical-thinking, experimental-design.
Hồ sơ R1 FAIL và R2 PASS giữ nguyên; source/ảnh/GT/raw không sửa, không upload,
agent Run/GPU/inference, mở TEST, tạo PR mới hoặc merge.
