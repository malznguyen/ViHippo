# Nhiệm vụ cho Claude Code: thu thập kho văn bản hành chính thật (~300 văn bản)

## Bối cảnh

Repo ViHippo là mã nguồn đề án thạc sĩ "Nghiên cứu phương pháp truy xuất đa bước trên đồ thị tri thức văn bản hành chính
tiếng Việt dựa trên HippoRAG". Đọc `README.md` và `docs/codex/01-align-code-with-de-cuong.md` để hiểu hệ thống. Kho hiện
chỉ có 19 văn bản hư cấu (`data/demo/corpus/`). Nhiệm vụ này: thu thập kho thật theo đúng phạm vi đề cương đã duyệt.
**Chỉ thu thập, chuyển định dạng và lập danh mục. Không sửa code trong `vihippo/`.**

## Phạm vi (theo đề cương, không được nới)

- Khoảng **300 văn bản hành chính** theo Điều 7 Nghị định 30/2020/NĐ-CP, chỉ gồm: **quyết định (cá biệt), quy chế,
  quy định, hướng dẫn, kế hoạch, thông báo, công văn**.
- **Không thu thập văn bản quy phạm pháp luật** (luật, nghị định, thông tư, nghị quyết QPPL, quyết định QPPL của Thủ
  tướng). Khi chúng được viện dẫn làm căn cứ thì chỉ ghi số, ký hiệu, trích yếu vào danh mục, không tải file.
- Nguồn: **Hệ thống văn bản của Cổng Thông tin điện tử Chính phủ** (vanban.chinhphu.vn, phần văn bản chỉ đạo điều hành /
  văn bản khác, không lấy QPPL) và **trang thông tin điện tử chính thức của một số trường đại học** (tên miền .edu.vn của
  trường). Không lấy từ trang tổng hợp bên thứ ba (thuvienphapluat, luatvietnam, …) vì không phải nguồn công bố gốc.
- **Chỉ nhận DOCX hoặc PDF có lớp văn bản.** Từ chối: PDF ảnh quét, PDF không trích được chữ, file .doc cũ, ảnh,
  văn bản chỉ có trên HTML mà không có tệp gốc. Không có OCR trong dự án, không được tự thêm OCR.
- **Không lấy văn bản chứa dữ liệu cá nhân**: danh sách học viên/sinh viên/cán bộ, quyết định công nhận tốt nghiệp,
  khen thưởng, kỷ luật, điều động, bổ nhiệm cá nhân, phụ lục có họ tên kèm mã số, ngày sinh. Văn bản chung (quy chế,
  thông báo lịch, hướng dẫn thủ tục) chỉ có chữ ký người ban hành thì được.

## Yêu cầu quan trọng nhất: thu thập theo nhóm có quan hệ

Kho phục vụ câu hỏi đa bước (tối đa 3 bước) và câu hỏi về hiệu lực, nên phải đủ **chuỗi quan hệ** giữa văn bản trong kho.
Thu thập theo **nhóm** (`group_id`), mỗi nhóm xoay quanh một văn bản lõi (thường là một quy chế/quy định), gồm:

- quyết định ban hành kèm theo văn bản lõi;
- các quyết định **sửa đổi, bổ sung** văn bản lõi;
- văn bản **thay thế** văn bản lõi (và chính văn bản cũ bị thay thế), quyết định **bãi bỏ** nếu có;
- thông báo, hướng dẫn, kế hoạch, công văn **dẫn chiếu** văn bản lõi (vd: thông báo đợt bảo vệ dẫn chiếu quy chế).

Mục tiêu phân bổ (gần đúng, báo cáo nếu không đạt):
- 25–40 nhóm; mỗi nhóm ≥ 4 văn bản; ít nhất 15 nhóm có chuỗi dài ≥ 3 văn bản nối tiếp
  (vd: QĐ ban hành → quy chế → QĐ sửa đổi → thông báo dẫn chiếu bản đã sửa).
- Ít nhất 30 văn bản **đã hết hiệu lực** hoặc có khoản đã bị sửa (cần cho câu hỏi hiệu lực theo thời gian).
- Đủ cả 7 loại văn bản; không loại nào quá 40% kho.
- Ít nhất 3 trường đại học khác nhau cộng nguồn Cổng TTĐT Chính phủ.

Gợi ý nguồn có chuỗi tốt: các trường ban hành quy chế đào tạo đại học / thạc sĩ / tiến sĩ mới sau Thông tư 08/2021,
23/2021, 18/2021 của Bộ GD&ĐT, thay thế quy chế cũ rồi sửa đổi tiếp; quy định học phí, học bổng, miễn giảm học phí đổi theo
năm học; quy định đánh giá rèn luyện, chuẩn ngoại ngữ đầu ra; thông báo/kế hoạch tuyển sinh, bảo vệ luận văn dẫn chiếu
quy chế. Các nguồn này chỉ là gợi ý; tự kiểm tra xem văn bản có thật sự công khai và tải được không.

## Phép lịch sự khi crawl

- Tuân thủ `robots.txt`; tối đa 1 request / 2 giây mỗi tên miền; User-Agent ghi rõ mục đích nghiên cứu
  (`ViHippo-research-crawler/0.1 (thesis, HaUI)`), có retry với backoff, timeout.
- Không đăng nhập, không vượt CAPTCHA, không vượt tường phí, không cào trang yêu cầu tài khoản.
- Cache mọi response đã tải để chạy lại không tải lại.

## Kiểm tra lớp văn bản (bắt buộc, tự động)

Viết `scripts/corpus/check_text_layer.py`. Một file chỉ được nhận khi:
- PDF: `pdftotext`/`pypdf`/`pdfplumber` trích được trung bình ≥ 300 ký tự chữ mỗi trang và ≥ 80% số trang có chữ.
- Không phải font cũ TCVN3/VNI bị vỡ mã: tỉ lệ ký tự tiếng Việt có dấu Unicode hợp lệ đủ cao, không có dày đặc các ký tự
  đặc trưng TCVN3/VNI (vd `®`, `¬`, `©`, `ª`, `¸`, `µ`, `¶` xen trong từ, hoặc `aø`, `eá` kiểu VNI). Bị vỡ mã → từ chối,
  không tự chuyển mã.
- Có các dấu hiệu thể thức: dòng `Số: ...` (trừ quy chế/quy định ban hành kèm theo), tên loại văn bản viết hoa, ngày ban hành.
Mọi file bị từ chối vẫn ghi vào `data/corpus_rejected.jsonl` kèm URL và lý do, để báo cáo số liệu thu thập trong đề án.

## Chuyển sang văn bản thuần đúng định dạng của `vihippo/corpus.py`

Xem `data/demo/corpus/*.txt` để thấy định dạng đích, và đọc `vihippo/corpus.py` để biết parser cần gì:
- dòng `Số: <số/ký hiệu>`, dòng địa danh-ngày `..., ngày d tháng m năm y`;
- dòng tên loại văn bản viết hoa riêng một dòng (`QUYẾT ĐỊNH`, `QUY CHẾ`, …) và dòng tiếp theo là trích yếu;
- các dòng `Căn cứ ...;` ở phần đầu;
- `Điều N. <tiêu đề>` mỗi điều một dòng; khoản `1. ...` mỗi khoản một dòng; điểm `a) ...` nối vào khoản của nó;
  văn bản không chia điều (thông báo, kế hoạch, hướng dẫn) giữ các mục `1. ...`.
- Phần đầu DOCX thường là bảng 2 cột (cơ quan | quốc hiệu, số | ngày): làm phẳng thành từng dòng theo thứ tự trên.
- Bỏ: chữ ký, nơi nhận, header/footer, số trang, mục lục. Giữ bảng biểu dạng văn bản thô (mỗi hàng một dòng, ô cách nhau
  ` | `). Chuẩn hoá NFC, bỏ khoảng trắng thừa, giữ nguyên chữ có dấu.
- Một quy chế ban hành kèm theo quyết định: tách thành **2 file** (quyết định + quy chế) như kho demo, quy chế có dòng
  `(Ban hành kèm theo Quyết định số X ngày dd/mm/yyyy của ...)`.

Tên file: `data/corpus/<group_id>/<NN>_<loai>_<so-rut-gon>_<slug>.txt`. Tệp gốc lưu ở `data/corpus_raw/<group_id>/`
(thêm `data/corpus_raw/` vào `.gitignore`; danh mục giữ sha256 để kiểm chứng).

**Lưu ý**: `vihippo/corpus.py` hiện đọc `*.txt` ngay trong thư mục, không đệ quy. Không sửa nó; thêm
`scripts/corpus/flatten.py` tạo `data/corpus_flat/` (bản phẳng, tên file có tiền tố `group_id`) để chạy parser.

## Danh mục và đồ thị tham chiếu

`data/corpus_manifest.jsonl`, mỗi văn bản một dòng:
```json
{"doc_key": "HaUI-QC-TS-2022", "group_id": "haui-thac-si", "so_ky_hieu": "1234/QĐ-ĐHCN", "loai": "Quyết định",
 "trich_yeu": "...", "co_quan": "Trường Đại học Công nghiệp Hà Nội", "ngay_ban_hanh": "2022-08-15",
 "hieu_luc_tu": "2022-09-01", "het_hieu_luc_tu": null, "tinh_trang_theo_nguon": "Còn hiệu lực | Hết hiệu lực | không ghi",
 "source_page": "https://...", "file_url": "https://...", "accessed_at": "2026-12-02", "file_type": "docx|pdf",
 "sha256": "...", "raw_path": "data/corpus_raw/...", "txt_path": "data/corpus/...", "text_check": {"chars_per_page": 1840, "ok": true}}
```

`data/reference_graph.jsonl`, **đồ thị tham chiếu** dùng để sinh câu hỏi sau này, mỗi quan hệ một dòng:
```json
{"src": "1500/QĐ-ĐHCN", "kind": "sua_doi|bo_sung|thay_the|bai_bo|ban_hanh_kem_theo|can_cu|dan_chieu",
 "dst": "1234/QĐ-ĐHCN", "src_loc": "Điều 1 khoản 2", "dst_loc": "Điều 5 khoản 2",
 "evidence": "<câu trích nguyên văn trong văn bản nguồn, ≤ 40 từ>", "effective_from": "2023-01-01", "verified": false}
```
**Ràng buộc chống thiên lệch (giải trình sau thẩm định, Câu hỏi 1):** đồ thị tham chiếu phải được lập **độc lập** với
ViHippoRAG. **Không import `vihippo.corpus` / `vihippo.normalize` hay dùng regex của chúng** để sinh file này. Rút quan hệ
bằng cách đọc văn bản (phần căn cứ, trích yếu, điều khoản sửa đổi/thay thế/bãi bỏ, điều khoản hiệu lực), mỗi quan hệ phải
có `evidence` trích đúng từ văn bản. Để `verified: false`; học viên sẽ kiểm thủ công.
Văn bản QPPL được viện dẫn làm căn cứ: ghi vào `data/external_refs.jsonl` (số, ký hiệu, trích yếu), không tải.

## Các bước và điểm dừng

1. **Khảo sát (chưa tải hàng loạt):** lập `data/corpus_candidates.md`: danh sách nhóm ứng viên, mỗi nhóm có các văn bản
   dự kiến, link trang nguồn, loại file, chuỗi quan hệ dự kiến. Ước số văn bản đạt.
2. **Thí điểm 3 nhóm** (khác nguồn): tải, kiểm tra lớp văn bản, chuyển txt, lập danh mục + đồ thị tham chiếu, chạy
   `flatten.py` rồi chạy `load_corpus` lên `data/corpus_flat/` **chỉ để kiểm tra parser**. Báo cáo với mỗi văn bản: số
   đoạn tách được, có `Số:` / ngày / hiệu lực không, các quan hệ parser rút được so với `reference_graph.jsonl`
   (khớp / thiếu / thừa). **DỪNG và báo cáo** sau bước này, chờ tao duyệt định dạng trước khi chạy hàng loạt.
3. **Hàng loạt** tới khoảng 300 văn bản đạt (dừng ở khoảng 320). Commit theo từng lô nhóm.
4. **Báo cáo cuối** `data/corpus_report.md`: số văn bản theo loại / nguồn / nhóm / năm; số đã hết hiệu lực; phân bố độ dài
   chuỗi quan hệ; số file bị từ chối theo lý do (ảnh quét, vỡ mã font, .doc, dữ liệu cá nhân, trùng); danh sách văn bản
   parser tách lỗi (0 đoạn, thiếu `Số:`, quan hệ thiếu so với đồ thị tham chiếu). Bảng này dùng cho mục 3.1.1 và 3.1.3
   của đề án.

## Ràng buộc kỹ thuật

- Script đặt trong `scripts/corpus/`, Python 3.12, chạy lại được (idempotent), có `--resume`. Thư viện thêm vào
  optional-dependency `corpus` trong `pyproject.toml` (vd `httpx`, `beautifulsoup4`, `python-docx`, `pdfplumber`).
- Trùng lặp: loại theo sha256 và theo `so_ky_hieu` + cơ quan; giữ bản có nguồn gốc chính thức.
- Không đọc/in/commit `.env`. Không commit `data/corpus_raw/`.
- Test offline cho `check_text_layer.py` (PDF có chữ, PDF rỗng chữ, chuỗi TCVN3 vỡ mã) và cho bộ chuyển DOCX → txt
  (dùng file DOCX nhỏ tự tạo trong test). `ruff check .` sạch, `pytest` offline xanh.
- Không có giao diện trong nhiệm vụ này. Nếu sau này có UI: không dùng emoji trong giao diện, chỉ dùng icon (Lucide React).
- Gặp quyết định không có trong tài liệu này (vd một nhóm chỉ có .doc cũ, nguồn chặn crawl): ghi lại và hỏi, không tự nới
  phạm vi.
