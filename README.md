# ViHippo

Mã nguồn đề án tốt nghiệp **“Nghiên cứu phương pháp truy xuất đa bước trên đồ thị tri thức văn bản hành chính
tiếng Việt dựa trên HippoRAG”** (HTTT K15.2).

Phạm vi theo bản giải trình sau thẩm định:
- Văn bản hành chính theo **Nghị định 30/2020/NĐ-CP** (quyết định, quy chế, quy định, hướng dẫn, kế hoạch, thông báo,
  công văn). Không có thông tư. Văn bản quy phạm pháp luật được viện dẫn chỉ lưu số, ký hiệu.
- ViHippo là **bản thử nghiệm hỏi đáp**: không phân quyền, không quản trị người dùng, không API hoàn chỉnh.
- So sánh với **5 phương pháp**: BM25, vector, lai, HippoRAG, HippoRAG 2. Chỉ số: Recall@5, nDCG@10, MRR, EM, F1.
- **Ablation 4 thành phần**, chỉ ở khâu truy xuất.
- Bộ **ViAdmin-MHQA** khoảng 300 câu: 250 câu sinh bán tự động từ một đồ thị tham chiếu riêng, 50 câu tự viết.
  Báo cáo kết quả riêng từng nhóm.

Lõi ViHippo (`corpus.py`, `prompts_vi.py`, `engine.py`) lấy từ bản demo trong repo `GiangNT`
(commit `163e1fc`). Bản demo Streamlit vẫn để ở repo đó.

## Cài đặt (Windows, Python 3.12)

```powershell
uv venv .venv --python 3.12
uv pip install --python .venv/Scripts/python.exe -e ".[dev]"
.venv\Scripts\python -m pytest
```

Truy xuất vector, lai và HippoRAG cần thêm:

```powershell
git clone https://github.com/OSU-NLP-Group/HippoRAG.git third_party/HippoRAG
git -C third_party/HippoRAG checkout d5c8329
uv pip install --python .venv/Scripts/python.exe -e third_party/HippoRAG -e ".[dense]"
copy .env.example .env   # điền Azure OpenAI và deployment embedding
```

Embedding mặc định dùng Azure OpenAI. Đặt `AZURE_OPENAI_EMBEDDING_DEPLOYMENT` thành tên deployment
embedding, cùng `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_VERSION` và `AZURE_OPENAI_API_KEY`.
Có thể đặt `AZURE_OPENAI_EMBEDDING_ENDPOINT` và `AZURE_OPENAI_EMBEDDING_API_VERSION` riêng; nếu không,
dùng endpoint và API version của chat. Thiếu deployment sẽ báo lỗi, không tự chuyển sang model local.
`dense`, `hybrid` và các bước vector của HippoRAG dùng cùng deployment. Cache dense nằm trong
`outputs/embed_cache/`, phân biệt deployment và endpoint. Nếu cần hồi quy BGE-M3, cài thêm
`.[local]` và đặt `VIHIPPO_EMBEDDING_PROVIDER=local` (có thể chọn model bằng `VIHIPPO_EMBEDDING`).

## Chạy đánh giá

```powershell
.venv\Scripts\python -m vihippo.eval.runner --questions data/demo/questions.jsonl --methods bm25
.venv\Scripts\python -m vihippo.eval.runner --questions data/viadmin_mhqa.jsonl --corpus data/corpus `
    --split dev --methods bm25,dense,hybrid,hybrid+validity,hipporag1,hipporag2,vihippo
```

Runner in số chuỗi và token embedding ước tính, hỏi xác nhận trước khi gọi Azure; thêm `--yes` để bỏ qua
câu hỏi. Số token truy vấn không bao gồm những thực thể có thể phát sinh khi truy xuất. Chỉ mục Azure có
thư mục và identity riêng theo deployment; OpenIE cũ chỉ được dùng lại khi nguồn gốc khớp. Nếu thiếu OpenIE,
chương trình dừng thay vì gọi lại OpenIE. Đoạn trên 8191 token được báo lỗi, không bị cắt ngầm. Kết quả trong `outputs/runs/<thời điểm>/` gồm
`ranks.jsonl`, `summary.json`, `summary.md`. Câu `unanswerable` được giữ trong kết quả nhưng không tính vào
trung bình Recall@5, nDCG@10 và MRR; báo cáo tách `all`, `graph`, `manual`, loại câu và số hop.

| Phương pháp | Cấu hình |
|---|---|
| `bm25`, `dense`, `hybrid` | BM25, Azure embedding mặc định, và RRF hai kết quả |
| `hybrid+validity` | Lai với cùng bộ lọc hiệu lực của ViHippo |
| `hipporag1` | Cài đặt lại thuật toán bản 1 trên chỉ mục `orig`; không phải mã gốc. OpenIE và embedding dùng chung với HippoRAG 2 |
| `hipporag2` | HippoRAG 2 gốc, không lớp văn bản và không lọc hiệu lực |
| `vihippo` | Đồ thị ba loại nút, trọng số quan hệ, hạt giống tham chiếu, RRF vector và lọc hiệu lực |
| `vihippo-nofuse` | ViHippo không gộp vector vào PPR, để so sánh trên tập dev |
| `vihippo-no-structchunk` | Ablation (a): khối độ dài cố định, ánh xạ kết quả về pid điều/khoản |
| `vihippo-no-rules` | Ablation (b): bỏ cạnh quan hệ do quy tắc trích xuất |
| `vihippo-uniform-weights` | Ablation (c): trọng số các cạnh quan hệ bằng 1 |
| `vihippo-no-validity` | Ablation (d): tắt lọc hiệu lực |
| `hipporag2-legacy`, `vihippo-doc`, `vihippo-legacy`, `vihippo-inherit` | Các cấu hình demo cũ, dùng chỉ mục legacy |

| Hồ sơ | Prompt | Chuẩn hoá | Phân đoạn | Phương pháp |
|---|---|---|---|---|
| `legacy-v1` | VI v1 | Tắt | Điều/khoản | Các phương pháp legacy; identity cũ `vihippo-vi-prompts-v1` |
| `orig` | Thư viện | Tắt | Điều/khoản | `hipporag1`, `hipporag2` |
| `v2` | VI v2 | Bật | Điều/khoản | `vihippo` và ablation (b), (c), (d) |
| `v2-fixed` | VI v2 | Bật | Cố định | Ablation (a) |

Mỗi hồ sơ có thư mục và `index_identity` riêng dưới `outputs/hipporag/`; chỉ mục local legacy giữ vị trí cũ.
Sau khi sửa parser kho thật, các hồ sơ mới dùng thêm thư mục `corpus-v2`: `orig/corpus-v2`,
`v2/idempotent-v1/corpus-v2` và `v2-fixed/sentence-v1/corpus-v2`, để không ghi đè chỉ mục cũ.
`VIHIPPO_PROMPT_VERSION=v1|v2` chọn prompt của hồ sơ chuẩn hoá, mặc định `v2`; khi chọn `v1`, thư mục và
identity cũng tách riêng. `VIHIPPO_NORMALIZE_QUERY=false` tắt chuẩn hoá câu hỏi và hạt giống tham chiếu;
`VIHIPPO_DOC_SEED_WEIGHT` mặc định 1.0 và chỉ điều chỉnh trên tập dev. Nếu không có hạt giống cụm từ,
trọng số tham chiếu dùng mốc 1.0 để vẫn chạy PPR.

`VIHIPPO_VALIDITY_MODE` nhận `demote` (mặc định, giữ đoạn không còn hiệu lực ở cuối), `filter` (loại hẳn),
`penalty` (chỉ giảm điểm đoạn đã sửa), hoặc `off`. Đề cương yêu cầu bỏ văn bản hết hiệu lực; `demote`
cho phép hỏi về thời điểm trước đây, còn `filter` là cấu hình loại cứng. `VIHIPPO_TEMPORAL_SCOPE=false`
tắt nhận diện mốc trong câu hỏi. Mặc định, "trước ngày D" xét ngày liền trước D; tháng, năm và năm học
lần lượt lấy ngày 1 của tháng, 01/01 và 01/09 của năm đầu. "đợt tháng m/yyyy" được hiểu là tên đợt,
không tự đổi mốc hiệu lực. Tín hiệu lịch sử không có mốc giữ cả đoạn đã hết hiệu lực, nhưng loại đoạn chưa
có hiệu lực. Các quy tắc này dùng chung cho ViHippo và `hybrid+validity`.
`VIHIPPO_RRF_WEIGHT_DENSE` đặt trọng số vector trong RRF, mặc định 1.0 (PPR cố định 1.0).
`VIHIPPO_FUSE_DENSE=false` tắt
RRF giữa PPR và vector. `VIHIPPO_FIXED_CHUNK_SYLLABLES=0` chọn trung vị độ dài đoạn, còn
`VIHIPPO_FIXED_CHUNK_OVERLAP=0.1` là tỷ lệ chồng lấn mặc định.

## Cấu trúc

```
vihippo/corpus.py         regex: tách Điều/Khoản/Mục, số ký hiệu, ngày, hiệu lực, quan hệ căn cứ/sửa đổi/dẫn chiếu
vihippo/prompts_vi.py     prompt tiếng Việt: NER + bộ ba (OpenIE), NER câu hỏi, bộ lọc bộ ba, trả lời
vihippo/engine.py         ViHippoRAG(HippoRAG): lớp văn bản trên đồ thị, hiệu lực sau PPR
vihippo/text.py           chuẩn hoá NFC, tách âm tiết (dùng cho BM25 và EM/F1)
vihippo/retrievers/       bm25, dense, hybrid, HippoRAG 1/2 và các biến thể ViHippo
vihippo/validity.py        lọc hiệu lực theo pid
vihippo/normalize.py       chuẩn hoá và nhận diện tham chiếu văn bản
vihippo/chunking.py        khối cố định và ánh xạ về pid điều/khoản
vihippo/eval/metrics.py   Recall@k, nDCG@k, MRR, EM, F1
vihippo/eval/dataset.py   định dạng ViAdmin-MHQA (JSONL), kiểm tra gold pid có trong kho
vihippo/eval/runner.py    CLI đánh giá
data/demo/                19 văn bản hư cấu của bản demo + 3 câu mẫu (dùng cho test)
```

Định dạng một câu hỏi (`data/*.jsonl`, mỗi dòng một câu):

```json
{"id": "q001", "question": "...", "answers": ["15 ngày làm việc"],
 "gold_pids": ["245/QĐ-ĐHABC#Đ1.K1", "58/TB-ĐHABC#M3"], "source": "graph", "hops": 2, "qtype": "amended", "split": "dev"}
```

## Trạng thái và lộ trình

Đã có và đã test (chạy được không cần mạng): metric, BM25, RRF, định dạng dữ liệu, runner chạy đầu-cuối với BM25
trên kho demo.

Các phương pháp demo legacy đã chạy trên kho demo (3 câu). Hạng của mọi gold pid khớp bảng “Hạng của đoạn cần tìm” trong
README của bản demo; `tests/test_demo_hippo_ranks.py` giữ các con số đó làm test hồi quy (tự bỏ qua khi chưa cài
HippoRAG 2 hoặc chưa chọn `VIHIPPO_EMBEDDING_PROVIDER=local`). Muốn chạy legacy mà không gọi lại LLM để lập chỉ mục thì chép `outputs/hipporag/`
từ bản demo sang.

Kết quả demo (chỉ để kiểm tra code, 3 câu không đủ để kết luận gì):

| Phương pháp | recall@5 | ndcg@10 | mrr |
|---|---:|---:|---:|
| bm25 | 0.444 | 0.274 | 0.215 |
| dense | 0.667 | 0.615 | 0.456 |
| hybrid | 0.444 | 0.439 | 0.292 |
| hipporag2-legacy | 0.889 | 0.523 | 0.389 |
| vihippo-doc | 0.889 | 0.479 | 0.333 |
| vihippo-legacy | 0.889 | 0.479 | 0.333 |
| vihippo-inherit | 0.889 | 0.666 | 0.611 |

Còn phải làm:
1. Thu thập kho văn bản thật và kiểm tra lại regex phân đoạn, quan hệ và ngày hiệu lực trên từng loại văn bản.
2. Xây dựng ViAdmin-MHQA 300 câu, chia dev/test, gán nhãn và kiểm tra chất lượng theo đề cương.
3. Lập các chỉ mục mới sau khi xác nhận chi phí, chạy thí nghiệm và kiểm tra hồi quy Hippo trên máy có cấu hình phù hợp.
4. Thêm bước sinh câu trả lời và đánh giá EM/F1, độ trung thực và độ trễ trong nhiệm vụ tiếp theo.
