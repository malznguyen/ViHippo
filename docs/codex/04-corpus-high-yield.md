# Nhiệm vụ cho Codex: đào nguồn tỉ lệ cao + chuỗi đại học vùng (98 → ≥ 250 văn bản)

Tiếp nối `docs/codex/03-continue-corpus.md` (đọc lại nó và `docs/codex/02-crawl-real-corpus.md`; mọi ràng buộc bất
biến vẫn giữ: không OCR, chỉ trang Chính phủ và trang chính thức của trường đại học, không QPPL, không dữ liệu cá nhân,
robots + 1 req/2s, không `verify=False`, đồ thị tham chiếu độc lập không import `vihippo`, không sửa `vihippo/`).
Trạng thái xuất phát: commit `2268432`, 98 văn bản, 10 nhóm, 3.696 đoạn (xem `data/corpus_report.md`).

## Hạn chót và điều kiện dừng

Dừng khi **đạt 250 văn bản** hoặc **22:00 ngày 03/12/2026 (giờ Việt Nam)**, cái nào tới trước. Khi dừng: chạy
`refgraph_extract.py`, `cluster.py`, `flatten.py`, `corpus_report.py`, commit, báo bảng như lượt trước rồi DỪNG HẲN.
Kho sau đó được đóng băng.

## Thay đổi chiến lược

### 1. Ngừng đào nguồn tỉ lệ thấp
Đại học Huế (hệ thống qlvb, 13%), Thái Nguyên (0/46), ĐH Sư phạm Đà Nẵng (0/29), HaUI (0/9), Cần Thơ (5,7%),
Nha Trang (7,1%): không mở thêm URL mới ở các nguồn này, trừ bước 3 bên dưới.

### 2. Đào sâu nguồn tỉ lệ cao (làm trước)
Theo thứ tự: **ĐH Công nghiệp TP.HCM (10/14)**, **Văn Hiến (6/6)**, **ĐHQG Hà Nội (6/17)**, **Sư phạm Hà Nội 2 (3/8)**,
**Khoa học – ĐH Huế (3/10)**. Với mỗi nguồn: tìm TẤT CẢ trang liệt kê văn bản (phòng Đào tạo, Sau đại học, CTSV, Khảo
thí–ĐBCL, KHCN, Tổ chức–Hành chính, các khoa, trang "Văn bản – Quy chế", "Thông báo"), viết spec, build. Với mỗi quy
chế/quy định lõi: lần đủ QĐ ban hành, QĐ sửa đổi/bổ sung/thay thế/bãi bỏ, và văn bản dẫn chiếu nó.
Sau 2 nguồn đầu, tính lại tỉ lệ giữ theo nguồn và ưu tiên tiếp theo nguồn đang cho nhiều văn bản/giờ nhất.

### 3. Chuỗi đại học vùng / đại học quốc gia (để sinh nhóm và chuỗi dẫn chiếu)
Đại học Huế, ĐHQG Hà Nội, ĐH Đà Nẵng ban hành quy chế/quy định chung; các trường thành viên ban hành thông báo, kế
hoạch, hướng dẫn, quyết định THỰC HIỆN các văn bản đó.
- Liệt kê quy chế/quy định của Đại học Huế, ĐHQGHN, ĐH Đà Nẵng ĐÃ CÓ trong kho (và thêm quy chế cấp đại học vùng/quốc
  gia nếu tải được).
- Trên website chính thức của các trường/khoa thành viên (vd Huế: Y Dược, Sư phạm, Kinh tế, Nông Lâm, Luật, Ngoại ngữ,
  Nghệ thuật, Khoa học; ĐHQGHN: Công nghệ, KHTN, KHXH&NV, Ngoại ngữ, Kinh tế, Giáo dục, Luật, Y Dược; ĐH Đà Nẵng:
  Bách khoa, Kinh tế, Sư phạm, Ngoại ngữ…): tìm văn bản dẫn chiếu các quy chế đó ("theo Quy chế … ban hành kèm theo
  Quyết định số …", "căn cứ Quy định …"). Đây là nguồn chính cho kế hoạch, thông báo, hướng dẫn, công văn đang thiếu.
- Ưu tiên văn bản dẫn chiếu quy chế đã bị sửa đổi/thay thế (để tăng số văn bản chịu ảnh hưởng hiệu lực).

### 4. Nới điều kiện HTML
Bài viết HTML trên website chính thức của trường được nhận nếu có ĐỦ thể thức (Số, ngày ban hành, tên loại, toàn văn;
không phải tin tóm tắt), KHÔNG cần dẫn chiếu văn bản trong kho. Có dẫn chiếu thì vào nhóm; không thì xét làm văn bản
nhiễu theo trần 40%. Khảo sát lại 20 trang HTML Cần Thơ đã gặp theo điều kiện mới. `"format": "html"` như cũ, tính vào
kho chính.

### 5. Cơ cấu
Mục tiêu: Quyết định ≤ 40%, có kế hoạch và công văn. Khi đã gần trần, ưu tiên nhận thông báo/kế hoạch/hướng dẫn/công
văn hơn quyết định mới. Văn bản nhiễu ≤ 40% như cũ.

### 6. Bản thiếu Số/ngày (102 lượt)
Với các nguồn ở mục 2 và 3, tra trang liệt kê chính thức của cùng cơ quan để bổ sung số/ngày theo đúng quy tắc
`supplement.py` (có câu trích kiểm chứng). Không đoán.

## Kỹ thuật
- Một commit cho mỗi nguồn hoặc mỗi lô; test offline + `ruff check .` sạch.
- Thêm `docs/codex/` vào Git (các tài liệu nhiệm vụ 01–04) trong commit đầu tiên.
- Thư mục tạm `.corpus_recovery`: thêm vào `.gitignore`, không cần xoá.
- Báo cáo cuối thêm: tỉ lệ giữ theo nguồn, số văn bản/giờ theo nguồn, và danh sách văn bản parser tách 0 đoạn hoặc
  thiếu số/ngày (để làm nhiệm vụ sửa parser sau).
