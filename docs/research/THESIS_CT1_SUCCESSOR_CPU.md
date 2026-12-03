# CT1 successor · CPU và chuẩn bị development80

SPEC R3 đã được Neon xác nhận `SCIENTIFIC_SPEC_PASS_FOR_CPU_IMPLEMENTATION`
ngày 02/12/2026. Năm file SPEC/rules/schema/fixture/freeze giữ nguyên byte đã
audit. Code successor là ứng viên chờ audit độc lập đúng HEAD; chưa release.

`ct1_successor_contract` khóa schema, registry, C1 và prompt D/F riêng bằng
`successor_implementation_freeze.v1.json`; không đọc authority/audit cục bộ.
`ct1_successor` kiểm JSON UTF-8 nghiêm, kiểu/refs, domain acceptance và mâu
thuẫn cục bộ, rồi join theo registry. 19 luật có đường hit tổng hợp ở01/02/03,
gồm PPE/hành vi; generic PPE/foreign/small vẫn chặn, cell unlisted không có
fallback general. Không kiểm chứng chân lý pixel bằng JSON/cue tự khai.

Public `parse_facts`, `evaluate_facts`, `lock_panel` không nhận GT hay metadata
miền. Replay bắt buộc source_commit, plan/ledger SHA, đủ plan80 ảnh/240 ADF
slots; slot chưa chạy giữ NOT_ATTEMPTED. `LockedSuccessorPanel` khóa trace F
v2 cùng projection exact-type v1 `LockedPanel`, không giả v1 Facts/Evaluation.
P/R01/AF giữ exactA, không downgrade hoặc chế nhãn khi A lỗi. Q truyền lỗi F;
SUCCESS có hit là HIT, no-hit là BLOCKED_SPEC, fullQ bị từ chối trước join truth.

`ct1_successor_scoring` gọi nguyên scorer/metric v1, giữ failed/undefined gates,
support precondition, hardFAIL precedence và cổng phụ AF/cost. Metadata BLOCKED
của v1 được đặt riêng `legacy_arithmetic_metadata`; coverage successor khóa theo
panel/spec/implementation, không cấp quyền chạy hoặc khẳng định hiệu quả ảnh thật.
Support minima do custodian cấp vẫn chỉ là precondition mô tả, không là grant.

`ct1_successor_run` dùng publication/bounded readers/archive primitives cũ,
không dùng admission/schedule/execute/restore48 AES. Journal mới có240 ordinal,
intent → tokens → raw/hash → parse/result. Partial/pending/consumed không được
gọi lại; reconstruct đọc raw, không tin kết quả parse đã lưu. Rehearsal là callback
CPU synthetic có tên rõ, không production predictor. Continuation kiểm archive/
source/plan/hash và destination exclusive; không chuyển grant Pilot48.

Revision sau audit Neon R1 sửa partial0/1-slot restore qua staging (ZIP nén32 MiB,
regular ZIP, binding sáu trường trước extract), tái tạo đúng240 thư mục trống
và chỉ công bố sau reconstruct. Jobs là chuỗi `jobs/001.json`…`004.json`
append-only có prefix hash; không khai trước job tương lai. Orphan pending đúng
regex giữ bytes, consumed/TECHNICAL_ERROR, không retry. `identity`, `slot_state`
là API đọc; result/memory thiếu raw và raw cùng call-failure bị từ chối.
Telemetry tùy chọn ghi diagnostic riêng; cleanup lỗi dừng controller, giữ raw.
CPU producer có begin/end và snapshot chunks; producer bận/unknown chặn export/
continuation. Đây là closure của callback synchronous, không biên bản process
live; `supervised_stability` kiểm receipt supervisor thật, gắn binding và dùng
primitive `stability` cũ, không tạo receipt hoặc grant.

Neon R2 đóng đủ11 phát hiện R1 nhưng tìm lỗi token record hợp lệ vượt64 KiB.
R3 dùng reader regular/single-link/no-follow riêng512 KiB cho `tokens.json`,
`raw.json` và pending đúng tên, nhất quán khi đọc slot, snapshot và kiểm closure;
controller/intent/result/memory/failure vẫn64 KiB. Giữ nguyên JSON publication
và biên4800 input +768 output tokens. Với ID sáu chữ số, ví dụ token record
135.630 byte khi seconds=1.0 (135.632 khi0.001);240 slot khoảng31,1 MiB. Expanded ZIP96 MiB chặn trước
verifier/giải nén, dành hơn64 MiB cho raw/metadata và snapshot/history bốn job;
ZIP nén vẫn32 MiB. Đây là trần admission riêng, không hứa nhận archive chứa
mọi record cùng đầy512 KiB. Kiểm thử CPU roundtrip full80/240 ở biên token,
archive expanded thực sự vượt32 MiB, không là model/ảnh thật hoặc quyền live.
Snapshot chunk key phải đúng `snapshot/NNN.json`; identity supervisor bị giới hạn
64 KiB trước parse; repo có `..` và relative import vượt package bị từ chối.

`ct1_successor_native` giữ nguyên Backend/checkpoint/load/generate, thay duy
nhất instance prompts ADF sau kiểm hash. A là C1 nguyên byte; D có checklist,
F chỉ pixels/schema hữu hạn. Probe ADF riêng kiểm token envelope80 cases khi
được cấp quyền tương lai. Mọi entry load/stage/probe/generate/native hiện tại
đều dừng `NOT_GRANTED` trước tác vụ model/private I/O, không có bool bypass.
Tokenizer/input-envelope thực tế, ABI/CUDA, checkpoint RAM và G0–G6 live chưa
chạy; không suy prompt ngắn hoặc CPU PASS thành native compatibility.

Tái lập từ repo root, process TEMP/TMP/TMPDIR/cache ghim D theo AGENTS:

```console
python -B -m unittest tests.test_ct1_successor tests.test_ct1_successor_preparation -v
python -B -m unittest tests.test_ct1_successor_revision -v
python -B -m unittest tests.test_ct1_successor_token_boundary -v
python -B -m unittest tests.test_ct1_e2 tests.test_ct1_coverage -v
python -B -m scripts.build_ct1_successor_notebook --commit <profile.source_commit> --check
python -B -m scripts.replay_ct1_successor --plan <synthetic_plan> --ledger <synthetic_ledger> --plan-sha256 <sha> --ledger-sha256 <sha> --source-commit <source_commit>
```

Builder tạo notebook development80 output rỗng `PREPARED_NOT_RUN`, gắn commit
source trước commit notebook để tránh tự hash. Profile niêm phong bảo thủ toàn
bộ Python trong package/scripts (cả lazy/dynamic native), cùng config nguồn;
CPU import allowlist hẹp hơn. Child `-I -B` kiểm toàn bộ hash/path trước bất kỳ
project import, rồi dùng sealed in-memory source loader, chặn module chưa seal.
Notebook tự tìm checkout từ cwd/parents, không cần sửa cell/path hoặc private
artifact. Đây là preflight chỉ đọc, không launcher Kaggle hay READY_FOR_GPU.

Notebook R1 gắn source `aa3ad8b` đã được thay bằng notebook R2 ở commit riêng;
source mới nằm trong `profile.source_commit`. Inventory253 file bắt buộc được
khóa trong implementation freeze, gồm config Qwen3 và relative import closure;
public preflight từ chối khóa thừa, thiếu inventory, path alias và sai kiểu/hash.
Reproducible `--check`, compile/outputs rỗng và child isolated được ghi trong
receipt đúng source; PREPARED_NOT_RUN không là native compatibility. Replay public đủ80/240 chứng
minh P02/P03 khác R01, cùng PPE/hành vi01; 137 packet hợp lệ,13 INVALID,
8 replay và6 guardrail là nghĩa vụ synthetic, không là cỡ mẫu thực nghiệm.

Giữ29 sealed v1, notebook/inventory v1, DECISIONS, original C1 và lịch sử bất
biến. Focused regression không thay full-suite: selected9 lịch sử và46/55 chưa
xác minh riêng giữ giới hạn cũ. Không upload/push/merge, GT/ảnh thật/TEST,
inference/GPU/Kaggle hoặc nghiên cứu mới. Native/code/notebook audit đúng HEAD
vẫn cần trước release; hiệu quả khoa học và dữ liệu development thật là bước riêng.
