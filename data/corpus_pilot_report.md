# Báo cáo thí điểm: parser ViHippo trên kho thật

Ngày tham chiếu hiệu lực: 2026-12-02. 11 văn bản trong danh mục, 10 văn bản parser đọc được.

## 1. Từng văn bản

| file | loại | Số | ngày ban hành | hiệu lực | đoạn | Điều | khoản/mục | trạng thái |
|---|---|---|---|---|---|---|---|---|
| chinhphu-quy-hoach-vung-2026__01_qd_2333_chuong_trinh_quy_hoach_vung_dong_bac.txt | QUYẾT ĐỊNH | 2333/QĐ-TTg | 2026-11-28 | 2026-11-28 | 4 | 3 | 2 | valid |
| chinhphu-quy-hoach-vung-2026__02_qd_2334_chuong_trinh_quy_hoach_vung_2334.txt | QUYẾT ĐỊNH | 2334/QĐ-TTg | 2026-11-28 | 2026-11-28 | 4 | 3 | 2 | valid |
| hue-tien-si__01_qd_1858_ban_hanh_quy_dinh_du_bi_tien_si.txt | QUYẾT ĐỊNH | 1858/QĐ-ĐHH | 2021-11-29 | 2021-11-29 | 3 | 3 | 0 | valid |
| hue-tien-si__01b_quy_dinh_1858_quy_dinh_du_bi_tien_si.txt | QUY ĐỊNH | (không) | 2021-11-29 | 2021-11-29 | 33 | 13 | 32 | valid |
| hue-tien-si__02_quy_che_1528_quy_che_tuyen_sinh_dao_tao_tien_si.txt | QUY CHẾ | (không) | 2021-10-08 | 2021-10-08 | 203 | 41 | 201 | valid |
| hue-tien-si__03_qd_1115_sua_doi_quy_che_tien_si_2022.txt | QUYẾT ĐỊNH | 1115/QĐ-ĐHH | 2022-08-02 | 2022-08-02 | 6 | 3 | 4 | valid |
| hue-tien-si__04_qd_70_sua_doi_bai_bo_quy_che_tien_si_2023.txt | QUYẾT ĐỊNH | 70/QĐ-ĐHH | 2023-01-27 | 2023-01-27 | 4 | 3 | 2 | valid |
| nha-trang-tien-si__01_qd_780_quy_dinh_dao_tao_tien_si_2013.txt | QUYẾT ĐỊNH | 780/QĐ-ĐHNT | 2013-06-21 | 2013-06-21 | 3 | 3 | 0 | valid |
| nha-trang-tien-si__02_quy_dinh_597_quy_dinh_dao_tao_tien_si_2017.txt | QUY ĐỊNH | (không) | 2017-07-03 | 2017-07-03 | 171 | 42 | 170 | valid |
| nha-trang-tien-si__04_quy_che_770_quy_che_dao_tao_tien_si_2022.txt | QUY CHẾ | (không) | 2022-07-04 | 2022-07-04 | 187 | 44 | 186 | valid |

Văn bản trong danh mục nhưng parser KHÔNG giữ lại (bị văn bản khác cùng doc_id ghi đè trong `Corpus.docs`, vì doc_id của văn bản không có Số là `loại|trích yếu`): `DHNT-QD-780-2013+1`.

## 2. Quan hệ: parser so với đồ thị tham chiếu

- Đồ thị tham chiếu: 23 quan hệ; parser: 36 quan hệ.
- Khớp: 11; thiếu (đồ thị có, parser không): 12; thừa (parser có, đồ thị không): 25, trong đó 23 là căn cứ tới văn bản ngoài kho (QPPL, ghi ở external_refs) và 2 là thừa thật.

### Khớp

- can_cu: 1858/QĐ-ĐHH -> 1528/QĐ-ĐHH
- ban_hanh: Quy định|Tuyển sinh và đào tạo dự bị tiế -> 1858/QĐ-ĐHH
- dan_chieu: Quy định|Tuyển sinh và đào tạo dự bị tiế -> Quy chế|Tuyển sinh và đào tạo trình độ t
- ban_hanh: Quy chế|Tuyển sinh và đào tạo trình độ t -> 1528/QĐ-ĐHH
- can_cu: 780/QĐ-ĐHNT -> 10/2009/TT-BGDĐT
- can_cu: 2333/QĐ-TTg -> 614/QĐ-TTg
- can_cu: 2334/QĐ-TTg -> 612/QĐ-TTg
- can_cu: 1115/QĐ-ĐHH -> 1528/QĐ-ĐHH
- sua_doi: 1115/QĐ-ĐHH -> Quy chế|Tuyển sinh và đào tạo trình độ t
- sua_doi: 70/QĐ-ĐHH -> Quy chế|Tuyển sinh và đào tạo trình độ t
- can_cu: 70/QĐ-ĐHH -> 1528/QĐ-ĐHH

### Thiếu

- thay_the: 1858/QĐ-ĐHH -> 1697/QĐ-ĐHH (loc: Điều 2): "Quyết định này có hiệu lực kể từ ngày ký và thay thế cho Quyết định số 1697/QĐ-ĐHH ngày 20"
- dan_chieu: 1528/QĐ-ĐHH#kem -> 253/QĐ-ĐHH (loc: Điều 41): "Quyết định số 253/QĐ-ĐHH ngày 11 tháng 3 năm 2015"
- dan_chieu: 1528/QĐ-ĐHH#kem -> 1019/QĐ-ĐHH (loc: Điều 41): "Quyết định số 1019/QĐ-ĐHH ngày 19 tháng 9 năm 2017"
- dan_chieu: 1528/QĐ-ĐHH#kem -> 1695/QĐ-ĐHH (loc: Điều 41): "Quyết định số 1695/QĐ-ĐHH ngày 20 tháng 12 năm 2019"
- ban_hanh_kem_theo: 780/QĐ-ĐHNT#kem -> 780/QĐ-ĐHNT (loc: tiêu đề): "Ban hành kèm theo Quyết định số 780/QĐ-ĐHNT ngày 21/6/2013 của Hiệu trưởng Trường Đại học "
- ban_hanh_kem_theo: 597/QĐ-ĐHNT#kem -> 597/QĐ-ĐHNT (loc: tiêu đề): "Ban hành kèm theo Quyết định số 597/QĐ-ĐHNT ngày 3/7/2017 của Hiệu trưởng Trường Đại học N"
- dan_chieu: 597/QĐ-ĐHNT#kem -> 780/QĐ-ĐHNT#kem (loc: Điều chuyển tiếp, khoản 1): "Quy định đào tạo trình độ tiến sĩ của Trường Đại học Nha Trang ban hành tại Quyết định số "
- ban_hanh_kem_theo: 770/QĐ-ĐHNT#kem -> 770/QĐ-ĐHNT (loc: tiêu đề): "Ban hành kèm theo Quyết định số 770/QĐ-ĐHNT ngày 4/7/2022 của Hiệu trưởng Trường Đại học N"
- thay_the: 2333/QĐ-TTg -> 1281/QĐ-TTg (loc: Điều 2 khoản 1): "thay thế Quyết định số 1281/QĐ-TTg ngày 29 tháng 10 năm 2024 của Thủ tướng Chính phủ"
- thay_the: 2333/QĐ-TTg -> 1337/QĐ-TTg (loc: Điều 2 khoản 1): "Quyết định số 1337/QĐ-TTg của Thủ tướng Chính phủ ban hành Kế hoạch thực hiện Quy hoạch vù"
- thay_the: 2334/QĐ-TTg -> 1131/QĐ-TTg (loc: Điều 2 khoản 1): "thay thế Quyết định số 1131/QĐ-TTg ngày 09 tháng 10 năm 2024 của Thủ tướng Chính phủ"
- bai_bo: 70/QĐ-ĐHH -> 1528/QĐ-ĐHH#kem (loc: Điều 1 khoản 2): "Bãi bỏ điểm d, khoản 8 Điều 10"

### Thừa thật (không phải căn cứ ngoài kho)

- dan_chieu: 2333/QĐ-TTg -> 614/QĐ-TTg: "Quyết định số 614/QĐ-TTg"
- dan_chieu: 2334/QĐ-TTg -> 612/QĐ-TTg: "Quyết định số 612/QĐ-TTg"

### Thừa: căn cứ ngoài kho

1115/QĐ-ĐHH→10/2020/TT-BGDĐT, 1115/QĐ-ĐHH→18/2021/TT-BGDĐT, 1115/QĐ-ĐHH→30/CP, 1115/QĐ-ĐHH→36/NQ-HĐĐH, 1858/QĐ-ĐHH→07/QĐ-ĐHH, 1858/QĐ-ĐHH→10/2020/TT-BGDĐT, 1858/QĐ-ĐHH→18/2021/TT-BGDĐT, 1858/QĐ-ĐHH→20/QĐ-HĐĐH, 1858/QĐ-ĐHH→30/CP, 2333/QĐ-TTg→252/2025/QH15, 2333/QĐ-TTg→70/2026/NĐ-CP, 2333/QĐ-TTg→81/2023/QH15, 2334/QĐ-TTg→252/2025/QH15, 2334/QĐ-TTg→70/2026/NĐ-CP, 2334/QĐ-TTg→81/2023/QH15, 70/QĐ-ĐHH→10/2020/TT-BGDĐT, 70/QĐ-ĐHH→18/2021/TT-BGDĐT, 70/QĐ-ĐHH→30/CP, 70/QĐ-ĐHH→36/NQ-HĐĐH, 780/QĐ-ĐHNT→05/2012/TT-BGDĐT, 780/QĐ-ĐHNT→155/CP, 780/QĐ-ĐHNT→58/2010/QĐ-TTg, Quy chế|Đào tạo tr→18/2021/TT-BGDĐT

Phân loại phần thừa theo kind: {'can_cu': 22, 'dan_chieu': 3}

