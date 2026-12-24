# Xóa văn bản đã tải lên

Người dùng xóa được văn bản **do mình tải lên và đã lập chỉ mục**. 250 văn bản gốc của kho không có nút xóa và API phải từ chối.

Ràng buộc như tài liệu 23 và 24: không gọi Azure, không đụng dữ liệu thật trong `outputs/app/`, `.env`, `data/`, `outputs/hipporag*`; không sửa `third_party/`, `vihippo/engine.py`, `vihippo/openie.py`, `vihippo/corpus.py`, `scripts/`; không commit. `outputs/app/index/gen-0001` chỉ được đọc hoặc chép ra thư mục tạm.

## 1. Quy tắc

- Đơn vị xóa là **một lần tải lên**. Một file có thể chứa nhiều văn bản (quyết định và quy chế kèm theo); xóa thì xóa hết, và hộp xác nhận phải liệt kê đủ.
- Xóa là một job như lập chỉ mục: chép gen hiện tại sang bản `.partial`, sửa trên bản chép, kiểm tra, rồi mới đổi `current.json`. Lỗi ở bất kỳ bước nào trước đó thì gen cũ vẫn dùng được.
- Dùng chung khóa, unique index "tối đa một job running", kiểm tra RAM và ổ đĩa, cách kiểm tra pid, hủy và `reconcile_jobs` hiện có. Thêm cột `kind` cho bảng `jobs`: `index` (mặc định cho dòng cũ) hoặc `delete`.
- Xóa không gọi LLM hay embedding và không tốn tiền. Trong job xóa, thay các hàm gọi mạng của engine bằng hàm báo lỗi để bảo đảm điều đó.

## 2. Sửa chỉ mục: có bẫy, đọc kỹ

Thư viện có `HippoRAG.delete(docs)`. **Gọi `engine.delete(...)` trực tiếp trên `ViHippoRAG` sẽ làm hỏng chỉ mục.** Orch đã thử trên bản chép cỡ thật:

| Cách | Kết quả |
|---|---|
| Gọi thẳng `engine.delete()` | Hàm chạy xong không báo lỗi, nhưng mở lại thì `StateConsistencyError: expected 35061, got 35564` |
| Gỡ các nút văn bản rồi mới gọi | Mở lại được, nhưng file đồ thị dư 10 cạnh `sua_doi`/`bai_bo` nối thẳng hai đoạn |

Nguyên nhân: `delete()` gọi `prepare_retrieval_objects()`. Bản của `ViHippoRAG` gắn thêm lớp văn bản tạm vào `self.graph` (nút `doc::`, cạnh thuộc văn bản, cạnh quan hệ), rồi `delete()` lưu luôn đồ thị đó xuống đĩa.

Hướng nên dùng: gọi thẳng bản của lớp cha, để lớp văn bản không bao giờ được gắn vào. Hướng này orch **chưa chạy thử**, nên phải chứng minh bằng test ở mục 6.

```python
HippoRAG.prepare_retrieval_objects(engine)   # không phải engine.prepare_retrieval_objects()
HippoRAG.delete(engine, contents)            # ready_to_retrieve đã True nên không gọi lại bản con
```

Trước khi lưu, kiểm tra đồ thị không có nút nào tên bắt đầu bằng `doc::`.

Thêm nữa:

- `LeanEmbeddingStore.delete` đang từ chối và `AppendEmbeddingStore` thừa hưởng điều đó. Viết lớp riêng cho job xóa: lọc parquet theo lô 512 dòng sang file tạm, `os.replace`, rồi nạp lại khóa. Giữ thứ tự và từng bit của các dòng còn lại. Không nạp toàn bộ vector để ghi lại. Lớp dùng cho chat vẫn chỉ đọc.
- Danh sách `contents` cần xóa = nội dung các đoạn của lần tải lên này **trừ** nội dung còn xuất hiện ở văn bản khác. Chỉ mục khóa theo nội dung nên hai văn bản có thể dùng chung một đoạn.
- Thực thể và bộ ba dùng chung với văn bản khác phải được giữ.

## 3. Kho văn bản

- Kho mới = kho hiện tại bỏ các file `upload-<id>__*.txt`. So khớp theo đúng id, không theo chuỗi con.
- Trước khi sửa chỉ mục, nạp lại kho mới và kiểm tra mọi đoạn còn lại giữ nguyên pid và content. Có pid đổi thì dừng, giữ gen cũ.
- Nếu văn bản bị xóa từng sửa đổi hoặc thay thế văn bản khác thì trạng thái văn bản kia sẽ đổi lại (ví dụ từ "Đã sửa đổi" về "Còn hiệu lực"). Đây là hành vi đúng. Phải báo trước cho người dùng, xem mục 5.

## 4. Kiểm tra trước khi đổi gen

`vectors_match` hiện chỉ đúng cho việc nối thêm. Job xóa cần kiểm tra riêng, đọc theo lô:

- Với cả ba kho vector: bản mới là dãy con của bản cũ, đúng thứ tự, từng bit khớp.
- Tập khóa đoạn của bản mới bằng đúng tập khóa cũ trừ `contents` đã xóa.
- Tạo engine mới từ bản đã sửa với kho mới, chạy `prepare_retrieval_objects()` của `ViHippoRAG` (thư viện tự so đồ thị, vector và OpenIE), rồi đóng. Không được lưu gì sau bước này. Đóng engine cũ trước khi mở engine mới để không nhân đôi RAM.

Sau khi đổi `current.json`, job là `succeeded`. Rồi dọn, lỗi dọn không được đổi trạng thái job:

- Xóa thư mục `uploads/<id>/` (file gốc, phần đã tách). Đặt trạng thái upload là `deleted`, giữ dòng trong DB.
- Xóa các gen cũ, cả `index` và `corpus`, có chứa file `upload-<id>__*`. Không xóa gen hiện tại, không xóa `gen-0001`.
- Không dọn được thì ghi lại và thử lại lúc app khởi động.

Tải lại đúng file đó sau khi xóa phải được, như file mới.

## 5. API và giao diện

- `GET /api/documents/{id}/delete-preview`: danh sách văn bản cùng file, số đoạn, các văn bản khác sẽ đổi trạng thái (dùng lại `_status_changes` hoặc phần tương đương). Chỉ đọc kho.
- `POST /api/documents/{id}/delete`: tạo job. 403 với văn bản gốc, 404 nếu không có, 409 nếu đang có job khác. `id` chứa dấu `/`, làm theo đúng cách các route văn bản hiện có.
- Hai đường này và `start_index` không được giữ event loop.
- Chat tạm dừng trong lúc xóa, với chữ đúng việc: "Đang xóa văn bản. Chat tạm dừng cho đến khi xong."

Giao diện theo Lined, dùng lại component đang có:

- Nút **"Xóa văn bản"** chỉ ở màn xem văn bản, chỉ với văn bản tải lên. Không đặt trên dòng danh sách, không dùng màu nổi khi chưa bấm.
- Bấm thì mở hộp xác nhận. Nội dung: tên các văn bản sẽ xóa, số đoạn, các văn bản sẽ đổi trạng thái nếu có, và câu: "Không hoàn tác được. Muốn dùng lại thì phải tải lên và trả chi phí lập chỉ mục lần nữa. Câu trả lời cũ vẫn giữ đoạn đã trích."
- Nút trong hộp: "Xóa văn bản" và "Giữ lại". Focus ban đầu ở "Giữ lại", Esc để đóng, focus trả về nút đã mở.
- Trong lúc xóa hiện các bước: sao chép, xóa khỏi chỉ mục, kiểm tra. Xong thì về danh sách và báo "Đã xóa văn bản". Lỗi thì nói lý do, rằng văn bản vẫn còn, và có nút thử lại.
- Mở nguồn trích của văn bản đã xóa từ cuộc trò chuyện cũ: hiện "Văn bản này đã bị xóa khỏi kho." cùng đoạn trích đã lưu trong câu trả lời. Không hiện lỗi 404 thô.

## 6. Test

Trên chỉ mục nhỏ, dùng `ViHippoRAG` thật và AI giả như `test_chat_index_real.py`:

1. **Thêm rồi xóa phải về đúng ban đầu.** So với chỉ mục trước khi thêm: ba kho vector (thứ tự và từng bit), `openie_state` , `chunk_metadata`, tập nút, tập cạnh cùng thuộc tính. Kho thử phải có ít nhất một cặp văn bản sửa đổi nhau ở mức khoản, nếu không test sẽ không bắt được lỗi 10 cạnh dư.
2. Test 1 phải thất bại khi thay bằng `engine.delete()` gọi thẳng. Nêu kết quả này trong báo cáo.
3. Văn bản bị xóa dùng chung thực thể, bộ ba và một đoạn trùng nội dung với văn bản khác: phần chung còn nguyên.
4. Thêm A, thêm B, xóa A: B còn, truy xuất được. Rồi tải lại A được.
5. Xóa văn bản đã sửa đổi văn bản khác: trạng thái văn bản kia đổi lại, và khớp với bản xem trước.
6. Lỗi giữa chừng, hủy, tiến trình chết: gen cũ còn dùng được, văn bản còn nguyên, thử lại được.
7. Từ chối văn bản gốc (403), hai lệnh cùng lúc chỉ chạy một, đếm số lần gọi LLM và embedding bằng 0.

Rồi thử **một lần cỡ thật**: chép `outputs/app/index/gen-0001` ra thư mục tạm, chặn mạng, thêm một văn bản bằng AI giả, xóa nó, so với gen-0001 như test 1. Báo thời gian và bộ nhớ cao nhất. Mốc của orch: nạp 39 giây, xóa thêm 44 giây. Xóa bản tạm khi xong.

Pytest, ruff, typecheck, test UI, build đạt. Ảnh sáng và tối, 375 và 1440: nút xóa, hộp xác nhận, đang xóa, nguồn trích của văn bản đã xóa.

Báo cáo từng mục rồi dừng.
