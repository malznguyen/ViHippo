# Xuất bộ câu hỏi sau khi duyệt

Điền `student_valid` bằng `Đ` hoặc `S` cho từng dòng trong bảng review graph. Với câu cần sửa,
đánh dấu `Đ` sau khi duyệt và ghi `student_fix` là một đối tượng JSON, chẳng hạn
`{"question":"Câu đã sửa?","answers":["đáp án"],"gold_pids":["PID"]}`. Trường sửa cho phép:
`question`, `answers`, `gold_pids`, `qtype`, `hops`, `answer_all`, `computed`, `as_of`.
Câu đánh dấu `S` được loại; sửa tự do bằng văn xuôi không được tự động diễn giải.

Duyệt 50 câu manual và đặt `student_reviewed: true` trong file manual đã duyệt. Đọc trực tiếp
`.xlsx` cần cài phần phụ thuộc `qgen` (`pip install -e ".[qgen]"`); cũng có thể truyền CSV đã duyệt
bằng `--review`. Khi đủ đúng 222 graph và 50 manual, chạy:

```powershell
python -m scripts.qgen.export --review data/qgen/review_graph_222.xlsx --manual data/qgen/manual_50.jsonl
```

Script kiểm tra nhãn, PID và phân tầng `qtype × source`, rồi xuất 60 dev / 212 test với seed 20261203.
Nếu có câu bị loại làm thay đổi tổng, script dừng và yêu cầu điều chỉnh phương án chia trước khi xuất.
