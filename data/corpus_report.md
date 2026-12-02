# Báo cáo thu thập kho văn bản hành chính thật

Ngày tham chiếu: 2026-12-02. Tổng: **93 văn bản đạt**, 8 nhóm, 540 tệp bị từ chối.

## Quy tắc thu thập và gom nhóm (cho mục 3.1.1)

- Phạm vi: 7 loại văn bản hành chính theo Điều 7 Nghị định 30/2020/NĐ-CP; không thu văn bản QPPL (ghi `external_refs.jsonl`); nguồn là vanban.chinhphu.vn (số ký hiệu không có năm) và trang .edu.vn của trường (kể cả trang khoa, phòng ban); không dùng trang tổng hợp bên thứ ba.
- Chỉ nhận DOCX/PDF có lớp chữ (≥ 300 ký tự/trang, ≥ 80% trang có chữ), không vỡ mã TCVN3/VNI, có thể thức (Số, ngày, tên loại). Không OCR. Bản chưa ghi số/ngày chỉ nhận khi số/ngày lấy được từ chính tệp hoặc từ nguồn chính thức kiểm chứng được (ghi ở `so_ngay_nguon`).
- Nhóm hợp lệ: ≥ 3 văn bản liên thông qua bất kỳ quan hệ trong kho (ban hành kèm theo, sửa đổi, bổ sung, thay thế, bãi bỏ, căn cứ, dẫn chiếu), role `member`.
- Văn bản nhiễu (`role: distractor`): văn bản đơn lẻ đã đạt kiểm tra, tối đa 40% kho; ưu tiên loại văn bản hiếm rồi văn bản mới. Phần dư bị loại. Câu hỏi chỉ sinh từ nhóm; văn bản nhiễu tăng độ khó truy xuất theo thiết lập distractor của HotpotQA/MuSiQue.
- Phụ lục và biểu mẫu tách sang `appendix/`, không đưa vào `corpus_flat`.

Kho: 56 văn bản thành viên nhóm + 37 văn bản nhiễu (40%).

## Theo loại văn bản

| loại | số văn bản | tỉ lệ |
|---|---|---|
| Quyết định | 48 | 52% |
| Quy định | 29 | 31% |
| Quy chế | 11 | 12% |
| Thông báo | 3 | 3% |
| Hướng dẫn | 2 | 2% |

## Theo cơ quan ban hành

| cơ quan | số văn bản |
|---|---|
| Đại học Huế | 72 |
| Trường Đại học Nha Trang | 7 |
| Trường Đại học Cần Thơ | 6 |
| Trường Đại học Khoa học, Đại học Huế | 2 |
| Thủ tướng Chính phủ | 2 |
| Trường Đại học Sư phạm, Đại học Đà Nẵng | 2 |
| Trường Đại học Công nghệ Thông tin | 1 |
| Đại học Hồng Đức | 1 |

## Theo tên miền nguồn

| tên miền | số văn bản |
|---|---|
| hueuni.edu.vn | 69 |
| ntu.edu.vn | 7 |
| ctu.edu.vn | 6 |
| edu.vn | 5 |
| chinhphu.vn | 2 |
| ued.udn.vn | 2 |
| uit.edu.vn | 1 |
| hdu.edu.vn | 1 |

## Theo năm ban hành

| năm | số văn bản |
|---|---|
| 2008 | 1 |
| 2013 | 2 |
| 2016 | 1 |
| 2017 | 2 |
| 2019 | 1 |
| 2021 | 11 |
| 2022 | 11 |
| 2023 | 12 |
| 2024 | 3 |
| 2025 | 9 |
| 2026 | 19 |
| ? | 21 |

## Hiệu lực

- Đã hết hiệu lực hoặc có khoản bị sửa/bãi bỏ/thay thế (theo đồ thị tham chiếu và nguồn): **6** (bị thay thế/bãi bỏ 5, có khoản bị sửa đổi/bổ sung 1, nguồn ghi hết hiệu lực 0). Mục tiêu ≥ 30.

## Nhóm: kích thước và độ dài chuỗi quan hệ

- Số nhóm: 8 (mục tiêu 25–40; yêu cầu đã duyệt ≥ 20).
- Nhóm ≥ 4 văn bản: 6; ≥ 3 văn bản: 8.
- Nhóm có chuỗi ≥ 3 văn bản nối tiếp: 5 (mục tiêu ≥ 15).

| độ dài chuỗi dài nhất | số nhóm |
|---|---|
| 2 | 3 |
| 3 | 3 |
| 4 | 2 |

| group_id | số văn bản |
|---|---|
| dh-hue-tuyen-sinh-va-dao-tao-trinh-do-2021 | 26 |
| dh-hue-ban-hanh-quy-dinh-dieu-kien-trinh-2022 | 6 |
| dh-hue-ban-hanh-quy-dinh-cach-lap-so-2025 | 5 |
| dh-hue-ve-dieu-kien-trinh-tu-thu-tuc | 5 |
| dh-hue-ban-hanh-quy-che-tuyen-sinh-dai-2023 | 4 |
| dh-hue-ve-viec-phan-cong-nhiem-vu-cua-2022 | 4 |
| nha-trang-tien-si | 3 |
| dh-hue-dao-tao-tu-xa-trinh-do-dai | 3 |

## Tệp bị từ chối theo lý do

| lý do | số tệp |
|---|---|
| ảnh quét | 361 |
| bản chưa ghi số/ngày (không có nguồn bổ sung) | 85 |
| dữ liệu cá nhân | 37 |
| cô lập (không thuộc nhóm ≥ 3) | 26 |
| khác | 10 |
| .doc cũ | 9 |
| vỡ mã font | 6 |
| không tải được | 5 |
| trang có chữ quá ít | 1 |

## Nguồn của số/ngày ban hành

| nguồn | số văn bản |
|---|---|
| file | 58 |
| listing_page | 35 |

- Văn bản có phụ lục tách riêng: 18; văn bản có trang ảnh bị bỏ (missing_pages): 11.

## Văn bản parser tách lỗi (vihippo.corpus.load_corpus)

- 0 đoạn: 2: distractor__90_hd_x_huong_dan_viet_va_trinh_bay_luan_van.txt, distractor__90_quy_dinh_121_qd_121_2016_quy_dinh_trinh_bay_luan.txt
- thiếu Số: 20: dh-hue-dao-tao-tu-xa-trinh-do-dai__90b_quy_dinh_x_quyet_dinh_ve_viec_ban_hanh_quy_dinh_kem_theo.txt, dh-hue-dao-tao-tu-xa-trinh-do-dai__91_quy_dinh_x_quyet_dinh_ve_viec_ban_hanh_quy_dinh.txt, dh-hue-ve-dieu-kien-trinh-tu-thu-tuc__90b_quy_dinh_x_quyet_dinh_ban_hanh_quy_dinh_dieu_kien_kem_theo.txt, dh-hue-ve-dieu-kien-trinh-tu-thu-tuc__90b_quy_dinh_x_quyet_dinh_ban_hanh_quy_dinh_ve_dao_kem_theo.txt, distractor__90_hd_x_huong_dan_viet_va_trinh_bay_luan_van.txt, distractor__90_quy_che_x_quy_che_dao_tao_trinh_do_dai_hoc.txt, distractor__90_quy_che_x_quyet_dinh_990_qd_dhct_ngay_06_4_2022_ve_viec.txt, distractor__90_quy_dinh_x_quy_dinh_dinh_kem.txt, distractor__90b_quy_che_x_quyet_dinh_ve_viec_ban_hanh_quy_che_kem_theo.txt, distractor__90b_quy_dinh_x_quyet_dinh_ban_hanh_quy_dinh_cach_lap_kem_theo.txt, distractor__90b_quy_dinh_x_quyet_dinh_ban_hanh_quy_dinh_dam_bao_kem_theo.txt, distractor__90b_quy_dinh_x_quyet_dinh_ban_hanh_quy_dinh_ve_chuan_kem_theo.txt ...
- không có ngày: 19: dh-hue-dao-tao-tu-xa-trinh-do-dai__90b_quy_dinh_x_quyet_dinh_ve_viec_ban_hanh_quy_dinh_kem_theo.txt, dh-hue-dao-tao-tu-xa-trinh-do-dai__91_quy_dinh_x_quyet_dinh_ve_viec_ban_hanh_quy_dinh.txt, dh-hue-ve-dieu-kien-trinh-tu-thu-tuc__90b_quy_dinh_x_quyet_dinh_ban_hanh_quy_dinh_dieu_kien_kem_theo.txt, dh-hue-ve-dieu-kien-trinh-tu-thu-tuc__90b_quy_dinh_x_quyet_dinh_ban_hanh_quy_dinh_ve_dao_kem_theo.txt, distractor__90_quy_che_x_quy_che_dao_tao_trinh_do_dai_hoc.txt, distractor__90_quy_che_x_quyet_dinh_990_qd_dhct_ngay_06_4_2022_ve_viec.txt, distractor__90_quy_dinh_x_quy_dinh_dinh_kem.txt, distractor__90b_quy_che_x_quyet_dinh_ve_viec_ban_hanh_quy_che_kem_theo.txt, distractor__90b_quy_dinh_x_quyet_dinh_ban_hanh_quy_dinh_cach_lap_kem_theo.txt, distractor__90b_quy_dinh_x_quyet_dinh_ban_hanh_quy_dinh_dam_bao_kem_theo.txt, distractor__90b_quy_dinh_x_quyet_dinh_ban_hanh_quy_dinh_ve_chuan_kem_theo.txt, distractor__90b_quy_dinh_x_quyet_dinh_ban_hanh_quy_dinh_ve_cong_kem_theo.txt ...


## Mẫu thăm dò 50 tệp (chạy lại)

Tỉ lệ theo tệp; kết quả chỉ là sàng lọc ban đầu, chưa xác nhận quan hệ và dữ liệu cá nhân.

| Cơ sở | Tệp đạt / tệp thăm dò |
|---|---:|
| Trường Đại học VinUni | 1/1 |
| Đại học Bách khoa Hà Nội | 1/5 |
| Đại học Công nghiệp Hà Nội | 1/2 |
| Đại học Công nghiệp TP.HCM | 1/1 |
| Đại học Công nghệ Thông tin | 1/1 |
| Đại học Cần Thơ | 3/6 |
| Đại học Huế | 1/4 |
| Đại học Hồng Đức | 2/4 |
| Đại học Khoa học Tự nhiên TP.HCM | 0/1 |
| Đại học Kinh tế - Kỹ thuật Công nghiệp | 0/1 |
| Đại học Kinh tế Quốc dân | 0/1 |
| Đại học Luật TP.HCM | 0/1 |
| Đại học Nguyễn Tất Thành | 0/1 |
| Đại học Nha Trang | 3/4 |
| Đại học Quốc gia Hà Nội | 1/2 |
| Đại học Sư phạm Hà Nội 2 | 3/3 |
| Đại học Sư phạm Kỹ thuật TP.HCM | 2/2 |
| Đại học Sư phạm TP.HCM | 0/1 |
| Đại học Thủ Dầu Một | 0/1 |
| Đại học Tây Nguyên | 0/1 |
| Đại học Tôn Đức Thắng | 0/1 |
| Đại học Vinh | 0/1 |
| Đại học Văn Hiến | 1/1 |
| Đại học Đồng Tháp | 0/4 |

## Cần quyết định

- Các mục gắn cờ dữ liệu cá nhân theo tiêu đề hoặc nội dung cần kiểm tra thủ công; không tính vào kho.
- HaUI: 9 PDF tại danh mục sau đại học là ảnh quét; không OCR. Cần tìm bản có lớp chữ ở nguồn chính thức khác.
- Cần Thơ: 57 tệp từ trang văn bản; phần lớn là ảnh quét hoặc thiếu số/ngày, hai văn bản từ cùng một PDF được nhận sau kiểm tra.
- Hồng Đức: đã xem trang không có chữ của hai tệp mẫu. Một trang trống được chấp nhận; tệp còn lại thiếu trang quyết định và một trang nội dung, tạm không nhận.
- Nha Trang: quyết định 728/QĐ-ĐHNT năm 2015 tại danh mục là PDF ảnh quét; không OCR.
- Đại học Sư phạm Kỹ thuật TP.HCM: hai tệp mới không đạt lớp chữ hoặc thể thức.
- Nha Trang: 23 tệp mới từ các danh mục đào tạo không qua kiểm tra lớp chữ hoặc thể thức; tiếp tục tìm nguồn khác.
