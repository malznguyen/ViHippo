# Kiểm tra nhãn độc lập

Theo quyết định của học viên, bước kiểm tra mẫu của người hướng dẫn được thay bằng
người gán nhãn độc lập thứ hai. Mẫu `review_annotator2.csv` gồm cùng 27 câu và cùng
thứ tự như `review_supervisor.csv`; chỉ điền `valid` và `note` theo
`HUONG_DAN_GAN_NHAN_2.md`. Tệp người hướng dẫn được giữ nguyên.

Học viên gán nhãn lại mẫu riêng trong `repeat_student_20261217.csv` sớm nhất ngày
17/12/2026. Chỉ chạy `python -m scripts.qgen.report_reviewed` khi cả hai tệp đã được
điền đủ 27 nhãn. Báo cáo không ghi đè hai mẫu hoặc sửa nhãn đã chốt. Nhãn gốc để tính
đồng thuận và Cohen κ là nhãn ban đầu trong `review_graph_222.xlsx` và
`manual_50_review.csv`, trước khi các câu được sửa và chốt; nhãn `S` ban đầu không
đồng nghĩa câu đã sửa bị loại khỏi bộ cuối.
