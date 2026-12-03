# Nhiệm vụ cho Codex: lượt bổ sung chuỗi hiệu lực (corpus-v1 → v1.1)

Đọc `docs/codex/02`, `03`, `04` và `data/corpus_report.md`. Mọi ràng buộc bất biến giữ nguyên (không OCR, chỉ trang
Chính phủ và trang chính thức của trường, không QPPL, không dữ liệu cá nhân, robots + 1 req/2s, không `verify=False`,
đồ thị tham chiếu không import `vihippo`, không sửa `vihippo/`).

## Bước 0. Đóng băng bản hiện tại
`git tag corpus-v1 d32cf6b` (250 văn bản). Không xoá, không sửa, không đổi role của văn bản nào đã có trong corpus-v1;
lượt này CHỈ CỘNG THÊM.

## Mục tiêu duy nhất: chuỗi hiệu lực
Hiện chỉ 6 văn bản chịu ảnh hưởng hiệu lực trong 4 nhóm (cần ≥ 30 văn bản hoặc khoản, ≥ 10 nhóm). Chỉ nhận văn bản mới
nếu nó thuộc một trong các trường hợp:
a. QĐ sửa đổi, bổ sung, thay thế, bãi bỏ một văn bản ĐÃ có trong kho; hoặc văn bản cũ bị một văn bản trong kho
   thay thế/bãi bỏ (vd quy chế cũ mà quy chế trong kho đã thay thế).
b. Một chuỗi mới trọn vẹn ≥ 3 văn bản có ít nhất một quan hệ sửa đổi/bổ sung/thay thế/bãi bỏ (vd QĐ ban hành + quy chế
   + QĐ sửa đổi), kèm văn bản dẫn chiếu nếu có.
c. Kế hoạch hoặc công văn dẫn chiếu văn bản đã có trong kho (đang có 0 mỗi loại).
Không nhận văn bản nhiễu mới. Không nhận văn bản mới của Trường Đại học Văn Hiến (đã chiếm 50% kho).

Nguồn gợi ý theo thứ tự: (1) với mỗi quy chế/quy định lõi trong kho, đọc điều khoản thi hành và phần căn cứ để biết nó
thay thế văn bản nào, rồi tìm văn bản đó và các QĐ sửa đổi nó trên cùng website; (2) ĐHQG Hà Nội và trường thành viên
(sửa đổi quy chế thường xuyên); (3) Đại học Huế và trường thành viên; (4) Công nghiệp TP.HCM, Sư phạm Hà Nội 2, Nha Trang,
Cần Thơ, Bách khoa Hà Nội.

## Đếm hiệu lực theo khoản
Trong `corpus_report.py`, ngoài số văn bản, đếm thêm số KHOẢN chịu ảnh hưởng (bị sửa, bãi bỏ, hoặc thuộc văn bản hết
hiệu lực), lấy từ `reference_graph.jsonl` (có `dst_loc`), không dùng `vihippo`.

## Dừng
Dừng khi đạt ≥ 30 văn bản/khoản chịu ảnh hưởng và ≥ 10 nhóm có quan hệ thay đổi hiệu lực, hoặc đã thêm 50 văn bản, hoặc
22:00 ngày 03/12/2026, cái nào tới trước. Chạy refgraph_extract, cluster, flatten, corpus_report; commit; `git tag
corpus-v1.1`. Báo bảng so sánh corpus-v1 với corpus-v1.1: số văn bản, số đoạn, số nhóm, số nhóm có quan hệ thay đổi hiệu
lực, số văn bản và số khoản chịu ảnh hưởng, cơ cấu loại, tỉ lệ Văn Hiến. Rồi DỪNG.

Test offline + `ruff check .` sạch sau mỗi commit. Không có UI trong nhiệm vụ này; nếu sau này có UI thì không dùng emoji,
chỉ dùng icon (Lucide React).
