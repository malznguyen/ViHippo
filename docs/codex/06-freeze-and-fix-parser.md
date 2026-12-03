# Nhiệm vụ cho Codex: đóng băng kho + sửa parser trên kho thật

Đọc `README.md`, `docs/codex/01` (thiết kế lõi), `data/corpus_report.md` (mục "Văn bản parser tách lỗi" và
"Cần quyết định"). Mỗi phần một commit, test offline + `ruff check .` sạch sau mỗi commit.

## Phần 0. Đóng băng kho (KHÔNG thêm văn bản nào nữa)
- Huỷ nhiệm vụ 05 (không crawl thêm, không tạo corpus-v1.1). Commit `data/corpus_report.md`,
  `data/corpus_report_notes.md`, `docs/codex/05-*.md`, `docs/codex/06-*.md`.
- `corpus-v1` (250 văn bản) là kho chính thức. Không sửa, xoá hay đổi role văn bản nào trong `data/corpus*`.

## Phần 1. Nút văn bản ngoài kho cho văn bản hành chính chỉ có bản ảnh quét
Đề cương cho văn bản QPPL được viện dẫn là nút ngoài kho (số, ký hiệu, trích yếu; không lập chỉ mục nội dung). Áp dụng
y hệt cho văn bản hành chính được viện dẫn/thay thế/sửa đổi/bãi bỏ mà không có trong kho (vd 1697, 1721, 1795, 1466/QĐ-ĐHH;
2789/QĐ-ĐHSPHN2; 728/QĐ-ĐHNT; 3079/QĐ-ĐHQGHN; 132/QĐ-ĐHNT).
- Đồ thị tham chiếu (`scripts/corpus/refgraph_extract.py`, không import vihippo): quan hệ thay thế/sửa đổi/bãi bỏ/dẫn
  chiếu tới văn bản ngoài kho được giữ, `dst` là số ký hiệu, thêm `dst_external: true`; số/ngày/trích yếu của nút ngoài
  lấy từ chính câu viện dẫn, ghi vào `data/external_refs.jsonl` với `"kind": "administrative"` (QPPL là `"legal"`).
- `corpus_report.py`: đếm thêm nhóm và khoản chịu ảnh hưởng hiệu lực khi tính cả quan hệ tới nút ngoài kho (hai cột: chỉ
  trong kho / kể cả ngoài kho).

## Phần 2. Sửa `vihippo/corpus.py` (tầng quy tắc) trên kho thật
Ràng buộc: test hồi quy demo (`tests/test_demo_hippo_ranks.py`, pid như `Quy chế|Đào tạo trình độ thạc sĩ#Đ1.K3`) phải
giữ nguyên: định dạng `doc_id` cũ giữ nguyên khi không trùng, chỉ thêm hậu tố khi trùng. Không được import gì từ
`scripts/corpus/` hay đọc `reference_graph.jsonl` / manifest trong `vihippo/` (tầng quy tắc phải độc lập với đồ thị
tham chiếu).

Lỗi cần sửa (chi tiết trong báo cáo):
1. **Trùng `doc_id`** (văn bản không có Số cùng loại + trích yếu, vd Quy định Nha Trang 2013/2017; cùng số khác năm
   như 286/QĐ-ĐHQGHN 2015/2022): phát hiện trùng, thêm hậu tố năm ban hành (`…@2015`), không ghi đè. Viện dẫn có kèm
   ngày thì nối theo ngày; mơ hồ thì không nối.
2. **Văn bản ban hành kèm theo "thiếu Số / ngày"** (~72 / 29 tệp): kế thừa số và ngày của quyết định ban hành
   (`kem_theo`), kể cả mẫu "ban hành theo Quyết định số …", "kèm theo Quyết định số … ngày … tháng … năm …", và khi số/ngày
   trong dòng kèm theo bị để trống thì lấy từ quyết định cùng tệp/cùng nhóm nếu xác định được duy nhất bằng trích yếu.
   Báo cáo parser không tính các văn bản này là lỗi nữa.
3. **0 đoạn** (13 tệp, chủ yếu thông báo xử lý học vụ Văn Hiến, hướng dẫn trình bày luận văn): thêm cách tách cho văn
   bản không có Điều/"1.": đề mục La Mã (`I.`, `II.`), `1.1.`, gạch đầu dòng `-`, `•`, `+`, `➢` ở cấp cao nhất; không có
   cấu trúc nào thì tách theo đoạn văn (ghép đoạn quá ngắn, cắt đoạn quá dài theo câu). Đơn vị vẫn là `Mục`, pid `#M<n>`.
4. **Quan hệ tới văn bản ngoài kho**: `thay_the`, `bai_bo`, `sua_doi`, `bo_sung`, `ban_hanh`, `dan_chieu` tới văn bản
   không có trong kho thì tạo nút ngoài (`external=True`) như đang làm với `can_cu`. Bắt "thay thế cho Quyết định số…",
   danh sách nhiều văn bản ("thay thế Quyết định số A … và Quyết định số B …"). Trạng thái hiệu lực của nút ngoài: bị
   thay thế/bãi bỏ từ ngày hiệu lực của văn bản trong kho.
5. **Dẫn chiếu trong điều chuyển tiếp / điều khoản thi hành** (vd Điều 41 Quy chế Huế dẫn 3 quyết định cũ): đảm bảo được
   rút (thường hỏng vì đích ngoài kho, xem mục 4).
6. **Trùng `can_cu` và `dan_chieu`** cùng cặp văn bản từ phần căn cứ: chỉ giữ `can_cu`.
7. **Số ký hiệu dạng mới**: `237/MYH26/VHU/TB`, `979/2022/VHU/QĐ`, `581/HD-ĐHQGHN`, `1052/QĐ-ĐHSPHN2`… phải nhận đúng ở
   dòng `Số:` và trong viện dẫn. Ngày: "ngày d tháng m năm y", "dd/mm/yyyy", "dd-mm-yyyy", "dd.mm.yyyy".
8. **Trích yếu dính thân văn bản** (vd "Tuyển sinh trình độ thạc sĩ đợt 4 năm 2026 Trường Đại học Văn Hiến thông báo
   tuyển sinh…"): trích yếu chỉ lấy đến hết dòng tiêu đề / trước câu mở đầu thân văn bản.
Mỗi lỗi có test đơn vị với đoạn trích nhỏ lấy từ văn bản thật (≤ 15 dòng mỗi fixture).

## Phần 3. Đo tầng quy tắc so với đồ thị tham chiếu
- Script `scripts/corpus/eval_rules.py`: chạy `load_corpus` trên `data/corpus_flat/`, so quan hệ parser với
  `reference_graph.jsonl` (khớp theo kind + src doc + dst doc, và theo khoản khi có `src_loc`/`dst_loc`).
  Báo precision / recall / F1 theo loại quan hệ, tách hai tập:
  - **tập chỉnh**: các văn bản của 3 nhóm thí điểm ban đầu (Huế tiến sĩ, Nha Trang tiến sĩ, Chính phủ quy hoạch vùng;
    tra `data/corpus_pilot_report.md` để lấy danh sách doc_key);
  - **tập giữ lại**: mọi văn bản còn lại.
  Chỉ được nhìn lỗi trên tập chỉnh khi sửa regex; số trên tập giữ lại là số báo cáo trong đề án. Ghi rõ là số tạm thời
  vì đồ thị tham chiếu chưa kiểm thủ công.
- Báo thêm: số văn bản, số đoạn, phân bố số đoạn/văn bản, số văn bản 0 đoạn, thiếu số, thiếu ngày; trước và sau khi sửa.

## Phần 4. Kiểm tra
- `pytest` offline xanh. Được chạy `pytest -m hippo` (đọc cache, demo) để xác nhận hồi quy legacy; báo kết quả.
- KHÔNG lập chỉ mục HippoRAG trên kho thật trong nhiệm vụ này (tốn tiền, để bước sau).
- Báo lại: bảng P/R/F1 (tập chỉnh / tập giữ lại), bảng trước–sau của parser, hash các commit. Rồi dừng.

Không có UI trong nhiệm vụ này; nếu sau này có UI thì không dùng emoji, chỉ dùng icon (Lucide React).
