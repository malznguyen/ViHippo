## 3.1.3. Thống kê bộ dữ liệu ViAdmin-MHQA

Bộ đã sửa và chia seed 20261203: **272 câu (222 graph + 50 manual), dev 60 / test 212**. Lệch đề cương 60/240 vì chỉ có 222 câu graph đạt bước chọn trước rà soát; không sinh bù giảm chất lượng.

| qtype | nguồn | dev | test | tổng |
|---|---|---:|---:|---:|
| aggregate | graph | 4 | 13 | 17 |
| aggregate | manual | 1 | 4 | 5 |
| amended | graph | 6 | 21 | 27 |
| amended | manual | 2 | 6 | 8 |
| as_of | manual | 1 | 4 | 5 |
| comparison | graph | 5 | 17 | 22 |
| comparison | manual | 1 | 4 | 5 |
| historical | graph | 0 | 1 | 1 |
| historical | manual | 0 | 1 | 1 |
| multihop | graph | 12 | 41 | 53 |
| multihop | manual | 2 | 5 | 7 |
| single | graph | 16 | 58 | 74 |
| single | manual | 3 | 11 | 14 |
| unanswerable | graph | 6 | 22 | 28 |
| unanswerable | manual | 1 | 4 | 5 |

Số bước (số câu theo nguồn): 1: graph 129, manual 29; 2: graph 92, manual 20; 3: graph 1, manual 1.
Độ dài trung bình graph: câu hỏi 28.0 từ; tổng đáp án 9.1 từ (tách theo khoảng trắng).
Độ dài trung bình manual: câu hỏi 28.4 từ; tổng đáp án 6.3 từ (tách theo khoảng trắng).

Phân bố theo cơ quan (một câu có thể thuộc nhiều cơ quan): Đại học Huế: 127; Trường Đại học Nha Trang: 47; Trường Đại học Văn Hiến: 45; Đại học Quốc gia Hà Nội: 37; Thủ tướng Chính phủ: 3; Đại học Sư phạm Hà Nội 2: 2; Trường Đại học Kinh tế, Đại học Huế: 2; Đại học Bách khoa Hà Nội: 2; Trường Đại học Nông Lâm, Đại học Huế: 1; Trường Đại học Cần Thơ: 1.
Phân bố theo nhóm (một câu có thể thuộc nhiều nhóm): dh-van-hien-dao-tao-trinh-do-dai-hoc-theo-2022: 45; dh-hue-tuyen-sinh-va-dao-tao-trinh-do-2021: 44; nha-trang-tien-si: 44; dh-hue-ban-hanh-quy-dinh-cach-lap-so-2025: 30; dh-quoc-gia-ha-noi-quan-ly-hoat-dong-khoa-hoc-va-2015: 22; dh-hue-dao-tao-tu-xa-trinh-do-dai: 20; dh-quoc-gia-ha-noi-quan-ly-tai-san-tri-tue-o-2021: 15; dh-hue-ban-hanh-quy-che-tuyen-sinh-dai-2023: 14; dh-hue-ve-dieu-kien-trinh-tu-thu-tuc: 12; distractor: 11; dh-hue-ve-viec-phan-cong-nhiem-vu-cua-2022: 4; dh-hue-ban-hanh-quy-dinh-dieu-kien-trinh-2022: 3; chinhphu-quy-hoach-vung-2026: 3.
Số lần PID manual không ánh xạ được manifest: 0.

Nhãn dùng nguyên trạng: học viên–judge đồng thuận 48/222; bảng nhầm lẫn (học viên Đ/S × judge Đ/S) = [[48, 0], [174, 0]], κ = 0. Judge đã chọn toàn bộ 222 câu là Đ trước khi học viên duyệt; không diễn giải κ này cho tập ứng viên ban đầu.
Học viên xác nhận 272/272 dùng sau sửa; 174 graph và 5 manual được đánh dấu `student_fixed`. Các nhóm lý do có thể chồng lấn: Bổ sung/làm rõ ngữ cảnh: 172; Đáp án hoặc bằng chứng: 13; Có câu hỏi thay thế nguyên văn: 11.
Hai mẫu 27 câu không trùng, seed 20261203: học viên gán lại ngày 04/12/2026 (theo thời điểm lưu tệp), khoảng một ngày sau lần duyệt đầu, không phải sau hai tuần; người gán nhãn độc lập thứ hai kiểm. Nguồn: `data/viadmin_mhqa.jsonl`, `data/qgen/disagreements.md`, `data/qgen/repeat_student_20261217.csv`, `data/qgen/review_annotator2.csv`.

## Kiểm tra người gán nhãn độc lập thứ hai

Số câu S: **2/27**; tỉ lệ lỗi **7.41%**, vượt ngưỡng 5%.
Không tính Cohen κ cho mẫu này: nhãn đã chốt của học viên đều là Đ nên κ suy biến, không phản ánh hữu ích mức đồng thuận.

| ID | Câu hỏi | Ghi chú người gán nhãn thứ hai |
|---|---|---|
| r0126 | Điều 19 quy định những hình thức chấm thi nào (của Quy định thi đánh giá năng lực ngoại ngữ đầu vào cao học tại Đại học Huế)? | Thiếu Khoản 2 Điều 19 (chấm bài thi trên giấy), đoạn căn cứ chỉ trích Khoản 3 và Khoản 4 nên đáp án thiếu hình thức chấm thi. |
| b0043 | Quy trình phát triển tài sản trí tuệ gồm những nội dung nào được nêu tại Điều 14 (tại ĐHQGHN)? | Thiếu Khoản 2 và Khoản 3 Điều 14 (đoạn căn cứ chỉ có Khoản 1 và Khoản 4) nên đáp án chưa đủ toàn bộ quy trình tại Điều 14. |

## Học viên gán nhãn lại

So với nhãn ban đầu trước sửa trong `review_graph_222.xlsx` / `manual_50_review.csv`; đây không phải so sánh với nhãn đã chốt sau sửa.

| Nhãn ban đầu | Gán lại Đ | Gán lại S |
|---|---:|---:|
| Đ | 9 | 0 |
| S | 18 | 0 |

Đồng thuận: **33.33%** (9/27).
Cohen κ: **0.0000**.

Lần đầu chấm câu hỏi gốc, lần gán lại chấm câu hỏi đã sửa; hai lần không hoàn toàn cùng đối tượng. Do đó đồng thuận và κ không đo độ ổn định thuần túy khi chấm lại cùng một câu hỏi.
