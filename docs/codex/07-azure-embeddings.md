# Nhiệm vụ cho Codex: chuyển embedding từ BGE-M3 local sang Azure OpenAI

Yêu cầu của học viên: KHÔNG chạy model embedding local nữa. Mọi embedding (HippoRAG, `dense`, `hybrid`, RRF trong
`vihippo`) đi qua Azure OpenAI. Làm sau khi xong nhiệm vụ 06 (hoặc dừng 06 ở commit sạch rồi làm cái này).
Không sửa `third_party/`. Không đọc/in/commit `.env`. Mỗi phần một commit, test offline + `ruff check .` sạch.

## 1. Cấu hình
- `vihippo/config.py`: thêm `EMBEDDING_PROVIDER = os.getenv("VIHIPPO_EMBEDDING_PROVIDER", "azure")` (`azure` | `local`),
  mặc định `azure`. `EMBEDDING_MODEL` khi provider là azure = tên deployment embedding, đọc từ
  `AZURE_OPENAI_EMBEDDING_DEPLOYMENT` (vd `text-embedding-3-large`).
- Biến môi trường mới (thêm vào `.env.example`, KHÔNG sửa `.env`):
  `AZURE_OPENAI_EMBEDDING_DEPLOYMENT`, tuỳ chọn `AZURE_OPENAI_EMBEDDING_ENDPOINT` (mặc định = `AZURE_OPENAI_ENDPOINT`),
  `AZURE_OPENAI_EMBEDDING_API_VERSION` (mặc định = `AZURE_OPENAI_API_VERSION`), dùng chung `AZURE_OPENAI_API_KEY`.
  Nếu thiếu deployment: dừng với thông báo rõ ràng, KHÔNG tự rơi về model local.
- `local` vẫn giữ được bằng cờ (để chạy test hồi quy legacy), nhưng không bao giờ là mặc định và không được tự bật.

## 2. HippoRAG
`engine.make_config()`: khi provider azure, đặt `embedding_model_name` sao cho thư viện chọn lớp `OpenAIEmbeddingModel`
(xem `hipporag/embedding_model/__init__.py`, nhánh `"text-embedding" in name`), cùng `azure_embedding_endpoint`,
`azure_embedding_deployment`, `azure_embedding_api_version`. Kiểm tra lớp đó xử lý batch, retry, giới hạn token đầu vào;
đoạn dài vượt giới hạn thì báo lỗi rõ, không cắt âm thầm (in số đoạn vượt nếu có).

## 3. `dense`, `hybrid` và bước RRF
`vihippo/retrievers/dense.py`: thêm encoder Azure (SDK `openai`, `AzureOpenAI`), batch, retry có backoff, chuẩn hoá L2.
Cache embedding ra đĩa (`outputs/embed_cache/<deployment>/`, khoá = sha256 của chuỗi) để chạy lại không tốn tiền.
`dense` mặc định dùng cùng deployment với ViHippo (so sánh công bằng). `sentence-transformers` chuyển hẳn sang
optional-dependency `local`, không còn trong `dense`.

## 4. Chỉ mục
- Embedding đổi nên mọi hồ sơ (`orig`, `v2`, `v2-fixed`, và `legacy-v1` nếu dùng) cần chỉ mục mới; thư mục/identity
  phải chứa tên deployment embedding, không đè chỉ mục BGE-M3 cũ.
- **Tái dùng kết quả OpenIE đã có** (OpenIE không phụ thuộc embedding): sao chép/khai báo để KHÔNG gọi lại LLM. Lần lập
  chỉ mục mới chỉ được tốn tiền embedding.
- Trước khi gọi Azure: in số chuỗi cần embed (đoạn, thực thể, bộ ba) và ước số token, hỏi xác nhận (`--yes` để bỏ qua).
- Test hồi quy legacy (`tests/test_demo_hippo_ranks.py`, hạng gắn với BGE-M3): đánh dấu chỉ chạy khi
  `VIHIPPO_EMBEDDING_PROVIDER=local`, tự bỏ qua trong cấu hình mặc định. Không sửa số kỳ vọng.

## 5. Kiểm tra
- Test offline với encoder giả (không gọi mạng): chọn đúng provider, thiếu deployment thì báo lỗi, cache hoạt động.
- Smoke test trên kho demo (được phép gọi Azure embedding, KHÔNG gọi lại OpenIE): 11 phương pháp, 7 câu. Báo: số chuỗi
  đã embed, số token, thời gian, bảng summary so với lượt BGE-M3 trước (`outputs/runs/smoke-temporal/`).
- Cập nhật README: embedding mặc định là Azure OpenAI `<deployment>`, cách đặt biến môi trường.
- KHÔNG lập chỉ mục kho thật (6.000+ đoạn) trong nhiệm vụ này; chỉ in lệnh và ước số token/chi phí.

Không có UI trong nhiệm vụ này; nếu sau này có UI thì không dùng emoji, chỉ dùng icon (Lucide React).
