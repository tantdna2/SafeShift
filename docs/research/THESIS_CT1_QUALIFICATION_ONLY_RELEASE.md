# Qualification-only release v1 · điều kiện, chưa runnable

Scope duy nhất: một job≤5400s từ code cell đầu, ảnh đầu manifest đã khóa,
ba call A/D/F khi thành công; failure giữ partial và không retry. Bốn job của
campaign gồm qualification/lỗi không đổi. Không mở development/continuation.
Không sửa policy19/C1/GT/metrics/schema/prompts/revision/FP16/SDPA/caps.

`run_ct1_qualification.py` dùng sealed importer R2 rồi validation receipt trước
config/private image/scratch. Notebook chứa profile byte-pinned; profile chỉ có
`qualification_release_sha256` sau khi Root xác minh quyền thực và audit đúng
source. Receipt niêm phong source/plan/envelope/implementation/ảnh đầu/arms/
attempt cố định/1job/3calls/5400s/4job campaign và chứng từ rights, exact audit,
Owner authority, lịch sử không consumed/unknown. Rights phải bao phủ80 assets
được upload theo asset-plan, private Kaggle Owner UI; inference vẫn chỉ một ảnh.
Không dùng bool/env/old grant.
Hash ràng buộc bytes, không tự xác thực quyền pháp lý: Root phải kiểm chứng
references và SHA của chứng từ ngoài trước khi gọi builder với receipt đã duyệt.
Builder không ký hay tạo receipt phê duyệt. Gói hiện tại pin=null, BLOCKED.

Receipt không tồn tại là blocker thực. Test chỉ tạo `SYNTHETIC_CPU_FIXTURE_NOT_EXTERNAL_EVIDENCE`,
không đóng gói fixture ấy vào source/Inputs thật. Một receipt mới phải được audit
cùng notebook/profile mới trước dùng. Không Owner sửa cell/path/hash hoặc tắt guard.
Không phân tán claim qua VM: attempt cố định/exclusive Output chặn rerun trên VM
hiện tại; Operator phải kiểm provider/history/Stop Session, không suy từ local pin
sang exactly-once trên VM khác. Consumed hoặc unknown không có retry authority.

Final-binding R2 dùng rights status đúng đối soát:
`OWNER_SCOPE_GRANTED_NO_CONCRETE_EXTERNAL_PROHIBITION_ESTABLISHED`, không tự nhận
legal clearance phổ quát. Operator history chỉ là quan sát cục bộ tin cậy của
Root: `LOCAL_NEW_RELEASE_NO_PRIOR_CONSUMED_PROVIDER_UNQUERIED`. Trước khi bind,
Root gắn source/attempt mới cụ thể và xác minh không có local release đã finalized
hoặc consumption trước đó cho release này; Owner chỉ chạy một lần và Stop Session
trước collection. Đây không phải kết quả tìm mọi job Kaggle hay distributed lock.
Receipt metadata chính thức của Root ngày03/12/2026 07:43:44UTC xác minh owner/private
identity và availability của đúng3 Input `/1` tại thời điểm đó. Không suy từ list
metadata sang content hashes/VM mount/fit hoặc lịch sử job provider; content vẫn
phải qua pinned VM gate. Writer không gọi API.

Markdown notebook rẽ nhánh theo pin: absent giữ BLOCKED; bound hiển thị đúng
qualification-only Owner-run cùng pin, prerequisite exact audit/source binding,
one-time/Stop Session và VM gates pending. Không mở scope hay bỏ cổng thực thi.

Reuse setup/runtime/wheelhouse/direct VerifiedCheckpoint/Backend/instance ADF,
supervisor/journal/export R2. Child chỉ setup/probe/worker. Probe trong **cùng job**
kiểm RAM/storage/ABI/driver/CUDA/processor một ảnh ADF và atomic no-replace trên
working+scratch trước load. Không standalone GPU preflight job. Scratch dưới/tmp,
output chỉ bounded journal/operations/status, không runtime/venv/checkpoint copy.
Worker cần probe process closure + FS proof, giữ watchdog600/ready900/export125.
Export qualification kết thúc trước cell-start+5385s, chừa15s trước outer5400s;
receipt export_ms/status ghi cả thành công và partial/failure khi filesystem còn
ghi được. Driver580.178.04 vẫn fail-closed; environment failure tiêu job, không refund.
Mỗi call raw tokens→raw durable→cleanup→bounded VRAM memory như R2.
Final status phân biệt đủ3 measured và incomplete; collection vẫn PENDING cho tới
Operator xác minh terminal và Stop Session receipt. Không biến CPU mock thành native.

Builder `scripts/build_ct1_qualification_release.py` dùng source commit riêng và
notebook binding commit sau; không copy80 ảnh. Hai Dataset conditional: source
mới (code/profile/qualification-plan), opaque assets R2 nguyên83 file. Plan mới
chỉ đổi source commit; asset_binding giữ source/plan/envelope R2 và bắt cases/
order/runtime/generation giống hệt. Ba Input nặng reuse lịch sử checkpoint/1,
software/1,cpu-runtime/1; availability hiện tại UNKNOWN. GT private không attach.

Owner chỉ thao tác sau rights+exact-source audit+release:

1. Upload: kiểm release receipt; upload private source mới và opaque assets đúng
   folder đã niêm phong; giữ Dataset versions/SHA. Không upload GT/master/TEST.
2. Qualification: import notebook bound+attach2new/3reused Inputs, Internet off,
   T4×2 theo release; Save & Run All **một lần**; Stop Session và giữ toàn Output.
3. Handoff: giữ journal+operations+status/sidecar; ghi provider version/terminal
   status+Stop Session receipt; Operator kiểm hash và thu về D trước bước nào khác.

Không có run/upload hiện tại. Thiếu rights/site/privacy/cloud clearance, Owner
exact run authority hoặc audit đúng source → BLOCKED trước private Inputs. CPU
không chứng minh VM FS/ABI/CUDA/RAM/VRAM/EOS/latency hay full240 đủ4×90phút.

Owner bổ sung trực tiếp03/12/2026 qua Root (`msg_3b4bae485b84`) cấp quyền trong
phạm vi project/custody/private-Kaggle/release cho đúng qualification nêu trên,
không hỏi lại quyền chung. Không giả GitHub comment hay chữ ký bên thứ ba.
Sau audit exact-source PASS, Root có thể bind receipt theo quyết định này mà
không xin lại Owner. Gói hiện tại vẫn pin=null do audit triển khai còn pending;
đây không phải tuyên bố Owner chưa cho phép. Chỉ hạn chế bên thứ ba cụ thể và
áp dụng thực sự mới là blocker quyền riêng, không biến bất định chung thành
yêu cầu mới xin mọi site/cá nhân/học vụ cho phép.

F768 diagnostic tokenizer-only đếm exact raw strings compact và pretty (production
giữ decoded string, không serializer chuẩn hóa). Validate bằng frozen parser/schema,
tách schema5117token không nằm trong prompt và prompt539/605/802 khỏi output.
Ví dụ hợp lệ entity-heavy có thể vượt768; không tune/đổi cap/schema/prompt và
không gọi đây là tỷ lệ AUXfail hoặc kết quả model. E1/E2 ghép cặp80 vẫn future;
E3 diagnostic tổng hợp giữ giới hạn, E5 khóa bytes/provenance; không confirmation.

Skills: experimental-design giữ một ảnh/3call và estimand kỹ thuật; critical-thinking
tách metadata/license và rights, count và behavior; peer-review dùng deny/tamper,
phase/FS-before-load/public subprocess counterexamples; ml-paper-writing ghi
measured tokenizer/CPU synthetic/inherited audit/unknown VM riêng. Không chọn phương pháp.

## CPU repair sau lỗi Owner version3 — 03/12/2026

Log version3 cho thấy source check PASS rồi discovery checkpoint dừng trước
job journal/setup/probe/load: Input checkpoint `/1` có đúng16 tệp dưới revision
`0c351dd01ed87e9c1b53cbc748cba10e6187ff3b/`, không có sidecar local
`checkpoint-receipt.json`. Không cần tạo receipt giả hoặc upload lại weights.
`ct1_development_live.checkpoint_input` nay dùng enumeration mount có giới hạn
và kiểm alias để nhận một snapshot exact-revision duy nhất ở flat hoặc
`datasets/<account>/<slug>/`. Metadata được kiểm đủ inventory/size/hash bằng
`qwen.verify_snapshot(weights=False, permit_unread_weights=True)`; nếu receipt
lịch sử có mặt thì vẫn phải khớp đầy đủ và đúng parent của snapshot.
Discovery không xác nhận bytes của weights: cổng `VerifiedCheckpoint` tại loader
vẫn hash các shard và giữ descriptor/custody trước materialization, không đổi.

Tests `test_ct1_checkpoint_input.py` chỉ dùng snapshot16-file tổng hợp nhỏ,
bao gồm layout thật, ambiguity, alias/junction/hardlink, sai revision/metadata,
receipt mismatch, shard corruption và marker của các Input khác ở namespace nested.
Đây là CPU candidate, chưa phải live/VM/model PASS. Source thay đổi cần audit và
binding kỹ thuật mới; không sửa packet/receipt/notebook đã phát hành hoặc cấp quyền
rerun từ bản sửa. Version3 thất bại trước model không hoàn lại provider job;
version2 CANCEL_ACKNOWLEDGED, ai hủy và VM call count ngoài evidence vẫn UNKNOWN.
Giữ mọi lịch sử và quota, không tự dùng attempt cũ hay chạy job tiếp theo.
