# SafeShift — Sổ kiểm chứng trích dẫn (`CITATION_LEDGER.md`)

Mọi tài liệu tham khảo đưa vào `report/references.bib` và trích dẫn trong thân bài khóa luận bắt buộc phải đi qua sổ này với **ba trạng thái tách biệt**:

1. `METADATA`: Xác minh định danh thư mục học (tác giả, năm, tiêu đề chính xác, nơi công bố, DOI/URL chuẩn) từ nguồn chính thức (Crossref, ACL Anthology, NeurIPS/PMLR, Nature, arXiv).
2. `CLAIM_SUPPORT`: Xác minh trực tiếp trong toàn văn bài báo (ghi rõ mục/trang/bảng) rằng nguồn thực sự hỗ trợ đúng câu khẳng định đặt cạnh trích dẫn trong khóa luận.
3. `BIB_READY`: Chỉ chuyển sang `READY` và chép vào `report/references.bib` khi cả `METADATA = VERIFIED` và `CLAIM_SUPPORT = VERIFIED`. Không bao giờ bịa DOI, tên tạp chí, số trang hoặc mượn trích dẫn thứ cấp chưa đọc gốc.

**BIB_READY của toàn bộ năm dòng hạt giống hiện là NOT_READY.** Chưa mục nào được nhập vào references.bib. InspecSafe-V1: CC BY 4.0 là kết luận kế thừa INHERITED_SOURCE_AUDIT theo THESIS_DATA_PROTOCOL, không phải xác minh pháp lý mới; bản Zenodo v1.0.1 cũng cần kiểm metadata/toàn văn.

## 1. Hạt giống nguồn hiện có trong tài liệu SafeShift (cần xác minh độc lập trước khi vào `references.bib`)

### Nguồn kỹ thuật của mẫu trình bày

| Khóa trong `template-source.bib` | Đối tượng và ngày kiểm | METADATA | CLAIM_SUPPORT | BIB_READY |
| --- | --- | --- | --- | --- |
| `hcmusTemplate` | HCMUS Thesis Template, kho của toduckhanh (chủ sở hữu bản quyền ghi ở LICENSE), commit `0782f49171c7952fdfe425361a0eca5d76ff7968` ngày 28/07/2026, Git ghi YneNuh là tác giả commit. Đối chiếu ngày 04/12/2026. | VERIFIED theo README, LICENSE và Git tại revision này | VERIFIED cho câu ghi nguồn mẫu ở “Ghi chú bản nháp”; quyền dùng logo khi phát hành và việc trường duyệt mẫu cho sinh viên còn chờ xác nhận | READY cho nguồn kỹ thuật |

[README tại revision đã kiểm](https://github.com/toduckhanh/HCMUS_Thesis_Template/tree/0782f49171c7952fdfe425361a0eca5d76ff7968). Owner dùng `references.bib` cho tài liệu khoa học sau khi kiểm chứng từng dòng bên dưới.

Theo chỉ thị Owner sau đó, toàn bộ trang “Ghi chú bản nháp” đã bỏ khỏi bản in. Mô tả CLAIM_SUPPORT ở hàng trên giữ dấu vết kiểm bản cũ; entry hiện chỉ giữ nguồn kỹ thuật có thật trong bibliography qua nocite, không còn câu dẫn nguồn ở trang đã xóa và không được dùng thay bằng chứng khoa học.

Các mục dưới đây được ghi nhận từ liên kết có sẵn trong `docs/research/FULL_TRAIN_BENCHMARK_V1.md` và `docs/research/THESIS_CT123_PREPARATION.md`. Do chưa chạy đợt truy xuất và đọc toàn văn riêng cho Chương 2, cột `METADATA` và `CLAIM_SUPPORT` được giữ ở trạng thái `UNRESOLVED` (ngoại trừ định danh nội bộ đã lưu trong repo).

| BibKey dự kiến | Chủ đề trong SafeShift | Định danh đã lưu trong tài liệu repo | Trạng thái `METADATA` | Trạng thái `CLAIM_SUPPORT` | Mục đích trích dẫn dự kiến | Ghi chú xác minh còn thiếu | BIB_READY |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `liu2026inspecsafe_data` | Bộ dữ liệu InspecSafe-V1 (bài báo dữ liệu & bản phát hành) | DOI `10.1038/s41597-026-07796-x`; arXiv `2601.21173` (`2601.21173v2`); HF revision `f3cb7d3e7827c1afc1c5bfd0524257984bba46ab` (CC BY 4.0) | `UNRESOLVED` (cần lấy BibTeX đầy đủ từ DOI/Nature Scientific Data) | `UNRESOLVED` (cần kiểm trực tiếp mục định nghĩa nhãn 4 mức & quy tắc max-severity trên toàn văn) | Ch. 1, Ch. 2.2.1, Ch. 3.2, Ch. 4.1 | Đã dẫn trong `FULL_TRAIN_BENCHMARK_V1.md` và `THESIS_CT123_PREPARATION.md`; cần đối chiếu danh sách tác giả đầy đủ và năm/tập/số. | `NOT_READY` |
| `geifman2017selective` | Phân loại có chọn lọc (Selective Classification) | URL `https://proceedings.neurips.cc/paper/2017/hash/4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html` | `UNRESOLVED` (cần xuất BibTeX chính thức từ NeurIPS 2017) | `UNRESOLVED` (cần kiểm định nghĩa risk–coverage trong toàn văn) | Ch. 2.1.2, Ch. 2.3.1, Ch. 3.3 | Không suy ngược từ selective classification đơn mô hình sang bài toán mua peer hai ngân sách $(M, K)$ của CT2. | `NOT_READY` |
| `guo2017calibration` | Hiệu chuẩn xác suất mạng nơ-ron (Calibration) | URL `https://proceedings.mlr.press/v70/guo17a.html` | `UNRESOLVED` (cần xuất BibTeX chính thức từ PMLR v70) | `UNRESOLVED` (cần kiểm định nghĩa ECE/reliability và giới hạn) | Ch. 2.1.2, Ch. 3.3.2 | Dùng để tách bạch xếp hạng (AUROC) với hiệu chuẩn xác suất và nêu điều kiện tối thiểu của calibration. | `NOT_READY` |
| `ovadia2019shift` | Độ bất định dưới dịch chuyển phân phối (Dataset Shift) | URL `https://proceedings.neurips.cc/paper/2019/hash/8558cb408c1d76621371888657d2eb1d-Abstract.html` | `UNRESOLVED` (cần xuất BibTeX chính thức từ NeurIPS 2019) | `UNRESOLVED` (cần kiểm kết luận về suy giảm calibration dưới domain shift) | Ch. 2.1.2, Ch. 6.3 | Hỗ trợ lập luận kiểm tra E3 domain shift trước khi tin vào điểm bất định hay calibration. | `NOT_READY` |
| `jacovi2020faithfulness` | Đánh giá tính trung thực của giải thích (Faithfulness) | URL `https://aclanthology.org/2020.acl-main.386/` | `UNRESOLVED` (cần xuất BibTeX chính thức từ ACL Anthology 2020) | `UNRESOLVED` (cần kiểm phân biệt plausibility vs faithfulness) | Ch. 2.3.2, Ch. 3.4, Ch. 6.2 | Hỗ trợ ranh giới CT3: truy nguồn khác giải thích thị giác trung thực. | `NOT_READY` |

## 2. Nhóm tài liệu cần bổ sung trong đợt tổng quan Chương 2 (chưa điền để tránh bịa nguồn)

Các nhóm tài liệu dưới đây đang ở trạng thái `UNRESOLVED` và sẽ được tìm kiếm, đọc chọn lọc và xác minh bằng skill `safeshift-literature-review` + `safeshift-citation-management` trước khi viết Chương 2:

1. **VLM mã nguồn mở được sử dụng trong SafeShift:** Tài liệu kỹ thuật chính thức của Qwen3-VL, InternVL3.5 và MiniCPM-V tương ứng đúng họ/phiên bản đang dùng trong dự án.
2. **Sinh đầu ra có cấu trúc và ràng buộc ngữ pháp (constrained decoding / grammar):** Tài liệu cơ sở giải thích ảnh hưởng của ràng buộc bộ giải mã lên phân phối nhãn (phục vụ mục 2.1.1 và thảo luận Nhóm B).
3. **Nhận diện nguy cơ an toàn công nghiệp bằng CV/VLM:** Các benchmark an toàn công nghiệp/xây dựng/PPE để lập ma trận so sánh ở mục 2.2 và 2.4 (chỉ so theo nhiệm vụ, hệ nhãn, nguồn và giao thức; không chép số SOTA khác giao thức).
4. **Học tập/rà soát có sự tham gia của con người (learning to defer / human-in-the-loop triage) và hệ thống kiểm toán truy nguồn:** Phục vụ mục 2.3.1 và 2.3.2.

## 3. Quy tắc kiểm tra trước khi đóng băng Chương 2

- Không còn bất kỳ mục nào trong `report/references.bib` vắng mặt ở sổ này hoặc có trạng thái `UNRESOLVED`.
- Mọi mục trích dẫn tổng hợp trong `report/fixtures/synthetic_refs.bib` tuyệt đối **không** được nạp vào `report/references.bib`.
