#! PHỤ LỤC

## PHỤ LỤC A. TÁI LẬP KẾT QUẢ

Mã nguồn, dữ liệu và kết quả của đề án được quản lý bằng git. Bảng A.1 liệt kê các mốc phiên bản và tệp số liệu chính. Mỗi số liệu trong Chương 3 được ghi trong sổ số liệu của dự án kèm tệp nguồn.

TABLE: Bảng A.1. Các mốc phiên bản và tệp số liệu
| Hạng mục | Phiên bản / tệp |
|---|---|
| Kho văn bản đóng băng | thẻ git corpus-v1; data/corpus_manifest.jsonl, data/corpus_report.md |
| Bộ phân đoạn đóng băng | commit 40a01ae (vihippo/corpus.py) |
| Đồ thị tham chiếu đã kiểm tra | commit bf2706b (data/reference_graph.jsonl, data/review/REVIEW.md) |
| Bộ dữ liệu ViAdmin-MHQA | data/viadmin_mhqa.jsonl (272 câu, trường split) |
| Mã nguồn HippoRAG 2 | third_party/HippoRAG, commit d5c8329, không sửa đổi |
| Sổ số liệu | docs/so-lieu/SO_LIEU.md |
| Cấu hình chọn trên tập phát triển | [[CHỜ: tệp khóa cấu hình dev và commit]] |
| Kết quả kiểm thử | [[CHỜ: thư mục outputs/runs/… và commit]] |

Các tham số được đặt qua biến môi trường với giá trị mặc định trong vihippo/config.py; khóa truy cập Azure được lưu ngoài kho mã và không được công bố.

## PHỤ LỤC B. KẾT QUẢ CHỌN THAM SỐ TRÊN TẬP PHÁT TRIỂN

[[CHỜ SỐ: bảng lưới 3 × 2 × 2 = 12 cấu hình (w₂, chế độ hiệu lực, α) với Recall@5, nDCG@10, MRR trên 60 câu phát triển; đánh dấu cấu hình được chọn.]]

## PHỤ LỤC C. VÍ DỤ CÂU HỎI TRONG BỘ DỮ LIỆU ViAdmin-MHQA

TABLE: Bảng C.1. Một số câu hỏi minh họa
| Loại | Câu hỏi | Đáp án | Đoạn bằng chứng |
|---|---|---|---|
| Đơn bước (đồ thị) | Giáo viên trường phổ thông phải đạt chuẩn nào về trình độ (theo Quy chế tổ chức và hoạt động của Đại học Huế)? | trình độ chuẩn | Quy chế tổ chức và hoạt động của Đại học Huế, Điều 36, Khoản 1 |
| Đa bước (văn bản) | Thông báo xử lý học vụ học kỳ 2 năm học 2025-2026 của Trường Đại học Văn Hiến có nhắc đến buộc thôi học; theo quy chế đào tạo của trường, sinh viên tự ý bỏ học trong bao lâu thì bị buộc thôi học? | từ một học kỳ chính trở lên | TB 280/MYH26/VHU/TB, Mục 1; Quy chế đào tạo trình độ đại học theo phương thức tín chỉ, Điều 14, Khoản 3 |
| Đã sửa đổi (văn bản) | Theo quy chế thạc sĩ sửa đổi đang áp dụng tại Đại học Huế, ngoài văn bằng, chứng chỉ ngoại ngữ, người dự tuyển cao học còn có thể đạt điều kiện ngoại ngữ bằng cách nào? | kỳ thi đánh giá năng lực ngoại ngữ đầu vào làm điều kiện dự tuyển cao học | QĐ 380/QĐ-ĐHH, Điều 1, Khoản 4 |
| Tại mốc thời gian (văn bản) | Trong mùa tuyển sinh năm 2025, thí sinh được đăng ký bao nhiêu nguyện vọng vào các ngành đào tạo của Đại học Huế? | không hạn chế số lượng | QĐ 623/QĐ-ĐHH, Điều 1, Khoản 6 |
| So sánh (đồ thị) | Mốc thời gian được nêu trong hai thông báo 1291/TB-ĐHVH và 202/2021/VHU/TB lần lượt là gì? | Từ ngày 06/09 đến hết ngày 13/09/2019; Từ ngày ra thông báo đến ngày 01/09/2021 | TB 1291/TB-ĐHVH, Mục 2; TB 202/2021/VHU/TB, Mục 1 |
| Không có đáp án (đồ thị) | Trong Quy định về biên soạn, thẩm định, xuất bản và sử dụng giáo trình giáo dục đại học tại Đại học Huế, ngân sách hằng năm dành cho việc biên soạn giáo trình được quy định ở mức bao nhiêu tiền? | (từ chối) | – |

## PHỤ LỤC D. KHAI BÁO SỬ DỤNG CÔNG CỤ TRÍ TUỆ NHÂN TẠO

Trong quá trình thực hiện đề án, học viên sử dụng công cụ trí tuệ nhân tạo ở các công việc sau; mọi kết quả đều được học viên kiểm tra và chịu trách nhiệm:

- Mô hình gpt-5.6-luna (Azure OpenAI) được dùng như một thành phần của phương pháp và quy trình thực nghiệm: trích xuất bộ ba, lọc bộ ba, sinh câu trả lời, sinh và chấm câu hỏi từ đồ thị tham chiếu, chấm độ trung thực.
- 50 câu hỏi không sinh từ đồ thị được LLM soạn trực tiếp từ văn bản; học viên duyệt và sửa (mục 3.1.2.3).
- Rà soát đồ thị tham chiếu có sự hỗ trợ của LLM để phát hiện sai sót; học viên kiểm tra và quyết định cuối cùng (mục 3.1.2.1).
- Trợ lý lập trình và trợ lý AI được dùng để hỗ trợ viết mã nguồn, soạn thảo và biên tập văn bản đề án. [[HỌC VIÊN: đối chiếu quy định hiện hành của Nhà trường về sử dụng AI trong luận văn/đề án và điều chỉnh mục này cho đúng thực tế.]]
