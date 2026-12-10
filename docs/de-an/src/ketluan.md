#! KẾT LUẬN VÀ KHUYẾN NGHỊ

### 1. Kết luận

Đề án đã nghiên cứu phương pháp truy xuất đa bước trên đồ thị tri thức cho văn bản hành chính tiếng Việt dựa trên HippoRAG và đạt được các kết quả sau, đối chiếu với bốn mục tiêu đặt ra.

Về mục tiêu MT1, đề án đã đề xuất và cài đặt phương pháp ViHippoRAG trên mã nguồn HippoRAG 2, gồm bốn thành phần chính: phân đoạn theo điều, khoản; trích xuất bộ ba hai tầng với tầng quy tắc cho bảy loại quan hệ giữa văn bản và tầng LLM theo lược đồ 17 nhãn; đồ thị không đồng nhất có nút văn bản và cạnh có trọng số theo loại quan hệ; lọc hiệu lực theo mốc thời gian nêu trong câu hỏi. Các bước bổ sung đều dựa trên quy tắc nên chi phí truy vấn không tăng so với HippoRAG 2.

Về mục tiêu MT2, đề án đã xây dựng kho 250 văn bản hành chính có lớp chữ (7.244 đoạn) theo 12 nhóm văn bản có quan hệ, một đồ thị tham chiếu 415 quan hệ đã kiểm tra, và bộ dữ liệu ViAdmin-MHQA gồm 272 câu hỏi (60 câu phát triển, 212 câu kiểm thử) thuộc tám loại, có nhãn đáp án và đoạn bằng chứng. Quá trình kiểm định cho thấy 174/222 câu sinh tự động cần sửa, chủ yếu do thiếu ngữ cảnh, và người chấm LLM không phát hiện được loại lỗi này (κ = 0).


Về mục tiêu MT3, đề án đã xây dựng bản thử nghiệm ViHippo trả lời có trích dẫn tới điều, khoản, hiển thị trạng thái hiệu lực, từ chối khi thiếu căn cứ và giải thích các bước truy xuất.

Về mục tiêu MT4, trên 186 câu kiểm thử có bằng chứng, ViHippoRAG đạt Recall@5 0,703 và nDCG@10 0,635. So với HippoRAG 2, ViHippoRAG tốt hơn có ý nghĩa thống kê (Recall@5 +0,046, KTC 95% [0,003; 0,091]; nDCG@10 +0,077, KTC 95% [0,040; 0,114]). So với truy xuất lai BM25 kết hợp vector, ViHippoRAG có Recall@5 tương đương nhưng nDCG@10 thấp hơn 0,060 (KTC 95% [−0,100; −0,021]); như vậy giả thuyết rằng ViHippoRAG vượt đối chứng mạnh nhất không được xác nhận. Thí nghiệm loại bỏ thành phần cho thấy phân đoạn theo điều, khoản đóng góp lớn nhất về mặt đơn vị đoạn văn (Recall@5 giảm 0,109 khi bỏ), các thành phần dựa trên quan hệ giữa văn bản và lọc hiệu lực đóng góp nhỏ; khi không hợp nhất với vector, lan truyền trên đồ thị đạt Recall@5 0,963 ở nhóm câu hỏi về quy định đã sửa đổi. Ở pha hỏi đáp trên tập kiểm thử, ViHippoRAG đạt EM 0,156 và F1 0,430, cao hơn truy xuất lai (0,124 và 0,404) nhưng chưa có ý nghĩa thống kê, và từ chối đúng 25/26 câu không có đáp án so với 22/26. Chi phí lập chỉ mục của ViHippoRAG là khoảng 14,7 triệu token LLM và 11 giờ, trong khi chi phí truy vấn bằng HippoRAG 2 (một lần gọi LLM).

### 2. Hạn chế của đề án

So với đề cương đã duyệt, đề án có các thay đổi và hạn chế sau:

- Kho có 250 văn bản thay vì khoảng 300 văn bản, chủ yếu từ trang thông tin của các trường đại học thay vì Cổng Thông tin điện tử Chính phủ, do phần lớn văn bản trên cổng là ảnh quét. Kho lệch về nguồn (Trường Đại học Văn Hiến chiếm 50%) và không có kế hoạch, công văn.
- Bộ dữ liệu có 272 câu (tập kiểm thử 212 câu) thay vì khoảng 300 câu (240 câu), do chỉ 222 câu sinh từ đồ thị đạt chất lượng; loại câu ba bước và câu lịch sử rất ít.
- 50 câu không sinh từ đồ thị được LLM soạn trực tiếp từ văn bản và học viên duyệt, thay vì học viên tự đặt.
- Bước kiểm tra mẫu bộ dữ liệu được thực hiện bởi một người gán nhãn độc lập thứ hai thay cho người hướng dẫn; tỉ lệ lỗi trên mẫu này (7,4%) vượt ngưỡng 5%. Bước gán nhãn lại của học viên được thực hiện trên câu hỏi đã sửa nên chỉ đóng vai trò kiểm tra bổ sung, không đo được độ ổn định thuần túy của nhãn.
- Do giới hạn chi phí, các bước lập chỉ mục, sinh câu hỏi, lọc bộ ba và sinh câu trả lời vẫn dùng chung một LLM (gpt-5.6-luna), chỉ riêng bước chấm câu hỏi sử dụng mô hình độc lập (Claude Sonnet 5.5); độ trung thực của câu trả lời không được chấm, và thực nghiệm hỏi đáp chỉ chạy cho hai phương pháp trên tập kiểm thử.
- Mô hình embedding là text-embedding-3-large qua Azure thay vì BGE-M3 chạy cục bộ.
- Thí nghiệm phân đoạn cố định dùng lại bộ ba của khoản, không trích xuất lại trên khối cố định.
- Tầng quy tắc bỏ sót nhiều quan hệ sửa đổi và bãi bỏ có cách viết đa dạng.
- Đề án không xử lý văn bản ảnh quét và bảng biểu phức tạp; văn bản hành chính bị thay thế chỉ có bản ảnh quét được biểu diễn là nút ngoài kho.

### 3. Khuyến nghị và hướng phát triển

Với đơn vị muốn triển khai tra cứu văn bản hành chính trong ngắn hạn, kết quả của đề án cho thấy truy xuất lai BM25 kết hợp vector trên đoạn được phân theo điều, khoản là lựa chọn có hiệu quả cao và chi phí thấp; phương pháp dựa trên đồ thị như ViHippoRAG phù hợp khi kho có nhiều chuỗi sửa đổi được ghi nhận đầy đủ và cần trả lời câu hỏi về quy định hiện hành. Các đơn vị ban hành văn bản nên ghi quan hệ sửa đổi, thay thế, bãi bỏ theo mẫu thống nhất (nêu rõ số ký hiệu văn bản gốc và vị trí điều, khoản) và công bố văn bản dạng có lớp chữ, vì đây là điều kiện để các hệ thống tra cứu tự động xác định đúng hiệu lực.

Từ kết quả của đề án, học viên đề xuất các hướng phát triển:

- Bổ sung nhận dạng ký tự quang học để mở rộng kho sang văn bản ảnh quét, vốn chiếm phần lớn văn bản công khai của cơ quan nhà nước.
- Dùng LLM theo lược đồ để bổ sung quan hệ sửa đổi, bãi bỏ mà tầng quy tắc bỏ sót, có kiểm tra chéo với quy tắc.
- Chọn trọng số hợp nhất theo loại câu hỏi và xác định mốc thời gian bằng mô hình hiểu ngữ cảnh thay cho quy tắc, xuất phát từ kết quả thí nghiệm bỏ hợp nhất RRF và phân tích lỗi.
- Cập nhật đồ thị dần dần khi có văn bản mới mà không phải lập chỉ mục lại toàn bộ.
- Tinh chỉnh một mô hình ngôn ngữ mã nguồn mở cỡ nhỏ cho OpenIE tiếng Việt để giảm chi phí và chạy được trên máy chủ nội bộ.
- So sánh thêm với IRCoT, GraphRAG, LightRAG; tách riêng mô hình cho từng pha lập chỉ mục, sinh và trả lời, đồng thời bổ sung chấm độ trung thực bằng LLM độc lập; mở rộng bộ dữ liệu với người gán nhãn thứ hai.
- Hoàn thiện ViHippo với phân quyền, quản trị và dịch vụ API để thử nghiệm tại một đơn vị cụ thể.
