#! KẾT LUẬN VÀ KHUYẾN NGHỊ

### 1. Kết luận

Đề án đã nghiên cứu phương pháp truy xuất đa bước trên đồ thị tri thức cho văn bản hành chính tiếng Việt dựa trên HippoRAG và đạt được các kết quả sau, đối chiếu với bốn mục tiêu đặt ra.

Về mục tiêu MT1, đề án đã đề xuất và cài đặt phương pháp ViHippoRAG trên mã nguồn HippoRAG 2, gồm bốn thành phần chính: phân đoạn theo điều, khoản; trích xuất bộ ba hai tầng với tầng quy tắc cho bảy loại quan hệ giữa văn bản và tầng LLM theo lược đồ 17 nhãn; đồ thị không đồng nhất có nút văn bản và cạnh có trọng số theo loại quan hệ; lọc hiệu lực theo mốc thời gian nêu trong câu hỏi. Các bước bổ sung đều dựa trên quy tắc nên chi phí truy vấn không tăng so với HippoRAG 2.

Về mục tiêu MT2, đề án đã xây dựng kho 250 văn bản hành chính có lớp chữ (7.244 đoạn) theo 12 nhóm văn bản có quan hệ, một đồ thị tham chiếu 415 quan hệ đã kiểm tra, và bộ dữ liệu ViAdmin-MHQA gồm 272 câu hỏi (60 câu phát triển, 212 câu kiểm thử) thuộc tám loại, có nhãn đáp án và đoạn bằng chứng. Quá trình kiểm định cho thấy 174/222 câu sinh tự động cần sửa, chủ yếu do thiếu ngữ cảnh, và người chấm LLM không phát hiện được loại lỗi này (κ = 0).

[[CHỜ SỐ: kết quả gán nhãn lại và kiểm tra của người hướng dẫn.]]

Về mục tiêu MT3, đề án đã xây dựng bản thử nghiệm ViHippo trả lời có trích dẫn tới điều, khoản, hiển thị trạng thái hiệu lực, từ chối khi thiếu căn cứ và giải thích các bước truy xuất.

Về mục tiêu MT4, trên 186 câu kiểm thử có bằng chứng, ViHippoRAG đạt Recall@5 0,704 và nDCG@10 0,635. So với HippoRAG 2, ViHippoRAG tốt hơn có ý nghĩa thống kê (Recall@5 +0,046, KTC 95% [0,003; 0,091]; nDCG@10 +0,076, KTC 95% [0,040; 0,114]). So với truy xuất lai BM25 kết hợp vector, ViHippoRAG có Recall@5 tương đương nhưng nDCG@10 thấp hơn 0,060 (KTC 95% [−0,099; −0,021]); như vậy giả thuyết rằng ViHippoRAG vượt đối chứng mạnh nhất không được xác nhận. Thí nghiệm loại bỏ thành phần cho thấy phân đoạn theo điều, khoản đóng góp lớn nhất (Recall@5 giảm 0,110 khi bỏ), các thành phần dựa trên quan hệ giữa văn bản và lọc hiệu lực đóng góp nhỏ; khi không hợp nhất với vector, lan truyền trên đồ thị đạt Recall@5 0,963 ở nhóm câu hỏi về quy định đã sửa đổi. [[CHỜ SỐ: EM/F1/từ chối của lai và ViHippoRAG; chi phí lập chỉ mục v2.]]

### 2. Hạn chế của đề án

So với đề cương đã duyệt, đề án có các thay đổi và hạn chế sau:

- Kho có 250 văn bản thay vì khoảng 300 văn bản, chủ yếu từ trang thông tin của các trường đại học thay vì Cổng Thông tin điện tử Chính phủ, do phần lớn văn bản trên cổng là ảnh quét. Kho lệch về nguồn (Trường Đại học Văn Hiến chiếm 50%) và không có kế hoạch, công văn.
- Bộ dữ liệu có 272 câu (tập kiểm thử 212 câu) thay vì khoảng 300 câu (240 câu), do chỉ 222 câu sinh từ đồ thị đạt chất lượng; loại câu ba bước và câu lịch sử rất ít.
- 50 câu không sinh từ đồ thị được LLM soạn trực tiếp từ văn bản và học viên duyệt, thay vì học viên tự đặt.
- Do giới hạn chi phí, cùng một LLM được dùng cho lập chỉ mục, sinh câu hỏi và chấm câu hỏi, thay vì dùng một LLM độc lập để chấm như đề cương; độ trung thực của câu trả lời không được chấm, và thực nghiệm hỏi đáp chỉ chạy cho hai phương pháp trên tập kiểm thử.
- Mô hình embedding là text-embedding-3-large qua Azure thay vì BGE-M3 chạy cục bộ.
- Thí nghiệm phân đoạn cố định dùng lại bộ ba của khoản, không trích xuất lại trên khối cố định.
- Tầng quy tắc bỏ sót nhiều quan hệ sửa đổi và bãi bỏ có cách viết đa dạng.
- Đề án không xử lý văn bản ảnh quét và bảng biểu phức tạp; văn bản hành chính bị thay thế chỉ có bản ảnh quét được biểu diễn là nút ngoài kho.

### 3. Khuyến nghị và hướng phát triển

[[CHỜ SỐ: điều chỉnh khuyến nghị theo kết quả – ví dụ nếu bộ lọc hiệu lực đóng góp nhiều thì khuyến nghị đơn vị chuẩn hóa cách ghi quan hệ sửa đổi.]]

Từ kết quả của đề án, học viên đề xuất các hướng phát triển:

- Bổ sung nhận dạng ký tự quang học để mở rộng kho sang văn bản ảnh quét, vốn chiếm phần lớn văn bản công khai của cơ quan nhà nước.
- Dùng LLM theo lược đồ để bổ sung quan hệ sửa đổi, bãi bỏ mà tầng quy tắc bỏ sót, có kiểm tra chéo với quy tắc.
- Cập nhật đồ thị dần dần khi có văn bản mới mà không phải lập chỉ mục lại toàn bộ.
- Tinh chỉnh một mô hình ngôn ngữ mã nguồn mở cỡ nhỏ cho OpenIE tiếng Việt để giảm chi phí và chạy được trên máy chủ nội bộ.
- So sánh thêm với IRCoT, GraphRAG, LightRAG; dùng một LLM độc lập cho vai trò chấm; mở rộng bộ dữ liệu với người gán nhãn thứ hai.
- Hoàn thiện ViHippo với phân quyền, quản trị và dịch vụ API để thử nghiệm tại một đơn vị cụ thể.
