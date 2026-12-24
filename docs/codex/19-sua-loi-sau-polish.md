# Sửa lỗi sau khi polish UI, trước Giai đoạn 2

Trang Văn bản và trình xem đã đạt phần nhìn: giữ nguyên bố cục, đường kẻ, chữ và màu, chỉ sửa các lỗi dưới đây. Riêng màn chat làm lại theo `docs/codex/20-man-chat-khong-line.md`.

Ràng buộc ở mục 2 của `docs/codex/17-app-chat-lined.md` vẫn áp dụng: không gọi Azure, không đọc `.env` ra màn hình, không ghi ngoài `outputs/app/` khi chạy app, không sửa `third_party/`, `vihippo/web/`, `data/`, không commit, không push. Chạy app bằng `VIHIPPO_CHAT_FAKE=1`.

## A. Lỗi phải sửa

### A1. Nội dung hội thoại này hiện trong hội thoại khác (nặng nhất)

- Cách tái hiện: ở hội thoại A gửi câu có "giả lập: chậm", bấm ngay sang hội thoại B. B hiện câu hỏi đang chờ của A. Khi A trả lời xong, toàn bộ tin nhắn của A hiện dưới tiêu đề B, trong khi URL vẫn là B.
- Nguyên nhân: `chat_ui/src/screens/ChatScreen.tsx` giữ một bộ `pending/stage/error/busy` chung cho mọi hội thoại; `onDone` gọi `setConv` mà không kiểm tra hội thoại đang mở. `load()` cũng có thể nhận kết quả cũ về muộn.
- Cần đạt:
  - Trạng thái gửi gắn với id hội thoại. B không hiện gì của A và gửi được câu của mình khi A đang chờ.
  - Quay lại A lúc còn chờ thì thấy đúng trạng thái chờ; quay lại sau khi xong thì thấy câu trả lời.
  - Mọi kết quả về muộn của hội thoại không còn mở đều không được ghi vào màn hình.
  - Bản nháp vẫn riêng từng hội thoại. Tạo hội thoại mới từ trang trống vẫn chạy, kể cả khi chuyển đi trước khi có id.

### A2. Xóa hai hội thoại liên tiếp thì cái đầu không bị xóa

- Cách tái hiện: xóa B, trong vòng 6 giây xóa C. Chỉ C mất, B hiện lại.
- Nguyên nhân: `scheduleDelete` trong `chat_ui/src/App.tsx` hủy hẹn giờ của B rồi bỏ luôn.
- Cần đạt: xóa C thì B được xóa thật ngay, toast chuyển sang C. Hoàn tác khôi phục đúng C. Nếu API xóa lỗi, hội thoại hiện lại và có thông báo.

### A3. "Thử lại" ở câu lỗi cũ tạo thêm câu hỏi trùng

- Cách tái hiện: câu 1 lỗi, hỏi tiếp câu 2 thành công, rồi bấm "Thử lại" ở câu 1. Server lưu câu 1 lần nữa ở cuối.
- Nguyên nhân: `vihippo/chat/app.py` (khoảng dòng 148) chỉ nhận ra câu trùng khi nó là tin cuối; client so theo nội dung câu hỏi.
- Cần đạt: chỉ lượt cuối chưa có trả lời mới có nút "Thử lại", và thử lại không thêm tin nhắn của người dùng. Lượt lỗi cũ chỉ hiện thông báo. So khớp lượt bằng id tin nhắn, không bằng nội dung, vì người dùng có thể hỏi hai câu giống nhau.

### A4. Nút "Mở toàn trang" không làm gì

- `chat_ui/src/screens/ViewerScreen.tsx` điều hướng tới đúng URL đang mở.
- Cần đạt: thêm tham số `full=1`. Khi có, viewer chiếm toàn vùng nội dung, cột chữ giữ tối đa 68ch và nằm giữa; icon đổi thành `Minimize2`, nhãn "Thu nhỏ". Đóng viewer quay về đúng chat hoặc danh sách. Dưới 1024px viewer vốn đã toàn màn hình nên ẩn nút này.

### A5. Viewer lỗi thì không có đường ra

- Cách tái hiện: mở `/documents/view?id=khong-co-van-ban`. Header biến mất, nên trên mobile không có nút quay lại hay đóng.
- Cần đạt: giữ header với nút Quay lại và Đóng trong mọi trạng thái. "Thử lại" dùng component `Button`, xóa lỗi cũ, hiện đang tải và bắt được lỗi lần sau.

## B. Bàn phím và mobile

1. Ngăn hội thoại đang đóng trên mobile vẫn nhận focus. Đặt `inert` khi đóng ở dưới 1024px. Khi đóng, trả focus về nút mở.
2. `TocMinimap` có `aria-hidden` nhưng bên trong là nút focus được, và mỗi nút chỉ cao 1px. Biến nó thành hình trang trí không tương tác, vì đã có nút Mục lục. Bỏ transition `width`; dùng `transform: scaleX`.
3. Trên mobile mỗi dòng hội thoại hiện cả thùng rác lẫn "Thêm thao tác", làm tên bị cắt còn "Quy định nào đ…". Chỉ giữ "Thêm thao tác", vì menu đã có Xóa.
4. Trên desktop chỉ đổi tên được bằng nhấp đúp, không ai biết. Dùng cùng menu "Thêm thao tác" (Đổi tên, Xóa) cho cả desktop. Khi đổi tên: Escape hủy, Enter chỉ gọi API một lần (hiện Enter rồi blur gọi hai lần).
5. Bộ lọc trạng thái trên mobile bị rớt "Chưa hiệu lực" xuống dòng hai. Cho cuộn ngang bên trong một dòng; trang không được cuộn ngang.
6. Thay `z-10` ở `ThemeSwitcher.tsx:29` và `lg:z-0` ở `Shell.tsx:75` bằng token hoặc bỏ nếu không cần.

## C. Chỉnh nhỏ phần nhìn

1. Khi viewer mở từ câu trả lời, sidebar đang tô "Văn bản" và bỏ tô hội thoại. Phải tô hội thoại đang mở; chỉ tô "Văn bản" khi ở danh sách hoặc `from=list`.
2. Mục lục hiện "Điều 1 / Điều 1" khi điều không có tiêu đề. Khi đó chỉ hiện một dòng.
3. Số hiệu trên header viewer bị cắt thành "1504/QĐ-Đ…" (mobile còn "150…"). Số hiệu không co lại, trích yếu co trước. Trên mobile chỉ hiện số hiệu.
4. Văn bản không có số hiệu đang nhét tên dài vào cột số hiệu bằng chữ mono ("Quy chế tổ chức và hoạt…"). Hiện "—" ở cột đó, vì trích yếu bên cạnh đã có tên.
5. Khi danh sách đứng cạnh viewer, cột trích yếu quá hẹp. Bố cục dòng theo bề rộng khung chứa (container query), không theo bề rộng màn hình: khung hẹp thì xếp số hiệu, ngày, trạng thái trên một dòng và trích yếu ở dòng dưới.

## D. Nghiệm thu

- Thêm test pytest cho A3. Tách phần quản lý trạng thái gửi (A1) và hàng đợi xóa (A2) thành hàm thuần trong `chat_ui/src/lib/`, có test chạy bằng `npm --prefix chat_ui run test`.
- Tự làm lại từng "Cách tái hiện" ở mục A trên trình duyệt và ghi kết quả thấy được.
- Chạy: pytest toàn bộ như lượt trước, ruff, typecheck, test UI, build.
- Chụp ảnh sáng, tối ở 1440×900 và mobile 375×812 cho: viewer toàn trang, viewer lỗi, danh sách cạnh viewer, ngăn hội thoại mobile. Lưu vào `outputs/app/ui-check/`.
- Giữ mọi file dưới 300 dòng.
- Báo cáo từng mục A1 đến C5: đã sửa ở đâu, kiểm tra thế nào. Mục nào chưa làm thì nói rõ. Dừng ở đây, chưa làm Giai đoạn 2.
