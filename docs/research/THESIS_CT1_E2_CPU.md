# CT1 E2 · Chuẩn bị CPU trong PR #216

Owner cho triển khai CPU, kiểm thử tổng hợp và chuẩn bị notebook sau audit
SPEC_PASS. [Đặc tả R2](THESIS_CT1_E2_SPEC.md) và ba hash được khóa trong
[spec_freeze.json](../../configs/ct1_e2/spec_freeze.json). Biên nhận Neon
xác nhận phần CPU subset. Mọi đầu vào nghiên cứu và thẩm quyền chạy thuộc
cổng riêng.

## Hợp đồng CPU

- [ct1_e2_contract.py](../../safeshift/evaluation/ct1_e2_contract.py) kiểm
  freeze, dựng prompt A/D/F và xuất schema F. A giữ nguyên C1 và parser
  `p21-strict-classification-v1`. D dùng cùng tiêu chí C1 và checklist
  mới. F chỉ yêu cầu facts từ ảnh. Schema và prompt khóa bằng SHA-256 ở profile.
- [ct1_facts.py](../../safeshift/evaluation/ct1_facts.py) kiểm registry ký
  hiệu v1/R2 và parse JSON nghiêm. Các mối nối dùng subject, kind và part.
  Region chỉ dùng cho truy vết. Executor tích hợp không có tham số miền,
  GT hoặc các nhãn A/D. Ba luật Level01 phổ quát là đường hit hiện tại.
- [ct1_e2.py](../../safeshift/evaluation/ct1_e2.py) đọc plan và ledger đã
  niêm phong bằng `read_panel`, hoặc dùng `lock_panel` với bytes đã được
  xuất bền. Caller cung cấp source commit, SHA plan và SHA ledger từ custody
  đã khóa. Plan giữ thứ tự A/D/F của mỗi ảnh, không chứa GT. Ledger giữ
  exact slot identity, job/attempt, intent, chi phí, raw hash và trạng thái
  acquisition. Raw đã khóa được kiểm hash trước parse. Ô chưa có record
  giữ `NOT_ATTEMPTED`. Lưu digest `LockedPanel.seal()` trước khi custodian
  cung cấp nhãn thật cho scorer. Cùng SHA ảnh không được lặp trong plan.
  Mỗi attempt chạy nối tiếp phải có wall time dương nếu đã tiêu lượt, và
  tổng generation đã đo không được vượt wall time. Job qualification ghi
  `qualification` với `consumed_calls`, `measured_calls` và
  `measured_generate_ms` riêng. Lượt đã tiêu có lỗi kỹ thuật vẫn tính.
  Panel thiếu slot hoặc thiếu generation time của lượt đã tiêu giữ
  `UNVERIFIED` cho chi phí. API replay không tạo hoặc chạy cohort.
- [ct1_e2_scoring.py](../../safeshift/evaluation/ct1_e2_scoring.py) tái dùng
  metric locked với projection planned. `score_method` và `score_development`
  yêu cầu SHA prediction và `SampleRecord` đúng tập ID sau khi khóa. Q dùng
  operator record riêng và scorer từ chối cả phương pháp Q trước join.
  Development dùng phân số chính xác, có báo cáo F/D toàn N, tỷ lệ AUX
  theo A hợp lệ và joint availability theo planned. Nếu chưa có support
  precondition đã khóa, cổng chính trả `INCONCLUSIVE` và giữ chi tiết
  các guardrail trượt. Khi support đủ, một guardrail trượt làm cổng chính
  `FAIL` dù chỉ số khác không xác định. Cổng P−AF cần D đủ trạng thái
  planned, AF đạt guardrail và chi phí panel được kiểm. Kết quả cổng chỉ
  mô tả phép tính development và không cấp quyền chạy chiến dịch.

## Notebook

[Notebook chuẩn bị CPU](../../notebooks/SafeShift_CT1_E2_CPU_PREPARATION.ipynb)
dùng renderer CT1 hiện có và một profile ghim source commit, file SHA,
prompt/schema SHA, revision và envelope Pilot48. Tiến trình preflight
độc lập dùng stdlib kiểm profile, các thành phần đường dẫn và hash của
toàn bộ danh mục trước import. Mã dự án được biên dịch từ bytes đã kiểm.
Chạy preflight chỉ đọc
trong checkout đã review trên D. Có thể đặt `SAFESHIFT_CT1_REPO` tới chính
checkout đó. Dùng commit ghi trong ô profile để đối chiếu lại bytes.

```powershell
python -B -m scripts.build_ct1_e2_notebook --commit <source-commit-from-profile> --check
python -B -m unittest discover -s tests -p test_ct1_e2.py -v
```

Lần dựng đầu bỏ `--check` để tạo notebook nếu chưa có. Khi đã tồn tại,
dùng `--check` để verify. Profile `PREPARED_NOT_RUN` có guard kiểm
surface source/input/attempt/cap và từ chối native ngay cả khi đưa một
grant cũ hoặc một grant có hình thức hợp lệ. Notebook không gắn Input,
không gọi bootstrap hay hành động từ xa.

Call trap trong test xác minh đường chuẩn bị hiện tại từ chối yêu cầu
trước khi gọi backend. Đây là kiểm tra guard đóng. Kiểm thử tích hợp
loader/generate A/D/F thật còn chờ route native tương ứng.

Phần native còn thiếu một release riêng với plan và luật đã duyệt,
exact grant/custody, và profile runtime chạy thật cho A/D/F. Runtime
Pilot48 giữ nguyên, gồm backend lên lịch prompt A/E/S và controller 48 ảnh.
Chuẩn bị CPU tái dùng các hằng generation 4.800 input/768 output, parser
A, ràng buộc hồ sơ và renderer. Trước release mới, cần review đường nạp
prompt A/D/F vào backend, journal/thu hồi và seal/export cho series mới.
Không có provider submit, native backend giả hoặc đường chạy vượt guard.

`safeshift/fulltrain/ct1_checkpoint.py`,
`docs/research/THESIS_CT1_NATIVE_RUNBOOK.md` và
`tests/test_ct1_native.py` xuất hiện trong diff PR #216 do merge lịch sử
`08b88514` giữ thay đổi đã có ở nhánh local. Các tệp đó giữ nguyên kể từ
freeze `76a728d8` của CT1 E2.

| Cổng | Bằng chứng trong phase CPU |
| --- | --- |
| G0 | SPEC_PASS cho CPU subset. Quyền dữ liệu, expert, scientific coverage và grant live còn thiếu. |
| G1 | Render/compile notebook và kiểm SHA profile offline. Exact-source audit ứng viên CPU còn chờ. |
| G2 | Khóa revision và envelope. Tokenizer offline đúng revision, native processor, weights và CUDA chưa kiểm. |
| G3 | Fixture tổng hợp cho parser, fusion, replay/seal và guard. Không rehearsal journal/export native mới. |
| G4–G6 | Live preflight, qualification và release/hậu kiểm chưa thực hiện. |

Với registry này P và R01 có cùng nhãn. Chiến dịch P đủ mức giữ
`BLOCKED_SCIENTIFIC_COVERAGE`. Nhánh Q không hit vẫn `BLOCKED_SPEC`.
Các kết quả test CPU dùng fixture tổng hợp và chưa đo hiệu quả khoa học.
