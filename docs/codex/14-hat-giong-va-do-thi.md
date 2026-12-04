# 14 – Hạt giống, tab Đồ thị và ảnh độ nét x2 (0 USD)

Giữ nguyên mọi ràng buộc của tài liệu 10–13. Nhắc bắt buộc: **không emoji trong UI, chỉ icon Lucide**. Không đổi số liệu, không đổi cấu hình đã khóa.

## 1. Trace bằng cache, có chốt chặn

Với đúng 3 câu đã chụp (r0337 đa bước, r0030 amended, b0032 từ chối), chạy `retrieve_pipeline(engine, question, "vihippo")` trên chỉ mục v2 ở **chế độ chỉ đọc cache**: bọc lời gọi LLM lọc bộ ba và lời gọi embedding câu hỏi sao cho nếu cache miss thì **raise và dừng**, không gửi request. Lưu `trace` (doc_refs, time_scope, seeds top 10, ppr/vector/rrf/final top 5) vào `outputs/demo_traces/<id>.json` và cho chế độ phát lại đọc file này. Kiểm tra thứ hạng final trùng với thứ hạng đã lưu ở tài liệu 12; nếu lệch, báo cáo và không dùng.

## 2. Endpoint đồ thị con, chỉ đọc

Thêm `GET /api/subgraph?id=<id>` (chế độ phát lại) hoặc `POST /api/subgraph` nhận danh sách chỉ số nút: dùng `engine.subgraph(node_idx, highlight, extra_neighbors=...)` có sẵn, không gọi LLM/embedding. Nút: hạt giống + 5 đoạn cuối + nút văn bản chứa chúng + láng giềng một bước giới hạn ≤ 40 nút (ưu tiên cạnh quan hệ văn bản). API cũ không đổi.

## 3. Tab Đồ thị

Vẽ bằng SVG thuần + bố cục lực đơn giản (hoặc vendor một thư viện nhỏ vào `static/`, không CDN). Màu theo loại nút dùng token Afterglow: cụm từ, đoạn, văn bản. Cạnh quan hệ văn bản có nhãn chữ (sửa đổi, thay thế, căn cứ…) và độ dày theo trọng số; hạt giống có vòng nổi, 5 đoạn cuối đánh số 1–5 khớp bảng. Có chú thích (legend) bằng chữ. Hover nút hiện tên đầy đủ. Tôn trọng `prefers-reduced-motion` (không animate layout).

## 4. Ảnh

Chụp bằng Playwright Python headless (`device_scale_factor=2`, viewport 1440×900, full page) để đạt mật độ x2 thật; ghi lại `window.devicePixelRatio` vào README. Chụp lại 4 ảnh cũ và thêm `afterglow-multihop-graph.png` (tab Đồ thị) và `afterglow-amended-graph.png`. Giữ ảnh cũ.

## 5. Kiểm tra và commit

Test offline đạt, Ruff sạch, quét emoji `static/` sạch. Commit theo đường dẫn. Báo cáo: số cache miss (phải là 0), thứ hạng trace có khớp không, đường dẫn ảnh, devicePixelRatio, tổng USD (phải là 0).
