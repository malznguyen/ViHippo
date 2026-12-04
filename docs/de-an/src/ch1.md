# CHƯƠNG 1 - TỔNG QUAN VỀ TRUY XUẤT ĐA BƯỚC VÀ ĐỒ THỊ TRI THỨC

Chương này trình bày các kiến thức nền cần cho phương pháp đề xuất và các công trình liên quan. Mục 1.1 phân tích đặc điểm của văn bản hành chính Việt Nam từ góc độ truy xuất thông tin. Mục 1.2 tóm tắt kiến trúc sinh văn bản tăng cường truy xuất và các cách truy xuất. Mục 1.3 trình bày đồ thị tri thức và thuật toán Personalized PageRank. Mục 1.4 phân tích chi tiết HippoRAG và HippoRAG 2, hai phương pháp được dùng làm nền cho đề án. Mục 1.5 tổng hợp tình hình nghiên cứu trong nước và nêu khoảng trống nghiên cứu mà đề án hướng tới.

## 1.1. VĂN BẢN HÀNH CHÍNH VIỆT NAM

### 1.1.1. Khái niệm, phân loại và thể thức văn bản hành chính

Văn bản hành chính là văn bản do cơ quan, tổ chức ban hành để thực hiện công việc quản lý, điều hành hằng ngày. Khác với văn bản quy phạm pháp luật được ban hành theo trình tự của Luật Ban hành văn bản quy phạm pháp luật [@luat64], văn bản hành chính được điều chỉnh bởi Nghị định số 30/2020/NĐ-CP về công tác văn thư [@nd30]. Điều 7 của Nghị định liệt kê 29 loại văn bản hành chính, trong đó các loại thường gặp tại cơ sở giáo dục đại học là quyết định (cá biệt), quy chế, quy định, hướng dẫn, kế hoạch, thông báo và công văn. Đề án chỉ xét các loại văn bản này; văn bản quy phạm pháp luật được viện dẫn chỉ được ghi nhận số, ký hiệu và trích yếu, như đã thống nhất trong bản giải trình sau thẩm định đề cương.

Nghị định 30/2020/NĐ-CP quy định thể thức gồm chín thành phần chính, trình bày ở vị trí cố định trên trang. Bảng 1.1 liệt kê các thành phần có ý nghĩa với việc tra cứu.

TABLE: Bảng 1.1. Các thành phần thể thức có ý nghĩa với việc tra cứu
| Thành phần | Ví dụ | Thông tin rút ra được |
|---|---|---|
| Tên cơ quan ban hành | ĐẠI HỌC HUẾ | Cơ quan ban hành, phạm vi áp dụng |
| Số, ký hiệu | Số: 623/QĐ-ĐHH | Định danh duy nhất để viện dẫn |
| Địa danh, ngày tháng | Huế, ngày 12 tháng 4 năm 2023 | Ngày ban hành |
| Tên loại, trích yếu | QUYẾT ĐỊNH Về việc sửa đổi … | Loại văn bản, chủ đề |
| Căn cứ ban hành | Căn cứ Nghị định số … | Quan hệ căn cứ |
| Nội dung (chương, điều, khoản) | Điều 1. … 1. … | Đơn vị nội dung để trích dẫn |
| Điều khoản thi hành | Quyết định có hiệu lực kể từ ngày … | Ngày hiệu lực, thay thế, bãi bỏ |

Nguồn: học viên tổng hợp theo [@nd30].

Hai đặc điểm của thể thức có hệ quả trực tiếp tới việc truy xuất. Thứ nhất, nội dung được tổ chức theo cấp chương, điều, khoản, điểm, mỗi khoản thường diễn đạt một quy định trọn vẹn. Người dùng cũng tra cứu và viện dẫn theo đơn vị này ("theo khoản 2 Điều 5 Quy chế …"), nên khoản là đơn vị tự nhiên để phân đoạn và trích dẫn. Thứ hai, nhiều thông tin quan trọng nằm ở phần đầu và phần cuối văn bản (số ký hiệu, căn cứ, hiệu lực) chứ không nằm trong nội dung chính. Một khoản nếu tách khỏi văn bản sẽ mất các thông tin này; bộ truy xuất cần cách để giữ lại ngữ cảnh đó.

### 1.1.2. Cấu trúc nội dung và quan hệ giữa các văn bản hành chính

Văn bản hành chính hiếm khi đứng một mình. Một quy chế đào tạo được ban hành kèm theo một quyết định của hiệu trưởng; quyết định này căn cứ vào các văn bản cấp trên. Sau một thời gian, một quyết định khác sửa đổi một số khoản của quy chế, và cuối cùng một quy chế mới thay thế toàn bộ quy chế cũ. Học viên phân biệt các loại quan hệ sau, căn cứ vào cách ghi trong văn bản:

- Căn cứ: văn bản ghi rõ các văn bản làm cơ sở pháp lý để ban hành, ở phần mở đầu.
- Ban hành kèm theo: quyết định ban hành một quy chế, quy định, hướng dẫn; văn bản kèm theo không có số riêng.
- Sửa đổi, bổ sung: văn bản sau thay đổi hoặc thêm nội dung vào một số điều, khoản của văn bản trước; phần còn lại của văn bản trước vẫn có hiệu lực.
- Thay thế: văn bản sau thay thế toàn bộ văn bản trước; văn bản trước hết hiệu lực.
- Bãi bỏ: văn bản sau làm mất hiệu lực của toàn bộ hoặc một phần văn bản trước mà không thay bằng nội dung mới.
- Dẫn chiếu: trong nội dung, văn bản nhắc tới văn bản khác để giải thích hoặc yêu cầu thực hiện theo.

Các quan hệ sửa đổi, thay thế, bãi bỏ làm thay đổi tình trạng hiệu lực của từng khoản theo thời gian. Cùng một câu hỏi "thời gian đào tạo tối đa là bao lâu?" có thể có câu trả lời khác nhau tùy thời điểm hỏi. Câu trả lời đúng tại thời điểm hiện tại có thể nằm trong một quyết định sửa đổi có nội dung rất ngắn, chẳng hạn "Sửa đổi khoản 6 Điều 2 như sau: …", gần như không chứa từ nào của câu hỏi. Muốn tìm được đoạn này, hệ thống cần đi từ quy chế gốc qua quan hệ sửa đổi, tức là thực hiện một bước suy luận dựa trên quan hệ giữa văn bản. Đây là dạng câu hỏi đa bước đặc thù của miền văn bản hành chính và là động lực chính của đề án.

### 1.1.3. Nhu cầu tra cứu và các dạng câu hỏi

Người tra cứu văn bản hành chính tại cơ sở giáo dục đại học gồm cán bộ, giảng viên, người học và người dự tuyển. Câu hỏi của họ thường ngắn, dùng ngôn ngữ đời thường thay cho thuật ngữ của văn bản, và ít khi nêu số ký hiệu. Từ việc khảo sát nội dung các nhóm văn bản trong kho dữ liệu của đề án, học viên phân loại các dạng câu hỏi như sau:

- Câu hỏi đơn bước: thông tin cần tìm nằm trong một khoản, ví dụ "Thời gian đào tạo tối đa của chương trình thạc sĩ là bao lâu?".
- Câu hỏi đa bước: cần nối hai hoặc ba khoản qua một quan hệ, ví dụ một thông báo xử lý học vụ nhắc tới "buộc thôi học", còn điều kiện buộc thôi học nằm trong quy chế đào tạo mà thông báo viện dẫn.
- Câu hỏi về nội dung đã sửa đổi: câu trả lời đúng nằm trong văn bản sửa đổi, không nằm trong văn bản gốc.
- Câu hỏi tại một mốc thời gian và câu hỏi lịch sử: cần biết quy định nào có hiệu lực tại một thời điểm, hoặc nội dung trước khi bị sửa.
- Câu hỏi so sánh: so sánh cùng một nội dung ở hai văn bản, hai đợt hoặc hai đơn vị.
- Câu hỏi tổng hợp: liệt kê nhiều thông tin rải rác, ví dụ các văn bản bị một quy chế mới thay thế.
- Câu hỏi không có đáp án: chủ đề có trong kho nhưng thông tin được hỏi không có; hệ thống đúng là phải từ chối thay vì suy đoán.

Hai dạng đầu là nội dung chung của bài toán hỏi đáp đa bước. Ba dạng liên quan tới hiệu lực là đặc thù của văn bản hành chính: cùng một câu hỏi có thể có câu trả lời khác nhau tùy thời điểm, và câu trả lời sai về hiệu lực có thể dẫn tới áp dụng sai quy định. Dạng cuối cùng phản ánh yêu cầu an toàn: trong môi trường hành chính, một câu trả lời bịa đặt nguy hiểm hơn một lời từ chối. Bộ dữ liệu ViAdmin-MHQA (mục 3.1) được thiết kế để bao phủ cả tám dạng này.

## 1.2. SINH VĂN BẢN TĂNG CƯỜNG TRUY XUẤT

### 1.2.1. Kiến trúc hệ thống RAG

Sinh văn bản tăng cường truy xuất (Retrieval-Augmented Generation, RAG) do Lewis và cộng sự đề xuất [@lewis2020] kết hợp một bộ truy xuất với một mô hình sinh. Kiến trúc RAG phổ biến hiện nay gồm hai pha như Hình 1.1. Ở pha lập chỉ mục, văn bản được chia thành các đoạn; mỗi đoạn được biểu diễn bằng chỉ mục từ khóa, bằng vector, hoặc cả hai. Ở pha trả lời, câu hỏi được dùng để truy xuất k đoạn liên quan nhất; các đoạn này được ghép vào lời nhắc cùng câu hỏi để mô hình ngôn ngữ lớn sinh câu trả lời [@gao2023].

FIG: fig_1_1.png | Hình 1.1. Kiến trúc hệ thống RAG cơ bản

RAG giải quyết hai hạn chế của LLM dùng riêng: tri thức không cập nhật được sau khi huấn luyện, và câu trả lời không chỉ ra được nguồn. Với văn bản hành chính, khả năng trích dẫn nguồn là yêu cầu bắt buộc, vì người dùng cần kiểm tra căn cứ trước khi áp dụng. Chất lượng của hệ thống RAG phụ thuộc trước hết vào bộ truy xuất: nếu đoạn chứa câu trả lời không nằm trong k đoạn được đưa cho LLM, mô hình hoặc trả lời sai, hoặc phải từ chối. Vì vậy đề án tập trung vào khâu truy xuất, còn khâu sinh dùng chung một mô hình và một lời nhắc cho mọi phương pháp.

### 1.2.2. Truy xuất thưa, truy xuất dày và truy xuất lai

Truy xuất thưa biểu diễn văn bản bằng vector tần suất từ có số chiều bằng kích thước từ vựng. Hàm xếp hạng BM25 [@robertson2009] là đại diện tiêu biểu, tính điểm của đoạn theo tần suất từ của câu hỏi trong đoạn, có điều chỉnh theo độ dài đoạn và mức hiếm của từ trong kho (IDF). BM25 không cần huấn luyện, chạy nhanh và khớp chính xác các chuỗi như số ký hiệu văn bản, con số, thời hạn. Nhược điểm của BM25 là không hiểu từ đồng nghĩa hay cách diễn đạt khác.

Truy xuất dày biểu diễn câu hỏi và đoạn văn bằng vector ngữ nghĩa có số chiều cố định, sinh bởi mô hình mã hóa; mức độ liên quan là độ tương đồng cosin giữa hai vector. DPR [@karpukhin2020] huấn luyện hai bộ mã hóa riêng cho câu hỏi và đoạn văn trên dữ liệu hỏi đáp. Các mô hình embedding đa ngôn ngữ hiện nay như BGE-M3 [@chen2024] hay text-embedding-3-large [@openai2024] hỗ trợ tiếng Việt mà không cần tinh chỉnh. Truy xuất dày bắt được các cách diễn đạt khác nhau của cùng một ý, nhưng kém hơn BM25 khi câu hỏi chứa chuỗi chính xác như số ký hiệu.

Do hai cách bổ sung cho nhau, truy xuất lai kết hợp kết quả của cả hai. Reciprocal Rank Fusion (RRF) [@cormack2009] là phương pháp kết hợp đơn giản và hiệu quả: điểm của một đoạn là tổng nghịch đảo của hạng (cộng một hằng số k) trong từng danh sách. RRF chỉ dùng thứ hạng nên không phải chuẩn hóa thang điểm khác nhau của các bộ truy xuất. Truy xuất lai BM25 kết hợp vector bằng RRF là cấu hình đối chứng mạnh, thường được dùng trong hệ thống thực tế.

Điểm chung của ba cách trên là mỗi đoạn được đánh giá độc lập với các đoạn khác. Một đoạn chỉ được trả về nếu bản thân nó giống câu hỏi. Điều này đủ cho câu hỏi đơn bước, nhưng không đủ cho câu hỏi mà một phần bằng chứng không giống câu hỏi, như khoản sửa đổi nêu ở mục 1.1.2.

### 1.2.3. Truy xuất đa bước dạng lặp

Câu hỏi đa bước là câu hỏi cần kết hợp thông tin từ nhiều đoạn, thường theo chuỗi: thông tin tìm được ở bước trước là đầu vào để tìm bước sau. Các bộ dữ liệu tiếng Anh phổ biến gồm HotpotQA [@yang2018] với câu hỏi hai bước trên Wikipedia, 2WikiMultiHopQA [@ho2020] với câu hỏi sinh từ đồ thị tri thức Wikidata kèm đường suy luận, và MuSiQue [@trivedi2022] với câu hỏi hai đến bốn bước được ghép từ câu hỏi đơn bước, có kiểm soát để không thể trả lời bằng lối tắt.

Hướng tiếp cận phổ biến là truy xuất lặp. IRCoT [@trivedi2023] xen kẽ truy xuất với chuỗi suy luận: LLM sinh một câu suy luận, câu này được dùng làm truy vấn để tìm thêm đoạn văn, rồi LLM sinh câu suy luận tiếp theo dựa trên các đoạn mới. Self-RAG [@asai2024] huấn luyện mô hình tự quyết định khi nào cần truy xuất và tự đánh giá đoạn được truy xuất. Các phương pháp lặp cải thiện rõ kết quả trên câu hỏi đa bước, nhưng số lần gọi LLM tăng theo số bước; chi phí và độ trễ cao là trở ngại khi triển khai tại đơn vị có ngân sách hạn chế. Đề án vì vậy không cài đặt các phương pháp lặp mà tìm hướng truy xuất đa bước chỉ trong một lần, như trình bày ở mục 1.4.

### 1.2.4. Đánh giá hệ thống RAG

Hệ thống RAG được đánh giá ở hai khâu. Khâu truy xuất được đánh giá bằng các độ đo xếp hạng so với tập đoạn bằng chứng đã gán nhãn. Recall@k đo tỉ lệ đoạn bằng chứng có mặt trong k đoạn đầu; đây là độ đo chính của HippoRAG và HippoRAG 2 vì nó quyết định LLM có đủ thông tin để trả lời hay không. nDCG@k [@jarvelin2002] xét thêm vị trí, cho điểm cao hơn khi đoạn đúng nằm ở đầu danh sách. MRR đo nghịch đảo hạng của đoạn đúng đầu tiên, phản ánh trải nghiệm của người dùng chỉ đọc kết quả đầu.

Khâu sinh câu trả lời thường được đánh giá bằng EM và F1 trên âm tiết hoặc từ, cách làm của các bộ dữ liệu HotpotQA, MuSiQue. Hai độ đo này đơn giản, lặp lại được, nhưng phạt các câu trả lời đúng nội dung mà diễn đạt khác đáp án. Vì vậy các nghiên cứu gần đây bổ sung đánh giá bằng LLM, gọi là LLM-as-a-judge [@zheng2023]: một LLM được yêu cầu chấm mức độ đúng, hoặc mức độ trung thực của câu trả lời so với đoạn được trích dẫn như trong RAGAS [@es2024]. Cách này gần với đánh giá của con người hơn, nhưng có thiên lệch riêng, đặc biệt khi LLM chấm cùng họ với LLM sinh. Với hệ thống tra cứu có yêu cầu an toàn, cần thêm các độ đo về từ chối (từ chối đúng khi không có đáp án, từ chối sai khi có đáp án) và độ chính xác của trích dẫn.

Do bộ dữ liệu đánh giá thường nhỏ, chênh lệch giữa hai hệ thống có thể chỉ do ngẫu nhiên. Dror và cộng sự [@dror2018] khuyến nghị dùng kiểm định ghép cặp, chẳng hạn bootstrap [@efron1993], trên cùng tập câu hỏi để kết luận một hệ thống tốt hơn. Đề án áp dụng khuyến nghị này cho mọi so sánh ở Chương 3.

## 1.3. ĐỒ THỊ TRI THỨC VÀ THUẬT TOÁN PERSONALIZED PAGERANK

### 1.3.1. Trích xuất thông tin mở và biểu diễn bộ ba

Đồ thị tri thức biểu diễn tri thức dưới dạng tập các bộ ba (chủ thể, quan hệ, đối tượng), trong đó chủ thể và đối tượng là nút, quan hệ là cạnh có nhãn [@hogan2021]. Đồ thị tri thức truyền thống như Wikidata có lược đồ cố định: tập loại thực thể và loại quan hệ được định nghĩa trước. Trích xuất thông tin mở (Open Information Extraction, OpenIE) [@banko2007] bỏ yêu cầu này: hệ thống rút bộ ba trực tiếp từ câu văn, quan hệ là cụm từ lấy từ chính văn bản. OpenIE thích hợp với kho văn bản đa dạng chủ đề vì không cần thiết kế lược đồ, nhưng đồ thị thu được có nhiều nút trùng nghĩa viết khác nhau và nhiều quan hệ diễn đạt khác nhau cho cùng một ý.

Các LLM hiện nay thực hiện OpenIE tốt chỉ với lời nhắc có ví dụ. HippoRAG dùng LLM cho hai bước: nhận diện thực thể có tên trong đoạn, rồi sinh bộ ba có chứa các thực thể này [@gutierrez2024]. Chi phí lập chỉ mục vì vậy tỉ lệ với số đoạn trong kho, và chất lượng đồ thị phụ thuộc vào ngôn ngữ của lời nhắc cũng như khả năng của LLM với ngôn ngữ của văn bản.

### 1.3.2. Thuật toán PageRank và Personalized PageRank

PageRank [@brin1998] xếp hạng trang web dựa trên cấu trúc liên kết. Thuật toán mô phỏng một người duyệt web ngẫu nhiên: tại mỗi bước, với xác suất d người này đi theo một liên kết ngẫu nhiên từ trang hiện tại, với xác suất 1 − d người này nhảy tới một trang bất kỳ. Điểm PageRank của một trang là xác suất dừng ở trang đó khi quá trình đạt trạng thái ổn định:

EQ: π = (1 − d) · u + d · Pᵀ π | (1.1)

trong đó u là phân phối đều trên các trang, P là ma trận chuyển trạng thái. Với đồ thị có trọng số, P(i, j) bằng trọng số cạnh (i, j) chia cho tổng trọng số các cạnh đi ra từ i.

Personalized PageRank (PPR) [@haveliwala2002] thay phân phối đều u bằng một phân phối cá nhân hóa s chỉ tập trung vào một tập nút hạt giống. Khi đó người duyệt luôn quay về các nút hạt giống với xác suất 1 − d, nên điểm PPR đo mức độ gần của mọi nút với tập hạt giống, có tính đến mọi đường đi chứ không chỉ đường ngắn nhất. Hai tính chất của PPR quan trọng với truy xuất đa bước. Thứ nhất, một nút không nối trực tiếp với hạt giống vẫn nhận điểm cao nếu có nhiều đường đi ngắn tới hạt giống. Thứ hai, trọng số cạnh quyết định xác suất được phân bổ cho từng nhánh, nên có thể ưu tiên một loại quan hệ bằng cách tăng trọng số của loại cạnh đó. ViHippoRAG khai thác tính chất thứ hai này.

### 1.3.3. Các phương pháp RAG dựa trên đồ thị tri thức

Nhiều nghiên cứu gần đây đưa đồ thị vào RAG [@peng2024]. GraphRAG [@edge2024] dùng LLM trích xuất thực thể và quan hệ từ toàn bộ kho, phân cụm đồ thị thành các cộng đồng rồi sinh bản tóm tắt cho từng cộng đồng; khi trả lời, hệ thống tổng hợp từ các bản tóm tắt. Cách làm này phù hợp với câu hỏi mang tính toàn cục ("các chủ đề chính của kho là gì"), nhưng chi phí lập chỉ mục rất lớn và không nhắm tới câu hỏi cần một chi tiết cụ thể. LightRAG [@guo2024] đơn giản hóa GraphRAG, truy xuất ở hai mức (thực thể cụ thể và chủ đề khái quát) và cho phép cập nhật đồ thị dần dần. RAPTOR [@sarthi2024] không dùng đồ thị thực thể mà xây dựng cây tóm tắt phân cấp từ các đoạn văn. Nhìn chung, các phương pháp này tối ưu cho câu hỏi cần tổng hợp hoặc tóm tắt, trong khi tra cứu văn bản hành chính chủ yếu cần tìm đúng điều, khoản chứa một quy định cụ thể.

## 1.4. PHƯƠNG PHÁP HIPPORAG

HippoRAG [@gutierrez2024] lấy cảm hứng từ lý thuyết chỉ mục hồi hải mã về trí nhớ dài hạn của con người [@teyler1986]. Theo lý thuyết này, vỏ não mới lưu trữ nội dung ký ức, còn hồi hải mã lưu một chỉ mục gồm các liên kết giữa các thành phần của ký ức; khi gặp một gợi ý không đầy đủ, hồi hải mã kích hoạt các liên kết để khôi phục toàn bộ ký ức. HippoRAG ánh xạ các thành phần này vào hệ thống truy xuất: LLM đóng vai trò vỏ não mới (xử lý ngôn ngữ), đồ thị tri thức đóng vai trò chỉ mục hồi hải mã, còn mô hình embedding đóng vai trò nối các khái niệm tương tự. Hình 1.2 trình bày hai pha của HippoRAG.

FIG: fig_1_2.png | Hình 1.2. Hai pha lập chỉ mục và truy xuất của HippoRAG

### 1.4.1. Pha lập chỉ mục

Ở pha lập chỉ mục, mỗi đoạn văn được đưa qua LLM để thực hiện OpenIE theo hai bước như mục 1.3.1. Các cụm danh từ trong bộ ba trở thành nút của đồ thị, mỗi bộ ba tạo một cạnh giữa chủ thể và đối tượng. Để nối các cụm từ cùng nghĩa nhưng viết khác nhau, mô hình embedding tính vector cho mọi nút; hai nút có độ tương đồng vượt một ngưỡng được nối thêm cạnh đồng nghĩa. Hệ thống ghi lại đoạn văn chứa mỗi cụm từ để ánh xạ điểm từ nút về đoạn. Đồ thị thu được là một đồ thị "không lược đồ": các quan hệ đều là chuỗi tự do do LLM sinh, và mọi cạnh có vai trò như nhau khi lan truyền.

### 1.4.2. Pha truy xuất

Khi có câu hỏi, LLM nhận diện các thực thể trong câu hỏi. Mỗi thực thể được ánh xạ tới nút gần nhất trên đồ thị theo độ tương đồng embedding; các nút này là hạt giống. Trọng số của mỗi hạt giống tỉ lệ nghịch với số đoạn chứa nút đó, gọi là độ đặc hiệu của nút, tương tự IDF trong BM25: một cụm từ xuất hiện trong ít đoạn mang nhiều thông tin hơn cụm từ phổ biến. PPR được chạy với phân phối cá nhân hóa này; điểm của mỗi đoạn là tổng điểm PPR của các nút cụm từ nằm trong đoạn đó.

Nhờ PPR, đoạn chứa câu trả lời của bước thứ hai có thể nhận điểm cao dù không chứa thực thể nào của câu hỏi, miễn là nó chia sẻ cụm từ với đoạn của bước thứ nhất. Trên MuSiQue, 2WikiMultiHopQA và HotpotQA, nhóm tác giả báo cáo HippoRAG truy xuất một lần cho kết quả tương đương hoặc tốt hơn IRCoT, trong khi rẻ hơn khoảng 10 đến 30 lần và nhanh hơn khoảng 6 đến 13 lần [@gutierrez2024]. Hạn chế được chính nhóm tác giả chỉ ra là phương pháp phụ thuộc vào chất lượng nhận diện thực thể, và kém hơn truy xuất vector ở các câu hỏi đơn giản cần hiểu ngữ cảnh của cả đoạn.

### 1.4.3. Các cải tiến của HippoRAG 2

HippoRAG 2 [@gutierrez2025] khắc phục hạn chế trên bằng ba thay đổi:

- Tích hợp sâu đoạn văn: đoạn văn trở thành nút của đồ thị, nối với các cụm từ mà nó chứa. Nút đoạn được gán trọng số hạt giống bằng độ tương đồng vector với câu hỏi nhân với một hệ số nhỏ, nên tín hiệu ngữ nghĩa của truy xuất dày được đưa trực tiếp vào PPR.
- So khớp câu hỏi với bộ ba: thay vì nhận diện thực thể trong câu hỏi, hệ thống so khớp vector của câu hỏi với vector của toàn bộ bộ ba. So khớp với bộ ba giữ được ngữ cảnh quan hệ mà một thực thể đơn lẻ không có.
- Nhớ lại có chọn lọc: một số bộ ba có điểm cao nhất được đưa cho LLM để loại các bộ ba không liên quan; các cụm từ trong bộ ba còn lại mới trở thành hạt giống. Nếu không còn bộ ba nào, hệ thống dùng kết quả truy xuất vector.

Theo nhóm tác giả, HippoRAG 2 cải thiện khoảng 7 điểm phần trăm ở nhóm câu hỏi liên kết so với mô hình embedding mạnh nhất được so sánh, đồng thời không còn kém truy xuất vector ở câu hỏi đơn giản [@gutierrez2025]. Mã nguồn HippoRAG 2 được công bố công khai; đề án dùng mã nguồn này làm nền để cài đặt ViHippoRAG và để chạy hai phương pháp đối chứng HippoRAG, HippoRAG 2.

Mặc dù vậy, khi áp dụng cho văn bản hành chính tiếng Việt, HippoRAG 2 còn ba điểm chưa phù hợp. Lời nhắc OpenIE và lọc bộ ba được viết cho tiếng Anh, ví dụ minh họa lấy từ Wikipedia. Đồ thị không có khái niệm văn bản, nên quan hệ sửa đổi giữa hai văn bản chỉ được biểu diễn nếu LLM tình cờ trích xuất đúng bộ ba có số ký hiệu của cả hai, và cạnh này không có ưu tiên gì so với một cạnh "sinh viên – nộp – báo cáo". Cuối cùng, không có cơ chế nào phân biệt quy định còn hiệu lực với quy định đã bị sửa đổi.

### 1.4.4. Chi phí và khả năng áp dụng

Chi phí của HippoRAG tập trung ở pha lập chỉ mục: mỗi đoạn cần hai lần gọi LLM cho OpenIE, sau đó mọi cụm từ và bộ ba được biểu diễn bằng vector. Với kho vài nghìn đoạn, chi phí này lớn hơn nhiều so với truy xuất vector, vốn chỉ cần một lần mã hóa mỗi đoạn. Đổi lại, khi truy vấn, HippoRAG 2 chỉ cần một lần gọi LLM để lọc bộ ba và một lần chạy PageRank, thay vì nhiều vòng truy xuất và suy luận như IRCoT. Với tra cứu văn bản hành chính, nơi kho văn bản thay đổi chậm nhưng được hỏi nhiều lần, cấu trúc chi phí "lập chỉ mục đắt, truy vấn rẻ" là phù hợp. Tuy vậy, mỗi khi có văn bản mới, phần đồ thị liên quan cần được cập nhật; HippoRAG 2 hỗ trợ thêm đoạn mới mà không lập chỉ mục lại toàn bộ, nhưng quan hệ giữa văn bản mới và văn bản cũ vẫn phụ thuộc vào việc OpenIE có trích xuất được hay không.

Một vấn đề khác là khả năng giải thích. Kết quả của truy xuất vector khó giải thích ngoài "đoạn này gần nghĩa với câu hỏi". Với HippoRAG, có thể chỉ ra các bộ ba đã chọn làm hạt giống và đường lan truyền tới đoạn kết quả. Đây là một ưu điểm khi áp dụng trong môi trường hành chính, nơi người dùng cần biết vì sao một quy định được đưa ra; hệ thống thử nghiệm của đề án tận dụng ưu điểm này để hiển thị các bước truy xuất cho người dùng (mục 3.2).

## 1.5. TÌNH HÌNH NGHIÊN CỨU TRONG NƯỚC VÀ KHOẢNG TRỐNG NGHIÊN CỨU

### 1.5.1. Các nghiên cứu trong nước liên quan

Xử lý ngôn ngữ tự nhiên tiếng Việt đã có nền tảng tốt với các mô hình tiền huấn luyện như PhoBERT [@nguyen2020phobert]. Với văn bản pháp luật, cuộc thi ALQAC [@nguyen2021alqac] đặt ra các bài toán truy xuất điều luật và hỏi đáp pháp luật tiếng Việt; các đội tham gia chủ yếu dùng BM25, mô hình mã hóa được tinh chỉnh hoặc kết hợp cả hai, và xem mỗi điều luật là một đơn vị độc lập. Vuong và cộng sự [@vuong2023] xây dựng đồ thị không đồng nhất cho bản án tiếng Việt, gồm nút bản án, điều luật và khái niệm pháp lý, và dùng đồ thị này để truy xuất điều luật liên quan; công trình cho thấy cấu trúc đồ thị có ích cho miền pháp lý tiếng Việt, nhưng mục tiêu là phân loại liên kết chứ không phải hỏi đáp đa bước.

Về hỏi đáp đa bước tiếng Việt, VIMQA [@le2022] là bộ dữ liệu đầu tiên, xây dựng trên Wikipedia tiếng Việt theo cách làm của HotpotQA, có nhãn câu bằng chứng. Gần đây, ViHERMES [@nguyen2026] đề xuất bộ dữ liệu hỏi đáp đa bước cho văn bản quy định lĩnh vực y tế, câu hỏi được sinh từ đồ thị quan hệ giữa các văn bản, cùng một hệ thống truy xuất dựa trên đồ thị. Đây là công trình gần nhất với đề án về mặt ý tưởng; tuy vậy, ViHERMES nhắm vào văn bản quy phạm chuyên ngành y tế và không dựa trên Personalized PageRank.

### 1.5.2. Khoảng trống nghiên cứu

Bảng 1.2 so sánh các hướng tiếp cận đã trình bày theo mức độ đáp ứng yêu cầu tra cứu văn bản hành chính tiếng Việt.

TABLE: Bảng 1.2. So sánh các hướng tiếp cận truy xuất đối với văn bản hành chính tiếng Việt
| Hướng tiếp cận | Đại diện | Ưu điểm | Hạn chế với văn bản hành chính |
|---|---|---|---|
| Truy xuất từ khóa | BM25 | Nhanh; khớp chính xác số ký hiệu, con số | Không hiểu ngữ nghĩa; không nối thông tin giữa văn bản |
| Truy xuất vector, lai | DPR, BGE-M3, RRF | Hiểu cách diễn đạt khác nhau; kết hợp được tín hiệu từ khóa | Đánh giá từng đoạn độc lập; bỏ sót bằng chứng bước sau |
| Truy xuất lặp | IRCoT, Self-RAG | Trả lời tốt câu hỏi đa bước | Gọi LLM nhiều lần; chi phí và độ trễ cao |
| RAG dựa trên đồ thị | GraphRAG, LightRAG, RAPTOR | Tốt cho câu hỏi tổng hợp, toàn cục | Chi phí lập chỉ mục lớn; không tối ưu cho tra cứu chi tiết |
| Bộ nhớ dạng đồ thị | HippoRAG, HippoRAG 2 | Đa bước trong một lần truy xuất; chi phí truy vấn thấp | Chưa thử với tiếng Việt; không có lớp văn bản, loại quan hệ, hiệu lực |

Từ phân tích trên, đề án xác định bốn khoảng trống:

- HippoRAG và HippoRAG 2 chưa được đánh giá trên tiếng Việt, trong khi các bước nhận diện thực thể, trích xuất bộ ba và nối cạnh đồng nghĩa đều phụ thuộc ngôn ngữ.
- OpenIE không lược đồ dễ bỏ sót hoặc ghi không nhất quán các quan hệ giữa văn bản, vốn là quan hệ then chốt của câu hỏi đa bước trong miền hành chính.
- Đồ thị của HippoRAG coi mọi cạnh như nhau và không có thông tin hiệu lực, nên có thể trả về quy định đã bị sửa đổi thay cho quy định hiện hành.
- Chưa có bộ dữ liệu hỏi đáp đa bước có kiểm định cho văn bản hành chính tiếng Việt có xét tình trạng hiệu lực.

Đề án giải quyết khoảng trống thứ hai và thứ ba bằng phương pháp ViHippoRAG (Chương 2), giải quyết khoảng trống thứ tư bằng bộ dữ liệu ViAdmin-MHQA (mục 3.1), và trả lời khoảng trống thứ nhất bằng kết quả so sánh trên bộ dữ liệu này (mục 3.4, 3.5).

## KẾT LUẬN CHƯƠNG 1

Chương 1 đã phân tích đặc điểm của văn bản hành chính Việt Nam: nội dung tổ chức theo điều, khoản; các văn bản liên kết với nhau qua quan hệ căn cứ, ban hành kèm theo, sửa đổi, thay thế, bãi bỏ; tình trạng hiệu lực của từng khoản thay đổi theo thời gian. Các đặc điểm này tạo ra dạng câu hỏi đa bước mà truy xuất thưa, dày và lai không giải quyết được, còn truy xuất lặp thì tốn chi phí. HippoRAG và HippoRAG 2 truy xuất đa bước trong một lần nhờ Personalized PageRank trên đồ thị tri thức, nhưng chưa khai thác cấu trúc văn bản, loại quan hệ và hiệu lực, và chưa được thử với tiếng Việt. Bốn khoảng trống nghiên cứu được xác định ở mục 1.5.2 là cơ sở để đề xuất phương pháp ViHippoRAG ở Chương 2.
