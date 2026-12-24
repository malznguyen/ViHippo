# ViHippo chat UI

Giao diện hỏi đáp kho văn bản. Chạy cùng backend tại `127.0.0.1:8766`.

## Phát triển

```powershell
$env:VIHIPPO_CHAT_FAKE='1'
.\.venv\Scripts\python.exe -m vihippo.chat
npm --prefix chat_ui run dev
```

## Kiểm thử giả lập

Khi `VIHIPPO_CHAT_FAKE=1`, thêm một trong các cụm sau vào câu hỏi:

- `giả lập: từ chối`
- `giả lập: sửa đổi`
- `giả lập: lỗi`
- `giả lập: chậm`

Không gọi Azure trong chế độ này.
