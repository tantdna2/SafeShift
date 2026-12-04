# Chuẩn bị viết Khóa luận — kiểm thử và phạm vi tích hợp

## Tích hợp mẫu HCMUS công khai

Owner xác nhận Khoa Toán - Tin, ngành Khoa học dữ liệu. Mẫu công khai HCMUS được ghim ở 0782f49171c7952fdfe425361a0eca5d76ff7968. Ba tệp lõi và hai biểu trưng dùng đúng bytes upstream; hai biểu trưng chỉ materialize cục bộ trên D. Owner đã cung cấp danh tính hai sinh viên và giảng viên hướng dẫn, bậc cử nhân chương trình chuẩn và năm bảo vệ 2027. Tên đề tài Việt/Anh, chuyên ngành, từ khóa, quyền phân phối biểu trưng và việc trường duyệt mẫu cho sinh viên còn chờ xác nhận. Mục 8.3 của cẩm nang dành việc viết lập luận, kiểm nguồn và khai báo AI cho Owner. Các chương là placeholder. Hướng dẫn biên dịch và bằng chứng kỹ thuật nằm ở [BUILD.md](../../report/BUILD.md); các bản thử mẫu nháp trung lập ở mục trước đây là hồ sơ lịch sử.

Theo hiệu chỉnh cuối của Owner, bản A04 nhúng font trong hình ví dụ và đạt QA, B04 bỏ toàn bộ trang ghi chú bản nháp, C04 kiểm đầy đủ fixture 46 hàng. Đã kiểm cả 56 trang của A04 (19), B04 (26) và C04 (11) ở vùng dẫn xuất hcmus-finalization/font-metadata. Hình mẫu đã sửa trùng từng pixel ở 300 DPI với gốc. Biên bản A02 dưới đây ghi lỗi lịch sử.

Lượt triển khai A02/B02/C02 dùng overlay longtable v4.25 đã ghim. Mẫu gốc A02 (19 trang) đạt biên dịch, QA font thất bại do Helvetica chưa nhúng trong hình minh họa upstream ở trang PDF 15. B02 (27 trang) và C02 (11 trang) đạt cả biên dịch và QA. Bảng hư cấu C02 có 43 hàng ở trang PDF 9 và 3 hàng cuối ở trang 10 với đầu cột lặp. Biên bản, manifest và sổ xem toàn bộ 57 trang nằm dưới vùng dữ liệu dẫn xuất thesis-writing-setup/hcmus-finalization. Đây là kết quả trên snapshot nguồn của worker trước audit commit cuối.

Owner cấp task SAFESHIFT-THESIS-WRITING-SETUP ngày 03/12/2026. Tái sử dụng nghiên cứu đã đóng băng, PDF 34 trang SHA256 `d79bdcc76af461a74b082762ea60084d0baf5917c023de6dcf09c02cc89e3292` và main nền `c6f30ca87264176384fbc51a42619f14d886dd86`. Không khảo sát lại 17 repository, không đổi khoa học, pipeline hay session CT1–CT3/E2. Mẫu trường và chính sách AI trường chưa được cung cấp.

## Bộ skill được chọn

Giữ nguyên 20 file/35.138 byte của mười skill v1.0.0 và lock cũ. Tích hợp **một** skill `safeshift-latex-writing` v0.1.0 đúng bytes đã thử, hướng dẫn 4.036 byte + LICENSE 2.340 byte. Tổng 11 skill/22 file/41.514 byte. [Lock mở rộng](thesis_writing_skills.lock.json) ghi nguồn Calix-L `7c29d3cd47d58aee62a271625eb7a79940030732` và AMICW `9adc318272a3033370bf90f89585396602c6864c`, SHA từng tệp và hai notice MIT. Không scripts/dependency/router/API trong payload. Verifier ghim hash cả hai lock; không cho cập nhật manifest để che sửa bytes. Đây là kiểm toàn vẹn, không chứng nhận khoa học hay bảo mật toàn upstream.

**Ràng buộc sử dụng:** trước mọi build với skill này, đọc [BUILD.md](../../report/BUILD.md) và dùng runner có guard của repo. Hướng dẫn v0.1.0 không thay thế cơ chế vận hành MiKTeX cụ thể. Không gọi wrapper/probe ngoài guard; không suy quyền cài package từ skill. Không dùng PASS của fixture như mẫu trường chính thức. Nếu thiếu discovery, đọc đúng SKILL.md và ghi manual load; không gọi đó là auto-discovery.

| Ứng viên đã thử | Quyết định và căn cứ |
|---|---|
| thesis-writing v0.1.0, MIT | Hoãn: outline nền cả4 đã đủ cấp/nguồn; chồng writing và THESIS_OUTLINE/CLAIM_EVIDENCE. |
| vietnamese-academic-writing v0.1.0, MIT | Hoãn: chưa có lợi riêng xác định; STYLE_GUIDE/GLOSSARY cung cấp quy chuẩn, một đầu ra có skill vẫn thêm mở đầu không có căn cứ. |
| numbers-audit v0.1.0, CC-BY-4.0 | Không chọn vào bundle này: cả4 phát hiện đủ12/12, một đầu ra với skill còn trộn số/tỷ lệ; ledger và skill kiểm khoa học hiện có đủ cho phạm vi thử. Không suy skill gây lỗi hoặc kém cho mọi dữ liệu. Candidate và toàn văn CC/attribution vẫn giữ trong scratch. |
| latex-writing v0.1.0, MIT | Chọn vì khoảng thiếu cụ thể source→log→PDF/semantic QA, có phép thử chỉ thành phần T6 hoàn tất. Chưa chứng minh causal superiority so với nền. |

## Phép so đã khóa trước đầu ra

Một fixture hư cấu SYN-EDIT-100 cho sáu nhóm: giới thiệu, outline, phương pháp, kết quả/giới hạn, số/provenance, sửa TeX/PDF. A1/A2 yêu cầu Astra High, B1/B2 yêu cầu Neon High; nhánh1 dùng original10, nhánh2 thêm bốn candidate. Mỗi nhánh session mới, không xem kết quả trước; cùng input SHA `4e13161fede37cb20383360bdcd8325c5b322617bbcf443cd7f91dfc26f4a8c1`, guide và bằng chứng. Bộ4 thay cùng lúc nên chưa xác định thành phần; chỉ bổ sung T6 original10+latex-only, không chạy lại ma trận.

| Cấu hình | Phát hiện T5 | Lỗi mới/giới hạn quan trọng | PDF |
|---|---|---|---|
| A1 | 12/12, không false flag trên3 hàng đúng | T3 lược chi tiết bất đồng khỏi đoạn chính; dùng nhãn chuẩn nhập nhằng; vận hành lượt đầu tải metadata | 6 trang, đã xem |
| A2 | 12/12, không false flag | Diễn giải CI ghép với thiếu score cần tách; longtable chưa kiểm qua trang; T6 thiếu bảng riêng cho 10/100, 140/150, 10/12; môi trường khác A1 | 6 trang, đã xem |
| B1 | 12/12, không false flag | Nâng thiếu nguồn HNLO thành phủ định sự tồn tại; metadata bibliography có sửa; pdftoppm preflight gây download và bị dừng | Không có; STOPPED/BLOCKED |
| B2 | 12/12, không false flag | T5 trộn cận dưới số với3/10; T1 thêm xu hướng ngoài evidence; ghi chú bibliography thay đổi; longtable ignored error | 10 trang, đã xem; chưa clean-log PASS |
| LaTeX-only | Chỉ T6 | Không score số; CI/score không thuộc tác vụ. Build có lỗi trung gian giữ nguyên, bản cuối ổn; khác môi trường A1 | 6 trang, đã xem |

Lỗi khoa học trọng yếu được ghi riêng, không dùng điểm văn phong bù. Reviewer độc lập chấm theo rubric0–4 từng chiều/tác vụ, masking chỉ một phần; nhãn skill và phong cách có thể lộ. Coordinator đối chiếu F1–F4/oracle, auditor khác kiểm artifacts. Không kết luận superiority thống kê từ một fixture mỗi nhóm. Không tự chạy lại để lấy đầu ra đẹp.

A1 bỏ maintenance flag, B1 gọi wrapper không guard đã gây tải ngoài quyền; giữ nguyên incident/log và không dùng downloaded payload chữa môi trường nhánh khác. A2/B2 nhận safeguard sửa nên an toàn/tốc độ không được quy cho tác động skill. Quota là snapshot tài khoản, không token/billing của task; serving/effort thực chưa xác minh độc lập. Liveness/quota uncertainty được kiểm Orca trước retry; lịch sử task lỗi giữ lại.

## Phân vai đề nghị từ kết quả

- Codex Astra High: biên tập tiếng Việt chính và kiểm phương pháp/số ở các phần khó; A1/A2 gọn và giữ nghĩa tốt trong fixture. Đây là lựa chọn vận hành giới hạn, không mặc định model luôn tốt hơn.
- Antigravity Neon High: đọc phản biện độc lập, kiểm hình/PDF và sự nhất quán; không tự duyệt thay Owner. Một tác vụ có lỗi trong mẫu phải được đối chiếu nguồn, không dùng điểm tổng để bỏ qua.
- Công việc cơ học/biên tập thường nhật: ưu tiên Sol Medium hoặc Neon Medium sau smoke đầu mục; Medium chưa tham gia ma trận trên nên không gọi là đã thắng kiểm thử này.
- Mỗi mục có một agent sửa chính, một reviewer theo nhu cầu; Coordinator tích hợp, Owner viết và duyệt lập luận theo trang31 mục8.3. Không bắt hai High worker cùng sửa mọi chương.

## Hạ tầng báo cáo và nghiệm thu

[report/README.md](../../report/README.md) định tuyến quy chuẩn Việt, glossary, outline7 chương cấp3 (~67 trang linh hoạt), claim/citation/number/AI-use ledgers, checklist và build. Các chương TeX chỉ là placeholder, không văn xuôi khoa học nộp thay Owner. Nguồn khoa học/GT/split/M1/M2/R1–R5/CT1–CT3/E1–E5 giữ nguyên; TEST1.250 đóng. Số dẫn từ hồ sơ provisional/exposed chưa được nâng trạng thái; SHA artifact được phân biệt reported với rehashed tracked doc.

Kiểm kỹ thuật: `python -B scripts/verify_research_skills.py`; `python -B -m unittest discover -s tests -p test_verify_research_skills.py -v`; `python -B -m unittest discover -s tests -p test_thesis_build.py -v`. Test symlink có thể SKIP do quyền Windows. BUILD.md ghi điều kiện và trạng thái build thực; ignored TeX error không được biến PASS. Trong đợt chọn skill ban đầu chưa cấp quyền bổ sung phụ thuộc. Đợt tích hợp HCMUS đã được duyệt hai archive, bốn tệp runtime và phép thử rollback cục bộ. Sau đó Coordinator duyệt riêng longtable v4.25 tại commit sửa chính thức, sinh thêm một tệp runtime từ nguồn đã ghim.

Hồ sơ đầy đủ, raw outputs tổng hợp, page renders, receipt Orca và báo cáo bàn giao chỉ lưu Git-ignored trên D dưới `data/processed/thesis-writing-setup/`. Không commit PDF giảng viên, dataset, raw nghiên cứu hay thông tin tài khoản. Tóm tắt cuối có HEAD/PR và kết quả audit; commit/PR không tự cấp quyền merge hoặc nghiệm thu học vụ.

**Phần học vụ còn mở:** Owner/GVHD duyệt đề cương, xác nhận bản mẫu áp dụng và chính sách AI; sau đó Owner cung cấp bản nháp đầu tiên của một mục có bằng chứng để agent biên tập và truy nguồn theo workflow đã kiểm. Không tự chuyển sang viết toàn văn hoặc mở thực nghiệm.

Fresh-session smoke: Codex Sol Medium và Antigravity Neon Medium đều tự nhận safeshift-latex-writing trong runtime catalog trước khi đọc file, thấy sentinel cuối AGENTS và kiểm payload11/22 PASS. Receipt trên D trong hồ sơ setup; không coi metadata UI là serving proof hoặc suy không truncation trên mọi phiên. Antigravity retry ctx_888c1042b182 sau quota, giữ attempt cũ.
