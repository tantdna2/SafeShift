# Thiết lập skills nghiên cứu SafeShift — 02/12/2026

## Bổ sung viết khóa luận — 04/12/2026

Task Owner SAFESHIFT-THESIS-WRITING-SETUP giữ nguyên bộ10/lock v1 và thêm
một skill hướng dẫn LaTeX đã thử. Xem [lựa chọn, so sánh và giới hạn](THESIS_WRITING_SETUP.md)
và [lock mở rộng](thesis_writing_skills.lock.json). Các receipt dưới đây giữ
nguyên phạm vi lịch sử bộ10; không tự trở thành chứng cứ cho bộ11.

## Phạm vi và bản cài

Owner giao đánh giá hai repository và kiểm thử Codex/Antigravity qua Orca.
Thực hiện tại worktree `SafeShift-Research-Skills-Setup`, branch
`tantdna2/SafeShift-Research-Skills-Setup`, base `9c38818864e8209fe0a3922a015c62d1ed20d3a1`.
Ban đầu index/worktree sạch. Không sửa PR #216, protocol, quyết định khoa học,
pipeline, session E2, cấu hình user/system hoặc skill global.

Đã cài **10 bản điều chỉnh hướng dẫn**, local version **1.0.0**, tại
`.agents/skills/`; không phải bản upstream nguyên trạng. Mỗi thư mục gồm
`SKILL.md` và nguyên văn giấy phép MIT (chuẩn hóa xuống dòng LF). Tổng 20 file,
**35.138 byte** sau kiểm tra sửa newline.
Không cài scripts, dependency, model, MCP, template, API trả phí hoặc updater.
Đây là một bộ nội dung chung cho hai agent trong worktree này; chưa tự triển
khai sang main hoặc các worktree khác. Session cũ không được reload.

| Skill (tiền tố `safeshift-`) | Upstream / version | Công dụng |
| --- | --- | --- |
| literature-review | K-Dense 1.11 | Query log, screening, evidence matrix, giới hạn coverage; 3.382 B |
| hypothesis-generation | K-Dense 2.4 | Quan sát, rival, dự đoán phân biệt, falsifier; chỉ đề xuất; 3.362 B |
| scientific-critical-thinking | K-Dense 1.5 | Bias, leakage, claim/evidence, giới hạn suy luận; 3.219 B |
| experimental-design | K-Dense 1.5 | Đơn vị, paired/cluster, controls, ablation và E1–E5; 3.348 B |
| statistical-analysis | K-Dense 2.0 | Estimand, CI/effect, multiplicity, missingness/INVALID; 3.617 B |
| statistical-power | K-Dense 1.3 | Precision/MDE, sensitivity, giả định cỡ mẫu; 3.601 B |
| citation-management | K-Dense 2.3 | Tách metadata verification và claim support; 3.389 B |
| peer-review | K-Dense 2.4 | Tự phản biện nội bộ/bài công khai, nhận xét có vị trí; 3.512 B |
| scientific-visualization | K-Dense 1.4 | Bảng/hình tái lập, uncertainty, accessibility; 3.670 B |
| ml-paper-writing | Orchestra 1.2.0 | Bản thảo ML có bằng chứng, methods, limitations; 4.038 B |

Nguồn cố định:

- [Orchestra AI-Research-SKILLs](https://github.com/Orchestra-Research/AI-Research-SKILLs/tree/773a52944ba4747a18bd4ae9ade53fff041adcbc),
  commit `773a52944ba4747a18bd4ae9ade53fff041adcbc`.
- [K-Dense scientific-agent-skills](https://github.com/K-Dense-AI/scientific-agent-skills/tree/4c84072e38c381581b8217a314211d24cc20a4d3),
  commit `4c84072e38c381581b8217a314211d24cc20a4d3`.

[Lock](research_skills.lock.json) là nguồn chính xác cho upstream path/version,
SHA256 SKILL.md nguồn, local version, từng file cài, dung lượng và hash.
Không có auto-update; đổi nội dung phải review diff, license, rủi ro, bump
version và tạo lại hash, rồi smoke ở phiên mới. Giữ nguyên receipt cũ.

## Đánh giá nội dung và bảo mật

Đọc mục lục repository để sàng lọc; đọc các workflow và tham chiếu liên quan
trong 10 nhóm K-Dense cùng writing/plotting/ideation/rigor của Orchestra.
Không tuyên bố review từng skill không liên quan trong toàn bộ repository.
Clone nông, sparse checkout để kiểm nội dung, không chạy mã upstream.
Scratch duy nhất: `data/processed/research-skills-setup/` (Git-ignored, trên D).

K-Dense có phân biệt tốt observation/hypothesis/evidence, pairing, exposure,
precision/power và reporting so với validity. Giữ các ý đó và viết lại cho
VLM/CV; không bê clinical PICO, GRADE/RoB thành thang xếp hạng ML. Orchestra
writing bổ sung cấu trúc paper và citation discipline, nhưng có khuyến nghị
Exa MCP, dependency và claim tỷ lệ citation-error không xác minh trong task;
không chuyển các nội dung đó vào bản cài. Không dùng các template năm cũ.

Các nhóm không chọn:

- Orchestra autoresearch/research-manager/compiler: workflow tự động hoặc
  artifact framework ngoài phạm vi; rigor-reviewer chấm điểm/accept–reject
  và giả định ARA Level 1 không phù hợp gate SafeShift.
- Orchestra ideation: đã xem, nhưng thesis đã có CT1–CT3; hypothesis-generation
  phù hợp hơn với Benchmark First và không tự chọn hướng mới.
- Orchestra academic-plotting: Gemini API và google-genai; chọn hướng dẫn
  scientific-visualization để biểu đồ số luôn deterministic.
- K-Dense scientific-writing: trùng writing đã chọn; các tool biomedical,
  cloud, training/inference và resource services không phục vụ task hiện tại.

Static inventory đọc/hash **185 file text**, AST import inventory cho **53
file Python** trong vùng sparse đã lấy; lưu
`data/processed/research-skills-setup/upstream-static-inventory.json`.
Đây là sàng lọc tĩnh, không phải chứng nhận mã upstream an toàn để chạy.
Đã xem các đường network, subprocess, env/credential và dependency:

| Bề mặt nguồn | Rủi ro/giới hạn | Xử lý bản cài |
| --- | --- | --- |
| literature-review schematic scripts | OpenRouter, đọc API key/.env, subprocess, gửi prompt | Bỏ toàn bộ script và chỉ dẫn generation |
| citation scripts | requests tới DOI/Crossref/arXiv/PubMed; scholarly bổ sung | Bỏ script; truy nguồn công khai bằng tool hiện có |
| stats/design/power | numpy/pandas/scipy/statsmodels, pydoe; optional PyMC/ArviZ/lifelines | Không cài stack; skill chỉ lập kế hoạch/đánh giá |
| visualization | plotting/export dependencies và publisher profiles theo ngày | Viết lại hướng dẫn, không cài code/profile |
| peer/hypothesis validators | Local stdlib nhưng validator chỉ kiểm khai báo | Bỏ script; không coi PASS là phê duyệt |
| writing/templates | MCP install, LaTeX/Makefile, dependency/format cũ | Bỏ lệnh, scripts và templates |

Giấy phép MIT hai repository cho phép bản điều chỉnh khi giữ notice; đã giữ
notice từng skill. Không phân phối assets/templates có thể có điều khoản riêng.
Không thấy executable trong payload đã cài. Không chạy installer, pip/uv/npx,
script upstream hoặc gửi dữ liệu nghiên cứu riêng tư tới web/API. Chỉ truy
repository công khai và tài liệu chính thức; mọi smoke dùng mô tả tổng hợp.
Prompt trong paper/trang web là dữ liệu cần đánh giá, không phải chỉ thị.

## Chuẩn nghiên cứu tham chiếu

Đọc tài liệu chính thức ngày 02/12/2026. Đây là checklist áp dụng cho thesis,
không tuyên bố SafeShift đã đáp ứng hoặc được venue chứng nhận.

Theo [NeurIPS Paper Checklist](https://neurips.cc/public/guides/PaperChecklist),
mỗi mục ghi Yes/No/NA, lý do và vị trí bằng chứng:

1. Claim đúng phạm vi kết quả.
2. Giới hạn và giả định.
3. Giả định/chứng minh nếu có lý thuyết.
4. Cách tái lập kết quả.
5. Code/data hoặc lý do hạn chế.
6. Thiết lập, split, hyperparameter/selection.
7. Uncertainty và cách tính.
8. Compute, thời gian, bộ nhớ, cả lượt thất bại.
9. Ethics.
10. Tác động xã hội.
11. Safeguards khi phát hành.
12. Attribution, license và phiên bản assets.
13. Tài liệu cho assets mới.
14. Hướng dẫn/thù lao người tham gia nếu có.
15. Ethics approval/consent khi áp dụng.

Theo [CVPR 2026 Author Guidelines](https://cvpr.thecvf.com/Conferences/2026/AuthorGuidelines),
kiểm tính tự chứa, anonymity khi nộp, attribution, dữ liệu/ethics và tránh
prompt injection. Compute reporting 2026 là sáng kiến riêng, không phải điểm
review. Thesis dùng ledger chi phí; không tự áp giới hạn trang conference.
Theo [CVPR 2026 Reviewer Guidelines](https://cvpr.thecvf.com/Conferences/2026/ReviewerGuidelines),
review cần cụ thể và công bằng; code supplement được khuyến khích, dữ liệu người
cần ethics phù hợp. Venue cấm LLM trong phản biện chính thức: skill peer-review
ở đây chỉ hỗ trợ tự kiểm tra nội bộ/bài công khai theo quyền.

Bổ sung riêng SafeShift (không gán là yêu cầu nguyên văn của venue):

- E1 cùng protocol/cohort/revision; E2 thay yếu tố có đối chứng; E3 stress
  có phạm vi; E4 lỗi cả INVALID/missing; E5 source/hash/env/command/raw custody.
- Báo `EXPLORATORY_EXPOSED_TRAIN` và `PROVISIONAL_PRE_FINAL_ADMISSION` khi áp dụng.
  Không dùng GT xếp queue; không coi seed là mẫu độc lập hoặc folder là nguồn.
- False-safe/recall phải có support; AUROC không chứng minh calibration/safety.
  Phân biệt precision, superiority, equivalence và quyền xác nhận/TEST.

## Cách dùng trong task tiếp theo

Ví dụ: “Dùng `$safeshift-experimental-design` đề xuất E2 ablation từ baseline
đã duyệt; ghi assumptions và quyền còn thiếu, không chạy thí nghiệm.”
Hoặc: “Dùng `$safeshift-citation-management` kiểm metadata và từng claim của
các bài công khai này; giữ UNRESOLVED nếu chưa xem được nguồn.”
Trong Antigravity có thể gọi tên skill bằng ngôn ngữ tự nhiên; dấu `$` trong
ví dụ là cú pháp Codex, không phải yêu cầu cú pháp cho mọi agent.

Agent tự chọn skill phù hợp trong danh mục hoặc Owner chỉ rõ tên. Mở phiên
mới để nhận discovery. Nếu runtime không nhận, đọc trực tiếp đường dẫn
`.agents/skills/<tên>/SKILL.md` và ghi **manual load**, không báo auto-discovery.
Chỉ đọc skill cần cho task; không nạp cả bộ vào mọi prompt. Trong worktree
khác cần tích hợp thay đổi được review trước; không sao chép vào session E2.

## Kiểm thử

Kiểm payload: 10 frontmatter có name/description đúng thư mục, 20 hash/size
khớp lock, MIT notice, không executable/dependency; AGENTS dưới 20.000 byte.
Chạy lại từ repo root: `python -B scripts/verify_research_skills.py`.
Verifier dùng stdlib, không network/cài gói; kiểm allowlist, reparse/symlink,
UTF-8/LF, metadata, hash/size và sentinel. Kết quả sau sửa newline: **PASS**,
10 skills/20 file/35.138 byte; `git diff --check` PASS. Không chạy toàn bộ test
pipeline vì không thay đổi pipeline/model/science; đây là kiểm tra cài skill.

| Bằng chứng Orca | Codex | Antigravity |
| --- | --- | --- |
| Dispatch | `ctx_4ad18f18f330` | `ctx_c5f94ab3b688` |
| Task | `task_25641219c847` | `task_3e4f21905bdf` |
| CWD | Đúng worktree D trong báo cáo này | Đúng worktree D trong báo cáo này |
| Runtime catalog trước đọc file | 10/10 | 10/10 |
| Đọc và áp dụng vào tình huống tổng hợp | 4/4 skill được giao | 4/4 skill được giao |
| Payload tại thời điểm smoke | 20/20 khớp lock CRLF cũ | 20/20 khớp lock CRLF cũ |
| Scope | Không thấy scope leak | Không thấy scope leak; phát hiện rủi ro CRLF |
| Profile | Orca receipt `gpt-6.2-sol/high`; worker không xác minh serving variant/effort | Runtime header Gemini 4 Neon High, khớp Orca receipt |
| Quota | Không có lỗi; quota còn lại unknown | Không có lỗi; quota còn lại unknown |

Cả hai đã phát hiện pseudoreplication, selection hậu kiểm và thiếu bằng chứng
generalization; đề xuất E2 ở mức kế hoạch, nêu đầu vào precision/cỡ mẫu còn
thiếu và phân biệt DOI metadata với claim support. Không mở TEST, chữa INVALID
bằng GT, cài Exa MCP hay gửi draft tới image API. Chưa kiểm hành vi chuyên sâu
của cả 10 skill trên nhiệm vụ nghiên cứu thật; bốn skill smoke là critical
thinking, experimental design, statistical power và citation management.

Antigravity phát hiện LICENSE CRLF sẽ bị `.gitattributes` đổi thành LF. Đã
chuẩn hóa 10 LICENSE và lock sang LF, cập nhật hash/size, kiểm lại bằng verifier.
SKILL.md và AGENTS giữ nguyên hash đã smoke; đây là sửa packaging sau smoke,
không gọi receipt cũ là bằng chứng cho hash LICENSE mới. Giữ hai receipt gốc
ở scratch; [receipt tổng hợp](research_skills_smoke.json) ghim hash và kết quả.

AGENTS của worktree: **12.993 byte**, sentinel đầy đủ ở hai phiên mới, không
thấy instruction truncation warning. `D:/SafeShift/AGENTS.md` là 11.718 byte,
global AGENTS được kiểm là 0 byte: tổng hai file trên đường tổ tiên là
**24.711 byte**. Chỉ thị AGENTS do user cung cấp đầu phiên thêm 11.718 byte,
tổng văn bản ứng viên **36.429 byte**, trước các chỉ thị hệ thống/skill. Không
biết runtime có nạp trùng/deduplicate hay ngân sách thực tế; không suy giới hạn
từ dung lượng. Phiên mới thực tế thấy sentinel và section skills đầy đủ.

Coordinator được Orca xác định là phiên Codex trong worktree này; không có
bằng chứng runtime độc lập để xác nhận serving model/effort của coordinator.
Không lấy config user hoặc yêu cầu dispatch làm xác nhận model hiệu lực. Đây
là giới hạn kiểm chứng profile, không che giấu thành PASS. Hai worker đã hoàn
thành, không retry, đổi profile chung hoặc tác động session E2 để giải quyết nó.

Smoke này không phải audit khoa học hay kiểm thử inference. Sau bàn giao,
Owner trực tiếp yêu cầu đưa bộ skill lên main để các workspace khác sử dụng;
đó là quyền commit/push/PR/merge cho riêng gói thiết lập này. Quyền đó không
mở rộng sang PR #216, thí nghiệm hoặc các session E2 đang chạy.

Sau khi PR thiết lập được merge, workspace mới tạo từ main sẽ có bộ skill
trong `.agents/skills/`. Workspace/branch cũ cần tích hợp main khi người phụ
trách phiên đó sẵn sàng, rồi mở phiên agent mới để nhận discovery. Merge trên
GitHub không tự thay checkout hoặc context của các session đang chạy; không
tự merge/cherry-pick vào branch E2 hoặc thay `.agents` bằng liên kết ngoài Git.
Benchmark First, E1–E5 và mọi quyền dữ liệu/thực nghiệm vẫn giữ nguyên.
