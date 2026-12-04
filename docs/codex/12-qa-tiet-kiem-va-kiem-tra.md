# 12 – QA tiết kiệm (trần 3 USD) và kiểm tra lại kết quả truy xuất

Giữ nguyên mọi ràng buộc của tài liệu 10 và 11 (không đọc/in/commit `.env`; không sửa `third_party/`; parser đóng băng; không ghi đè `data/reference_graph.jsonl`; commit bằng đường dẫn cụ thể; UI không emoji, chỉ icon Lucide; số liệu ghi vào `docs/so-lieu/SO_LIEU.md` kèm nguồn + commit, số cũ gạch bỏ). KHÔNG đổi cấu hình đã khóa trên dev, KHÔNG chạy lại truy xuất test để "chọn lại" phương pháp.

## Phần A – Kiểm tra (không gọi LLM mới, chỉ dùng cache/kết quả có sẵn)

A1. **HippoRAG 1 = 0,17 Recall@5 là bất thường** (thấp hơn BM25 4 lần, multihop 0,04). Kiểm tra trên 20 câu test: (1) NER câu hỏi có trả thực thể không, bao nhiêu câu trả rỗng → `[]`; (2) seed có map đúng nút cụm từ không; (3) `phrase_keys` sau `induced_subgraph` có khớp thứ tự với `phrase_embeddings` không; (4) `ent_node_to_chunk_ids` có dùng đúng key đoạn không; (5) danh sách trả về có đủ dài để tính nDCG@10 không (đang `top_k(..., k)` — nếu runner gọi với k nhỏ thì MRR/nDCG bị cắt). Nếu là bug thì sửa, chạy lại riêng hipporag1 trên test (chỉ dùng cache NER nếu có; nếu cần gọi LLM mới thì dự toán, phần này tính vào trần 3 USD), ghi số mới và gạch số cũ. Nếu không phải bug, ghi rõ nguyên nhân (vd. tỉ lệ NER rỗng) để đưa vào đề án.

A2. **Vì sao hybrid+validity thấp hơn hybrid** (Recall@5 0,636 vs 0,714; single 0,870 vs 0,957). Với 186 câu test có gold, đếm: bao nhiêu câu có ≥1 gold PID mang trạng thái khác `valid` tại phạm vi thời gian của câu hỏi; phân theo trạng thái (amended / repealed / doc_expired / not_yet) và theo qtype; liệt kê 10 ví dụ (câu hỏi, gold PID, trạng thái, lý do trạng thái: quan hệ nào, văn bản nguồn nào, ngày hiệu lực). Xác định đây là (a) câu hỏi thực sự hỏi về nội dung cũ mà không có dấu hiệu thời gian, (b) trạng thái tính sai (quan hệ sai, ngày sai, văn bản kèm theo bị kéo hết hiệu lực oan), hay (c) nhãn gold nên trỏ sang khoản sửa đổi. Chỉ báo cáo, không sửa dữ liệu hay logic.

A3. **Bootstrap cho ablation**: ViHippo đầy đủ so với từng biến thể vihippo-nofuse, no-rules, uniform-weights, no-validity, no-structchunk (Recall@5, nDCG@10, MRR; 10.000 mẫu, seed 20261203). Thêm cột riêng cho nhóm amended+as_of+historical và nhóm multihop.

A4. Ghi rõ trong SO_LIEU: hybrid+validity, vihippo-nofuse đều không được dùng để chọn lại cấu hình; vihippo-nofuse chỉ là ablation "bỏ hợp nhất RRF".

A5. Các mục còn tồn của tài liệu 11 (eval_rules trên đồ thị 415 quan hệ + lý do sửa đổi 0 khớp; thống kê chỉ mục v2; cấu hình máy; độ trễ trung vị/p90; bảng lưới dev 12 cấu hình).

## Phần B – QA trên test, trần cứng 3 USD (đã được học viên duyệt)

Phạm vi: CHỈ tập test (212 câu, gồm 26 unanswerable), CHỈ 2 phương pháp `hybrid` và `vihippo` (cấu hình đã khóa), top-5 đoạn, cùng prompt trả lời. KHÔNG chạy dev. KHÔNG chạy chấm độ trung thực bằng LLM (bỏ judge để tiết kiệm). Các độ đo không cần LLM vẫn tính: EM, F1, tỉ lệ từ chối đúng (trên 26 unanswerable), tỉ lệ từ chối sai, độ chính xác trích dẫn (đoạn trích dẫn ∈ gold), tỉ lệ JSON hợp lệ.

B1. Pilot: 20 câu test đầu (theo thứ tự cố định) × `vihippo`. Đo token vào/ra thật (kể cả reasoning token), cache hit, USD theo 1/6 USD mỗi triệu token. Ngoại suy cho 2 × 212 lượt trừ cache. Nếu ngoại suy + chi phí phần A > 3 USD → DỪNG, báo cáo, không chạy tiếp.
B2. Nếu ≤ 3 USD: chạy đủ. Cộng dồn chi phí thực sau mỗi 50 lượt; nếu tổng thực tế chạm 3 USD thì dừng ngay, ghi số câu đã chạy (kết quả dở dang không báo như kết quả đầy đủ).
B3. Báo cáo: bảng EM, F1, từ chối đúng, từ chối sai, chính xác trích dẫn cho 2 phương pháp; chênh lệch ViHippo − hybrid kèm KTC 95% bootstrap ghép cặp (EM, F1 trên câu có đáp án); tách theo qtype. Ghi rõ "không đo độ trung thực bằng LLM do giới hạn ngân sách".
B4. Ảnh demo: chụp 3–5 ảnh giao diện bằng chỉ mục thật, CHỈ dùng câu hỏi test đã có trong cache (không phát sinh lượt gọi mới), chọn: 1 câu đa bước đúng, 1 câu amended, 1 câu từ chối đúng. Lưu vào `docs/screenshots/`.

Báo cáo lại theo thứ tự A1 → B4, mỗi mục một dòng trạng thái + nơi ghi số, kèm tổng USD đã dùng trong tài liệu này.
