#! MỞ ĐẦU

### 1. Lý do chọn đề tài

Chương trình Chuyển đổi số quốc gia [@qd749] và Chiến lược quốc gia về nghiên cứu, phát triển và ứng dụng trí tuệ nhân tạo đến năm 2030 [@qd127] đặt mục tiêu đưa trí tuệ nhân tạo vào hoạt động của cơ quan, tổ chức. Tại các cơ sở giáo dục đại học, khối lượng văn bản hành chính như quyết định, quy chế, quy định, thông báo tăng lên hằng năm và được công bố trên trang thông tin điện tử. Tuy nhiên, việc tra cứu vẫn chủ yếu thủ công: người dùng tìm theo từ khóa, mở từng văn bản và tự đối chiếu.

Tra cứu văn bản hành chính khó vì nhiều câu hỏi cần thông tin từ nhiều văn bản. Một quy chế đào tạo có thể bị một quyết định sau sửa đổi vài khoản, rồi bị một quy chế mới thay thế. Để trả lời đúng câu hỏi "thời gian đào tạo tối đa hiện nay là bao lâu", hệ thống phải tìm quy chế gốc, tìm văn bản sửa đổi và xác định khoản nào đang có hiệu lực. Công cụ tìm kiếm theo từ khóa chỉ trả về danh sách văn bản. Chatbot dùng mô hình ngôn ngữ lớn (LLM) trả lời trôi chảy nhưng có thể sai, không chỉ ra căn cứ và không biết văn bản nào đã hết hiệu lực. Kỹ thuật sinh văn bản tăng cường truy xuất (RAG) [@lewis2020] cho phép LLM trả lời dựa trên đoạn văn bản tìm được và trích dẫn nguồn, nhưng bộ truy xuất thông thường đánh giá từng đoạn độc lập nên dễ bỏ sót văn bản trung gian. Các phương pháp truy xuất lặp như IRCoT [@trivedi2023] giải quyết được câu hỏi đa bước nhưng phải gọi LLM nhiều lần cho một câu hỏi.

HippoRAG [@gutierrez2024] và HippoRAG 2 [@gutierrez2025] truy xuất đa bước chỉ trong một lần bằng thuật toán Personalized PageRank trên đồ thị tri thức trích xuất từ kho văn bản, cho kết quả tốt trên các bộ dữ liệu tiếng Anh với chi phí thấp. Hai phương pháp này chưa được thử với tiếng Việt và chưa khai thác các đặc điểm riêng của văn bản hành chính như cấu trúc điều, khoản, quan hệ sửa đổi, thay thế và tình trạng hiệu lực. Ở trong nước, chưa có bộ dữ liệu hỏi đáp đa bước nào cho văn bản hành chính tiếng Việt có xét hiệu lực. Vì vậy, học viên chọn đề tài "Nghiên cứu phương pháp truy xuất đa bước trên đồ thị tri thức văn bản hành chính tiếng Việt dựa trên HippoRAG".

### 2. Lịch sử nghiên cứu

RAG được Lewis và cộng sự đề xuất năm 2020 [@lewis2020] và nhanh chóng trở thành kiến trúc phổ biến cho hệ thống hỏi đáp dùng LLM [@gao2023]. Với câu hỏi đa bước, hai hướng chính là truy xuất lặp (IRCoT, Self-RAG) và RAG dựa trên đồ thị (GraphRAG, LightRAG, HippoRAG). HippoRAG ra đời năm 2024, HippoRAG 2 năm 2025. Ở trong nước, truy xuất và hỏi đáp văn bản pháp luật tiếng Việt được quan tâm qua cuộc thi ALQAC [@nguyen2021alqac]; đồ thị tri thức cho miền pháp lý được Vuong và cộng sự nghiên cứu [@vuong2023]; dữ liệu hỏi đáp đa bước tiếng Việt có VIMQA [@le2022] trên Wikipedia và ViHERMES [@nguyen2026] trên văn bản quy định y tế. Tổng quan chi tiết và khoảng trống nghiên cứu được trình bày ở Chương 1.

### 3. Mục đích, đối tượng và phạm vi nghiên cứu

Mục đích của đề án là điều chỉnh và cải tiến HippoRAG để truy xuất đa bước trên kho văn bản hành chính tiếng Việt, và ứng dụng vào một hệ thống hỏi đáp thử nghiệm có trích dẫn nguồn. Các mục tiêu cụ thể gồm:

- MT1: Đề xuất phương pháp ViHippoRAG với phân đoạn theo điều, khoản; trích xuất bộ ba hai tầng; chuẩn hóa thực thể tiếng Việt; đồ thị có nút văn bản và cạnh có trọng số theo loại quan hệ; lọc hiệu lực khi truy xuất.
- MT2: Xây dựng bộ dữ liệu ViAdmin-MHQA gồm câu hỏi đơn bước, đa bước, so sánh, hiệu lực, tổng hợp và không có đáp án, có nhãn đáp án và đoạn bằng chứng, được kiểm định chất lượng.
- MT3: Xây dựng bản thử nghiệm hệ thống hỏi đáp ViHippo có trích dẫn đến điều, khoản và từ chối khi thiếu căn cứ.
- MT4: So sánh ViHippoRAG với 05 phương pháp đối chứng và đánh giá đóng góp của 04 thành phần chính bằng thí nghiệm loại bỏ thành phần.

Đối tượng nghiên cứu là các phương pháp truy xuất đa bước trên đồ thị tri thức, tập trung vào HippoRAG và HippoRAG 2, áp dụng cho văn bản hành chính tiếng Việt theo Nghị định số 30/2020/NĐ-CP [@nd30] và các quan hệ căn cứ, ban hành kèm theo, sửa đổi, bổ sung, thay thế, bãi bỏ, dẫn chiếu giữa các văn bản.

Phạm vi nghiên cứu: kho 250 văn bản hành chính công khai, có lớp chữ (không xử lý ảnh quét), thu thập từ trang thông tin điện tử của một số cơ sở giáo dục đại học và Cổng Thông tin điện tử Chính phủ; văn bản quy phạm pháp luật được viện dẫn chỉ biểu diễn bằng số ký hiệu và trích yếu. Câu hỏi đánh giá cần tối đa ba bước suy luận. Hệ thống ViHippo là bản thử nghiệm một người dùng, không gồm phân quyền và quản trị.

### 4. Tóm tắt luận điểm cơ bản và đóng góp mới

Luận điểm cơ bản của đề án là: các quan hệ giữa văn bản hành chính được ghi tường minh theo thể thức, nên có thể rút bằng quy tắc và đưa vào đồ thị của HippoRAG thành một lớp nút văn bản với cạnh có trọng số theo loại quan hệ; kết hợp với thông tin hiệu lực theo thời gian, lớp này giúp Personalized PageRank tìm được văn bản trung gian và ưu tiên quy định hiện hành mà không cần thêm lần gọi LLM nào khi truy vấn. Kết quả thực nghiệm ủng hộ một phần luận điểm này: lan truyền trên đồ thị giúp tìm đoạn sửa đổi, nhưng tác dụng trên toàn bộ dữ liệu bị giới hạn bởi độ bao phủ của tầng quy tắc (mục 3.6.2).

Đóng góp của đề án gồm:

- Phương pháp ViHippoRAG cho văn bản hành chính tiếng Việt, cài đặt trên mã nguồn HippoRAG 2 (Chương 2).
- Bộ dữ liệu ViAdmin-MHQA gồm 272 câu hỏi trên kho 250 văn bản, kèm đồ thị tham chiếu 415 quan hệ đã kiểm tra, quy trình sinh câu hỏi bán tự động và kết quả kiểm định (mục 3.1).
- Kết quả so sánh ViHippoRAG với BM25, truy xuất vector, truy xuất lai, HippoRAG, HippoRAG 2 và cấu hình lai có lọc hiệu lực, cùng bốn thí nghiệm loại bỏ thành phần theo đề cương và một thí nghiệm bổ sung, có kiểm định ý nghĩa thống kê (mục 3.4, 3.5).
- Bản thử nghiệm hệ thống hỏi đáp ViHippo có trích dẫn, từ chối và giải thích quá trình truy xuất (mục 3.2).

### 5. Phương pháp nghiên cứu

Đề án sử dụng các phương pháp: nghiên cứu tài liệu để tổng hợp cơ sở lý thuyết và xác định khoảng trống; mô hình hóa để biểu diễn kho văn bản bằng đồ thị không đồng nhất và quá trình truy xuất bằng PageRank có trọng số; thực nghiệm để cài đặt phương pháp đề xuất và các phương pháp đối chứng trên cùng dữ liệu, cùng phân đoạn, cùng mô hình; đánh giá định lượng bằng các độ đo truy xuất (Recall@5, nDCG@10, MRR) và hỏi đáp (EM, F1, tỉ lệ từ chối đúng, độ chính xác trích dẫn), kiểm định bootstrap ghép cặp; và kiểm định bộ dữ liệu bằng gán nhãn lặp lại của học viên cùng một người gán nhãn độc lập thứ hai. Tham số chỉ được chọn trên tập phát triển, kết quả báo cáo trên tập kiểm thử.

### 6. Bố cục của đề án

Ngoài phần Mở đầu, Kết luận và khuyến nghị, Tài liệu tham khảo và Phụ lục, đề án gồm ba chương. Chương 1 trình bày tổng quan về văn bản hành chính, RAG, truy xuất đa bước, đồ thị tri thức và HippoRAG, từ đó xác định khoảng trống nghiên cứu. Chương 2 trình bày phương pháp ViHippoRAG. Chương 3 trình bày việc xây dựng bộ dữ liệu ViAdmin-MHQA, hệ thống thử nghiệm ViHippo, thiết lập và kết quả thực nghiệm, phân tích đóng góp của từng thành phần và phân tích lỗi.
