# 15 – Thay kiểm tra của người hướng dẫn bằng người gán nhãn độc lập thứ hai

Giữ nguyên ràng buộc của tài liệu 10–14. Không gọi LLM/embedding. Không sửa nhãn đã chốt.

1. Tạo `data/qgen/review_annotator2.csv` từ `review_supervisor.csv` (cùng 27 câu, cùng thứ tự, cột `valid`/`note` để trống). Giữ `review_supervisor.csv` nguyên trạng, ghi chú trong `data/qgen/README` rằng bước người hướng dẫn được thay bằng người gán nhãn thứ hai theo quyết định của học viên.
2. Thêm `data/qgen/HUONG_DAN_GAN_NHAN_2.md` (đã có sẵn trong `docs/de-an/` — chép sang).
3. Sửa `scripts/qgen/report_reviewed.py` để đọc `review_annotator2.csv` thay cho file người hướng dẫn và báo cáo: số câu `S`/27, tỉ lệ lỗi so với ngưỡng 5%, bảng các câu `S` kèm ghi chú. KHÔNG tính κ cho phần này (nhãn chốt của học viên đều là Đ nên κ suy biến); ghi rõ lý do. Phần gán nhãn lại của học viên (tỉ lệ đồng ý, κ so với nhãn lần đầu trong `review_graph_222.xlsx`/duyệt manual) giữ như cũ.
4. Chạy test offline, Ruff; commit theo đường dẫn. Chỉ chạy báo cáo khi hai file đã được điền.
