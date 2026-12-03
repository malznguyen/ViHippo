# Nhiệm vụ cho Codex: sinh bộ câu hỏi ViAdmin-MHQA (phần 250 câu sinh bán tự động)

Đọc `README.md`, `vihippo/eval/dataset.py` (định dạng câu hỏi), `data/corpus_report.md`, `data/reference_graph.jsonl`
(415 quan hệ, đã kiểm thủ công), `data/corpus_manifest.jsonl`, `data/external_refs.jsonl`. Mỗi bước một commit,
test offline + `ruff check .` sạch. Không sửa `vihippo/` (trừ `vihippo/eval/dataset.py` nếu cần thêm trường), không
sửa `third_party/`, không đọc/in `.env` (chương trình tự nạp qua `load_env()`).

## Cam kết của đề cương (không được lệch)
- ~300 câu: **~250 sinh bán tự động** từ đường đi trên **đồ thị tham chiếu** (`reference_graph.jsonl`, chỉ siêu dữ liệu
  và quan hệ lấy từ văn bản gốc) + **~50 câu soạn độc lập với đồ thị** (đã có ở `data/qgen/manual_50.jsonl`, KHÔNG thuộc nhiệm vụ này; không sửa file đó).
- Loại câu: đơn bước, đa bước, so sánh, hiệu lực theo thời gian, tổng hợp, không có câu trả lời trong kho. Tối đa 3 bước.
- Nhãn đáp án + **đoạn bằng chứng mức đoạn văn** (`gold_pids`).
- **Chống thiên lệch** (giải trình, Câu hỏi 1): KHÔNG dùng bộ ba OpenIE, chỉ mục HippoRAG, chuẩn hoá thực thể hay trọng số
  cạnh của ViHippoRAG. (Đề cương dự kiến LLM sinh/kiểm tra khác LLM lập chỉ mục; do giới hạn chi phí, học viên quyết định
  dùng CÙNG deployment `gpt-5.6-luna` cho cả ba và sẽ ghi rõ điều này cùng hạn chế của nó trong đề án.)
- Kiểm định: kiểm tra tự động; đối chiếu chéo với LLM kiểm tra độc lập, đo **Cohen's κ** với nhãn của học viên; học viên
  gán nhãn lại ngẫu nhiên 10% sau ≥ 2 tuần; người hướng dẫn kiểm 10%.
- Chia **dev 60 / test 240** (tính trên cả 300 câu), báo cáo riêng nhóm `graph` và `manual`.

## Cấu hình LLM
Biến môi trường tuỳ chọn (thêm vào `.env.example`, không sửa `.env`): `VIHIPPO_QGEN_DEPLOYMENT`,
`VIHIPPO_JUDGE_DEPLOYMENT`; thiếu thì dùng `AZURE_OPENAI_DEPLOYMENT`. Được phép trùng nhau. Ghi TRUNG THỰC tên deployment
thực tế của từng vai trò (lập chỉ mục / sinh / kiểm tra) vào meta của bộ dữ liệu và vào `data/qgen/README.md`, kèm câu:
"Sinh câu hỏi, kiểm tra và lập chỉ mục dùng cùng mô hình; mức độc lập của bước kiểm tra vì vậy bị hạn chế." Để giảm phụ
thuộc, prompt sinh và prompt kiểm tra phải khác nhau hoàn toàn, judge KHÔNG thấy reasoning của bước sinh.
Cache mọi lượt gọi LLM (sqlite, khoá theo prompt) để chạy lại không tốn tiền.

## Bước 1. Ánh xạ đồ thị tham chiếu → đoạn văn
`scripts/qgen/anchors.py`: với mỗi quan hệ và mỗi văn bản, xác định các pid liên quan:
- dùng `vihippo.corpus.load_corpus` CHỈ để lấy danh sách đoạn và pid (cùng cách phân đoạn cho mọi phương pháp; không
  dùng `relations` của parser);
- `src_loc` / `dst_loc` dạng "Điều d khoản k" → pid tương ứng; "phần căn cứ" / "tiêu đề" → không có pid (chỉ là quan hệ
  văn bản); địa chỉ mơ hồ ("một số điều") → không gắn pid khoản.
- Báo số quan hệ có pid ở cả hai đầu, một đầu, không đầu nào.

## Bước 2. Lấy mẫu đường đi (seeded, chạy lại ra y hệt)
`scripts/qgen/sample_paths.py`, seed cố định. Quota mục tiêu cho 250 câu (điều chỉnh nhẹ nếu thiếu dữ liệu, báo lại):

| qtype | Số câu | Nguồn |
|---|---:|---|
| `single` (đơn bước) | 45 | 1 đoạn, ưu tiên văn bản thành viên nhóm |
| `multihop` 2 bước | 55 | dẫn chiếu/căn cứ/ban hành kèm theo: thông báo → quy chế, QĐ → quy định kèm theo… |
| `multihop` 3 bước | 25 | chuỗi 3 văn bản |
| `amended` (hiệu lực hiện hành) | 30 | khoản bị sửa/thay thế/bãi bỏ: hỏi quy định ĐANG áp dụng, gold = khoản mới (và khoản cũ nếu cần để trả lời) |
| `historical` / `as_of` | 25 | cùng nhóm khoản đó: hỏi quy định tại một mốc trước khi sửa, hoặc "trước khi sửa đổi"; dùng `effective_from` của đồ thị tham chiếu để tính mốc, KHÔNG dùng `vihippo/status.py` |
| `comparison` | 25 | so sánh 2 văn bản/khoản (vd mức/thời hạn giữa 2 quy chế, giữa bản cũ và bản mới) |
| `aggregate` (tổng hợp) | 20 | liệt kê/đếm qua 2–3 đoạn |
| `unanswerable` | 25 | câu hợp lý về chủ đề có trong kho nhưng kho KHÔNG chứa đáp án; `gold_pids: []` |

Ràng buộc lấy mẫu:
- **Trần mỗi nhóm**: không nhóm nào > 15% số câu `graph`; văn bản Trường Đại học Văn Hiến ≤ 25% tổng câu `graph`.
- Câu hiệu lực (`amended` + `historical`) phải phủ được ít nhất 20 trong 32 khoản chịu ảnh hưởng trong kho.
- Văn bản nhiễu (`role: distractor`) chỉ dùng cho `single` và `unanswerable` (≤ 20 câu tổng).
- Tối đa 3 bước; ghi `hops` đúng số đoạn/văn bản cần đi qua.

## Bước 3. Sinh câu hỏi (LLM `VIHIPPO_QGEN_DEPLOYMENT`)
`scripts/qgen/generate.py`. Mỗi đường đi: đưa toàn văn các đoạn trên đường đi + siêu dữ liệu văn bản (số, ngày, trích
yếu, hiệu lực từ đồ thị tham chiếu), yêu cầu trả JSON: `question`, `answers` (1–3 dạng chấp nhận được, NGẮN, trích đúng
từ đoạn văn), `gold_pids` (con của các đoạn đã đưa), `reasoning` (mỗi bước dùng đoạn nào), `qtype`, `hops`, `as_of` nếu có.
Yêu cầu trong prompt (tiếng Việt):
- Câu hỏi tự nhiên như người dùng thật hỏi phòng đào tạo; KHÔNG chép nguyên câu trong văn bản; không chứa đáp án.
- Câu đa bước phải cần ĐỦ mọi đoạn trong `gold_pids` mới trả lời được.
- **Chỉ ≤ 30% câu được nêu số ký hiệu văn bản** (tránh có lợi cho bước nhận diện tham chiếu văn bản của ViHippoRAG);
  phần còn lại gọi văn bản bằng tên/chủ đề như người dùng bình thường.
- Câu `historical`/`as_of` phải nêu rõ mốc thời gian hoặc "trước khi sửa đổi".
- Câu `unanswerable`: đưa đoạn văn cùng chủ đề và yêu cầu đặt câu hỏi mà các đoạn đó (và kho) KHÔNG trả lời được.
Sinh dư ~30% để còn chỗ loại.

## Bước 4. Kiểm tra tự động
`scripts/qgen/auto_check.py`, mỗi câu một danh sách cờ:
- `gold_pids` tồn tại trong kho; mỗi đáp án xuất hiện (sau chuẩn hoá NFC, khoảng trắng, chữ thường; số "03"="3") trong
  ít nhất một gold pid; câu hỏi không chứa đáp án; `hops` khớp số văn bản/đoạn;
- câu hiệu lực: mốc `as_of` nhất quán với `effective_from` trong đồ thị tham chiếu;
- trùng lặp gần (cùng gold_pids hoặc độ giống chuỗi câu hỏi cao) → giữ một;
- `unanswerable`: không có đoạn nào trong kho chứa chuỗi đáp án dự kiến (kiểm bằng BM25 top-20 + đọc nhanh bằng LLM
  kiểm tra ở bước 5).
Loại câu có cờ nặng; chọn đủ quota bằng thứ tự seeded.

## Bước 5. LLM kiểm tra độc lập (LLM `VIHIPPO_JUDGE_DEPLOYMENT`)
`scripts/qgen/judge.py`: với mỗi câu, đưa câu hỏi + đáp án + toàn văn gold pids (và với `unanswerable`: top-10 BM25 của
toàn kho). Trả JSON: `valid` (true/false), `answer_supported`, `needs_all_gold`, `ambiguous`, `reason`. Không cho judge
thấy nhãn của học viên.

## Bước 6. Bảng cho học viên gán nhãn
`data/qgen/review_graph_250.xlsx` (và `.csv`): mỗi dòng một câu: id, qtype, hops, câu hỏi, đáp án, gold pid + trích dẫn
(citation) + toàn văn đoạn, mốc as_of, cột trống `student_valid` (Đ/S), `student_fix` (sửa câu/đáp án/gold), `note`.
KHÔNG điền sẵn kết quả judge vào bảng này (để κ có nghĩa); kết quả judge lưu riêng `data/qgen/judge.jsonl`.
Thêm `scripts/qgen/kappa.py`: đọc bảng đã điền + judge.jsonl → Cohen's κ trên `valid`, bảng nhầm lẫn, danh sách bất đồng
để học viên xem lại; và chọn ngẫu nhiên (seeded) 10% để gán nhãn lại sau 2 tuần, 10% cho người hướng dẫn.

## Bước 7. Xuất bộ dữ liệu
Sau khi học viên điền bảng (KHÔNG làm trong nhiệm vụ này, chỉ viết sẵn script): `scripts/qgen/export.py` ghép câu đạt +
50 câu manual (`data/qgen/manual_50.jsonl`: soạn bằng LLM đọc trực tiếp văn bản, độc lập với đồ thị tham chiếu, học
viên duyệt; giữ trường `drafted_by`, `student_reviewed`) → `data/viadmin_mhqa.jsonl` theo định dạng
`vihippo/eval/dataset.py`, `source` = `graph`/`manual`, chia `split` dev 60 / test 240 phân tầng theo qtype × source
(seeded). Kiểm tra bằng `load_questions` + `unknown_gold`.

## Phạm vi lượt này và điểm dừng
Làm Bước 1–6 (chạy thật Bước 2–5, được phép gọi 2 LLM sinh và kiểm tra; trước khi gọi in số lượt gọi và ước token,
hỏi xác nhận, `--yes` để bỏ qua). Viết sẵn Bước 7 + test với dữ liệu giả. KHÔNG lập chỉ mục HippoRAG kho thật, KHÔNG
chạy truy xuất. Báo lại: bảng số câu theo qtype/nhóm/trường trước và sau kiểm tra tự động, tỉ lệ judge `valid`, 5 câu
mẫu mỗi qtype, chi phí token. Rồi DỪNG.

Không có UI trong nhiệm vụ này; nếu sau này có UI thì không dùng emoji, chỉ dùng icon (Lucide React).
