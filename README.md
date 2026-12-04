# ViHippo (App Runtime)

Nhánh tối giản chỉ chứa ứng dụng web hỏi đáp ViHippo (`vihippo/web/app.py`) và các mô-đun cần thiết để chạy.

## Yêu cầu chuẩn bị

- Python `3.10–3.12` (cài với `pip install -e ".[dense,web]"`)
- Thư mục `third_party/HippoRAG` (mã nguồn HippoRAG 2)
- Thư mục `outputs/` chứa chỉ mục v2 (`outputs/hipporag/`, `outputs/index-real-v2.log`)
- Thư mục dữ liệu văn bản (`VIHIPPO_CORPUS_DIR`, mặc định `data/demo/corpus`)
- File `.env` cấu hình Azure OpenAI (xem `.env.example`)

## Chạy ứng dụng

```bash
uvicorn vihippo.web.app:app --host 127.0.0.1 --port 8000
```

Mở trình duyệt tại `http://127.0.0.1:8000`.
