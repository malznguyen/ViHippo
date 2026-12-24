# Giảm RAM khi nạp chỉ mục cho app chat

Việc nhỏ, làm trước Giai đoạn 3. Mọi ràng buộc ở mục 2 của `17-app-chat-lined.md` vẫn áp dụng.

## Ràng buộc của lượt này

- Không gọi Azure. Không chạy bootstrap. Không commit, không push.
- Không sửa hay xóa `.env`, `outputs/app/current.json`, `outputs/app/index/gen-0001`, `outputs/app/corpus/gen-0001`.
- Không sửa `third_party/`, `vihippo/engine.py`, `vihippo/web/`, `vihippo/eval/`. Thay đổi chỉ áp dụng cho app chat, để kết quả nghiên cứu không bị ảnh hưởng.
- Test dùng thư mục tạm và parquet nhỏ tự tạo, không nạp chỉ mục thật. Orch sẽ tự đo trên chỉ mục thật.
- Khi chạy app để kiểm tra, luôn bật `VIHIPPO_CHAT_FAKE=1`.

## Nguyên nhân, đã đo

Chỉ mục có 101.125 vector 3.072 chiều, bằng khoảng 1,2 GB float32. `EmbeddingStore` của thư viện đọc cả file qua pandas, giữ vector trong kho, rồi `get_embeddings` và `prepare_retrieval_objects` chép thêm nhiều lần.

| | Bộ nhớ cấp phát cao nhất | Sau khi nạp |
|---|---|---|
| Hiện tại | 8.363 MB | 7.688 MB |
| Bản nháp bên dưới | khoảng 3.090 MB | 2.417 MB |

Hai bản cho cùng ma trận vector, khóa, cạnh, trọng số và thứ tự xếp hạng, so bằng SHA-256. Điểm PPR lệch cỡ 1e-16, nhưng prpack tự lệch mức đó khi chạy lại trên cùng đồ thị.

## Việc cần làm

### 1. `vihippo/chat/lean_store.py`

Lớp con của `hipporag.embedding_store.EmbeddingStore`, chỉ đọc. Bản nháp orch đã đo:

```python
class LeanEmbeddingStore(EmbeddingStore):
    def _load_data(self):
        table = pq.read_table(self.filename, columns=["hash_id", "content"])
        # dựng hash_ids, texts, hash_id_to_idx, hash_id_to_row,
        # hash_id_to_text, text_to_hash_id như lớp gốc

    def get_embeddings(self, hash_ids, dtype=np.float32):
        # cấp phát sẵn một ma trận (số dòng, số chiều) float32
        # đọc bằng ParquetFile(pre_buffer=False, buffer_size=1 << 20)
        # .iter_batches(batch_size=512, columns=["embedding"], use_threads=False)
        # ghi từng lô vào ma trận, không qua pandas
        # hash_ids trùng self.hash_ids thì trả thẳng ma trận
```

Yêu cầu:

- Kho không giữ vector sau khi trả về. Đọc `self.embeddings` thì báo lỗi rõ ràng, không trả danh sách rỗng.
- Giữ các kiểm tra của lớp gốc: trùng hash ID, vector không hữu hạn, số dòng sai, số chiều không đều giữa các dòng. Dùng `raise ValueError`, không dùng `assert`. Kiểm tra số chiều bằng offset của cột list, không chỉ dựa vào `reshape`.
- Trả đúng thứ tự `hash_ids` được yêu cầu, kể cả khi là tập con hoặc bị đảo. Tập con nhỏ thì không cấp phát ma trận đầy đủ.
- `get_embedding` cho một ID vẫn chạy. Tôn trọng `dtype`.
- File không tồn tại: báo thiếu chỉ mục, không tạo thư mục hay file mới.
- `insert_strings`, `delete`, `_upsert`, `_save_data` ném lỗi "chỉ đọc" và không đụng file.
- Đóng file parquet kể cả khi lỗi. Trên Windows, file còn mở sẽ chặn việc thay thế ở Giai đoạn 3.

### 2. Gắn vào `RealService._default_engine`

Thư viện gọi hàm `get_embedding_store` ở cấp module trong constructor. Viết context manager thay hàm đó **chỉ trong lúc dựng engine**, và trả lại hàm gốc trong `finally`.

- `hipporag.HippoRAG` là tên lớp, che mất module. Lấy module bằng `sys.modules["hipporag.HippoRAG"]`.
- Chỉ thay với kho `parquet`; loại khác gọi hàm gốc.
- Dùng khóa để hai lần dựng engine không chồng lên nhau.

### 3. Giai đoạn 3 cần nhớ

Lập chỉ mục phải dùng kho gốc, vì kho này chỉ đọc. Đừng làm phần đó trong lượt này, chỉ ghi một dòng ở docstring.

## Nghiệm thu

Test với parquet nhỏ, so trực tiếp với `EmbeddingStore` gốc:

1. `get_embeddings` bằng nhau từng bit: đủ dòng, tập con, đảo thứ tự, danh sách rỗng, file nhiều row group.
2. Các bảng tra ID và văn bản giống kho gốc.
3. Từng loại dữ liệu hỏng đều ném `ValueError`.
4. Bốn hàm ghi đều bị từ chối, SHA-256 của file không đổi.
5. Sau khi đọc, kể cả khi lỗi, đổi tên được file parquet.
6. Hàm gốc của module được trả lại, cả khi dựng engine thành công lẫn khi lỗi.
7. `_default_engine` thật sự dùng `LeanEmbeddingStore`.

Pytest và ruff đạt. Báo cáo từng mục rồi dừng. Orch sẽ đo lại trên chỉ mục thật; mức đạt là cao nhất dưới 3.500 MB và mọi SHA-256 của vector, khóa, cạnh khớp bản gốc.
