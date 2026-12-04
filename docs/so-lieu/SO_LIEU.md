# Sổ số liệu cho đề án (ghi dần, mỗi số kèm nguồn)

Quy ước trạng thái: ✅ đã chốt (dùng được trong đề án) · ⏳ tạm thời (sẽ đổi khi chạy lại) · ⬜ chưa có.
Mỗi dòng ghi: số liệu · file nguồn · commit. Khi một số thay đổi, KHÔNG xoá dòng cũ: gạch bỏ (~~...~~) và ghi số mới bên dưới
kèm lý do. Ngày tham chiếu hiệu lực: **02/12/2026**.

---

## 3.1.1. Nguồn dữ liệu, thu thập và tiền xử lý văn bản

| Mục | Giá trị | TT | Nguồn |
|---|---|---|---|
| Số văn bản trong kho (corpus-v1, đóng băng) | 250 | ✅ | data/corpus_report.md, tag `corpus-v1` |
| Định dạng | PDF có lớp chữ 245 (98,0%); DOC chuyển đổi 3 (1,2%); DOCX 2 (0,8%) | ✅ | data/corpus_report.md |
| Số đoạn (Điều/Khoản/Mục) sau sửa parser | ~~7.636~~ → 7.244; thay đổi do bỏ phụ lục, gộp khoản đánh số lại và giữ PID trùng có hậu tố | ⏳ | outputs/parser_after_a.json |
| PID có hậu tố do trùng sau xử lý | 86 đoạn trong 20 tệp; lần đầu giữ PID gốc | ⏳ | outputs/parser_duplicate_pids.json |
| Văn bản thành viên nhóm / văn bản nhiễu | 152 / 98 (39%) | ✅ | data/corpus_report.md |
| Loại văn bản | Thông báo 115 (46,0%); Quyết định 61 (24,4%); Quy định 48 (19,2%); Quy chế 23 (9,2%); Hướng dẫn 3 (1,2%); Kế hoạch 0; Công văn 0 | ✅ | data/corpus_report.md |
| Cơ quan ban hành (lớn nhất) | Trường ĐH Văn Hiến 125 (50%, gộp 2 cách ghi tên); Đại học Huế 69 + các trường thành viên; ĐHSP Hà Nội 2: 13; ĐHQG Hà Nội 11; ĐH Công nghiệp TP.HCM 10; ĐH Nha Trang 7; ĐH Cần Thơ 5; Thủ tướng Chính phủ 2 | ✅ | data/corpus_report.md |
| Lượt xử lý bị từ chối | ảnh quét 433; chưa ghi số/ngày 150; cô lập 52; dữ liệu cá nhân 40; khác 39; không tải được 13; trùng 12; vỡ mã font 6; trang ít chữ 1 | ✅ | data/corpus_report.md |
| Thăm dò vanban.chinhphu.vn | 59 văn bản cá biệt 2020–2026: 4 có lớp chữ (7%), 0 chuỗi sửa đổi trong mẫu | ✅ | data/corpus_report.md, mục thăm dò |
| Nguồn số/ngày ban hành | từ chính tệp 196; từ trang liệt kê chính thức 54 | ✅ | data/corpus_report.md |
| Phụ lục tách riêng / văn bản có trang ảnh bị bỏ | 29 / 11 | ✅ | data/corpus_report.md |
| Quy tắc nhận/loại | không OCR; PDF ≥ 300 ký tự/trang và ≥ 80% trang có chữ; loại vỡ mã TCVN3/VNI; loại văn bản có dữ liệu cá nhân; nhiễu ≤ 40% | ✅ | data/corpus_report.md |

## 3.1.2. Đồ thị tham chiếu, sinh câu hỏi, gán nhãn, kiểm định

| Mục | Giá trị | TT | Nguồn |
|---|---|---|---|
| Quan hệ trong đồ thị tham chiếu (sau kiểm tra) | 415: căn cứ 217, dẫn chiếu 71, ban hành kèm theo 63, thay thế 32, sửa đổi 22, bãi bỏ 10 | ✅ | data/reference_graph.jsonl, commit `bf2706b` |
| Kiểm tra đồ thị | 441 ứng viên → học viên kiểm tra thủ công (có rà soát hỗ trợ bằng AI): giữ 374 nguyên, sửa 34 (23 sửa trường, 11 sai loại quan hệ), xoá 33 (32 trùng, 1 sai), bổ sung 7 | ✅ | data/review/REVIEW.md, commit `bf2706b` |
| Khoản chịu ảnh hưởng hiệu lực (chỉ số chính) | 32 trong kho; 35 kể cả địa chỉ xác định ngoài kho | ✅ | data/corpus_report.md, commit `98c67e7` |
| Văn bản chịu ảnh hưởng hiệu lực (bổ trợ) | 12 | ✅ | data/corpus_report.md |
| Nhóm có quan hệ thay đổi hiệu lực | 4 trong kho; 11 kể cả nút ngoài kho | ✅ | data/corpus_report.md |
| Nhóm / nhóm ≥ 4 văn bản / chuỗi ≥ 3 | 12 / 9 / 6 (chuỗi dài nhất 4: 3 nhóm) | ✅ | data/corpus_report.md |
| Mô hình dùng cho sinh câu hỏi / kiểm tra / lập chỉ mục | cùng `gpt-5.6-luna` (Azure); ghi rõ là hạn chế | ✅ (quyết định) | docs/codex/08-viadmin-mhqa.md |
| 50 câu không sinh từ đồ thị | soạn bằng LLM đọc trực tiếp văn bản, học viên duyệt; phân bố: đơn bước 14, hiệu lực 14 (amended 8, as_of 5, historical 1), đa bước 7, so sánh 5, tổng hợp 5, không có đáp án 5; 1/50 câu nêu số ký hiệu | ✅ (đã sửa 5 câu) | data/qgen/manual_50_review.csv, data/viadmin_mhqa.jsonl |
| 250 câu sinh từ đồ thị: số đường đi dùng được, số sinh, số qua kiểm tra tự động | ⬜ | ⬜ | data/qgen/ (nhiệm vụ 08) |
| Tỉ lệ judge `valid`; Cohen's κ học viên–judge; bảng nhầm lẫn | 222/222; κ = 0; [[48, 0], [174, 0]] | ✅ (tập chọn sẵn, xem giới hạn tại 3.1.3) | scripts/qgen/kappa.py |
| Gán nhãn lại 10% sau ≥ 2 tuần (độ ổn định); kiểm tra của người hướng dẫn 10% (tỉ lệ lỗi ≤ 5%) | ⬜ | ⬜ | — |

Quota seed dự kiến sau bổ sung, chưa phải câu đã kiểm định: 74 single, 67 multihop hai đoạn,
8 multihop ba đoạn, 30 amended, 6 historical, 20 comparison, 20 aggregate và 25 unanswerable.
Tám chuỗi ba bước gồm cả cạnh sửa đổi đi ngược từ khoản bị sửa đến văn bản sửa đổi. Chỉ thay được
21 single dưới trần 50 câu/nhóm, nên số single còn 74 (trong mức tối đa 85 đã thống nhất). Multihop
trải trên 5 nhóm; Văn Hiến chiếm 35 seed và nhóm lớn nhất 50 seed. Bảy seed dự phòng được sinh thêm.
~~Đợt sinh đầu và bổ sung tạo 353 bản nháp; kiểm tra tự động giữ 53, judge đánh giá 40 hợp lệ
(17 single, 23 unanswerable); 297 bản bị gắn cờ đáp án không khớp nguyên văn gold.~~ Đã thay bằng đợt
sinh lại vì prompt cũ cho phép đáp án dài diễn giải hoặc gộp nhiều ý; dữ liệu cũ được giữ để đối chiếu.
Đợt sinh lại với span nguyên văn và một lần sửa lỗi: 353 seed được xử lý; 334/353 (94,6%) qua tự kiểm
span; 242/353 (68,6%) qua kiểm tra tự động đầy đủ; judge đánh giá valid 223/242 (92,1%), tương đương
223/353 (63,2%) seed. Các số judge là đánh giá máy, chưa được học viên gán nhãn và không thay thế
kiểm định bằng Cohen's κ. Chi tiết theo loại và ví dụ: `data/qgen/regenerated_report.md`. Số 223 chưa
được chọn lại theo quota và trần nhóm, không khẳng định có 223 câu đủ điều kiện vào bộ cuối.

Token đợt sinh lại từ các lượt không lấy cache: 718.178 đầu vào, 170.749 đầu ra, 888.927 tổng;
judge: 151.100 đầu vào, 51.072 đầu ra, 202.172 tổng. Có 2 lượt sinh lấy cache; token trong phản hồi
cache không tính vào tổng lượt gọi mới. Chi phí tiền chưa xác định. Nguồn: `regenerated.jsonl` và
`regenerated_judge.jsonl`, trường usage/attempts.
Khi báo cáo kết quả multihop phải thêm bảng phân tích độ nhạy bỏ nhóm Văn Hiến.

## 3.1.3. Thống kê bộ dữ liệu ViAdmin-MHQA

Bộ đã sửa và chia seed 20261203: **272 câu (222 graph + 50 manual), dev 60 / test 212**. Lệch đề cương 60/240 vì chỉ có 222 câu graph đạt bước chọn trước rà soát; không sinh bù giảm chất lượng.

| qtype | nguồn | dev | test | tổng |
|---|---|---:|---:|---:|
| aggregate | graph | 4 | 13 | 17 |
| aggregate | manual | 1 | 4 | 5 |
| amended | graph | 6 | 21 | 27 |
| amended | manual | 2 | 6 | 8 |
| as_of | manual | 1 | 4 | 5 |
| comparison | graph | 5 | 17 | 22 |
| comparison | manual | 1 | 4 | 5 |
| historical | graph | 0 | 1 | 1 |
| historical | manual | 0 | 1 | 1 |
| multihop | graph | 12 | 41 | 53 |
| multihop | manual | 2 | 5 | 7 |
| single | graph | 16 | 58 | 74 |
| single | manual | 3 | 11 | 14 |
| unanswerable | graph | 6 | 22 | 28 |
| unanswerable | manual | 1 | 4 | 5 |

Số bước (số câu theo nguồn): 1: graph 129, manual 29; 2: graph 92, manual 20; 3: graph 1, manual 1.
Độ dài trung bình graph: câu hỏi 28.0 từ; tổng đáp án ~~8.4~~ → 9.1 từ (tách theo khoảng trắng).
Độ dài trung bình manual: câu hỏi 28.4 từ; tổng đáp án 6.3 từ (tách theo khoảng trắng).

Phân bố theo cơ quan (một câu có thể thuộc nhiều cơ quan): Đại học Huế: 127; Trường Đại học Nha Trang: 47; Trường Đại học Văn Hiến: 45; Đại học Quốc gia Hà Nội: 37; Thủ tướng Chính phủ: 3; Đại học Sư phạm Hà Nội 2: 2; Trường Đại học Kinh tế, Đại học Huế: 2; Đại học Bách khoa Hà Nội: 2; Trường Đại học Nông Lâm, Đại học Huế: 1; Trường Đại học Cần Thơ: 1.
Phân bố theo nhóm (một câu có thể thuộc nhiều nhóm): dh-van-hien-dao-tao-trinh-do-dai-hoc-theo-2022: 45; dh-hue-tuyen-sinh-va-dao-tao-trinh-do-2021: 44; nha-trang-tien-si: 44; dh-hue-ban-hanh-quy-dinh-cach-lap-so-2025: 30; dh-quoc-gia-ha-noi-quan-ly-hoat-dong-khoa-hoc-va-2015: 22; dh-hue-dao-tao-tu-xa-trinh-do-dai: 20; dh-quoc-gia-ha-noi-quan-ly-tai-san-tri-tue-o-2021: 15; dh-hue-ban-hanh-quy-che-tuyen-sinh-dai-2023: 14; dh-hue-ve-dieu-kien-trinh-tu-thu-tuc: 12; distractor: 11; dh-hue-ve-viec-phan-cong-nhiem-vu-cua-2022: 4; dh-hue-ban-hanh-quy-dinh-dieu-kien-trinh-2022: 3; chinhphu-quy-hoach-vung-2026: 3.
Số lần PID manual không ánh xạ được manifest: 0.

Nhãn dùng nguyên trạng: học viên–judge đồng thuận 48/222; bảng nhầm lẫn (học viên Đ/S × judge Đ/S) = [[48, 0], [174, 0]], κ = 0. Judge đã chọn toàn bộ 222 câu là Đ trước khi học viên duyệt; không diễn giải κ này cho tập ứng viên ban đầu.
Học viên xác nhận 272/272 dùng sau sửa; 174 graph và 5 manual được đánh dấu `student_fixed`. Các nhóm lý do có thể chồng lấn: Bổ sung/làm rõ ngữ cảnh: 172; Đáp án hoặc bằng chứng: 13; Có câu hỏi thay thế nguyên văn: 11.
Hai mẫu 27 câu không trùng, seed 20261203: học viên gán lại ngày 04/12/2026 (theo thời điểm lưu tệp), khoảng một ngày sau lần duyệt đầu, không phải sau hai tuần; người gán nhãn độc lập thứ hai kiểm. Nguồn: `data/viadmin_mhqa.jsonl`, `data/qgen/disagreements.md`, `data/qgen/repeat_student_20261217.csv`, `data/qgen/review_annotator2.csv`.

## Kiểm tra người gán nhãn độc lập thứ hai

Số câu S: **2/27**; tỉ lệ lỗi **7.41%**, vượt ngưỡng 5%.
Không tính Cohen κ cho mẫu này: nhãn đã chốt của học viên đều là Đ nên κ suy biến, không phản ánh hữu ích mức đồng thuận.

| ID | Câu hỏi | Ghi chú người gán nhãn thứ hai |
|---|---|---|
| r0126 | Điều 19 quy định những hình thức chấm thi nào (của Quy định thi đánh giá năng lực ngoại ngữ đầu vào cao học tại Đại học Huế)? | Thiếu Khoản 2 Điều 19 (chấm bài thi trên giấy), đoạn căn cứ chỉ trích Khoản 3 và Khoản 4 nên đáp án thiếu hình thức chấm thi. |
| b0043 | Quy trình phát triển tài sản trí tuệ gồm những nội dung nào được nêu tại Điều 14 (tại ĐHQGHN)? | Thiếu Khoản 2 và Khoản 3 Điều 14 (đoạn căn cứ chỉ có Khoản 1 và Khoản 4) nên đáp án chưa đủ toàn bộ quy trình tại Điều 14. |

## Học viên gán nhãn lại

So với nhãn ban đầu trước sửa trong `review_graph_222.xlsx` / `manual_50_review.csv`; đây không phải so sánh với nhãn đã chốt sau sửa.

| Nhãn ban đầu | Gán lại Đ | Gán lại S |
|---|---:|---:|
| Đ | 9 | 0 |
| S | 18 | 0 |

Đồng thuận: **33.33%** (9/27).
Cohen κ: **0.0000**.

Lần đầu chấm câu hỏi gốc, lần gán lại chấm câu hỏi đã sửa; hai lần không hoàn toàn cùng đối tượng. Do đó đồng thuận và κ không đo độ ổn định thuần túy khi chấm lại cùng một câu hỏi.

Tự kiểm: 221/222 graph không cờ; r0017 bị `near_duplicate` vì giống cấu trúc r0015, nhưng hai câu hỏi về các quyết định và PID khác nhau; giữ nguyên câu học viên sửa. Năm câu manual sửa qua kiểm tra trích dẫn (5/5); m005–m007 có bằng chứng đầy đủ trong corpus hiện tại dù ghi chú duyệt trước đó nói đoạn bị cắt. Ba câu r0106, r0238, r0286 có đề xuất bổ sung đã được học viên duyệt, ghi rõ `fixed_by` trong dữ liệu. Nguồn: `data/qgen/repaired_graph_checked.jsonl`, `data/qgen/repaired_manual_checked.jsonl`.

## 3.3. Môi trường và thiết lập thực nghiệm

| Mục | Giá trị | TT | Nguồn |
|---|---|---|---|
| LLM | Azure OpenAI `gpt-5.6-luna` (OpenIE, lọc bộ ba, sinh/kiểm tra câu hỏi, trả lời) | ✅ | .env.example, config.py |
| Embedding | Azure OpenAI `text-embedding-3-large` — thay cho BGE-M3 trong đề cương | ✅ | cấu hình triển khai do học viên xác nhận |
| Tham số HippoRAG | damping 0,5; linking_top_k 5; retrieval_top_k 20; qa_top_k 5; passage_node_weight 0,05; ngưỡng cạnh đồng nghĩa 0,8 | ✅ | vihippo/engine.py make_config |
| Tham số ViHippo | trọng số cạnh: sửa đổi/thay thế/bãi bỏ/bổ sung 3,0; ban hành/dẫn chiếu 2,0; căn cứ 1,0; thuộc văn bản 0,5; RRF k = 60, trọng số vector 1,0 (chỉnh trên dev); chế độ hiệu lực ~~`demote`~~ → `penalty` theo dev + phạm vi thời gian từ câu hỏi | ✅ (đã chốt trên dev) | vihippo/config.py, corpus.py |
| Phương pháp đối chứng | BM25, vector, lai (RRF), HippoRAG (cài lại thuật toán bản 1 trên chỉ mục chung), HippoRAG 2; kiểm soát: lai + lọc hiệu lực | ✅ | vihippo/eval/runner.py |
| Ablation 4 thành phần | (a) phân đoạn cố định theo câu; (b) bỏ cạnh quy tắc; (c) trọng số cạnh đồng nhất; (d) tắt lọc hiệu lực | ✅ | vihippo/retrievers/hippo.py |

Ablation (a) giữ nguyên tập bộ ba trích xuất ở mức khoản, chỉ thay đơn vị đoạn văn; không trích xuất lại
trên khối cố định do giới hạn chi phí. Lượt `v2-fixed` đầy đủ dừng tại 5.100/12.810 khối theo log thực tế
(chỉ thị 10 dự kiến mốc 4.500; tiến trình đã chạy tiếp trước khi nhận chỉ thị). Hồ sơ thay thế
`v2-fixed-reuse` đã lập chỉ mục, chưa đánh giá; so sánh trực tiếp hai graph pickle xác nhận cả hai có
117.933 cạnh cụm từ–cụm từ với thuộc tính trùng nhau (SHA-256
`517600af28b5d4a70bc441d5cbfd0970efde003e55084dba46303b2be0dee7d9`).


### Chỉnh tham số chỉ trên dev (seed 20261203)

60 câu dev, trong đó 53 có gold được tính Recall/nDCG; bảy câu unanswerable không có gold. Không gọi API mới; các đối chứng giữ thứ hạng cấu hình mặc định đã lưu.

| Dense RRF | Hiệu lực | Doc-seed | nDCG@10 | Recall@5 |
|---:|---|---:|---:|---:|
| 0.0 | penalty | 0.5 | 0.5479 | 0.6321 |
| 0.0 | penalty | 1.0 | 0.5665 | 0.6321 |
| 0.0 | demote | 0.5 | 0.5124 | 0.5849 |
| 0.0 | demote | 1.0 | 0.5311 | 0.5849 |
| 0.5 | penalty | 0.5 | 0.6004 | 0.6321 |
| 0.5 | penalty | 1.0 | 0.6050 | 0.6321 |
| 0.5 | demote | 0.5 | 0.5597 | 0.5755 |
| 0.5 | demote | 1.0 | 0.5643 | 0.5755 |
| 1.0 | penalty | 0.5 | 0.6068 | 0.6321 |
| 1.0 | penalty | 1.0 | 0.6068 | 0.6321 |
| 1.0 | demote | 0.5 | 0.5512 | 0.5849 |
| 1.0 | demote | 1.0 | 0.5512 | 0.5849 |

Chọn **dense 1,0 / penalty / doc-seed 1,0** theo nDCG@10, sau đó Recall@5; khi bằng nhau ưu tiên mặc định cũ. Biên nhận khóa lưu tại `outputs/runs/real-reviewed/dev_lock.json`. Nguồn: `outputs/runs/real-reviewed/dev_tuning.json`, `dev_selected_ranks.jsonl`.

## 2.3.1 / 3.6. Đánh giá tầng quy tắc (parser) so với đồ thị tham chiếu
Chạy ngày 03/12/2026 trên đồ thị đã kiểm thủ công; tập giữ lại, P/R/F1 theo `scripts/corpus/eval_rules.py`:

| Quan hệ | P | R | F1 |
|---|---:|---:|---:|
| Căn cứ | 0,467 | 0,981 | 0,632 |
| Ban hành kèm theo | 0,930 | 0,914 | 0,922 |
| Dẫn chiếu | 0,219 | 0,750 | 0,339 |
| Sửa đổi | 0,000 | 0,000 | 0,000 |
| Bổ sung | 0,000 | 0,000 | 0,000 |
| Thay thế | 0,895 | 0,654 | 0,756 |
| Bãi bỏ | 1,000 | 0,250 | 0,400 |

Nguồn: `outputs/parser_after_a.json`. Quy tắc ghép và mẫu số bằng 0 theo `scripts/corpus/eval_rules.py`.

~~`data/rule_evaluation.md` tính trên đồ thị chưa kiểm thủ công; cần đánh giá lại sau sửa parser.~~ Đã đánh giá lại
bằng hàm `evaluate` trên đồ thị 415 quan hệ đã kiểm; số cập nhật và mẫu số ở phần Tài liệu 12 bên dưới.

## 3.4.3. Chi phí lập chỉ mục và độ trễ

| Mục | Giá trị | TT | Nguồn |
|---|---|---|---|
| Smoke test demo (96 đoạn): token embedding Azure | 103.006 token / 2.928 chuỗi / 219 request; 0 lượt OpenIE mới | ✅ (chỉ là demo) | outputs/runs/smoke-azure/embedding_usage.json |
| Ước token embedding đoạn văn kho thật | ≈ 1,94 triệu token / 7.155 chuỗi (trước sửa parser) | ⏳ | báo cáo nhiệm vụ 07 |
| Lập chỉ mục kho thật: số đoạn, token OpenIE vào/ra, token embedding, thời gian, theo hồ sơ (orig / v2 / v2-fixed) | ⬜ | ⬜ | outputs/index-real-*.log |
| Độ trễ truy vấn trung bình theo phương pháp | ⬜ | ⬜ | outputs/runs/<real>/ranks.jsonl (elapsed_ms) |

`orig` hoàn tất ngày 03/12/2026, mã thoát 0: đầu vào 7.244 đoạn; đồ thị có 6.763 nút đoạn,
23.869 nút thực thể và 49.613 bộ ba trích xuất. OpenIE: **7.259.675 token đầu vào, 3.954.527 token
đầu ra** (tổng 11.214.202), 13.575 lượt cache miss và 0 cache hit theo bộ đếm; thời gian đo
**18.153,2 giây** (5 giờ 2 phút 33,2 giây), tính từ sau khi khởi tạo engine đến khi lập chỉ mục kết thúc.
Token OpenIE là tổng usage thu được từ phản hồi không lấy cache; nếu request lỗi không trả usage thì chi phí
của request đó không được phản ánh trong tổng này.
Log ghi **1 lỗi OpenIE**; mã thoát 0 không chứng minh mọi đoạn được trích xuất thành công, cần kiểm tra lỗi
trước khi coi chỉ mục hoàn chỉnh. Token embedding thực tế **chưa xác định**: script của lượt đang chạy không
ghi tổng usage embedding, không thay bằng ước lượng. Nguồn: `outputs/index-real-orig.log`, dòng `Elapsed`,
thống kê đồ thị và `Process exit: 0`; code đo `scripts/index_real.py`.
Lỗi xảy ra ở bước triples (`no valid triples JSON`) trên một chunk nội dung trùng, ánh xạ tới hai PID
`Quy chế|Đào tạo trình độ thạc sĩ của Trường Đại học Nha Trang@2022#Đ31.K3` và
`Quy chế|Đào tạo trình độ thạc sĩ của Trường Đại học Nha Trang@2025#Đ31.K3`. Nguồn:
`outputs/hipporag-real/orig/corpus-v2/azure-text-embedding-3-large-dbb48b3aa923/openie_failures.json`
và đối chiếu hash nội dung trong `data/corpus_flat`.

`v2` hoàn tất ngày 04/12/2026, mã thoát 0: 7.244 đoạn đầu vào, 6.763 nút đoạn,
28.298 nút thực thể, 66.064 bộ ba và 62.231 cạnh đồng nghĩa; **0 lỗi OpenIE** được ghi.
OpenIE: **9.666.374 token vào, 4.992.031 token ra**, 12.526 cache miss và 200 cache hit;
ước **39,618560 USD** theo giá quy định, chỉ tính usage OpenIE có phản hồi. Thời gian từ sau
khởi tạo engine đến khi chỉ mục hoàn tất **40.219,2 giây** (11 giờ 10 phút 19,2 giây).
Lượt chạy này không ghi tổng usage embedding, nên token embedding thực tế **chưa xác định**;
không thay bằng số ước. Nguồn: `outputs/index-real-v2.log`, thống kê đồ thị, `Elapsed` và `Process exit: 0`.

~~`v2-fixed` đang OpenIE~~ → dừng lúc 21:42:13 ngày 03/12/2026 theo quyết định tiết kiệm chi phí;
checkpoint báo đã xử lý 5.100/12.810 khối, state có 5.088 nội dung duy nhất (trùng nội dung), giữ nguyên
checkpoint và không khởi chạy lại. Log hiển thị cộng dồn theo từng lượt NER/triples: **7.290.278 token vào,
3.545.505 token ra**, ước theo giá 1/6 USD mỗi triệu token là **28,56 USD**. Đây là tổng đã ghi nhận trên
log, có thể thiếu request đang bay hoặc request không trả usage khi dừng cưỡng bức; không xem là hóa đơn.
Số này là chi phí ước tính của lượt đã chạy trước chỉ thị ngân sách, không cộng nhầm vào số dư ~20 USD hiện tại.
Nguồn: `outputs/index-real-v2-fixed.log`, checkpoint `openie_state.json` của hồ sơ, commit phần dừng.

Ngân sách các lượt mới theo tài liệu 10: **0 USD đã duyệt/ước tính và thực hiện** tại thời điểm ghi;
mỗi lượt mới phải dự toán riêng trước khi gọi, cộng dồn tại đây, dừng xin học viên nếu ước tính vượt 3 USD.
Lượt dự kiến cho `v2-fixed-reuse` (chưa gọi): tối đa 11.908 nội dung khối / 745 request embedding,
ước 2.442.604 token đầu vào / 0 token đầu ra, **0,317539 USD** theo 0,13 USD/triệu token.
Khối nguồn 12.810, các nội dung trùng chỉ tính một lần; lượng gọi thực tế có thể thấp hơn nếu cache có sẵn.
Nguồn: `vihippo/fixed_reuse.py`, `vihippo/chunking.py`, `tiktoken cl100k_base`, corpus-v1.
Lượt baseline dự kiến (chưa gọi): 0 lượt LLM, ước 440 request embedding và 1.867.768 token đầu vào,
**0,242810 USD**. ~~Dự toán ba lượt truy xuất có LLM còn chờ phê duyệt: `orig` 544 lượt, 2.176.000 token vào,
2.228.224 token ra, khoảng **15,547 USD**; `v2` và `v2-fixed-reuse` mỗi lượt 272 lần, 1.088.000 token vào,
1.114.112 token ra, khoảng **7,775 USD**. Các số LLM là ước lượng thận trọng trước khi biết cache hit và
ngữ cảnh thực tế, chưa tính retry hoặc embedding thực thể trích từ câu hỏi. Không cộng các lượt chưa thực hiện
vào chi phí đã dùng.~~ Dự toán theo trần 4096 token đầu ra bị thay thế bằng đo thực tế bên dưới; không chạy
truy xuất đầy đủ trên snapshot câu cũ. Nguồn: `scripts/prelabel_retrieval.py`, snapshot cũ tại `outputs/runs/real-prelabel/`.

Đo thăm dò `hipporag2`/`orig` trên 20 câu đầu của bộ nháp cũ: 20/20, 0 lỗi; 20 lượt lọc,
**0/20 cache hit**, tổng **64.561 token vào + 2.819 token ra**, trong đó **1.402 reasoning token đã nằm trong token ra**.
Chi phí đo theo bảng giá mục 0 là **0,081475 USD** (chưa tính embedding/retry nếu thiếu usage).
Ngoại suy 272 lượt lọc không giả định cache hit: **1,10806 USD**, chỉ là ước lượng từ mẫu 20 câu cũ;
các câu đã sửa có thể thay đổi prompt và chi phí. Chưa chạy mẫu v2 cũ theo chỉ thị đổi thứ tự.
Nguồn số đo từng lượt: `outputs/runs/real-prelabel/pilot/orig/usage.jsonl`, `scripts/prelabel_pilot.py`.
Mẫu `vihippo`/`v2` trên 20 câu đầu của bộ đã duyệt: **20/20 câu, 0 lỗi**, 20 lượt lọc, cache hit **0/20**;
**40.988 token vào, 6.774 token ra**, trong đó **2.127 reasoning token đã nằm trong token ra**.
Embedding câu hỏi: **1.304 token vào**; chi phí mẫu ước **0,081802 USD** theo bảng giá mục 0.
Nguồn số đo từng lượt: `outputs/runs/real-reviewed/pilot_v2_usage.jsonl` và `pilot_embedding_usage.jsonl`.
Mẫu NER câu hỏi `hipporag1` trên 20 câu đầu của bộ đã duyệt: **20/20 câu, 0 lỗi**, 20 lượt, cache hit
**0/20**; **2.442 token vào, 1.749 token ra**, gồm **1.035 reasoning token**; embedding thực thể
và câu hỏi **399 token vào**. Chi phí mẫu ước **0,012988 USD**. Nguồn từng lượt:
`outputs/runs/real-reviewed/pilot_orig-ner_usage.jsonl`, `pilot_embedding_usage.jsonl`.
Dự toán toàn bộ truy xuất bộ đã duyệt từ ba mẫu: baseline **0,243102 USD**; orig gồm HippoRAG 1/2
**1,290224 USD** (riêng NER **0,175930 USD**, lọc HippoRAG 2 **1,108060 USD**); lọc v2 dùng chung
**1,116430 USD**; fixed-reuse lọc bằng cache **0 USD**; embedding chỉ mục fixed-reuse tối đa dự kiến
**0,317539 USD**; ba mẫu đã tiêu khoảng **0,176377 USD** (bao gồm dự phòng embedding mẫu cũ).
Tổng **3,143672 USD**; chi phí mẫu có thể bị tính hai lần trong dự toán toàn lượt, và retry chưa dự đoán được.
Mỗi nhóm ≤3 USD, tổng ≤8 USD theo quyết định học viên. Nguồn và hash mẫu:
`outputs/runs/real-reviewed/budget_plan.json`, `scripts/plan_reviewed_budget.py`.

Thực tế `v2-fixed-reuse`: 12.810 khối, 11.908 nội dung duy nhất; **0 lượt OpenIE mới**, giữ nguyên
67.443 bộ ba nguồn; embedding **2.442.604 token vào**, ước **0,317539 USD**, usage đầy đủ;
thời gian phần dựng chỉ mục **3.560,783 giây**. Nguồn: `outputs/index-real-v2-fixed-reuse.log`,
`outputs/hipporag-real/v2-fixed-reuse/sentence-v1/corpus-v2/` (`reuse_metadata.json`).
Baseline thực tế: embedding **1.870.016 token vào**, ước **0,243102 USD**, usage đầy đủ;
mỗi phương pháp chạy 272/272 câu, 0 lỗi. Thời gian median/p90 (ms): BM25 **34,328/47,298**;
dense **702,813/972,775**; hybrid **41,435/55,853**; hybrid+validity **49,979/64,828**.
Độ trễ phụ thuộc cache đã được làm ấm theo thứ tự chạy. Nguồn: `outputs/retrieval-reviewed-baseline.log`,
`outputs/runs/real-reviewed/ranks.jsonl`, `embedding_usage.jsonl`.
Sửa số request embedding baseline trước lượt: ~~439~~ là phép chia batch sai cho câu hỏi; suy từ
6.763 nội dung kho mới theo batch 16 và 255 câu hỏi cache miss được gọi riêng, có **678 request thành công**
(423 + 255), chưa tính retry ở tầng HTTP. Số token và chi phí không thay đổi; code dự toán đã sửa.
Tạm cộng các lượt mới đã hoàn tất theo kế hoạch sau chỉ thị tiết kiệm: ba mẫu + baseline + fixed-reuse
~~**khoảng 0,737018 USD**~~ → cộng thêm orig thành **khoảng 2,054420 USD**; phần này bao gồm
ước lượng embedding mẫu orig cũ và chưa phản ánh retry
không trả usage. Các chi phí lập chỉ mục orig/v2/v2-fixed trước đó được ghi riêng ở trên.
Hai phương pháp orig chạy đủ **272/272 câu mỗi phương pháp, 0 ngoại lệ thoát ra runner**; median/p90 HippoRAG 1
**2.475,659/3.270,084 ms**, HippoRAG 2 **1.816,529/2.329,742 ms**. Sau mẫu 20 câu đã tính riêng,
NER có 252 lượt mới: **30.285 token vào, 22.916 token ra** (14.489 reasoning), cache hit 0/252;
lọc HippoRAG 2 có 272 lượt, cache hit 3/272, các lượt mới **922.843 token vào, 37.727 token ra**
(14.589 reasoning). Embedding mới **3.201 token vào**; tổng lượt orig sau mẫu ước **1,317402 USD**.
Nguồn: `outputs/retrieval-reviewed-orig.log`, `outputs/runs/real-reviewed/ner_usage.jsonl`,
`filter_usage.jsonl`, `embedding_usage.jsonl`.
Sau khi thay dự toán orig bằng usage thực tế, tổng dự kiến cập nhật là **3,170850 USD**; vẫn dưới
8 USD, từng nhóm dưới 3 USD. Nguồn: `outputs/runs/real-reviewed/budget_plan.json`.
ViHippo và bốn biến thể trên v2 đều chạy **272/272 câu, 0 ngoại lệ thoát ra runner**. Median/p90 (ms): ViHippo
**3.132,719/4.433,513**; nofuse **284,472/322,192**; no-rules **287,972/325,654**;
uniform-weights **291,087/321,137**; no-validity **288,815/323,479**. Sau mẫu 20 câu đã ghi riêng,
có **252 lượt lọc mới** với **514.002 token vào, 78.987 token ra** (28.229 reasoning); toàn bộ
**1.088/1.088** lượt lọc của bốn biến thể trúng cache. Embedding mới **4.309 token vào, 68 request**;
chi phí lượt v2 sau mẫu ước **0,988484 USD**. Cộng dồn các lượt mới khoảng **3,042904 USD**,
chưa tính retry thiếu usage. Chênh lệch độ trễ phản ánh cả việc cache đã được làm ấm.
Nguồn: `outputs/retrieval-reviewed-v2.log`, `outputs/runs/real-reviewed/filter_usage.jsonl`, `embedding_usage.jsonl`.
`vihippo-no-structchunk`: **272/272 câu, 0 ngoại lệ thoát ra runner**, median/p90 **351,260/399,616 ms**;
**272/272** lượt lọc trúng cache v2, **0 token embedding mới**. Lượt nạp đầu được khởi động lại
trước khi truy xuất câu nào hoặc gọi API để dùng tối ưu chuẩn hóa; chỉ mục giữ nguyên. Như vậy cả 12
phương pháp có **3.264/3.264** thứ hạng và 0 ngoại lệ thoát ra runner; chi phí cộng dồn chưa đổi, khoảng **3,042904 USD**.
Nguồn: `outputs/retrieval-reviewed-v2-fixed.log`, `outputs/runs/real-reviewed/ranks.jsonl`,
`filter_usage.jsonl`, `embedding_usage.jsonl`.
**Đính chính báo cáo “0 lỗi” trước đó:** log bộ lọc có **3 cảnh báo phân tích phản hồi ở orig**,
**35 cảnh báo ở v2** (7 nội dung phản hồi khác nhau, lặp qua 5 phương pháp) và **7 ở fixed-reuse**
(cùng 7 nội dung). Bộ lọc thư viện bắt lỗi cú pháp và có thể trả danh sách bộ ba rỗng; hệ thống sau đó
có thể dùng nhánh dự phòng. Vì lỗi bị thư viện bắt, bộ đếm ngoại lệ của runner không phản ánh các cảnh báo này.
Không gọi lại LLM hay sửa quy tắc phân tích sau khi đã chốt lượt; lưới dev có **0 cảnh báo** này.
Nguồn: `outputs/retrieval-reviewed-orig.log`, `outputs/retrieval-reviewed-v2.log`,
`outputs/retrieval-reviewed-v2-fixed.log`, `outputs/tune-dev-reviewed.log`.
Sau khóa dev, sáu biến thể chạy lại **212/212 câu test mỗi biến thể**, không có cache miss và
không có ngoại lệ thoát ra runner; dùng cache nên không phát sinh LLM/embedding mới. Median/p90 (ms):
ViHippo **319,592/376,255**; nofuse **301,015/358,695**; no-rules **306,733/362,497**;
uniform-weights **301,610/344,457**; no-validity **301,395/335,169**; no-structchunk
**349,172/390,205**. Log lặp **35 cảnh báo phân tích** trên năm biến thể v2 và **7** trên fixed;
lỗi metadata khi khởi động fixed đã sửa trước khi chạy câu nào. Độ trễ này là cache ấm, không so trực tiếp
với lượt ViHippo ban đầu có LLM. Nguồn: `outputs/runs/real-reviewed/tuned-test/ranks.jsonl`,
`outputs/rank-tuned-test-v2.log`, `outputs/rank-tuned-test-fixed.log`.
Dự toán hỏi đáp dev/test vượt trần, chưa gọi: chi tiết token, số lượt và chi phí ở mục 3.4.2 và
`data/eval/qa_budget_estimate.json`. Tổng chi phí mới đã ghi nhận vẫn khoảng **3,042904 USD**;
không cộng dự toán chưa chạy thành chi phí thực.

## 3.4.1 / 3.5. Kết quả truy xuất và ablation trên test

Sau khi khóa cấu hình dev: 212 câu test, trong đó **186 câu có gold** được tính Recall@5, nDCG@10 và MRR; 26 câu unanswerable không có gold, không đưa vào mẫu số truy xuất. Đối chứng dùng thứ hạng mặc định đã lưu; sáu biến thể ViHippo đã chạy lại trên test bằng cache. `hybrid+validity` giữ `demote` mặc định ban đầu. Bảy phản hồi lọc sai định dạng của v2 và ba cảnh báo orig được giữ nguyên, xem mục 3.4.3. Một lần khởi động fixed test lỗi kiểm tra tuple/list, được sửa trước khi truy xuất hoặc gọi API.

Tài liệu 16: đã chấm lại từ top-20 lưu sẵn với gold b0043 bổ sung; MRR giới hạn ở độ sâu 20. Số cũ gạch, số mới sau mũi tên; thay đổi ở chữ số thập phân thứ ba được thể hiện đầy đủ. Gold r0126 thuộc dev được sửa sau khi khóa, không chạy lại lưới hoặc chọn lại cấu hình; khóa và hash đối chiếu với bộ trước sửa tại commit `b26781c`. Không có lượt LLM/embedding mới, chi phí tài liệu 16 là 0 USD.

Bảng dưới tách all, nguồn, qtype, số bước và multihop bỏ nhóm Văn Hiến; một số nhóm rất nhỏ. Bootstrap ghép cặp 10.000 mẫu, seed 20261203; chênh lệch = ViHippo trừ đối chứng; p hai phía chưa hiệu chỉnh so sánh bội, `< 0,0002` nghĩa là không có mẫu đuôi quan sát được.

| Phương pháp | Nhóm | n | Recall@5 | nDCG@10 | MRR |
|---|---|---:|---:|---:|---:|
| bm25 | all | 186 | 0.7464 | ~~0.6562~~ → 0.6569 | 0.6583 |
| bm25 | source: graph | 151 | 0.7572 | ~~0.6717~~ → 0.6726 | 0.6782 |
| bm25 | source: manual | 35 | 0.7000 | 0.5891 | 0.5724 |
| bm25 | qtype: aggregate | 17 | 0.7059 | ~~0.5738~~ → 0.5816 | 0.5915 |
| bm25 | qtype: amended | 27 | 0.6667 | 0.5515 | 0.4603 |
| bm25 | qtype: as_of | 4 | 0.8750 | 0.5838 | 0.5083 |
| bm25 | qtype: comparison | 21 | 0.4048 | 0.3266 | 0.3454 |
| bm25 | qtype: historical | 2 | 0.0000 | 0.0967 | 0.0625 |
| bm25 | qtype: multihop | 46 | 0.6920 | 0.6676 | 0.7825 |
| bm25 | qtype: single | 69 | 0.9420 | 0.8305 | 0.7906 |
| bm25 | hops: 1 | 98 | 0.8776 | 0.7475 | 0.6937 |
| bm25 | hops: 2 | 87 | 0.6034 | ~~0.5585~~ → 0.5600 | 0.6231 |
| bm25 | hops: 3 | 1 | 0.3333 | 0.2021 | 0.2500 |
| bm25 | multihop excluding Văn Hiến | 44 | 0.7008 | 0.6786 | 0.7907 |
| dense | all | 186 | ~~0.6559~~ → 0.6546 | ~~0.5778~~ → 0.5773 | 0.5961 |
| dense | source: graph | 151 | ~~0.6225~~ → 0.6209 | ~~0.5648~~ → 0.5642 | 0.5941 |
| dense | source: manual | 35 | 0.8000 | 0.6339 | 0.6047 |
| dense | qtype: aggregate | 17 | ~~0.6765~~ → 0.6618 | ~~0.5421~~ → 0.5370 | 0.5471 |
| dense | qtype: amended | 27 | 0.6296 | 0.5329 | 0.4695 |
| dense | qtype: as_of | 4 | 0.6250 | 0.5967 | 0.6429 |
| dense | qtype: comparison | 21 | 0.3095 | 0.2980 | 0.3616 |
| dense | qtype: historical | 2 | 0.2500 | 0.3066 | 0.5000 |
| dense | qtype: multihop | 46 | 0.4783 | 0.4854 | 0.6470 |
| dense | qtype: single | 69 | 0.8986 | 0.7576 | 0.6952 |
| dense | hops: 1 | 98 | 0.8163 | 0.6926 | 0.6356 |
| dense | hops: 2 | 87 | ~~0.4828~~ → 0.4799 | ~~0.4551~~ → 0.4541 | 0.5584 |
| dense | hops: 3 | 1 | 0.0000 | 0.0000 | 0.0000 |
| dense | multihop excluding Văn Hiến | 44 | 0.4773 | 0.4881 | 0.6593 |
| hybrid | all | 186 | ~~0.7142~~ → 0.7128 | ~~0.6950~~ → 0.6953 | 0.7299 |
| hybrid | source: graph | 151 | ~~0.6943~~ → 0.6926 | ~~0.6891~~ → 0.6894 | 0.7323 |
| hybrid | source: manual | 35 | 0.8000 | 0.7207 | 0.7195 |
| hybrid | qtype: aggregate | 17 | ~~0.6176~~ → 0.6029 | ~~0.5847~~ → 0.5877 | 0.5960 |
| hybrid | qtype: amended | 27 | 0.6667 | 0.6078 | 0.5651 |
| hybrid | qtype: as_of | 4 | 0.8750 | 0.7610 | 0.8125 |
| hybrid | qtype: comparison | 21 | 0.4048 | 0.4295 | 0.4818 |
| hybrid | qtype: historical | 2 | 0.2500 | 0.3066 | 0.5000 |
| hybrid | qtype: multihop | 46 | 0.5616 | 0.6326 | 0.8129 |
| hybrid | qtype: single | 69 | 0.9565 | 0.8862 | 0.8495 |
| hybrid | hops: 1 | 98 | 0.8571 | 0.7906 | 0.7536 |
| hybrid | hops: 2 | 87 | ~~0.5575~~ → 0.5546 | ~~0.5927~~ → 0.5933 | 0.7079 |
| hybrid | hops: 3 | 1 | 0.3333 | 0.2346 | 0.3333 |
| hybrid | multihop excluding Văn Hiến | 44 | 0.5644 | 0.6340 | 0.8157 |
| hybrid+validity | all | 186 | ~~0.6362~~ → 0.6349 | ~~0.6245~~ → 0.6248 | 0.6900 |
| hybrid+validity | source: graph | 151 | ~~0.6446~~ → 0.6429 | ~~0.6344~~ → 0.6348 | 0.7113 |
| hybrid+validity | source: manual | 35 | 0.6000 | 0.5817 | 0.5981 |
| hybrid+validity | qtype: aggregate | 17 | ~~0.5294~~ → 0.5147 | ~~0.5131~~ → 0.5161 | 0.5363 |
| hybrid+validity | qtype: amended | 27 | 0.5556 | 0.5621 | 0.5471 |
| hybrid+validity | qtype: as_of | 4 | 0.5000 | 0.5443 | 0.5250 |
| hybrid+validity | qtype: comparison | 21 | 0.4286 | 0.4202 | 0.5147 |
| hybrid+validity | qtype: historical | 2 | 0.2500 | 0.3066 | 0.5000 |
| hybrid+validity | qtype: multihop | 46 | 0.4964 | 0.5445 | 0.8036 |
| hybrid+validity | qtype: single | 69 | 0.8696 | 0.8058 | 0.7765 |
| hybrid+validity | hops: 1 | 98 | 0.7653 | 0.7171 | 0.6906 |
| hybrid+validity | hops: 2 | 87 | ~~0.4943~~ → 0.4914 | ~~0.5247~~ → 0.5253 | 0.6934 |
| hybrid+validity | hops: 3 | 1 | 0.3333 | 0.2346 | 0.3333 |
| hybrid+validity | multihop excluding Văn Hiến | 44 | 0.4962 | 0.5416 | 0.8061 |
| hipporag1 | all | 186 | 0.1694 | 0.1588 | 0.1518 |
| hipporag1 | source: graph | 151 | 0.1755 | 0.1701 | 0.1624 |
| hipporag1 | source: manual | 35 | 0.1429 | 0.1102 | 0.1058 |
| hipporag1 | qtype: aggregate | 17 | 0.2059 | 0.1515 | 0.1260 |
| hipporag1 | qtype: amended | 27 | 0.2593 | 0.2738 | 0.2510 |
| hipporag1 | qtype: as_of | 4 | 0.0000 | 0.0000 | 0.0000 |
| hipporag1 | qtype: comparison | 21 | 0.4286 | 0.3958 | 0.4322 |
| hipporag1 | qtype: historical | 2 | 0.0000 | 0.0000 | 0.0000 |
| hipporag1 | qtype: multihop | 46 | 0.0435 | 0.0530 | 0.0540 |
| hipporag1 | qtype: single | 69 | 0.1449 | 0.1279 | 0.1123 |
| hipporag1 | hops: 1 | 98 | 0.1735 | 0.1592 | 0.1400 |
| hipporag1 | hops: 2 | 87 | 0.1667 | 0.1583 | 0.1648 |
| hipporag1 | hops: 3 | 1 | 0.0000 | 0.1672 | 0.1667 |
| hipporag1 | multihop excluding Văn Hiến | 44 | 0.0455 | 0.0554 | 0.0565 |
| hipporag2 | all | 186 | ~~0.6586~~ → 0.6573 | ~~0.5589~~ → 0.5585 | 0.5576 |
| hipporag2 | source: graph | 151 | ~~0.6325~~ → 0.6308 | ~~0.5494~~ → 0.5488 | 0.5615 |
| hipporag2 | source: manual | 35 | 0.7714 | 0.6001 | 0.5407 |
| hipporag2 | qtype: aggregate | 17 | ~~0.7059~~ → 0.6912 | ~~0.5586~~ → 0.5534 | 0.5488 |
| hipporag2 | qtype: amended | 27 | 0.7037 | 0.5879 | 0.5099 |
| hipporag2 | qtype: as_of | 4 | 0.8750 | 0.7044 | 0.6875 |
| hipporag2 | qtype: comparison | 21 | 0.4286 | 0.3404 | 0.4024 |
| hipporag2 | qtype: historical | 2 | 0.2500 | 0.4033 | 0.5000 |
| hipporag2 | qtype: multihop | 46 | 0.4674 | 0.4573 | 0.5867 |
| hipporag2 | qtype: single | 69 | 0.8261 | 0.6780 | 0.6004 |
| hipporag2 | hops: 1 | 98 | 0.7959 | 0.6528 | 0.5776 |
| hipporag2 | hops: 2 | 87 | ~~0.5115~~ → 0.5086 | ~~0.4597~~ → 0.4587 | 0.5414 |
| hipporag2 | hops: 3 | 1 | 0.0000 | 0.0000 | 0.0000 |
| hipporag2 | multihop excluding Văn Hiến | 44 | 0.4773 | 0.4662 | 0.6020 |
| vihippo | all | 186 | ~~0.7043~~ → 0.7030 | ~~0.6353~~ → 0.6351 | 0.6670 |
| vihippo | source: graph | 151 | ~~0.6755~~ → 0.6738 | ~~0.6162~~ → 0.6159 | 0.6580 |
| vihippo | source: manual | 35 | 0.8286 | 0.7180 | 0.7057 |
| vihippo | qtype: aggregate | 17 | ~~0.6765~~ → 0.6618 | ~~0.5810~~ → 0.5783 | 0.5760 |
| vihippo | qtype: amended | 27 | 0.7037 | 0.6276 | 0.5770 |
| vihippo | qtype: as_of | 4 | 0.8750 | 0.7044 | 0.6875 |
| vihippo | qtype: comparison | 21 | 0.4762 | 0.4296 | 0.5076 |
| vihippo | qtype: historical | 2 | 0.2500 | 0.3066 | 0.5000 |
| vihippo | qtype: multihop | 46 | 0.5109 | 0.5375 | 0.7230 |
| vihippo | qtype: single | 69 | 0.9130 | 0.7852 | 0.7395 |
| vihippo | hops: 1 | 98 | 0.8469 | 0.7435 | 0.7000 |
| vihippo | hops: 2 | 87 | ~~0.5517~~ → 0.5489 | ~~0.5208~~ → 0.5203 | 0.6364 |
| vihippo | hops: 3 | 1 | 0.0000 | 0.0000 | 0.0909 |
| vihippo | multihop excluding Văn Hiến | 44 | 0.5114 | 0.5379 | 0.7286 |
| vihippo-nofuse | all | 186 | ~~0.7410~~ → 0.7397 | ~~0.6179~~ → 0.6177 | 0.5957 |
| vihippo-nofuse | source: graph | 151 | ~~0.7208~~ → 0.7191 | ~~0.6023~~ → 0.6020 | 0.5839 |
| vihippo-nofuse | source: manual | 35 | 0.8286 | 0.6852 | 0.6466 |
| vihippo-nofuse | qtype: aggregate | 17 | ~~0.5588~~ → 0.5441 | ~~0.5229~~ → 0.5206 | 0.5206 |
| vihippo-nofuse | qtype: amended | 27 | 0.9630 | 0.7474 | 0.6633 |
| vihippo-nofuse | qtype: as_of | 4 | 0.8750 | 0.8467 | 0.8750 |
| vihippo-nofuse | qtype: comparison | 21 | 0.6429 | 0.5187 | 0.4458 |
| vihippo-nofuse | qtype: historical | 2 | 0.2500 | 0.1186 | 0.1000 |
| vihippo-nofuse | qtype: multihop | 46 | 0.4964 | 0.4998 | 0.6003 |
| vihippo-nofuse | qtype: single | 69 | 0.8986 | 0.7007 | 0.6285 |
| vihippo-nofuse | hops: 1 | 98 | 0.9082 | 0.7234 | 0.6542 |
| vihippo-nofuse | hops: 2 | 87 | ~~0.5575~~ → 0.5546 | ~~0.5007~~ → 0.5003 | 0.5252 |
| vihippo-nofuse | hops: 3 | 1 | 0.3333 | 0.4693 | 1.0000 |
| vihippo-nofuse | multihop excluding Văn Hiến | 44 | 0.5076 | 0.5004 | 0.6024 |
| vihippo-no-rules | all | 186 | ~~0.6935~~ → 0.6922 | ~~0.6317~~ → 0.6314 | 0.6637 |
| vihippo-no-rules | source: graph | 151 | ~~0.6722~~ → 0.6705 | ~~0.6058~~ → 0.6055 | 0.6446 |
| vihippo-no-rules | source: manual | 35 | 0.7857 | 0.7433 | 0.7462 |
| vihippo-no-rules | qtype: aggregate | 17 | ~~0.6471~~ → 0.6324 | ~~0.6280~~ → 0.6253 | 0.6446 |
| vihippo-no-rules | qtype: amended | 27 | 0.7037 | 0.6148 | 0.5467 |
| vihippo-no-rules | qtype: as_of | 4 | 0.8750 | 0.7044 | 0.6875 |
| vihippo-no-rules | qtype: comparison | 21 | 0.4524 | 0.4352 | 0.5262 |
| vihippo-no-rules | qtype: historical | 2 | 0.2500 | 0.3066 | 0.5000 |
| vihippo-no-rules | qtype: multihop | 46 | 0.4891 | 0.5143 | 0.7074 |
| vihippo-no-rules | qtype: single | 69 | 0.9130 | 0.7825 | 0.7303 |
| vihippo-no-rules | hops: 1 | 98 | 0.8571 | 0.7426 | 0.6912 |
| vihippo-no-rules | hops: 2 | 87 | ~~0.5172~~ → 0.5144 | ~~0.5140~~ → 0.5135 | 0.6397 |
| vihippo-no-rules | hops: 3 | 1 | 0.0000 | 0.0000 | 0.0556 |
| vihippo-no-rules | multihop excluding Văn Hiến | 44 | 0.4886 | 0.5137 | 0.7122 |
| vihippo-uniform-weights | all | 186 | ~~0.6962~~ → 0.6949 | ~~0.6369~~ → 0.6366 | 0.6682 |
| vihippo-uniform-weights | source: graph | 151 | ~~0.6689~~ → 0.6672 | ~~0.6157~~ → 0.6154 | 0.6562 |
| vihippo-uniform-weights | source: manual | 35 | 0.8143 | 0.7284 | 0.7200 |
| vihippo-uniform-weights | qtype: aggregate | 17 | ~~0.6765~~ → 0.6618 | ~~0.6002~~ → 0.5975 | 0.6005 |
| vihippo-uniform-weights | qtype: amended | 27 | 0.7037 | 0.6341 | 0.5724 |
| vihippo-uniform-weights | qtype: as_of | 4 | 0.8750 | 0.7044 | 0.6875 |
| vihippo-uniform-weights | qtype: comparison | 21 | 0.4524 | 0.4287 | 0.5076 |
| vihippo-uniform-weights | qtype: historical | 2 | 0.2500 | 0.3066 | 0.5000 |
| vihippo-uniform-weights | qtype: multihop | 46 | 0.4891 | 0.5332 | 0.7217 |
| vihippo-uniform-weights | qtype: single | 69 | 0.9130 | 0.7852 | 0.7395 |
| vihippo-uniform-weights | hops: 1 | 98 | 0.8469 | 0.7490 | 0.7039 |
| vihippo-uniform-weights | hops: 2 | 87 | ~~0.5345~~ → 0.5316 | ~~0.5179~~ → 0.5174 | 0.6348 |
| vihippo-uniform-weights | hops: 3 | 1 | 0.0000 | 0.0000 | 0.0833 |
| vihippo-uniform-weights | multihop excluding Văn Hiến | 44 | 0.4886 | 0.5335 | 0.7272 |
| vihippo-no-validity | all | 186 | ~~0.7070~~ → 0.7056 | ~~0.6342~~ → 0.6340 | 0.6637 |
| vihippo-no-validity | source: graph | 151 | ~~0.6788~~ → 0.6772 | ~~0.6151~~ → 0.6148 | 0.6545 |
| vihippo-no-validity | source: manual | 35 | 0.8286 | 0.7168 | 0.7033 |
| vihippo-no-validity | qtype: aggregate | 17 | ~~0.6765~~ → 0.6618 | ~~0.5810~~ → 0.5783 | 0.5760 |
| vihippo-no-validity | qtype: amended | 27 | 0.7037 | 0.6126 | 0.5571 |
| vihippo-no-validity | qtype: as_of | 4 | 0.8750 | 0.7044 | 0.6875 |
| vihippo-no-validity | qtype: comparison | 21 | 0.4762 | 0.4276 | 0.5036 |
| vihippo-no-validity | qtype: historical | 2 | 0.2500 | 0.3066 | 0.5000 |
| vihippo-no-validity | qtype: multihop | 46 | 0.5217 | 0.5426 | 0.7230 |
| vihippo-no-validity | qtype: single | 69 | 0.9130 | 0.7852 | 0.7395 |
| vihippo-no-validity | hops: 1 | 98 | 0.8469 | 0.7393 | 0.6946 |
| vihippo-no-validity | hops: 2 | 87 | ~~0.5575~~ → 0.5546 | ~~0.5231~~ → 0.5226 | 0.6355 |
| vihippo-no-validity | hops: 3 | 1 | 0.0000 | 0.0000 | 0.0909 |
| vihippo-no-validity | multihop excluding Văn Hiến | 44 | 0.5227 | 0.5433 | 0.7286 |
| vihippo-no-structchunk | all | 186 | 0.5941 | ~~0.5563~~ → 0.5566 | 0.5662 |
| vihippo-no-structchunk | source: graph | 151 | 0.5430 | ~~0.5168~~ → 0.5173 | 0.5318 |
| vihippo-no-structchunk | source: manual | 35 | 0.8143 | 0.7263 | 0.7148 |
| vihippo-no-structchunk | qtype: aggregate | 17 | 0.4412 | ~~0.4636~~ → 0.4673 | 0.4427 |
| vihippo-no-structchunk | qtype: amended | 27 | 0.7778 | 0.6917 | 0.6565 |
| vihippo-no-structchunk | qtype: as_of | 4 | 0.6250 | 0.6077 | 0.5500 |
| vihippo-no-structchunk | qtype: comparison | 21 | 0.4286 | 0.3885 | 0.4602 |
| vihippo-no-structchunk | qtype: historical | 2 | 0.7500 | 0.4434 | 0.4167 |
| vihippo-no-structchunk | qtype: multihop | 46 | 0.3696 | 0.4265 | 0.5525 |
| vihippo-no-structchunk | qtype: single | 69 | 0.7536 | 0.6639 | 0.6080 |
| vihippo-no-structchunk | hops: 1 | 98 | 0.7551 | 0.6656 | 0.6155 |
| vihippo-no-structchunk | hops: 2 | 87 | 0.4195 | ~~0.4375~~ → 0.4383 | 0.5154 |
| vihippo-no-structchunk | hops: 3 | 1 | 0.0000 | 0.1672 | 0.1667 |
| vihippo-no-structchunk | multihop excluding Văn Hiến | 44 | 0.3636 | 0.4217 | 0.5492 |

So sánh bootstrap ghép cặp (10.000 mẫu, seed 20261203):

| Đối chứng | Chỉ số | Chênh lệch | CI 95% | p hai phía |
|---|---|---:|---|---:|
| bm25 | ndcg@10 | ~~-0.0208~~ → -0.0218 | ~~[-0.0748, 0.0335]~~ → [-0.0758, 0.0325] | ~~0.4486~~ → 0.4284 |
| bm25 | recall@5 | ~~-0.0421~~ → -0.0435 | ~~[-0.1048, 0.0197]~~ → [-0.1062, 0.0188] | ~~0.1894~~ → 0.1712 |
| dense | ndcg@10 | ~~0.0575~~ → 0.0578 | ~~[0.0249, 0.0904]~~ → [0.0251, 0.0906] | ~~0.0014~~ → 0.0012 |
| dense | recall@5 | 0.0484 | [0.0108, 0.0860] | 0.0112 |
| hybrid | ndcg@10 | ~~-0.0597~~ → -0.0602 | ~~[-0.0993, -0.0209]~~ → [-0.0997, -0.0214] | ~~0.0026~~ → 0.0024 |
| hybrid | recall@5 | -0.0099 | [-0.0529, 0.0323] | 0.6642 |
| hybrid+validity | ndcg@10 | ~~0.0108~~ → 0.0103 | ~~[-0.0340, 0.0552]~~ → [-0.0342, 0.0550] | ~~0.6424~~ → 0.6566 |
| hybrid+validity | recall@5 | 0.0681 | [0.0152, 0.1219] | 0.0116 |
| hipporag1 | ndcg@10 | ~~0.4765~~ → 0.4763 | ~~[0.4088, 0.5404]~~ → [0.4084, 0.5401] | < 0.0002 |
| hipporag1 | recall@5 | ~~0.5349~~ → 0.5336 | ~~[0.4597, 0.6075]~~ → [0.4597, 0.6048] | < 0.0002 |
| hipporag2 | ndcg@10 | ~~0.0764~~ → 0.0766 | ~~[0.0399, 0.1140]~~ → [0.0402, 0.1140] | < 0.0002 |
| hipporag2 | recall@5 | 0.0457 | [0.0027, 0.0914] | 0.0434 |

Nguồn: `data/eval/test_retrieval_summary.json`, `data/eval/test_retrieval_summary.md`, `outputs/runs/real-reviewed/ranks.jsonl`, `tuned-test/ranks.jsonl`; cấu hình và hash đã khóa tại `dev_tuning.json`, `dev_lock.json`.

## 3.4.2. Kết quả hỏi đáp

~~Chưa chạy hỏi đáp thật~~ (trạng thái trước tài liệu 12): dự toán dev **3,392122 USD** và test **11,767980 USD** đều vượt ngưỡng
3 USD/lượt; cộng khoảng **3,042904 USD** các lượt truy xuất đã làm thì tổng dự kiến **18,203006 USD**,
vượt trần 8 USD học viên đặt. Dừng trước khi gọi LLM hỏi đáp. Ước dev có 358 prompt trả lời duy nhất,
tối đa 358 lượt sinh và 358 lượt kiểm; test có 1.245 prompt, tối đa 1.245 lượt sinh và 1.245 lượt kiểm.
Ước lượng dùng 400 token đầu ra/lượt và giả định bộ kiểm nhìn toàn bộ top-5; cache, trích dẫn ít hơn và
từ chối có thể làm chi phí thực thấp hơn. Đây **không phải usage thực**. Kết quả test phạm vi tiết kiệm hai phương pháp
được ghi ở phần Tài liệu 12; phân tích lỗi cần kết quả hỏi đáp vẫn chưa hoàn tất. Nguồn:
`data/eval/qa_budget_estimate.json`, `scripts/qa_budget_report.py`.

## Ghi chú trung thực bắt buộc đưa vào đề án (Hạn chế / phương pháp)
- Embedding dùng Azure OpenAI thay cho BGE-M3 như đề cương.
- Sinh câu hỏi, kiểm tra và lập chỉ mục dùng cùng một LLM (`gpt-5.6-luna`) do giới hạn chi phí → mức độc lập của bước kiểm tra hạn chế.
- 50 câu ngoài đồ thị do LLM soạn trực tiếp từ văn bản, học viên duyệt (không phải học viên tự viết như đề cương).
- Ablation (a) giữ nguyên bộ ba OpenIE của khoản và chỉ thay đơn vị đoạn văn; không trích xuất lại theo khối
  cố định do giới hạn chi phí. Lượt `v2-fixed` đầy đủ dừng tại 5.100/12.810 khối.
- Đồ thị tham chiếu: học viên kiểm tra thủ công, có rà soát hỗ trợ bằng AI.
- Văn bản hành chính bị thay thế chỉ có bản ảnh quét được biểu diễn là nút ngoài kho (như văn bản QPPL viện dẫn).
- Kho lệch nguồn: Trường ĐH Văn Hiến ≈ 50%; chưa có kế hoạch, công văn; thông báo 46%.

### Bộ graph sau một lượt bù (seed 20261203): 222 câu

| qtype | Quota dự kiến | Số cuối | Thiếu so với quota |
|---|---:|---:|---:|
| single | 74 | 74 | 0 |
| multihop_2 | 67 | 52 | 15 |
| multihop_3 | 8 | 1 | 7 |
| amended | 30 | 27 | 3 |
| historical | 6 | 1 | 5 |
| comparison | 20 | 22 | 0 |
| aggregate | 20 | 17 | 3 |
| unanswerable | 25 | 28 | 0 |

Tổng 222/250; nhóm lớn nhất 44/222; Văn Hiến 35/222; nhiễu 13 (≤20).
Trần nhóm và Văn Hiến tính trên số câu thực tế, mỗi nhóm xuất hiện trong seed được tính một lần. Tối ưu số lượng sau lọc, ràng buộc và khử trùng; không tăng single quá 74. Thiếu theo bảng vì nguồn đạt judge và điều kiện chống trùng/trần nhóm không đủ; historical và multihop ba bước không được ép sinh thêm. Judge valid chưa phải nhãn học viên.
Cụ thể: multihop_2 thiếu do trùng bằng chứng và giới hạn nhóm; multihop_3 và historical mỗi loại chỉ có một câu đạt từ lượt trước; amended thiếu do số câu đạt còn hạn chế; aggregate thiếu do nháp không đủ hai thành phần nguyên văn hoặc không qua kiểm tra. Hai unanswerable cũ bị loại thêm: r0317 có đáp án ở BM25 top-1, r0147 thiếu bối cảnh.
Lượt bù sinh: {'logical_prompt_tokens': 97866, 'new_prompt_tokens': 97866, 'logical_completion_tokens': 29726, 'new_completion_tokens': 29726, 'logical_total_tokens': 127592, 'new_total_tokens': 127592, 'new_calls': 67}. Judge: {'logical_prompt_tokens': 129619, 'new_prompt_tokens': 129619, 'logical_completion_tokens': 20233, 'new_completion_tokens': 20233, 'logical_total_tokens': 149852, 'new_total_tokens': 149852, 'new_calls': 54}.
Nguồn: `data/qgen/final_graph.jsonl`, `final_supplement_checked.jsonl`, `final_supplement_judge.jsonl`, `unanswerable_rejection_audit.md`.

## Tài liệu 12: kiểm tra bổ sung

Nguồn dữ liệu và thứ hạng đã khóa tại commit `6cacb8f`; phép đo offline ở `scripts/audit_task12.py`, `data/eval/task12_offline.md`, commit `ee6c256`. Phần A không phát sinh LLM/embedding.

### A1. HippoRAG 1

20 câu test đầu: NER rỗng **0/20**, cache đủ **20/20**; 23.869 key cụm từ và embedding cùng thứ tự truy xuất; 6.756 chunk key trong ánh xạ đều thuộc key đoạn. Seed và cosine ở `data/eval/task12_hipporag1.md`; một số seed rất chung, ví dụ Đại học Huế nối tới 1.781 đoạn và một số câu chỉ nhận diện thực thể này. Điều này có thể góp phần giải thích điểm thấp, chưa chứng minh nguyên nhân duy nhất. Top đã lưu: 211/212 câu có 20 PID, một câu rỗng; MRR chỉ trên danh sách depth 20. Chưa có căn cứ sửa bug hay thay số cũ.

### A2. Hiệu lực

**57/186** câu có gold khác valid: `not_yet` 53, `doc_expired` 3, `amended` 1, `repealed` 0 (đếm theo câu, các trạng thái có thể giao nhau). Theo qtype: multihop 36, as_of 2, comparison 6, aggregate 3, historical 1, single 6, amended 3. Mốc năm học hoặc năm tuyển sinh thường bị diễn giải thành mốc hiệu lực; mười ví dụ, ngày và bằng chứng ở báo cáo offline. Các trường hợp gold/trạng thái nghi vấn cần kiểm tra thủ công; chưa kết luận nhãn sai. Không sửa logic hay dữ liệu.

| qtype | amended | repealed | doc_expired | not_yet |
|---|---:|---:|---:|---:|
| aggregate | 0 | 0 | 0 | 3 |
| amended | 0 | 0 | 1 | 2 |
| as_of | 0 | 0 | 0 | 2 |
| comparison | 0 | 0 | 0 | 6 |
| historical | 0 | 0 | 0 | 1 |
| multihop | 1 | 0 | 1 | 34 |
| single | 0 | 0 | 1 | 5 |


### A3. Bootstrap ablation

Ghép cặp, ViHippo trừ biến thể; 10.000 mẫu, seed 20261203; nhóm thời gian gộp amended/as_of/historical.

| Biến thể | Chỉ số | Tất cả (n=186) | Thời gian (n=33) | Multihop (n=46) |
|---|---|---|---|---|
| vihippo-nofuse | recall@5 | -0.0367 [-0.0806, 0.0054] | -0.2121 [-0.3636, -0.0909] | 0.0145 [-0.0543, 0.0870] |
| vihippo-nofuse | ndcg@10 | ~~0.0174 [-0.0200, 0.0553]~~ → 0.0174 [-0.0201, 0.0553] | -0.1039 [-0.2095, 0.0003] | 0.0376 [-0.0227, 0.0974] |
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
| vihippo-no-structchunk | recall@5 | ~~0.1102 [0.0511, 0.1694]~~ → 0.1089 [0.0497, 0.1680] | -0.0606 [-0.2121, 0.1212] | 0.1413 [0.0543, 0.2283] |
| vihippo-no-structchunk | ndcg@10 | ~~0.0791 [0.0272, 0.1306]~~ → 0.0785 [0.0267, 0.1299] | -0.0490 [-0.1690, 0.0812] | 0.1110 [0.0313, 0.1893] |
| vihippo-no-structchunk | mrr | 0.1008 [0.0386, 0.1636] | -0.0434 [-0.1802, 0.1007] | 0.1706 [0.0530, 0.2854] |


### A4. Không chọn lại theo test

`hybrid+validity` và `vihippo-nofuse` không được dùng để chọn lại cấu hình. `vihippo-nofuse` chỉ là ablation bỏ hợp nhất RRF. Cấu hình chọn trên dev giữ nguyên.

### A5. Đồ thị, máy và lưới dev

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


Đối chiếu 7 dự đoán/14 tham chiếu: ba dự đoán nguồn DHH-2635-0 có cùng vị trí đích với tham chiếu nhưng đích `176/QĐ-ĐHH#kem` so với `176/QĐ-ĐHH`; hai dự đoán DHH-2862-0 có cùng vị trí đích với tham chiếu nhưng đích là tên quy định kèm theo so với `1504/QĐ-ĐHH`. Hai dự đoán còn lại cùng nguồn có vị trí đích 4.4 và 4.5 không có dòng gold cùng vị trí; các nguồn khác không có dự đoán tương ứng. Chưa kiểm chứng đủ để coi mọi cặp khác định danh là cùng văn bản; cần đối chiếu và duyệt trước khi sửa cách ghép. Danh sách 21 tuple tại `data/eval/task12_offline.md`.

Máy hiện tại: Intel Core i3-12100, RAM 34.029.740.032 byte, Windows 11 Pro 10.0.26300 64-bit, Python 3.12.10, python-igraph 0.11.8; chưa có bằng chứng độc lập đây là cấu hình máy tại thời điểm chạy cũ.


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


Chỉ mục v2: 6.763 nút đoạn, 28.298 nút thực thể, 502 nút văn bản, 66.064 bộ ba, 223.312 cạnh. `edge_kind`: fact 55.702, fact+synonym 399, passage 97.350, synonym 61.832, thuộc văn bản 7.244, căn cứ 461, ban hành 62, dẫn chiếu 212, sửa đổi 24, bãi bỏ 4, thay thế 22; synonym gồm 61.832 cạnh riêng và 399 cạnh fact+synonym, tổng 62.231. OpenIE 9.666.374 token vào / 4.992.031 token ra, 40.219,2 giây, 0 lỗi; token embedding không đo được. Nguồn: `data/eval/task12_index_stats.json`, `outputs/index-real-v2.log`. Bảng độ trễ test ở trên không tách được LLM khỏi phần còn lại.

## Tài liệu 12: hỏi đáp test và chi phí

Pilot 20 câu ViHippo: 20 lượt mới, 0 cache hit, **0,052889 USD**; ngoại suy ban đầu **1,115958 USD** cho toàn bộ hai phương pháp sau trừ prompt trùng cache, dưới trần 3 USD. Sau lần tạm dừng do Windows giữ khóa tệp, đã đối chiếu đầy đủ usage/câu trả lời của lượt cuối trước khi tiếp tục. Chi tiết ở `data/eval/task12_qa/pilot.json`.

Toàn bộ: 424 câu-phương pháp, 422 lượt LLM mới, 2 cache hit; 556,826 token vào, 83,159 token ra (trong đó 29,341 reasoning token, đã tính trong token ra), **1.055780 USD** theo 1/6 USD mỗi triệu token. Phần A và chụp ảnh: 0 USD. Tổng mới của tài liệu 12 **1.055780 USD**. Không gọi LLM chấm độ trung thực.

Nguồn: `data/eval/task12_qa/usage.jsonl`, `answers.jsonl`, `report.md`, `scripts/qa_task12.py`, commit `db20d0f`; cấu hình và dữ liệu đã khóa tại `6cacb8f`, audit offline ở `ee6c256`.

# QA test tài liệu 12

Đã xử lý 424/424 lượt câu-phương pháp. ĐỦ 424 lượt.
Không đo độ trung thực bằng LLM do giới hạn ngân sách. Trích dẫn chính xác = số PID trích dẫn thuộc gold / tổng số PID trích dẫn, gồm cả câu không có gold. Chỉ số nội dung tính trên phản hồi hợp lệ theo schema. Từ chối đúng dùng mẫu số toàn bộ câu unanswerable: phản hồi sai schema được tính là chưa xác nhận từ chối, nên đây là cận dưới.

| Phương pháp | Nhóm | n / hợp lệ schema | EM | F1 | Từ chối đúng | Từ chối sai | Chính xác trích dẫn | Hợp lệ schema |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| vihippo | all | 212 / 212 | 0.1559 | ~~0.4309~~ → 0.4304 | 0.9615 | 0.2634 | ~~0.6117~~ → 0.6154 | 1.0000 |
| vihippo | multihop | 46 / 46 | 0.0217 | 0.2848 | — | 0.4783 | 0.6818 | 1.0000 |
| vihippo | aggregate | 17 / 17 | 0.4118 | ~~0.5441~~ → 0.5392 | — | 0.3529 | ~~0.6552~~ → 0.6897 | 1.0000 |
| vihippo | single | 69 / 69 | 0.2029 | 0.4983 | — | 0.0435 | 0.8133 | 1.0000 |
| vihippo | amended | 27 / 27 | 0.1111 | 0.4370 | — | 0.1481 | 0.4634 | 1.0000 |
| vihippo | as_of | 4 / 4 | 0.0000 | 0.5877 | — | 0.0000 | 0.8000 | 1.0000 |
| vihippo | comparison | 21 / 21 | 0.1905 | 0.4343 | — | 0.5714 | 0.5455 | 1.0000 |
| vihippo | unanswerable | 26 / 26 | — | — | 0.9615 | — | 0.0000 | 1.0000 |
| vihippo | historical | 2 / 2 | 0.0000 | 0.0714 | — | 1.0000 | 1.0000 | 1.0000 |
| hybrid | all | 212 / 211 | 0.1237 | ~~0.4047~~ → 0.4038 | 0.8462 | 0.2366 | ~~0.6117~~ → 0.6154 | 0.9953 |
| hybrid | multihop | 46 / 46 | 0.0217 | 0.2871 | — | 0.4348 | 0.7015 | 1.0000 |
| hybrid | aggregate | 17 / 17 | 0.4118 | ~~0.5588~~ → 0.5490 | — | 0.4118 | ~~0.6000~~ → 0.6333 | 1.0000 |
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
| all | f1 | 186 | ~~0.0262~~ → 0.0267 | ~~[-0.0065, 0.0605]~~ → [-0.0059, 0.0607] |
| aggregate | em | 17 | 0.0000 | [-0.1765, 0.1765] |
| aggregate | f1 | 17 | ~~-0.0147~~ → -0.0098 | ~~[-0.1912, 0.1618]~~ → [-0.1863, 0.1667] |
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


Ảnh demo: `docs/screenshots/task12-multihop.jpg`, `task12-amended.jpg`, `task12-refusal.jpg`; cách phát lại cache và giới hạn được ghi ở `docs/screenshots/README.md`.
