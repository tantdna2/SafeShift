# SafeShift — Sổ kiểm chứng trích dẫn (`CITATION_LEDGER.md`)

Mọi tài liệu tham khảo đưa vào `report/references.bib` và trích dẫn trong thân bài khóa luận bắt buộc phải đi qua sổ này với **ba trạng thái tách biệt**:

1. `METADATA`: Xác minh định danh thư mục học (tác giả, năm, tiêu đề chính xác, nơi công bố, DOI/URL chuẩn) từ nguồn chính thức (Crossref, ACL Anthology, NeurIPS/PMLR, Nature, arXiv).
2. `CLAIM_SUPPORT`: Xác minh trực tiếp trong toàn văn bài báo (ghi rõ mục/trang/bảng) rằng nguồn thực sự hỗ trợ đúng câu khẳng định đặt cạnh trích dẫn trong khóa luận.
3. `BIB_READY`: Chỉ chuyển sang `READY` và chép vào `report/references.bib` khi cả `METADATA = VERIFIED` và `CLAIM_SUPPORT = VERIFIED`. Không bao giờ bịa DOI, tên tạp chí, số trang hoặc mượn trích dẫn thứ cấp chưa đọc gốc.

Trạng thái hiện hành của các nguồn dùng trong Chương 4 nằm ở phần đối chiếu dưới đây. InspecSafe-V1: CC BY 4.0 là kết luận kế thừa INHERITED_SOURCE_AUDIT theo THESIS_DATA_PROTOCOL, không phải xác minh pháp lý mới; bản Zenodo v1.0.1 cũng cần kiểm metadata/toàn văn.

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
| Liu et al. | InspecSafe-V1 | arXiv v2 và Scientific Data, cùng công trình | Xem đối chiếu Chương 4 | Đã kiểm trên v2 | Quy tắc lấy ảnh và nhãn | Dùng một khóa liu2026inspecsafeV2 | READY (v2) |
| `geifman2017selective` | Phân loại có chọn lọc (Selective Classification) | URL `https://proceedings.neurips.cc/paper/2017/hash/4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html` | `UNRESOLVED` (cần xuất BibTeX chính thức từ NeurIPS 2017) | `UNRESOLVED` (cần kiểm định nghĩa risk–coverage trong toàn văn) | Ch. 2.1.2, Ch. 2.3.1, Ch. 3.3 | Không suy ngược từ selective classification đơn mô hình sang bài toán mua peer hai ngân sách $(M, K)$ của CT2. | `NOT_READY` |
| `ovadia2019shift` | Độ bất định dưới dịch chuyển phân phối (Dataset Shift) | URL `https://proceedings.neurips.cc/paper/2019/hash/8558cb408c1d76621371888657d2eb1d-Abstract.html` | `UNRESOLVED` (cần xuất BibTeX chính thức từ NeurIPS 2019) | `UNRESOLVED` (cần kiểm kết luận về suy giảm calibration dưới domain shift) | Ch. 2.1.2, Ch. 6.3 | Hỗ trợ lập luận kiểm tra E3 domain shift trước khi tin vào điểm bất định hay calibration. | `NOT_READY` |

## 2. Nhóm tài liệu cần bổ sung trong đợt tổng quan Chương 2 (chưa điền để tránh bịa nguồn)

Các nhóm tài liệu dưới đây đang ở trạng thái `UNRESOLVED` và sẽ được tìm kiếm, đọc chọn lọc và xác minh bằng skill `safeshift-literature-review` + `safeshift-citation-management` trước khi viết Chương 2:

1. **VLM mã nguồn mở được sử dụng trong SafeShift:** Tài liệu kỹ thuật chính thức của Qwen3-VL, InternVL3.5 và MiniCPM-V tương ứng đúng họ/phiên bản đang dùng trong dự án.
2. **Sinh đầu ra có cấu trúc và ràng buộc ngữ pháp (constrained decoding / grammar):** Tài liệu cơ sở giải thích ảnh hưởng của ràng buộc bộ giải mã lên phân phối nhãn (phục vụ mục 2.1.1 và thảo luận Nhóm B).
3. **Nhận diện nguy cơ an toàn công nghiệp bằng CV/VLM:** Các benchmark an toàn công nghiệp/xây dựng/PPE để lập ma trận so sánh ở mục 2.2 và 2.4 (chỉ so theo nhiệm vụ, hệ nhãn, nguồn và giao thức; không chép số SOTA khác giao thức).
4. **Học tập/rà soát có sự tham gia của con người (learning to defer / human-in-the-loop triage) và hệ thống kiểm toán truy nguồn:** Phục vụ mục 2.3.1 và 2.3.2.

## 3. Quy tắc kiểm tra trước khi đóng băng Chương 2

- Không còn bất kỳ mục nào trong `report/references.bib` vắng mặt ở sổ này hoặc có trạng thái `UNRESOLVED`.
- Mọi mục trích dẫn tổng hợp trong `report/fixtures/synthetic_refs.bib` tuyệt đối **không** được nạp vào `report/references.bib`.

## Đối chiếu riêng cho Chương 4, 04/12/2026

`liu2026inspecsafeV2` — VERIFIED_METADATA, VERIFIED_SUPPORT, BIB_READY cho arXiv:2601.21173v2. Mục ghi phiên bản cụ thể đã đọc, với tiêu đề và mười tác giả theo [trang metadata](https://arxiv.org/abs/2601.21173v2). Tại mục *Technical Validation*, phần *Data Quality Assessment* xác nhận quy tắc chọn nguy cơ nghiêm trọng nhất trong ảnh có nhiều nguy cơ. Phần *Benchmark Evaluation* xác nhận cách lấy khung RGB theo điểm kiểm tra và số khung trong từng split. Các bằng chứng này không xác định nguyên nhân lỗi của Qwen3 hoặc tính độc lập giữa các điểm. [Toàn văn v2](https://arxiv.org/html/2601.21173v2). Bản công bố cùng tiêu đề và danh sách tác giả ở Scientific Data 13(1), bài 1198 (2026), DOI 10.1038/s41597-026-07796-x. Metadata tạp chí đối chiếu qua Crossref. Phiên bản toàn văn dùng để xác minh câu trong chương là arXiv v2. Giữ một khóa thư mục cho phiên bản này.

| Khóa dùng trong Chương 4 | Nguồn sơ cấp và vị trí | Khẳng định được hỗ trợ | METADATA / CLAIM_SUPPORT / BIB_READY |
|---|---|---|---|
| bai2025qwen3vl | [Bai và cộng sự, Qwen3-VL Technical Report, phần giới thiệu họ mô hình](https://arxiv.org/abs/2511.21631v2) | Danh tính họ Qwen3-VL. Revision, môi trường và kết quả của SafeShift tra theo hồ sơ nội bộ. | VERIFIED / VERIFIED / READY |
| wang2025internvl35 | [Wang và cộng sự, InternVL3.5, mô tả họ mô hình](https://arxiv.org/abs/2508.18265v2) | Họ InternVL3.5. Grammar V2 là cấu hình SafeShift. | VERIFIED / VERIFIED / READY |
| minicpm4card | [OpenBMB, README, mục MiniCPM-V 4.0, revision đã dùng](https://huggingface.co/openbmb/MiniCPM-V-4/blob/6f69a8235885be89608f3a71ffd40695b379e1e7/README.md) | SigLIP2-400M và MiniCPM4-3B. Ngoại lệ FP32 lấy từ hồ sơ kỹ thuật nội bộ. | VERIFIED / VERIFIED / READY |
| guo2017calibration | [Guo và cộng sự, ICML 2017, tóm tắt và định nghĩa hiệu chuẩn](https://proceedings.mlr.press/v70/guo17a.html) | Diễn giải xác suất dự báo theo tần suất đúng. Không chứng thực HNLO của SafeShift. | VERIFIED / VERIFIED / READY |
| jacovi2020faithfulness | [Jacovi và Goldberg, ACL 2020, phân biệt plausibility và faithfulness](https://aclanthology.org/2020.acl-main.386/) | Việc giải thích có vẻ hợp lý khác với bằng chứng về cơ chế quyết định. Chưa đo lợi ích CT3 trên người dùng. | VERIFIED / VERIFIED / READY |
