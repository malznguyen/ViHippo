# Giai đoạn 3: tải tài liệu lên và lập chỉ mục

Tài liệu 22 đã được duyệt: đo trên chỉ mục thật, bộ nhớ cao nhất 3.068 MB, vector, khóa, cạnh và thứ tự xếp hạng khớp bản gốc.

Làm theo mục 5.2, 5.4, 6 (phần Tải lên) và 8 của `17-app-chat-lined.md`. Tài liệu này bổ sung những điểm rút ra sau khi chạy thật. Chỗ nào khác nhau thì theo tài liệu này. Giao diện theo Lined như thư viện văn bản hiện có; màn chat giữ nguyên kiểu không đường kẻ của tài liệu 20.

## Ràng buộc của lượt này

- Không gọi Azure. Không commit, không push. Không gọi subagent.
- Không sửa hay xóa `.env`, `outputs/app/current.json`, `outputs/app/index/gen-0001`, `outputs/app/corpus/gen-0001`, `data/`, `outputs/hipporag*`.
- Không sửa `third_party/`, `vihippo/engine.py`, `vihippo/corpus.py`, `vihippo/web/`, `vihippo/eval/`, `scripts/`.
- Test dùng thư mục tạm và chỉ mục nhỏ tự tạo. App khi kiểm tra luôn bật `VIHIPPO_CHAT_FAKE=1` và `VIHIPPO_APP_DIR` trỏ tới thư mục tạm.
- Job ở chế độ giả không được tạo engine, không đọc key, không gọi mạng.

## 0. Sửa nhỏ trước

`lean_parquet_stores()` đọc `module.get_embedding_store` **trước** khi giữ khóa. Hai lần dựng chồng nhau thì lần sau lưu nhầm hàm đã thay, và hàm gốc không bao giờ được trả lại. Đưa việc đọc hàm gốc vào trong khóa. Test bằng hai thread.

## 1. Kho ghi nối, bắt buộc để không cạn RAM

Theo code của `EmbeddingStore`, `_upsert` nạp lại toàn bộ file trong khi vector cũ còn trong bộ nhớ, rồi dựng DataFrame để ghi cả file. Chỉ riêng việc nạp bằng kho này đã chiếm 8,4 GB trên chỉ mục thật, còn máy có 15,8 GB. Vì vậy tiến trình lập chỉ mục **không dùng kho gốc**.

Viết `AppendEmbeddingStore(LeanEmbeddingStore)`, chỉ dùng trong `index_job`:

- `insert_strings`: tìm nội dung chưa có, gọi `embedding_model.batch_encode` theo lô, kiểm tra vector như lớp gốc, rồi ghi file mới bằng `ParquetWriter`: chép từng lô dòng cũ, nối dòng mới vào cuối, `os.replace` sang tên thật. Không giữ vector cũ trong bộ nhớ.
- Giữ nguyên schema, thứ tự dòng cũ và từng bit của vector cũ. Dòng mới theo đúng thứ tự kho gốc sẽ tạo ra.
- Đóng mọi file trước `os.replace`. Lỗi giữa chừng thì xóa file tạm, file cũ còn nguyên, bảng tra trong bộ nhớ không đổi.
- Số chiều khác kho hiện tại thì ném `ValueError`.
- `delete` vẫn bị từ chối.
- File chưa tồn tại thì báo lỗi, vì app luôn bắt đầu từ bản sao có sẵn.
- Sửa docstring của `lean_store.py`, hiện đang nói phải dùng kho gốc.

Test so với `EmbeddingStore` gốc trên parquet nhỏ: chèn mới, chèn trùng, chèn lẫn cũ và mới, danh sách rỗng. Đọc file kết quả bằng kho gốc phải ra cùng ID, văn bản và vector.

Context manager nhận lớp kho làm tham số: chat dùng `LeanEmbeddingStore`, job dùng `AppendEmbeddingStore`.

## 2. Xem trước

Theo mục 5.4. Lưu ý thêm:

- Kho hiện tại lấy từ `corpus_dir()`, tức `outputs/app/corpus/<gen>`.
- 252 văn bản ngoài kho (`external=True`) chỉ có số hiệu. Tải lên đúng văn bản đó là **hợp lệ** và nên khuyến khích, không coi là trùng.
- Trùng số hiệu với văn bản có nội dung thì từ chối, kèm liên kết mở văn bản đang có.
- Văn bản mới có thể làm văn bản cũ đổi trạng thái hiệu lực. Liệt kê các đoạn cũ bị đổi trạng thái trong bản xem trước, vì đây là thay đổi người dùng cần biết trước khi đồng ý.
- So `pid` và `content` của **mọi** đoạn cũ trước và sau.
- Đếm đoạn **mới** theo nội dung, vì chỉ nội dung chưa có mới tốn tiền.
- Chuyển đổi file chạy ở tiến trình con có giới hạn 60 giây. PDF hỏng hoặc quá nặng không được làm treo server.
- DOCX là file zip: kiểm tra tổng dung lượng sau giải nén, tối đa 200 MB, trước khi mở.
- Đơn giá là hằng số có ghi "ước tính theo đơn giá dùng trong repo", và UI cũng ghi là ước tính.

## 3. Lập chỉ mục

Theo mục 5.4, thêm:

- Trước khi chạy: đóng engine chat, rồi kiểm tra RAM trống ít nhất **4 GB** và ổ trống ít nhất 2 lần dung lượng gen. Thiếu thì dừng trước khi tốn tiền, nói rõ còn bao nhiêu và gợi ý đóng bớt ứng dụng.
- Job chạy ở tiến trình riêng, thoát xong thì hệ điều hành thu hồi hết RAM. Server chỉ nạp lại engine khi có câu hỏi tiếp theo.
- Sao chép sang `gen-XXXX.partial` như bootstrap. Số gen mới lớn hơn mọi gen đang có trên đĩa, kể cả gen dở.
- Không chạy `index_corpus` nếu còn đoạn lỗi OpenIE. Kiểm tra bằng `engine.openie.failures` **và** bằng việc mọi đoạn mới đều có trong `openie_state.json`.
- Trước khi gọi embedding, tính số token thật của thực thể và bộ ba mới. Tổng chi phí ước tính vượt mức người dùng đã duyệt quá 50% thì dừng, trạng thái `needs_confirmation`, hỏi lại.
- Sau khi lập xong: mọi vector cũ trong ba file phải khớp từng bit với gen trước, so theo từng lô; rồi mới `prepare_retrieval_objects()`.
- Chỉ đổi `current.json` sau mọi kiểm tra. Đổi xong thì `Library.reload()`, và phải đọc lại `corpus_dir()`: hiện `Library` chốt đường dẫn kho lúc khởi tạo nên `reload()` vẫn đọc gen cũ.
- "Thử lại" dùng tiếp gen dở của đúng lần tải lên đó, không trả tiền lại cho đoạn đã xong. Hủy lần tải lên thì chỉ xóa đúng thư mục `.partial` của nó.
- Hội thoại cũ vẫn mở được sau khi đổi gen.
- Log của job ghi vào `outputs/app/uploads/<id>/job.log`, không chứa key, endpoint hay nội dung văn bản.

Tiến độ hiển thị theo bước thật: sao chép, trích xuất (n/tổng số đoạn), tạo vector, dựng đồ thị, kiểm tra. Không bịa phần trăm.

## 4. Giao diện

- Nút "Tải lên" ở màn Văn bản, kéo thả được. Trang riêng cho từng lần tải lên: `/uploads/:id`, tải lại trang không mất trạng thái.
- Nút xác nhận ghi rõ số đoạn và chi phí: "Lập chỉ mục 8 đoạn, khoảng 0,05 USD". Ngay trên nút: nội dung sẽ được gửi tới Azure OpenAI, và chat tạm dừng trong lúc đó.
- Đang lập chỉ mục thì ô chat bị khóa kèm lý do và liên kết tới tiến độ.
- Mỗi lý do từ chối có một câu riêng và việc cần làm tiếp.
- Lỗi giữa chừng: nói rõ chỉ mục cũ vẫn dùng được, kèm nút "Thử lại".

## Nghiệm thu

- Test theo mục 8 của tài liệu 17 (Upload, Job, Bảo mật) và các mục trên. Job giả phải kiểm được: thành công, OpenIE lỗi, bị giết giữa chừng, thiếu RAM, vượt chi phí, hai job cùng lúc.
- Test có chỉ mục nhỏ tự tạo với OpenIE và embedding giả, chạy qua `ViHippoRAG` thật, chèn thêm một văn bản, rồi truy xuất ra được đoạn mới. Nếu không làm được mà không gọi mạng thì báo rõ lý do, đừng bỏ qua im lặng.
- Chạy xem trước với ít nhất 1 PDF và 1 DOCX thật trong `data/corpus_raw` nếu có, chỉ đọc.
- Trình duyệt ở 1440×900 và 375×812, sáng và tối, ảnh lưu vào `outputs/app/ui-check/`.
- Pytest, ruff, typecheck, test UI, build đạt.

Báo cáo từng mục, điểm nào khác tài liệu và lý do, rồi dừng. Lần lập chỉ mục thật đầu tiên (một văn bản dưới 10 đoạn) do orch xin phép người dùng.
