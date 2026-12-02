# Nhiệm vụ cho Codex: tiếp tục thu thập kho văn bản thật (từ 70 lên ~300 văn bản)

Đây là session mới. Một agent khác đã làm phần đầu nhiệm vụ thu thập và đã hết lượt; mày tiếp quản. Đọc theo thứ tự:
1. `README.md` (dự án ViHippo, đề án thạc sĩ về truy xuất đa bước trên văn bản hành chính tiếng Việt).
2. `docs/codex/02-crawl-real-corpus.md`: nhiệm vụ gốc (phạm vi, định dạng txt, manifest, đồ thị tham chiếu,
   ràng buộc). Mọi ràng buộc trong đó vẫn còn hiệu lực, TRỪ những gì tài liệu này ghi đè.
3. `data/corpus_report.md`: trạng thái kho hiện tại.
4. Code đã có trong `scripts/corpus/` (đọc trước khi viết mới, dùng lại tối đa): `http_cache.py` (robots, 1 req/2s,
   retry, cache, chứng chỉ trung gian AIA), `check_text_layer.py`, `convert.py`, `pdf_meta.py`, `supplement.py`,
   `build_corpus.py` (`--resume`), `cluster.py`, `refgraph_extract.py`, `check_reference_graph.py`, `flatten.py`,
   `corpus_report.py`, `qlvb_hue.py`, `discover.py`, `cand_spec.py`, các spec nguồn trong `scripts/corpus/specs/*.json`.
   Test: `tests/test_corpus_scripts.py`.

**Không sửa `vihippo/`** (lõi phương pháp; sửa parser là một nhiệm vụ khác). Không sửa `third_party/`.

## Trạng thái hiện tại (commit `9124c90`)

- 70 văn bản đạt, 7 nhóm (53 thành viên + 17 nhiễu), 2040 đoạn theo `load_corpus`. 470 tệp bị từ chối, chủ yếu vì
  PDF ảnh quét (295).
- Cơ cấu lệch: Quyết định 61%; thông báo 3, hướng dẫn 2, kế hoạch 0, công văn 0. Đại học Huế chiếm 55/70.
- Chỉ 5 nhóm có chuỗi sửa đổi/bổ sung/thay thế/bãi bỏ; 6 văn bản/khoản chịu ảnh hưởng hiệu lực.
- Đồ thị tham chiếu 99 quan hệ (55 lập tay, 44 do `refgraph_extract.py`), đều `verified: false`.
- Đã thử và KHÔNG làm tiếp:
  - vanban.chinhphu.vn chạy lớn: thăm dò 59 văn bản cá biệt 2020–2026, chỉ 7% có lớp chữ, 0 chuỗi. Giữ nhóm Chính
    phủ đang có, không crawl thêm.
  - Tìm kiếm web theo từ khoá: chỉ ra quy chế đơn lẻ, không ra chuỗi.
  - saa.neu.edu.vn chặn bot; oga.hcmiu.edu.vn không dựng được chuỗi chứng chỉ: bỏ qua.

## Mục tiêu: KHÔNG được hạ

~300 văn bản đạt (chấp nhận 250–320), ≥ 20 nhóm, ≥ 10 nhóm có chuỗi sửa đổi/bổ sung/thay thế/bãi bỏ, ≥ 30 văn bản hoặc
khoản chịu ảnh hưởng hiệu lực, đủ 7 loại văn bản, không loại nào > 40%.

## Ràng buộc bất biến

- KHÔNG OCR dưới bất kỳ hình thức nào. Không lấy PDF ảnh quét, không tự chuyển mã font TCVN3/VNI.
- Nguồn chỉ gồm vanban.chinhphu.vn và website chính thức của trường đại học (kể cả trang khoa, phòng ban thuộc tên miền
  trường). Không trang tổng hợp (thuvienphapluat, luatvietnam, …), không diễn đàn, không trang cá nhân.
- Không lấy văn bản QPPL (chỉ ghi `external_refs.jsonl`). Không lấy văn bản có dữ liệu cá nhân.
- Tuân thủ robots.txt, ≤ 1 request / 2 giây mỗi tên miền, không đăng nhập, không vượt CAPTCHA hay chặn bot,
  không bao giờ `verify=False`.
- Đồ thị tham chiếu lập độc lập: `refgraph_extract.py`, `cluster.py` không được import `vihippo`. Mỗi quan hệ có
  `evidence` trích nguyên văn.
- Số/ngày bổ sung chỉ từ chính tệp, hoặc từ nguồn chính thức kiểm chứng được (`so_ngay_nguon`, `so_ngay_trich`). Không đoán.
- Không đọc/in/commit `.env`. Không commit `data/corpus_raw/`, `data/corpus_cache/`.
- Không có giao diện trong nhiệm vụ này. Nếu sau này có UI: không dùng emoji trong giao diện, chỉ dùng icon (Lucide React).

## Việc cần làm (mỗi bước một commit, test offline + `ruff check .` sạch sau mỗi commit)

### Bước 1. Nâng trần văn bản nhiễu lên 40%

Trong `cluster.py`: trần `role: distractor` từ 25% lên **≤ 40%** kho. Nhận lại các văn bản đã bị loại với lý do "cô lập
vượt hạn mức nhiễu" (khoảng 82 văn bản, đã đạt mọi kiểm tra khác), ưu tiên loại văn bản hiếm rồi văn bản mới. Câu hỏi về
sau chỉ sinh từ nhóm; văn bản nhiễu chỉ làm kho truy xuất khó hơn, giống distractor setting của HotpotQA/MuSiQue (bộ dữ
liệu HippoRAG dùng). Ghi lý do này vào `corpus_report.md`. Chạy lại gom nhóm, flatten, report.

### Bước 2. Crawl có hệ thống trang văn bản của các trường có chuỗi

Không đi qua tìm kiếm. Với mỗi trường: tìm trang liệt kê văn bản/quy chế của phòng Đào tạo, phòng Đào tạo Sau đại học,
phòng Công tác sinh viên, phòng Khảo thí và Đảm bảo chất lượng, phòng Khoa học Công nghệ, các khoa; viết spec
`scripts/corpus/specs/<trường>.json` theo mẫu các spec đã có, rồi build bằng `build_corpus.py`.

Thứ tự ưu tiên:
1. **CTU** (Cần Thơ) và **HaUI** (Đại học Công nghiệp Hà Nội): đã biết có nhiều chuỗi, mới khai thác một phần. Làm hết.
2. **Nha Trang** (thăm dò 3/4 đạt) và **Hồng Đức** (2/4).
3. 4–6 trường có tỉ lệ đạt cao nhất trong thăm dò (`data/probe_out/`). Trước hết **chạy lại mẫu thăm dò 50 tệp** với bộ
   kiểm tra đã sửa lỗi "QUY CHẾ …" cùng dòng, để có bảng tỉ lệ đạt cập nhật theo trường, rồi chọn.

Với mỗi quy chế/quy định lõi, lần theo đủ chuỗi: QĐ ban hành kèm theo; mọi QĐ sửa đổi, bổ sung, thay thế, bãi bỏ; và
thông báo, hướng dẫn, kế hoạch, công văn dẫn chiếu nó. Ưu tiên chuỗi có hiệu lực thay đổi theo thời gian (quy chế cũ bị
thay thế, khoản bị sửa), vì đó là chỗ đang thiếu nhất (6/30).

Sau mỗi trường: chạy `refgraph_extract.py` cho văn bản mới, `cluster.py`, `corpus_report.py`, commit dữ liệu theo lô.

### Bước 3. Nguồn bổ sung tính vào kho chính

Thu thêm và tính thẳng vào kho chính; giữ cờ định dạng để phân biệt nguồn:

a. **Bài viết HTML nguyên văn** trên website chính thức của trường: thông báo, kế hoạch, hướng dẫn, công văn đăng dạng
   bài viết, có đủ dòng Số, ngày ban hành, tên loại, toàn văn (không lấy tin tóm tắt), và dẫn chiếu văn bản đã có trong
   kho. Lưu HTML gốc vào `data/corpus_raw/`, chuyển txt đúng định dạng như DOCX/PDF, manifest `"format": "html"`.
   Ưu tiên bài ở chính các trường đã có quy chế trong kho (Huế, CTU, HaUI, Nha Trang…), vì đó là nơi tạo chuỗi dẫn chiếu.
b. **Tệp `.doc` cũ** (9 tệp đã gặp và các tệp mới gặp): chuyển sang DOCX bằng LibreOffice headless
   (`soffice --headless --convert-to docx`). Đây là chuyển định dạng, không phải OCR. Sau đó qua đủ kiểm tra như DOCX,
   manifest `"format": "doc-converted"`.
c. `flatten.py`, `cluster.py`, `corpus_report.py` có cờ `--include-formats` (mặc định `docx,pdf,html,doc-converted`). Mọi số liệu báo
   cáo đều có hai bản: "chỉ DOCX/PDF" và "kể cả html + doc-converted".

### Bước 4. Báo cáo và dừng

Cập nhật `data/corpus_report.md` và báo lại trong chat một bảng hai cột ("chỉ DOCX/PDF" | "kể cả html + doc-converted"):
số văn bản, số đoạn theo `load_corpus` trên `data/corpus_flat/`, số nhóm, số nhóm có chuỗi sửa đổi/thay thế/bãi bỏ,
số chuỗi ≥ 3 văn bản nối tiếp, số văn bản/khoản chịu ảnh hưởng hiệu lực, cơ cấu loại văn bản, tỉ lệ nhiễu, cơ cấu theo
trường. Kèm bảng tỉ lệ đạt theo trường và các lý do từ chối. Nói thẳng mục tiêu nào chưa đạt và ước tính còn thiếu bao
nhiêu. Rồi DỪNG, chưa làm gì thêm.

## Khi gặp vướng

Gặp quyết định không có trong tài liệu này hoặc tài liệu 02 (vd nguồn có nhiều văn bản nhưng chỉ dạng ảnh, nguồn đòi đăng
nhập, văn bản nghi là QPPL): ghi vào `data/corpus_report.md` mục "Cần quyết định" và tiếp tục với nguồn khác. Không tự
nới ràng buộc.

## Bổ sung Bước 3 (2026-12-02)

Không cần chờ duyệt: văn bản đạt kiểm tra với `format: html` hoặc `format: doc-converted` được tính thẳng vào kho chính. `--include-formats` mặc định là `docx,pdf,html,doc-converted`. Vẫn giữ trường `format` trong manifest và bảng báo cáo hai cột như Bước 4.
