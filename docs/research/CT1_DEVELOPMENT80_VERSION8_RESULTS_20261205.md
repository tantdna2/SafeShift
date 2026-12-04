# Development80 version8 — kết quả PARTIAL và CUDA OOM, 05/12/2026

**Đã kiểm chứng kép: v8 COMPLETE chỉ có nghĩa notebook/export kết thúc.**
Thực nghiệm dừng tại call005/F vì `torch.OutOfMemoryError`; chưa hoàn tất240
slots. Collector Codex tự tính từ official source/log và82 Output files;
reviewer Neon tự tính, khóa kết quả trước khi đọc báo cáo collector, đối
chiếu25/25 điểm khớp, không sai lệch. Root kiểm lại82 raw và126 artifact hashes.
Không WSL/Linux, model trial, inference mới, GT hoặc ảnh trong hậu kiểm.

| Arm | Planned | RETURNED / parser SUCCESS | INVALID | Consumed TECHNICAL_ERROR | Pending |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 80 | 2 / 2 | 0 | 0 | 78 |
| D | 80 | 1 / 1 | 0 | 0 | 79 |
| F | 80 | 1 / 1 | 0 | 1 | 78 |
| Tổng | 240 | 4 / 4 | 0 | 1 | **235** |

Consumed5, uncertain/orphan0. Không retry slots001..005, kể cả F005 không có
raw/tokens: intent+failure chứng minh đã tiêu thụ. First pending ordinal006/D.
Raw returned, intent/failure, immutable Q21 prefix, process closure và export
đều giữ nguyên. F005 có cost chưa đo, không gán0 và không gọi SUCCESS.

## Nguyên nhân và giới hạn bằng chứng

- Lỗi resource đã xác nhận: call005/F có4765 input tokens, image grid1×90×160,
  cap768; vượt khả năng VRAM trong lần gọi thật dù nằm dưới inputlimit4800.
  Trace leaf `transformers/integrations/sdpa_attention.py:96` gọi
  `scaled_dot_product_attention`; Torch báo cần694MiB trên GPU0, total14.56GiB,
  allocated13.66GiB và reserved-unallocated99.01MiB.
- Không xác định kernel SDPA nội bộ hoặc chính xác prefill/decode của F005;
  không có after-memory/tokens cho lần OOM. Chưa chứng minh fragmentation/leak.
  Telemetry trước các calls002..005 trở về cùng allocated bytes sau cleanup.
  Đây không phải lỗi schema/parser F hay lỗi launcher `seal` của v6.
- A004 với4149tokens đã trả về nhưng GPU1 peak14.128GB/15.636GB. Envelope khóa
  còn **23 pending F tại4765tokens** và **24 D tại4215tokens chưa đo**. Vì vậy
  không bàn giao continuation nguyên runtime như đã đủ điều kiện VRAM. Không
  đổi prompt/model/schema/cohort/metric hoặc thử GPU để tự chọn biện pháp.
- Q21 chỉ chứng minh một ảnh tới3205input/37Foutputtokens, không chứng minh
  VRAM envelope4765. CPU/tokenizer, RAM floor và model load PASS không khép
  khoảng này. Lần v8 là bằng chứng lỗi GPU thực tế, không được gọi full80fit.

## F, chi phí và quyền

Một F returned (003) schema-valid unknown/observation rỗng,37outputtokens;
raw trùng Q21 và exact substring ví dụ prompt. Đây là quan sát, chưa chứng
minh nguyên nhân copying hay utility, không GT/ảnh mới. P/R01/AF mỗi method
có2SUCCESS Level04,78NOT_ATTEMPTED; không có accuracy/recall mới. Q vẫn bị
chặn ở case đủ dữ liệu và truyền TECHNICAL_ERROR khi F lỗi theo hợp đồng.

Job development wall589683ms, inclusive590331ms, export374ms,0export errors.
Setup/probe exit0; worker exit1 với group closure NO_LIVE_MEMBERS. Ledger
gồm2jobs (qualificationQ21+development), wall1162676ms, trong scientificMAX4
về số job nhưng `panel_cost_status=UNVERIFIED` do costOOM chưa đo. Cancelled
v2-v5 usage/billing vẫn UNKNOWN; không hoàn tiền, cắt first4 hoặc sửa raw.

Owner đã xác nhận Stop Session riêng lượt mới; append collection thật vào
archive/profile v8, không sửa OUTPUT_CUSTODY UNCONFIRMED lịch sử, không tái
dùng Q21/v6 confirmation hay bịa UI stop time/billing. Quyền campaign235pending
vẫn tồn tại nhưng continuation **chưa được build/upload/run** trong hậu kiểm;
cần giải quyết giới hạn VRAM trước lần chạy tiếp. Chưa có biện pháp VRAM nào
được thử hoặc chứng minh fit; không yêu cầu qualification hay nghiên cứu mới.

## Source và hồ sơ

Official notebook kernel149631541, version8; attempt `ct1-dev80-f029a94b1262`,
source phát hành `df8e0d9a14392d56e24b5d31a55b86496684acbf`, profile
`993afc0f6c5cc061d47ff73d87144225a6bbf88ae0380115cf3f0752d48388f2`.
Canonical cells khớp v7, source341/native25/scoring không đổi. Source/3,
parent/3 và4heavy/1 theo release request; server metadata chỉ expose identities.

Gốc tuyệt đối:
`D:/SafeShift/.worktrees/SafeShift/thesis-pr215/data/processed/ct1-development80-run-after-v7-20261205/`.

| Hồ sơ | SHA-256 |
| --- | --- |
| `VERIFIED_RESULT.json` | `b5506c23473e95e5581cee22a634e79b43b9bc5d813aa9ec82d77b31c73505b6` |
| `audit-neon/INDEPENDENT_RESULT_REVIEW.json` | `0e94b0415692d2a20c6b2d59774bebcc140ddd156cc7a0f64b41f7ebfe5d6672` |
| `audit-neon/INDEPENDENT_DERIVED_RESULT.json` | `8d39575808009b2c6b419297f52df161a862ba880d66a30140ede54378be1710` |
| `ROOT_RESUMED_CUSTODY_VERIFICATION.json` | `50264dfea5fafc03e351d20fb2dbdd0df96ee79e2715635fb39084a9c3fd8cbf` |
| Output journal ZIP | `8815539103ea21867824384a745b99ee94356b167121c61c45e8cee849ef923b` |
| Output operations ZIP | `649e53623815f05ff26d4e1ea091557428f4be01ba226e2147073bc8a6c44ae4` |

CollectorCodex93115870; reviewer2Neonf11dd285/d2d900d3 (localGemini4NeonHigh),
RootCodexd32a612b; Codex provider model/effort không attested độc lập. Orca thật,
skills pinned peer-review/scientific-critical-thinking đọc thủ công. Các lỗi
derived harness giữ riêng và sửa harness, không sửa raw. Phiên collector được
dừng theo Owner để đổi account sau khi báo cáo đã seal; resume chỉ hash/review
local, không tải hoặc chạy lại job. PR216 chỉ cập nhật kết quả/trạng thái;
không source repair, continuation, GPU, WSL, TEST, GT/C1 hay merge trong task này.
