# Sửa Giai đoạn 2 trước khi chạy thật

Orch đã đọc code và tái hiện các lỗi dưới đây trên chỉ mục giả. Mọi ràng buộc ở mục 2 của `17-app-chat-lined.md` vẫn áp dụng.

Trong lượt này: **không gọi Azure, không chạy bootstrap trên chỉ mục thật, không commit, không push.** Viết code và kiểm thử bằng mock. Lượt chạy thật là bước riêng, chờ người dùng đồng ý.

## A. Bootstrap (`vihippo/chat/bootstrap.py`)

### A1. CLI không đọc `.env`

`main()` gọi thẳng `bootstrap()`, còn `current_endpoints()` chỉ đọc biến môi trường. Chạy từ terminal thì endpoint hiện tại luôn rỗng, nên luôn báo lệch, và `--rebind-endpoint` sẽ ghi endpoint rỗng vào bản sao.

- `main()` phải gọi `config.load_env()` trước.
- Thiếu endpoint, deployment hoặc API version thì dừng, chỉ nêu tên biến còn thiếu, không in giá trị.
- Test chạy qua `main()`, giả `load_env`, không chỉ gọi hàm `bootstrap()`.

### A2. CLI bỏ qua kiểm tra danh tính

`main()` không truyền `expected_identity`, nên deployment hoặc API version khác vẫn lọt.

- Luôn kiểm tra, kể cả khi endpoint đã khớp. Bỏ khả năng truyền `None` để tắt kiểm tra.
- `_check_identity` không được bỏ qua khi một bên rỗng: thiếu giá trị là không khớp. So cả `embedding.provider`.

### A3. Chạy lại làm hỏng chỉ mục đang dùng

Đã tái hiện hai trường hợp:

1. App đang ở `gen-0002`. Chạy lại bootstrap thì `current.json` quay về `gen-0001`, coi như mất các văn bản đã tải lên.
2. `gen-0001` đang dùng và đã rebind. Chạy lại không có cờ: thư mục bị xóa, chép đè bản endpoint cũ, rồi mới dừng vì lệch endpoint. `current.json` vẫn trỏ vào bản hỏng.

Cần đạt:

- Đã có `current.json` hợp lệ thì dừng ngay, không đụng file nào, báo đang dùng gen nào. Không thêm cờ ép ghi đè.
- Kiểm tra endpoint và danh tính trên **nguồn, chỉ đọc**, trước khi chép 1,3 GB.
- Chép vào thư mục tạm cùng ổ đĩa (`index/gen-0001.partial`), kiểm tra và rebind ở đó, rồi `os.replace` sang tên thật. `current.json` ghi cuối cùng.
- Chỉ được xóa đúng thư mục `.partial` nằm trong `outputs/app/index/`.
- Kho văn bản cũng thuộc về gen: `corpus/gen-0001/`, để kho và chỉ mục đổi cùng nhau như mục 5.4 yêu cầu.
- Kiểm tra dung lượng trống trước khi chép, cần ít nhất 2 lần dung lượng nguồn.
- Chép xong thì so số file và kích thước từng file với nguồn, trừ hai file đã rebind.

### A4. Gắn bước đối chiếu vector vào CLI, vẫn khóa

- `--rebind-endpoint` tạo hàm embedding từ `AzureOpenAI`, không qua cache trên đĩa.
- Trước khi gọi, in ra: số đoạn (5), số token ước tính, và nói rõ sẽ gọi Azure. Chỉ gọi khi có thêm cờ `--yes`. Không có `--yes` thì in dự toán rồi thoát với mã 0, chưa chép gì.
- Chọn 5 đoạn rải đều trong chỉ mục, không lấy 5 dòng đầu. Đọc parquet theo cột và theo nhóm dòng cần dùng, không nạp cả file vào RAM.
- Đối chiếu vector **trước** khi chép. In cosine từng đoạn và giá trị nhỏ nhất. Dưới 0,999 thì dừng, không chép gì.
- Rebind chỉ đổi đúng 5 trường endpoint. Test so toàn bộ hai file JSON trước và sau, kể cả trường không biết tên và nội dung `docs`. Hiện `_identity_without_endpoints` chỉ so một phần manifest và không so state.

## B. Service (`vihippo/chat/service.py`, `app.py`)

### B1. Nạp engine lỗi một lần là kẹt tới khi khởi động lại

Đã tái hiện: lần nạp đầu lỗi (ví dụ thiếu RAM), trạng thái thành `error`, mọi lần "Thử lại" sau đó nhận 503.

- `error` không chặn câu hỏi: lần hỏi sau thử nạp lại.
- Lỗi do chỉ mục không khớp (`StateConsistencyError`) thì là `mismatch`, chặn và giải thích, vì thử lại vô ích.

### B2. Engine nạp dở không được đóng

Trong `_default_engine`, nếu `prepare_retrieval_objects()` hoặc bước tạo `AzureEncoder` lỗi thì engine đã tạo bị bỏ lại trong RAM. Đóng nó trước khi ném lỗi. `_ensure_engine` cũng phải bỏ engine cũ **trước** khi gọi factory, không phải sau.

### B3. UI báo sai khi engine lỗi

`ChatScreen.tsx` và `EmptyChat.tsx` coi `error` giống `missing`, nên khuyên người dùng chạy lại bootstrap. Tách ba câu:

- `missing`: hướng dẫn chạy bootstrap.
- `error`: "Không nạp được chỉ mục. Hãy thử lại." cùng lý do ngắn đã lọc.
- `mismatch`: chỉ mục không khớp cấu hình, cần kiểm tra `.env`.

Trạng thái `loading` hiện ngay ở dòng đang chờ: "Đang nạp chỉ mục, lần đầu có thể mất vài phút".

### B4. Thông báo lỗi lọc bằng danh sách cấm

`_public_error` chỉ chặn vài từ khóa, phần còn lại in nguyên văn, kể cả lỗi tiếng Anh của thư viện. Đổi thành danh sách cho phép: tạo lớp `ChatError` với thông điệp tiếng Việt và chỉ hiện thông điệp của lớp đó; lỗi khác dùng câu chung. Phía server ghi log loại lỗi và vị trí trong code, không ghi thông điệp gốc, endpoint hay key. Hiện lỗi thật bị nuốt mất nên không tìm được nguyên nhân.

### B5. Hội thoại giả lẫn vào hội thoại thật

Chế độ giả và chế độ thật dùng chung `outputs/app/app.sqlite`. Khi chạy thật, câu trả lời giả sẽ được gửi cho LLM làm ngữ cảnh. Chế độ thật dùng `chat.sqlite`; chế độ giả giữ `app.sqlite`. Không xóa file nào.

## C. Còn một lỗi cuộn ở màn chat

Báo cáo nói cuộn lên thì không bị kéo xuống. Điều đó chỉ đúng trong lúc chờ. Orch cuộn lên vị trí 100 khi đang chờ, trả lời xong thì trang nhảy tới 786. Nguyên nhân: effect theo `freshId` luôn gọi `scrollIntoView`.

- Người dùng đã tự cuộn sau khi gửi thì giữ nguyên vị trí khi có câu trả lời. Nút "Xuống cuối" đổi thành "Có câu trả lời mới".
- Người dùng không cuộn thì giữ cách làm hiện tại.

## D. Nghiệm thu

- Mỗi mục A1 đến B5 có ít nhất một test thất bại với code cũ và đạt với code mới. Nêu tên test trong báo cáo.
- Tự làm lại mục C trên trình duyệt.
- Pytest, ruff, typecheck, test UI và build đạt.
- Báo cáo từng mục, kèm đúng hai câu lệnh PowerShell người dùng sẽ chạy cho lượt thật: xem dự toán, rồi chạy với `--yes`. Dừng ở đó, chưa chạy thật và chưa làm Giai đoạn 3.
