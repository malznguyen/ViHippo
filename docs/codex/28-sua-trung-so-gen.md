# Sửa lỗi hai job trùng số gen

Orch đã kiểm tài liệu 27: đạt, kịch bản sập máy riêng của orch cũng qua. Còn một lỗi cùng họ, có từ trước, dễ gặp hơn nhiều vì chỉ cần thiếu RAM.

Ràng buộc như tài liệu 27. Chỉ sửa `vihippo/chat/` và `tests/test_chat_*`.

## Lỗi

`next_generation` chỉ nhìn thư mục trên đĩa. Job dừng trước khi chép (thiếu RAM, thiếu ổ đĩa, không mở được tiến trình) không để lại thư mục nào, nên số gen của nó được cấp lại cho job khác.

Cách tái hiện, không cần sập máy:

1. Xóa văn bản A. Máy thiếu RAM, job J `failed`, giữ `generation = gen-0003`, trên đĩa chưa có gì.
2. Thêm văn bản B. `next_generation` cũng trả gen-0003. B thành công, `current.json` trỏ gen-0003.
3. Đủ RAM, bấm thử lại xóa A. Route dùng lại J với gen-0003 và đặt `running`.
4. Giao diện hỏi `/api/status`. `reconcile_jobs` thấy J đang chạy và `J.generation == current_generation()` nên chốt `succeeded`.

Kết quả orch đo được:

| Job thử lại | Hậu quả |
|---|---|
| Xóa A | Báo đã xóa, upload thành `deleted`, `uploads/<id>/` bị xóa, nhưng **A vẫn trong kho và vẫn được dùng để trả lời**. Xóa lại thì 404 |
| Lập chỉ mục A | Báo thành công, nhưng **A không có trong kho**. Lập lại thì 409 |

Cùng gốc (đọc code): nếu tiến trình con chạy trước lần hỏi trạng thái thì `_rebase` báo `STALE_CURRENT`, và thử lại bao nhiêu lần cũng vậy.

Thêm nữa, `cancel_generation` nay xóa cả thư mục `gen-XXXX` đã hoàn chỉnh. Nếu số đó thuộc job khác đã thành công thì hủy J sẽ xóa nhầm gen của job kia.

## Sửa

1. **Số gen không được cấp lại.** `next_generation` tính cả số gen trong bảng `jobs`, mọi trạng thái, không chỉ thư mục trên đĩa.
2. **Thử lại phải kiểm tra số gen cũ.** Trong route xóa và route lập chỉ mục, nếu gen của job cũ là gen hiện tại, hoặc thuộc một job khác, thì cấp số mới trước khi đặt `running`. Việc này xử lý cả DB đã lỡ có số trùng.
3. **`reconcile_jobs` không được suy ra thành công chỉ từ số gen.** Ghi `job_id` vào `current.json` lúc `_write_current`, và chỉ chốt `succeeded` khi `job_id` khớp. `current.json` cũ không có trường này vẫn phải đọc được, và không được coi là khớp.
4. **`cancel_generation` không xóa gen của job khác.** Chỉ xóa thư mục hoàn chỉnh khi chắc nó là phần dở của chính job này.

## Test

Mỗi trường hợp đi qua API thật (`POST /api/documents/delete`, `POST /api/uploads/{id}/index`, `GET /api/status`), với tiến trình con giả còn sống:

- Job J thiếu RAM, thêm B, thử lại J, gọi `/api/status`: J vẫn `running`, chưa bị chốt. Làm cho cả xóa và lập chỉ mục.
- Chạy tiếp J bằng engine thật và AI giả: xóa thì A mất, B còn; lập chỉ mục thì có cả A và B. Kho và chỉ mục khớp, mở lại engine được.
- DB có sẵn hai job trùng số gen: thử lại vẫn đúng.
- Job J trùng số với gen của B, có thêm C làm gen hiện tại, hủy J: gen của B còn nguyên.
- Tiến trình chết ngay sau `_write_current`: vẫn được chốt `succeeded` và dọn như tài liệu 26 mục 2.
- `current.json` không có `job_id` vẫn mở app được.

Test phải thất bại trước khi sửa. Pytest và ruff đạt. Báo cáo rồi dừng.
