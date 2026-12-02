# Báo cáo thu thập kho văn bản hành chính thật

Ngày tham chiếu: 2026-12-02. Tổng: **93 văn bản đạt**, 8 nhóm, 570 lượt xử lý bị từ chối.

## So sánh theo định dạng

| Chỉ số | Chỉ DOCX/PDF | Kể cả HTML + DOC chuyển đổi |
|---|---|---|
| Văn bản | 93 | 93 |
| Đoạn theo load_corpus | 3323 | 3323 |
| Nhóm | 8 | 8 |
| Nhóm có quan hệ thay đổi hiệu lực | 4 | 4 |
| Nhóm có chuỗi ≥ 3 văn bản | 5 | 5 |
| Văn bản chịu ảnh hưởng hiệu lực | 6 | 6 |
| Văn bản nhiễu | 37/93 (39.8%) | 37/93 (39.8%) |
| Loại văn bản | Quyết định: 44 (47.3%); Quy định: 20 (21.5%); Quy chế: 19 (20.4%); Thông báo: 8 (8.6%); Hướng dẫn: 2 (2.2%); Kế hoạch: 0 (0.0%); Công văn: 0 (0.0%) | Quyết định: 44 (47.3%); Quy định: 20 (21.5%); Quy chế: 19 (20.4%); Thông báo: 8 (8.6%); Hướng dẫn: 2 (2.2%); Kế hoạch: 0 (0.0%); Công văn: 0 (0.0%) |
| Cơ quan | Đại học Huế: 59 (63.4%); Đại học Công nghiệp TP.HCM: 9 (9.7%); Trường Đại học Nha Trang: 6 (6.5%); Đại học Văn Hiến: 6 (6.5%); Trường Đại học Cần Thơ: 4 (4.3%); Trường Đại học Khoa học, Đại học Huế: 2 (2.2%); Thủ tướng Chính phủ: 2 (2.2%); Đại học Sư phạm Hà Nội 2: 2 (2.2%); Trường Đại học Sư phạm, Đại học Đà Nẵng: 1 (1.1%); Trường Đại học Công nghệ Thông tin: 1 (1.1%); Đại học Hồng Đức: 1 (1.1%) | Đại học Huế: 59 (63.4%); Đại học Công nghiệp TP.HCM: 9 (9.7%); Trường Đại học Nha Trang: 6 (6.5%); Đại học Văn Hiến: 6 (6.5%); Trường Đại học Cần Thơ: 4 (4.3%); Trường Đại học Khoa học, Đại học Huế: 2 (2.2%); Thủ tướng Chính phủ: 2 (2.2%); Đại học Sư phạm Hà Nội 2: 2 (2.2%); Trường Đại học Sư phạm, Đại học Đà Nẵng: 1 (1.1%); Trường Đại học Công nghệ Thông tin: 1 (1.1%); Đại học Hồng Đức: 1 (1.1%) |

Các quan hệ tham chiếu là ứng viên chưa kiểm thủ công. Số chịu ảnh hưởng đếm văn bản, không đếm riêng từng khoản; chuỗi ≥ 3 có thể gồm các quan hệ dẫn chiếu hoặc căn cứ.

Định dạng trong cột tổng: pdf: 92 (98.9%); docx: 1 (1.1%).

## Khoảng cách tới mục tiêu

- Văn bản: còn thiếu ít nhất 157 để đạt ngưỡng 250; vượt ngưỡng 320 là 0.
- Nhóm: còn thiếu ít nhất 12 để đạt 20 nhóm.
- Nhóm có quan hệ thay đổi hiệu lực: còn thiếu ít nhất 6 để đạt 10 nhóm.
- Văn bản chịu ảnh hưởng hiệu lực: còn thiếu ít nhất 24 để đạt 30.
- Nhóm có chuỗi ≥ 3 văn bản: còn thiếu 10 so với mốc tham khảo 15.
- Loại chưa có: Kế hoạch, Công văn.
- Cân bằng loại: cần thêm ít nhất 17 văn bản thuộc loại khác để loại phổ biến nhất không vượt 40%, nếu số của loại đó không tăng.

## Quy tắc thu thập và gom nhóm (cho mục 3.1.1)

- Phạm vi: 7 loại văn bản hành chính theo Điều 7 Nghị định 30/2020/NĐ-CP; không thu văn bản QPPL (ghi `external_refs.jsonl`); nguồn là vanban.chinhphu.vn (số ký hiệu không có năm) và trang .edu.vn của trường (kể cả trang khoa, phòng ban); không dùng trang tổng hợp bên thứ ba.
- PDF phải có lớp chữ (≥ 300 ký tự/trang, ≥ 80% trang có chữ); DOCX, HTML và DOC đã chuyển đổi cũng phải đạt các kiểm tra phù hợp, không vỡ mã TCVN3/VNI, có thể thức (Số, ngày, tên loại). Không OCR. Bản chưa ghi số/ngày chỉ nhận khi số/ngày lấy được từ chính tệp hoặc từ nguồn chính thức kiểm chứng được (ghi ở `so_ngay_nguon`).
- Nhóm hợp lệ: ≥ 3 văn bản liên thông qua bất kỳ quan hệ trong kho (ban hành kèm theo, sửa đổi, bổ sung, thay thế, bãi bỏ, căn cứ, dẫn chiếu), role `member`.
- Văn bản nhiễu (`role: distractor`): văn bản đơn lẻ đã đạt kiểm tra, tối đa 40% kho; ưu tiên loại văn bản hiếm rồi văn bản mới. Phần dư bị loại. Câu hỏi chỉ sinh từ nhóm; văn bản nhiễu tăng độ khó truy xuất theo thiết lập distractor của HotpotQA/MuSiQue.
- Phụ lục và biểu mẫu tách sang `appendix/`, không đưa vào `corpus_flat`.

Kho: 56 văn bản thành viên nhóm + 37 văn bản nhiễu (40%).

## Theo loại văn bản

| loại | số văn bản | tỉ lệ |
|---|---|---|
| Quyết định | 44 | 47% |
| Quy định | 20 | 22% |
| Quy chế | 19 | 20% |
| Thông báo | 8 | 9% |
| Hướng dẫn | 2 | 2% |

## Theo cơ quan ban hành

| cơ quan | số văn bản |
|---|---|
| Đại học Huế | 59 |
| Đại học Công nghiệp TP.HCM | 9 |
| Trường Đại học Nha Trang | 6 |
| Đại học Văn Hiến | 6 |
| Trường Đại học Cần Thơ | 4 |
| Trường Đại học Khoa học, Đại học Huế | 2 |
| Thủ tướng Chính phủ | 2 |
| Đại học Sư phạm Hà Nội 2 | 2 |
| Trường Đại học Sư phạm, Đại học Đà Nẵng | 1 |
| Trường Đại học Công nghệ Thông tin | 1 |
| Đại học Hồng Đức | 1 |

## Theo tên miền nguồn

| tên miền | số văn bản |
|---|---|
| hueuni.edu.vn | 56 |
| edu.vn | 11 |
| iuh.edu.vn | 9 |
| ntu.edu.vn | 6 |
| ctu.edu.vn | 4 |
| chinhphu.vn | 2 |
| hpu2.edu.vn | 2 |
| ued.udn.vn | 1 |
| uit.edu.vn | 1 |
| hdu.edu.vn | 1 |

## Tỉ lệ theo tên miền trường

Mẫu là các URL đã xử lý, không phải mẫu ngẫu nhiên. Một tệp có ít nhất một phần được giữ được tính là đạt; các phần khác của cùng tệp vẫn có thể bị từ chối.

| tên miền | tệp có phần được giữ | tệp đã xử lý | tỉ lệ |
|---|---|---|---|
| hueuni.edu.vn | 50 | 353 | 14.2% |
| ctu.edu.vn | 4 | 70 | 5.7% |
| ntu.edu.vn | 5 | 70 | 7.1% |
| tnu.edu.vn | 0 | 46 | 0.0% |
| ued.udn.vn | 1 | 29 | 3.4% |
| iuh.edu.vn | 9 | 14 | 64.3% |
| uit.edu.vn | 1 | 12 | 8.3% |
| husc.edu.vn | 3 | 10 | 30.0% |
| haui.edu.vn | 0 | 9 | 0.0% |
| hpu2.edu.vn | 2 | 7 | 28.6% |
| chinhphu.vn | 2 | 6 | 33.3% |
| vhu.edu.vn | 6 | 6 | 100.0% |
| hcmute.edu.vn | 0 | 2 | 0.0% |
| huemed-univ.edu.vn | 1 | 2 | 50.0% |
| hdu.edu.vn | 1 | 1 | 100.0% |

## Theo năm ban hành

| năm | số văn bản |
|---|---|
| 2013 | 2 |
| 2017 | 4 |
| 2019 | 1 |
| 2021 | 13 |
| 2022 | 12 |
| 2023 | 14 |
| 2024 | 4 |
| 2025 | 10 |
| 2026 | 23 |
| ? | 10 |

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

## Lượt xử lý bị từ chối theo lý do

Một tệp có thể sinh nhiều văn bản; một phần bị từ chối trong khi phần khác được giữ.

| lý do | số lượt |
|---|---|
| ảnh quét | 366 |
| bản chưa ghi số/ngày (không có nguồn bổ sung) | 90 |
| cô lập (không thuộc nhóm ≥ 3) | 48 |
| dữ liệu cá nhân | 37 |
| khác | 17 |
| vỡ mã font | 6 |
| không tải được | 5 |
| trang có chữ quá ít | 1 |

## Nguồn của số/ngày ban hành

| nguồn | số văn bản |
|---|---|
| file | 61 |
| listing_page | 32 |

- Văn bản có phụ lục tách riêng: 22; văn bản có trang ảnh bị bỏ (missing_pages): 9.

## Văn bản parser tách lỗi (vihippo.corpus.load_corpus)

- 0 đoạn: 1: distractor__90_hd_x_huong_dan_viet_va_trinh_bay_luan_van.txt
- thiếu Số: 10: dh-hue-dao-tao-tu-xa-trinh-do-dai__90b_quy_dinh_x_quyet_dinh_ve_viec_ban_hanh_quy_dinh_kem_theo.txt, dh-hue-dao-tao-tu-xa-trinh-do-dai__91_quy_dinh_x_quyet_dinh_ve_viec_ban_hanh_quy_dinh.txt, dh-hue-ve-dieu-kien-trinh-tu-thu-tuc__90b_quy_dinh_x_quyet_dinh_ban_hanh_quy_dinh_dieu_kien_kem_theo.txt, dh-hue-ve-dieu-kien-trinh-tu-thu-tuc__90b_quy_dinh_x_quyet_dinh_ban_hanh_quy_dinh_ve_dao_kem_theo.txt, distractor__90_hd_x_huong_dan_viet_va_trinh_bay_luan_van.txt, distractor__90_quy_che_x_quyet_dinh_990_qd_dhct_ngay_06_4_2022_ve_viec.txt, distractor__90_quy_che_x_quy_che_dao_tao_trinh_do_dai_hoc.txt, distractor__90b_quy_che_410_p14_kem_theo.txt, distractor__90b_quy_che_x_quyet_dinh_ve_viec_ban_hanh_quy_che_kem_theo.txt, distractor__91_quy_che_x_quyet_dinh_ban_hanh_quy_che_tuyen_sinh.txt
- không có ngày: 9: dh-hue-dao-tao-tu-xa-trinh-do-dai__90b_quy_dinh_x_quyet_dinh_ve_viec_ban_hanh_quy_dinh_kem_theo.txt, dh-hue-dao-tao-tu-xa-trinh-do-dai__91_quy_dinh_x_quyet_dinh_ve_viec_ban_hanh_quy_dinh.txt, dh-hue-ve-dieu-kien-trinh-tu-thu-tuc__90b_quy_dinh_x_quyet_dinh_ban_hanh_quy_dinh_dieu_kien_kem_theo.txt, dh-hue-ve-dieu-kien-trinh-tu-thu-tuc__90b_quy_dinh_x_quyet_dinh_ban_hanh_quy_dinh_ve_dao_kem_theo.txt, distractor__90_quy_che_x_quyet_dinh_990_qd_dhct_ngay_06_4_2022_ve_viec.txt, distractor__90_quy_che_x_quy_che_dao_tao_trinh_do_dai_hoc.txt, distractor__90b_quy_che_410_p14_kem_theo.txt, distractor__90b_quy_che_x_quyet_dinh_ve_viec_ban_hanh_quy_che_kem_theo.txt, distractor__91_quy_che_x_quyet_dinh_ban_hanh_quy_che_tuyen_sinh.txt


## Mẫu thăm dò 50 tệp (chạy lại)

Tỉ lệ theo tệp sau kiểm tra loại, thể thức và sàng lọc dữ liệu cá nhân; mẫu nhỏ, không đại diện. Hai tệp Hồng Đức có trang ảnh đã được xem thủ công: một trang trắng và một tệp thiếu nội dung. Chưa kiểm thủ công toàn bộ quan hệ.

| Cơ sở | Tệp đạt / tệp thăm dò |
|---|---:|
| Trường Đại học VinUni | 0/1 |
| Đại học Bách khoa Hà Nội | 1/5 |
| Đại học Công nghiệp Hà Nội | 1/2 |
| Đại học Công nghiệp TP.HCM | 1/1 |
| Đại học Công nghệ Thông tin | 0/1 |
| Đại học Cần Thơ | 2/6 |
| Đại học Huế | 1/4 |
| Đại học Hồng Đức | 1/4 |
| Đại học Khoa học Tự nhiên TP.HCM | 0/1 |
| Đại học Kinh tế - Kỹ thuật Công nghiệp | 0/1 |
| Đại học Kinh tế Quốc dân | 0/1 |
| Đại học Luật TP.HCM | 0/1 |
| Đại học Nguyễn Tất Thành | 0/1 |
| Đại học Nha Trang | 3/4 |
| Đại học Quốc gia Hà Nội | 1/2 |
| Đại học Sư phạm Hà Nội 2 | 2/3 |
| Đại học Sư phạm Kỹ thuật TP.HCM | 1/2 |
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
- Đã chuyển 9 tệp DOC bằng LibreOffice: 1 quy định và 1 quyết định cùng tệp qua kiểm tra nhưng sau đó vượt trần nhiễu; 7 tệp khác thiếu thể thức hoặc số/ngày; 1 tệp là QPPL, chỉ ghi danh mục ngoài kho.
- Đã khảo sát 20 trang HTML ở Cần Thơ; chưa có trang nào đồng thời đủ thể thức và dẫn chiếu văn bản trong kho.
- Đại học Văn Hiến: đã xét 6 tệp; 5 thông báo và 1 quy chế được chọn làm nhiễu, chưa tìm thấy quan hệ trích dẫn đủ lập nhóm.
- Đại học Sư phạm Hà Nội 2: 2 quy định được giữ làm nhiễu; 4 tệp khác bị từ chối vì ảnh quét hoặc thiếu số/ngày.
- Đại học Công nghiệp TP.HCM: 14 tệp được kiểm tra; 10 văn bản qua kiểm tra, 9 được chọn làm nhiễu. Chưa tìm thấy dẫn chiếu đủ để lập nhóm giữa các bản này.
- Bốn văn bản Huế được viện dẫn trong quan hệ thay thế (1697, 1721, 1795, 1466) chỉ tìm thấy bản ảnh quét trong chỉ mục đã khảo sát; không OCR.
- HPU2: quyết định 505/QĐ-ĐHSPHN2 ghi rõ thay thế quyết định 2789/QĐ-ĐHSPHN2; bản cũ công khai đã gặp là ảnh quét. Quyết định mới đủ chữ và có số/ngày được kiểm chứng từ trang trường, nhưng phần kèm theo còn thiếu số/ngày và quyết định đơn lẻ vượt trần nhiễu.
