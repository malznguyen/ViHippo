# Khảo sát nguồn và nhóm ứng viên (bước 1)

Ngày khảo sát: 2026-12-02. Chỉ đã tải và kiểm tra các tệp ghi "đã thử". Các dòng "chưa thử" là ứng viên tìm thấy qua
tìm kiếm, chưa tải. Tỉ lệ nhận của lần thử là số mẫu nhỏ (17 tệp), không ngoại suy được thành ước lượng chắc chắn.

## Phát hiện về nguồn (ảnh hưởng tới khả năng đạt ~300 văn bản)

1. **Cổng TTĐT Chính phủ (vanban.chinhphu.vn, mục chỉ đạo điều hành, classid=2).** robots.txt cho phép. Tệp PDF ở
   `datafiles.chinhphu.vn`. Quyết định/công văn ngắn (1–6 trang) thường có lớp văn bản; văn bản dài (vài chục trang) và các
   quyết định của Ban Chỉ đạo thường là **PDF ảnh quét** (0 ký tự/trang): 4/10 mẫu bị loại, đều theo quy tắc không OCR.
   Rất ít chuỗi sửa đổi/thay thế *trong cùng nguồn*; phần lớn là văn bản đơn lẻ, thông báo kết luận, công văn.
2. **Web trường đại học thường đăng bản chưa ghi số/ngày** ("Số: /QĐ-ĐHH", "ngày tháng 8 năm 2022"): 5/17 tệp thử
   (tất cả của Đại học Huế: QĐ sửa đổi 2022, QĐ sửa đổi 2023, 2 thông báo tuyển sinh NCS). Theo quy tắc thể thức, các tệp này
   bị từ chối. Đây chính là các văn bản sửa đổi cần cho chuỗi hiệu lực, nên là **rủi ro lớn nhất** cho mục tiêu "≥ 15 nhóm có
   chuỗi ≥ 3 văn bản". Cần quyết định của anh (xem báo cáo thí điểm).
3. Nhiều quy chế/quy định ở trường có **trang bìa hoặc trang cuối là ảnh** (Nha Trang: trang 1 và 23 của QĐ 770/2022). Quy tắc
   "≥ 80% trang có chữ" vẫn nhận, nhưng QĐ ban hành và điều khoản thi hành nằm đúng ở các trang ảnh nên mất.
4. `oga.hcmiu.edu.vn` (ĐH Quốc tế TP.HCM): lỗi chứng chỉ SSL (thiếu chứng chỉ trung gian). Không tắt kiểm tra SSL; chưa tải.
5. Tệp `.doc` cũ có ở nhiều trường (Nha Trang hướng dẫn xét tuyển NCS, UNETI, ĐH Đồng Tháp): bị loại.

## Nhóm ứng viên

| group_id | nguồn | văn bản dự kiến | chuỗi | trạng thái |
|---|---|---|---|---|
| hue-tien-si | hueuni.edu.vn, husc.edu.vn, huemed-univ.edu.vn | QĐ 1528/2021 (chỉ có Quy chế kèm), QĐ 1858/2021 + Quy định dự bị TS, QĐ 1115/2022 sửa đổi, QĐ 70/2023 sửa đổi-bãi bỏ, TB tuyển sinh NCS 2024/2026 | ban hành → sửa đổi → sửa đổi/bãi bỏ → thông báo dẫn chiếu | đã thử: nhận 3/8 (các QĐ sửa đổi và TB thiếu Số/ngày) |
| hue-thac-si | huemed-univ.edu.vn, qldh.hueuni.edu.vn | Quy chế 1538/2021 (kèm), QĐ 380/2024 sửa đổi Khoản 4 Điều 13 | ban hành → sửa đổi | tải được cả hai, chưa đưa vào pilot |
| nha-trang-tien-si | pdtsaudaihoc.ntu.edu.vn, phongdbcl.ntu.edu.vn | QĐ 780/2013 + Quy định, Quy định 597/2017, QĐ 598/2017 (tuyển sinh), Quy chế 770/2022, Quy chế ThS 771/2022 | thay thế liên tiếp 2013 → 2017 → 2022 | đã thử: nhận 4/6 |
| nha-trang-thac-si | pdtsaudaihoc.ntu.edu.vn | Quy chế ThS 771/2022 | đơn lẻ | chưa thử |
| hong-duc-dai-hoc | media.hdu.edu.vn | QĐ 906/2021 (chưa tìm thấy), QĐ sửa đổi 2023, QĐ 411/2023 đo lường CĐR, QĐ 847/2024 | ban hành → sửa đổi | đã thử 2 tệp: đều là bản chưa ghi số/ngày, từ chối |
| hcmiu-thac-si | oga.hcmiu.edu.vn | QĐ 108/2022 Quy định ThS, QĐ 543/2024 sửa đổi, QĐ 21/QĐ-ĐHQG sửa đổi quy chế tuyển sinh ThS-TS | ban hành → sửa đổi | chặn bởi lỗi SSL |
| can-tho-dai-hoc | ctu.edu.vn | QĐ 3666/2017 quy định học vụ liên thông (bản "có sửa đổi") | nhiều lần sửa | tải được, chưa phân tích |
| chinhphu-quy-hoach-vung-2026 | vanban.chinhphu.vn | QĐ-TTg 2333, 2334 (Chương trình thực hiện Quy hoạch vùng, thay thế QĐ 2024) và các QĐ cùng loại (2335, 2336, …) | thay thế văn bản cũ ngoài kho | đã thử: nhận 2/3; chuỗi nằm ngoài kho |
| chinhphu-bcd-chong-buon-lau | vanban.chinhphu.vn | QĐ 31/QĐ-BCĐ (2014), 264/QĐ-BCĐ389 (2017), 66/QĐ-BCĐ (2026) | quy chế → sửa đổi → thay thế | đã thử: ảnh quét, từ chối |
| dhqg-hcm, hust, neu, ueh, ... | web trường | thạc sĩ/tiến sĩ/đại học, học phí, học bổng | chưa khảo sát | chưa thử |

## Ước lượng

Với tỉ lệ nhận khoảng một nửa trên mẫu 17 tệp và chuỗi sửa đổi hay bị mất do thiếu số/ngày, đạt ~300 văn bản ở 25–40
nhóm **chưa chắc chắn** nếu giữ nguyên các quy tắc loại. Cần khảo sát thêm ít nhất 8–10 trường và quyết định về bản thiếu
số/ngày trước khi chạy hàng loạt.
