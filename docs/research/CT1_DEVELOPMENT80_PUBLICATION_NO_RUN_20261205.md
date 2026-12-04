# Development80 — publication Private, không chạy, 05/12/2026

Owner trực tiếp yêu cầu agent upload hai Dataset, notebook và gắn đủ Inputs,
**chưa chạy**. Yêu cầu này thay phạm vi Owner-only upload trước đó cho đúng
publication này; không cấp agent Run/session/inference/GPU.

## Tài nguyên hiện hành

- Notebook Private v1:
  https://www.kaggle.com/code/nguynanhtn/safeshift-ct1-development80-20261205
  (kernel149631541), **Quick Save no_run=True / enum3**, không Run.
- Source Private `/2`:
  https://www.kaggle.com/datasets/nguynanhtn/ct1-development80-source-20261205/versions/2
  — khớp345/345 file đã audit.
- Parent Private `/2`:
  https://www.kaggle.com/datasets/nguynanhtn/ct1-development80-q21-parent-20261205/versions/2
  — đúng7 file ASCII/JSON,0 nested binaryZIP, decode đúng Q21 ZIP gốc.

Notebook gắn source/2, parent/2 và bốn Inputs lịch sử `/1`:
`ct1-development80-assets-20261203`, `ct1-qwen-checkpoint`,
`ct1-qwen-software`, `ct1-qwen-cpu-runtime` dưới account `nguynanhtn`.
Private, NvidiaTeslaT4/GPU ON, TPU OFF, Internet OFF; timeout5400s trong request.
GetKernel không trả version hậu tố của attachments hoặc timeout; exact pin
`/2`/`/1` và5400s được giữ bằng typed/wire proof, không bịa trường server thiếu.
Canonical notebook/cells/profile và empty outputs đã được đọc lại.

## Sửa lỗi transport đã kiểm chứng

Kaggle ingest parent/1 tự giải nén nested journalZIP thành19 file, mất archive
mà restore cần. Đã dừng trước SaveKernel, giữ parent/1 lỗi và source/1; không
job/GPU/model call hay retry inference. Source mới
`6c050e7f9d38c88674aafbe1dbddd2029941fd0a`, conditional HEAD
`63874b15e540d435cc621326bf4e159a573363c7`, thêm strict Base64 parent transport
cho Q21 và mọi continuation, giới hạn32MiB decoded/44,739,244 encoded, kiểm
length/SHA/path/alias/schema trước restore/reservation. Giữ nguyên original
Q21 ZIP/raw/marker, native25 `13455744`, scoring `01b30e5d` và khoa học.

CPU source audit và actual binding audit độc lập PASS; author41 unique tests
PASS qua Windows/Linux (không cộng trùng). Reviewer kiểm bind-ro/EROFS thật,
không gọi chmod trên DrvFS là bằng chứng readonly. Publication sửa lỗi gồm đúng
hai version mutations rồi một no-run QuickSave,0 automatic mutation retry;
lịch sử hai createv1 trước đó giữ riêng, không gọi tổng task chỉ có3 mutations.

Actual attempt chưa chạy: `ct1-dev80-aa71fd81c0ae`,240 pending. Attempt cũ
`ct1-dev80-c01e51b461e0` chưa thực thi, được supersede và giữ lịch sử, không
refund/consumption inference. Parent/2 tải lại khôi phục0dev records/240pending.

## Đường dẫn và SHA

Gốc trên D:
`D:/SafeShift/.worktrees/SafeShift/thesis-pr215/data/processed/ct1-development80-activation-20261204/transport-repair-20261205/`.

| File dưới `actual-activated-job2/` | SHA-256 |
| --- | --- |
| `builder_output/SafeShift_CT1_Development80_Q21_v3_development.ipynb` | `60ac07bfbfc5477b51ebc1542dda6bf62e95677d558a1fd82d18c08d6da77edc` |
| `input1-source-v3.zip` | `ad714283780c4dc69c94db67d169b83978cd6ab802cb063b8ffef0190695b154` |
| `input2-q21-handover-and-receipts.zip` | `e3e76dc9eac5116fce07bac373cf7775f8d09221d35edb495fa83c87962f2559` |

Final binding audit JSON SHA
`bdaa8e6a24d1a777e9a49a7b5bd71fb95e30bafdd3c86a55fc84dc52d47e5d7b`.
Hồ sơ publish/readback tại `publication-r3-no-run/`, gồm full member SHA,
typed/wire no-run proof, PUBLICATION_NO_RUN_RECEIPT.json và báo cáo Việt.
Root verifier chỉ-đọc SHA
`dba682296400b7ea4a7e25dfd4cb8324ae5e8383b313510142adfc2fd7e07f66`;
Root đọc lại independent trong ROOT_INDEPENDENT_PUBLICATION_VERIFICATION.json.

Tác giả/publisher Neon63a0328a (local metadata Gemini4 Neon High), auditor độc
lập Codex93115870 và RootCodexd32a612b; provider effective model/effort thiếu
không được suy từ requested metadata. Skills đã đọc thủ công: orchestration,
peer-review, scientific-critical-thinking, experimental-design; actual Orca.

Chưa Run theo yêu cầu mới nhất. Khi Owner quyết định chạy, dùng notebook này
một lần; sau terminal Stop Session và báo version để Coordinator thu raw,
kiểm pending và bind continuation từ parent thật. Không dùng notebook/ZIP
R2 cũ hay parent/1; không chạy lại qualification hoặc consumed/uncertain slots.
5400/job,600/call,125export và scientificMAX4 giữ nguyên; vượt4 giữ raw và báo
scientific cost failure, không subset. CPU/readback PASS không là GPU/model/
utility/full80 budget guarantee. Không TEST/GT/C1/prompt/parser/metric/model
change, merge hoặc PR mới.
