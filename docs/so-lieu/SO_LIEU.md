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
Độ dài trung bình graph: câu hỏi 28.0 từ; tổng đáp án 8.4 từ (tách theo khoảng trắng).
Độ dài trung bình manual: câu hỏi 28.4 từ; tổng đáp án 6.3 từ (tách theo khoảng trắng).

Phân bố theo cơ quan (một câu có thể thuộc nhiều cơ quan): Đại học Huế: 127; Trường Đại học Nha Trang: 47; Trường Đại học Văn Hiến: 45; Đại học Quốc gia Hà Nội: 37; Thủ tướng Chính phủ: 3; Đại học Sư phạm Hà Nội 2: 2; Trường Đại học Kinh tế, Đại học Huế: 2; Đại học Bách khoa Hà Nội: 2; Trường Đại học Nông Lâm, Đại học Huế: 1; Trường Đại học Cần Thơ: 1.
Phân bố theo nhóm (một câu có thể thuộc nhiều nhóm): dh-van-hien-dao-tao-trinh-do-dai-hoc-theo-2022: 45; dh-hue-tuyen-sinh-va-dao-tao-trinh-do-2021: 44; nha-trang-tien-si: 44; dh-hue-ban-hanh-quy-dinh-cach-lap-so-2025: 30; dh-quoc-gia-ha-noi-quan-ly-hoat-dong-khoa-hoc-va-2015: 22; dh-hue-dao-tao-tu-xa-trinh-do-dai: 20; dh-quoc-gia-ha-noi-quan-ly-tai-san-tri-tue-o-2021: 15; dh-hue-ban-hanh-quy-che-tuyen-sinh-dai-2023: 14; dh-hue-ve-dieu-kien-trinh-tu-thu-tuc: 12; distractor: 11; dh-hue-ve-viec-phan-cong-nhiem-vu-cua-2022: 4; dh-hue-ban-hanh-quy-dinh-dieu-kien-trinh-2022: 3; chinhphu-quy-hoach-vung-2026: 3.
Số lần PID manual không ánh xạ được manifest: 0.

Nhãn dùng nguyên trạng: học viên–judge đồng thuận 48/222; bảng nhầm lẫn (học viên Đ/S × judge Đ/S) = [[48, 0], [174, 0]], κ = 0. Judge đã chọn toàn bộ 222 câu là Đ trước khi học viên duyệt; không diễn giải κ này cho tập ứng viên ban đầu.
Học viên xác nhận 272/272 dùng sau sửa; 174 graph và 5 manual được đánh dấu `student_fixed`. Các nhóm lý do có thể chồng lấn: Bổ sung/làm rõ ngữ cảnh: 172; Đáp án hoặc bằng chứng: 13; Có câu hỏi thay thế nguyên văn: 11.
Hai mẫu 27 câu không trùng, seed 20261203: học viên gán lại sớm nhất 17/12/2026 và người hướng dẫn kiểm. Nguồn: `data/viadmin_mhqa.jsonl`, `data/qgen/disagreements.md`, `data/qgen/repeat_student_20261217.csv`, `data/qgen/review_supervisor.csv`.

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

⏳ data/rule_evaluation.md hiện tính trên đồ thị CHƯA kiểm thủ công → phải chạy lại `scripts/corpus/eval_rules.py` sau khi sửa
parser lần cuối. Ghi P/R/F1 theo loại quan hệ cho **tập giữ lại** (số báo cáo) và tập chỉnh (chỉ tham khảo).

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

## 3.4.1 / 3.4.2 / 3.5. Kết quả truy xuất, hỏi đáp, ablation
⬜ Recall@5, nDCG@10, MRR (~~test 240~~ → test 212 theo bộ đã duyệt, tách graph/manual, theo qtype, theo hops); EM, F1, độ trung thực, tỉ lệ từ chối đúng;
bảng ablation (a)–(d); so sánh `hybrid` vs `hybrid+validity` vs `vihippo`.
(Kết quả demo 7 câu ở outputs/runs/smoke-* chỉ để kiểm tra code, KHÔNG đưa vào đề án.)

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
