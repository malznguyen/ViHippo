# Sửa chức năng xóa văn bản

Orch đã kiểm bản làm theo tài liệu 25. Đường xóa bình thường chạy đúng: trên bản chép cỡ thật, thêm rồi xóa cho lại đúng gen-0001 (ba kho vector từng bit, OpenIE, metadata, 35.061 nút, 215.283 cạnh), 127 giây, đỉnh 3.071 MB. Đừng làm hỏng phần này. Các lỗi dưới đây đều đã tái hiện được, trừ chỗ ghi "đọc code".

Ràng buộc giữ nguyên như tài liệu 25: không gọi Azure, không đụng dữ liệu thật trong `outputs/app/`, `.env`, `data/`, `outputs/hipporag*`; không sửa `third_party/`, `vihippo/engine.py`, `vihippo/openie.py`, `vihippo/corpus.py`, `scripts/`; không commit.

Với mỗi lỗi ở mục 1 đến 5: viết test trước, thấy nó thất bại, rồi mới sửa.

## 1. Xóa lỗi giữa chừng thì thử lại không bao giờ được

`HippoRAG.delete` ghi lần lượt: OpenIE, vector thực thể, vector bộ ba, vector đoạn, metadata, đồ thị. Nếu dừng ở giữa, `gen-XXXX.partial` ở trạng thái dở dang. `_ensure_delete_copy` thấy `copy.done` nên dùng lại bản đó, và mọi lần thử lại đều dừng với `StateConsistencyError`. Orch cắt ở năm điểm (thực thể, bộ ba, đoạn, metadata, đồ thị), cả năm đều thử lại hai lần vẫn lỗi.

Sửa: bản `.partial` đã bắt đầu bị sửa thì không được dùng lại. Cách đơn giản nhất là job xóa luôn chép lại từ gen hiện tại, vì xóa không có phần kết quả tốn tiền nào cần giữ. `copy.done` của job lập chỉ mục giữ nguyên cách làm cũ.

Test hiện có không bắt được vì runner giả báo lỗi trước khi sửa gì. Test mới phải cắt ở cả năm điểm trên với engine thật và AI giả, thử lại một lần phải `succeeded`, và chỉ mục khớp bản trước khi thêm.

## 2. Tiến trình chết ngay sau khi đổi `current.json` thì không dọn

`reconcile_jobs` đặt job là `succeeded` rồi thôi. Trạng thái upload không thành `deleted`, nên `retry_delete_cleanup` bỏ qua. File gốc trong `uploads/<id>/` và gen cũ chứa văn bản nằm lại trên đĩa mãi, dù giao diện báo đã xóa.

Sửa: khi `reconcile_jobs` chốt một job `delete` là `succeeded`, đặt upload là `deleted` để lần dọn sau xử lý. Test: dừng tiến trình giữa `_write_current` và `_settle`, gọi `reconcile_jobs` rồi `retry_delete_cleanup`, kiểm tra upload là `deleted`, `uploads/<id>/` và gen cũ không còn.

## 3. Ghi log sau khi dọn làm thư mục `uploads/<id>/` sống lại

`_execute_delete` gọi `finish_delete_cleanup` rồi mới `write_log(ctx.log_path, "xong")`. Thư mục vừa xóa được tạo lại, bên trong có `job.log`. Ghi "xong" trước khi dọn; lỗi dọn thì ghi vào `delete-cleanup.log` ở gốc app. Test: sau khi xóa xong, `uploads/<id>` không tồn tại, không cần chờ lần dọn sau.

## 4. API tải lên làm mồ côi văn bản đã lập chỉ mục

`DELETE /api/uploads/{id}` chỉ xét job mới nhất. Văn bản đã lập chỉ mục, xóa bị lỗi hoặc bị hủy, thì job mới nhất là `delete` ở trạng thái `failed`, `interrupted` hoặc `cancelled`. Route này trả 200 và xóa dòng upload cùng file gốc. Văn bản vẫn nằm trong kho và vẫn được dùng để trả lời, nhưng "Xóa văn bản" trả 404 vĩnh viễn.

Sửa: chặn 409 dựa trên việc kho hiện tại có file `upload-<id>__*` hay không, không dựa trên job mới nhất.

Cùng nguyên nhân (đọc code): `_start_index` có thể dùng lại job `delete` bị lỗi như job lập chỉ mục, vì nó chỉ xét `status in REUSABLE`. Chỉ được dùng lại job có `kind == "index"`. Màn `/uploads/<id>` cũng đang hiểu job `delete` là job lập chỉ mục: khi job mới nhất là `delete` thì không hiện nút "Thử lại" lập chỉ mục hay "Đã lập chỉ mục xong".

## 5. Danh sách vẫn hiện văn bản vừa xóa

Sau khi xóa xong, app báo "Đã xóa văn bản" và thanh bên đếm 2, nhưng danh sách vẫn ghi 3 và vẫn có dòng của văn bản đã xóa. Chờ 8 giây vẫn vậy. Bấm vào thì ra "Không tìm thấy văn bản."

`DocumentsScreen` không nạp lại khi xóa xong, và `hasUploads` cũng chỉ nạp một lần. Sửa để cả hai nạp lại sau khi xóa.

## 6. Giao diện còn lại

- **Hộp xác nhận tràn màn hình.** Ở 375×812 với 40 thay đổi trạng thái, hộp cao từ -518 đến 1330 và hai nút nằm ngoài màn hình, không cuộn tới được. Giới hạn chiều cao, cho phần danh sách cuộn, tiêu đề và hai nút luôn thấy.
- **Không biết đoạn nào đổi.** Mỗi dòng chỉ có tên văn bản, nên nhiều đoạn của cùng văn bản hiện ra y hệt nhau. API đã trả `label`; hiện thêm nó, ví dụ "Quy chế đào tạo, Điều 1, Khoản 1: Đã sửa đổi → Còn hiệu lực".
- **Tab chạy ra ngoài hộp.** Bấm Tab hai lần từ "Giữ lại" là focus nhảy về logo phía sau. Giữ focus trong hộp khi hộp đang mở.
- **Nguồn trích đã xóa mất sau khi tải lại trang.** Bấm trích dẫn thì đúng, nhưng F5 thì về "Không tìm thấy văn bản." vì `deletedSource` chỉ nằm trong state. Lấy lại nguồn từ cuộc trò chuyện đang mở theo `doc_id` và `pid`.
- **Tải lại trang khi đang xóa** (đọc code): mất dòng tiến độ vì `jobId` chỉ nằm trong state. Dùng `job_id`, `job_kind`, `job_progress` mà `/api/status` đã trả để theo dõi tiếp.

## 7. Test cỡ thật làm cạn RAM

`tests/test_chat_delete_real_size.py` tự chạy mỗi khi gõ `pytest`. `_compare` gọi `list(_rows(...))` nên biến toàn bộ vector thành số Python. Orch đo được 9,3 GB, RAM trống còn 237 MB trên máy của người dùng, phải dừng giữa chừng. Nó cũng để lại nhiều GB trong thư mục tạm của pytest.

- So sánh theo lô, bằng byte. `jobs._Cursor` đã làm được việc này.
- Chỉ chạy khi đặt `VIHIPPO_REAL_SIZE=1`; mặc định bỏ qua.
- Dùng RAM trống thật để quyết định có chạy không, đừng báo khống 8 GB. Thiếu 4 GB thì bỏ qua.
- Xóa bản chép trong `finally`, kể cả khi test lỗi.

## Nghiệm thu

Pytest, ruff, typecheck, test UI, build đạt. Chạy test cỡ thật đúng một lần với `VIHIPPO_REAL_SIZE=1`, báo thời gian và bộ nhớ cao nhất. Ảnh sáng và tối, 375 và 1440: hộp xác nhận với danh sách dài, danh sách sau khi xóa, nguồn trích đã xóa sau khi tải lại trang.

Báo cáo từng mục, nêu test nào thất bại trước khi sửa, rồi dừng.
