# CT1 · Đặc tả ứng viên v1 cho PR #216

**02/12/2026 · SPEC_CANDIDATE R2 · Chờ tái audit độc lập đúng hash.** Phạm vi
nghiệm thu là hợp đồng kỹ thuật cho phần quy tắc đã có đủ căn cứ. Quyết định
Owner trực tiếp qua chat ngày 02/12/2026 được ghi tại
[DEC-20261202-OWNER-CT1-SPEC-GATE](DECISIONS.md#dec-20261202-owner-ct1-spec-gate)
với task và dispatch Orca đã chuyển chỉ thị.
Sau SPEC_PASS được triển khai, kiểm thử CPU và chuẩn bị notebook trong
PR #216 để audit độc lập. Quyền chạy model, mở dữ liệu, release và xác nhận
khoa học có cổng riêng.

## 1. Nguồn và giả thuyết

Nguồn C1/Pilot48 là Draft PR #216 tại
[`99b753b02fce46a2e5cf65cbec55ab9be8452ac0`](https://github.com/tantdna2/SafeShift/tree/99b753b02fce46a2e5cf65cbec55ab9be8452ac0).
A dùng nguyên byte [C1](../../configs/pilot/classification_c1.txt), SHA-256
`816a9c2602fc6ab8c4589a0df22b9d7063f9427b7bda2554788f8c92a95bfbe3`.
Model chung `Qwen/Qwen3-VL-8B-Instruct`, revision
`0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`. Giữ bốn nhãn canonical,
A/E/S lịch sử và [kết quả đã khóa](THESIS_CT1_PILOT48_SCIENTIFIC_RESULTS.md).

P là ứng viên chính vì tách quan sát từ ảnh khỏi ánh xạ C1, và có thể sửa
thiếu cảnh báo trong khi giữ mức của A hoặc nâng lên. Kiểm P so với A trước,
rồi so với AF để xem lợi ích có đáng cho một lượt facts. Các cách giải thích
cạnh tranh là D có thể cung cấp tín hiệu tương đương, F có thể bỏ sót cùng cue
với A, và cả F/D có thể nhận sai hành vi, miền hoặc vật liệu. Ba nhánh dùng
cùng model nên lỗi có thể tương quan.

Pilot48 là TRAIN đã phơi nhiễm. Báo cáo khả thi khóa ghi A recall01 4/20,
trong đó 15/20 GT01 bị A đưa về 02. Marker lửa/khói/gục xuất hiện ở 0/15 ca
trong nhóm đó theo nguồn annotation đã dùng. Đây là số marker hồi cứu, chưa
kiểm tra độ thấy rõ của ảnh và chưa đo F. TXT, folder và GT có thể mâu thuẫn.
Ví dụ TXT nói làn xe cơ giới còn C1 yêu cầu làn nhanh. Sự khác biệt wording
chưa xác lập lane trong ảnh và chưa quyết định GT sai. Giữ những ca đó để
chẩn đoán nếu có quyền. Mốc 3/15 hoặc 2/6 đã được rút khỏi tiêu chí. Không dùng
Pilot48 để sửa bảng hoặc chạy thử candidate trước khi freeze.

Nguồn chỉ đọc nằm tại `data/processed/` của worktree nghiên cứu CT1 E2.
Receipt ghi các hash đã đối chiếu từ `ct1-feasibility-20261202/DELIVERY_LOCK.json`.
Báo cáo khả thi SHA-256
`5dd4eeb95bd045d31f171d86ce9700ef5303b89816f86059fc4c2ad39a72d003`
dẫn tới kiểm kê C1, bảng coverage, hai review cuối và hai vòng tổng hợp.
Kết quả tại đây là đặc tả, chưa có đo native D/F hay kết quả candidate.

## 2. Bảng C1, tiền đề và thứ tự áp dụng

[Registry v1](../../configs/ct1_e2/c1_rules.v1.json) là bản kiểm kê từ đoạn
mô tả chung và bảng năm ngành của C1, gồm ID, nguyên văn cue, mức từng cột,
điều kiện và trạng thái. Thứ tự cột cố định. `null` là không có mức trực
tiếp cho ID hàng. Với `FOREIGN_OBJECT` chưa xác định loại vật,
`parenthesized_example_columns` ghi rằng C1 có mục vật lạ kèm ví dụ ở
than, điện và luyện kim, cùng mức gốc của mục đó. Các ô có metadata này
giữ `BLOCKED_POLICY` khi đọc hàng cha, không ghi `UNLISTED` và không cho
hit. `null` không có metadata tương ứng nghĩa là **unlisted** cho ID hàng.
Các hàng con trong ngoặc và yêu cầu chai nhựa riêng ở hầm được ghi rõ.
Level04 gắn điều kiện toàn cảnh. Registry không thêm mục từ “etc.”, không
chuyển “mask” ngành với “face mask” chung thành đồng nghĩa bao quát, và giữ
nguyên ý C1 khi A đọc prompt gốc.

| Phạm vi | Tiền đề tối thiểu và hiệu lực trong v1 |
| --- | --- |
| Lửa hở, khói, người gục | Ba luật `enabled` có Level01 trong mọi cột và mô tả chung. Cần witness trực tiếp và rõ ở vùng quyết định. Tia lửa/ánh hàn, hơi/sương, tư thế quỳ/ngồi hoặc đang làm việc mà chưa phân biệt được giữ unknown. Đây là đường chạy subset trên ảnh công nghiệp được cấp quyền sau này, với scope nguồn kiểm ở custody. |
| Rò dầu, đọng dầu, đọng nước | `conditional`. Cùng vùng phải thấy rõ loại chất lỏng và trạng thái rò hoặc đọng. Vệt ướt, phản chiếu hoặc không phân giải dầu/nước/rò/đọng giữ unknown. Có thể ghi hai witness độc lập nếu thực sự thấy hai hiện tượng. Dùng ô ngành đã xác lập, ví dụ đọng nước ở điện là 02. |
| Cửa tủ mở | `conditional`. Quan sát cửa mở rõ của cùng tủ. Mặt dưới hoặc vỏ tháo mà chưa phân biệt được giữ unknown. C1 có 02 tại hầm và điện. F v1 chưa biểu diễn được ngoại lệ nghiệp vụ, nên evaluator tích hợp giữ `BLOCKED_POLICY/CABINET_OPERATIONAL_EXCEPTION` kể cả khi premise thị giác rõ. |
| Dùng điện thoại, hút thuốc | `blocked: BEHAVIOR`. Cùng người/vật/hành vi, phân biệt cầm với dùng, vật giống thuốc với đang hút. Ranh giới hành vi còn chờ quyết định. |
| Mũ, găng, mask và PPE chung | `blocked: PPE_REQUIREMENT`. Cùng người và vùng đầu/tay/mặt tương ứng, thấy rõ thiếu trong vùng đó. Vật PPE ở chỗ khác hoặc người khác không cung cấp bằng chứng cho witness này. Vai trò/khu vực, phạm vi yêu cầu PPE, mức theo mask và quy tắc cha/con còn chờ quyết định. |
| Xe không động cơ trong làn nhanh | `blocked: FAST_LANE`. Cùng xe, loại không động cơ, quan hệ xe trong làn và bằng chứng làn nhanh. Làn xe cơ giới không suy ra làn nhanh. |
| Gỗ và kim loại | `blocked: WOOD_METAL`. Phân biệt vật rời với bộ phận kết cấu/thiết bị hợp lệ. Wording C1 ở hầm chưa xác định ranh giới. Điều kiện làn nhanh chỉ nằm ở mục xe. Kim loại ở than/điện/luyện kim thuộc ví dụ vật lạ. |
| Vật lạ, vật nhỏ và loại vật cụ thể | `blocked: FOREIGN_OBJECT`. Cần quan hệ vật–cảnh, kích thước đối với mục “nhỏ”, vật liệu khi ô yêu cầu. Hàng cha/con, điều kiện “lạ”, phạm vi danh sách và biến thể chai còn chờ quyết định. |

Executor xét từng witness theo thứ tự sau.

1. Kiểm schema và consistency, giữ observation chưa rõ làm unknown trên đúng
   witness. Khi xét một rule có cue phù hợp mà registry đánh dấu bị chặn
   hoặc còn policy chưa biểu diễn được, ghi `BLOCKED_POLICY` và lý do.
   Đường này không có hit.
2. Với luật phụ thuộc miền, một ngành xác lập có quyền ưu tiên ô ngành trên
   mô tả chung. Ô unlisted giữ `UNLISTED`. Chưa có phép fallback chung, mở
   rộng hàng cha/con hay chọn cột nặng nhất. Nếu miền bất định, chỉ tạo hit khi
   tập miền khả dĩ có căn cứ, mọi miền trong tập đều cho **cùng** severity
   đã được phép và premise của luật đủ ở từng miền. Tập rỗng hoặc thiếu căn
   cứ, không bao quát miền còn khả dĩ, có ngoài phạm vi, có ô unlisted hoặc
   mức xung đột đều giữ unresolved. Cue mục tiêu không được dùng vòng tròn để
   xác lập miền rồi áp lại chính nó.
3. `domain_predicate_ids` v1 rỗng vì danh sách dấu hiệu đủ để xác lập ngành
   hoặc loại trừ miền chưa có phê duyệt riêng. `domain_observations` là
   metadata truy vết; parser hợp lệ chưa chứng nhận tập miền. Hai biên CPU
   có hợp đồng riêng:

   - **API tích hợp** chỉ nhận facts đã parse và registry đã ghim hash.
     Tập miền chỉ có thể được xây trong executor từ predicate pixel được
     định danh trong registry của phiên bản đã duyệt. API không nhận tập
     miền, callback, cờ override, metadata, A, GT, folder hay TXT từ caller.
     Với registry v1 rỗng, mọi luật phụ thuộc miền đều chưa khả dụng trên
     đường tích hợp. Luật phổ quát dùng bằng chứng nhất quán trong sáu cột
     và áp dụng trong scope nguồn ảnh công nghiệp được custodian xác lập.
   - **Hàm tra ô thuần nội bộ** nhận ID luật và tập miền ngành minh họa để
     kiểm thuật toán tra cứu bằng unit fixture. Tập chỉ nhận năm ID ngành
     từ registry. `general` hoặc giá trị ngoài enum bị từ chối, tập rỗng
     trả unresolved. Hàm trả mức ứng viên của bảng hoặc reason unlisted/
     conflict, không xác nhận miền, premise hay quyền kích hoạt. Không có
     adapter/config đưa tập miền từ fixture vào API tích hợp. Thêm predicate
     ngành hoặc ngoại lệ cần quyết định Owner/Research Lead, phiên bản mới
     và audit riêng.
4. Gộp các hit độc lập đủ điều kiện bằng mức nghiêm trọng nhất. Tranh chấp
   về cùng người/vật hoặc cùng tiền đề chặn hit tương ứng và giữ A khi không
   có hit độc lập nào đủ. Ghi mọi hit/block/unknown, kể cả khi nhãn cuối bằng
   A. Thứ tự facts hoặc enum ngành không thay đổi quyết định.

**Pre-Campaign Scientific Coverage Gate.** Với F trên đường tích hợp v1,
chỉ ba luật phổ quát Level01 có thể tạo hit. P và R01 vì vậy trùng nhãn
cho mọi A hợp lệ, và giữ cùng trạng thái khi A không khả dụng. Contrast
P−R01 suy biến ở v1; chỉ có thể kiểm cơ chế hit 02/03 qua fixture tổng hợp.
Chiến dịch N80 cho P đủ mức giữ `BLOCKED_SCIENTIFIC_COVERAGE` tới khi
Owner/Research Lead xét và khóa registry có phạm vi hit 02/03 thực sự khả
dụng trên đường tích hợp, cùng premise và bằng chứng miền có thẩm quyền.
Sau freeze, đánh giá cơ hội theo nguồn đã có quyền, không chỉnh luật theo
GT Pilot48. Cổng này độc lập với grant chạy; không suy từ cổng CPU sang
quyết định mở một chiến dịch chỉ ba luật. SPEC_PASS cho phép subset CPU.

## 3. F · Hợp đồng facts hữu hạn

F nhận ảnh RGB đã bỏ metadata và prompt facts đã freeze trong phase sau. F
xuất đúng một JSON object, gồm `schema_version=1`, `witnesses`,
`domain_observations`, `assessment`. Prompt không cung cấp nhãn từ A
hoặc D, rule ID, mức C1, GT, TXT, folder, đường dẫn ảnh hoặc tên ngành từ
metadata. F mô tả nội dung pixel với từ vựng quan sát đóng. Executor CPU
thuần dùng API tích hợp ở §2. Hàm fusion riêng nhận A hoặc D. Không có
model call, backfill hay chọn nhánh theo GT trong executor.

| Thành phần | Giao diện v1 cho phase triển khai |
| --- | --- |
| Witness | Tối đa 12; mỗi witness có `subject` là số nguyên 1–12 chỉ có nghĩa trong ảnh, `kind`, `part`, `predicate`, `region` là một trong 9 vùng của CT1 hiện hành hoặc `unknown`, `visibility` là `clear/partial/unverifiable`, và `state` là `present/absent/unknown` của predicate quan sát. Mỗi predicate chỉ chấp nhận đúng cặp kind/part ở bảng dưới. |
| Metadata miền từ pixel | `domain_observations` là mảng 0–5 object với đúng các khóa `domain, region, cue, visibility`. `domain` là chuỗi thuộc năm ngành, `region` là chuỗi thuộc chín vùng và khác `unknown`, `cue` là chuỗi UTF-8 hợp lệ dài 1–80 ký tự Unicode với ít nhất một ký tự khác whitespace, `visibility` thuộc ba giá trị của witness. Sai kiểu, giá trị ngoài enum, khóa thừa/lặp/thiếu, cue rỗng hoặc surrogate lỗi, hoặc tuple bốn giá trị trùng nguyên văn đều làm F INVALID. Một ngành có thể có nhiều observation khác tuple. Các observation chỉ dùng để review và truy vết. |
| Assessment | `unassessed_people, unassessed_scene, overflow` là Boolean bắt buộc. Một witness rõ vẫn có thể cùng tồn tại với người/vùng khác chưa đánh giá. Chạm giới hạn thì khai `overflow` khi còn cue không thể liệt kê. Thiếu witness, crop, che khuất hoặc overflow không làm bằng chứng absence. Cờ false chỉ là self-report của extractor. |

| Kind / part | Predicate được phép |
| --- | --- |
| `fire/scene`, `smoke/scene` | `open_flame` chỉ cho fire, `smoke` chỉ cho smoke |
| `person/body` | `person_collapsed`, `phone_use`, `smoking_action` |
| `person/head`, `person/hands`, `person/face` | Lần lượt `hard_hat_worn`, `gloves_worn`, `mask_worn` |
| `liquid/liquid` | `liquid_is_oil`, `liquid_is_water`, `liquid_leaking`, `liquid_pooled` |
| `vehicle/vehicle`, `vehicle/lane` | `vehicle_non_motorized` chỉ cho vehicle part, `vehicle_in_fast_lane` và `vehicle_in_motor_lane` chỉ cho lane part và cùng subject là ID xe được quan sát |
| `object/object` | `wood_present`, `metal_present`, `object_is_loose`, `object_is_foreign`, `object_is_small`, `plastic_bag`, `bottle`, `bottle_is_plastic`, `foam`, `paper` |
| `cabinet/door` | `cabinet_door_open` với subject là ID tủ được quan sát |

Dùng giới hạn **8.192 byte UTF-8** trước parse để giới hạn chi phí CPU,
không phải budget token. Parser F từ chối khóa thừa/lặp/thiếu, scalar sai
kiểu, enum sai, surrogate lỗi, code fence/commentary, mảng vượt giới hạn,
witness trùng khóa (subject, predicate), kind mâu thuẫn trên một subject và
khai `present/absent` khi vùng quyết định `unknown` hoặc visibility khác
`clear`. Một record hợp lệ có thể có đủ 0 witness nếu khai assessment. Một
vùng partial/unverifiable phải dùng `unknown`. Parser không cứu record lỗi
bằng cách giữ vài witness thuận tiện.

**Premise.** `premise_contract` trong registry khóa đủ bảy ánh xạ, mỗi ánh
xạ là phép hội của các predicate được liệt kê. Mỗi predicate cần witness
`present` và `clear` trên **cùng** bộ `(subject, kind, part)` theo ánh xạ.
Ví dụ, đọng dầu đòi `liquid_is_oil` và `liquid_pooled` cùng subject với
kind/part `liquid/liquid`. Nếu thiếu một witness đủ điều kiện thì premise
chưa đạt. `person_collapsed` đòi thấy bằng chứng gục rõ. Nằm sửa máy, cúi,
ngồi hay quỳ rõ là hoạt động khác. Nếu ảnh chỉ cho biết tư thế và chưa phân
biệt được gục với hoạt động khác, F khai `unknown`. Với `gloves_worn=absent`
ở part hands, F chỉ được khai `clear` khi thấy đủ cả hai tay để kết luận.
Các nghĩa vụ quan sát này và tính đúng của subject do E4 mù kiểm tra. JSON
chỉ kiểm cấu trúc, không xác minh pixel hoặc cấp quyền kích hoạt luật PPE.

**Binding và xung đột.** Chỉ nối bằng subject và cặp kind/part do luật yêu
cầu. Khác part vẫn có thể cùng subject, như đầu và tay của một người. Khi
các witness `present`/`absent` cùng subject và part khai nhiều region xác
định, ghi `REGION_DISAGREEMENT` vào trace của bộ đó. Vùng là mô tả thô, nên
trace không tạo, ghép, tách hoặc vô hiệu binding. Không dùng trùng ô, ô kề
hay khoảng cách ô làm bằng chứng cùng thực thể. Bảng xung đột ngữ nghĩa v1:

| Điều kiện | Xử lý |
| --- | --- |
| Cùng subject kind liquid có cả `liquid_is_oil=present` và `liquid_is_water=present` | F còn hợp lệ, ghi `CONFLICT_LIQUID_TYPE` cho subject và chặn mọi premise chất lỏng của subject đó. Hai predicate có thể khác region. |
| Dầu và nước khác subject nhưng cùng region | Không tự gắn xung đột, xét mỗi subject độc lập. |
| `liquid_leaking` và `liquid_pooled` cùng subject | Không tự gắn xung đột; mỗi premise vẫn cần type và state rõ. |

Trace dùng khóa witness `(subject, predicate)` trong record F. Khi có xung
đột ở một subject, witness độc lập của subject khác vẫn được xét. Không
tra mức cho cửa tủ qua API tích hợp vì F v1 chưa biểu diễn được ngoại lệ
nghiệp vụ. Việc truy vấn ô C1 bằng hàm tra thuần chỉ kiểm inventory.

Các giới hạn trên là lựa chọn giao diện kỹ thuật cho review; chưa đo tokenizer.
Trong phase sau pin wording prompt D/F, schema, parser và hash theo ma trận đã nêu;
CPU kiểm round trip và chi phí token bằng môi trường đã có nếu đủ quyền/inputs.
Việc nâng giới hạn hoặc đổi fixture vì bằng chứng kỹ thuật cần ghi phiên bản
và re-audit trước khi freeze. Thể hiện parse status `INVALID` riêng với
`UNKNOWN_OBSERVED`, `BLOCKED_POLICY` và `UNLISTED` trên record hợp lệ.
Trace ổn định chứa rule ID, witness ID dẫn chiếu, miền/ô đã xét, reason,
severity nếu hit, identity/hash F và policy và đường fallback.

## 4. Nhánh vận hành và oracle

Thu A/D/F theo thứ tự đã khóa trên toàn bộ panel, kể cả khi A đã là Level01
hoặc thất bại. Mỗi nhánh nhận cùng ảnh và prompt riêng. Số nhỏ hơn là mức
nghiêm trọng hơn.

| Nhánh | Hợp đồng | Call standalone mỗi ảnh |
| --- | --- | ---: |
| A | Nguyên prompt C1, parser A, model/revision/generation như anchor đã khóa. Lưu chính xác bản ghi và identity A từng ảnh cho mọi fusion cùng series. | 1 |
| D | Checklist-direct mới. Sau SPEC_PASS soạn và freeze wording cùng tiêu chí C1, premise quan sát, ưu tiên ngành và schema nhãn của A. D không đọc F/A và không tái dùng S. D vẫn chịu sai số tri giác và mơ hồ C1. | 1 |
| F | Nhánh thu facts, không xuất label. | 1 |
| P | Nếu A hợp lệ: lấy mức nhỏ nhất trong tập gồm nhãn A và mọi hit đủ điều kiện đã được phép. Tập hit rỗng giữ A. | 2 (A+F) |
| R01 | Nếu A hợp lệ: cho Level01 khi có hit Level01, các trường hợp khác giữ A. Cùng exact A/F với P. | 2 (A+F) |
| AF | Nếu A và D hợp lệ: `min(A,D)`, D lỗi thì giữ A. | 2 (A+D) |
| Q | F hợp lệ, có hit đủ điều kiện: mức nặng nhất của hit, giữ metadata unknown/overflow nếu còn. F hợp lệ, không hit: `BLOCKED_SPEC` cho nhánh chưa chốt, không phát sinh prediction. | 1 (F) |

A không khả dụng thì P/R01/AF giữ đúng trạng thái A và không có nhãn. F lỗi
thì P/R01 giữ A hợp lệ, ghi AUX failure. Q truyền nguyên trạng thái F
INVALID/kỹ thuật/chưa thử nếu F lỗi; Q có F hợp lệ và nhánh rỗng không được
gắn INVALID giả, 04, nhãn thứ năm hoặc abstain. Subset còn luật bị chặn và Q
chưa có tiêu chí xác lập “đủ đánh giá/không nguy cơ” ở cấp cảnh, nên v1 chưa
có đường phát Level04 cho Q dù các cờ assessment đều false. Q dùng operator
record riêng với status và mức hit tùy nhánh. Kiểu record này tách khỏi
`PredictionRecord` và dữ liệu đầu vào của scorer Pilot48. Trước join hoặc
chuyển đổi label, score adapter phải từ chối **cả phương pháp Q** cho metric
canonical toàn N khi `q_level04_enabled=false` hoặc chưa có hợp đồng no-hit
toàn cảnh được duyệt. Guard áp dụng cả nếu mọi record quan sát được có hit.
Không đưa record Q trực tiếp hoặc dữ liệu ép kiểu qua adapter để
`metrics.py` hay `ct1_pilot.py` đổi `None` thành INVALID. Báo operator
status/trace Q theo planned IDs mà không chọn riêng ca có hit để chấm.
Q có hit và unknown ở thực thể khác vẫn theo nhánh có hit.

A và D dùng parser classification hiện hành, gồm đúng semantics wrapper mà
parser A đã khóa, không nới hoặc chữa bằng heuristic. Các status acquire
`RETURNED/TECHNICAL_ERROR/NOT_ATTEMPTED` tách parse `SUCCESS/INVALID`.
Scorer tương lai giữ cột unavailable của metric đã khóa, chỉ gộp ở
projection khi hợp đồng hiện hành yêu cầu và giữ status gốc. A được coi là
hợp lệ khi đúng identity nguồn, input, slot và raw SHA, không chỉ trùng chữ
nhãn. Mismatch identity dừng, không phục hồi từ cùng model/ảnh khác attempt
mà thiếu custody parent đã duyệt.

## 5. Development E1–E5 và mẫu số

Một ảnh là đơn vị ghép cặp. Các arm cùng toàn **N=80**, mỗi ảnh có ba slot
A/D/F, tức **240 planned slots**. Khóa manifest và order trước acquisition.
P/R01/AF và nhánh Q đã xác lập dùng lại bản ghi khóa, 0 call thêm. Audit
trước inference mới khi được cấp quyền. Không tạo cohort, split hay lấy GT
để thiết kế luật trong task này. Support 20 GT01/20 GT02/20 GT04 chỉ là
phương án hoạch định; support thật và quy trình custodian còn chờ quyết
định. TRAIN còn lại có phơi nhiễm, TEST 1.250 đóng.
[Protocol dữ liệu](THESIS_DATA_PROTOCOL.md).

| Mốc | Contrast và cách bác bỏ | Custody và giới hạn |
| --- | --- | --- |
| E1 | P−A chính trên toàn planned. A/D/AF bắt buộc. Sau gate P−A/guardrails mới xét P−AF. | Cùng ảnh, revision, phần xử lý ảnh, generation budget và pairing. D là direct 1 call. Q có khả năng một call nhưng phân tích full-label chờ nhánh rỗng. |
| E2 | P−R01 cùng A/F kiểm đóng góp của hit 02/03 sau khi qua cổng độ phủ khoa học. Với registry v1, contrast suy biến. P−AF đo hai gói xử lý, có thể bác giá trị bổ sung của F. P−Q kiểm neo khi Q có hợp đồng toàn cohort được duyệt. | Không thêm một mapper, Zoom, chọn lượt chạy hay mô hình. Không gán hiệu quả cho riêng representation hoặc executor từ P−AF. |
| E3 | Lát cắt nhiều người, che khuất/overflow, phone/PPE, chất lỏng, vật nhỏ, miền bất định và mâu thuẫn provenance. | Báo support, availability, và độ phủ luật theo nguồn; Level03 thiếu support là N/A. Cần quyền và packet đã định trước khi đọc kết quả. |
| E4 | Khi được cấp quyền, chuyên gia xem ảnh mù với model/GT, khóa witness/visibility/condition/domain, rồi mới mở claims và GT theo thứ tự protocol. Phân lỗi tri giác, binding, miền, policy, parser/acquisition và availability; báo gained/lost/unchanged. | Điều kiện tranh chấp giữ nguyên và có adjudication riêng. AI Pilot48 là chẩn đoán lịch sử. Trace đúng hình thức chưa chứng minh tri giác đúng. |
| E5 | Freeze code, runtime, manifest, prompt, schema, registry, parser, output order, analysis/thresholds. Tái dựng CPU từ raw có quyền. | Lưu raw trước parse, trạng thái ô lỗi, chi phí ô đã gọi, hash và provenance; kiểm exact-anchor và raw replay. |

Cổng development dùng điểm ước lượng và số đếm trên exact cohorts, đơn vị
**điểm phần trăm (đ%)**. Dùng so sánh phân số chính xác trước làm tròn.
Báo tử/mẫu từng nhánh và số cặp tăng/giảm/không đổi. Mẫu số 0 dẫn đến
**INCONCLUSIVE** cho gate liên quan. Custodian cần chốt support đủ đọc biên
trước khi khóa cohort; khi thiếu support so với thiết kế đã khóa, giữ
**INCONCLUSIVE** và không nới biên hoặc bổ sung ảnh sau khi xem kết quả.

| Biên do Owner chọn | Cách tính hoặc điều kiện |
| --- | --- |
| Exact anchor, không downgrade | Với mọi A hợp lệ, P/R01/AF phải có nhãn và mức bằng hoặc nghiêm trọng hơn đúng bản ghi A. Mọi vi phạm kỹ thuật dừng. |
| Δ P−A Recall01 ≥ +10 đ% | Dự đoán01 đúng trên toàn GT01; cả unavailable vẫn nằm trong support. |
| Δ P−A FPR ≤ +5 đ% | Normal→01/02/03 trên toàn GT04. Báo riêng cận trên nếu unavailable thành cảnh báo. |
| Δ P−A (02→01) ≤ +5 đ% | Dự đoán01 trên toàn GT02. |
| Δ P−A Precision01 ≥ −5 đ% | GT01 trong các dự đoán01, mẫu số riêng theo nhánh. Precision cohort chọn lớp phụ thuộc thiết kế. |
| Nhãn vận hành hợp lệ ≥98% | Nhãn canonical / planned theo nhánh có hợp đồng label đầy đủ; N80 cần ít nhất 79 nhãn. Báo riêng full-stage/planned. |
| AUX fail ≤5% | F lỗi của P/R01 hoặc D lỗi của AF trên số A hợp lệ, kể cả unavailable của AUX. F hợp lệ mà không hit vẫn có full-stage availability. |
| P−AF Recall01 >0 và trong trần chi phí | Chỉ xét sau P−A và guardrails. Báo cùng các guardrail so A cho AF và chi phí thực đo. Không gọi hòa hoặc p lớn là tương đương. |

Báo thêm hai bảng trạng thái riêng của D và F trên đủ N=80 slot từng nhánh,
gồm acquire RETURNED, TECHNICAL_ERROR, NOT_ATTEMPTED và parse SUCCESS/INVALID
trong số RETURNED. SUCCESS của D có nhãn canonical, SUCCESS của F chỉ xác
nhận packet facts hợp lệ. Các bảng gồm cả slot mà A không khả dụng, còn
AUX fail/A hợp lệ và full-stage/planned vẫn báo theo mẫu số ở trên.

Giữ bảng confusion bốn lớp với cột unavailable của scorer hiện có, recall
lớp, severe miss 01→04 / GT01, FNR Hazard→04 / GT01–03 và cận trên khi
tính unavailable là miss. Bất biến anchor loại mất TP01 và miss nhãn mới
P−A từ A đã cảnh báo khi fusion chạy đúng; hệ thống còn có lỗi custody,
reporting hoặc availability cần đo. Fusion monotone không giảm FPR
đã có của A; nó vẫn có thể tăng 02→01 và làm precision biến đổi hai hướng.
Với P−A và A hợp lệ đúng anchor, trên cùng support GT01 dùng
`q = gain + loss` và `Δ = gain − loss` cho tỷ lệ cặp. Invariant buộc
`loss=0`, vì vậy `q = Δ(P−A)`. Đây là hệ quả trên support được xét,
không đổi mẫu số planned của gate. Với contrast hai hướng như P−AF hoặc
so với D/Q khi có đủ nhãn, chỉ có `q ≥ |Δ|` nói chung.

Xác nhận có protocol riêng. Research Lead, custodian và yêu cầu học vụ còn
phải chốt V/T, registry nguồn và B1–B6, số cụm, sampling, support, missingness,
biên thực dụng và NI nếu áp dụng, alpha/family/multiplicity, CI theo thiết kế,
phương án sparse/undefined, joint precision/power, stop và expert rights.
Cụm chỉ khi nguồn/cấp độc lập được xác minh. Ảnh lặp, folder, seed hoặc lượt
review không tự tạo mẫu độc lập. Các biên confirmation và sensitivity trong
báo cáo khả thi vẫn là đề xuất. Chỉ chốt trước target, giữ kết luận
development trong phạm vi cohort.

## 6. Chi phí, provenance và notebook

**Trần Owner** là tối đa 4 job × 90 phút, tính cả qualification và retry nếu
sau này có grant. Tối đa 6 giờ job và 12 T4-device-hours nếu mỗi job giữ hai
T4 suốt. Tách planned slots, intent, native calls đã tiêu, thành công/partial
và chi phí cả job. Panel dùng `N(tA+tD+tF)` thời gian sinh. Standalone P/R01
dùng `N(tA+tF)`, AF dùng `N(tA+tD)`, Q dùng `NtF`. Báo text/visual/output
tokens, EOS/cap, p50/p95/max, RAM/VRAM từng GPU và thời gian load/call/thu hồi/
export, phí nếu thực đo được. A lịch sử 12,09 giây sinh/call; D/F chưa đo.
Hai T4 có giới hạn bộ nhớ theo thiết bị.

Generation dự kiến cùng envelope A của CT1 Pilot48. Ghim processor/template, ảnh
RGB, FP16/SDPA/device map, greedy, EOS tự nhiên, `MAX_INPUT=4800`,
`MAX_NEW=768` từ `ct1_native.py`, `MAX_PIXELS=2560*1440` cùng guard hiện hành.
Full-TRAIN V4 dùng `max_new_tokens=32` ở `configs/fulltrain/qwen3.json`
cho route lịch sử riêng. Không ép độ dài,
thêm call, restart hoặc đổi cap riêng làm kết quả có vẻ matched. Kiểm cấu
hình effective từ receipt và báo realized tokens/compute. Bất kỳ thay đổi
budget hoặc runtime ảnh hưởng so sánh phải được review trước freeze và giữ
A exact. Lỗi cap/truncation giữ raw, đưa qua parser nghiêm và ghi at_cap.
CPU tokenizer đúng revision nếu đã sẵn chỉ kiểm conformance văn bản;
thiếu môi trường đã pin ghi chưa làm. CPU subset và test tổng hợp chạy
stdlib/offline, không cần tải model, weights, cài dependency hay network.

Giao diện notebook tương lai tái dùng cấu trúc render/seal/export từ
[`build_ct1_pilot_notebook.py`](../../scripts/build_ct1_pilot_notebook.py),
[`ct1_run.py`](../../safeshift/fulltrain/ct1_run.py) và native processor/
runtime từ [`ct1_native.py`](../../safeshift/fulltrain/ct1_native.py). Dùng
profile phiên bản mới thay vì sửa behavior A/E/S lịch sử hoặc mượn grant
Pilot48. Đầu vào builder là source snapshot và lock spec/code, intent
`PREPARED_NOT_RUN` cùng giới hạn; chưa cần manifest dữ liệu thật. Native
entrypoint phải khóa trước download/load/inference nếu thiếu grant tương lai
đúng source, manifest ảnh/order, model/revision, role/attempt/series/cap,
quota, thời hạn hoặc release chain. Preflight độc lập lặp được và read-only,
không reserve hay gọi generate. Không phát hành notebook runnable dưới
quyền CPU hoặc Owner notebook cũ. Xem [G0–G6](../KAGGLE_FAILURES_AND_RELEASE_GATES.md).

Mỗi slot có ID ảnh/hash input, arm/prompt/schema/policy/parser và effective
config, model/revision/source/runtime hash, plan/order, run/series/attempt
và ordinal. Ghi intent trước native call, sau return publish bền tokens/raw
kèm hash **trước** parse/result. Giữ status/failure/reason, timestamps,
environment, command, seed nếu áp dụng, archive checksum, member hashes và
receipt. Việc thu tokens/trace không gắn dữ liệu khác ảnh vào model. Custodian
khóa manifest ảnh quyền hợp lệ, preprocess hash, observed source/provenance,
split/exposure, pairing/order, và map GT riêng, mở GT chỉ để chấm sau khóa
prediction và review phù hợp. Lỗi giữa chừng, ledger partial, stop và parent
archive theo custody trước khi xem xét resume. Không ghi đè hoặc replay slot
không rõ liveness. Nếu budget thực đo cả phần dự phòng không đủ, dừng trước
intent mới và bàn giao. Thời hạn 5.100 s và reserve 125 s của lịch sử là
nguồn tham chiếu kỹ thuật, cấu hình live phải qua native qualification.

G0 cần authority/binding mới, G1 reproducible render và review đúng source,
G2 native source/processor/env, G3 custody và negative paths, G4 preledger
trên VM đúng scope, G5 qualification native nhỏ có quyền, G6 ký release
exact-source và hậu kiểm artifact/consumption. Bước SPEC chỉ định nghĩa
giao diện. Bằng chứng G0–G6 cần thu ở giai đoạn tương ứng.

## 7. Tiêu chí nghiệm thu và quyết định còn mở

**SPEC_PASS** cần review độc lập trên hai hash đặc tả/registry và entry
quyết định, kiểm đối chiếu từng ô/unlisted C1, các reason unresolved, A exact,
Q và development gate. PASS cho phép phần triển khai đã duyệt ở cùng PR.
Độ phủ khoa học toàn rubric, cohort và release có quyết định riêng.

Phase triển khai cần có schema máy đọc và parser F, registry validation,
executor CPU cho subset, score adapter/ledger có kiểm thử và chuẩn bị notebook
với route chạy đóng. Kế hoạch kiểm thử chỉ dùng dữ liệu tổng hợp.

**Ranh giới thay đổi kỹ thuật.** Prompt D/F, JSON schema, parser, fixtures,
notebook và adapter có thể cụ thể hóa hợp đồng đã khóa. Chúng không được mở
năm nhóm policy bị chặn, cấp ngoại lệ cửa tủ, điền `domain_predicate_ids`,
bật `q_level04_enabled`, suy làn nhanh từ làn xe cơ giới hay suy thiếu PPE
từ che khuất. D là đối chứng direct đọc C1, nên checklist không tự bổ sung
phê duyệt về ngành, hành vi hay policy đang chờ. Mọi thay đổi như vậy cần
quyết định mới, phiên bản và audit trước khi đóng hợp đồng.

| Kiểm thử tương lai | Oracle cần kiểm |
| --- | --- |
| Đối chiếu nguồn và regression | C1/A/E/S, lịch sử kết quả và metric không đổi; digest/policy version sai, rule ID trùng, severity sai, unlisted và cột sai đều fail-closed. Đối chiếu dự kiến prompt hash A với nguồn khóa. |
| Witness và parser | Người khác khuất không xóa witness rõ; một tay bị che không cho PPE absence rõ. Kiểm enum kind/part, flag sai kiểu, duplicate key, domain ngoài enum kể cả general, region unknown trong domain observation, cue trắng/quá dài/lỗi Unicode, tuple trùng và biên 0/giới hạn/giới hạn+1. |
| Premise và binding | Kiểm cả bảy ánh xạ với witness đủ và thiếu. Nằm làm việc rõ là absent nếu vùng quyết định thấy rõ; tư thế không phân giải là unknown. Chỉ bằng chứng gục rõ mới thỏa premise. Tách oil type và pooled sang hai subject cùng ô thì không join; cùng subject/part khác ô vẫn join và ghi trace. Dầu và nước cùng subject khác ô chặn cả hai, khác subject cùng ô vẫn xét độc lập. |
| Executor | A=04, lửa hở rõ → P=01, R01=01, Q nhánh hit=01. Hơi/khói chưa phân giải và không hit → P=04 theo A, Q BLOCKED_SPEC. Unit fixture của **hàm tra ô thuần**: hầm/luyện kim đọng dầu trả mức ứng viên 03; hầm/điện xung đột; dầu khí unlisted dù cột chung có 02; general bị từ chối. API tích hợp v1 không thể sinh hit02/03 với cùng facts đó. |
| Policy block | Thiếu mũ rõ giữ BLOCKED_POLICY; làn xe cơ giới, điện thoại chỉ cầm, kim loại kết cấu không sinh hit. Cửa tủ rõ giữ CABINET_OPERATIONAL_EXCEPTION dù hàm tra ô trả 02 cho hầm/điện. Hàng cha vật lạ tại ba cột có metadata giữ BLOCKED_POLICY. F singleton, cue vòng tròn hoặc tham số miền do caller đưa vào không mở conditional. |
| Fusion và scoring | A hợp lệ với F/D lỗi giữ A và ghi AUX failure; A lỗi giữ status ở mọi nhánh neo. Kiểm bảng full-N D/F còn slot khi A lỗi, hai nhánh Q empty với cờ false hoặc unknown, guard từ chối cả Q toàn hit và Q chứa BLOCKED_SPEC trước scorer, mẫu số precision 0 và gate sát biên phân số. |
| Custody và notebook | Identity thiếu/trùng, đổi hash, grant thiếu/sai, manifest không hợp lệ, cap exhausted, raw-write fail và partial return. Compile/render deterministic và kiểm guard chặn trước backend; đưa fixture đã viết tay vào oracle, không gọi model hoặc tạo output benchmark giả. Report skip/native chưa thực hiện. |

| Còn cần quyết định | Phần được triển khai theo SPEC_PASS trong lúc chờ |
| --- | --- |
| Hành vi, PPE bắt buộc, ngưỡng pixel chuyên biệt, phân biệt fast lane và gỗ/kim loại/kết cấu, định nghĩa vật lạ | Parser, binding, trace và trạng thái luật bị chặn, cùng luật phổ quát. |
| Dấu hiệu miền và nguyên tắc đủ tập miền; các ngoại lệ unlisted/hàng cha/con, conflict nghiệp vụ | Toán tử tra ô/đồng thuận với fixture, không kích hoạt conditional từ F thật khi registry v1 rỗng. |
| Q no-hit + unknown và chuẩn xác lập đủ điều kiện toàn cảnh no-hit | Nhánh có hit và trace BLOCKED_SPEC. A/D/P/R01/AF vẫn có hợp đồng riêng. |
| Custody, dữ liệu/quyền chuyên gia, support/allocation, live cost/qualification, thiết kế xác nhận và chuẩn học vụ | Kiểm CPU tổng hợp, phân tích/ledger và chuẩn bị notebook có guard đóng. |
| Exact wording D/F, enum binding, serialization, budget conformance | Chi tiết kỹ thuật phase sau dưới quyền đã cấp, freeze bằng hash trước bất kỳ acquisition nào. |

### Kiểm nội bộ trước bàn giao

Hai rủi ro chính đã đưa vào oracle là một F singleton có thể đẩy severity
sai (§2–3), và projection Q rỗng có thể giả mức an toàn hay sửa mẫu số (§4–5).
Rule registry chặn trường hợp thứ nhất; nhánh không có prediction và report
coverage riêng xử lý trường hợp thứ hai. Rủi ro còn mở là subset có thể chỉ
chạm một phần nhỏ lỗi quan trọng và độ dài facts có thể làm tăng cost.
E1/E4/E5 đo khi có quyền. Đặc tả không suy giá trị F từ tính quyết định CPU.

Theo checklist [nghiên cứu](RESEARCH_SKILLS_SETUP.md), mục 1–6 ghi Yes
ở mức **đặc tả** (§1–5 và nguồn/hash), còn kết quả thực nghiệm đã thực hiện
cho P là No. Mục 7–8 ghi Yes cho thiết kế uncertainty/compute và No cho
joint precision/native measurements. Mục 9–12 ghi Yes cho phạm vi dữ liệu,
custody, giới hạn claim và bảo vệ release (§5–6); quyền mới còn No. Mục 13–15
là NA ở phase này vì không phát hành assets hay thực hiện nghiên cứu người;
quyền chuyên gia/ethics của thí nghiệm sau còn mở.

Orca dùng đúng executable phân phối và phiên `65379b55-1f2e-45c3-9578-eaf9e6a2c110`.
Launch gốc `ctx_f59193c2b2d6` và Codex turn-context của follow-up
`ctx_6c8189f0ff15` xác nhận GPT-6.2 Sol High. Orca ghi phiên follow-up
live tại workspace local D. Follow-up tái sử dụng phiên và receipt Orca
của lượt này không báo model/effort. Quota Codex tại lần kiểm báo 16% dùng ở cửa sổ 300 phút
và 33% ở cửa sổ 10.080 phút. Quota riêng theo model chưa xác minh. Root làm
delivery/Orca bridge với runtime GPT-6.1 Sol High theo bàn giao.

Bundle `safeshift-*` được runtime liệt kê và đã đọc trực tiếp năm bản ghim,
verifier PASS 10 skill/20 file; lock SHA-256
`750d020d5d86a87530e27de7cdc31cbd6650fd70e06678d9cda5b572548fa237`.
Experimental design áp dụng vào contrasts và pairing §5, critical thinking
vào rival và provenance §1–2, statistical analysis vào mẫu số và cặp §5,
peer review vào các concern/oracle §7, ML writing vào claim, nguồn và
giới hạn ở toàn tài liệu. Đây là tự kiểm nội bộ, audit độc lập còn chờ.
