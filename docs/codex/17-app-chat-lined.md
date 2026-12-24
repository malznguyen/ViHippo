# 17 – App chat ViHippo: hỏi đáp, tài liệu, trích dẫn (design system Lined)

Bạn là agent thực thi. Người điều phối (orch) đã khảo sát repo, chốt kiến trúc bên dưới và sẽ nghiệm thu. Hãy làm lần lượt 3 giai đoạn, **dừng và báo cáo sau mỗi giai đoạn**. Nếu code thật mâu thuẫn với tài liệu này, dừng phần đó và báo lại, đừng tự đổi kiến trúc.

Repo: `C:\Users\admin\Desktop\Project\ViHippo` (Windows, Python 3.12 trong `.venv`, Node 22, `uv` có sẵn, `.venv` không có `pip`).

## 1. Mục tiêu

Một app web cục bộ, một người dùng, chạy tại `127.0.0.1:8766`:

1. Chat tiếng Việt nhiều lượt với kho văn bản; lưu được lịch sử hội thoại.
2. Mỗi câu trả lời có trích dẫn. Bấm trích dẫn thì mở đúng văn bản, cuộn tới và tô sáng đúng đoạn.
3. Xem danh sách và nội dung toàn bộ văn bản, kèm trạng thái hiệu lực và quan hệ sửa đổi/thay thế.
4. Tải lên PDF/DOCX, xem trước kết quả tách Điều/Khoản và chi phí ước tính, xác nhận rồi mới lập chỉ mục.

**Không làm:** đăng nhập, phân quyền, OCR, deploy, xóa văn bản đã lập chỉ mục, chat ngoài phạm vi kho, vẽ đồ thị, stream từng token.

## 2. Ràng buộc bắt buộc

- **Không gọi Azure** (LLM hay embedding) khi chưa được người dùng đồng ý rõ ràng. Mọi việc phát triển và kiểm thử dùng backend giả. Lượt chạy thật nằm ở mục 9.
- Không đọc ra màn hình, không ghi log, không commit nội dung `.env`. Key không bao giờ xuống trình duyệt.
- **Chỉ đọc** với dữ liệu nghiên cứu: `data/`, `outputs/hipporag*`, `outputs/runs/`, `outputs/embed_cache/`. App chỉ ghi vào `outputs/app/`.
- Không sửa `third_party/`, `vihippo/web/` (demo Afterglow dùng cho đề án), `docs/de-an/`, `docs/so-lieu/`.
- Không đổi hành vi hay prompt của `engine.py`, `corpus.py`, `retrievers/`, `eval/`, `prompts_vi.py`, vì số liệu đề án phụ thuộc vào chúng. Cần gì thêm thì viết trong package mới.
- Cây làm việc đang có thay đổi chưa commit của người dùng (gồm một dòng trong `pyproject.toml`). Giữ nguyên. **Không commit, không push**; để orch xem diff.
- Không gọi subagent.

## 3. Sự thật đã kiểm chứng về code

Đọc trước: `vihippo/web/app.py`, `vihippo/engine.py`, `vihippo/retrievers/hippo.py` (`retrieve_pipeline`), `vihippo/corpus.py`, `vihippo/eval/qa.py` (dòng 1–90), `scripts/corpus/convert.py`, `scripts/index_real.py`.

- Kho `data/corpus_flat`: 250 văn bản, thêm 252 văn bản ngoài kho chỉ có số hiệu (`Document.external=True`, không có nội dung), 7.244 đoạn. `load_corpus` mất khoảng 1–2 giây.
- 7.244 đoạn chỉ có 6.763 nội dung khác nhau, khớp hoàn toàn với chỉ mục v2. 481 nội dung xuất hiện ở nhiều văn bản, nên `key_to_pid` chỉ giữ một pid cho mỗi nội dung. Đây là hành vi sẵn có.
- `Passage.char_start/char_end` là offset vào `Document.raw`. Không có khoảng rỗng; 1/7.244 đoạn lệch, nên cần phương án lùi khi tô sáng.
- `Document.raw` đã bị cắt phần phụ lục.
- `Passage.status`: `valid`, `amended`, `repealed`, `doc_expired`, `not_yet`. `Document.status`: `valid`, `expired`, `not_yet`. Trạng thái đúng theo câu hỏi nằm ở `PipelineResult.statuses[pid]`, vì câu hỏi có thể nêu mốc thời gian.
- `vihippo.config` đọc biến môi trường **lúc import**. Phải đặt `VIHIPPO_OUTPUT_DIR` và `VIHIPPO_REFERENCE_DATE` trước khi import, hoặc gán lại `config.OUTPUT_DIR` trước khi tạo engine.
- `ViHippoRAG.index_corpus()` **không** lập được chỉ mục cho văn bản mới: `_confirm_azure_index` báo lỗi khi thiếu OpenIE. Trình tự đúng là như `scripts/index_real.py`: gọi `engine.pre_openie(chunks)` (hàm này luôn ném `RuntimeError("Offline OpenIE completed...")` khi xong, phải bắt đúng thông điệp), rồi `engine.index_corpus(yes=True)`.
- Lập chỉ mục là tăng dần: chỉ nội dung chưa có mới gọi OpenIE và embedding. Phải truyền toàn bộ đoạn của kho.
- `ResilientOpenIE` nuốt lỗi từng đoạn và ghi vào `engine.openie.failures`; phải tự kiểm tra danh sách này.
- **Chỉ mục v2 hiện không mở được với `.env` hiện tại**: endpoint Azure đang cấu hình là resource khác với resource đã dựng chỉ mục (deployment và API version giống nhau), nên thư viện sẽ báo `StateConsistencyError`. Cách xử lý ở mục 5.3.
- `require_finished_index` dùng đường dẫn tương đối và đọc log; app mới không dùng hàm này.
- Máy có 15,8 GB RAM và lúc đo chỉ trống khoảng 2 GB. Ba file vector nặng khoảng 1,2 GB. **Không bao giờ giữ hai engine cùng lúc.**
- `python-multipart` chưa được cài.

## 4. Cấu trúc

```
vihippo/chat/            backend
  __init__.py
  app.py                 create_app(service, store), các route, phục vụ bản build
  service.py             ChatService thật: vòng đời engine, truy xuất, trả lời
  fake.py                FakeService tất định, không mạng
  store.py               SQLite: conversations, messages, uploads, jobs
  library.py             danh sách/chi tiết văn bản, đoạn, quan hệ
  ingest.py              chuyển đổi, xem trước, ước tính
  index_job.py           python -m vihippo.chat.index_job <job_id>, chạy ở tiến trình riêng
  bootstrap.py           tạo bản sao chỉ mục cho app
chat_ui/                 frontend Vite + React + TypeScript + Tailwind v4
  src/lined/             token, font, tiện ích, component Lined + LICENSES.md
tests/test_chat_*.py
outputs/app/             dữ liệu chạy (đã gitignore)
  app.sqlite  qa_cache.sqlite  corpus/  uploads/<id>/  index/<gen>/  current.json
```

Phụ thuộc Python: thêm `python-multipart` vào extra `web` trong `pyproject.toml`, chỉ thêm đúng mục đó. Extra `corpus` đã có `pdfplumber` và `python-docx`. Cài bằng `uv pip install --python .venv/Scripts/python.exe ...`. Thêm `chat_ui/node_modules` và `chat_ui/dist` vào `.gitignore`.

FastAPI phục vụ `chat_ui/dist`; khi phát triển, Vite proxy `/api` sang 8766. Không dùng CDN: font và icon nằm trong bản build.

## 5. Backend

### 5.1 Luồng trả lời

`POST /api/conversations/{id}/messages` nhận `{"content": "..."}` (1–2.000 ký tự), trả **SSE**:

- `event: stage`, `data: {"stage": "rewriting" | "retrieving" | "answering"}`, phát đúng lúc bước thật bắt đầu, không giả lập tiến độ.
- `event: done`, `data: <message đầy đủ>`.
- `event: error`, `data: {"code", "message"}`, thông điệp tiếng Việt, không lộ stack trace hay endpoint.

Các bước:

1. Lưu tin nhắn người dùng.
2. Nếu đã có lượt trước, gọi LLM viết lại thành câu hỏi độc lập, dùng tối đa 3 cặp hỏi đáp gần nhất. Prompt phải yêu cầu giữ nguyên số hiệu, ngày tháng, tên riêng, và trả nguyên văn nếu câu đã độc lập. Lượt đầu bỏ qua bước này. Viết lại lỗi thì dùng câu gốc.
3. `retrieve_pipeline(engine, câu_hỏi_độc_lập, "vihippo")`, lấy top 5.
4. `generate_answer(...)` của `vihippo/eval/qa.py`, **giữ nguyên prompt**. Dùng `PromptCache` riêng tại `outputs/app/qa_cache.sqlite`, không ghi vào cache của thí nghiệm. Kết nối SQLite mở trong đúng thread dùng nó.
5. Lưu và trả kết quả. Khách ngắt kết nối giữa chừng thì vẫn lưu câu trả lời.

Các lời gọi chặn phải chạy trong threadpool; engine được khóa, mỗi lúc một câu. Lấy phần dựng engine và `AzureEncoder` theo `RealService.ask` ở `vihippo/web/app.py`, nhưng truyền `cache_dir` nằm trong `outputs/app/` cho `AzureEncoder`, vì mặc định nó ghi vào `outputs/embed_cache/`.

Hình dạng message của trợ lý:

```json
{"id": "...", "role": "assistant", "content": "10 ngày làm việc", "refused": false,
 "explanation": "...", "standalone_question": "... hoặc null",
 "sources": [{"n": 1, "cited": true, "pid": "...", "doc_id": "...", "citation": "QĐ 70/QĐ-ĐHH, Điều 1, Khoản 2",
              "text": "...", "status": "amended", "status_note": "...", "superseded_by": "pid hoặc null"}],
 "time_scope": {"kind": "current", "as_of": null}, "created_at": "..."}
```

`sources` gồm cả 5 đoạn; `cited` đánh dấu đoạn được trích dẫn. Lưu ảnh chụp của nguồn cùng message, để lịch sử vẫn đọc được khi kho thay đổi.

Ngày tham chiếu hiệu lực mặc định là hôm nay, ghi đè bằng `VIHIPPO_REFERENCE_DATE`. API trạng thái trả về ngày này để UI hiển thị.

### 5.2 Các route khác

| Route | Việc |
|---|---|
| `GET /api/status` | `engine`: `missing`, `cold`, `loading`, `ready`, `indexing`, `error`; ngày tham chiếu; số văn bản; `fake` |
| `GET/POST /api/conversations`, `GET/PATCH/DELETE /api/conversations/{id}` | Danh sách, tạo, đọc kèm message, đổi tên, xóa |
| `GET /api/documents?q=&status=&source=` | Bỏ văn bản ngoài kho. Tìm theo số hiệu và trích yếu, không phân biệt dấu và hoa thường |
| `GET /api/document?id=` | Metadata, `raw`, danh sách đoạn (`pid`, nhãn, offset, trạng thái), quan hệ hai chiều có nhãn từ `RELATION_LABELS` |
| `POST /api/uploads` | Nhận file, chuyển đổi, trả bản xem trước. Không gọi mạng ngoài |
| `GET /api/uploads`, `GET /api/uploads/{id}`, `DELETE /api/uploads/{id}` | Xóa chỉ khi chưa lập chỉ mục |
| `GET /api/uploads/{id}/file` | File gốc |
| `POST /api/uploads/{id}/index` | Xác nhận chi phí và bắt đầu job |
| `GET /api/jobs/{id}` | Trạng thái và tiến độ để UI hỏi định kỳ |

`doc_id` và `pid` chứa `/`, `#`, `|` và dấu tiếng Việt, nên dùng query string có mã hóa, không đặt trong path. Thư viện phải đọc được cả khi engine chưa nạp.

Server chỉ bind `127.0.0.1`. Từ chối request ghi có header `Origin` không phải chính app (hoặc Vite dev), và kiểm tra `Host`, để trang web khác không kích hoạt được lượt gọi tốn tiền.

### 5.3 Bản sao chỉ mục cho app (`bootstrap.py`)

`python -m vihippo.chat.bootstrap`:

1. Sao chép `data/corpus_flat/*.txt` vào `outputs/app/corpus/`.
2. Sao chép `outputs/hipporag-real/v2/` vào `outputs/app/index/gen-0001/v2/`, giữ nguyên cây thư mục con vì engine suy ra đường dẫn từ đó. Bỏ các file `.lock`.
3. Nếu endpoint trong manifest khác cấu hình hiện tại: mặc định **dừng và giải thích**. Chỉ với cờ `--rebind-endpoint` mới tiếp tục, và chỉ trên **bản sao**:
   - Mọi trường khác của identity phải khớp, nếu không thì dừng.
   - Kiểm tra vector: embed lại 5 đoạn có sẵn bằng endpoint hiện tại, so cosine với vector đã lưu; cả 5 phải ≥ 0,999. Bước này gọi Azure nên thuộc mục 9.
   - Đạt thì mới đổi endpoint trong `index_manifest.json` (`embedding.azure_endpoint`, `openie.identity.azure_endpoint`, `openie.producer.endpoint`) và trong `provenance` của `openie_state.json`. Trường endpoint embedding và chat có thể khác nhau; lấy từng giá trị từ config tương ứng.
4. Ghi `current.json` **cuối cùng** bằng ghi file tạm rồi `os.replace`. Chạy lại phải an toàn.

### 5.4 Tải lên và lập chỉ mục

**Xem trước** (miễn phí, cục bộ):

- Chỉ nhận `.pdf` và `.docx`, tối đa 20 MB, kiểm tra cả đuôi lẫn chữ ký file. Tên lưu trên đĩa do server sinh; tên gốc chỉ là metadata.
- Dùng `convert_parts` của `scripts/corpus/convert.py`. Một file có thể tách thành nhiều văn bản (ví dụ quyết định kèm quy chế). Ghi thành `upload-<id>__<nn>.txt`: phần trước `__` là nhóm mà `load_corpus` dùng để nối quy chế với quyết định, nên phải riêng cho từng lần tải lên.
- Nạp thử bằng `load_corpus` trên thư mục tạm gồm kho hiện tại và văn bản mới. Từ chối, kèm lý do cụ thể, khi:
  - không có lớp văn bản (PDF scan): nói rõ app chưa hỗ trợ OCR;
  - không tách được đoạn nào. File không đúng thể thức hành chính thật sự ra 0 đoạn, đã kiểm chứng;
  - `doc_id` mới trùng văn bản đã có. Nếu cho qua, `load_corpus` sẽ đổi pid của văn bản cũ và làm hỏng trích dẫn đã lưu;
  - pid hoặc `content` của bất kỳ đoạn cũ nào thay đổi.
- Kiểm tra độ dài từng đoạn bằng `validate_lengths`.
- Trả về: loại, số hiệu, trích yếu, ngày ban hành, ngày hiệu lực, danh sách đoạn, quan hệ tìm thấy, cảnh báo (thiếu số hiệu hoặc ngày; phụ lục không được lập chỉ mục) và chi phí ước tính.
- Ước tính: khoảng 1.430 token vào và 740 token ra cho mỗi đoạn **mới**, lấy trung bình từ `outputs/index-real-v2.log`. Theo đơn giá repo đang dùng (1 USD và 6 USD cho mỗi triệu token) là khoảng 0,006 USD mỗi đoạn, chưa gồm embedding. Đặt đơn giá thành hằng số có chú thích. Từ chối job ước tính trên 3 USD.

**Lập chỉ mục** (`index_job.py`):

1. Server nhận xác nhận kèm mức ước tính người dùng đã thấy; mức này đổi thì trả 409 để xem lại. Chỉ một job tại một thời điểm.
2. Server chờ câu đang trả lời xong, đóng engine (`engine.close()`), bỏ mọi tham chiếu và chuyển trạng thái `indexing`. Trong lúc này chat trả 409 với thông điệp rõ ràng; thư viện và lịch sử vẫn dùng được.
3. Tiến trình con sao chép gen hiện tại và kho sang gen mới, thêm văn bản, chạy `pre_openie` theo lô nhỏ (ghi tiến độ vào SQLite sau mỗi lô), rồi `index_corpus(yes=True)`.
4. Kiểm tra: `failures` của các đoạn mới rỗng, mọi nội dung trong kho đều có trong chunk store, và `prepare_retrieval_objects()` chạy được.
5. Đạt thì đổi `current.json` nguyên tử. Không đạt thì gen hiện tại không bị đụng tới, job ghi `failed` kèm lý do, giữ gen dở để thử lại không phải trả tiền lại phần đã xong.
6. Giữ gen hiện tại và gen liền trước; chỉ tự xóa gen cũ hơn nằm trong `outputs/app/index/`. Kiểm tra dung lượng trống trước khi sao chép (mỗi gen khoảng 1,3 GB).
7. Server khởi động lại mà còn job `running` nhưng tiến trình đã chết: đánh dấu `interrupted`, cho phép thử lại.

Kho và chỉ mục phải đổi cùng nhau: `current.json` trỏ tới cả hai.

## 6. Frontend theo Lined

Nguồn: `C:\Users\admin\Desktop\Project\nguyenha.tech\Lined` (chỉ đọc). Bắt buộc đọc `SKILL.md`, `tokens.css`, `LICENSES.md`, và `api/components/` của những component bạn dùng.

- Sao chép vào `chat_ui/src/lined/`: `tokens.css`, `LICENSES.md`, và các font Geist, Geist Italic, Geist Mono.
- **Không** nạp `components/bundle.js` (2,6 MB). Thư mục Lined không có mã TSX gốc; hãy viết component nhỏ theo token và README. Lấy định nghĩa `screen-line-*`, `stripe-divider`, `diagonal-stripes`, `dot-grid` từ `components/bundle.css`.
- **Không dùng Paper Mono cho chữ có thể chứa tiếng Việt**: font này thiếu 46 ký tự có dấu (ư, ơ, ạ, ế...), đã kiểm tra bảng ký tự. Số hiệu như `70/QĐ-ĐHH` dùng Geist Mono. Geist và Geist Mono đủ dấu.
- Các quy tắc chính: đơn sắc zinc; cấu trúc bằng đường kẻ 1px, không bằng thẻ nổi hay bóng; heading weight 500; chữ UI 14/20; bo góc 8px cho control, 12px cho khung; sentence case; icon Lucide 16px, stroke 2; `shadow-lg` chỉ cho thứ nổi. Không emoji, không gradient, không thêm màu nhấn.
- `success` và `info` không đủ tương phản cho chữ nhỏ trên nền sáng: chỉ dùng cho icon, luôn đi kèm chữ. Viền focus dùng `ring` ở độ đậm đầy đủ.
- Sáng, tối, theo hệ thống; không nháy theme khi tải trang.

### Bố cục

**Desktop ≥ 1024px**, ba vùng ngăn bằng đường `line`:

- Trái (~260px): tên ViHippo, nút "Cuộc trò chuyện mới", danh sách hội thoại, mục "Văn bản", chọn theme.
- Giữa: chat, cột đọc tối đa 48rem, ô nhập cố định ở đáy.
- Phải (~45%, kéo được độ rộng, đóng được): trình xem văn bản, mở khi bấm trích dẫn. Chat vẫn thấy được bên cạnh.

**Mobile**: một cột; hội thoại là ngăn trượt; trình xem phủ toàn màn hình, có nút quay lại và giữ nguyên vị trí cuộn của chat. Không cuộn ngang ở 375px.

URL phản ánh trạng thái (`/c/:id`, `/documents`, `/documents/view?id=&pid=`), nên tải lại trang và nút back hoạt động đúng.

### Màn hình và trạng thái

**Chat**
- Câu trả lời là chữ trên nền trang, không bong bóng; câu hỏi có nền `muted` nhẹ.
- Dưới câu trả lời: phần giải thích, rồi các dòng trích dẫn `[1] QĐ 70/QĐ-ĐHH, Điều 1, Khoản 2` kèm trạng thái hiệu lực bằng chữ. Mục đóng mở "Đoạn khác đã truy xuất" chứa phần không được trích dẫn.
- Prompt trả lời không chèn `[n]` vào trong câu, nên không tự gán trích dẫn cho từng câu.
- Có `standalone_question` khác câu gốc thì hiện dòng nhỏ "Đã hiểu là: ...".
- Trạng thái chờ hiện bước thật: "Đang viết lại câu hỏi", "Đang tìm trong văn bản", "Đang soạn câu trả lời".
- Từ chối là kết quả bình thường, không phải lỗi: "Không đủ căn cứ trong kho văn bản" kèm lý do và các đoạn gần nhất.
- Lỗi thì giữ câu hỏi và có nút "Thử lại".
- Enter gửi, Shift+Enter xuống dòng. **Không gửi khi bộ gõ tiếng Việt đang soạn** (`isComposing`).
- Trạng thái rỗng: một câu giới thiệu và 3 câu hỏi mẫu lấy từ `data/viadmin_mhqa.jsonl` (chỉ `split: "dev"`), chép tĩnh vào mã. Bấm thì điền vào ô nhập, không tự gửi vì mỗi lượt tốn tiền.

**Văn bản**
- Danh sách theo dòng: số hiệu, trích yếu, ngày ban hành, trạng thái; tìm kiếm và lọc trạng thái, nguồn (kho gốc, tải lên).
- Trình xem: đầu trang có metadata và quan hệ bấm được; mục lục Điều; nội dung `raw`. Tô sáng theo offset, cuộn đoạn vào tầm nhìn. Offset không khớp thì tìm theo `text`; vẫn không được thì mở đầu văn bản và báo "Không định vị được đoạn này". Tô sáng không chỉ dựa vào màu, thêm vạch ở lề.
- Đoạn đã bị sửa đổi có liên kết tới đoạn thay thế.
- Hiển thị nội dung văn bản và câu trả lời dưới dạng text thuần; không `dangerouslySetInnerHTML`.

**Tải lên**
- Kéo thả hoặc chọn file, rồi xem trước (metadata, các đoạn, cảnh báo), rồi nút "Lập chỉ mục" ngay cạnh số đoạn và chi phí ước tính, rồi tiến độ thật, rồi "Mở văn bản".
- Nói rõ: nội dung file sẽ được gửi tới Azure OpenAI khi lập chỉ mục, và chat tạm dừng trong lúc đó.

Nhãn trạng thái: `valid` "Còn hiệu lực", `amended` "Đã sửa đổi", `repealed` "Đã bị bãi bỏ hoặc thay thế", `doc_expired`/`expired` "Văn bản hết hiệu lực", `not_yet` "Chưa có hiệu lực". Hiện "Hiệu lực tính đến dd/mm/yyyy" ở trình xem.

Khả năng tiếp cận: dùng được toàn bộ bằng bàn phím; `aria-label` cho nút chỉ có icon; `aria-live="polite"` cho bước xử lý và câu trả lời; focus vào trình xem khi mở và trả về trích dẫn khi đóng; tôn trọng `prefers-reduced-motion`; tương phản chữ ≥ 4,5:1.

## 7. Giai đoạn

1. **Đọc và chat bằng backend giả.** `store`, `library`, `fake`, các route chat và document, toàn bộ UI chat và trình xem. Thư viện đọc kho thật; `FakeService` trả đoạn thật từ kho để kiểm tra được trích dẫn, và có cách gọi ra từng trường hợp: trả lời, từ chối, đoạn đã sửa đổi, lỗi, chậm. Bật bằng `VIHIPPO_CHAT_FAKE=1`, UI ghi rõ "Dữ liệu giả lập".
2. **Service thật và bootstrap.** Viết và kiểm thử bằng mock; chưa chạy thật.
3. **Tải lên và lập chỉ mục.** Xem trước chạy thật cục bộ; phần OpenIE và embedding dùng mock.

## 8. Kiểm thử và nghiệm thu

Test offline, không cần chỉ mục hay key:

- Store: tạo, đọc, xóa hội thoại; message giữ nguyên nguồn.
- SSE: thứ tự sự kiện, lỗi, từ chối; lượt đầu không viết lại, lượt sau có.
- Document: `doc_id` có `/`, `|` và dấu; văn bản ngoài kho bị loại; mọi offset nằm trong `raw`.
- Upload: DOCX và PDF hợp lệ sinh trong test, file sai chữ ký, quá cỡ, không có chữ, không tách được đoạn, trùng `doc_id`, tên file chứa `../`.
- Job: thành công thì đổi gen; OpenIE lỗi hoặc tiến trình chết thì gen cũ còn nguyên; hai job cùng lúc bị chặn; chat trong lúc lập chỉ mục trả 409.
- Bootstrap: không đụng thư mục nguồn (so hash trước và sau trên fixture nhỏ); lệch endpoint thì dừng; `--rebind-endpoint` chỉ đổi đúng các trường đã nêu.
- Bảo mật: `Origin` và `Host` lạ bị từ chối; lỗi không lộ endpoint hay key.

Lệnh phải đạt:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check vihippo tests
npm --prefix chat_ui run typecheck
npm --prefix chat_ui run build
```

Mốc trước khi làm: 204 test đạt, 8 test `hippo` được bỏ chọn. Số cũ không được giảm.

Kiểm tra UI trong trình duyệt với backend giả ở 1440×900 và 375×812, cả sáng và tối: hỏi, bấm trích dẫn, đoạn được tô sáng, quay lại; từ chối; lỗi rồi thử lại; tải lên tới bước xem trước; tải lại trang giữa hội thoại. Lưu ảnh vào `outputs/app/ui-check/`.

## 9. Chạy thật: phải hỏi trước

Sau khi orch duyệt giai đoạn 3, xin phép **từng bước**, kèm chi phí ước tính:

1. `bootstrap --rebind-endpoint` (embed 5 đoạn).
2. Hai câu hỏi thật: một câu mới và một câu nối tiếp.
3. Một văn bản tải lên nhỏ, dưới 10 đoạn.

Nếu cosine không đạt 0,999, dừng. Phương án khi đó là dùng lại resource Azure cũ, do người dùng quyết định. Không tự lập lại toàn bộ chỉ mục: lần trước mất khoảng 11 giờ và 14,7 triệu token.

## 10. Báo cáo sau mỗi giai đoạn

Ngắn gọn: file đã tạo và sửa; lệnh đã chạy kèm kết quả thật; ảnh chụp; điểm khác so với tài liệu này và lý do; phần chưa làm hoặc chưa kiểm chứng. Test không đạt thì dán output, không nói là xong. Kèm lệnh chạy app cho PowerShell.
