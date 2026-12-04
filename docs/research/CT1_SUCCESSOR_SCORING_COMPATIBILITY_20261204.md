# CT1 Successor CPU Scoring Versioned Compatibility Binding (v3 / R2)

## Phạm vi và mục tiêu
Tài liệu này mô tả cơ chế gắn kết phiên bản (`versioned reachability compatibility binding`, phiên bản bằng chứng `v3` sau sửa `F1–F5`) cho `safeshift/evaluation/ct1_successor_scoring.py` nhằm khắc phục `IntegrityError: SHA-256/size mismatch` khi chấm điểm các hợp đồng `v1..v5` trên CPU.

- **Chỉ thuộc lớp CPU scoring hạ nguồn**: không sửa đổi bất kỳ hợp đồng native, prompt, parser, wire codec, bộ đánh giá (`ct1_successor.py`), số học metric/ngưỡng (`ct1_e2.py`, `ct1_e2_scoring.py`), hay cấu hình GPU/Kaggle/notebook của qualification phiên bản 21 (`source_commit = 13455744fd36d5ed9c7620e8762118b9733d1b46`).
- **Bảo toàn toàn bộ bản ghi trước**: `configs/ct1_e2/successor_cpu_reachability.v1.json` (`ecc4cbdc...`, lịch sử trước Wire v5), `configs/ct1_e2/successor_cpu_reachability.v2.json` (`9c2ffdff...`, R1), và toàn bộ freezes `v1..v5` đều giữ bất biến 100%.

## Cơ chế chứng minh toàn diện, fail-closed và portable (không vòng băm)
1. **Đồ thị phụ thuộc một chiều (DAG, không self-hash cycle)**:
   - `safeshift/evaluation/ct1_successor_scoring.py` ghim chặt `REACHABILITY_SHA` của `configs/ct1_e2/successor_cpu_reachability.v3.json`, `PRIOR_REACHABILITY_V2_SHA` của `v2`, và `HISTORICAL_REACHABILITY_V1_SHA` của `v1`.
   - `configs/ct1_e2/successor_cpu_reachability.v3.json` ghim chặt SHA-256 của 3 mô-đun bất biến (`ct1_successor.py`, `ct1_successor_contract.py`, `ct1_successor_wire.py`), 3 tệp đặc tả `SPEC_FILES`, và toàn bộ 5 mục hợp đồng `v1..v5`.
   - Không phụ thuộc `.git` hay mạng ở thời điểm chạy, hoạt động trực tiếp trong bản sao capsule độc lập.
2. **Kiểm tra nhất quán panel–hợp đồng và toàn vẹn đĩa thống nhất trên cả 4 API công khai (`F1`, `F2`, `F4`)**:
   - `coverage`, `score_method`, `cost_summary`, và `score_development` đều chạy cùng bộ xác thực `_verify_and_build_coverage()` (riêng `score_method` từ chối `Q` và phương pháp không hợp lệ trước khi chạm `samples`).
   - Kiểm tra chặt chẽ toàn bộ `LockedSuccessorPanel`: đúng `80` ca và `80` mục `evidence`, `<= 4` job kỹ thuật (bảo toàn đúng trần 4 job kế thừa của `ct1_e2`), khớp hoàn toàn `240` `SlotIdentity` với `checked_contract(version=v)`, nhất quán `evidence`/`Stage`/kết quả suy diễn `P`/`R01`/`AF`/`Q` và `ct1_e2._attempt_costs`.
   - Kiểm tra chính xác kiểu `type(...) is int` (chặn `bool`/`float` như `True == 1`, `137.0`, `19.0`) và xác thực ngữ nghĩa toàn bộ **5/5 mục** `contracts["1".."5"]`.
3. **Bằng chứng tái lập đầy đủ (`F5`)**:
   - Chạy `python -B scripts/generate_ct1_successor_reachability.py --verify` để tái kiểm:
     - `137` valid fixtures × `5` phiên bản: exact canonical round-trip (`strict_json(ev.facts) == case["facts"]`), parity đầy đủ toàn bộ `22` luật truy vết (`ev.trace`, `domain_status`, `selected_domain`, `cue_ids`), khớp toàn bộ `case["expected"]` oracles, và khớp 100% 19-rule HIT `witnesses` với `v1`.
     - `13` `parse_invalid_cases` × `5` phiên bản: mọi raw payload đều `INVALID`; và 9 ca có cấu trúc được ánh xạ cơ học không tự sửa sang wire `v3/v4/v5` (không gọi encoder chỉ-nhận-canonical-hợp-lệ) đều giữ `INVALID`.
4. **Giới hạn bằng chứng**:
   - Bản ghi `v3` chỉ là **bằng chứng tổng hợp trên CPU** (`SYNTHETIC_REACHABILITY_VERIFIED_NOT_REAL_IMAGE_EFFICACY`), **không** chứng minh hiệu lực trên ảnh thật, hữu ích thị giác hay cấp quyền chiến dịch (`authorization: "NOT_GRANTED"`).
