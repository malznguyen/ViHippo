#! PHỤ LỤC

## PHỤ LỤC A. TÁI LẬP KẾT QUẢ

Mã nguồn, dữ liệu và kết quả của đề án được quản lý bằng git. Bảng A.1 liệt kê các mốc phiên bản và tệp số liệu chính. Mỗi số liệu trong Chương 3 được ghi trong sổ số liệu của dự án kèm tệp nguồn.

TABLE: Bảng A.1. Các mốc phiên bản và tệp số liệu
| Hạng mục | Phiên bản / tệp |
|---|---|
| Kho văn bản đóng băng | thẻ git corpus-v1; data/corpus_manifest.jsonl, data/corpus_report.md |
| Bộ phân đoạn đóng băng | commit 40a01ae (vihippo/corpus.py) |
| Đồ thị tham chiếu đã kiểm tra | commit bf2706b (data/reference_graph.jsonl, data/review/REVIEW.md) |
| Bộ dữ liệu ViAdmin-MHQA | data/viadmin_mhqa.jsonl (272 câu, trường split); bản khóa cấu hình tại commit b26781c, bản sửa 2 câu sau kiểm định tại commit a514117 |
| Mã nguồn HippoRAG 2 | third_party/HippoRAG, commit d5c8329, không sửa đổi |
| Sổ số liệu | docs/so-lieu/SO_LIEU.md |
| Cấu hình chọn trên tập phát triển | outputs/runs/real-reviewed/dev_lock.json, dev_tuning.json (commit 42edb9e) |
| Kết quả truy xuất kiểm thử | data/eval/test_retrieval_summary.json, outputs/runs/real-reviewed/ (commit 6cacb8f) |

Các tham số được đặt qua biến môi trường với giá trị mặc định trong vihippo/config.py; khóa truy cập Azure được lưu ngoài kho mã và không được công bố.

## PHỤ LỤC B. KẾT QUẢ CHỌN THAM SỐ TRÊN TẬP PHÁT TRIỂN

Bảng B.1 trình bày kết quả của 12 cấu hình trên 53 câu phát triển có đoạn bằng chứng. Cấu hình được chọn (in đậm) có nDCG@10 cao nhất; khi bằng nhau, ưu tiên giá trị mặc định.

TABLE: Bảng B.1. Lưới tham số của ViHippoRAG trên tập phát triển
| Trọng số vector w₂ | Chế độ hiệu lực | Hệ số α | nDCG@10 | Recall@5 |
|---:|---|---:|---:|---:|
| 0,0 | Giảm điểm | 0,5 | 0,5479 | 0,6321 |
| 0,0 | Giảm điểm | 1,0 | 0,5665 | 0,6321 |
| 0,0 | Hạ hạng | 0,5 | 0,5124 | 0,5849 |
| 0,0 | Hạ hạng | 1,0 | 0,5311 | 0,5849 |
| 0,5 | Giảm điểm | 0,5 | 0,6004 | 0,6321 |
| 0,5 | Giảm điểm | 1,0 | 0,6050 | 0,6321 |
| 0,5 | Hạ hạng | 0,5 | 0,5597 | 0,5755 |
| 0,5 | Hạ hạng | 1,0 | 0,5643 | 0,5755 |
| 1,0 | Giảm điểm | 0,5 | 0,6068 | 0,6321 |
| **1,0** | **Giảm điểm** | **1,0** | **0,6068** | **0,6321** |
| 1,0 | Hạ hạng | 0,5 | 0,5512 | 0,5849 |
| 1,0 | Hạ hạng | 1,0 | 0,5512 | 0,5849 |

## PHỤ LỤC C. VÍ DỤ CÂU HỎI TRONG BỘ DỮ LIỆU ViAdmin-MHQA

Bảng C.1 trình bày một số câu hỏi minh họa cho các loại câu hỏi trong bộ dữ liệu, kèm đáp án và đoạn bằng chứng.

TABLE: Bảng C.1. Một số câu hỏi minh họa
| Loại | Câu hỏi | Đáp án | Đoạn bằng chứng |
|---|---|---|---|
| Đơn bước (đồ thị) | Giáo viên trường phổ thông phải đạt chuẩn nào về trình độ (theo Quy chế tổ chức và hoạt động của Đại học Huế)? | trình độ chuẩn | Quy chế tổ chức và hoạt động của Đại học Huế, Điều 36, Khoản 1 |
| Đa bước (văn bản) | Thông báo xử lý học vụ học kỳ 2 năm học 2025-2026 của Trường Đại học Văn Hiến có nhắc đến buộc thôi học; theo quy chế đào tạo của trường, sinh viên tự ý bỏ học trong bao lâu thì bị buộc thôi học? | từ một học kỳ chính trở lên | TB 280/MYH26/VHU/TB, Mục 1; Quy chế đào tạo trình độ đại học theo phương thức tín chỉ, Điều 14, Khoản 3 |
| Đã sửa đổi (văn bản) | Theo quy chế thạc sĩ sửa đổi đang áp dụng tại Đại học Huế, ngoài văn bằng, chứng chỉ ngoại ngữ, người dự tuyển cao học còn có thể đạt điều kiện ngoại ngữ bằng cách nào? | kỳ thi đánh giá năng lực ngoại ngữ đầu vào làm điều kiện dự tuyển cao học | QĐ 380/QĐ-ĐHH, Điều 1, Khoản 4 |
| Tại mốc thời gian (văn bản) | Trong mùa tuyển sinh năm 2025, thí sinh được đăng ký bao nhiêu nguyện vọng vào các ngành đào tạo của Đại học Huế? | không hạn chế số lượng | QĐ 623/QĐ-ĐHH, Điều 1, Khoản 6 |
| So sánh (đồ thị) | Mốc thời gian được nêu trong hai thông báo 1291/TB-ĐHVH và 202/2021/VHU/TB lần lượt là gì? | Từ ngày 06/09 đến hết ngày 13/09/2019; Từ ngày ra thông báo đến ngày 01/09/2021 | TB 1291/TB-ĐHVH, Mục 2; TB 202/2021/VHU/TB, Mục 1 |
| Không có đáp án (đồ thị) | Trong Quy định về biên soạn, thẩm định, xuất bản và sử dụng giáo trình giáo dục đại học tại Đại học Huế, ngân sách hằng năm dành cho việc biên soạn giáo trình được quy định ở mức bao nhiêu tiền? | (từ chối) | – |
