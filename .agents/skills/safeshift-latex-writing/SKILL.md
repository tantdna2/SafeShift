---
name: safeshift-latex-writing
description: Rà cấu trúc LaTeX khóa luận, tham chiếu, bảng/hình, toán và mã giả theo mẫu trường; đối chiếu log cùng PDF đã render.
license: MIT
metadata:
  version: "0.1.0"
---

# safeshift-latex-writing

## SafeShift scope

Lấy class, phiên bản mẫu, engine, font, backend thư mục tham khảo và quy định trường làm đầu vào. Nếu chỉ có bản TeX hoặc mẫu chưa xác minh, ghi giới hạn kết luận. Owner viết lập luận theo §8.3. Sửa dàn trang phải giữ số, ký hiệu, nội dung và phạm vi chứng cứ. Dùng tệp được phép, xử lý cục bộ trên D. Skill không cấp quyền chạy thí nghiệm, cài gói, upload hoặc đổi cấu hình chung.

## Từ source đến trang in

- Lần theo main, các chapter được include, preamble, .bib và class. Giữ cấu hình mẫu; dùng backend đúng với .bst/BibTeX hoặc biblatex/Biber. Nêu chính xác package mà tài liệu thực sự đòi. Chọn tên nhãn ổn định theo loại; dò nhãn trùng, đối tượng mồ côi, đích dẫn chiếu sai dù số đã hiện, và mục trích dẫn không có bản ghi. Đối chiếu tiêu đề, mục lục và thứ tự giới thiệu từng đối tượng.
- Bảng để tên phía trên, hình để chú thích dưới theo cẩm nang tr.25 khi mẫu cho phép. Định nghĩa đơn vị, mẫu số, hướng metric và loại thanh sai số nếu có. Kiểm cỡ chữ sau thu nhỏ, nhãn tiếng Việt, bản in xám và chữ không bị cắt. Với sơ đồ CT2, kiểm đầu mũi tên từ GT chỉ tới khâu chấm sau khóa hàng. Dòng đứt hoặc màu phải có nghĩa nhất quán trong chú thích.
- Công thức cần ký hiệu được định nghĩa, số phương trình và tham chiếu đúng. Kiểm dấu trừ, bất đẳng thức, chỉ số dưới/trên và dấu câu ở trang xuất bản. Mã giả có đầu vào/đầu ra, thứ tự mua tín hiệu, khóa hàng, chấm điểm và giới hạn lượt thực dùng ≤ trần M/K. Mã giả không bổ sung phép thử ngoài protocol. Bảo toàn phiên bản, INVALID, nguồn tạm thời và giới hạn TRAIN trong tiêu đề, chú thích lẫn phần chữ.
- Nếu được phép build, dùng nguồn đáng tin, engine/backend đã chọn và scratch D; kiểm chế độ chặn tự cài theo từng tiến trình. Tôn trọng phạm vi shell escape của task. Lưu lệnh, phiên bản, exit status và log từng lượt; xử lý lỗi gốc đầu tiên, phân biệt cite/ref chưa ổn định với thiếu nguồn thật. Kiểm font/glyph, tràn lề và liên kết sau khi tham chiếu ổn định. Gắn bản PDF mới với source/digest; bản cũ không chứng minh lượt build mới thành công.
- Mở PDF render thực và xem từng trang được giao ở kích thước in. Kiểm bìa/ngắt trang, số trang, float xa đoạn dẫn, panel lệch, chữ đè, caption mất dấu, bảng qua trang, công thức/mã giả. So text trích với ảnh khi font nghi ngờ. Nếu không có PDF hoặc quyền build, trả kết quả soát source và ghi rõ phần thị giác chưa kiểm. Build chạy được vẫn có thể đưa số sang sai cột.

Bàn giao ngắn theo nhãn, đường dẫn/dòng, số trang, bằng chứng log hoặc quan sát, hệ quả và cách sửa nhỏ nhất. Đánh dấu phạm vi trang đã xem; để Owner quyết định mọi thay đổi nội dung.

Chuyển thể có sửa đổi từ [Calix-L/awesome-latex-skills](https://github.com/Calix-L/awesome-latex-skills/tree/7c29d3cd47d58aee62a271625eb7a79940030732) và [AMICW/latex-typesetting-advisor](https://github.com/AMICW/latex-typesetting-advisor/tree/9adc318272a3033370bf90f89585396602c6864c), MIT. Đã bỏ script, ví dụ cài đặt và lựa chọn mẫu tự động; bổ sung kiểm trang in và ý nghĩa sơ đồ SafeShift.
