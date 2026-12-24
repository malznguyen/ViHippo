# Màn chat: bỏ đường kẻ, làm như ChatGPT/Claude

Người dùng thấy đường kẻ trong màn chat quá rối. Màn chat là chỗ để đọc: chỉ còn chữ, khoảng trắng và ô nhập. Tài liệu này **thay thế** các yêu cầu về đường kẻ, khung và sọc của màn chat trong `17-app-chat-lined.md` và `18-polish-ui-lined.md`.

Vẫn giữ của Lined: màu zinc, font Geist, icon Lucide, bo góc, token. Trang Văn bản và trình xem văn bản giữ nguyên đường kẻ, vì đó là dữ liệu dạng bảng.

Làm chung lượt với `19-sua-loi-sau-polish.md`. Mọi ràng buộc ở đó vẫn áp dụng. Chỗ nào hai tài liệu nói khác nhau về phần nhìn của màn chat thì theo tài liệu này.

## 1. Gỡ bỏ trong màn chat

- Viền dọc hai bên cột chat (`border-x` của `ContentFrame`). Thêm prop cho khung không viền, đừng bỏ ở trang Văn bản.
- Đường kẻ dưới header của màn chat. Header vẫn cao 60px, tên hội thoại nằm trái, chữ `muted-foreground`.
- Mọi `screen-line-*` trong `ChatTurn.tsx`, `EmptyChat.tsx`, `ChatScreen.tsx`, kể cả đường trên ô nhập.
- Dải sọc cuối danh sách tin và lưới chấm ở trang trống.
- Ô số thứ tự có viền phải trong `SourceRow`.
- Hai ô thống kê "Văn bản" và "Hiệu lực tính đến" ở trang trống.

Đường kẻ duy nhất còn lại quanh màn chat: cạnh phải của sidebar và cạnh trái của trình xem khi đang mở. Trong sidebar cũng bỏ đường dưới tên app và đường trên nút đổi theme.

Header trình xem vẫn giữ đường kẻ của nó. Kiểm tra đường này không tràn sang cột chat.

## 2. Bố cục hội thoại

- Cột nội dung rộng tối đa 720px, căn giữa, đệm ngang 16px. Ô nhập thẳng mép với cột này.
- **Câu hỏi:** bong bóng căn phải, nền `muted`, chữ 16px weight 400, đệm 10px 16px, bo 20px (thêm token `--radius-bubble`), rộng tối đa 80% cột. Không viền, không bóng. Giữ xuống dòng người dùng đã gõ. Chuỗi dài không có dấu cách phải tự xuống dòng.
- **Câu trả lời:** chữ trần trên nền trang, căn trái, hết bề rộng cột, 16px/28px. Không bong bóng, không avatar, không tên "ViHippo".
- **Giải thích** (`explanation`): đoạn văn ngay dưới câu trả lời, 14px, `muted-foreground`.
- Cách nhau: câu hỏi tới câu trả lời 24px, hết một lượt tới câu hỏi kế 40px. Phân tầng chỉ bằng khoảng trắng.
- "Đã hiểu là: …" chuyển xuống phần nguồn đã mở (mục 3), không nằm dưới câu hỏi nữa.
- Với trình đọc màn hình: giữ `article`, thêm nhãn ẩn "Bạn hỏi" và "Trả lời".

## 3. Nguồn

Mặc định gọn, không còn bảng.

- Dưới câu trả lời là một hàng chip, mỗi nguồn được trích một chip: `1  Điều 7, Khoản 4 · QĐ 1052/QĐ-ĐHSPHN2`. Chữ 12px, nền `muted`, bo 8px, không viền, cao tối thiểu 32px (mobile 40px). Tên dài cắt bằng dấu ba chấm, `title` chứa tên đầy đủ. Bấm chip mở trình xem đúng đoạn như hiện nay.
- Nguồn còn hiệu lực: không ghi trạng thái lên chip. Nguồn đã sửa đổi, hết hiệu lực hoặc chưa có hiệu lực: **bắt buộc** hiện icon kèm chữ trên chip bằng `StatusMark`, không được giấu trong tooltip.
- Chip của đoạn đang mở trong trình xem: nền `accent`, chữ `foreground`, `aria-current="true"`.
- Hàng thao tác ngay dưới chip: icon sao chép và nút chữ "5 nguồn". Nút sao chép phải có cả khi `explanation` rỗng (hiện đang mất). Sao chép xong icon đổi thành dấu tích 1,5 giây và báo cho trình đọc màn hình.
- Bấm "5 nguồn" mở danh sách mọi đoạn đã truy xuất tại chỗ: mỗi dòng gồm số, điều khoản, tên văn bản, trạng thái. Không đường kẻ; dòng cao thoáng, hover nền `accent-muted` bo 8px. Đoạn không được trích nằm dưới nhãn nhỏ "Đã truy xuất, không trích dẫn". Đầu danh sách là dòng "Đã hiểu là: …" nếu có.

## 4. Các trạng thái

- **Đang chờ:** bong bóng câu hỏi, bên dưới là một dòng chữ `shimmer-text` với tên bước. Không khung.
- **Từ chối:** viết như câu trả lời thường: "Không đủ căn cứ trong kho văn bản." rồi lời giải thích. Nút "5 đoạn gần nhất" mở danh sách như mục 3, mặc định đóng.
- **Lỗi:** một dòng icon đỏ kèm thông báo, nút "Thử lại" ngay bên dưới (theo quy tắc A3 của tài liệu 19).

## 5. Ô nhập

- Nằm cố định ở đáy, bo 24px (token `--radius-composer`), nền `muted` nhẹ hoặc `background` kèm viền `input` 1px. Đây là khung có viền duy nhất của màn chat.
- Focus: viền đổi sang `foreground`.
- Vùng phía trên ô nhập mờ dần từ trong suốt sang `background`, cao khoảng 24px, để chữ cuộn qua không bị cắt ngang như hiện nay. Lớp mờ không chặn chuột.
- Nút gửi tròn 32px. Bỏ dòng "Enter để gửi…" khỏi màn chat, đưa vào `title` của nút gửi.
- Thanh cuộn nằm sát mép phải của cả vùng chat, không nằm trong cột 720px. Lăn chuột ở khoảng trống hai bên vẫn cuộn được.

## 6. Trang trống

- Khối căn giữa theo chiều dọc, hơi lệch lên trên: tiêu đề "Hỏi kho văn bản" căn giữa, ô nhập ngay dưới, rồi ba câu hỏi mẫu là ba dòng chữ `muted-foreground`, hover nền `accent-muted` bo 8px.
- Cuối khối là một dòng 12px: "250 văn bản, hiệu lực tính đến 21/12/2026" lấy từ API. Bỏ câu giới thiệu dài.
- Vẫn tự focus vào ô nhập. Trên mobile, bàn phím mở lên không che ô nhập.

## 7. Nghiệm thu

- Nhìn ảnh màn chat: ngoài cạnh sidebar, cạnh trình xem và viền ô nhập, không còn đường kẻ nào.
- `rg "screen-line|diagonal-stripes|dot-grid|border-line" chat_ui/src/screens/ChatScreen.tsx chat_ui/src/screens/ChatTurn.tsx chat_ui/src/screens/EmptyChat.tsx chat_ui/src/components/SourceRow.tsx` không ra kết quả.
- Trang Văn bản và trình xem không đổi so với ảnh `outputs/app/ui-check/after-*`, trừ các mục của tài liệu 19.
- Tương phản chữ đạt AA ở cả hai theme, gồm chữ trên bong bóng và trên chip.
- Chạy được hoàn toàn bằng bàn phím: chip, nút nguồn, sao chép, thử lại. Đóng trình xem thì focus về đúng chip vừa bấm.
- Chụp sáng, tối 1440×900 và mobile 375×812: trang trống, hội thoại ba lượt, câu hỏi dài nhiều dòng, nguồn đang mở, nguồn đã sửa đổi, chat cạnh trình xem, từ chối, lỗi, đang chờ. Lưu `outputs/app/ui-check/chat-v3-*.png`.
- Typecheck, test UI, build, pytest và ruff đạt.
