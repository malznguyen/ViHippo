# 16 – Ghi kết quả kiểm định và sửa 2 câu bị người gán nhãn thứ hai đánh S

Giữ nguyên ràng buộc tài liệu 10–15. Trần chi phí tài liệu này: 0,10 USD.

1. Commit nguyên trạng `data/qgen/review_annotator2.csv` và `data/qgen/repeat_student_20261217.csv` (đã điền). Chạy `scripts/qgen/report_reviewed.py`, ghi vào SO_LIEU mục 3.1.3:
   - Người gán nhãn thứ hai: số S/27, tỉ lệ lỗi so với ngưỡng 5%, bảng 2 câu S kèm ghi chú.
   - Gán nhãn lại của học viên: tỉ lệ đồng ý, κ so với nhãn lần đầu. **Ghi đúng ngày thực hiện là 04/12/2026 (theo thời điểm lưu tệp), tức khoảng 1 ngày sau lần duyệt đầu, không phải sau 2 tuần như đề cương.** Nêu rõ: lần đầu chấm câu hỏi gốc, lần gán lại chấm câu hỏi đã sửa, nên hai lần không hoàn toàn cùng đối tượng; giải thích con số đồng ý/κ theo đúng điều này.
2. Sửa 2 câu theo ghi chú (đọc nguyên văn đoạn trong `data/corpus_flat`, chỉ sửa khi văn bản xác nhận):
   - `r0126` (dev, aggregate): thêm PID Điều 19 Khoản 2 vào `gold_pids` và thêm đáp án hình thức chấm thi tương ứng (trích nguyên văn) vào `answers`.
   - `b0043` (test, aggregate): thêm PID Điều 14 Khoản 2, Khoản 3 vào `gold_pids` và bổ sung đáp án nguyên văn tương ứng vào `answers` nếu câu hỏi yêu cầu toàn bộ quy trình.
   - Đánh dấu `fixed_by: "annotator2_review"`, giữ bản cũ trong trường `*_original`. Không đổi split, không sửa câu nào khác.
3. Cập nhật kết quả:
   - Truy xuất test: tính lại toàn bộ bảng chính, phân nhóm, bootstrap và ablation từ thứ hạng đã lưu (chỉ đổi gold của b0043; không chạy lại truy xuất). Nếu thứ hạng đã lưu chỉ có top-20 thì vẫn đủ cho Recall@5/nDCG@10/MRR.
   - Hỏi đáp: tính lại điểm b0043 từ câu trả lời đã lưu với đáp án mới (không gọi LLM).
   - Dev (r0126) không ảnh hưởng cấu hình đã khóa; chỉ ghi chú, KHÔNG chạy lại lưới dev và KHÔNG đổi cấu hình.
   - Ghi bảng số cũ → số mới (gạch số cũ) cho mọi chỉ số đổi trong SO_LIEU; nếu chỉ số đổi ở chữ số thứ ba thì ghi rõ.
4. Test offline, Ruff, commit theo đường dẫn. Báo cáo: kết quả report_reviewed, nội dung 2 câu sau sửa, các chỉ số thay đổi (cũ → mới), tổng USD.
