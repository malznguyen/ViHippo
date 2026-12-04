# Tài liệu 12: kiểm tra offline

## A3. Bootstrap ablation

Ghép cặp, ViHippo trừ biến thể; 10.000 mẫu, seed 20261203; nhóm thời gian gộp amended/as_of/historical.

| Biến thể | Chỉ số | Tất cả (n=186) | Thời gian (n=33) | Multihop (n=46) |
|---|---|---|---|---|
| vihippo-nofuse | recall@5 | -0.0367 [-0.0806, 0.0054] | -0.2121 [-0.3636, -0.0909] | 0.0145 [-0.0543, 0.0870] |
| vihippo-nofuse | ndcg@10 | 0.0174 [-0.0200, 0.0553] | -0.1039 [-0.2095, 0.0003] | 0.0376 [-0.0227, 0.0974] |
| vihippo-nofuse | mrr | 0.0713 [0.0212, 0.1221] | -0.0691 [-0.1947, 0.0560] | 0.1227 [0.0229, 0.2230] |
| vihippo-no-rules | recall@5 | 0.0108 [-0.0081, 0.0296] | 0.0000 [-0.0909, 0.0909] | 0.0217 [0.0000, 0.0543] |
| vihippo-no-rules | ndcg@10 | 0.0036 [-0.0100, 0.0171] | 0.0105 [-0.0435, 0.0625] | 0.0232 [0.0059, 0.0444] |
| vihippo-no-rules | mrr | 0.0033 [-0.0144, 0.0214] | 0.0248 [-0.0407, 0.0901] | 0.0157 [-0.0027, 0.0471] |
| vihippo-uniform-weights | recall@5 | 0.0081 [0.0000, 0.0188] | 0.0000 [0.0000, 0.0000] | 0.0217 [0.0000, 0.0543] |
| vihippo-uniform-weights | ndcg@10 | -0.0015 [-0.0076, 0.0033] | -0.0053 [-0.0263, 0.0103] | 0.0043 [-0.0018, 0.0138] |
| vihippo-uniform-weights | mrr | -0.0012 [-0.0076, 0.0028] | 0.0038 [-0.0008, 0.0121] | 0.0014 [0.0002, 0.0031] |
| vihippo-no-validity | recall@5 | -0.0027 [-0.0081, 0.0000] | 0.0000 [0.0000, 0.0000] | -0.0109 [-0.0326, 0.0000] |
| vihippo-no-validity | ndcg@10 | 0.0011 [-0.0032, 0.0063] | 0.0122 [0.0000, 0.0353] | -0.0052 [-0.0155, 0.0000] |
| vihippo-no-validity | mrr | 0.0033 [0.0001, 0.0092] | 0.0162 [0.0000, 0.0472] | 0.0000 [0.0000, 0.0000] |
| vihippo-no-structchunk | recall@5 | 0.1102 [0.0511, 0.1694] | -0.0606 [-0.2121, 0.1212] | 0.1413 [0.0543, 0.2283] |
| vihippo-no-structchunk | ndcg@10 | 0.0791 [0.0272, 0.1306] | -0.0490 [-0.1690, 0.0812] | 0.1110 [0.0313, 0.1893] |
| vihippo-no-structchunk | mrr | 0.1008 [0.0386, 0.1636] | -0.0434 [-0.1802, 0.1007] | 0.1706 [0.0530, 0.2854] |

## A2. Gold khác valid

57/186 câu có ít nhất một gold khác valid. Đếm theo câu, một câu có thể thuộc nhiều trạng thái.
Trạng thái: {'not_yet': 53, 'doc_expired': 3, 'amended': 1}; qtype: {'multihop': 36, 'as_of': 2, 'comparison': 6, 'aggregate': 3, 'historical': 1, 'single': 6, 'amended': 3}.

Mốc và trạng thái tái hiện logic `hybrid+validity`; historical dùng trạng thái hiện tại nhưng không demote, as_of dùng ngày nhận diện. Các ví dụ cần đối chiếu văn bản gốc trước khi kết luận nhãn hay quan hệ sai.

| qtype | amended | repealed | doc_expired | not_yet |
|---|---:|---:|---:|---:|
| aggregate | 0 | 0 | 0 | 3 |
| amended | 0 | 0 | 1 | 2 |
| as_of | 0 | 0 | 0 | 2 |
| comparison | 0 | 0 | 0 | 6 |
| historical | 0 | 0 | 0 | 1 |
| multihop | 1 | 0 | 1 | 34 |
| single | 0 | 0 | 1 | 5 |

### m030 (multihop; as_of; 2025-09-01; năm học 2025-2026)

Thông báo xử lý học vụ học kỳ 2 năm học 2025-2026 của Trường Đại học Văn Hiến có nhắc đến buộc thôi học; theo quy chế đào tạo của trường, sinh viên tự ý bỏ học trong bao lâu thì bị buộc thôi học?

- 280/MYH26/VHU/TB#M1: not_yet; văn bản TB 280/MYH26/VHU/TB; hiệu lực từ 2026-08-20; ghi chú tại ngày tham chiếu: không có.

### m007 (as_of; as_of; 2025-01-01; năm 2025)

Trong mùa tuyển sinh năm 2025, thí sinh được đăng ký bao nhiêu nguyện vọng vào các ngành đào tạo của Đại học Huế?

- 623/QĐ-ĐHH#Đ1.K6: not_yet; văn bản QĐ 623/QĐ-ĐHH; hiệu lực từ 2025-04-28; ghi chú tại ngày tham chiếu: không có.

### m037 (comparison; as_of; 2025-09-01; năm học 2025-2026)

So với đợt đăng ký học phần học kỳ 1 năm học 2025-2026, đợt học kỳ 1 năm học 2026-2027 của Trường Đại học Văn Hiến có thêm sinh viên khóa tuyển sinh năm nào?

- 152/MYH26/VHU/TB#M1: not_yet; văn bản TB 152/MYH26/VHU/TB; hiệu lực từ 2026-06-23; ghi chú tại ngày tham chiếu: không có.

### m043 (aggregate; as_of; 2026-04-01; tháng 4/2026)

Quy chế tuyển sinh đại học hệ chính quy ban hành tháng 4/2026 của Đại học Huế đã thay thế những quyết định nào?

- 555/QĐ-ĐHH#Đ2: not_yet; văn bản QĐ 555/QĐ-ĐHH; hiệu lực từ 2026-04-15; ghi chú tại ngày tham chiếu: không có.

### r0314 (multihop; as_of; 2016-01-01; năm 2016)

Đối với nghiên cứu sinh thuộc khóa tuyển sinh năm 2016 trở về trước, người hướng dẫn chưa có chức danh khoa học phải có bằng tiến sĩ tối thiểu bao lâu (tại Trường Đại học Nha Trang)?

- Quy định|ĐÀO TẠO TRÌNH ĐỘ TIẾN SĨ CỦA TRƯỜNG ĐẠI HỌC NHA TRANG@2017#Đ42.K1: not_yet; văn bản Quy định đào tạo trình độ tiến sĩ của trường đại học nha trang (kèm QĐ 597/QĐ-ĐHNT); hiệu lực từ 2017-07-03; ghi chú tại ngày tham chiếu: không có.

### r0047 (multihop; as_of; 2016-01-01; năm 2016)

Đối với nghiên cứu sinh khóa tuyển sinh năm 2016 trở về trước, thời hạn học tập còn lại tối thiểu bao lâu để xin chuyển về trường (tại Trường Đại học Nha Trang)?

- Quy định|ĐÀO TẠO TRÌNH ĐỘ TIẾN SĨ CỦA TRƯỜNG ĐẠI HỌC NHA TRANG@2017#Đ42.K1: not_yet; văn bản Quy định đào tạo trình độ tiến sĩ của trường đại học nha trang (kèm QĐ 597/QĐ-ĐHNT); hiệu lực từ 2017-07-03; ghi chú tại ngày tham chiếu: không có.

### r0003 (historical; as_of; 2022-08-01; Trước 02/08/2022)

Trước ngày 02/08/2022, chỉ số H-index tối thiểu đối với giảng viên chưa có chức danh giáo sư, phó giáo sư là bao nhiêu (tại Đại học Huế)?

- 1115/QĐ-ĐHH#Đ1.K2: not_yet; văn bản QĐ 1115/QĐ-ĐHH; hiệu lực từ 2022-08-02; ghi chú tại ngày tham chiếu: không có.

### r0339 (multihop; as_of; 2016-01-01; năm 2016)

Đối với khóa tuyển sinh năm 2016 trở về trước, người có bằng thạc sĩ được đào tạo trong bao lâu (trong đào tạo tiến sĩ tại Trường Đại học Nha Trang)?

- Quy định|ĐÀO TẠO TRÌNH ĐỘ TIẾN SĨ CỦA TRƯỜNG ĐẠI HỌC NHA TRANG@2017#Đ42.K1: not_yet; văn bản Quy định đào tạo trình độ tiến sĩ của trường đại học nha trang (kèm QĐ 597/QĐ-ĐHNT); hiệu lực từ 2017-07-03; ghi chú tại ngày tham chiếu: không có.

### r0064 (multihop; as_of; 2016-01-01; năm 2016)

Theo quy định áp dụng cho khóa tuyển sinh năm 2016 trở về trước, thời hạn khiếu nại kể từ ngày đánh giá luận án cấp Trường là bao lâu (tại Trường Đại học Nha Trang)?

- Quy định|ĐÀO TẠO TRÌNH ĐỘ TIẾN SĨ CỦA TRƯỜNG ĐẠI HỌC NHA TRANG@2017#Đ42.K1: not_yet; văn bản Quy định đào tạo trình độ tiến sĩ của trường đại học nha trang (kèm QĐ 597/QĐ-ĐHNT); hiệu lực từ 2017-07-03; ghi chú tại ngày tham chiếu: không có.

### r0044 (multihop; as_of; 2017-01-01; năm 2017)

Theo quy định áp dụng cho các khóa tuyển sinh trước năm 2017, phương pháp đào tạo tiến sĩ chủ yếu là gì (tại Trường Đại học Nha Trang)?

- Quy định|ĐÀO TẠO TRÌNH ĐỘ TIẾN SĨ CỦA TRƯỜNG ĐẠI HỌC NHA TRANG@2017#Đ42.K1: not_yet; văn bản Quy định đào tạo trình độ tiến sĩ của trường đại học nha trang (kèm QĐ 597/QĐ-ĐHNT); hiệu lực từ 2017-07-03; ghi chú tại ngày tham chiếu: không có.

Trong các ví dụ trên, m030/m037 dùng năm học để chỉ sự kiện, r0314/r0047/r0339/r0064/r0044 dùng năm tuyển sinh để chỉ đối tượng: nhận diện những năm này thành mốc hiệu lực có dấu hiệu không phù hợp ngữ cảnh. M007 và m043 đặt mốc đầu năm/tháng, có thể đứng trước ngày ban hành thực tế; cần kiểm tra ý định câu hỏi. R0003 có dấu hiệu cần kiểm tra lại gold vì hỏi trước ngày sửa nhưng gold thuộc văn bản sửa đổi; chưa đủ căn cứ khẳng định lỗi nhãn. Không suy ra toàn bộ 57 trường hợp có cùng nguyên nhân.

## A5. Đánh giá đồ thị đã kiểm

Tính bằng hàm evaluate hiện tại; 415 cạnh tham chiếu đã kiểm, lọc/khai triển theo quy tắc của phép đo.

| Tập | Loại | Khớp/dự đoán/tham chiếu | P | R | F1 |
|---|---|---|---:|---:|---:|
| chinh | can_cu | 7/26/9 | 0.269 | 0.778 | 0.400 |
| chinh | ban_hanh | 5/5/5 | 1.000 | 1.000 | 1.000 |
| chinh | dan_chieu | 10/20/15 | 0.500 | 0.667 | 0.571 |
| chinh | sua_doi | 5/5/9 | 1.000 | 0.556 | 0.714 |
| chinh | bo_sung | 0/0/0 | 0.000 | 0.000 | 0.000 |
| chinh | thay_the | 3/3/5 | 1.000 | 0.600 | 0.750 |
| chinh | bai_bo | 1/1/2 | 1.000 | 0.500 | 0.667 |
| giu_lai | can_cu | 203/435/207 | 0.467 | 0.981 | 0.632 |
| giu_lai | ban_hanh | 53/57/58 | 0.930 | 0.914 | 0.922 |
| giu_lai | dan_chieu | 42/192/56 | 0.219 | 0.750 | 0.339 |
| giu_lai | sua_doi | 0/7/14 | 0.000 | 0.000 | 0.000 |
| giu_lai | bo_sung | 0/0/0 | 0.000 | 0.000 | 0.000 |
| giu_lai | thay_the | 17/19/26 | 0.895 | 0.654 | 0.756 |
| giu_lai | bai_bo | 2/2/8 | 1.000 | 0.250 | 0.400 |

### Đối chiếu sửa đổi tập giữ lại

Mỗi tuple: (nguồn, loại, đích, vị trí nguồn, vị trí đích). Các hàng không khớp được liệt kê để kiểm tra mức vị trí, hướng và định danh; chưa kết luận parser sai.

**predictions: 7**

- `('DHH-2635-0', 'sua_doi', '176/QĐ-ĐHH#kem', (1, 1), (1, 1))`
- `('DHH-2635-0', 'sua_doi', '176/QĐ-ĐHH#kem', (1, 2), (4, 1))`
- `('DHH-2635-0', 'sua_doi', '176/QĐ-ĐHH#kem', (1, 4), (6, 2))`
- `('DHH-2862-0', 'sua_doi', 'Quy định|Về quản lý văn bằng, chứng chỉ tại Đại học Huế', (1, 1), (4, 4))`
- `('DHH-2862-0', 'sua_doi', 'Quy định|Về quản lý văn bằng, chứng chỉ tại Đại học Huế', (1, 1), (4, 5))`
- `('DHH-2862-0', 'sua_doi', 'Quy định|Về quản lý văn bằng, chứng chỉ tại Đại học Huế', (1, 6), (13, 3))`
- `('DHH-2862-0', 'sua_doi', 'Quy định|Về quản lý văn bằng, chứng chỉ tại Đại học Huế', (1, 8), (16, 3))`

**gold: 14**

- `('DHH-2635-0', 'sua_doi', '176/QĐ-ĐHH', (None, None), (1, 1))`
- `('DHH-2635-0', 'sua_doi', '176/QĐ-ĐHH', (None, None), (11, None))`
- `('DHH-2635-0', 'sua_doi', '176/QĐ-ĐHH', (None, None), (12, 2))`
- `('DHH-2635-0', 'sua_doi', '176/QĐ-ĐHH', (None, None), (4, 1))`
- `('DHH-2635-0', 'sua_doi', '176/QĐ-ĐHH', (None, None), (6, 2))`
- `('DHH-2635-0', 'sua_doi', '176/QĐ-ĐHH', (None, None), (None, None))`
- `('DHH-2636-0', 'sua_doi', '176/QĐ-ĐHH', (None, None), (None, None))`
- `('DHH-2636-0', 'sua_doi', '623/QĐ-ĐHH', (None, None), (1, None))`
- `('DHH-2843-0', 'sua_doi', '1042/QĐ-ĐHH', (None, None), (None, None))`
- `('DHH-2843-0', 'sua_doi', 'QĐ|Về việc phân công nhiệm vụ của Quyền Giám đốc Đại học Huế và các Phó Giám đốc Đại học Huế', (1, None), (None, None))`
- `('DHH-2862-0', 'sua_doi', '1504/QĐ-ĐHH', (None, None), (13, 3))`
- `('DHH-2862-0', 'sua_doi', '1504/QĐ-ĐHH', (None, None), (16, 3))`
- `('HUEMED-5129-2025', 'sua_doi', '2571/QĐ-ĐHYD#kem', (None, None), (18, 2))`
- `('HUEMED-5129-2025', 'sua_doi', '2583/QĐ-ĐHYD', (None, None), (1, 2))`


## A5. Lưới dev 12 cấu hình

| Dense | Hiệu lực | Doc-seed | Recall@5 | nDCG@10 | MRR |
|---:|---|---:|---:|---:|---:|
| 0.0 | penalty | 0.5 | 0.6321 | 0.5479 | 0.5211 |
| 0.0 | penalty | 1.0 | 0.6321 | 0.5665 | 0.5503 |
| 0.0 | demote | 0.5 | 0.5849 | 0.5124 | 0.5052 |
| 0.0 | demote | 1.0 | 0.5849 | 0.5311 | 0.5345 |
| 0.5 | penalty | 0.5 | 0.6321 | 0.6004 | 0.6161 |
| 0.5 | penalty | 1.0 | 0.6321 | 0.6050 | 0.6209 |
| 0.5 | demote | 0.5 | 0.5755 | 0.5597 | 0.5935 |
| 0.5 | demote | 1.0 | 0.5755 | 0.5643 | 0.5984 |
| 1.0 | penalty | 0.5 | 0.6321 | 0.6068 | 0.6068 |
| 1.0 | penalty | 1.0 | 0.6321 | 0.6068 | 0.6068 |
| 1.0 | demote | 0.5 | 0.5849 | 0.5512 | 0.5654 |
| 1.0 | demote | 1.0 | 0.5849 | 0.5512 | 0.5654 |

## A5. Độ trễ test

Thời gian end-to-end đã lưu, gồm cache hit và miss; không có dữ liệu thời gian riêng cho lọc LLM. Các lượt tuned-test dùng cache ấm.

| Phương pháp | n | median ms | p90 ms |
|---|---:|---:|---:|
| bm25 | 212 | 34.514 | 47.298 |
| dense | 212 | 700.704 | 970.678 |
| hipporag1 | 212 | 2475.659 | 3258.184 |
| hipporag2 | 212 | 1794.825 | 2313.382 |
| hybrid | 212 | 41.435 | 54.258 |
| hybrid+validity | 212 | 49.918 | 64.812 |
| vihippo | 212 | 319.592 | 376.255 |
| vihippo-no-rules | 212 | 306.733 | 362.497 |
| vihippo-no-structchunk | 212 | 349.171 | 390.205 |
| vihippo-no-validity | 212 | 301.394 | 335.169 |
| vihippo-nofuse | 212 | 301.015 | 358.695 |
| vihippo-uniform-weights | 212 | 301.610 | 344.457 |
