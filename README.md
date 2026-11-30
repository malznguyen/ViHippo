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
copy .env.example .env   # điền Azure OpenAI
```

## Chạy đánh giá

```powershell
.venv\Scripts\python -m vihippo.eval.runner --questions data/demo/questions.jsonl --methods bm25
.venv\Scripts\python -m vihippo.eval.runner --questions data/viadmin_mhqa.jsonl --corpus data/corpus `
    --methods bm25,dense,hybrid,hipporag2,vihippo-doc,vihippo,vihippo-inherit
```

Kết quả nằm trong `outputs/runs/<thời điểm>/`: `ranks.jsonl` (hạng từng câu, để phân tích lỗi),
`summary.json` và `summary.md` (bảng theo nhóm `all` / `graph` / `manual`).

| Tên phương pháp | Là gì |
|---|---|
| `bm25` | BM25 Okapi trên âm tiết (k1 = 1.5, b = 0.75) |
| `dense` | Cosine trên embedding, cùng model với ViHippo (`VIHIPPO_EMBEDDING`) |
| `hybrid` | RRF (k = 60) gộp `bm25` và `dense` |
| `hipporag2` | HippoRAG 2 gốc trên cùng chỉ mục, bỏ lớp văn bản |
| `vihippo-doc` | + nút văn bản và cạnh quan hệ (sửa đổi > dẫn chiếu > căn cứ) |
| `vihippo` | + giảm điểm đoạn đã bị sửa (cấu hình mặc định) |
| `vihippo-inherit` | + đoạn sửa đổi kế thừa điểm của đoạn nó sửa |

## Cấu trúc

```
vihippo/corpus.py         regex: tách Điều/Khoản/Mục, số ký hiệu, ngày, hiệu lực, quan hệ căn cứ/sửa đổi/dẫn chiếu
vihippo/prompts_vi.py     prompt tiếng Việt: NER + bộ ba (OpenIE), NER câu hỏi, bộ lọc bộ ba, trả lời
vihippo/engine.py         ViHippoRAG(HippoRAG): lớp văn bản trên đồ thị, hiệu lực sau PPR
vihippo/text.py           chuẩn hoá NFC, tách âm tiết (dùng cho BM25 và EM/F1)
vihippo/retrievers/       bm25, dense, hybrid (RRF), hippo (HippoRAG 2 + 3 biến thể ViHippo)
vihippo/eval/metrics.py   Recall@k, nDCG@k, MRR, EM, F1
vihippo/eval/dataset.py   định dạng ViAdmin-MHQA (JSONL), kiểm tra gold pid có trong kho
vihippo/eval/runner.py    CLI đánh giá
data/demo/                19 văn bản hư cấu của bản demo + 3 câu mẫu (dùng cho test)
```

Định dạng một câu hỏi (`data/*.jsonl`, mỗi dòng một câu):

```json
{"id": "q001", "question": "...", "answers": ["15 ngày làm việc"],
 "gold_pids": ["245/QĐ-ĐHABC#Đ1.K1", "58/TB-ĐHABC#M3"], "source": "graph", "hops": 2, "qtype": "amended"}
```

## Trạng thái và lộ trình

Đã có và đã test (chạy được không cần mạng): metric, BM25, RRF, định dạng dữ liệu, runner chạy đầu-cuối với BM25
trên kho demo.

Cả 7 phương pháp đã chạy trên kho demo (3 câu). Hạng của mọi gold pid khớp bảng “Hạng của đoạn cần tìm” trong
README của bản demo; `tests/test_demo_hippo_ranks.py` giữ các con số đó làm test hồi quy (tự bỏ qua khi chưa cài
HippoRAG 2 hoặc chưa có `.env`). Muốn chạy mà không gọi lại LLM để lập chỉ mục thì chép `outputs/hipporag/`
từ bản demo sang.

Kết quả demo (chỉ để kiểm tra code, 3 câu không đủ để kết luận gì):

| Phương pháp | recall@5 | ndcg@10 | mrr |
|---|---:|---:|---:|
| bm25 | 0.444 | 0.274 | 0.215 |
| dense | 0.667 | 0.615 | 0.456 |
| hybrid | 0.444 | 0.439 | 0.292 |
| hipporag2 | 0.889 | 0.523 | 0.389 |
| vihippo-doc | 0.889 | 0.479 | 0.333 |
| vihippo | 0.889 | 0.479 | 0.333 |
| vihippo-inherit | 0.889 | 0.666 | 0.611 |

Còn phải làm:
1. **Kho văn bản thật** (khoảng 300 văn bản từ Cổng TTĐT Chính phủ và trang của một số trường): thu thập, chuyển về
   văn bản thuần, kiểm tra `corpus.py` tách Điều/Khoản/Mục và quan hệ đúng trên văn bản thật (regex hiện chỉ thử trên
   văn bản hư cấu).
2. **Baseline HippoRAG (bản 1)**: repo chính chủ đã chuyển sang HippoRAG 2, cần chạy bản 1 từ nhánh/tag cũ, hoặc
   cấu hình HippoRAG 2 về hành vi bản 1 (chỉ nút cụm từ, không nút đoạn văn). Cần quyết định và ghi rõ trong đề án.
3. **Thành phần ablation thứ tư**: prompt tiếng Việt cho OpenIE/NER/bộ lọc so với prompt gốc. Thành phần này đổi
   chỉ mục, nên phải lập chỉ mục thứ hai bằng prompt gốc (`index_identity` khác) rồi chạy cùng runner.
4. **ViAdmin-MHQA**: đồ thị tham chiếu riêng (không dùng đồ thị của ViHippo), sinh 250 câu, viết 50 câu, gán nhãn,
   đo Cohen’s κ với một LLM độc lập, người hướng dẫn kiểm 10%.
5. **EM/F1**: thêm bước sinh câu trả lời (`engine.answer`, top-5) vào runner. Metric đã có trong `metrics.py`.
6. Thử embedding `AITeamVN/Vietnamese_Embedding` làm biến thể: trên kho thật của GMRAG nó đạt recall@10 0.970,
   so với 0.896–0.910 của Azure `text-embedding-3-large`.
