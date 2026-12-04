# Nhiệm vụ cho Codex: hoàn tất thực nghiệm (từ 03/12/2026 21:40)

Đọc `README.md`, `docs/so-lieu/SO_LIEU.md`, `docs/codex/08-viadmin-mhqa.md`, `docs/codex/09-qa-eval.md`. Parser đóng băng
từ `40a01ae`. Không sửa `third_party/`. Không đọc/in `.env` (chương trình tự nạp qua `load_env()`). Mỗi phần một commit,
test offline + `ruff check .` sạch. Sau MỖI phần có số liệu: cập nhật `SO_LIEU.md` đúng mục (số + file + commit; số cũ thì
gạch bỏ và ghi lý do).

## 0. Ngân sách (áp dụng cho mọi phần)
Credit Azure còn ~20 USD và đang bị tính theo giá cũ. Trước MỌI lượt gọi LLM hoặc embedding: in số lượt gọi, ước token
vào/ra và ước tiền theo 1,00 USD/1M token vào, 6,00 USD/1M token ra (LLM) và 0,13 USD/1M token (embedding). Lượt nào ước
> 3 USD thì DỪNG hỏi học viên. Luôn dùng cache; không gọi lại thứ đã có cache. Cộng dồn tiền đã ước vào SO_LIEU.md mục 3.4.3.

## 1. Dừng v2-fixed (làm ngay)
Dừng tiến trình lập chỉ mục v2-fixed, không khởi chạy lại; giữ checkpoint (4.500/12.810 khối). Để v2 chạy nốt embedding.
Ghi vào SO_LIEU.md: thời gian, token OpenIE của v2 khi xong; token đã dùng cho v2-fixed trước khi dừng.

## 2. Ablation (a) không gọi LLM: hồ sơ `v2-fixed-reuse`
- Khối cố định theo câu từ `chunking.py` (~12.810 khối).
- Bộ ba / thực thể của mỗi khối = hợp bộ ba OpenIE của hồ sơ v2 thuộc các pid mà khối chồng lấn (char_start/char_end).
  KHÔNG gọi OpenIE. Đồ thị cụm từ và cạnh đồng nghĩa như v2; nút đoạn văn thay bằng khối, cạnh khối–cụm từ theo bộ ba đã gán;
  lớp văn bản, quan hệ quy tắc, hiệu lực chuyển sang khối như `chunking.py`. Kết quả ánh xạ về pid vàng qua `ChunkMappedRetriever`.
- Chỉ embedding khối (in ước tiền trước). `vihippo-no-structchunk` dùng hồ sơ này.
- Ghi vào docstring + SO_LIEU.md (mục 3.3 và "Ghi chú trung thực"): "ablation (a) giữ nguyên tập bộ ba trích xuất ở mức khoản,
  chỉ thay đơn vị đoạn văn; không trích xuất lại trên khối cố định do giới hạn chi phí; lượt lập chỉ mục v2-fixed đầy đủ dừng ở
  4.500/12.810 khối". Test offline cho phép gán bộ ba theo chồng lấn.

## 3. Truy xuất trước khi có nhãn (khi v2 xong)
Chạy truy xuất depth 20 cho cả 272 câu nháp (`data/qgen/final_graph.jsonl` 222 câu + `data/qgen/manual_50.jsonl`) với:
bm25, dense, hybrid, hybrid+validity, hipporag1, hipporag2, vihippo, vihippo-nofuse, vihippo-no-rules,
vihippo-uniform-weights, vihippo-no-validity, vihippo-no-structchunk (khi phần 2 xong). Lưu `outputs/runs/real-prelabel/`.
KHÔNG tính, KHÔNG báo chỉ số nào trên câu thuộc tập test. Chỉ báo số câu đã chạy, độ trễ truy xuất trung vị/p90 theo phương
pháp, lỗi nếu có.

## ⏸ ĐIỂM DỪNG 1: chờ nhãn học viên
Các phần 4–8 cần `data/qgen/review_graph_222.xlsx` và `data/qgen/manual_50_review.csv` đã được học viên điền. Nếu chưa có
thì làm phần 9 rồi dừng, báo trạng thái.

## 4. κ và xuất bộ dữ liệu
- `scripts/qgen/kappa.py`: Cohen's κ giữa nhãn học viên và judge trên 222 câu graph; bảng nhầm lẫn; danh sách bất đồng
  (`data/qgen/disagreements.md`) để học viên xem lại. Câu học viên sửa (`student_fix`) thì áp bản sửa.
- Chọn ngẫu nhiên (seeded) 10% để học viên gán lại sau ≥ 2 tuần (sớm nhất 17/12/2026) và 10% cho người hướng dẫn kiểm;
  xuất 2 bảng tương ứng vào `data/qgen/`.
- `scripts/qgen/export.py` → `data/viadmin_mhqa.jsonl`: chỉ câu học viên đánh Đ; dev 60 / test còn lại, phân tầng theo
  qtype × source, seed 20261203. Kiểm `load_questions` + `unknown_gold`. Thống kê 3.1.3 vào SO_LIEU.md (qtype × source × split,
  số bước, độ dài câu hỏi/đáp án, theo trường/nhóm).

## 5. Chỉnh tham số trên dev
Lưới nhỏ, CHỈ trên 60 câu dev, chỉ số chọn: nDCG@10 (phụ: Recall@5):
`VIHIPPO_RRF_WEIGHT_DENSE` ∈ {0; 0,5; 1,0}; `VIHIPPO_VALIDITY_MODE` ∈ {penalty, demote}; `VIHIPPO_DOC_SEED_WEIGHT` ∈ {0,5; 1,0}.
Dùng lại ranks/caches; ước tiền trước. Chốt cấu hình (ghi vào config mặc định + SO_LIEU.md mục 3.3 kèm bảng kết quả dev).
Đối chứng KHÔNG chỉnh gì (cấu hình mặc định của tác giả gốc). Sau đó không đổi tham số nữa.

## 6. Kết quả truy xuất trên test
Tính chỉ số từ ranks đã lưu (chạy lại các biến thể vihippo với cấu hình đã chốt). Bảng: Recall@5, nDCG@10, MRR theo phương
pháp; tách graph/manual; theo qtype; theo hops; bảng phụ multihop bỏ nhóm Văn Hiến; bảng ablation (a)–(d); so sánh hybrid vs
hybrid+validity vs vihippo. Kiểm định ý nghĩa: paired bootstrap (10.000 lần, seed cố định) cho vihippo so với từng đối chứng
về nDCG@10 và Recall@5, báo khoảng tin cậy 95% của chênh lệch. Ghi SO_LIEU.md mục 3.4.1 và 3.5.

## 7. Hỏi đáp (tài liệu 09)
Chạy trên dev trước (chỉnh prompt chỉ trên dev, chốt hash prompt), rồi test, cho 7 phương pháp: bm25, dense, hybrid,
hybrid+validity, hipporag1, hipporag2, vihippo. Ước tiền trước (nếu > 3 USD cho test thì hỏi). EM, F1, độ trung thực, từ chối
đúng, từ chối sai, trích dẫn đúng, độ trễ. Ghi SO_LIEU.md mục 3.4.2, 3.4.3.

## 8. Phân tích lỗi (mục 3.6)
Lấy mẫu seeded 30 câu test vihippo sai (gold không trong top-5 hoặc EM=0) ưu tiên phủ các qtype; với mỗi câu: hạng gold ở từng
tầng của PipelineResult (PPR, vector, RRF, lọc hiệu lực), hạt giống, time_scope, lỗi parser/OpenIE liên quan. Phân loại nguyên
nhân (nhận diện thực thể/hạt giống, OpenIE thiếu bộ ba, phân đoạn, lọc hiệu lực sai, RRF kéo tụt, nhãn có vấn đề, LLM trả lời
sai dù truy xuất đúng). Xuất `data/error_analysis.md` (bảng đếm + 1–2 ví dụ mỗi loại), ghi tóm tắt vào SO_LIEU.md.

## 9. Bản thử nghiệm hệ thống hỏi đáp ViHippo (mục 3.2; làm được ngay, không cần nhãn)
- Ứng dụng web cục bộ tối giản: FastAPI + một trang HTML (hoặc Streamlit). Không phân quyền, không quản trị người dùng.
- Chức năng: ô nhập câu hỏi → truy xuất ViHippoRAG (cấu hình mặc định, hồ sơ v2) → câu trả lời có trích dẫn tới văn bản/điều/
  khoản (bấm để xem nguyên văn đoạn, trạng thái hiệu lực, văn bản sửa đổi nếu có); từ chối khi không đủ căn cứ; khung "Giải
  thích truy xuất" hiển thị tham chiếu văn bản nhận diện được, time_scope, hạt giống, top-5 qua các tầng; trang "Nạp văn bản"
  chỉ cần mô tả/CLI (không bắt buộc giao diện).
- Giao diện: KHÔNG dùng emoji, chỉ dùng icon (Lucide, qua lucide-static/CDN hoặc Lucide React nếu dùng React).
- Dùng cache; mỗi câu hỏi demo ≈ 2 lượt LLM. Chạy thử 5 câu mẫu (lấy từ dev, không lấy test) và chụp màn hình vào
  `docs/screenshots/` (trang chính, câu trả lời có trích dẫn, câu bị từ chối, khung giải thích, một câu hỏi hiệu lực theo thời gian).
- Ghi kiến trúc + luồng xử lý (sơ đồ dạng Mermaid) vào `docs/system.md` để dùng cho mục 3.2.1.

## Báo cáo
Báo ngắn sau phần 1–3 và 9, và tại ĐIỂM DỪNG 1. Khi xong 4–8: bảng tổng kết + đường dẫn các file số liệu. Không đoán số;
không báo chỉ số test trước khi phần 5 chốt cấu hình.
