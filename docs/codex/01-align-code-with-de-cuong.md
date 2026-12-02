# Nhiệm vụ cho Codex: căn code ViHippo theo đề cương đã duyệt

## Bối cảnh

Repo này là mã nguồn đề án thạc sĩ "Nghiên cứu phương pháp truy xuất đa bước trên đồ thị tri thức văn bản hành chính
tiếng Việt dựa trên HippoRAG". Đọc `README.md` trước. Lõi: `vihippo/corpus.py` (regex tách Điều/Khoản/Mục và quan hệ),
`vihippo/engine.py` (`ViHippoRAG`, lớp con của `hipporag.HippoRAG`), `vihippo/retrievers/`, `vihippo/eval/`.

Đề cương cam kết những thứ sau, code hiện chưa khớp. Nhiệm vụ: sửa code cho khớp, KHÔNG làm thêm gì ngoài phạm vi này
(chưa làm bước sinh câu trả lời / EM / F1 / độ trung thực / độ trễ — để nhiệm vụ sau).

Cam kết của đề cương (trích ý):
- Phương pháp ViHippoRAG: phân đoạn theo điều, khoản; trích xuất bộ ba **hai tầng** (tầng 1: quy tắc lấy siêu dữ liệu và
  quan hệ giữa văn bản; tầng 2: LLM trích bộ ba **theo lược đồ quan hệ**); **chuẩn hoá thực thể tiếng Việt**; đồ thị 3
  loại nút (cụm từ, đoạn văn, văn bản), **cạnh có trọng số theo loại quan hệ**; PPR có trọng số; **lọc văn bản hết hiệu
  lực**; **gộp với truy xuất vector**; rồi mới đưa cho LLM.
- Quan hệ giữa văn bản trong phạm vi: căn cứ, ban hành kèm theo, sửa đổi, bổ sung, **thay thế, bãi bỏ**, hiệu lực.
- Đối chứng (5): BM25, vector (BGE-M3), lai (BM25 + vector bằng RRF), **HippoRAG (bản 1)**, HippoRAG 2. Thêm một cấu hình
  kiểm soát: **lai + cùng bộ lọc hiệu lực** (để tách đóng góp của đồ thị khỏi đóng góp của bộ lọc).
- Ablation đúng 4 thành phần, chỉ ở khâu truy xuất: (a) phân đoạn theo điều/khoản, (b) trích xuất bộ ba hai tầng,
  (c) trọng số cạnh theo loại quan hệ, (d) lọc hiệu lực.
- Bộ câu hỏi ViAdmin-MHQA có loại câu **không có câu trả lời trong kho**, chia **dev (60) / test (240)**, báo cáo riêng
  nhóm `graph` và `manual`.

## Ràng buộc bắt buộc

1. **Không sửa gì trong `third_party/`.** Mọi thay đổi hành vi HippoRAG đi qua lớp con / hàm bọc trong `vihippo/`.
2. **Giữ nguyên định dạng pid** (`<doc_id>#Đ<điều>.K<khoản>`, `#Đ<điều>`, `#M<mục>`): nhãn vàng dùng định dạng này.
3. **Không phá hồi quy.** `tests/test_demo_hippo_ranks.py` (hipporag2, vihippo-doc, vihippo, vihippo-inherit trên chỉ mục
   `vihippo-vi-prompts-v1`) phải cho đúng các hạng cũ. Mọi hành vi mới phải tắt ở các tên phương pháp cũ đó; các tên cũ
   giữ lại, đánh dấu "legacy" trong README.
4. Test chạy **không cần mạng và không cần Azure**: `.venv\Scripts\python -m pytest` (Windows) phải xanh; test cần
   HippoRAG/Azure dùng marker `hippo` và tự bỏ qua như test hiện có. `ruff check .` sạch.
5. Không đọc, in hay commit `.env`. `outputs/` đã bị gitignore, giữ nguyên.
6. Mọi tham số mới để trong `vihippo/config.py` (đọc được từ biến môi trường), có comment tiếng Việt ngắn nói nó ứng với
   mục nào của đề cương.
7. Không gọi LLM khi chạy test. Thay đổi nào làm đổi chỉ mục (prompt, chuẩn hoá thực thể, cách phân đoạn) phải dùng
   `index_identity` và thư mục con riêng trong `outputs/hipporag/`, không đè lên chỉ mục cũ.
8. Không có giao diện trong nhiệm vụ này. Nếu sau này có UI: không dùng emoji trong giao diện, chỉ dùng icon (Lucide React).
9. Làm theo từng phần bên dưới, **mỗi phần một commit** (message tiếng Anh, ngắn, mô tả lý do), test xanh sau mỗi commit.

## Phần 1. Bộ câu hỏi: câu không có đáp án + dev/test

`vihippo/eval/dataset.py`, `vihippo/eval/runner.py`, `vihippo/eval/metrics.py`:
- Cho phép `gold_pids: []` và `answers: []` **chỉ khi** `qtype == "unanswerable"`; các loại khác giữ kiểm tra cũ.
- Thêm trường `split` ∈ {`dev`, `test`} (không bắt buộc để dữ liệu demo vẫn đọc được). Runner thêm `--split dev|test|all`
  (mặc định `all`).
- Chỉ số truy xuất (Recall@5, nDCG@10, MRR) **bỏ qua** câu `unanswerable`; `summary` ghi rõ `n` đã dùng và `n_unanswerable`.
- Bảng Markdown thêm nhóm theo `qtype` và theo `hops` (ngoài `all` / `graph` / `manual`).
- Test đơn vị cho cả ba điểm trên.

## Phần 2. Quan hệ thay thế, bãi bỏ, bổ sung và trạng thái hiệu lực

`vihippo/corpus.py`:
- Thêm loại quan hệ `thay_the`, `bai_bo` ở **mức văn bản** và **mức khoản**, và `bo_sung` (bổ sung khoản/điều mới vào
  văn bản gốc; khi không trỏ được tới khoản cụ thể thì `dst_pid=None`, cạnh mức văn bản). Mẫu câu tối thiểu cần bắt:
  - "Quyết định này thay thế Quyết định số X", "thay thế Quy chế ... ban hành kèm theo Quyết định số X";
  - "Bãi bỏ Quyết định số X", "bãi bỏ khoản k Điều d của ...", "bãi bỏ Điều d của ...";
  - "bổ sung khoản k vào Điều d của ...", "bổ sung Điều d vào ...";
  - "... hết hiệu lực (thi hành) kể từ ngày dd/mm/yyyy" (cả dạng "ngày d tháng m năm y").
  Viết regex có thể chịu được biến thể chữ hoa đầu câu, "số" có hoặc không, khoảng trắng thừa. Văn bản thật chưa có, nên
  viết thêm `tests/fixtures/relations/*.txt` (văn bản hư cấu, cùng thể thức với `data/demo/corpus/`, trường "Đại học XYZ")
  phủ mọi mẫu trên. **Không** thêm file vào `data/demo/corpus/` (sẽ làm đổi chỉ mục demo).
- Trọng số các loại mới đưa vào `RELATION_WEIGHTS` (đề xuất: `thay_the` 3.0, `bai_bo` 3.0, `bo_sung` 3.0) và
  `RELATION_LABELS`.
- Trạng thái hiệu lực, tính theo `reference_date`:
  - `Document`: thêm `status` ∈ {`valid`, `expired`, `not_yet`} và `status_note`. `expired` khi bị thay thế/bãi bỏ bởi
    văn bản đã có hiệu lực, hoặc có ngày hết hiệu lực ≤ `reference_date`. `not_yet` khi `hieu_luc` > `reference_date`.
  - `Passage`: thêm `status` ∈ {`valid`, `amended`, `repealed`, `doc_expired`, `not_yet`} và `status_note`.
    `amended` = hành vi `superseded_by` hiện có (giữ nguyên các trường cũ để không phá code dùng chúng).
  - Một văn bản/khoản sửa đổi chưa đến ngày hiệu lực thì không làm văn bản gốc đổi trạng thái (như logic hiện tại).
- Test đơn vị trên fixtures: số quan hệ mỗi loại, pid nguồn/đích, trạng thái từng đoạn với hai `reference_date` khác nhau.

## Phần 3. Bộ lọc hiệu lực dùng chung (thành phần ablation d)

Tạo `vihippo/validity.py`, làm việc ở mức **pid** (không phụ thuộc chỉ số đồ thị), để dùng được cho cả ViHippo lẫn
truy xuất lai:
- `apply_validity(ranked: list[tuple[pid, score]], corpus, mode, inherit=False) -> list[tuple[pid, score]]` với
  `mode` ∈:
  - `off`: không làm gì;
  - `penalty`: điểm đoạn không `valid` × `SUPERSEDED_FACTOR` (hành vi hiện tại, chỉ áp cho `amended`);
  - `demote`: mọi đoạn còn hiệu lực xếp trước, đoạn hết/chưa hiệu lực nối sau (vẫn truy xuất được khi hỏi "trước đây");
  - `filter`: loại hẳn đoạn không `valid`.
  `inherit` giữ đúng nghĩa cũ (đoạn sửa đổi nhận ít nhất điểm gốc của đoạn nó sửa).
- Tham số `VIHIPPO_VALIDITY_MODE` trong config, mặc định `demote`. Ghi rõ trong docstring: đề cương viết "bỏ các văn bản
  đã hết hiệu lực"; `demote` là cách lọc giữ được câu hỏi về hiệu lực theo thời gian, `filter` là bản cứng để so sánh.
- `engine.apply_validity` cũ giữ lại cho các phương pháp legacy (đảm bảo hồi quy), nhưng đường mới gọi `validity.py`.
- Bọc truy xuất bất kỳ: `ValidityRetriever(base, corpus, mode)` → tạo phương pháp `hybrid+validity`.
- Test đơn vị cho cả 4 mode và `inherit`.

## Phần 4. Chuẩn hoá thực thể tiếng Việt

Tạo `vihippo/normalize.py`, hàm thuần, có test:
- NFC, gộp khoảng trắng, chuẩn hoá dấu gạch/nháy.
- Số ký hiệu văn bản: "Quyết định số 245/QĐ-ĐHABC", "QĐ 245/QĐ-ĐHABC", "quyết định 245/qđ-đhabc" → một dạng chuẩn
  `245/QĐ-ĐHABC`. Bảng viết tắt loại văn bản (Quyết định↔QĐ, Thông báo↔TB, Hướng dẫn↔HD, Kế hoạch↔KH, Công văn↔CV,
  Nghị định↔NĐ-CP, Thông tư↔TT, …) đặt trong một dict, dùng chung với `corpus.DOC_TYPES`.
- Khi biết danh sách văn bản trong kho (`Corpus`), ánh xạ tên gọi tắt của văn bản không số ("Quy chế đào tạo trình độ
  thạc sĩ") về `short` của văn bản đó nếu khớp duy nhất.
- Vị trí: "khoản 2 Điều 5" ↔ "Điều 5 khoản 2" → "Điều 5 Khoản 2".
- Ngày: "ngày 5 tháng 3 năm 2020", "05/3/2020", "5-3-2020" → "05/03/2020".
- Số có số 0 đầu khi đi với đơn vị đếm ("03 thành viên" → "3 thành viên"); không đụng vào số ký hiệu văn bản.

Gắn vào đồ thị: chuẩn hoá `extracted_entities` và hai đầu thực thể của `extracted_triples` trước
`text_processing`, qua lớp con `ViHippoRAG`, với chỉ mục riêng. Luồng HippoRAG 2 không có NER câu hỏi:
không thêm NER bằng LLM. Chỉ hồ sơ `v2`/`v2-fixed` chuẩn hoá câu hỏi bằng quy tắc trước embedding và
lọc bộ ba (`VIHIPPO_NORMALIZE_QUERY`, mặc định bật), dùng câu đã chuẩn hoá làm khoá cache.

Nhận diện số ký hiệu, tên văn bản không số khớp duy nhất, và Điều/Khoản đi kèm bằng hàm thuần
`find_doc_refs(question, corpus)`. Thêm nút văn bản và đoạn tương ứng làm hạt giống PPR, trọng số bằng
`VIHIPPO_DOC_SEED_WEIGHT` (mặc định 1.0, chỉ chỉnh trên dev) nhân trọng số hạt giống cụm từ lớn nhất.
Khi không còn bộ ba nhưng có tham chiếu, vẫn chạy PPR từ các hạt giống đó; không có tham chiếu thì
fallback vector như cũ. `explain()` ghi danh sách tham chiếu. `orig` và `legacy-v1` tắt các bước mới;
HippoRAG 1 dùng NER câu hỏi gốc, không chuẩn hoá.

## Phần 5. Prompt bộ ba theo lược đồ quan hệ (tầng 2)

`vihippo/prompts_vi.py`: thêm bộ prompt `v2` cho bước trích bộ ba, **giữ nguyên `v1`** (hồi quy):
- Lược đồ quan hệ ưu tiên (LLM dùng đúng nhãn khi nghĩa khớp, chỉ dùng quan hệ tự do khi không có nhãn phù hợp):
  `ban hành`, `ban hành kèm theo`, `căn cứ`, `sửa đổi`, `bổ sung`, `thay thế`, `bãi bỏ`, `dẫn chiếu`, `có hiệu lực từ`,
  `hết hiệu lực từ`, `áp dụng cho`, `quy định`, `có thời hạn`, `gồm`, `do ... chịu trách nhiệm`, `có mức`, `yêu cầu`.
  Để lược đồ thành một hằng số Python để Chương 2 trích nguyên văn.
- Yêu cầu LLM ghi số ký hiệu văn bản đầy đủ, giữ nguyên con số/thời hạn/mức tiền.
- Ví dụ one-shot vẫn dùng trường hư cấu "Cao đẳng XYZ", có ít nhất một bộ ba `sửa đổi` và một bộ ba `có hiệu lực từ`.
- Chọn phiên bản bằng `VIHIPPO_PROMPT_VERSION` (`v1` | `v2`).

## Phần 6. Hồ sơ chỉ mục (index profile) và tên phương pháp

Mỗi hồ sơ = một chỉ mục riêng (`index_identity` + thư mục con trong `outputs/hipporag/`):

| Hồ sơ | Prompt | Chuẩn hoá thực thể | Phân đoạn | Dùng cho |
|---|---|---|---|---|
| `legacy-v1` | VI v1 | tắt | điều/khoản | các phương pháp legacy, test hồi quy (giữ đúng thư mục và identity hiện tại `vihippo-vi-prompts-v1`) |
| `orig` | prompt mặc định của thư viện | tắt | điều/khoản | `hipporag1`, `hipporag2` (đối chứng "gốc") |
| `v2` | VI v2 (lược đồ) | bật | điều/khoản | `vihippo` và ablation (b), (c), (d) |
| `v2-fixed` | VI v2 | bật | cố định độ dài | ablation (a) |

Trước khi lập chỉ mục một hồ sơ chưa có, in ra số đoạn cần gọi OpenIE và hỏi xác nhận (cờ `--yes` để bỏ qua).

Bảng phương pháp mới của runner (giữ các tên legacy):

| Tên | Hồ sơ | Ghi chú |
|---|---|---|
| `bm25`, `dense`, `hybrid` | — | như cũ, trên đoạn điều/khoản |
| `hybrid+validity` | — | `ValidityRetriever(hybrid)` |
| `hipporag1` | `orig` | xem Phần 8 |
| `hipporag2` | `orig` | HippoRAG 2 gốc, không lớp văn bản, không lọc hiệu lực |
| `vihippo` | `v2` | đầy đủ: lớp văn bản + cạnh quan hệ có trọng số + lọc hiệu lực + gộp vector (Phần 7) |
| `vihippo-no-structchunk` | `v2-fixed` | ablation (a) |
| `vihippo-no-rules` | `v2` | ablation (b): bỏ cạnh quan hệ do quy tắc rút ra (giữ nút văn bản và cạnh "thuộc văn bản"); bộ lọc hiệu lực vẫn bật |
| `vihippo-uniform-weights` | `v2` | ablation (c): mọi cạnh quan hệ giữa văn bản trọng số 1.0 |
| `vihippo-no-validity` | `v2` | ablation (d): `mode=off` |
| `hipporag2-legacy`, `vihippo-doc`, `vihippo-legacy`, `vihippo-inherit` | `legacy-v1` | hành vi cũ y nguyên. Tên `hipporag2` và `vihippo` cũ đổi thành `*-legacy`; cập nhật test hồi quy theo tên mới, **giữ nguyên các con số hạng** |

Ablation (b), (c), (d) chỉ đổi đồ thị/xử lý lúc truy vấn: làm trên bản sao đồ thị như `_graph_without_doc_layer` hiện có,
cache bản sao, khôi phục trong `finally`.

## Phần 7. Gộp với truy xuất vector sau PPR

Trong `vihippo`, sau PPR và trước bộ lọc hiệu lực: gộp thứ hạng PPR với thứ hạng `dense_passage_retrieval` bằng RRF
(`k=60`, cùng hàm với `hybrid`; tách hàm RRF ra `retrievers/base.py` để hai nơi dùng chung). Cờ `VIHIPPO_FUSE_DENSE`
(mặc định bật). Nhánh "không còn bộ ba sau bộ lọc" giữ như HippoRAG 2 (chỉ vector).

## Phần 8. Đối chứng HippoRAG bản 1

Không clone lại repo cũ. Cài lại **thuật toán truy xuất của HippoRAG 1** trên chỉ mục `orig` (dùng chung OpenIE, nên so
sánh công bằng), trong `vihippo/retrievers/hipporag1.py`:
1. NER câu hỏi (prompt `ner_query` mặc định của thư viện).
2. Mỗi thực thể câu hỏi → nút cụm từ gần nhất theo embedding (top-1).
3. Vector khởi tạo chỉ trên nút cụm từ, trọng số = node specificity `1/|số đoạn chứa cụm từ|`.
4. PPR (damping 0.5) trên **đồ thị chỉ gồm nút cụm từ** (cạnh bộ ba + cạnh đồng nghĩa; bỏ nút đoạn văn và nút văn bản).
5. Điểm đoạn = Σ điểm PPR của các cụm từ xuất hiện trong đoạn (ma trận đoạn × cụm từ).
Docstring ghi rõ: đây là cài đặt lại theo bài báo HippoRAG 1 (Gutiérrez et al., 2024, §2 & Phụ lục), không phải mã gốc,
và nêu điểm khác (OpenIE và embedding lấy từ chỉ mục chung). Có test đơn vị cho bước 3–5 trên đồ thị đồ chơi tự dựng
(không cần HippoRAG/Azure).

## Phần 9. Ablation (a): phân đoạn cố định độ dài

- `corpus.py` lưu `char_start`/`char_end` của mỗi đoạn trong `Document.raw` (cần để ánh xạ).
- `vihippo/chunking.py`: chia mỗi văn bản thành khối cố định theo số âm tiết (mặc định = trung vị độ dài các đoạn
  điều/khoản của kho, có chồng lấn 10%), không quan tâm ranh giới Điều/Khoản, giữ tiêu đề ngữ cảnh `[short – trích yếu]`.
- Ánh xạ khối ↔ pid theo chồng lấn ký tự. Khi đánh giá: thứ hạng khối → thứ hạng pid (mỗi khối trải ra các pid nó chồng
  lấn, theo thứ tự xuất hiện, bỏ trùng), để vẫn tính được Recall/nDCG/MRR với nhãn vàng mức điều/khoản.
- Cạnh quan hệ mức khoản và trạng thái hiệu lực được chuyển sang các khối chồng lấn đoạn tương ứng (một khối bị coi là
  không còn hiệu lực chỉ khi **mọi** pid nó chồng lấn đều không `valid`).
- Test đơn vị cho chia khối và ánh xạ.

## Phần 10. README và kiểm tra cuối

- Cập nhật `README.md`: bảng phương pháp mới, bảng hồ sơ chỉ mục, ánh xạ ablation (a)–(d) ↔ tên phương pháp, cách chọn
  `VIHIPPO_VALIDITY_MODE`, ghi rõ cách cài HippoRAG 1. Sửa mục "Còn phải làm" cho đúng trạng thái mới.
- Chạy `ruff check .` và `pytest` (không mạng). Nếu môi trường có HippoRAG + `.env`, chạy thêm `pytest -m hippo` để xác
  nhận hồi quy; **không** tự lập chỉ mục `orig` / `v2` / `v2-fixed` (tốn tiền LLM), chỉ in lệnh cần chạy.
- Cuối cùng báo lại: danh sách commit, test đã chạy và kết quả, chỗ nào phải đoán/quyết định thay (đặc biệt: hook chuẩn
  hoá thực thể đặt ở hàm nào của HippoRAG, và regex nào có thể hụt trên văn bản thật).
