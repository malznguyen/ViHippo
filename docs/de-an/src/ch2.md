# CHƯƠNG 2 - PHƯƠNG PHÁP TRUY XUẤT ĐA BƯỚC ViHippoRAG CHO VĂN BẢN HÀNH CHÍNH TIẾNG VIỆT

Chương 1 đã chỉ ra rằng HippoRAG 2 truy xuất được thông tin qua nhiều bước trong một lần chạy Personalized PageRank, nhưng chưa khai thác cấu trúc điều, khoản, quan hệ giữa các văn bản và tình trạng hiệu lực. Chương này trình bày phương pháp ViHippoRAG do học viên đề xuất. Mục 2.1 giới thiệu tổng thể; các mục 2.2 đến 2.7 lần lượt mô tả từng thành phần theo đúng thứ tự xử lý: phân đoạn văn bản, trích xuất bộ ba hai tầng, chuẩn hóa thực thể, xây dựng đồ thị, truy xuất và sinh câu trả lời. Mọi tham số nêu trong chương là giá trị cài đặt trong mã nguồn; giá trị cuối cùng của các tham số được chọn trên tập phát triển được trình bày ở Chương 3.

## 2.1. TỔNG QUAN PHƯƠNG PHÁP ĐỀ XUẤT

### 2.1.1. Bài toán và giả thiết

Cho kho văn bản hành chính D = {d₁, …, dₙ}. Mỗi văn bản được tách thành các đoạn (khoản, điều hoặc mục), tập tất cả các đoạn ký hiệu là P. Với câu hỏi q bằng tiếng Việt, bộ truy xuất cần trả về danh sách đoạn đã xếp hạng sao cho các đoạn bằng chứng G(q) ⊆ P xuất hiện ở các vị trí đầu. Câu hỏi có thể là đơn bước (bằng chứng nằm trong một đoạn), đa bước (bằng chứng nằm ở hai hoặc ba đoạn liên kết với nhau qua một quan hệ văn bản), câu hỏi về hiệu lực (đoạn bị sửa đổi, thay thế, hoặc cần trạng thái tại một mốc thời gian), câu hỏi so sánh, câu hỏi tổng hợp và câu hỏi không có đáp án trong kho.

Phương pháp dựa trên ba giả thiết rút ra từ đặc điểm của văn bản hành chính (mục 1.1):

- Đơn vị nội dung tự nhiên của văn bản là khoản hoặc điều; cắt theo các đơn vị này cho đoạn văn trọn ý và cho phép trích dẫn chính xác.
- Quan hệ giữa các văn bản (căn cứ, ban hành kèm theo, sửa đổi, thay thế, bãi bỏ, dẫn chiếu) được ghi tường minh theo thể thức, có thể rút bằng quy tắc với độ chính xác cao hơn so với việc để LLM tự trích xuất không theo lược đồ.
- Không phải mọi cạnh trên đồ thị đều có giá trị như nhau đối với việc lan truyền: quan hệ sửa đổi, thay thế nối trực tiếp hai nội dung cùng chủ đề, trong khi quan hệ căn cứ thường nối tới một văn bản rất chung.

### 2.1.2. Kiến trúc tổng thể

Hình 2.1 trình bày kiến trúc tổng thể của ViHippoRAG gồm hai pha. Pha lập chỉ mục được thực hiện một lần cho kho văn bản: văn bản được phân đoạn theo điều, khoản (mục 2.2); quan hệ giữa văn bản được rút bằng quy tắc, đồng thời LLM trích xuất bộ ba theo lược đồ quan hệ (mục 2.3); thực thể được chuẩn hóa (mục 2.4); cuối cùng tất cả được hợp nhất thành đồ thị tri thức không đồng nhất với ba loại nút là cụm từ, đoạn văn và văn bản (mục 2.5). Pha truy xuất được thực hiện cho từng câu hỏi: câu hỏi được chuẩn hóa và nhận diện tham chiếu văn bản, các bộ ba liên quan được chọn làm hạt giống, Personalized PageRank có trọng số lan truyền trên đồ thị, kết quả được hợp nhất với truy xuất vector, sau đó xếp lại theo tình trạng hiệu lực tại mốc thời gian mà câu hỏi đề cập (mục 2.6). Các đoạn đứng đầu được đưa cho LLM để sinh câu trả lời có trích dẫn hoặc từ chối (mục 2.7).

FIG: fig_2_1.png | Hình 2.1. Kiến trúc tổng thể của phương pháp ViHippoRAG

ViHippoRAG được cài đặt như một lớp mở rộng của mã nguồn HippoRAG 2 do nhóm tác giả công bố [@gutierrez2025]. Cách làm này giữ nguyên các bước gốc (OpenIE, cạnh đồng nghĩa, lọc bộ ba, PageRank) để so sánh công bằng, và chỉ thêm hoặc thay thế những bước cần thiết. Bảng 2.1 tóm tắt điểm khác nhau giữa hai phương pháp.

TABLE: Bảng 2.1. So sánh HippoRAG 2 và ViHippoRAG
| Thành phần | HippoRAG 2 | ViHippoRAG |
|---|---|---|
| Đơn vị đoạn văn | Đoạn cho sẵn trong bộ dữ liệu | Khoản/điều/mục theo thể thức, kèm tiêu đề ngữ cảnh |
| Trích xuất bộ ba | OpenIE bằng LLM, lời nhắc tiếng Anh, không lược đồ | Tầng 1: quy tắc cho quan hệ giữa văn bản; tầng 2: LLM theo lược đồ 17 nhãn, lời nhắc tiếng Việt |
| Chuẩn hóa thực thể | Viết thường, bỏ ký tự đặc biệt | Chuẩn hóa Unicode, ngày tháng, số ký hiệu, vị trí điều/khoản |
| Loại nút | Cụm từ, đoạn văn | Cụm từ, đoạn văn, văn bản (kể cả văn bản ngoài kho) |
| Trọng số cạnh | Đồng nhất theo loại cạnh | Theo loại quan hệ (3,0 / 2,0 / 1,0 / 0,5) |
| Hạt giống | Thực thể từ bộ ba đã lọc, đoạn văn | Thêm nút văn bản và nút đoạn được nêu số hiệu trong câu hỏi |
| Hiệu lực | Không xét | Trạng thái đoạn tại mốc thời gian của câu hỏi; xếp lại kết quả |
| Hợp nhất | Không | RRF giữa PPR và truy xuất vector |

## 2.2. PHÂN TÍCH THỂ THỨC VÀ PHÂN ĐOẠN VĂN BẢN THEO CẤU TRÚC ĐIỀU, KHOẢN

### 2.2.1. Các đặc điểm thể thức được khai thác

Theo Nghị định số 30/2020/NĐ-CP [@nd30], văn bản hành chính có phần đầu gồm quốc hiệu, tên cơ quan ban hành, số và ký hiệu, địa danh và ngày ban hành, tên loại và trích yếu; phần thân gồm căn cứ ban hành và nội dung; phần cuối gồm chữ ký, nơi nhận. Quy chế, quy định thường được ban hành kèm theo một quyết định, nội dung chia thành chương, điều, khoản, điểm. Học viên khai thác các đặc điểm sau:

- Dòng "Số: …" cho số và ký hiệu văn bản; dòng địa danh cho ngày ban hành.
- Các dòng bắt đầu bằng "Căn cứ …" ở phần mở đầu cho quan hệ căn cứ.
- Dòng ghi chú "(Ban hành kèm theo Quyết định số …)" dưới tên quy chế, quy định cho quan hệ ban hành kèm theo. Văn bản kèm theo không có số riêng nên thừa hưởng số của quyết định ban hành.
- Điều khoản thi hành của quyết định có các câu "có hiệu lực kể từ ngày …", "thay thế Quyết định số …", "bãi bỏ …", cho biết ngày hiệu lực và quan hệ thay đổi hiệu lực.
- Văn bản sửa đổi dùng các cụm "Sửa đổi, bổ sung khoản x Điều y của Quy chế … ban hành kèm theo Quyết định số …", cho phép xác định đến mức khoản bị sửa.

### 2.2.2. Thuật toán phân đoạn

Bộ phân đoạn đọc văn bản đã chuyển sang dạng chữ thuần (PDF có lớp chữ hoặc DOCX), bỏ phần đầu hành chính và tách phần thân theo các mẫu biểu thức chính quy. Dòng khớp mẫu "Điều n." mở một điều mới; trong một điều, dòng khớp mẫu "n." mở một khoản mới. Một điều không có khoản được giữ nguyên làm một đoạn. Văn bản không chia điều (thông báo, hướng dẫn) được tách theo các đề mục đánh số La Mã, số thập phân hoặc gạch đầu dòng và gọi là mục. Học viên bổ sung ba quy tắc xử lý tình huống gặp trong kho thật:

- Dừng tại tiêu đề "PHỤ LỤC" hoặc "(Kèm theo …)": phụ lục thường là biểu mẫu, bảng, nếu đưa vào sẽ sinh hàng loạt đoạn rời rạc không có nghĩa khi đứng riêng.
- Gộp khoản bị đánh số lại: trong văn bản sửa đổi, nội dung được trích nguyên văn (trong ngoặc kép) có đánh số riêng, làm bộ phân đoạn hiểu sai thành khoản mới của văn bản sửa đổi. Các dòng đánh số nằm trong phần trích dẫn được gộp vào khoản chứa nó.
- Định danh trùng còn lại được thêm hậu tố "~2", "~3" để mọi đoạn có định danh duy nhất mà không làm mất nội dung.

Mỗi đoạn được gán định danh có dạng "loại văn bản | trích yếu @ năm # Đ{điều}.K{khoản}", ví dụ "Quy chế|Đào tạo trình độ thạc sĩ…@2022#Đ31.K3". Định danh này là khóa nhất quán dùng xuyên suốt cho nhãn bằng chứng, trích dẫn và đánh giá. Văn bản đưa vào chỉ mục là nội dung đoạn có gắn thêm tiêu đề ngữ cảnh gồm tên ngắn của văn bản, trích yếu, điều và tên điều. Tiêu đề này giúp một khoản ngắn như "Thời gian đào tạo tối đa là 4 năm" vẫn mang thông tin văn bản và chủ đề khi được biểu diễn bằng vector hoặc trích xuất bộ ba. Bảng 2.2 minh họa ba loại đơn vị đoạn.

TABLE: Bảng 2.2. Các loại đơn vị đoạn và dạng trích dẫn tương ứng
| Đơn vị | Điều kiện áp dụng | Dạng trích dẫn |
|---|---|---|
| Khoản | Điều có các khoản đánh số | QĐ 623/QĐ-ĐHH, Điều 1, Khoản 6 |
| Điều | Điều không chia khoản | Quy chế … (kèm QĐ 1234/QĐ-…), Điều 5 |
| Mục | Văn bản không chia điều (thông báo, hướng dẫn) | TB 45/TB-…, Mục 2 |

Sau khi đóng băng bộ phân đoạn, kho 250 văn bản cho 7.244 đoạn (mục 3.1.1). Bộ phân đoạn hoàn toàn dựa trên quy tắc, không gọi LLM, nên chạy lại cho kết quả giống hệt nhau.

## 2.3. TRÍCH XUẤT BỘ BA HAI TẦNG

HippoRAG để LLM tự trích xuất bộ ba (chủ thể, quan hệ, đối tượng) mà không có lược đồ [@gutierrez2024]. Với văn bản hành chính, cách này có hai nhược điểm. Thứ nhất, quan hệ giữa văn bản thường nằm ở phần căn cứ hoặc điều khoản thi hành, có số ký hiệu dài, dễ bị LLM chép sai hoặc bỏ qua. Thứ hai, cùng một quan hệ có thể được LLM ghi theo nhiều cách ("thay cho", "thay thế", "được thay bằng"), làm phân tán các cạnh lẽ ra phải trùng nhau. ViHippoRAG vì vậy tách trích xuất làm hai tầng.

### 2.3.1. Trích xuất siêu dữ liệu và quan hệ giữa văn bản bằng quy tắc

Tầng 1 rút siêu dữ liệu (loại văn bản, số ký hiệu, trích yếu, ngày ban hành, ngày hiệu lực) và quan hệ giữa văn bản bằng biểu thức chính quy. Bảng 2.3 liệt kê bảy loại quan hệ và dấu hiệu nhận biết.

TABLE: Bảng 2.3. Các loại quan hệ giữa văn bản được rút bằng quy tắc
| Quan hệ | Dấu hiệu trong văn bản | Mức nguồn → đích |
|---|---|---|
| Căn cứ | Dòng "Căn cứ …" chứa tên loại và số ký hiệu | Văn bản → văn bản |
| Ban hành kèm theo | "(Ban hành kèm theo Quyết định số …)" | Quyết định → quy chế/quy định |
| Dẫn chiếu | Nhắc tới văn bản khác kèm số ký hiệu trong nội dung | Đoạn → văn bản |
| Sửa đổi | "Sửa đổi, bổ sung khoản x Điều y …" | Đoạn → khoản/điều bị sửa |
| Bổ sung | "Bổ sung khoản/điều …" | Đoạn → văn bản/điều |
| Thay thế | "… thay thế Quyết định số …" | Văn bản/đoạn → văn bản |
| Bãi bỏ | "Bãi bỏ … Quyết định số …" | Văn bản/đoạn → văn bản hoặc khoản |

Số ký hiệu tìm được được đối chiếu với danh mục văn bản trong kho. Nếu khớp, quan hệ trỏ tới văn bản đó, và với quan hệ sửa đổi thì trỏ tới đúng khoản bị sửa. Nếu không khớp nhưng là văn bản được viện dẫn (luật, nghị định, thông tư hoặc văn bản hành chính chỉ có bản ảnh quét), văn bản được tạo thành nút ngoài kho chỉ gồm số ký hiệu và trích yếu, không có nội dung (mục 2.5). Cách xử lý này phù hợp với phạm vi đã thống nhất sau thẩm định đề cương: văn bản quy phạm pháp luật không được lập chỉ mục nội dung.

Tầng 1 có ưu điểm là chính xác, chạy lại được và không tốn chi phí gọi LLM. Nhược điểm là chỉ bắt được các cách viết đã có mẫu; cách viết lạ (ví dụ "nay điều chỉnh nội dung …") sẽ bị bỏ sót. Độ chính xác, độ bao phủ của tầng này được đo trên đồ thị tham chiếu ở mục 3.1.2.

### 2.3.2. Trích xuất bộ ba bằng LLM theo lược đồ quan hệ

Tầng 2 giữ quy trình OpenIE hai bước của HippoRAG: LLM nhận diện thực thể có tên trong đoạn, sau đó sinh danh sách bộ ba có chứa các thực thể này. Học viên viết lại lời nhắc bằng tiếng Việt và bổ sung ba điểm:

- Định nghĩa thực thể theo miền: tên văn bản kèm số ký hiệu, điều/khoản được nhắc tới, đơn vị, chức danh, đối tượng áp dụng, mốc thời gian, thời hạn, con số, mức tiền.
- Lược đồ 17 nhãn quan hệ ưu tiên: ban hành, ban hành kèm theo, căn cứ, sửa đổi, bổ sung, thay thế, bãi bỏ, dẫn chiếu, có hiệu lực từ, hết hiệu lực từ, áp dụng cho, quy định, có thời hạn, gồm, do … chịu trách nhiệm, có mức, yêu cầu. LLM chỉ dùng quan hệ tự do khi không có nhãn phù hợp.
- Yêu cầu thay đại từ và cách nói tắt ("Quyết định này", "khoản 2 Điều 5") bằng tên đầy đủ khi đoạn văn cho phép xác định, giữ nguyên số ký hiệu, con số, thời hạn và mức tiền.

Ví dụ minh họa trong lời nhắc dùng một trường giả định ("Trường Cao đẳng XYZ") thay vì văn bản trong kho, để lời nhắc không làm lộ nội dung dữ liệu đánh giá. Khi LLM trả về JSON không hợp lệ, hệ thống gọi lại tối đa hai lần; nếu vẫn lỗi thì ghi nhận đoạn đó vào danh sách lỗi để thống kê, không âm thầm bỏ qua.

Tầng 1 và tầng 2 bổ sung cho nhau. Tầng 1 cho các cạnh giữa văn bản và giữa đoạn với văn bản với nhãn chuẩn. Tầng 2 cho các bộ ba về nội dung bên trong đoạn (ai làm gì, thời hạn bao lâu, mức bao nhiêu), vốn là phần câu hỏi thường hỏi tới. Khi hai tầng cùng trích được một quan hệ giữa văn bản, cạnh từ tầng 1 được dùng cho lớp văn bản của đồ thị (mục 2.5), còn bộ ba của tầng 2 vẫn được giữ trong lớp cụm từ như các bộ ba khác.

## 2.4. CHUẨN HÓA THỰC THỂ TIẾNG VIỆT

Đồ thị chỉ nối được hai đoạn khi chúng chia sẻ cùng một nút cụm từ. Trong văn bản hành chính, cùng một thực thể có thể được viết theo nhiều dạng: "Quyết định số 623/QĐ-ĐHH", "QĐ 623/QĐ-ĐHH", "quyết định 623"; "khoản 2 Điều 5" và "Điều 5 khoản 2"; "ngày 05 tháng 3 năm 2020" và "05/3/2020". HippoRAG chỉ viết thường và bỏ ký tự đặc biệt, không đủ để gộp các dạng này. ViHippoRAG áp dụng một hàm chuẩn hóa chung cho cả cụm từ trong đồ thị và câu hỏi, gồm các bước:

- Chuẩn hóa Unicode về dạng NFC, thay các loại dấu gạch, dấu nháy về một dạng, gộp khoảng trắng. Bước này cần thiết vì văn bản chuyển từ PDF thường lẫn chữ dựng sẵn và chữ tổ hợp, hai chuỗi nhìn giống nhau nhưng khác mã.
- Đưa ngày tháng về dạng dd/mm/yyyy.
- Đưa vị trí về dạng "Điều y Khoản x" bất kể thứ tự trong câu.
- Bỏ tiền tố tên loại trước số ký hiệu và viết hoa số ký hiệu, để "QĐ số 623/qđ-đhh" và "623/QĐ-ĐHH" trùng nhau.
- Bỏ số 0 đứng đầu trước các đơn vị đếm ("05 thành viên" thành "5 thành viên").

Hàm chuẩn hóa không bỏ dấu tiếng Việt, vì bỏ dấu làm trùng các từ khác nghĩa ("học" và "hộc").

Bên cạnh đó, ViHippoRAG nhận diện tham chiếu văn bản trong câu hỏi bằng quy tắc. Mỗi số ký hiệu trong danh mục kho được tìm trong câu hỏi đã chuẩn hóa; với văn bản kèm theo không có số riêng, tên loại và trích yếu được dùng thay. Nếu gần vị trí số ký hiệu (không quá 20 ký tự) có cụm "Điều y" hoặc "Điều y Khoản x", tham chiếu được gắn với đúng điều, khoản đó. Một quy tắc riêng xử lý cách viết "Quy chế … ban hành kèm theo Quyết định số …, Điều y": điều y thuộc quy chế chứ không thuộc quyết định. Kết quả là danh sách tham chiếu (văn bản, điều, khoản) dùng để tạo hạt giống ở mục 2.6.1. Bước này không gọi LLM nên không làm tăng chi phí truy vấn.

## 2.5. XÂY DỰNG ĐỒ THỊ TRI THỨC KHÔNG ĐỒNG NHẤT

### 2.5.1. Các loại nút

Đồ thị của ViHippoRAG gồm ba loại nút:

- Nút cụm từ: các chủ thể, đối tượng của bộ ba do tầng 2 trích xuất, sau khi chuẩn hóa. Đây là lớp nút giống HippoRAG.
- Nút đoạn văn: mỗi đoạn (khoản, điều, mục) là một nút, như trong HippoRAG 2.
- Nút văn bản: mỗi văn bản trong kho và mỗi văn bản ngoài kho được viện dẫn là một nút. Nút văn bản ngoài kho không có đoạn con, nhưng vẫn là điểm trung chuyển: hai quy chế cùng căn cứ một nghị định, hoặc một văn bản trong kho thay thế một văn bản chỉ có bản ảnh quét, vẫn được nối qua nút này.

### 2.5.2. Các loại cạnh và trọng số

Bảng 2.4 liệt kê các loại cạnh. Bốn loại đầu kế thừa từ HippoRAG 2; các loại còn lại do ViHippoRAG bổ sung.

TABLE: Bảng 2.4. Các loại cạnh trên đồ thị ViHippoRAG
| Loại cạnh | Nối | Trọng số | Nguồn |
|---|---|---|---|
| Quan hệ (bộ ba) | Cụm từ – cụm từ | Số lần đồng xuất hiện | Tầng 2 (HippoRAG 2) |
| Đồng nghĩa | Cụm từ – cụm từ | Độ tương đồng embedding ≥ 0,8 | HippoRAG 2 |
| Chứa | Đoạn – cụm từ | 1,0 | HippoRAG 2 |
| Thuộc văn bản | Đoạn – văn bản | 0,5 | ViHippoRAG |
| Sửa đổi, thay thế, bãi bỏ, bổ sung | Đoạn/văn bản – đoạn/văn bản | 3,0 | Tầng 1 |
| Ban hành kèm theo, dẫn chiếu | Văn bản – văn bản, đoạn – văn bản | 2,0 | Tầng 1 |
| Căn cứ | Văn bản – văn bản | 1,0 | Tầng 1 |

Thứ tự trọng số phản ánh mức độ chia sẻ nội dung giữa hai đầu cạnh. Một khoản sửa đổi và khoản bị sửa nói về cùng một quy định, nên lan truyền mạnh giữa hai nút là hợp lý. Quan hệ ban hành kèm theo nối quyết định với quy chế mà nó ban hành, còn dẫn chiếu nối một đoạn với văn bản nó viện dẫn để giải thích. Quan hệ căn cứ thường trỏ tới văn bản cấp trên rất chung (luật, nghị định), nếu cho trọng số cao sẽ kéo điểm về các văn bản không liên quan. Cạnh thuộc văn bản có trọng số thấp nhất để nút văn bản không lấn át cạnh nội dung. Khi một quan hệ mức đoạn được rút (ví dụ khoản 3 Điều 1 của quyết định A sửa khoản 6 Điều 2 của quy chế B), đồ thị có hai cạnh: một cạnh giữa hai đoạn và một cạnh giữa hai nút văn bản. Các giá trị 3,0/2,0/1,0/0,5 là lựa chọn của học viên dựa trên phân tích trên, không được tinh chỉnh; ảnh hưởng của chúng được kiểm tra bằng thí nghiệm thay toàn bộ bằng trọng số đồng nhất (mục 3.5).

Hình 2.2 minh họa một phần đồ thị quanh một chuỗi sửa đổi: quy chế đào tạo B ban hành kèm quyết định A, khoản 6 Điều 2 của B bị sửa bởi một khoản của quyết định C.

FIG: fig_2_2.png | Hình 2.2. Minh họa đồ thị không đồng nhất quanh một chuỗi sửa đổi

### 2.5.3. Thông tin hiệu lực gắn trên nút

Mỗi nút văn bản mang ngày ban hành, ngày hiệu lực và (nếu có) ngày hết hiệu lực. Mỗi nút đoạn mang trạng thái được tính từ các quan hệ thay đổi hiệu lực. Trạng thái không cố định mà được tính lại theo mốc thời gian khi truy vấn (mục 2.6.3), vì vậy cùng một đồ thị phục vụ được cả câu hỏi về quy định hiện hành lẫn câu hỏi về quy định tại một thời điểm trong quá khứ.

## 2.6. TRUY XUẤT BẰNG PERSONALIZED PAGERANK CÓ TRỌNG SỐ

### 2.6.1. Nhận diện thực thể và chọn nút hạt giống

Câu hỏi q trước hết được chuẩn hóa bằng hàm ở mục 2.4 và nhận diện tham chiếu văn bản. Tiếp theo, ViHippoRAG dùng cơ chế chọn hạt giống của HippoRAG 2. Câu hỏi được biểu diễn bằng vector và so khớp với vector của tất cả bộ ba trong đồ thị; năm bộ ba có điểm cao nhất được đưa cho LLM lọc lại, chỉ giữ các bộ ba thực sự liên quan (bước "nhớ lại có chọn lọc" của HippoRAG 2, lời nhắc được viết lại bằng tiếng Việt). Mỗi cụm từ xuất hiện trong bộ ba được giữ lại trở thành hạt giống với trọng số:

EQ: s(e) = Σ_{f ∋ e} score(q, f) / |C(e)| | (2.1)

trong đó f là các bộ ba đã lọc có chứa cụm từ e, score(q, f) là độ tương đồng giữa câu hỏi và bộ ba, |C(e)| là số đoạn chứa cụm từ e. Chia cho |C(e)| giảm ảnh hưởng của các cụm từ quá phổ biến như "sinh viên", "Hiệu trưởng". Các nút đoạn văn cũng được gán trọng số hạt giống bằng độ tương đồng vector giữa câu hỏi và đoạn nhân với hệ số λ = 0,05 (tham số passage node weight của HippoRAG 2).

ViHippoRAG bổ sung hạt giống mức văn bản. Với mỗi tham chiếu nhận diện được trong câu hỏi, nút văn bản tương ứng và các nút đoạn thuộc đúng điều, khoản được nêu (nếu có) nhận trọng số:

EQ: s(v) = α · max_e s(e) | (2.2)

trong đó α là hệ số hạt giống văn bản (mặc định 1,0, chọn trên tập phát triển). Lấy theo giá trị lớn nhất của các hạt giống cụm từ giúp hạt giống văn bản cùng thang đo với hạt giống cụm từ. Nếu không có bộ ba nào được giữ lại nhưng câu hỏi có tham chiếu văn bản, PageRank vẫn chạy chỉ với hạt giống văn bản. Nếu cả hai đều không có, hệ thống dùng kết quả truy xuất vector, giống cơ chế dự phòng của HippoRAG 2.

### 2.6.2. Lan truyền PageRank có trọng số theo loại cạnh

Vector hạt giống s được chuẩn hóa thành phân phối xác suất. Personalized PageRank được tính trên đồ thị vô hướng có trọng số theo công thức:

EQ: π = (1 − d) · s + d · Pᵀ π | (2.3)

trong đó d là hệ số tắt dần (damping, d = 0,5 như HippoRAG 2), P là ma trận chuyển với P(i, j) = w(i, j) / Σₖ w(i, k), w là trọng số cạnh theo Bảng 2.4. Do P được chuẩn hóa theo tổng trọng số của từng nút, một cạnh sửa đổi trọng số 3,0 nhận phần xác suất gấp ba lần cạnh căn cứ trọng số 1,0 xuất phát từ cùng nút. Đây là điểm khác cơ bản với HippoRAG 2, nơi đồ thị không có lớp văn bản nên xác suất chỉ đi qua cụm từ dùng chung. Điểm của đoạn p là giá trị π tại nút đoạn tương ứng; danh sách đoạn được xếp giảm dần theo điểm này.

Với câu hỏi đa bước điển hình "Khoản quy định thời gian đào tạo của Quy chế B hiện nay được sửa đổi như thế nào?", hạt giống rơi vào cụm từ "thời gian đào tạo" và nút văn bản B. Xác suất đi từ nút B và từ nút cụm từ tới khoản gốc, rồi qua cạnh sửa đổi trọng số 3,0 tới khoản sửa đổi của quyết định C, dù khoản sửa đổi có thể không chứa cụm từ nào trùng với câu hỏi. Đây chính là bước "nhảy" mà truy xuất vector khó thực hiện.

### 2.6.3. Lọc hiệu lực văn bản và hợp nhất với truy xuất vector

#### 2.6.3.1. Hợp nhất với truy xuất vector

Nhóm tác giả HippoRAG 2 nhận xét rằng truy xuất chỉ dựa trên lan truyền qua cụm từ kém hơn truy xuất vector ở các câu hỏi đơn bước mà đoạn đáp án gần nghĩa với câu hỏi [@gutierrez2025]. Trong văn bản hành chính, loại câu hỏi này chiếm tỉ lệ lớn (hỏi thời hạn, mức, điều kiện trong một khoản). ViHippoRAG vì vậy hợp nhất danh sách xếp hạng của PageRank với danh sách của truy xuất vector bằng Reciprocal Rank Fusion [@cormack2009]:

EQ: RRF(p) = Σᵢ wᵢ / (k + rankᵢ(p)) | (2.4)

trong đó rankᵢ(p) là hạng của đoạn p trong danh sách thứ i, k = 60 theo giá trị khuyến nghị của tác giả RRF, w₁ = 1 cho PageRank và w₂ là trọng số của truy xuất vector, được chọn trên tập phát triển trong {0; 0,5; 1,0}. Giá trị w₂ = 0 tương đương không hợp nhất. RRF chỉ dùng hạng nên không cần chuẩn hóa hai thang điểm khác nhau.

#### 2.6.3.2. Lọc hiệu lực theo mốc thời gian

Trạng thái của mỗi đoạn tại mốc thời gian t được tính như Bảng 2.5. Quy tắc xét các quan hệ theo thứ tự: văn bản chưa có hiệu lực, văn bản hết hiệu lực (bị thay thế hoặc bãi bỏ toàn bộ, hoặc là quy chế kèm theo một quyết định đã hết hiệu lực), khoản bị bãi bỏ hoặc thay thế, và cuối cùng là khoản bị sửa đổi. Một quan hệ chỉ được tính khi văn bản nguồn của quan hệ đã có hiệu lực tại t.

TABLE: Bảng 2.5. Trạng thái hiệu lực của đoạn tại mốc thời gian t
| Trạng thái | Điều kiện | Ý nghĩa |
|---|---|---|
| Còn hiệu lực | Không thuộc các trường hợp dưới | Dùng để trả lời |
| Đã sửa đổi | Có khoản sửa đổi đã có hiệu lực tại t | Nội dung hiện hành nằm ở khoản sửa đổi |
| Bị bãi bỏ/thay thế | Khoản bị bãi bỏ hoặc thay thế bởi văn bản đã có hiệu lực tại t | Không còn áp dụng |
| Văn bản hết hiệu lực | Văn bản chứa đoạn đã hết hiệu lực tại t | Không còn áp dụng |
| Chưa có hiệu lực | Ngày hiệu lực của văn bản sau t | Chưa áp dụng tại t |

Mốc t được xác định từ câu hỏi bằng quy tắc, không gọi LLM. Câu có ngày cụ thể ("vào ngày 15/8/2023", "trước ngày …") cho mốc là ngày đó (với "trước ngày" là ngày liền trước); "năm học 2023-2024" cho mốc 01/9/2023; "tháng 5/2024" cho mốc 01/5/2024; "năm 2023" cho mốc 01/01/2023. Câu có các cụm "trước khi sửa đổi", "ban đầu", "theo quy định cũ" được xếp vào loại hỏi về lịch sử. Câu không có các dấu hiệu trên được hiểu là hỏi về quy định hiện hành, với mốc là ngày tham chiếu cố định của thực nghiệm. Một ngoại lệ được cài đặt riêng: "đợt tháng 5/2024" là tên đợt tuyển sinh, không phải mốc hiệu lực.

Sau khi có trạng thái, danh sách hợp nhất được xếp lại theo một trong bốn chế độ:

- Tắt: giữ nguyên thứ tự, dùng cho thí nghiệm loại bỏ thành phần.
- Giảm điểm: nhân điểm của đoạn đã sửa đổi với 0,5.
- Hạ hạng: đưa mọi đoạn không còn hiệu lực xuống sau các đoạn còn hiệu lực, giữ thứ tự tương đối trong từng nhóm.
- Loại bỏ: bỏ hẳn các đoạn không còn hiệu lực.

Đề cương dự kiến loại bỏ văn bản hết hiệu lực. Khi cài đặt, học viên nhận thấy loại bỏ cứng làm hỏng các câu hỏi cần so sánh nội dung trước và sau sửa đổi, vì đoạn bị sửa cũng là bằng chứng. Chế độ hạ hạng giữ được đoạn này ở cuối danh sách trong khi vẫn ưu tiên nội dung hiện hành. Với câu hỏi về lịch sử, chỉ các đoạn chưa có hiệu lực tại mốc bị loại; các đoạn đã bị sửa không bị hạ hạng. Chế độ mặc định được chọn trên tập phát triển giữa giảm điểm và hạ hạng (mục 3.3).

Bộ lọc hiệu lực được cài đặt thành một mô-đun độc lập nhận đầu vào là danh sách đoạn đã xếp hạng. Nhờ vậy, cùng bộ lọc được gắn được vào truy xuất lai BM25 kết hợp vector để tạo cấu hình đối chứng "lai + hiệu lực". So sánh ViHippoRAG với cấu hình này tách được phần đóng góp của đồ thị khỏi phần đóng góp của bộ lọc hiệu lực, đúng như cam kết trong đề cương.

Thuật toán 2.1 tóm tắt toàn bộ pha truy xuất.

ALGO: Thuật toán 2.1. Pha truy xuất của ViHippoRAG
Đầu vào: câu hỏi q; đồ thị G; kho đoạn P; tham số d, λ, α, k, w₂, chế độ hiệu lực m
1. q' ← chuẩn_hóa(q); R ← nhận_diện_tham_chiếu(q')
2. F ← năm bộ ba gần q' nhất; F' ← LLM_lọc(q', F)
3. Khởi tạo s: s(e) theo (2.1) với e thuộc F'; s(p) ← λ · sim(q', p) với mọi đoạn p
4. Với mỗi tham chiếu r ∈ R: s(v) ← α · max s(e) cho nút văn bản và nút đoạn của r
5. Nếu F' và R đều rỗng: L_ppr ← truy_xuất_vector(q'); ngược lại π ← PPR(G, s, d) theo (2.3), L_ppr ← sắp xếp đoạn theo π
6. L_vec ← truy_xuất_vector(q'); L ← RRF(L_ppr, L_vec; k, w₂) theo (2.4)
7. t ← mốc_thời_gian(q'); trạng thái ← tính_trạng_thái(t)
8. Trả về xếp_lại(L, trạng thái, m)

## 2.7. SINH CÂU TRẢ LỜI CÓ TRÍCH DẪN NGUỒN

Năm đoạn đứng đầu (theo giá trị mặc định của HippoRAG 2 cho bước hỏi đáp) được đánh số [1] đến [5], mỗi đoạn kèm dòng trích dẫn dạng "QĐ 623/QĐ-ĐHH, Điều 1, Khoản 6" và nội dung. Lời nhắc hệ thống yêu cầu LLM:

- Chỉ dựa trên các đoạn được cung cấp, không dùng kiến thức bên ngoài và không suy đoán.
- Trả về JSON gồm câu trả lời ngắn (ưu tiên trích nguyên văn), danh sách số thứ tự đoạn được trích dẫn, cờ từ chối và giải thích tối đa hai câu.
- Chỉ trích dẫn đoạn thực sự hỗ trợ câu trả lời; nêu rõ khi đoạn cho thấy nội dung đã sửa đổi hoặc hết hiệu lực.
- Từ chối khi không đủ căn cứ.

Yêu cầu trả về JSON có cấu trúc giúp kiểm tra tự động: số thứ tự trích dẫn phải nằm trong khoảng 1–5 và không trùng lặp, phần giải thích không quá hai câu; khi từ chối, câu trả lời vẫn có thể trích dẫn đoạn liên quan nhất để cho thấy vì sao căn cứ chưa đủ. Trạng thái hiệu lực của từng đoạn được hiển thị cho người dùng bên cạnh trích dẫn trong hệ thống thử nghiệm (mục 3.2), để người dùng tự kiểm tra lại căn cứ. Cùng một lời nhắc trả lời được dùng cho mọi phương pháp truy xuất trong thực nghiệm hỏi đáp, nên khác biệt về chất lượng câu trả lời chỉ đến từ khác biệt về đoạn được truy xuất.

## KẾT LUẬN CHƯƠNG 2

Chương 2 đã trình bày phương pháp ViHippoRAG gồm bốn thành phần chính bổ sung vào HippoRAG 2: phân đoạn theo điều, khoản; trích xuất bộ ba hai tầng (quy tắc cho quan hệ giữa văn bản và LLM theo lược đồ 17 nhãn); đồ thị không đồng nhất với nút văn bản và cạnh có trọng số theo loại quan hệ; lọc hiệu lực theo mốc thời gian nêu trong câu hỏi. Ngoài ra phương pháp có hai thành phần hỗ trợ là chuẩn hóa thực thể tiếng Việt kèm nhận diện tham chiếu văn bản để tạo hạt giống, và hợp nhất kết quả với truy xuất vector bằng RRF. Toàn bộ các bước bổ sung đều dựa trên quy tắc, nên chi phí truy vấn của ViHippoRAG bằng HippoRAG 2: một lần gọi LLM để lọc bộ ba và một lần gọi để sinh câu trả lời. Bốn thành phần chính tương ứng với bốn thí nghiệm loại bỏ thành phần; bộ lọc hiệu lực còn được kiểm tra riêng qua cấu hình đối chứng "lai + hiệu lực". Chương 3 trình bày bộ dữ liệu, cách thiết lập thực nghiệm và kết quả đánh giá.
