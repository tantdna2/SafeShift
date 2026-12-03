# CT1 E2 — Coverage v2, CPU diagnostic candidate

Version **2.0, candidate 1**, 02/12/2026. Đây là đặc tả successor về
coverage/diagnostic, không thay [spec v1](THESIS_CT1_E2_SPEC.md),
registry v1 hoặc freeze v1. `BLOCKED_SCIENTIFIC_COVERAGE` vẫn có hiệu lực.
Không có activation mới, quyết định khoa học mới, winner hay quyền chạy.

Owner cấp CPU qua `DEC-20261202-OWNER-CT1-SPEC-GATE` và task Orca
`task_e67ca54f668d` / `ctx_1a22bc5bca18`, tiếp tục PR216 tại base
`6a6dc2b1dfc6e7e2c2c1b5cbadd26c85ea46d969`. Quyền cho evidence register,
diagnostic và tests; local commit được phép, push chờ audit. Không append
DECISIONS vì freeze cũ ghim toàn file. Thẩm quyền task ghi tại đây, không
đổi frozen prefix hoặc nhờ registry evidence cấp quyền.

## Nguồn, inventory và ranh giới formalization

[Evidence register](../../configs/ct1_e2/coverage_evidence.v1.json) định danh
đủ **22 rule ID** từ registry v1, dẫn dòng C1 và các SHA bảo vệ. Đây là
inventory chứng cứ, không phải runtime policy; không chứa enable, domain
override hoặc approved flag. Bảng mức vẫn có duy nhất ở registry thực thi
đã khóa. `SOURCE_SUPPORTED_CRITERION` chỉ xác nhận có criterion trong C1,
không chứng nhận model quan sát đúng hoặc Owner đã duyệt mọi premise.

Nguồn chính là [C1](../../configs/pilot/classification_c1.txt): dòng 4–6
mô tả chung; 12–14 các mức theo ngành; 16 ngành liên quan nhất; 17 Normal.
Ba rule lửa/khói/người gục có 01 ở mọi cột. Ba rule chất lỏng có premise
type/state cùng subject trong v1 nhưng thiếu authority miền. Hành vi cần
phân biệt cầm/dùng; PPE cần đúng người/vùng; làn nhanh khác motor lane;
vật liệu rời khác kết cấu. Nhóm vật lạ, cha/con và small còn điểm chưa chốt.

[Prompt tác giả tại commit cố định](https://github.com/liuzy0708/InspecSafe/blob/d2f66e0ada2edc4dc65c25213d37b00a4039910f/model_api_generate_results.py#L79)
(79–104, commit 30/04/2026), [arXiv v1](https://arxiv.org/html/2601.21173v1)
(29/01/2026) và [v2 Table 3](https://arxiv.org/html/2601.21173v2)
(30/06/2026) hỗ trợ bảng ngành. Author API/prompt không cấp quyền activation
và định dạng mô tả của họ không thay parser bốn nhãn SafeShift.
[Bản xuất bản](https://www.nature.com/articles/s41597-026-07796-x?code=1&error=cookies_not_supported),
Scientific Data 13,1198, DOI 10.1038/s41597-026-07796-x, 17/08/2026,
đã kiểm metadata và phần fulltext qua web ở lượt Sol trước; link bảng riêng
không đọc được. Neon gặp challenge, nên receipt của Neon chỉ xác minh
metadata publisher. Không nhập metadata thành claim support toàn văn.
[Dataset card đúng revision](https://huggingface.co/datasets/Tetrabot2026/InspecSafe-V1/blob/f3cb7d3e7827c1afc1c5bfd0524257984bba46ab/README.md)
chỉ cung cấp metadata, không rubric mới. Không tải ảnh/dataset trong task.

`CABINET_OPERATIONAL_EXCEPTION` không được tìm thấy trong C1:13, prompt
tác giả block79–104 và arXiv Table3 đã kiểm. Đó là kết luận absence có giới hạn,
không phải tác giả xác nhận mọi tài liệu đều không có ngoại lệ. V2 phân loại
đây là điều kiện formalization tự thêm, đề nghị literal C1 cho successor;
v1 vẫn ghi đúng block lịch sử, activation tủ vẫn chờ subdecision riêng ở
D01. Duyệt domain D01 không tự chọn literal hay exemption cho tủ.

Privacy: Data Acquisition nói mosaic mặt trong **một số video**, không
chứng minh mọi ảnh RGB/mọi mặt đều che. Khi pixel quyết định bị che thì
unknown theo visibility đã duyệt; không blanket-block mask/smoking. Điếu
thuốc ngoài vùng mặt có thể còn quan sát được; nhận hành vi đủ premise
vẫn chờ D03. Không suy video privacy thành số liệu coverage ảnh mới.

## Bảng quyết định duy nhất của successor

Mọi lựa chọn dưới đây **PENDING**. Recommendation không là selection;
không hỏi lại P/A/D/AF/R01, N80, 240 slots hoặc biên/caps đã duyệt.

| ID | Căn cứ và điều đã duyệt | Thiếu gì / lựa chọn cụ thể | Ví dụ tổng hợp | Recommendation, rationale và tradeoff | Code bị chặn |
| --- | --- | --- | --- | --- | --- |
| D01 Domain, gồm tủ | C1:16; ngành ưu tiên general; unlisted/conflict unresolved. C1:13 có cửa tủ mở ở tunnel/power02. | A: composite cue rubric và exclusion/unknown. B: prediction holistic ngành liên quan nhất từ F, có unknown, cue/region và acceptance rule rõ. C: tiếp tục unresolved. Chốt xử lý multi-domain/unknown, không tự coi singleton là proof exhaustive. Subdecision tủ: literal C1 hoặc ngoại lệ thao tác/bảo trì được định nghĩa riêng hoặc tiếp tục chặn. | Tủ điện trong tunnel: ngành nào liên quan nhất? Kỹ sư thao tác tủ đang mở có exempt không? | Đề nghị B tối thiểu với holistic+unknown/witness/audit; chưa chọn thay Owner. B falsifiable qua audit mù nhưng lỗi miền tương quan VLM; A dễ trace nhưng cần công thiết kế, không bảo đảm perception đúng. Đề nghị tủ literal C1 vì không thấy exemption trong nguồn đã kiểm; không gọi đó là Owner đã chọn. | Mọi conditional02/03; runtime successor bỏ block tủ. |
| D02 PPE | C1:5–6,12–14; đúng người/vùng rõ, che khuất unknown đã duyệt. | A: ô ngành trực tiếp quy định requirement cho PPE liệt kê; generic required-PPE vẫn chặn. B: thêm vai trò/khu vực theo rubric expert. Chốt semantics mask/face-mask. | Đầu trần trong tunnel; người sau kính; mask loại chưa phân giải. | Đề nghị A vì gần literal và tránh tự thêm nghề/khu vực; generic vẫn chặn. B có thể phù hợp vận hành nhưng thêm policy. Owner requirement vẫn pending; recommendation không kích hoạt A. | PPE activation, generic/parent mapping. |
| D03 Behavior | C1:13–14 là dùng điện thoại/hút thuốc, không chỉ giữ vật. | A: rubric tương tác/quan hệ quan sát rõ. B: nhận định hành vi holistic với unknown, witness và audit. Không mặc định cần video temporal proof. | Cầm thiết bị đo; thuốc ngoài mặt mosaic; vật nhỏ gần miệng. | Đề nghị A vì quan hệ hành vi dễ audit, chấp nhận có thể bỏ sót; B nhẹ hơn nhưng khó phân lỗi. Không tự lấy vật cầm là phone use hoặc blanket unknown do mosaic. Chưa duyệt premise cụ thể. | phone/smoking premises và activation. |
| D04 Material/foreign | C1:12–14; tách vật rời/kết cấu; tunnel bottle là plastic. | A: thêm quan hệ vật–cảnh ngoài vị trí sử dụng cho foreign. B: mọi vật rời thuộc danh sách. C: rubric allowed-placement. Chốt ngoặc mở/đóng, small và general overlap; không đặt cutoff tùy ý. | Thép kết cấu, thanh rời xếp gọn, chai trên giá, chai nhựa trên nền tunnel. | Đề nghị A vì giữ foreign context và loose-vs-structure; còn cần định nghĩa quan hệ. B đơn giản dễ overgrade; C tốn expert effort. Không gán fast-lane cho gỗ/kim loại; chưa chọn policy vị trí. | 8 rule vật liệu/vật thể. |
| D05 Lane | C1:12 và Owner: fast lane khác motor lane. | A: signage/marking rõ theo rubric. B: suy làn theo bố cục đã duyệt; chốt phạm vi xe và quan hệ xe-làn. | Xe đạp trong đường có ô tô không có cue fast-lane. | Đề nghị A vì có cue fast-lane tường minh, đổi lại coverage thấp; B rộng hơn nhưng tăng sai làn. Recommendation chưa duyệt cue hoặc phạm vi xe. | vehicle/lane compound activation. |
| Qempty | C1:17; Q hit dùng được, no-hit+unknown chưa policy. | A: giữ BLOCKED_SPEC, không full-label Q. B: chốt full-scene no-hit và cách xử lý unknown trước canonical scoring. | Không hit nhưng người khuất/overflow; các cờ false vẫn tự khai. | Giữ A trong implementation hiện tại; B cần riêng, không tự04/INVALID/abstain. | Q no-hit prediction/scoring. |

## Hợp đồng diagnostic đã triển khai

[`ct1_coverage.coverage_report(raw_f: bytes | None = None)`](../../safeshift/evaluation/ct1_coverage.py)
load contract v1, kiểm SHA register, cấu trúc exact ID/schema và SHA nguồn
đã bind. Không nhận root, domain callback, policy hay approval từ caller.
Audited executor SHA ghim branch semantics: chỉ rule `enabled`, có premise
và không block tới HIT; level lấy `levels[0]` đúng branch v1. Không đếm ô
02/03 trong bảng thành reachability. Đổi executor đòi review/binding mới.

Static report có ba trục mỗi ID: source support, pending authority và
integrated reachability. Kết quả hiện tại 3/22, chỉ Level01, 02/03 false;
full-P vẫn BLOCKED; execution grant `NOT_ASSESSED`. CLI không nhận file,
ảnh, GT, corpus hoặc stdin; in JSON diagnostic tái lập từ source:

```console
python -B -m safeshift.evaluation.ct1_coverage
```

API optional raw F bytes chỉ gọi public evaluator v1. `execution_v1` là
`dataclasses.asdict` của nguyên Evaluation, giữ raw/policy SHA, facts và mọi
trace. JSON hóa đổi tuple thành array theo JSON, không đổi semantics.
Raw parse INVALID trả `input.parse_status=INVALID`, error/raw SHA,
`execution_v1=null` và diagnostic rỗng, không fake Evaluation/nhãn/premise.
Sidecar riêng chỉ annotate trace tủ đã tới block ngoại lệ sau khi premise
đủ: `SOURCE_PREMISE_MET_DOMAIN_PENDING`, có trace index, witness keys,
raw SHA và legacy reason. Đây là premise model khai qua cấu trúc, không
pixel truth. Tủ unknown/thiếu không được annotation này. Liquid conflict,
unknown và domain tự khai xử lý nguyên v1. Không thay hits/fusion/prediction.

Report không thuộc schema F hay runtime registry; parser/executor hiện có
từ chối nếu dùng report làm F hoặc policy. Không có adapter vào fusion.
Evidence register không cấp hiệu lực phương pháp hoặc grant. Không thêm
module/register này vào 29 `SOURCE_FILES` hoặc `CPU_IMPORT_FILES` của
notebook v1; không sửa profile/notebook sealed. Consumer là
Owner/CPU readiness đọc trace reachability, không backend inference.

## Coverage gate và proof obligations còn lại

V1: F pixels (khi được phép) → parse/entity/visibility → premise → ba HIT01.
Conditional không gọi table lookup trong integrated path, nên P≡R01.
Một source-supported predicate hoặc fixture `_lookup_columns` không phá
bất biến này. Cần D01 đã duyệt để định nghĩa computational acceptance miền,
không cần chứng minh perception hoàn hảo hay mọi cue phải expert-certify.

Proof02 có điều kiện: domain power được policy successor nhận, water+pooled
cùng liquid rõ → ô power02 → P02 từ A04, R01 giữ04. Proof03: domain tunnel
được nhận, oil+pooled cùng liquid → tunnel03 → P03 từ A04. Chưa có activation
ấy tại candidate này. Tủ không được tự dùng làm cue power để kích hoạt chính
criterion tủ. Các proof và fixture không là real-image coverage/gain.

Reachability02/03 **cần nhưng chưa đủ** mở N80. Gate cần policy có nguồn và
quyền, integrated02/03 hợp lệ, và primary scope được định nghĩa không suy
biến; audit ảnh/quyền dữ liệu/custody/grant vẫn riêng. Không thêm numeric
opportunity gate, không bắt cả22 active hoặc MC1–4 thành điều kiện bắt buộc.
Pilot48 đã phơi nhiễm cho thấy rủi ro scope Level01 hạn chế; đó là chẩn đoán
lịch sử, không nguồn để tối ưu luật hoặc chọn cohort theo GT mới.

Giữ N80/240 slots; P−A recall01≥+10pp, FPR/02→01≤+5pp,
precision drop≤5pp, valid≥98%, AUXfail≤5%, exactA; primary rồi P−AF.
R01 cùng A/F là E2; E4 đo lỗi perception/binding/domain/policy khi có quyền;
E5 khóa source/raw/cost. Không đổi metric, split, revision, CI hay cap.

Tests mới kiểm exact inventory, tamper/fake enable, false READY, tủ
clear/unknown với nguyên trace, domain tự khai, liquid conflict, report
không dùng làm F/policy và CLI không input. 21 test E2 là regression v1.
Kết quả từng candidate/HEAD nằm trong receipt local, không suy fixture
thành scientific win. Không chạy lại full1701 hoặc selected baseline đã DONE.

## Provenance nghiên cứu và audit

Sáu skills ghim `.agents/skills/safeshift-*/SKILL.md` được đọc lại: citation
management cho source/absence; critical thinking và peer review cho ba trục
và phản ví dụ; experimental design cho P−R01/E4; statistical analysis cho
paired/denominator; ML writing cho scope. Không update bundle hoặc chạy lại
verifier đã PASS trước. Đây là self-review, chưa là independent code audit.

Neon baseline packet đã khóa được đọc sau độc lập: selected9 có 0/9 lỗi
được quy cho CT1 E2, 7 stale-pin predates và 2 environment-specific; 46/55
affected còn chưa xác minh riêng. Merge thường `08b88514` đã dịch một số
hash lịch sử; không suy toàn PR vô can từ kết quả selected9. Full-suite
lịch sử vẫn FAILED (1701:1414 PASS,232 SKIP,55 affected; event20 FAIL,
61 ERROR,235 SKIP). Không chữa source pin legacy trong delta này.

Runtime/effort và hashes exact được ghi trong candidate receipt ignored.
No images/GT/model/native/TEST; quyền push/release/audit/merge tiếp tục tách.
