# 11 – Bổ sung số liệu còn thiếu cho bản thảo đề án

Bản thảo đề án nằm ở `docs/de-an/` (nguồn markdown trong `docs/de-an/src/`, build bằng `node build.js`).
Mọi chỗ còn thiếu số được đánh dấu `[[CHỜ SỐ: ...]]` / `[[CẦN XÁC NHẬN: ...]]` / `[[CẦN ĐIỀN: ...]]`.
Việc của mày: KHÔNG sửa văn trong đề án. Chỉ chạy/đo và ghi số vào `docs/so-lieu/SO_LIEU.md` đúng mục, kèm file nguồn + commit, theo quy ước gạch bỏ số cũ.

Giữ nguyên mọi ràng buộc của tài liệu 10 (ngân sách: dự toán trước mỗi lượt gọi, dừng hỏi nếu > 3 USD; không đọc/in/commit `.env`; không sửa `third_party/`; parser đóng băng ở 40a01ae; không chạy lại `refgraph_extract.py` ghi đè `data/reference_graph.jsonl`; commit bằng đường dẫn cụ thể, không `git add -A`; UI không emoji, chỉ icon Lucide).

## Việc mới (ngoài các phần còn lại của tài liệu 10)

1. **Đánh giá tầng quy tắc trên đồ thị đã kiểm tra.** `outputs/parser_after_a.json` có ghi chú "đồ thị tham chiếu chưa được kiểm thủ công", trong khi SO_LIEU ghi là đã kiểm. Chạy lại `scripts/corpus/eval_rules.py` trên `data/reference_graph.jsonl` hiện tại (415 quan hệ, commit bf2706b). Ghi P/R/F1 + số tham chiếu/dự đoán/khớp cho tập giữ lại và tập chỉnh. Không gọi LLM.
2. **Vì sao `sua_doi` có 7 dự đoán nhưng 0 khớp ở tập giữ lại.** Liệt kê 7 dự đoán và 14 tham chiếu cạnh nhau, phân loại: lệch mức (khoản vs điều vs văn bản), lệch PID do hậu tố, sai hướng, hay quy tắc sai thật. Chỉ báo cáo, KHÔNG sửa parser (đã đóng băng). Nếu nguyên nhân là cách ghép trong `eval_rules.py` (không phải parser) thì nêu rõ và đề xuất sửa, chờ duyệt.
3. **Thống kê chỉ mục v2** khi lập chỉ mục xong: số nút đoạn/cụm từ/văn bản, số bộ ba, số cạnh theo `edge_kind`, token OpenIE vào/ra, token embedding (nếu script không đo thì ghi "không đo được", không ước lượng thay), thời gian, số lỗi OpenIE.
4. **Cấu hình máy**: CPU, RAM, hệ điều hành, phiên bản Python, phiên bản `python-igraph` của máy chạy thực nghiệm.
5. **Độ trễ truy vấn** trung vị và p90 theo từng phương pháp trên tập kiểm thử, tách thời gian gọi LLM (lọc bộ ba) khỏi phần còn lại; ghi rõ có tính cache hit hay không.
6. **Bảng lưới dev đầy đủ** 12 cấu hình (Recall@5, nDCG@10, MRR) cho Phụ lục B.
7. Khi xong phần 6 của tài liệu 10, xuất thêm cho đề án: bảng chính 7 phương pháp (cột tổng, graph, manual), bảng chênh lệch ViHippoRAG so với HippoRAG 2 / hybrid / hybrid+validity kèm KTC 95% bootstrap ghép cặp 10.000 lần, Recall@5 theo qtype và theo hops, bảng độ nhạy bỏ Văn Hiến, bảng ablation (a)–(d) kèm KTC. Tất cả ghi vào SO_LIEU dạng bảng markdown sẵn để chép.

Báo cáo lại theo thứ tự 1 → 7, mỗi mục một dòng trạng thái + nơi ghi số.
