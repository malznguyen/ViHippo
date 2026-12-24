# Sửa Giai đoạn 3 trước khi lập chỉ mục thật

Orch đã chạy job cỡ thật trên bản chép tạm, với AI giả và mạng bị chặn: 4 đoạn mới, 161 giây, bộ nhớ cao nhất 3.951 MB, vector cũ khớp từng bit, đoạn mới có trong chỉ mục. Giao diện đạt. Các lỗi dưới đây đều **đã tái hiện**, trừ mục 6 và 7 là đọc code.

Ràng buộc như tài liệu 23: không gọi Azure, không đụng `outputs/app/current.json`, `outputs/app/index`, `outputs/app/corpus`, `.env`, `data/`, `outputs/hipporag*`; không sửa `third_party/`, `vihippo/engine.py`, `vihippo/openie.py`, `vihippo/corpus.py`, `scripts/`; không commit.

## 1. Thử lại sau lỗi trích xuất không bao giờ thành công

Tái hiện: LLM giả lỗi ở 1 trong 4 đoạn, job `failed`. LLM hoạt động lại, bấm "Thử lại": `failed` y như cũ, LLM được gọi 0 lần.

Nguyên nhân: `pre_openie` vẫn ghi đoạn lỗi vào `openie_state.json` với danh sách rỗng, nên lần sau coi như đã xong. `openie_failures.json` còn mục lỗi nên job luôn bị chặn.

**Không được chỉ xóa file lỗi.** Orch đã thử: job báo thành công, nhưng đoạn lỗi vào chỉ mục mà không có thực thể hay bộ ba nào.

- Khi thử lại, trước khi dựng engine: bỏ đúng các đoạn có trong `openie_failures.json` khỏi `openie_state.json` và `openie_results_*.json` của bản `.partial`, rồi dọn danh sách lỗi. Ghi file nguyên tử. Giữ nguyên `provenance` và mọi đoạn khác.
- Chỉ được bỏ đoạn thuộc lần tải lên này. Danh sách lỗi có đoạn khác thì dừng và báo.
- Đoạn đã xong không được gọi lại LLM.
- Test qua `ViHippoRAG` thật như `test_chat_index_real.py`: lỗi 1 đoạn, thử lại, thành công; đếm số lần gọi LLM; đoạn từng lỗi có thực thể và bộ ba.

## 2. Thử lại có thể làm mất văn bản đã lập chỉ mục

Tái hiện: A lỗi, giữ `gen-0002.partial` sao từ gen-0001. B thành công, thành gen-0003. Thử lại A: `current.json` quay về gen-0002 và B biến mất.

- Ghi gen gốc vào bản `.partial`. Khi thử lại mà gen gốc khác gen hiện tại thì tạo bản sao mới từ gen hiện tại, với số gen mới lớn hơn mọi gen trên đĩa.
- Không mất tiền đã trả: chuyển kết quả OpenIE của các đoạn mới đã xong từ bản dở cũ sang bản mới, sau khi `provenance` hai bên khớp. Chỉ xóa bản dở cũ sau khi chuyển xong.
- Ngay trước khi đổi `current.json`, kiểm tra gen hiện tại vẫn là gen gốc. Khác thì dừng.
- Test đúng kịch bản trên: cuối cùng có cả A và B.

## 3. Bản xem trước cũ không được kiểm tra lại

Tái hiện: xem trước hai file cùng số hiệu 77/QĐ-TN, cả hai đều được phép. Lập chỉ mục A rồi B: cả hai thành công, toàn bộ pid của A bị đổi, trích dẫn đã lưu bị hỏng.

- `POST .../index` phải chạy lại `build_preview` trên kho hiện tại nếu gen đã đổi so với lúc xem trước. Lưu tên gen trong preview.
- Bị từ chối thì trả 409 kèm bản xem trước mới. Số đoạn, chi phí hoặc `status_changes` đổi thì cũng trả 409 để người dùng xem lại.
- Trong job, sau khi ghép kho và **trước khi gọi LLM**, kiểm tra lại pid và content của mọi đoạn cũ.

## 4. Hủy có thể tắt nhầm chương trình khác

Tái hiện: job `failed` có pid đã được Windows cấp cho tiến trình khác. Bấm "Hủy" thì tiến trình đó bị tắt.

- Chỉ tắt tiến trình khi job đang `running`, **và** thời điểm tạo tiến trình khớp giá trị đã lưu lúc spawn (`GetProcessTimes`). Không khớp thì coi như đã chết.
- Dùng cùng kiểm tra đó trong `reconcile_jobs`, nếu không job chết có thể bị coi là đang chạy mãi. `pid_alive` cũng phải kiểm tra tiến trình đã thoát hay chưa.
- Job kết thúc thì xóa pid.
- Sau khi tắt, chờ tiến trình thoát hẳn rồi mới xóa `.partial`, vì Windows còn giữ file. Xóa chưa được thì thử lại trong vài giây, sau đó báo lỗi rõ ràng, không trả 500.

## 5. Tải lên làm cả server đứng

Đo với kho thật: mỗi lần tải lên, mọi request khác bị chặn 4 đến 7 giây; giới hạn chuyển đổi là 60 giây nên có thể đứng tới một phút. `create_upload` là `async` nhưng chạy `convert_file` và `build_preview` trực tiếp.

- Đưa phần nặng vào threadpool. `start_index` cũng không được giữ event loop.
- Đọc file theo khối và dừng ngay khi vượt 20 MB, không đọc hết vào RAM rồi mới kiểm tra.
- `build_preview` dựng lại tập nội dung cũ cho **từng** đoạn. Dựng một lần. Mục tiêu: DOCX nhỏ dưới 3 giây với kho 250 văn bản.
- Test: trong lúc chuyển đổi bị làm chậm 2 giây, `GET /api/conversations` trả về dưới 0,5 giây.

## 6. Dọn gen cũ lỗi thì job báo sai

`_prune_old_indexes` chạy sau khi đã đổi `current.json`. Nếu xóa lỗi, job ghi `failed` và nói chỉ mục cũ vẫn dùng, trong khi app đã sang gen mới. Đổi gen xong là `succeeded`; dọn lỗi chỉ ghi log.

Tiến trình chết đúng giữa lúc đổi `current.json` và lúc ghi trạng thái: `reconcile_jobs` thấy `current.json` đã trỏ tới gen của job thì ghi `succeeded`, không phải `interrupted`.

## 7. Bỏ móc test khỏi code thật

`_execute_with_store` có nhánh `progress["hold"]` ngủ 30 giây chỉ để test. Bỏ đi, test tự tạo tiến trình của nó.

## 8. Xem trước với file thật

Báo cáo nói `data/corpus_raw` không có PDF hay DOCX. Thực tế có 292 PDF và 3 DOCX trong các thư mục con (cần tìm đệ quy). Chạy xem trước ít nhất 5 PDF và 3 DOCX, chỉ đọc, dữ liệu app ở thư mục tạm. Báo kết quả từng file và thời gian.

## Nghiệm thu

- Mỗi mục 1 đến 7 có test thất bại với code cũ và đạt với code mới, trừ mục 7.
- Pytest, ruff, typecheck, test UI, build đạt.
- Tắt server tạm ở cổng 8770 do lượt trước mở.
- Báo cáo từng mục rồi dừng.
