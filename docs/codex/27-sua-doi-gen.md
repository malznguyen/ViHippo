# Sửa lỗi mất văn bản khi thử lại sau sự cố lúc đổi gen

Orch đã kiểm tài liệu 26: cả 7 mục đạt. Còn một lỗi, có ở cả job xóa lẫn job lập chỉ mục. Hiếm nhưng làm mất dữ liệu mà không báo.

Ràng buộc như tài liệu 26. Chỉ sửa `vihippo/chat/` và `tests/test_chat_*`.

## Lỗi

`_promote` làm ba bước: đổi tên corpus, đổi tên index, ghi `current.json`. Thư mục đích đã tồn tại thì nó bỏ qua bước đổi tên.

Cách tái hiện:

1. Job J (gen-0003) bị dừng trong `_promote`, sau bước đổi tên đầu tiên hoặc thứ hai, trước khi ghi `current.json`. Trên đĩa có `corpus/gen-0003` và có thể cả `index/gen-0003`, nhưng `current.json` vẫn trỏ gen cũ.
2. Người dùng thêm văn bản B, thành công ở gen-0004.
3. Người dùng bấm thử lại J. Job chép lại từ gen-0004 (có B), rồi `_promote` bỏ qua thư mục đích đã có và trỏ `current.json` về gen-0003 cũ.

Kết quả: job `succeeded`, B biến mất khỏi kho. Dừng ở giữa hai lần đổi tên thì với job xóa, B còn trong chỉ mục nhưng không còn trong kho, nên hai bên lệch nhau. Orch đã tái hiện cả bốn trường hợp: xóa và lập chỉ mục, mỗi loại hai điểm dừng.

## Sửa

- `_promote` không bao giờ được dùng lại thư mục đích có sẵn. Thư mục `gen-XXXX` không phải gen hiện tại mà mang đúng số gen của job đang chạy là phần dở của lần trước.
- Cách gợi ý: đầu job, nếu `index_final` hoặc `corpus_final` đã tồn tại và không phải gen hiện tại thì cấp gen mới bằng `next_generation`, cập nhật `jobs.generation`, rồi bỏ phần dở cũ. Trong `_promote`, đích đã tồn tại thì báo `JobFailed`, không ghi `current.json`.
- Job lập chỉ mục: không trả tiền lại cho phần OpenIE đã trích xuất nếu còn dùng được, như `_rebase` đang làm. Nếu phần đó nằm trong `index/gen-XXXX` dở thì chuyển sang trước khi bỏ.
- Không bao giờ xóa gen hiện tại.
- Gen dở của một lần xóa bị dừng rồi hủy cũng phải được dọn, không để nằm lại trên đĩa.

## Test

Với engine thật và AI giả, đủ bốn trường hợp ở trên. Sau khi thử lại:

- Job `succeeded`, B còn trong kho **và** trong chỉ mục, mở lại engine được.
- Job xóa: văn bản A không còn. Job lập chỉ mục: văn bản A có mặt, và không gọi LLM lại cho đoạn đã trích xuất xong.
- Không còn gen dở.

Thêm một trường hợp không có B: dừng trong `_promote` rồi thử lại ngay thì vẫn thành công.

Test phải thất bại trước khi sửa. Pytest và ruff đạt. Báo cáo rồi dừng.
