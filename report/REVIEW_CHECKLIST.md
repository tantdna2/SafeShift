# SafeShift — Checklist kiểm định bản thảo hai vòng (`REVIEW_CHECKLIST.md`)

Thực hiện kiểm định theo đúng hai vòng tách biệt cho từng chương và cho toàn bộ khóa luận trước khi bàn giao GVHD hoặc bảo vệ.

## Vòng 1 — Kiểm định Vĩ mô (Cấu trúc, Lập luận và Độ trung thực khoa học)

### 1.1. Bố cục và mạch lập luận
- [ ] Chương mở đầu có đoạn dẫn nêu mục đích chương và kết nối trực tiếp về câu hỏi nghiên cứu (RQ) trong `THESIS_OUTLINE.md`.
- [ ] Không có mục con đơn độc chỉ tạo ra để đánh số.
- [ ] Chương 2 tổng hợp theo trục tiêu chí (nhiệm vụ, hệ nhãn, dữ liệu, giao thức, chi phí, giới hạn), không liệt kê nối đuôi theo từng tác giả và không chép số SOTA khác giao thức.
- [ ] Chương 5 tách sạch quan sát định lượng khỏi suy đoán nguyên nhân; mọi diễn giải và giải thích cạnh tranh nằm ở Chương 6.
- [ ] Chương 7 không đưa phát hiện mới và phân biệt rõ phần đã chứng minh với phần còn chờ điều kiện.

### 1.2. Độ trung thực tuyệt đối với CT1–CT3 và ràng buộc SafeShift
- [ ] **CT1:** Nêu rõ ba nhánh A/B/C dùng cùng một Qwen3 revision; primary endpoint duy nhất là `B − A` trên recall `Level01`; không áp đặt Cohen's $\kappa$ bắt buộc khi chưa có quyết định thang đo/xử lý thiếu; không báo kết quả audit/inference khi chưa có receipt thực.
- [ ] **CT2:** Tách bạch ngân sách trần với mức thực dùng (`M_used <= M_cap`, `K_used <= K_cap`); khẳng định rõ GT chỉ tham gia chấm sau khi hàng đợi đã khóa; không ép đối chứng ngẫu nhiên dùng hết $M$; giữ đúng 3 sản phẩm nhãn dị thể + độ nhạy MiniCPM strict C1; không gộp series HNLO không tương thích; phân biệt "đưa vào hàng rà soát" với "con người sửa đúng".
- [ ] **CT3:** Tách bạch kiểm chứng chức năng truy nguồn với đánh giá người dùng (study cần quyền riêng); không suy vùng nguy cơ từ polygon vật thể.
- [ ] **Trạng thái nguồn và dữ liệu:** Bảo toàn cờ `PROVISIONAL_PRE_FINAL_ADMISSION` và `EXPLORATORY_EXPOSED_TRAIN`; giữ `TEST 1.250` đóng (`CLOSED`); không chia lại TRAIN thành "validation độc lập".
- [ ] **Phạm vi học vụ:** Không tuyên bố cấu hình nháp là mẫu chính thức của trường khi mẫu trường và chính sách AI còn `UNRESOLVED`.

### 1.3. Quyền làm chủ Mục 8.3 và 4 bài kiểm thực chất
- [ ] Mọi khẳng định đều có mã ánh xạ trong `CLAIM_EVIDENCE.md` và không vượt giới hạn suy luận.
- [ ] `AI_USE_LOG.md` ghi nhận đầy đủ các phiên hỗ trợ kỹ thuật/biên tập, không dùng điểm số AI detector làm thước đo.
- [ ] Owner tự kiểm chứng được nguồn gốc số liệu, lý do lựa chọn thiết kế và giải thích cạnh tranh cho mọi đoạn văn.

---

## Vòng 2 — Kiểm định Vi mô (Văn phong, Số liệu, Trích dẫn, LaTeX và PDF)

### 2.1. Văn phong tiếng Việt và thuật ngữ
- [ ] Mỗi đoạn văn có một ý trung tâm rõ ràng, chủ thể và động từ cụ thể, tránh danh hóa nặng nề kiểu văn dịch.
- [ ] Mức độ khẳng định (hedging) khớp trạng thái bằng chứng (`STYLE_GUIDE.md` §3).
- [ ] Không dùng cụm nhập nhằng *"nhãn chuẩn"*; dùng thống nhất *"nhãn hợp lệ theo bộ bốn mức"* vs *"nhãn tham chiếu (GT)"* và toàn bộ bảng `GLOSSARY.md`.
- [ ] Hạn chế gạch ngang dài (`—`) và nhãn mở đoạn lặp máy móc; giữ nguyên ngữ nghĩa, phủ định và điều kiện sau mọi lượt biên tập.

### 2.2. Đối chiếu cơ học Số liệu và Trích dẫn
- [ ] 100% con số, tử số, mẫu số, support và mã băm trong văn bản/bảng/hình khớp `NUMBERS_LEDGER.md`.
- [ ] Không dùng tổng $N=3.763$ làm mẫu số chung cho FNR (749), FPR (3.014) hay severe miss (490); mẫu số 0 ghi `undefined`.
- [ ] 100% mục trích dẫn có mặt trong `CITATION_LEDGER.md` với cả `METADATA = VERIFIED` và `CLAIM_SUPPORT = VERIFIED`; không còn mục `UNRESOLVED` hay mục tổng hợp từ `fixtures/`.

### 2.3. LaTeX và PDF thực tế
- [ ] Chỉ gọi entrypoint trong BUILD.md; mọi wrapper MiKTeX/probe đều có --miktex-disable-installer, --miktex-disable-maintenance, --miktex-disable-diagnose; engine thêm --disable-installer và --disable-write18.
- [ ] Cwd/temp/output/aux/UserConfig/UserData/UserInstall/fontcache trên D; kho local trống; không chạy MiKTeX Poppler wrappers như pdffonts/pdftotext/pdftoppm ngoài runner.
- [ ] Receipt không có fatal, ignored error, undefined ref/cite, missing glyph hoặc overfull chưa xử lý; child_log_audit.violation_count=0. Log đầy đủ được giữ.
- [ ] PyMuPDF kiểm font nhúng và text layer tiếng Việt, render mọi trang. Build/QA tự động khác kiểm thị giác; người kiểm xem từng trang cỡ đọc được, ghi page ledger.
- [ ] Snapshot các thư mục C được theo dõi không thay đổi trong cửa sổ build; đây chỉ là kiểm count/latestmtime, không phải chứng minh toàn filesystem read-only hoặc không có mạng.
- [ ] Kiểm bảng nhiều trang lặp tiêu đề, caption, hình/mũi tên, công thức và mã giả; không dùng PASS của fixture làm chứng nhận mẫu trường.
