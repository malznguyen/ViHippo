# Báo cáo thu thập kho văn bản hành chính thật

Ngày tham chiếu: 2026-12-02. Tổng: **70 văn bản đạt**, 7 nhóm, 470 tệp bị từ chối.

## Quy tắc thu thập và gom nhóm (cho mục 3.1.1)

- Phạm vi: 7 loại văn bản hành chính theo Điều 7 Nghị định 30/2020/NĐ-CP; không thu văn bản QPPL (ghi `external_refs.jsonl`); nguồn là vanban.chinhphu.vn (số ký hiệu không có năm) và trang .edu.vn của trường (kể cả trang khoa, phòng ban); không dùng trang tổng hợp bên thứ ba.
- Chỉ nhận DOCX/PDF có lớp chữ (≥ 300 ký tự/trang, ≥ 80% trang có chữ), không vỡ mã TCVN3/VNI, có thể thức (Số, ngày, tên loại). Không OCR. Bản chưa ghi số/ngày chỉ nhận khi số/ngày lấy được từ chính tệp hoặc từ nguồn chính thức kiểm chứng được (ghi ở `so_ngay_nguon`).
- Nhóm hợp lệ: ≥ 3 văn bản liên thông qua bất kỳ quan hệ trong kho (ban hành kèm theo, sửa đổi, bổ sung, thay thế, bãi bỏ, căn cứ, dẫn chiếu), role `member`.
- Văn bản nhiễu (`role: distractor`): văn bản đơn lẻ đã đạt kiểm tra, tối đa 25% kho; ưu tiên loại văn bản hiếm rồi văn bản mới. Phần dư bị loại.
- Phụ lục và biểu mẫu tách sang `appendix/`, không đưa vào `corpus_flat`.

Kho: 53 văn bản thành viên nhóm + 17 văn bản nhiễu (24%).

## Theo loại văn bản

| loại | số văn bản | tỉ lệ |
|---|---|---|
| Quyết định | 43 | 61% |
| Quy chế | 11 | 16% |
| Quy định | 11 | 16% |
| Thông báo | 3 | 4% |
| Hướng dẫn | 2 | 3% |

## Theo cơ quan ban hành

| cơ quan | số văn bản |
|---|---|
| Đại học Huế | 55 |
| Trường Đại học Nha Trang | 6 |
| Trường Đại học Cần Thơ | 3 |
| Trường Đại học Khoa học, Đại học Huế | 2 |
| Thủ tướng Chính phủ | 2 |
| Trường Đại học Sư phạm, Đại học Đà Nẵng | 1 |
| Trường Đại học Công nghệ Thông tin | 1 |

## Theo tên miền nguồn

| tên miền | số văn bản |
|---|---|
| hueuni.edu.vn | 52 |
| ntu.edu.vn | 6 |
| edu.vn | 5 |
| ctu.edu.vn | 3 |
| chinhphu.vn | 2 |
| ued.udn.vn | 1 |
| uit.edu.vn | 1 |

## Theo năm ban hành

| năm | số văn bản |
|---|---|
| 2013 | 2 |
| 2017 | 1 |
| 2019 | 1 |
| 2021 | 11 |
| 2022 | 9 |
| 2023 | 12 |
| 2024 | 3 |
| 2025 | 7 |
| 2026 | 16 |
| ? | 8 |

## Hiệu lực

- Đã hết hiệu lực hoặc có khoản bị sửa/bãi bỏ/thay thế (theo đồ thị tham chiếu và nguồn): **6** (bị thay thế/bãi bỏ 5, có khoản bị sửa đổi/bổ sung 1, nguồn ghi hết hiệu lực 0). Mục tiêu ≥ 30.

## Nhóm: kích thước và độ dài chuỗi quan hệ

- Số nhóm: 7 (mục tiêu 25–40; yêu cầu đã duyệt ≥ 20).
- Nhóm ≥ 4 văn bản: 6; ≥ 3 văn bản: 7.
- Nhóm có chuỗi ≥ 3 văn bản nối tiếp: 5 (mục tiêu ≥ 15).

| độ dài chuỗi dài nhất | số nhóm |
|---|---|
| 2 | 2 |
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

## Tệp bị từ chối theo lý do

| lý do | số tệp |
|---|---|
| ảnh quét | 295 |
| cô lập (không thuộc nhóm ≥ 3) | 82 |
| bản chưa ghi số/ngày (không có nguồn bổ sung) | 62 |
| khác | 10 |
| .doc cũ | 9 |
| vỡ mã font | 6 |
| không tải được | 5 |
| trang có chữ quá ít | 1 |

## Nguồn của số/ngày ban hành

| nguồn | số văn bản |
|---|---|
| file | 39 |
| listing_page | 31 |

- Văn bản có phụ lục tách riêng: 12; văn bản có trang ảnh bị bỏ (missing_pages): 7.

## Văn bản parser tách lỗi (vihippo.corpus.load_corpus)

- 0 đoạn: 1: distractor__90_hd_x_huong_dan_viet_va_trinh_bay_luan_van.txt
- thiếu Số: 7: dh-hue-ve-dieu-kien-trinh-tu-thu-tuc__90b_quy_dinh_x_quyet_dinh_ban_hanh_quy_dinh_dieu_kien_kem_theo.txt, dh-hue-ve-dieu-kien-trinh-tu-thu-tuc__90b_quy_dinh_x_quyet_dinh_ban_hanh_quy_dinh_ve_dao_kem_theo.txt, distractor__90_hd_x_huong_dan_viet_va_trinh_bay_luan_van.txt, distractor__90_quy_che_x_quy_che_dao_tao_trinh_do_dai_hoc.txt, distractor__90_quy_che_x_quyet_dinh_990_qd_dhct_ngay_06_4_2022_ve_viec.txt, distractor__90b_quy_che_x_quyet_dinh_ve_viec_ban_hanh_quy_che_kem_theo.txt, distractor__91_quy_che_x_quyet_dinh_ban_hanh_quy_che_tuyen_sinh.txt
- không có ngày: 6: dh-hue-ve-dieu-kien-trinh-tu-thu-tuc__90b_quy_dinh_x_quyet_dinh_ban_hanh_quy_dinh_dieu_kien_kem_theo.txt, dh-hue-ve-dieu-kien-trinh-tu-thu-tuc__90b_quy_dinh_x_quyet_dinh_ban_hanh_quy_dinh_ve_dao_kem_theo.txt, distractor__90_quy_che_x_quy_che_dao_tao_trinh_do_dai_hoc.txt, distractor__90_quy_che_x_quyet_dinh_990_qd_dhct_ngay_06_4_2022_ve_viec.txt, distractor__90b_quy_che_x_quyet_dinh_ve_viec_ban_hanh_quy_che_kem_theo.txt, distractor__91_quy_che_x_quyet_dinh_ban_hanh_quy_che_tuyen_sinh.txt

