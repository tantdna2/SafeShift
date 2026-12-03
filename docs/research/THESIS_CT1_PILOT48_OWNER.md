# CT1: chuẩn bị pilot 48 ảnh cho Owner

Phạm vi Owner giao ngày 01/12/2026: chuẩn bị notebook, kiểm thử CPU và audit
Hydrogen trên cùng Draft PR #216. Không upload, chạy Kaggle/GPU, inference thật,
chấm GT, mở TEST hoặc merge trong task này. Notebook có thể thực thi khi Owner
mở phạm vi chạy; việc chuẩn bị hay audit kỹ thuật không cấp quyền chạy thay Owner.

## Nguồn và cấu hình

Luồng mới `CT1_DIRECT_PILOT48_V1` dùng controller
[`ct1_pilot.py`](../../safeshift/ct1_pilot.py) được nén và niêm phong riêng trong
notebook. Core vẫn là commit `60aea07ceb1e92deaa336be1419dcc1ea5e035b9`, capsule
`3c5e97da4d09d53af93d3f53f51c877f7923fe9435fca2cabe0ea91cf42c8f99` của Dataset
`nguynanhtn/ct1-reviewed-source/10`. Đây là hai thành phần có commit/hash riêng;
không gắn nhãn controller mới là source v10. Không cần upload lại source/runtime.

Gắn năm Input private đã có: source v10 và `ct1-train48`,
`ct1-qwen-checkpoint`, `ct1-qwen-software`, `ct1-qwen-cpu-runtime` đều v1.
Chỉ cohort mù có plan SHA
`a4e1ec60eb966133748b4ee9c145cff7e6ab1d2aaae929d796af8c0d6dbfa4a5` được nhận.
Envelope 144 processor call đã kiểm đủ 48 PNG được khóa SHA
`95caa8e4771bfb35af7445933bf4986e73c8023fe6c5b439c5ae75510d906e56`.

Model/revision, FP16, SDPA, device map, prompt C1/A/E/S, thứ tự hoán vị nhánh,
processor, tokenizer, parser và quy tắc INVALID giữ nguyên. Backend core gọi
`generate` greedy, EOS tự nhiên, tối đa 768 token. Không dùng `min_new_tokens`,
mask EOS hoặc probe tổng hợp trong pilot. Proxy processor chỉ kiểm token/hash/grid
trên CPU rồi trả lại chính tensor ban đầu, trước transfer và native intent.
Không có GT, nhãn thật, chấm điểm hoặc TEST trong notebook/Output.

Lượt v5 đã đo 144 prefill thật; diagnostic riêng đã chạy ba lượt tổng hợp đủ 768
token. Hai bằng chứng này không phải kết quả pilot và không được nhập vào journal.
GPU 1 từng chỉ còn 208,8 MiB trống trong mẫu prefill. Chưa chứng minh 144 câu trả
lời tự nhiên, độ đúng, chất lượng A/E/S hoặc đủ thời gian một job. Backend SDPA
thực tế vẫn `NOT_PROFILED`; không suy đoán chính sách host balloon đã được sửa.

## Ngân sách và dừng

Mỗi job tối đa 90 phút, hai T4, Private, Internet Off. Controller dùng mốc từ
cell đầu: deadline 5100 giây, child worker dừng trước đó 125 giây để reap/xuất,
outer subprocess 5250 giây và notebook alarm 5300 giây. Alarm không bọc
`supervision.run()` hoặc quá trình đóng group. Provider/OS không phản hồi có thể
ngăn việc ghi cuối; không bảo đảm ZIP sau mọi dạng mất VM.

Mỗi call có Timer riêng tối đa 600 giây, nằm trong deadline worker. Trước khi
ghi intent mới phải còn hơn `max(600, 1.25 × thời gian call dài nhất trong job) + 15`
giây. Đây là giới hạn vận hành, không đổi cấu hình sinh. Nếu thiếu thời gian,
dừng trước call, giữ phần đã trả về và xuất ZIP sau khi các group đã đóng.
Không tự gửi job kế tiếp. Nếu mọi câu đều dài như diagnostic ép 768 token,
ước lượng thô vượt nhiều giờ; không hứa 144 câu sẽ xong trong một job 90 phút.

Setup prebuilt và reclaim runtime/wheel giữ đúng cơ chế đã PASS. Không staging
checkpoint. Gate 16 GiB trước model load và từng boundary direct reader, R5 có
giới hạn, các gate VRAM/pre-call core giữ nguyên. Các toán hạng là số đo tuần tự,
không phải bằng chứng duy trì sàn RAM liên tục trong toàn inference.

## Journal và tiếp tục

Một series có đúng 144 ô. Từng ô có intent, tokens, raw, result, memory/failure.
Raw cùng hash tokens được công bố bền vững trước parser và telemetry. Lỗi cleanup
dừng trước call kế, ghi `call-stop.json` riêng ở root thay vì `failure.json` vào
ô đã RETURNED; lỗi telemetry tùy chọn không xóa raw. INVALID và cap-hit giữ
nguyên, không retry để tìm câu trả lời thuận lợi.

Mọi intent, failure, pending file hoặc tokens thiếu raw đều được giữ. Tokens thiếu
raw không được decode lại trên VM mới; ô đó là `TECHNICAL_ERROR`. Chỉ ô thật sự
`NOT_ATTEMPTED` mới được gọi. `runs.json` giữ bốn trường/case-arm đúng giao diện
evaluator cũ. Coverage `PILOT144_COMPLETE` chỉ nghĩa 144 ô RETURNED; chất lượng
phân loại và scientific utility là đánh giá riêng, không được ép PASS bằng parser.

ZIP có trần 64 MiB nén, 96 MiB giải nén, tối đa 2200 tệp. Tokens có trần 256 KiB
vì prefix + returned IDs pretty JSON có thể lớn hơn 64 KiB; các record khác vẫn
có trần riêng. Không dùng `ct1_run.restore()` cũ với giới hạn/authority khác.
Trước giải nén/hash nội dung, kiểm member allowlist, traversal, duplicate, file
type và tổng dung lượng; không nhận ảnh, weights, GT hoặc TEST. SHA/CRC, binding,
closure receipts và accounting/runs của cha phải khớp. Chỉ chép journal calls vào
job mới; receipts mới không được lấy từ group cũ.

Builder continuation cần collection terminal xác thực, code notebook cha khớp,
ZIP/sidecar và Output cha. Registry local giữ preparation intent từng ordinal,
collection witness và phát hiện fork/duplicate preparation. Registry này không
phải khóa phân tán giữa VM: Owner phải dừng phiên trước, chỉ chạy một notebook
đã chuẩn bị một lần. Thiếu/mâu thuẫn history chặn continuation; không sửa counter,
hoàn quota hoặc biến remote deletion thành terminal proof. Nếu group chưa chứng
minh đóng thì giữ `LOOSE_UNVERIFIED_GROUP`, không tạo ZIP có thể resume.

## Công cụ chuẩn bị và thu thập

Từ checkout đúng PR/commit, dùng các đường dẫn artifact đã được Operator xác minh:

```console
python -B -m scripts.build_ct1_pilot_notebook --commit <pilot-HEAD> --envelope <sealed-cpu-envelope.json> --plan <sealed-plan.json> --registry <local-registry> --output <new-output-folder>
```

Chỉ continuation mới thêm `--parent-collection <collection.json>` cùng
`--parent-notebook <prepared-parent.ipynb>` và `--parent-mount /kaggle/input/<parent-output-slug>`.
Phải dùng cùng registry và đúng parent; không sửa cell OWNER bằng tay hoặc tự đặt
trạng thái `COLLECTED`. Việc thiếu registry cần đối soát riêng, không tự khởi tạo
series mới để bỏ qua phần đã chạy.

Sau khi Owner mở phạm vi, import notebook và Quick Save, Operator kiểm chỉ đọc:

```console
python -B -m scripts.collect_ct1_pilot --job nguynanhtn/<slug> --version <v> --notebook <prepared.ipynb> --output <new-verification-folder> --verify-only
```

Verifier chỉ xác nhận source/settings, không cấp execution authority hoặc chứng
minh exact Input versions từ GetKernel unversioned refs. Cần receipt Dataset và
content seals trong VM. Chỉ sau terminal thật mới bỏ `--verify-only` để thu ZIP.
Missing ZIP/closure, source sai hay API mơ hồ đều HOLD, không tự Run lại.

Handoff Owner tối đa ba bước khi được mở lượt chạy:

1. Stop phiên cũ; import đúng notebook, chọn Private · T4×2 · Internet Off và năm Input đã khóa (thêm Output cha nếu continuation), rồi Quick Save.
2. Operator xác minh chỉ đọc source/settings/Input; Owner Run một lần trong phạm vi được duyệt.
3. Tải ZIP và checksum, Stop Session; thu/audit trước mọi continuation.

## Điều kiện nghiệm thu chuẩn bị

CPU synthetic: 144 ô, parser/evaluator, raw-before-parse, optional telemetry,
cleanup, intent/token ambiguity, 135 KiB tokens, parent SHA/CRC/accounting,
unsafe ZIP/payload, registry forks, deadline, real Linux group closure và export.
Tiny HF CPU kiểm EOS tự nhiên/kwargs/hook, không dùng fixture thay fit GPU thật.
Hydrogen audit đúng HEAD + notebook + capsule/aux/envelope và ghi skip rõ ràng.
Không chạy lại 750 tensor parity hoặc processor 48 ảnh khi source/bằng chứng không đổi.
Audit chuẩn bị và kết quả GPU cũ không tự thành pilot native/scientific PASS.
