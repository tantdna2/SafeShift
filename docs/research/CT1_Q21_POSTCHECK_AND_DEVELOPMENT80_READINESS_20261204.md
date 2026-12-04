# CT1 — Hậu kiểm Qualification21 và readiness Development80, 04/12/2026

**Kết luận:** Q21 giữ `TECHNICAL_QUALIFICATION_PASS`; bộ chấm đạt
`CPU_SCORING_BINDING_PASS`; development/continuation đạt
`CPU_DEVELOPMENT_PREPARATION_PASS`. **Chạy Development80: BLOCKED / NOT_GRANTED.**
Không còn blocker CPU đã biết trong phạm vi audit; notebook hiện tại vẫn có
bốn pin quyền `null`, không phải bản được kích hoạt để chạy.

## Ảnh và utility F

Reviewer Neon xem mù đúng một ảnh Q21 được Owner cho phép, khóa Phase A
trước khi nhận raw F; không nhận GT, dự đoán A/D hay kết luận reviewer khác.
Phase B và phụ lục giới hạn được lưu riêng, không sửa các bản khóa.

- Không xác minh được nguy cơ rõ hay rule HIT nào bị F bỏ sót. Domain
  `unknown` và observation rỗng có thể phù hợp với ảnh này; dữ kiện kết cấu
  cố định phi nguy cơ là tùy chọn và không làm phát sinh HIT.
- F trùng nguyên văn ví dụ prompt: 121/121 byte, 35/36 token không EOS.
  Đây là bằng chứng trùng đầu ra, chưa chứng minh nguyên nhân sao chép;
  không ước lượng xác suất sao chép ở N=1. Reviewer có thêm tám crop,
  còn model chỉ nhận một khung hình, nên giới hạn quan sát khác nhau.
- F schema SUCCESS không chứng minh utility trên cohort80. Không đổi
  prompt, ép domain known, ép observation nonempty hay thêm qualification.
  Utility sẽ là câu hỏi cần đo trong thiết kế development80 đã duyệt;
  không đặt thêm một cổng nghiên cứu đa ca bắt buộc.

## Scoring binding

Baseline `9162c590` tái hiện `IntegrityError`: reachability lịch sử gắn SHA
của mã cũ không tương thích hợp đồng successor hiện hành. Bản sửa
`01b30e5d7e6cca16d1aa69771a228238619efa83` thêm hồ sơ reachability v3
tái lập cho contract1..5, kiểm đủ panel80/240, version/evidence, strict
integer và toàn bộ binding trước các public API. Giữ nguyên freeze,
reachability v1/v2, metric và công thức nghiệm thu.

Audit độc lập R2 xác nhận đóng F1..F5: public `score_method`, `cost_summary`,
`score_development` và replay; tamper thật trên đĩa, capsule độc lập,
137 valid/13 invalid, full trace22 luật và parity số học Fraction trên
fixture tổng hợp80/240 cho cả năm contract. Bộ test R2 tác giả có26 ID:
25 PASS và một lỗi lịch sử `DECISIONS.md` freeze_v2 không thuộc bản sửa;
không tuyên bố full-suite PASS. Hai ghi chú phòng thủ in-memory mức thấp
được giữ trong audit. Native generation không import bộ chấm mới;
không cần chạy lại qualification chỉ vì sửa CPU scoring.

## Preparation development và continuation

- Source chuẩn bị đã audit:
  `b46c9b9f77f6b25141302c8d1c7ba35419d3e870`.
- HEAD code/notebook đã audit:
  `8e2689ef603b52835f7e4dc7d444e3291759b493`.
- Giữ đúng25 file native từ Q21
  `13455744fd36d5ed9c7620e8762118b9733d1b46`, contract5/wire5/promptv6,
  cohort80, 240 slot chưa thực hiện, policy19 và Qempty BLOCKED_SPEC.
- Audit R2 đóng PREP-01..05: bootstrap cô lập, kiểm receipt cho private
  phase, xoay quyền từng job trên campaign ổn định, neo outer SHA Q21 và
  builder kích hoạt tương lai. Export được giới hạn deadline Linux,
  giữ raw khi child lỗi và restore được journal đã xuất.
- Tác giả39 test mục tiêu duy nhất PASS qua Windows/Linux; reviewer17
  test duy nhất PASS cộng các probe độc lập, có real Linux supervision
  và SIGALRM. Không cộng trùng test hai hệ điều hành, không suy sang
  GPU fit. 45 tracked +15 local protected và hồ sơ audit R1 giữ nguyên.

Ba notebook conditional ở `notebooks/`:

| Notebook | SHA-256 |
| --- | --- |
| `SafeShift_CT1_Development80_Q21_v3_preflight.ipynb` | `fb4dbceea4e582124458c4cae5cf1053d86673da2da690a7f9a3dbd10a395d9e` |
| `SafeShift_CT1_Development80_Q21_v3_development.ipynb` | `e3180ac1028355ca48c4808bc9d0a1e0daea895e6d911571fd465698b5aa28c6` |
| `SafeShift_CT1_Development80_Q21_v3_continuation.ipynb` | `02040c8d8fa3b54dbfe88eba818073c94aec1bc8bf977203714b07aed1bcb6fc` |

Gốc tuyệt đối của các đường dẫn trên máy Owner:
`D:/SafeShift/.worktrees/SafeShift/thesis-pr215/`.
Capsule341 source file nằm tại
`data/processed/ct1-q21-postcheck-20261204/prep/r2/capsule-v3-r2/`.
Builder có CLI kích hoạt bằng bốn receipt hợp lệ, chỉ xuất ngoài tracked;
recipe đầy đủ nằm trong `prep/r2/REPORT_PREPARATION_R2_VI.md`.

## Quyền, Inputs và bước tiếp theo

Chưa upload hay kích hoạt sản phẩm mới. Hai Input nhỏ tương lai gồm capsule
nguồn và journal cha kèm collection/receipt. Tái dùng nguyên bốn Dataset:

- `nguynanhtn/ct1-development80-assets-20261203/1`
- `nguynanhtn/ct1-qwen-checkpoint/1`
- `nguynanhtn/ct1-qwen-software/1`
- `nguynanhtn/ct1-qwen-cpu-runtime/1`

Owner tiếp theo: xác nhận Stop Session/thu thập của Q21 và cấp đúng phạm vi
live Development80 nếu muốn chạy tiếp. Sau đó mới tạo receipt nguồn/resource,
kích hoạt bản release bằng builder và kiểm binding, rồi thực hiện upload
theo quyền tương ứng. Không yêu cầu Owner sửa cell hay tắt guard. Task này
không cấp hoặc thực hiện những thao tác live đó.

Số job kỹ thuật đã được Owner bỏ trần; mỗi job vẫn5400s. Công thức khoa học
MAX_JOBS4 giữ nguyên: chuỗi >4 job vẫn giữ raw đầy đủ nhưng báo
`SCIENTIFIC_COST_CAP_EXCEEDED / NOT_ADMISSIBLE_TO_FROZEN_SCORER`, không cắt
bốn job đầu. Q21 F37 token ở N=1 không là upper bound cho768; input lớn nhất
4765 còn35 token headroom, prose ceiling1017>768 và VRAM/latency ở ảnh khác
chưa đo. Các giới hạn này không được gọi thành GPU PASS hay budget guarantee.

## Truy nguồn và hồ sơ trên D

Orca Run `run_cbc037248eac`. Visual/prep author Neon session63a0328a,
scoring author Neon718181bc; scoring auditor độc lập Neonc93a1418;
prep auditor Codex93115870 (khác tác giả). Neon ghi local runtime
Gemini4 Neon High; Codex auditor requested Sol6.1 High, effective provider
model/effort chưa được Orca công bố độc lập. Coordinator Codex
`d32a612b-5233-4364-9a75-30b97a6ecef6`; `agent show` xác nhận phiên/agent,
không trả model/effort hiệu lực nên không suy từ cấu hình yêu cầu.

Skills thực sự đọc thủ công: orchestration đúng executable,
safeshift-peer-review, safeshift-scientific-critical-thinking và
safeshift-experimental-design. Skill không cấp quyền thực nghiệm.

Hồ sơ dưới `data/processed/ct1-q21-postcheck-20261204/`:
`visual/LOCK.json`, `visual/COMPARISON_LOCK.json`,
`visual/LIMITS_ADDENDUM.json`, `audit/SCORING_AUDIT_R2.json`,
`audit/DEVELOPMENT_PREP_AUDIT_R2.json`, `prep/r2/CPU_PREP_CANDIDATE_R2.json`.
Receipt tổng hợp lưu riêng, bao gồm SHA đầy đủ; raw/ảnh/GT không commit.

Không chạy lại qualification, không inference/GPU/Kaggle/TEST/upload,
không sửa GT/raw/C1/prompt/model/split/metric, không merge hoặc tạo PR mới.
