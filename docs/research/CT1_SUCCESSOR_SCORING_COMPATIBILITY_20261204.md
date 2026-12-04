# CT1 Successor CPU Scoring Versioned Compatibility Binding (v2)

## Phạm vi và mục tiêu
Tài liệu này mô tả cơ chế gắn kết phiên bản (`versioned reachability compatibility binding`) cho `safeshift/evaluation/ct1_successor_scoring.py` nhằm khắc phục lỗi `IntegrityError: SHA-256/size mismatch` khi chạy `cost_summary` hoặc `score_development` sau khi các hợp đồng nối tiếp được nâng cấp từ `v1` đến `v5` (Wire v5 Hybrid).

- **Chỉ thuộc lớp CPU scoring hạ nguồn**: không sửa đổi bất kỳ hợp đồng native, prompt, parser, wire codec, bộ đánh giá (`ct1_successor.py`), số học metric/ngưỡng (`ct1_e2.py`, `ct1_e2_scoring.py`), hay cấu hình GPU/Kaggle/notebook của qualification phiên bản 21 (`source_commit = 13455744fd36d5ed9c7620e8762118b9733d1b46`).
- **Bảo toàn bản ghi lịch sử**: `configs/ct1_e2/successor_cpu_reachability.v1.json` (`ecc4cbdc752f5f004a4358367e2bb21549c8a4b96e93f6bea3462e889220d374`) và mọi tệp freeze `v1..v5` giữ bất biến 100%.

## Cơ chế chứng minh và kiểm chứng portable (không vòng băm)
1. **Đồ thị phụ thuộc một chiều (DAG, không self-hash cycle)**:
   - `safeshift/evaluation/ct1_successor_scoring.py` ghim chặt `REACHABILITY_SHA` của `configs/ct1_e2/successor_cpu_reachability.v2.json` và `HISTORICAL_REACHABILITY_V1_SHA` của `configs/ct1_e2/successor_cpu_reachability.v1.json`.
   - `configs/ct1_e2/successor_cpu_reachability.v2.json` ghim chặt SHA-256 của 3 mô-đun đánh giá bất biến (`ct1_successor.py`, `ct1_successor_contract.py`, `ct1_successor_wire.py`), 3 tệp đặc tả (`successor_rubric_fixtures.v2.json`, `successor_rules.v2.json`, `successor_facts.schema.v2.json`), và toàn bộ 5 mục hợp đồng `v1..v5` (`implementation_sha256`, `facts_parser`, `policy_sha256`, `facts_schema_sha256`, `facts_wire_schema_sha256`, `prompt_f_sha256`, `witnesses_sha256`).
   - Không phụ thuộc `.git` hay mạng ở thời điểm chạy, nên hoàn toàn portable trên mọi môi trường CPU/notebook dùng chung.
2. **Tái lập xác định**:
   - Chạy `python -B scripts/generate_ct1_successor_reachability.py --verify` để tái chạy cả 137 synthetic rubric fixtures qua public `evaluate_facts` trên tất cả 5 phiên bản `v1..v5` và kiểm khớp từng byte với `configs/ct1_e2/successor_cpu_reachability.v2.json`.
3. **Giới hạn bằng chứng**:
   - 19 đường luật đạt được trong bản ghi `v2` chỉ là **khả năng đạt được tổng hợp trên CPU** (`SYNTHETIC_REACHABILITY_VERIFIED_NOT_REAL_IMAGE_EFFICACY`), **không** chứng minh hiệu lực trên ảnh thật, **không** xác lập hữu ích thị giác, và **không** cấp quyền chạy chiến dịch (`authorization: "NOT_GRANTED"`).
