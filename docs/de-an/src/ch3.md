# CHƯƠNG 3 - XÂY DỰNG HỆ THỐNG VÀ ĐÁNH GIÁ THỰC NGHIỆM

Chương này trình bày phần thực nghiệm của đề án. Mục 3.1 mô tả quá trình xây dựng kho văn bản và bộ dữ liệu ViAdmin-MHQA theo khung "bảng dữ liệu cho bộ dữ liệu" (datasheets for datasets) [@gebru2021]: nguồn, tiêu chí nhận và loại, quy trình gán nhãn, kiểm định và thống kê. Mục 3.2 trình bày bản thử nghiệm hệ thống ViHippo. Mục 3.3 trình bày môi trường, các phương pháp đối chứng và độ đo. Các mục 3.4 đến 3.6 trình bày kết quả, thí nghiệm loại bỏ thành phần và phân tích lỗi. Mọi số liệu trong chương được ghi nhận trong sổ số liệu của dự án, kèm tệp nguồn và phiên bản mã (Phụ lục A).

## 3.1. XÂY DỰNG BỘ DỮ LIỆU ĐÁNH GIÁ ViAdmin-MHQA

### 3.1.1. Nguồn dữ liệu, thu thập và tiền xử lý văn bản

#### 3.1.1.1. Động cơ và nguồn dữ liệu

Bộ dữ liệu được xây dựng để đánh giá khả năng truy xuất đa bước và xét hiệu lực trên văn bản hành chính tiếng Việt, điều mà các bộ dữ liệu hiện có (mục 1.5) không đáp ứng. Vì câu hỏi đa bước chỉ tồn tại khi kho có các văn bản liên quan với nhau, văn bản được thu thập có chủ đích theo nhóm: mỗi nhóm gồm văn bản gốc (thường là một quy chế, quy định) cùng các quyết định ban hành, sửa đổi, thay thế và văn bản căn cứ, hướng dẫn liên quan. Bên cạnh các nhóm, kho có các văn bản nhiễu cùng miền nhưng không thuộc nhóm nào, để mô phỏng một kho văn bản thực tế nơi văn bản liên quan chỉ chiếm một phần.

Đề cương dự kiến lấy văn bản chủ yếu từ Hệ thống văn bản của Cổng Thông tin điện tử Chính phủ. Khi thăm dò 59 văn bản cá biệt giai đoạn 2020–2026 trên cổng này, chỉ 4 văn bản (7%) có tệp PDF có lớp chữ, phần còn lại là ảnh quét, và không mẫu nào chứa chuỗi sửa đổi. Do đề án không dùng nhận dạng ký tự quang học, nguồn chính được chuyển sang trang thông tin điện tử của các cơ sở giáo dục đại học, nơi quy chế, quy định thường được đăng dạng PDF có lớp chữ hoặc DOCX. Mỗi văn bản được lưu kèm đường dẫn nguồn, ngày truy cập, số ký hiệu, ngày ban hành, cơ quan ban hành và tình trạng hiệu lực.

#### 3.1.1.2. Tiêu chí nhận, loại và kết quả thu thập

Bảng 3.1 trình bày các tiêu chí nhận và loại văn bản. Các tiêu chí được viết thành mã kiểm tra tự động trước khi thu thập và giữ cố định trong suốt quá trình.

TABLE: Bảng 3.1. Tiêu chí nhận và loại văn bản
| Tiêu chí | Quy tắc |
|---|---|
| Lớp chữ | PDF có ít nhất 300 ký tự mỗi trang và ít nhất 80% số trang có chữ; không dùng OCR |
| Mã hóa | Loại văn bản vỡ mã phông TCVN3/VNI |
| Siêu dữ liệu | Phải xác định được số ký hiệu và ngày ban hành (từ tệp hoặc trang liệt kê chính thức) |
| Dữ liệu cá nhân | Loại văn bản chứa danh sách cá nhân (họ tên, ngày sinh, mã sinh viên…) |
| Nhóm | Văn bản thuộc một nhóm có quan hệ, hoặc là văn bản nhiễu; tỉ lệ nhiễu không quá 40% |
| Trùng lặp | Loại văn bản trùng nội dung với văn bản đã nhận |

Bảng 3.2 thống kê số lượt bị loại theo lý do. Lý do chiếm tỉ lệ lớn nhất là ảnh quét (433 lượt), xác nhận nhận định ở trên rằng phần lớn văn bản hành chính công khai không dùng được nếu không có OCR.

TABLE: Bảng 3.2. Số lượt xử lý bị loại theo lý do
| Lý do | Số lượt |
|---|---:|
| Ảnh quét, không có lớp chữ | 433 |
| Chưa ghi số hoặc ngày ban hành | 150 |
| Văn bản cô lập, không thuộc nhóm | 52 |
| Chứa dữ liệu cá nhân | 40 |
| Không tải được | 13 |
| Trùng lặp | 12 |
| Vỡ mã phông | 6 |
| Trang ít chữ | 1 |
| Lý do khác | 39 |

Kho cuối cùng gồm 250 văn bản, được đóng băng thành phiên bản corpus-v1 trước khi sinh câu hỏi. Về định dạng, 245 văn bản (98,0%) là PDF có lớp chữ, 3 văn bản là DOC đã chuyển đổi và 2 văn bản là DOCX. Số ký hiệu và ngày ban hành lấy từ chính tệp với 196 văn bản và từ trang liệt kê chính thức với 54 văn bản. Có 29 phụ lục được tách riêng và 11 văn bản có trang ảnh bị bỏ phần ảnh. Kho có 152 văn bản thuộc 12 nhóm và 98 văn bản nhiễu (39%). Trong 12 nhóm, 9 nhóm có từ 4 văn bản trở lên và 6 nhóm có chuỗi quan hệ dài từ 3 văn bản trở lên. Bảng 3.3 trình bày phân bố theo loại văn bản và cơ quan ban hành.

TABLE: Bảng 3.3. Thành phần kho văn bản corpus-v1
| Theo loại văn bản | Số văn bản | Tỉ lệ |
|---|---:|---:|
| Thông báo | 115 | 46,0% |
| Quyết định | 61 | 24,4% |
| Quy định | 48 | 19,2% |
| Quy chế | 23 | 9,2% |
| Hướng dẫn | 3 | 1,2% |
| Kế hoạch, công văn | 0 | 0,0% |
| Theo cơ quan ban hành (lớn nhất) | Số văn bản | Tỉ lệ |
| Trường Đại học Văn Hiến | 125 | 50,0% |
| Đại học Huế (gồm các trường thành viên) | 69 | 27,6% |
| Trường Đại học Sư phạm Hà Nội 2 | 13 | 5,2% |
| Đại học Quốc gia Hà Nội | 11 | 4,4% |
| Trường Đại học Công nghiệp TP. Hồ Chí Minh | 10 | 4,0% |
| Các cơ quan khác | 22 | 8,8% |

Kho có hai điểm lệch cần lưu ý khi diễn giải kết quả. Một là Trường Đại học Văn Hiến chiếm một nửa số văn bản, do trường này đăng nhiều thông báo dạng có lớp chữ. Hai là kho không có kế hoạch và công văn, hai loại văn bản thường được đăng dạng ảnh quét. Để kiểm soát lệch thứ nhất, kết quả chính được báo cáo kèm phân tích độ nhạy khi bỏ các câu hỏi thuộc nhóm Văn Hiến (mục 3.4.1).

#### 3.1.1.3. Tiền xử lý và phân đoạn

Văn bản được chuyển sang chữ thuần, chuẩn hóa Unicode và phân đoạn bằng bộ phân đoạn ở mục 2.2. Bộ phân đoạn được đóng băng trước khi sinh câu hỏi, để nhãn bằng chứng (định danh đoạn) không thay đổi về sau. Kết quả có 7.244 đoạn; 86 đoạn trong 20 tệp mang hậu tố do trùng định danh. Không văn bản nào có 0 đoạn; 13 văn bản không tự rút được số ký hiệu và 10 văn bản không tự rút được ngày từ nội dung, các trường này được bổ sung từ trang liệt kê chính thức.

### 3.1.2. Sinh câu hỏi bán tự động, gán nhãn và kiểm định chất lượng

#### 3.1.2.1. Đồ thị tham chiếu

Để tránh thiên lệch có lợi cho phương pháp đề xuất, câu hỏi không được sinh từ đồ thị của ViHippoRAG mà từ một đồ thị tham chiếu riêng. Đồ thị tham chiếu chỉ gồm siêu dữ liệu và quan hệ giữa văn bản, được rút bằng một bộ biểu thức chính quy viết riêng, không dùng chung mã với ViHippoRAG, không dùng bộ ba do LLM trích xuất và không có trọng số. Mỗi quan hệ ứng viên mang một đoạn trích nguyên văn (không quá 40 từ) làm bằng chứng.

Bộ rút quan hệ cho 441 quan hệ ứng viên. Các quan hệ được rà soát từng dòng bằng cách đối chiếu bằng chứng với văn bản gốc; việc rà soát có sự hỗ trợ của LLM để phát hiện sai sót, học viên kiểm tra và quyết định cuối cùng. Kết quả: giữ nguyên 374 quan hệ, sửa 34 quan hệ (23 sửa trường thông tin, 11 sai loại quan hệ), xóa 33 quan hệ (32 trùng lặp, 1 sai) và bổ sung 7 quan hệ bị bỏ sót. Đồ thị tham chiếu cuối cùng có 415 quan hệ: căn cứ 217, dẫn chiếu 71, ban hành kèm theo 63, thay thế 32, sửa đổi 22, bãi bỏ 10. Các quan hệ thay đổi hiệu lực tác động tới 32 khoản trong kho (35 khoản nếu tính cả địa chỉ ở văn bản ngoài kho) thuộc 12 văn bản.

Đồ thị tham chiếu đã kiểm tra cũng là chuẩn để đo chất lượng tầng quy tắc của ViHippoRAG (mục 2.3.1). Các nhóm được chia thành tập chỉnh (dùng khi viết quy tắc) và tập giữ lại (chỉ dùng để đo). Bảng 3.4 trình bày kết quả trên tập giữ lại.

TABLE: Bảng 3.4. Chất lượng tầng quy tắc so với đồ thị tham chiếu (tập giữ lại)
| Quan hệ | Số tham chiếu | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| Căn cứ | 207 | 0,467 | 0,981 | 0,632 |
| Ban hành kèm theo | 58 | 0,930 | 0,914 | 0,922 |
| Dẫn chiếu | 56 | 0,219 | 0,750 | 0,339 |
| Thay thế | 26 | 0,895 | 0,654 | 0,756 |
| Sửa đổi | 14 | 0,000 | 0,000 | 0,000 |
| Bãi bỏ | 8 | 1,000 | 0,250 | 0,400 |

Số liệu trong Bảng 3.4 được tính lại trên đồ thị tham chiếu 415 quan hệ sau kiểm tra. Với quan hệ sửa đổi, phép so khớp chặt yêu cầu trùng cả văn bản đích và vị trí nguồn. Đối chiếu từng dòng cho thấy 5 trong 7 dự đoán trỏ đúng khoản bị sửa, nhưng ghi đích là quy chế, quy định được ban hành kèm theo thay vì quyết định ban hành, và có thêm vị trí khoản nguồn mà đồ thị tham chiếu không ghi; hai dự đoán còn lại trỏ tới khoản không có trong tham chiếu. Nếu chỉ so văn bản gốc và vị trí khoản đích, độ chính xác của quan hệ sửa đổi là 5/7 và độ bao phủ là 5/14. Như vậy tầng quy tắc nhận đúng phần lớn các câu sửa đổi theo mẫu chuẩn, nhưng bỏ sót khoảng hai phần ba số quan hệ sửa đổi trên tập giữ lại.

Tầng quy tắc có độ bao phủ cao với căn cứ, ban hành kèm theo và thay thế, nhưng độ chính xác của căn cứ và dẫn chiếu thấp: quy tắc tạo nhiều cạnh tới văn bản quy phạm pháp luật và văn bản ngoài kho mà đồ thị tham chiếu không tính. Với sửa đổi và bãi bỏ, độ bao phủ thấp cho thấy các mẫu câu sửa đổi trong kho thật đa dạng hơn các mẫu đã viết. Trên toàn kho, đồ thị của ViHippoRAG chỉ có 24 cạnh sửa đổi, 22 cạnh thay thế và 4 cạnh bãi bỏ, trong khi có 461 cạnh căn cứ. Kết quả này có hệ quả trực tiếp tới thành phần lọc hiệu lực, được bàn ở mục 3.6.

#### 3.1.2.2. Sinh câu hỏi từ đồ thị tham chiếu

Câu hỏi được sinh từ các "hạt giống" lấy trên đồ thị tham chiếu theo tám loại: đơn bước, đa bước hai đoạn, đa bước ba đoạn, đã sửa đổi (amended), lịch sử (historical), so sánh, tổng hợp và không có đáp án. Với câu đa bước, hạt giống là một đường đi trên đồ thị (ví dụ đoạn của quyết định → quan hệ sửa đổi → khoản bị sửa); với câu không có đáp án, hạt giống là một chủ đề có trong nhóm nhưng nội dung được hỏi không có trong kho. Hạt giống được chọn theo hạn ngạch từng loại, mỗi nhóm không quá 50 câu và văn bản nhiễu không quá 20 câu, bằng hạt ngẫu nhiên 20261203.

Với mỗi hạt giống, LLM nhận các đoạn liên quan và sinh một câu hỏi, đáp án và định danh đoạn chứa đáp án. Đợt sinh đầu cho phép đáp án diễn giải và gộp nhiều ý, dẫn tới 297 trên 353 bản nháp có đáp án không khớp nguyên văn với đoạn bằng chứng. Học viên vì vậy thay quy trình: mỗi câu hỏi chỉ hỏi một thông tin; đáp án phải là một đoạn chép nguyên văn từ đoạn bằng chứng kèm định danh đoạn; LLM tự kiểm tra đoạn chép và được sửa lại tối đa một lần; ví dụ trong lời nhắc lấy từ bộ dữ liệu thử, không lấy từ kho đánh giá. Mỗi bản nháp sau đó qua kiểm tra tự động (đáp án nằm trong đoạn bằng chứng, định danh hợp lệ, câu đa bước phải có bằng chứng ở đủ số đoạn, câu không đáp án không được trả lời được bằng BM25 top-1, không trùng gần với câu khác) và qua một LLM đóng vai trò người chấm (LLM-as-a-judge) [@zheng2023] đánh giá tính hợp lệ.

Bảng 3.5 trình bày số câu qua từng bước của đợt sinh lại.

TABLE: Bảng 3.5. Số câu qua từng bước sinh và lọc (đợt sinh lại)
| Bước | Số câu | Tỉ lệ so với số hạt giống |
|---|---:|---:|
| Hạt giống được xử lý | 353 | 100% |
| Qua tự kiểm tra đoạn chép nguyên văn | 334 | 94,6% |
| Qua kiểm tra tự động đầy đủ | 242 | 68,6% |
| Người chấm LLM đánh giá hợp lệ | 223 | 63,2% |
| Sau chọn theo hạn ngạch, trần nhóm và một lượt bù | 222 | – |

Sau khi chọn theo hạn ngạch và chạy một lượt sinh bù cho các loại còn thiếu, tập câu sinh từ đồ thị có 222 câu, ít hơn 250 câu dự kiến. Các loại thiếu nhiều nhất là đa bước ba đoạn (1/8 câu) và lịch sử (1/6 câu), do kho có ít chuỗi ba bước thỏa điều kiện và nhiều bản nháp không qua kiểm tra. Học viên chọn không ép sinh thêm để giữ chất lượng. Tổng token của đợt sinh lại là 718.178 token đầu vào và 170.749 token đầu ra; người chấm dùng 151.100 và 51.072 token. Lượt bù dùng 97.866 và 29.726 token cho sinh, 129.619 và 20.233 token cho chấm.

#### 3.1.2.3. Câu hỏi không sinh từ đồ thị

Để kiểm tra thiên lệch do cách sinh câu hỏi, bộ dữ liệu có 50 câu hỏi không xuất phát từ đồ thị tham chiếu. Đề cương dự kiến học viên tự đặt các câu này khi đọc văn bản. Do khối lượng 250 văn bản quá lớn để đọc hết trong thời gian thực hiện, các câu này được LLM soạn trực tiếp từ nội dung văn bản (không dùng đồ thị), sau đó học viên duyệt từng câu, sửa 5 câu và xác nhận toàn bộ. Phân bố: đơn bước 14, hiệu lực 14 (đã sửa đổi 8, tại mốc thời gian 5, lịch sử 1), đa bước 7, so sánh 5, tổng hợp 5, không có đáp án 5. Đây là thay đổi so với đề cương và được nêu trong mục Hạn chế.

#### 3.1.2.4. Gán nhãn và kiểm định chất lượng

Học viên duyệt toàn bộ 222 câu sinh từ đồ thị theo bảng kiểm gồm: câu hỏi rõ nghĩa và đủ ngữ cảnh, đáp án đúng, đoạn bằng chứng đầy đủ, loại câu hỏi đúng. Kết quả: 48 câu đạt ngay, 174 câu cần sửa. Lý do sửa có thể chồng lấn: bổ sung hoặc làm rõ ngữ cảnh 172 câu (chủ yếu là câu hỏi thiếu tên cơ quan hoặc văn bản, khiến câu hỏi trở nên mơ hồ trong một kho nhiều trường), sửa đáp án hoặc bằng chứng 13 câu, viết lại câu hỏi 11 câu. Tất cả 174 câu được sửa và giữ lại; các câu sửa được kiểm tra tự động lại (221/222 không bị gắn cờ; một cờ trùng gần được xem xét và giữ vì hai câu hỏi về hai quyết định khác nhau).

Mức đồng thuận giữa học viên và người chấm LLM được đo bằng hệ số Cohen's κ [@cohen1960] như cam kết trong đề cương. Người chấm đánh giá cả 222 câu là đạt, trong khi học viên đánh giá 48 câu đạt và 174 câu cần sửa; trong ma trận nhầm lẫn, 48 câu được cả hai đánh giá đạt, 174 câu học viên đánh giá cần sửa nhưng người chấm đánh giá đạt, hai ô còn lại bằng 0; tỉ lệ đồng thuận quan sát 21,6% và κ = 0. Kết quả κ = 0 không có nghĩa là hai bên đánh giá ngẫu nhiên: do người chấm chọn một nhãn duy nhất, κ suy biến về 0 bất kể tỉ lệ đồng thuận. Điều đáng chú ý là người chấm không phát hiện được lỗi thiếu ngữ cảnh, loại lỗi phổ biến nhất. Nguyên nhân là bước chấm tự động sử dụng mô hình độc lập (Claude Sonnet 5.5) khác với mô hình sinh câu hỏi (gpt-5.6-luna), nhưng người chấm chỉ thấy đoạn bằng chứng nên không nhận ra câu hỏi mơ hồ khi đặt trong một kho gồm nhiều trường đại học. Phát hiện này cho thấy kiểm tra bằng LLM không thay thế được duyệt thủ công trong miền này.

Hai bước kiểm định còn lại được thực hiện trên hai mẫu ngẫu nhiên 27 câu (khoảng 10% bộ câu hỏi) không trùng nhau, rút bằng hạt ngẫu nhiên 20261203.

Ở mẫu thứ nhất, đề cương dự kiến người hướng dẫn kiểm tra với ngưỡng lỗi 5%. Bước này được thực hiện bởi một người gán nhãn độc lập thứ hai (một kỹ sư AI, đồng nghiệp của học viên), chưa tham gia xây dựng bộ dữ liệu, chấm các câu hỏi ở dạng cuối cùng theo cùng bảng kiểm mà không trao đổi với học viên. Người này đánh giá 25/27 câu đạt và 2/27 câu chưa đạt, tỉ lệ lỗi 7,4%, vượt ngưỡng 5%. Cả hai câu chưa đạt là câu tổng hợp có tập đoạn bằng chứng thiếu một phần: một câu hỏi về các hình thức chấm thi tại một điều nhưng thiếu khoản quy định chấm bài thi trên giấy; một câu hỏi về toàn bộ quy trình tại một điều nhưng thiếu hai khoản ở giữa. Học viên đối chiếu văn bản gốc, xác nhận cả hai lỗi và bổ sung đoạn bằng chứng cùng đáp án tương ứng (một câu thuộc tập phát triển, một câu thuộc tập kiểm thử). Mọi kết quả trên tập kiểm thử trong chương này được tính lại với nhãn đã sửa từ thứ hạng đã lưu, không chạy lại truy xuất và không thay đổi cấu hình đã khóa; các chỉ số thay đổi không quá 0,002. Vì mọi câu trong bộ cuối đều đã được học viên xác nhận đạt, hệ số κ giữa hai người gán nhãn suy biến nên không được dùng. Lỗi thiếu khoản trong câu tổng hợp cho thấy loại câu này cần được kiểm tra kỹ hơn, và tỉ lệ lỗi thực của toàn bộ dữ liệu có thể cao hơn ngưỡng dự kiến.

Ở mẫu thứ hai, học viên gán nhãn lại mà không xem nhãn cũ vào ngày 04/12/2026, khoảng hai tuần sau lần duyệt đầu (20/11/2026), đúng khoảng thời gian dự kiến trong đề cương. Kết quả: cả 27 câu được đánh giá đạt; so với nhãn lần đầu (9 câu đạt, 18 câu cần sửa), tỉ lệ trùng là 9/27 và κ = 0. Hai con số này phản ánh sự khác biệt giữa hai đối tượng chấm — lần đầu học viên chấm câu hỏi gốc còn lần sau chấm câu hỏi đã sửa (18 câu chuyển từ "cần sửa" sang "đạt", không có câu nào bị đổi từ "đạt" sang "cần sửa") — nên kết quả gán nhãn lại chỉ được xem là kiểm tra bổ sung xác nhận các câu đã sửa.

### 3.1.3. Thống kê bộ dữ liệu

Bộ dữ liệu ViAdmin-MHQA cuối cùng có 272 câu hỏi (222 câu sinh từ đồ thị, 50 câu soạn từ văn bản), được chia phân tầng theo loại câu hỏi và nguồn thành tập phát triển 60 câu và tập kiểm thử 212 câu, hạt ngẫu nhiên 20261203. Đề cương dự kiến tập kiểm thử 240 câu; số câu thấp hơn vì chỉ có 222 câu sinh từ đồ thị đạt chất lượng. Bảng 3.6 trình bày phân bố chi tiết.

TABLE: Bảng 3.6. Phân bố câu hỏi theo loại, nguồn và tập dữ liệu
| Loại câu hỏi | Đồ thị: phát triển | Đồ thị: kiểm thử | Văn bản: phát triển | Văn bản: kiểm thử | Tổng |
|---|---:|---:|---:|---:|---:|
| Đơn bước | 16 | 58 | 3 | 11 | 88 |
| Đa bước | 12 | 41 | 2 | 5 | 60 |
| Đã sửa đổi | 6 | 21 | 2 | 6 | 35 |
| Tại mốc thời gian | 0 | 0 | 1 | 4 | 5 |
| Lịch sử | 0 | 1 | 0 | 1 | 2 |
| So sánh | 5 | 17 | 1 | 4 | 27 |
| Tổng hợp | 4 | 13 | 1 | 4 | 22 |
| Không có đáp án | 6 | 22 | 1 | 4 | 33 |
| Tổng | 49 | 173 | 11 | 39 | 272 |

Theo số bước suy luận, có 158 câu một bước (129 từ đồ thị, 29 từ văn bản), 112 câu hai bước (92 và 20) và 2 câu ba bước (1 và 1). Câu hỏi dài trung bình khoảng 28 âm tiết; đáp án trung bình 9,1 âm tiết với câu từ đồ thị và 6,3 âm tiết với câu từ văn bản. Câu hỏi trải trên 10 cơ quan ban hành, nhiều nhất là Đại học Huế (127 câu), Trường Đại học Nha Trang (47), Trường Đại học Văn Hiến (45) và Đại học Quốc gia Hà Nội (37); một câu có thể liên quan nhiều cơ quan. Tỉ trọng của Văn Hiến trong bộ câu hỏi (45/272) thấp hơn nhiều so với trong kho (50%) nhờ trần số câu mỗi nhóm.

Mỗi bản ghi gồm: định danh, câu hỏi, danh sách đáp án chấp nhận được, danh sách định danh đoạn bằng chứng, loại câu hỏi, số bước, nguồn (đồ thị hoặc văn bản), mốc thời gian (nếu có), cờ yêu cầu đủ mọi đáp án (với câu tổng hợp), người soạn và trạng thái duyệt. Bộ dữ liệu không chứa thông tin cá nhân do các văn bản chứa dữ liệu cá nhân đã bị loại khi thu thập. Bộ dữ liệu phù hợp để đánh giá truy xuất và hỏi đáp trên kho corpus-v1; không nên dùng để huấn luyện mô hình rồi đánh giá trên cùng bộ, và không đại diện cho văn bản của cơ quan nhà nước các cấp.

## 3.2. XÂY DỰNG HỆ THỐNG HỎI ĐÁP THỬ NGHIỆM ViHippo

### 3.2.1. Kiến trúc và luồng xử lý

Trong phạm vi đề án, ViHippo được xây dựng ở mức bản thử nghiệm: ứng dụng web chạy cục bộ cho một người dùng, không có phân quyền và quản trị. Hình 3.1 trình bày kiến trúc. Máy chủ dùng FastAPI, nạp chỉ mục ViHippoRAG đã xây dựng (đồ thị, vector, kết quả OpenIE) và gọi dịch vụ Azure OpenAI cho embedding và LLM. Mọi lời gọi LLM và embedding đi qua bộ nhớ đệm theo nội dung lời nhắc, nên câu hỏi lặp lại không phát sinh chi phí. Trước khi gọi LLM, máy chủ ước tính chi phí của lượt hỏi và từ chối lượt vượt ngưỡng cấu hình. Việc nạp văn bản mới được thực hiện bằng các script thu thập và lập chỉ mục; giao diện không tự sửa kho.

FIG: fig_3_1.png | Hình 3.1. Kiến trúc bản thử nghiệm hệ thống ViHippo

Luồng xử lý một câu hỏi gồm: chuẩn hóa và nhận diện tham chiếu văn bản; xác định mốc thời gian; truy xuất bằng PageRank và vector; hợp nhất RRF và xếp lại theo hiệu lực; lấy năm đoạn đầu; LLM sinh câu trả lời có trích dẫn hoặc từ chối. Kết quả trung gian của mỗi bước được trả về giao diện để giải thích.

### 3.2.2. Giao diện thử nghiệm

Giao diện được xây dựng bằng HTML, CSS và JavaScript thuần, phục vụ trực tiếp từ máy chủ FastAPI, theo hệ thống thiết kế giao diện tối do học viên xây dựng từ trước; biểu tượng dùng bộ Lucide được lưu cục bộ để chạy không cần mạng. Màn tra cứu gồm hai cột (Hình 3.2). Cột trái có ô nhập câu hỏi kèm dòng ước tính chi phí của lượt hỏi (số lượt gọi LLM, số token, số tiền) và nút "Tra cứu", bên dưới là vùng kết quả gồm câu trả lời, giải thích ngắn và bảng đoạn trích dẫn dạng "văn bản, điều, khoản" kèm nhãn hiệu lực; bấm vào một dòng để xem nguyên văn đoạn. Cột phải là panel "Giải thích truy xuất" với năm tab: Nhận diện (tham chiếu văn bản và mốc thời gian nhận diện được), Hạt giống, PageRank / Vector (năm đoạn đầu của từng nhánh), Sau hợp nhất (năm đoạn cuối cùng kèm trạng thái hiệu lực) và Đồ thị. Nhãn hiệu lực luôn ghi bằng chữ ("Còn hiệu lực", "Đã sửa đổi", "Chưa có hiệu lực"…) để màu sắc không phải là tín hiệu duy nhất. Khi không đủ căn cứ, vùng kết quả hiển thị thông báo từ chối và lý do (Hình 3.3).

Các ảnh trong Hình 3.2 đến Hình 3.4 được tạo bằng cách phát lại câu trả lời, thứ hạng và kết quả trung gian đã lưu của các câu hỏi trong tập kiểm thử trên chỉ mục thật (lấy hoàn toàn từ bộ nhớ đệm, đã kiểm tra thứ hạng trùng với kết quả kiểm thử), không gọi thêm LLM; dòng ước tính chi phí trong ảnh là ước tính mặc định của giao diện, không phải chi phí của lượt phát lại.

FIG: fig_3_2.png | Hình 3.2. Giao diện ViHippo với một câu hỏi đa bước, panel giải thích ở tab "Sau hợp nhất"

FIG: fig_3_3.png | Hình 3.3. Giao diện ViHippo khi từ chối vì không đủ căn cứ

Tab Đồ thị vẽ đồ thị con quanh các nút hạt giống và năm đoạn kết quả, tối đa 40 nút, lấy trực tiếp từ đồ thị của chỉ mục mà không gọi thêm LLM (Hình 3.4). Nút được tô màu theo loại (cụm từ, đoạn văn, văn bản), nút hạt giống có vòng bao, năm đoạn kết quả được đánh số theo thứ hạng, cạnh quan hệ giữa văn bản có nhãn và độ dày theo trọng số. Trong ví dụ về Quyết định 70/QĐ-ĐHH, đoạn đứng đầu (Điều 1, Khoản 2 của quyết định) vừa là hạt giống vừa nối với khoản bị bãi bỏ qua cạnh "bãi bỏ"; đồng thời có thể thấy rất nhiều cạnh "căn cứ" tập trung quanh các nút văn bản, phù hợp với thống kê ở mục 3.4.3 rằng cạnh căn cứ chiếm phần lớn cạnh quan hệ giữa văn bản. Tab này giúp người dùng và người đánh giá thấy được đường lan truyền mà PageRank đã đi qua.

FIG: fig_3_4.png | Hình 3.4. Tab Đồ thị: đồ thị con của câu hỏi về nội dung bị Quyết định 70/QĐ-ĐHH bãi bỏ

## 3.3. MÔI TRƯỜNG VÀ THIẾT LẬP THỰC NGHIỆM

### 3.3.1. Cấu hình phần cứng và phần mềm

Bảng 3.7 trình bày môi trường thực nghiệm. Mọi phương pháp dùng chung kho 7.244 đoạn, chung mô hình embedding và chung LLM.

TABLE: Bảng 3.7. Môi trường thực nghiệm
| Thành phần | Cấu hình |
|---|---|
| Máy chạy | Intel Core i3-12100, RAM 32 GB, Windows 11 Pro 64-bit; LLM và embedding gọi qua dịch vụ đám mây |
| Ngôn ngữ, thư viện | Python 3.12.10; HippoRAG 2 (mã nguồn công bố, phiên bản cố định); python-igraph 0.11.8 cho PageRank |
| LLM | Azure OpenAI, triển khai gpt-5.6-luna (dùng cho OpenIE, lọc bộ ba, sinh câu hỏi, sinh câu trả lời); Claude Sonnet 5.5 (dùng cho bước chấm kiểm định câu hỏi) |
| Mô hình embedding | Azure OpenAI text-embedding-3-large |
| Ngày tham chiếu hiệu lực | Cố định cho mọi lượt chạy để kết quả lặp lại được |

Đề cương dự kiến dùng BGE-M3 làm mô hình embedding chạy cục bộ. Khi thực hiện, học viên dùng text-embedding-3-large qua Azure để tránh phụ thuộc vào GPU cục bộ và để mọi phương pháp dùng chung một dịch vụ; đây là thay đổi so với đề cương.

### 3.3.2. Các phương pháp đối chứng

Bảng 3.8 trình bày các phương pháp được so sánh. Năm phương pháp đầu là năm phương pháp đối chứng theo đề cương. Cấu hình "lai + hiệu lực" được thêm để tách đóng góp của đồ thị khỏi đóng góp của bộ lọc hiệu lực.

TABLE: Bảng 3.8. Các phương pháp được so sánh
| Phương pháp | Mô tả | Chỉ mục |
|---|---|---|
| BM25 | BM25 Okapi trên âm tiết tiếng Việt, k₁ = 1,5, b = 0,75 | Không cần LLM |
| Vector | Độ tương đồng cosin với text-embedding-3-large | Vector đoạn |
| Lai | BM25 kết hợp vector bằng RRF, k = 60 | Như trên |
| HippoRAG | Cài lại thuật toán truy xuất của HippoRAG: NER câu hỏi bằng LLM, hạt giống theo độ đặc hiệu, PPR trên đồ thị cụm từ | Đồ thị OpenIE lời nhắc gốc |
| HippoRAG 2 | Mã nguồn gốc, cấu hình mặc định | Đồ thị OpenIE lời nhắc gốc |
| Lai + hiệu lực | Lai, xếp lại theo hiệu lực như ViHippoRAG | Như lai |
| ViHippoRAG | Phương pháp đề xuất (Chương 2) | Đồ thị OpenIE lời nhắc tiếng Việt, lược đồ v2 |

HippoRAG (phiên bản 1) được cài lại phần truy xuất trên cùng chỉ mục OpenIE với HippoRAG 2, vì mã nguồn phiên bản 1 không còn được duy trì; đây là cài đặt lại theo mô tả trong bài báo, không phải mã gốc. Hai phương pháp HippoRAG dùng chỉ mục xây dựng bằng lời nhắc OpenIE gốc của thư viện, còn ViHippoRAG dùng chỉ mục xây dựng bằng lời nhắc tiếng Việt có lược đồ. Như vậy so sánh HippoRAG 2 với ViHippoRAG phản ánh tổng hợp mọi thay đổi, còn đóng góp riêng của từng thành phần được đo bằng thí nghiệm loại bỏ (mục 3.5). Các phương pháp IRCoT, GraphRAG và LightRAG không được cài đặt lại do chi phí, như đã nêu trong đề cương.

Các tham số của HippoRAG 2 và ViHippoRAG dùng giá trị mặc định của HippoRAG 2: hệ số tắt dần 0,5; số bộ ba đưa vào lọc 5; hệ số nút đoạn 0,05; ngưỡng cạnh đồng nghĩa 0,8. Ba tham số riêng của ViHippoRAG được chọn bằng lưới trên tập phát triển theo nDCG@10: trọng số vector trong RRF thuộc {0; 0,5; 1,0}, chế độ hiệu lực thuộc {giảm điểm; hạ hạng}, hệ số hạt giống văn bản α thuộc {0,5; 1,0}. Cấu hình được chọn được khóa lại trước khi chạy trên tập kiểm thử.

Trên 53 câu phát triển có đoạn bằng chứng, cấu hình được chọn là w₂ = 1,0, chế độ giảm điểm và α = 1,0, đạt nDCG@10 = 0,6068 và Recall@5 = 0,6321 (bảng lưới đầy đủ ở Phụ lục B). Ở mọi tổ hợp, chế độ giảm điểm cho nDCG@10 cao hơn hạ hạng từ 0,035 đến 0,056; hệ số α hầu như không ảnh hưởng. Cấu hình này được khóa trước khi chạy trên tập kiểm thử.

### 3.3.3. Tiêu chí đánh giá

Với khâu truy xuất, gọi G là tập đoạn bằng chứng, L là danh sách đoạn trả về. Ba độ đo được dùng:

EQ: Recall@5 = |G ∩ L[1..5]| / |G| | (3.1)

EQ: nDCG@10 = (Σ_{i ≤ 10, Lᵢ ∈ G} 1 / log₂(i + 1)) / (Σ_{i ≤ min(|G|, 10)} 1 / log₂(i + 1)) | (3.2)

EQ: MRR = 1 / hạng của đoạn bằng chứng đầu tiên trong L (0 nếu không có) | (3.3)

Recall@5 phản ánh việc đủ bằng chứng có nằm trong năm đoạn đưa cho LLM hay không, nên là độ đo chính. nDCG@10 [@jarvelin2002] xét cả vị trí của các đoạn đúng, dùng để chọn tham số. Câu không có đáp án không có đoạn bằng chứng nên không tính trong độ đo truy xuất.

Với khâu hỏi đáp, câu trả lời và đáp án được chuẩn hóa (NFC, chữ thường, tách âm tiết, bỏ số 0 đứng đầu). EM bằng 1 nếu câu trả lời trùng hoàn toàn một đáp án; F1 tính trên tập âm tiết chung, lấy giá trị lớn nhất trên các đáp án. Với câu tổng hợp yêu cầu đủ mọi thành phần, EM bằng 1 khi mọi thành phần có mặt và F1 là tỉ lệ thành phần có mặt. Đề cương dự kiến chấm độ trung thực bằng LLM theo ba mức đầy đủ, một phần, không, theo cách tiếp cận của RAGAS [@es2024]; do giới hạn ngân sách, độ đo này không được thực hiện (mục Hạn chế). Tỉ lệ từ chối đúng là tỉ lệ câu không có đáp án mà hệ thống từ chối; tỉ lệ từ chối sai là tỉ lệ câu có đáp án mà hệ thống từ chối. Độ chính xác trích dẫn là tỉ lệ đoạn được trích dẫn thuộc tập bằng chứng.

Khác biệt giữa hai phương pháp được kiểm định bằng bootstrap ghép cặp [@efron1993; @dror2018]: lấy mẫu lặp có hoàn lại 10.000 lần trên tập câu hỏi kiểm thử, mỗi lần tính chênh lệch trung bình của độ đo giữa hai phương pháp trên cùng các câu; khoảng tin cậy 95% là phân vị 2,5% và 97,5% của các chênh lệch. Một phương pháp chỉ được kết luận là tốt hơn khi khoảng tin cậy không chứa 0.

Chi phí được đo bằng số token LLM và embedding ở pha lập chỉ mục, thời gian lập chỉ mục và độ trễ truy vấn (trung vị và phân vị 90%).

## 3.4. KẾT QUẢ THỰC NGHIỆM

### 3.4.1. Kết quả truy xuất

Tập kiểm thử có 212 câu, trong đó 186 câu có đoạn bằng chứng được dùng để tính độ đo truy xuất; 26 câu không có đáp án được dùng ở phần hỏi đáp. Bảng 3.9 trình bày kết quả của bảy phương pháp, tách theo nguồn câu hỏi.

TABLE: Bảng 3.9. Kết quả truy xuất trên tập kiểm thử (186 câu có bằng chứng)
| Phương pháp | Recall@5 | nDCG@10 | MRR | Recall@5 (đồ thị, n = 151) | Recall@5 (văn bản, n = 35) |
|---|---:|---:|---:|---:|---:|
| BM25 | 0,746 | 0,657 | 0,658 | 0,757 | 0,700 |
| Vector | 0,655 | 0,577 | 0,596 | 0,621 | 0,800 |
| Lai | 0,713 | **0,695** | **0,730** | 0,693 | 0,800 |
| HippoRAG | 0,169 | 0,159 | 0,152 | 0,175 | 0,143 |
| HippoRAG 2 | 0,657 | 0,558 | 0,558 | 0,631 | 0,771 |
| Lai + hiệu lực | 0,635 | 0,625 | 0,690 | 0,643 | 0,600 |
| ViHippoRAG | 0,703 | 0,635 | 0,667 | 0,674 | **0,829** |

Kết quả rất thấp của HippoRAG (Recall@5 0,169) được kiểm tra lại trên 20 câu: bước nhận diện thực thể trong câu hỏi không trả về rỗng ở câu nào, thứ tự vector của nút cụm từ và ánh xạ từ cụm từ sang đoạn đều khớp. Quan sát các hạt giống cho thấy mỗi thực thể trong câu hỏi luôn được gán vào nút gần nhất bất kể độ tương đồng, và trọng số hạt giống tỉ lệ nghịch với số đoạn chứa nút. Vì vậy các nút rất phổ biến như "đại học huế" (xuất hiện trong 1.781 đoạn) gần như không có tác dụng, trong khi một nút gần giống nhưng sai nghĩa, chẳng hạn "xử lý học vụ học kỳ 1 năm học 2025 2026" cho câu hỏi về học kỳ 2, chỉ nằm trong 1 đoạn nên nhận trọng số lớn nhất và kéo PageRank về đoạn sai. Học viên chưa đủ căn cứ để khẳng định đây là nguyên nhân duy nhất; kết quả được báo cáo nguyên trạng, với lưu ý đây là bản cài đặt lại theo mô tả của bài báo. Dòng "lai + hiệu lực" dùng chế độ hạ hạng (mặc định trước khi chọn tham số trên tập phát triển), trong khi ViHippoRAG dùng chế độ giảm điểm; nguyên nhân Recall@5 của "lai + hiệu lực" giảm so với truy xuất lai được phân tích ở mục 3.6.1.

Bảng 3.10 trình bày chênh lệch giữa ViHippoRAG và các phương pháp đối chứng, kiểm định bằng bootstrap ghép cặp 10.000 lần.

TABLE: Bảng 3.10. Chênh lệch ViHippoRAG trừ đối chứng trên tập kiểm thử (KTC 95%, bootstrap ghép cặp)
| Đối chứng | ΔRecall@5 [KTC 95%] | ΔnDCG@10 [KTC 95%] |
|---|---|---|
| BM25 | −0,043 [−0,106; 0,019] | −0,022 [−0,076; 0,033] |
| Vector | +0,048 [0,011; 0,086] | +0,058 [0,025; 0,091] |
| Lai | −0,010 [−0,053; 0,032] | −0,060 [−0,100; −0,021] |
| HippoRAG | +0,534 [0,460; 0,605] | +0,476 [0,408; 0,540] |
| HippoRAG 2 | +0,046 [0,003; 0,091] | +0,077 [0,040; 0,114] |
| Lai + hiệu lực (hạ hạng) | +0,068 [0,015; 0,122] | +0,010 [−0,034; 0,055] |

Kết quả cho thấy ba điểm. Thứ nhất, ViHippoRAG tốt hơn HippoRAG 2 có ý nghĩa thống kê ở cả hai độ đo (Recall@5 tăng 0,046, nDCG@10 tăng 0,077), và tốt hơn truy xuất vector. Thứ hai, ViHippoRAG không tốt hơn truy xuất lai: Recall@5 tương đương (khoảng tin cậy chứa 0), còn nDCG@10 thấp hơn 0,060 với khoảng tin cậy không chứa 0, nghĩa là truy xuất lai xếp đoạn đúng ở vị trí cao hơn. Thứ ba, BM25 có Recall@5 cao nhất (0,746) và chênh lệch với ViHippoRAG không có ý nghĩa thống kê; điều này phù hợp với đặc điểm câu hỏi hành chính thường chứa tên văn bản, số ký hiệu và thuật ngữ trùng nguyên văn với đoạn bằng chứng.

Bảng 3.11 tách Recall@5 theo loại câu hỏi và số bước cho bốn phương pháp tiêu biểu.

TABLE: Bảng 3.11. Recall@5 theo loại câu hỏi và số bước suy luận
| Nhóm | n | BM25 | Lai | HippoRAG 2 | ViHippoRAG |
|---|---:|---:|---:|---:|---:|
| Đơn bước | 69 | 0,942 | 0,957 | 0,826 | 0,913 |
| Đa bước | 46 | 0,692 | 0,562 | 0,467 | 0,511 |
| Đã sửa đổi | 27 | 0,667 | 0,667 | 0,704 | 0,704 |
| So sánh | 21 | 0,405 | 0,405 | 0,429 | 0,476 |
| Tổng hợp | 17 | 0,706 | 0,603 | 0,691 | 0,662 |
| Tại mốc thời gian | 4 | 0,875 | 0,875 | 0,875 | 0,875 |
| Lịch sử | 2 | 0,000 | 0,250 | 0,250 | 0,250 |
| Một bước | 98 | 0,878 | 0,857 | 0,796 | 0,847 |
| Hai bước | 87 | 0,603 | 0,555 | 0,509 | 0,549 |

Ở câu hai bước, ViHippoRAG cao hơn HippoRAG 2 (0,549 so với 0,509) và gần bằng truy xuất lai (0,555), nhưng thấp hơn BM25 (0,603). Riêng nhóm đa bước, BM25 đạt 0,692, cao hơn rõ các phương pháp còn lại. ViHippoRAG cao nhất ở nhóm so sánh và bằng HippoRAG 2 ở nhóm đã sửa đổi, nhưng hai nhóm này chỉ có 21 và 27 câu nên chênh lệch chưa đủ để kết luận. Nhóm tại mốc thời gian và lịch sử có quá ít câu (4 và 2) để so sánh; nhóm ba bước chỉ có 1 câu trong tập kiểm thử (BM25 và lai đạt 0,333; HippoRAG 2 và ViHippoRAG đạt 0,000) nên không tách thành dòng riêng trong bảng.

Để kiểm tra ảnh hưởng của việc kho lệch về Trường Đại học Văn Hiến, Bảng 3.12 trình bày kết quả nhóm đa bước khi bỏ các câu thuộc nhóm văn bản của trường này.

TABLE: Bảng 3.12. Phân tích độ nhạy: nhóm đa bước bỏ các câu thuộc Văn Hiến (n = 44)
| Phương pháp | Recall@5 | nDCG@10 | MRR |
|---|---:|---:|---:|
| BM25 | 0,701 | 0,679 | 0,791 |
| Lai | 0,564 | 0,634 | 0,816 |
| HippoRAG 2 | 0,477 | 0,466 | 0,602 |
| ViHippoRAG | 0,511 | 0,538 | 0,729 |

Kết quả gần như không đổi so với toàn bộ nhóm đa bước (46 câu), do trần số câu mỗi nhóm đã giới hạn tỉ trọng của Văn Hiến trong bộ câu hỏi; thứ tự giữa các phương pháp được giữ nguyên.

### 3.4.2. Kết quả hỏi đáp

Do giới hạn ngân sách, thực nghiệm hỏi đáp chỉ được chạy trên tập kiểm thử cho hai phương pháp: truy xuất lai (đối chứng mạnh nhất theo nDCG@10) và ViHippoRAG. Cả hai dùng chung lời nhắc trả lời, chung LLM và năm đoạn đầu. Toàn bộ 424 lượt (212 câu × 2 phương pháp) được chạy đủ với chi phí 1,06 USD. Cả 424 phản hồi đều là JSON hợp lệ về cú pháp; một phản hồi của truy xuất lai thiếu trường bắt buộc nên được tính là không hợp lệ. Bảng 3.13 trình bày kết quả; EM và F1 tính trên 186 câu có đáp án, tỉ lệ từ chối đúng tính trên 26 câu không có đáp án.

TABLE: Bảng 3.13. Kết quả hỏi đáp trên tập kiểm thử
| Phương pháp | EM | F1 | Từ chối đúng | Từ chối sai | Chính xác trích dẫn |
|---|---:|---:|---:|---:|---:|
| Lai | 0,124 | 0,404 | 0,846 (22/26) | 0,237 | 0,615 |
| ViHippoRAG | 0,156 | 0,430 | 0,962 (25/26) | 0,263 | 0,615 |

ViHippoRAG có EM và F1 cao hơn truy xuất lai lần lượt 0,032 (KTC 95% [−0,005; 0,070]) và 0,027 (KTC 95% [−0,006; 0,061]); cả hai khoảng tin cậy đều chứa 0 nên chênh lệch chưa có ý nghĩa thống kê. Tỉ lệ từ chối đúng của ViHippoRAG cao hơn (25/26 so với 22/26), nhưng tỉ lệ từ chối sai cũng cao hơn một chút. EM thấp ở cả hai phương pháp vì LLM thường trả lời dài hơn đoạn đáp án được gán nhãn dù đúng nội dung; F1 phản ánh tốt hơn mức độ đúng. Ở nhóm đa bước, cả hai phương pháp đều từ chối sai gần một nửa số câu (0,478 với ViHippoRAG và 0,435 với truy xuất lai), phù hợp với Recall@5 thấp ở nhóm này: khi chỉ có một phần bằng chứng trong năm đoạn, LLM tuân theo yêu cầu từ chối khi thiếu căn cứ. Ở nhóm so sánh, EM của ViHippoRAG cao hơn 0,143 (KTC 95% [0,000; 0,286]), nhưng nhóm này chỉ có 21 câu.

### 3.4.3. Chi phí lập chỉ mục và độ trễ truy vấn

Lập chỉ mục bằng lời nhắc gốc (dùng cho HippoRAG và HippoRAG 2) trên 7.244 đoạn cho đồ thị gồm 6.763 nút đoạn (các đoạn trùng nội dung được gộp), 23.869 nút cụm từ và 49.613 bộ ba. OpenIE tiêu tốn 7.259.675 token đầu vào và 3.954.527 token đầu ra, thời gian 18.153 giây (khoảng 5 giờ 3 phút). Có 1 lỗi OpenIE trên một đoạn trùng nội dung giữa hai quy chế, LLM không trả về JSON hợp lệ sau số lần thử lại cho phép.

Khi truy vấn, HippoRAG 2 và ViHippoRAG cùng gọi LLM một lần để lọc bộ ba. Trong lượt chạy kiểm thử, bộ lọc có 7 phản hồi sai định dạng trên chỉ mục của ViHippoRAG và 3 cảnh báo trên chỉ mục gốc; khi đó thư viện trả về danh sách bộ ba rỗng và hệ thống dùng nhánh dự phòng (mục 2.6.1). Các trường hợp này được giữ nguyên, không chạy lại. Với bộ nhớ đệm đã có sẵn toàn bộ kết quả lọc bộ ba ở lượt chạy cuối, thời gian truy xuất trung vị của ViHippoRAG là 320 ms (phân vị 90%: 376 ms); con số này thực chất chỉ đo thời gian chạy PPR và vector, không gồm độ trễ mạng/LLM.

Chỉ mục của ViHippoRAG (lời nhắc tiếng Việt có lược đồ) có 6.763 nút đoạn, 28.298 nút cụm từ, 502 nút văn bản (gồm cả văn bản ngoài kho) và 66.064 bộ ba, nhiều hơn khoảng 33% so với chỉ mục gốc. Đồ thị có 223.312 cạnh, trong đó 62.231 cạnh đồng nghĩa và 7.244 cạnh thuộc văn bản; các cạnh quan hệ giữa văn bản gồm 461 cạnh căn cứ, 212 dẫn chiếu, 62 ban hành kèm theo, 24 sửa đổi, 22 thay thế và 4 bãi bỏ. OpenIE tiêu tốn 9.666.374 token đầu vào và 4.992.031 token đầu ra, thời gian 40.219 giây (khoảng 11 giờ 10 phút), không có lỗi. Token embedding của hai lượt lập chỉ mục không được ghi nhận nên không báo cáo.

Bảng 3.14 tổng hợp chi phí và độ trễ đo được trong các lượt chạy thực nghiệm; do trạng thái bộ nhớ đệm khác nhau giữa các phương pháp (ViHippoRAG trúng hoàn toàn bộ nhớ đệm ở bước lọc bộ ba, còn HippoRAG và HippoRAG 2 có phát sinh gọi LLM thực tế), các con số độ trễ chỉ phản ánh thời gian quan sát ở từng lượt chạy, không dùng để so sánh trực tiếp tốc độ xử lý.

TABLE: Bảng 3.14. Chi phí lập chỉ mục và độ trễ truy vấn trên tập kiểm thử
| Phương pháp | Token LLM lập chỉ mục | Thời gian lập chỉ mục | Lần gọi LLM mỗi truy vấn | Độ trễ trung vị (ms) | Độ trễ p90 (ms) |
|---|---:|---:|---:|---:|---:|
| BM25 | 0 | – | 0 | 35 | 47 |
| Vector | 0 | – | 0 | 701 | 971 |
| Lai | 0 | – | 0 | 41 | 54 |
| Lai + hiệu lực | 0 | – | 0 | 50 | 65 |
| HippoRAG | 11.214.202 | 18.153 giây | 1 | 2.476 | 3.258 |
| HippoRAG 2 | 11.214.202 | 18.153 giây | 1 | 1.795 | 2.313 |
| ViHippoRAG | 14.658.405 | 40.219 giây | 1 | 320 | 376 |

Về chi phí, ViHippoRAG và HippoRAG 2 có cùng số lần gọi LLM khi truy vấn; phần chênh lệch lớn nằm ở pha lập chỉ mục. Tính theo đơn giá đã dùng, lượt OpenIE của ViHippoRAG ước khoảng 39,6 USD, trong khi truy xuất lai không cần LLM ở cả hai pha.

## 3.5. ĐÁNH GIÁ ĐÓNG GÓP CỦA TỪNG THÀNH PHẦN

Bốn thí nghiệm loại bỏ thành phần theo đề cương, cùng một thí nghiệm bổ sung bỏ bước hợp nhất RRF, được thực hiện ở khâu truy xuất trên tập kiểm thử. Mỗi thí nghiệm bỏ đúng một thành phần và giữ nguyên các thành phần còn lại cùng cấu hình đã khóa:

- (a) Phân đoạn cố định thay cho phân đoạn theo điều, khoản: văn bản được cắt thành các khối có độ dài bằng trung vị độ dài đoạn của kho, chồng lấn 10%. Do giới hạn chi phí, thí nghiệm này không trích xuất lại OpenIE trên khối cố định mà dùng lại bộ ba của các khoản giao với mỗi khối; như vậy thí nghiệm đo ảnh hưởng của đơn vị đoạn văn, không đo ảnh hưởng của đơn vị trích xuất. Một lượt trích xuất lại đầy đủ đã được khởi chạy nhưng dừng ở 5.100/12.810 khối để giữ ngân sách.
- (b) Bỏ tầng quy tắc: xóa toàn bộ cạnh quan hệ giữa văn bản do tầng 1 rút ra, giữ nút văn bản và cạnh thuộc văn bản.
- (c) Trọng số đồng nhất: mọi cạnh quan hệ giữa văn bản có trọng số 1,0.
- (d) Tắt lọc hiệu lực: giữ nguyên thứ tự sau hợp nhất.
- (e) Bỏ hợp nhất RRF với truy xuất vector (w₂ = 0), thí nghiệm bổ sung.

Bảng 3.15 trình bày kết quả.

TABLE: Bảng 3.15. Kết quả loại bỏ từng thành phần trên tập kiểm thử (186 câu)
| Cấu hình | Recall@5 | nDCG@10 | MRR | Recall@5 đa bước (n = 46) | Recall@5 đã sửa đổi (n = 27) |
|---|---:|---:|---:|---:|---:|
| ViHippoRAG đầy đủ | 0,703 | 0,635 | 0,667 | 0,511 | 0,704 |
| (a) Phân đoạn cố định | 0,594 | 0,557 | 0,566 | 0,370 | 0,778 |
| (b) Bỏ tầng quy tắc | 0,692 | 0,631 | 0,664 | 0,489 | 0,704 |
| (c) Trọng số đồng nhất | 0,695 | 0,637 | 0,668 | 0,489 | 0,704 |
| (d) Tắt lọc hiệu lực | 0,706 | 0,634 | 0,664 | 0,522 | 0,704 |
| (e) Bỏ hợp nhất RRF | 0,740 | 0,618 | 0,596 | 0,496 | 0,963 |

Bảng 3.16 trình bày chênh lệch giữa bản đầy đủ và từng cấu hình, kiểm định bằng bootstrap ghép cặp; giá trị dương nghĩa là bản đầy đủ tốt hơn. Nhóm "thời gian" gộp các câu đã sửa đổi, tại mốc thời gian và lịch sử (33 câu).

TABLE: Bảng 3.16. Chênh lệch ViHippoRAG đầy đủ trừ từng cấu hình (KTC 95%, bootstrap ghép cặp)
| Cấu hình | ΔRecall@5 (n = 186) | ΔnDCG@10 (n = 186) | ΔRecall@5 đa bước (n = 46) | ΔRecall@5 thời gian (n = 33) |
|---|---|---|---|---|
| (a) Phân đoạn cố định | +0,109 [0,050; 0,168] | +0,079 [0,027; 0,130] | +0,141 [0,054; 0,228] | −0,061 [−0,212; 0,121] |
| (b) Bỏ tầng quy tắc | +0,011 [−0,008; 0,030] | +0,004 [−0,010; 0,017] | +0,022 [0,000; 0,054] | 0,000 [−0,091; 0,091] |
| (c) Trọng số đồng nhất | +0,008 [0,000; 0,019] | −0,002 [−0,008; 0,003] | +0,022 [0,000; 0,054] | 0,000 [0,000; 0,000] |
| (d) Tắt lọc hiệu lực | −0,003 [−0,008; 0,000] | +0,001 [−0,003; 0,006] | −0,011 [−0,033; 0,000] | 0,000 [0,000; 0,000] |
| (e) Bỏ hợp nhất RRF | −0,037 [−0,081; 0,005] | +0,017 [−0,020; 0,055] | +0,015 [−0,054; 0,087] | −0,212 [−0,364; −0,091] |

Phân đoạn theo điều, khoản là thành phần duy nhất có đóng góp rõ ràng trên toàn tập: thay bằng phân đoạn cố định làm Recall@5 giảm 0,109 và nDCG@10 giảm 0,079, với khoảng tin cậy không chứa 0; mức giảm lớn nhất ở nhóm đa bước (0,141) và nhóm tổng hợp. Cần lưu ý thí nghiệm này so với nhãn bằng chứng mức khoản đã được ánh xạ sang khối cố định, và dùng lại bộ ba của khoản. Ba thành phần dựa trên quan hệ giữa văn bản và hiệu lực (b, c, d) chỉ làm thay đổi Recall@5 không quá 0,011 trên toàn tập, khoảng tin cậy chứa hoặc chạm 0. Riêng ở nhóm đa bước, bỏ tầng quy tắc làm nDCG@10 giảm 0,023 (KTC 95% [0,006; 0,044]), một đóng góp nhỏ nhưng có ý nghĩa thống kê, phù hợp với vai trò của cạnh quan hệ. Tắt lọc hiệu lực gần như không đổi kết quả, vì chế độ giảm điểm được chọn chỉ tác động tới các đoạn ở trạng thái đã sửa đổi, mà trên tập kiểm thử chỉ có 1 câu có đoạn bằng chứng ở trạng thái này.

Thí nghiệm bổ sung (e) cho kết quả đáng chú ý: khi chỉ dùng PageRank, không hợp nhất với vector, Recall@5 nhóm thời gian cao hơn bản đầy đủ 0,212 (KTC 95% [0,091; 0,364]), trong đó nhóm đã sửa đổi tăng từ 0,704 lên 0,963; ngược lại, MRR trên toàn tập giảm 0,071 (KTC 95% [0,021; 0,122]). Nói cách khác, lan truyền trên đồ thị đưa được đoạn sửa đổi vào năm đoạn đầu, nhưng thường không ở vị trí đầu; hợp nhất với vector đẩy đoạn đúng lên cao hơn ở câu đơn bước nhưng đẩy đoạn sửa đổi ra khỏi top 5. Cấu hình có hợp nhất được giữ làm cấu hình chính vì được chọn trên tập phát triển theo nDCG@10 trước khi xem tập kiểm thử; kết quả của (e) chỉ được dùng để phân tích, không dùng để chọn lại cấu hình.

## 3.6. PHÂN TÍCH LỖI VÀ BÀN LUẬN

### 3.6.1. Phân tích lỗi

Phân tích lỗi được thực hiện bằng cách đối chiếu các kết quả trung gian lưu lại cho từng câu (tham chiếu văn bản, mốc thời gian, bộ ba được giữ sau lọc, hạt giống, xếp hạng PageRank và vector, trạng thái hiệu lực của đoạn bằng chứng) với nội dung văn bản gốc. Bảng 3.17 tổng hợp các nguồn lỗi chính được xác định.

TABLE: Bảng 3.17. Các nguồn lỗi chính và mức độ ảnh hưởng
| Nguồn lỗi | Số liệu | Ảnh hưởng |
|---|---|---|
| Nhận diện mốc thời gian sai ngữ cảnh | 57/186 câu có đoạn bằng chứng không ở trạng thái còn hiệu lực tại mốc nhận diện; 53 câu do "chưa có hiệu lực" | Làm giảm kết quả khi dùng chế độ hạ hạng (lai + hiệu lực) |
| Tầng quy tắc bỏ sót quan hệ sửa đổi, bãi bỏ | Độ bao phủ sửa đổi khoảng 5/14, bãi bỏ 2/8 trên tập giữ lại | Lớp văn bản ít đường đi mới; lọc hiệu lực ít tác dụng |
| Bộ lọc bộ ba trả phản hồi sai định dạng | 7 phản hồi trên chỉ mục ViHippoRAG, 3 trên chỉ mục gốc | Mất hạt giống cụm từ, dùng nhánh dự phòng |
| Thiếu bằng chứng bước sau trong top 5 | Recall@5 nhóm hai bước 0,549 | LLM từ chối sai 47,8% câu đa bước |
| Hạt giống sai nghĩa nhưng hiếm (HippoRAG) | Quan sát trên 20 câu kiểm tra | Recall@5 của HippoRAG chỉ 0,169 |

Nguồn lỗi đầu tiên giải thích vì sao thêm lọc hiệu lực chế độ hạ hạng vào truy xuất lai làm Recall@5 giảm. Trong 57 câu có đoạn bằng chứng không ở trạng thái còn hiệu lực, 36 câu là câu đa bước; 53 câu có đoạn bằng chứng bị xem là "chưa có hiệu lực" tại mốc mà bộ nhận diện thời gian rút ra từ câu hỏi. Đối chiếu các ví dụ cho thấy quy tắc ở mục 2.6.3.2 hiểu một số cụm thời gian không đúng ngữ cảnh: "năm học 2025-2026" trong câu hỏi về một thông báo xử lý học vụ chỉ tên đợt, không phải mốc hiệu lực; "khóa tuyển sinh năm 2016 trở về trước" chỉ đối tượng áp dụng của một quy định ban hành năm 2017; "mùa tuyển sinh năm 2025" được gán mốc 01/01/2025, trước ngày hiệu lực của quyết định liên quan. Khi bị hạ hạng, các đoạn bằng chứng này rơi khỏi năm đoạn đầu. Với ViHippoRAG, chế độ giảm điểm được chọn trên tập phát triển không tác động tới đoạn "chưa có hiệu lực", nên lỗi này không ảnh hưởng tới kết quả chính. Một câu (hỏi nội dung "trước ngày 02/08/2022" nhưng đoạn bằng chứng thuộc văn bản sửa đổi có hiệu lực đúng ngày đó) có dấu hiệu nhãn cần kiểm tra lại.

Nguồn lỗi thứ hai và thứ ba làm giảm tác dụng của các thành phần đồ thị. Với chỉ 24 cạnh sửa đổi và 4 cạnh bãi bỏ trên toàn đồ thị, phần lớn câu hỏi về quy định đã thay đổi không có cạnh để lan truyền, và bộ lọc hiệu lực không có trạng thái để áp dụng. Khi bộ lọc bộ ba trả về danh sách rỗng, PageRank chỉ còn hạt giống từ nút đoạn và nút văn bản. Nguồn lỗi thứ tư thể hiện ở pha hỏi đáp: câu hỏi đa bước có tỉ lệ từ chối sai cao vì LLM được yêu cầu từ chối khi thiếu căn cứ, đúng với thiết kế ưu tiên an toàn của hệ thống, nhưng làm giảm số câu trả lời được.

### 3.6.2. Bàn luận

Câu hỏi đầu tiên là phương pháp đề xuất có cải thiện so với HippoRAG trên văn bản hành chính tiếng Việt hay không. Câu trả lời là có: ViHippoRAG tốt hơn HippoRAG 2 có ý nghĩa thống kê ở Recall@5 và nDCG@10, với cùng mô hình, cùng kho và cùng số lần gọi LLM khi truy vấn. Cần lưu ý rằng mọi phương pháp, kể cả HippoRAG 2, đều dùng chung kho đoạn đã phân theo điều, khoản; vì vậy phân đoạn theo cấu trúc, dù là thành phần có đóng góp lớn nhất trong thí nghiệm loại bỏ, không phải là nguồn gốc của chênh lệch giữa ViHippoRAG và HippoRAG 2. Chênh lệch này đến từ tổ hợp các thành phần còn lại: chỉ mục xây dựng bằng lời nhắc tiếng Việt có lược đồ, lớp nút văn bản và hạt giống văn bản, hợp nhất với truy xuất vector. Ngay cả khi bỏ hợp nhất, ViHippoRAG vẫn có nDCG@10 cao hơn HippoRAG 2 (0,618 so với 0,558), cho thấy phần chỉ mục và đồ thị có đóng góp riêng; tuy nhiên đề án chưa tách được đóng góp của lời nhắc tiếng Việt do việc lập lại chỉ mục có chi phí lớn. Các thành phần khai thác quan hệ giữa văn bản (tầng quy tắc, trọng số cạnh) chỉ đóng góp nhỏ trên tập kiểm thử hiện tại.

Câu hỏi thứ hai là ViHippoRAG có tốt hơn truy xuất lai, đối chứng mạnh và rẻ nhất, hay không. Câu trả lời là không. Recall@5 của hai phương pháp tương đương, còn nDCG@10 của truy xuất lai cao hơn có ý nghĩa thống kê. BM25 đơn lẻ cũng đạt Recall@5 cao nhất. Học viên cho rằng có ba nguyên nhân. Một là câu hỏi trong bộ dữ liệu, sau khi được bổ sung ngữ cảnh ở bước duyệt (172/222 câu), thường nêu rõ tên văn bản và cơ quan, tạo điều kiện cho khớp từ khóa. Hai là đồ thị của ViHippoRAG có ít cạnh thay đổi hiệu lực: tầng quy tắc bỏ sót nhiều quan hệ sửa đổi, bãi bỏ (Bảng 3.4), nên lớp văn bản ít khi tạo ra đường đi mới mà truy xuất từ khóa không tìm được. Ba là bộ lọc bộ ba bằng LLM đôi khi trả về danh sách rỗng, khiến PageRank mất hạt giống cụm từ.

Câu hỏi thứ ba liên quan tới lọc hiệu lực. Trên tập kiểm thử, tắt lọc hiệu lực trong ViHippoRAG gần như không đổi kết quả, còn thêm lọc hiệu lực chế độ hạ hạng vào truy xuất lai làm Recall@5 giảm từ 0,713 xuống 0,635. Phân tích ở mục 3.6.1 cho thấy nguyên nhân chính không nằm ở ý tưởng lọc hiệu lực mà ở bộ nhận diện mốc thời gian bằng quy tắc: các cụm như "năm học", "khóa tuyển sinh năm" thường chỉ tên đợt hoặc đối tượng chứ không phải thời điểm cần xét hiệu lực. Bài học rút ra là xác định mốc thời gian cần hiểu ngữ cảnh câu hỏi, và chế độ xếp lại "mềm" (giảm điểm) an toàn hơn chế độ "cứng" (hạ hạng, loại bỏ) khi mốc thời gian không chắc chắn; kết quả chọn tham số trên tập phát triển cũng nghiêng về chế độ giảm điểm ở mọi tổ hợp. Ngược lại, thí nghiệm (e) cho thấy lan truyền trên đồ thị có giá trị rõ với câu hỏi về quy định đã sửa đổi (Recall@5 0,963), nhưng giá trị này bị pha loãng khi hợp nhất với truy xuất vector. Hướng cải tiến hợp lý là chọn cách hợp nhất theo loại câu hỏi, chẳng hạn giảm trọng số vector khi câu hỏi có dấu hiệu về sửa đổi hoặc thời gian.

Về khoảng trống thứ nhất ở mục 1.5.2, kết quả cho thấy HippoRAG 2 với lời nhắc gốc vẫn hoạt động được trên tiếng Việt (Recall@5 0,657, ngang truy xuất vector), nhưng thấp hơn ViHippoRAG có ý nghĩa thống kê; còn HippoRAG phiên bản đầu, vốn chỉ dựa vào khớp thực thể trong câu hỏi với nút đồ thị, hoạt động rất kém trên kho này. Điều này ủng hộ nhận định của nhóm tác giả HippoRAG 2 rằng đưa tín hiệu ngữ nghĩa của đoạn văn vào đồ thị là cần thiết, và cho thấy cơ chế chọn hạt giống theo độ đặc hiệu dễ bị đánh lừa bởi các cụm từ gần giống nhưng sai nghĩa, vốn rất phổ biến trong văn bản hành chính (cùng mẫu tên thông báo, chỉ khác học kỳ hoặc năm).

Ngoài kết quả định lượng, các yếu tố sau có thể ảnh hưởng tới tính hợp lệ của kết luận và cần được xét khi diễn giải:

- Mặc dù bước chấm câu hỏi sử dụng mô hình độc lập (Claude Sonnet 5.5), các bước lập chỉ mục, sinh câu hỏi, lọc bộ ba và sinh câu trả lời vẫn dùng chung một LLM (gpt-5.6-luna). Ngoài ra, độ trung thực của câu trả lời không được chấm, và thực nghiệm hỏi đáp chỉ chạy cho hai phương pháp.
- Câu hỏi sinh từ đồ thị tham chiếu xuất phát từ quan hệ giữa văn bản, là loại thông tin mà ViHippoRAG khai thác trực tiếp. Hai bộ quy tắc độc lập về mã nguồn nhưng cùng dựa trên thể thức văn bản. Trên 35 câu không sinh từ đồ thị, ViHippoRAG có Recall@5 cao nhất (0,829), cao hơn so với 151 câu sinh từ đồ thị (0,674), nên không thấy dấu hiệu thiên lệch có lợi cho phương pháp đề xuất; tuy vậy nhóm này nhỏ và do LLM soạn.
- Kho lệch về nguồn (Văn Hiến chiếm 50%) và về loại văn bản (thông báo 46%, không có kế hoạch, công văn); phân tích độ nhạy ở Bảng 3.12 cho thấy kết luận không đổi khi bỏ nhóm Văn Hiến.
- Quy mô nhỏ: 186 câu có bằng chứng, một số loại câu hỏi chỉ có vài câu, nên kết quả theo các loại này chỉ mang tính tham khảo; các p-giá trị chưa hiệu chỉnh cho so sánh bội.
- Cấu hình được chọn trên 53 câu phát triển; với cỡ mẫu này, lựa chọn giữa các cấu hình có nDCG@10 gần nhau có thể không ổn định.

## KẾT LUẬN CHƯƠNG 3

Chương 3 đã trình bày việc xây dựng kho 250 văn bản hành chính (7.244 đoạn), đồ thị tham chiếu 415 quan hệ và bộ dữ liệu ViAdmin-MHQA gồm 272 câu hỏi có kiểm định, cùng bản thử nghiệm hệ thống ViHippo. Trên 186 câu kiểm thử có bằng chứng, ViHippoRAG đạt Recall@5 0,703 và nDCG@10 0,635, tốt hơn HippoRAG 2 có ý nghĩa thống kê (+0,046 và +0,077) nhưng không tốt hơn truy xuất lai BM25 kết hợp vector (nDCG@10 thấp hơn 0,060, có ý nghĩa thống kê). Phân đoạn theo điều, khoản là thành phần đóng góp lớn nhất về mặt đơn vị đoạn văn; các thành phần dựa trên quan hệ giữa văn bản và lọc hiệu lực đóng góp nhỏ trên bộ dữ liệu hiện tại, chủ yếu do tầng quy tắc bỏ sót nhiều quan hệ sửa đổi. Lan truyền trên đồ thị cho thấy tiềm năng rõ với câu hỏi về quy định đã sửa đổi khi không hợp nhất với vector. Ở pha hỏi đáp, ViHippoRAG có EM, F1 và tỉ lệ từ chối đúng cao hơn truy xuất lai (0,156/0,430 so với 0,124/0,404; từ chối đúng 25/26 so với 22/26), nhưng chênh lệch EM, F1 chưa có ý nghĩa thống kê. Đổi lại, ViHippoRAG cần khoảng 14,7 triệu token LLM để lập chỉ mục, trong khi truy xuất lai không cần LLM.
