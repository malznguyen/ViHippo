# QA test tài liệu 12

Đã xử lý 424/424 lượt câu-phương pháp. ĐỦ 424 lượt.
Không đo độ trung thực bằng LLM do giới hạn ngân sách. Trích dẫn chính xác = số PID trích dẫn thuộc gold / tổng số PID trích dẫn, gồm cả câu không có gold. Chỉ số nội dung tính trên phản hồi hợp lệ theo schema. Từ chối đúng dùng mẫu số toàn bộ câu unanswerable: phản hồi sai schema được tính là chưa xác nhận từ chối, nên đây là cận dưới.

| Phương pháp | Nhóm | n / hợp lệ schema | EM | F1 | Từ chối đúng | Từ chối sai | Chính xác trích dẫn | Hợp lệ schema |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| vihippo | all | 212 / 212 | 0.1559 | 0.4309 | 0.9615 | 0.2634 | 0.6117 | 1.0000 |
| vihippo | multihop | 46 / 46 | 0.0217 | 0.2848 | — | 0.4783 | 0.6818 | 1.0000 |
| vihippo | aggregate | 17 / 17 | 0.4118 | 0.5441 | — | 0.3529 | 0.6552 | 1.0000 |
| vihippo | single | 69 / 69 | 0.2029 | 0.4983 | — | 0.0435 | 0.8133 | 1.0000 |
| vihippo | amended | 27 / 27 | 0.1111 | 0.4370 | — | 0.1481 | 0.4634 | 1.0000 |
| vihippo | as_of | 4 / 4 | 0.0000 | 0.5877 | — | 0.0000 | 0.8000 | 1.0000 |
| vihippo | comparison | 21 / 21 | 0.1905 | 0.4343 | — | 0.5714 | 0.5455 | 1.0000 |
| vihippo | unanswerable | 26 / 26 | — | — | 0.9615 | — | 0.0000 | 1.0000 |
| vihippo | historical | 2 / 2 | 0.0000 | 0.0714 | — | 1.0000 | 1.0000 | 1.0000 |
| hybrid | all | 212 / 211 | 0.1237 | 0.4047 | 0.8462 | 0.2366 | 0.6117 | 0.9953 |
| hybrid | multihop | 46 / 46 | 0.0217 | 0.2871 | — | 0.4348 | 0.7015 | 1.0000 |
| hybrid | aggregate | 17 / 17 | 0.4118 | 0.5588 | — | 0.4118 | 0.6000 | 1.0000 |
| hybrid | single | 69 / 69 | 0.1739 | 0.4852 | — | 0.0145 | 0.8533 | 1.0000 |
| hybrid | amended | 27 / 27 | 0.0741 | 0.3808 | — | 0.0741 | 0.5625 | 1.0000 |
| hybrid | as_of | 4 / 4 | 0.0000 | 0.4619 | — | 0.0000 | 0.7500 | 1.0000 |
| hybrid | comparison | 21 / 21 | 0.0476 | 0.3135 | — | 0.5714 | 0.4444 | 1.0000 |
| hybrid | unanswerable | 26 / 25 | — | — | 0.8462 | — | 0.0000 | 0.9615 |
| hybrid | historical | 2 / 2 | 0.0000 | 0.1843 | — | 1.0000 | 1.0000 | 1.0000 |

JSON cú pháp hợp lệ: 424/424. Hybrid b0000 có JSON parse được nhưng thiếu trường answer hoặc refused, nên chỉ 211/212 hợp lệ theo schema; từ chối đúng hybrid là 22/26 (cận dưới), hoặc 22/25 trên phản hồi hợp lệ.

Bootstrap ghép cặp ViHippo − hybrid; chỉ câu có gold và cả hai JSON hợp lệ; 10.000 mẫu, seed 20261203.

| Nhóm | Chỉ số | n | Chênh lệch | KTC 95% |
|---|---|---:|---:|---|
| all | em | 186 | 0.0323 | [-0.0054, 0.0699] |
| all | f1 | 186 | 0.0262 | [-0.0065, 0.0605] |
| aggregate | em | 17 | 0.0000 | [-0.1765, 0.1765] |
| aggregate | f1 | 17 | -0.0147 | [-0.1912, 0.1618] |
| amended | em | 27 | 0.0370 | [0.0000, 0.1111] |
| amended | f1 | 27 | 0.0562 | [-0.0057, 0.1259] |
| as_of | em | 4 | 0.0000 | [0.0000, 0.0000] |
| as_of | f1 | 4 | 0.1258 | [0.0170, 0.2206] |
| comparison | em | 21 | 0.1429 | [0.0000, 0.2857] |
| comparison | f1 | 21 | 0.1208 | [-0.0104, 0.2652] |
| historical | em | 2 | 0.0000 | [0.0000, 0.0000] |
| historical | f1 | 2 | -0.1129 | [-0.1463, -0.0794] |
| multihop | em | 46 | 0.0000 | [0.0000, 0.0000] |
| multihop | f1 | 46 | -0.0022 | [-0.0417, 0.0409] |
| single | em | 69 | 0.0290 | [-0.0435, 0.1159] |
| single | f1 | 69 | 0.0131 | [-0.0387, 0.0707] |
