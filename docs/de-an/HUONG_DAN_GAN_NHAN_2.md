# Hướng dẫn cho người gán nhãn thứ hai (27 câu, khoảng 30 phút)

Cảm ơn bạn đã giúp kiểm tra bộ câu hỏi ViAdmin-MHQA. Bạn không cần biết gì về hệ thống, chỉ cần đọc câu hỏi và đoạn văn bản đi kèm.

Mở file `review_annotator2.csv` bằng Excel. Mỗi dòng là một câu hỏi gồm: `question` (câu hỏi), `answers` (đáp án được gán; rỗng nghĩa là câu hỏi KHÔNG có đáp án trong kho, hệ thống đúng là phải từ chối), `gold_evidence` (đoạn văn bản làm căn cứ).

Với mỗi dòng, điền cột **`valid`**:
- `Đ` nếu ĐỦ cả 4 điều: (1) câu hỏi rõ nghĩa, đọc riêng vẫn biết đang hỏi về văn bản/cơ quan nào; (2) đáp án đúng theo đoạn căn cứ; (3) đoạn căn cứ đủ để trả lời (với câu nhiều bước thì đủ tất cả các đoạn); (4) với câu không có đáp án: đoạn liên quan thật sự không chứa thông tin được hỏi.
- `S` nếu vi phạm bất kỳ điều nào, và ghi lý do ngắn vào **`note`** (ví dụ: "thiếu tên trường", "đáp án sai: phải là 6 tháng", "thiếu đoạn thứ hai").

Không sửa các cột khác, không tra cứu thêm ngoài đoạn được cho, không trao đổi với người đã làm bộ dữ liệu trong lúc chấm. Lưu lại dạng CSV UTF-8.
