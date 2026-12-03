# Rà soát đồ thị tham chiếu (lượt AI, 03/12/2026)

Lượt này do AI (Claude) rà, **không phải kiểm tra thủ công**. Cột `verified` để trống cho học viên kiểm và điền (`true` / `false`). Chỉ lượt của học viên mới được ghi là kiểm thủ công trong đề án.

Đồ thị: `data/reference_graph.jsonl` tại commit d958fcb (441 quan hệ).

## Kết quả

| Nhận định AI | Số quan hệ |
|---|---:|
| `dung` | 376 |
| `trung_xoa` | 32 |
| `dung_can_sua` | 20 |
| `sai_loai` | 10 |
| `can_may_xem` | 2 |
| `sai` | 1 |
| đề xuất thêm (`reference_graph_ai_additions.jsonl`) | 7 |

Cách rà: (1) script kiểm câu trích có trong văn bản nguồn, số ký hiệu đích, từ khoá đúng loại quan hệ, ngày, trùng lặp, nối sai/thiếu `dst_doc_key`; (2) đọc ngữ cảnh mọi cạnh `dan_chieu`, `thay_the`, `sua_doi`, `bai_bo` và mọi cạnh bị gắn cờ; (3) quét lại toàn kho các câu 'thay thế / sửa đổi / bãi bỏ / hết hiệu lực ... số ...' để tìm quan hệ bị bỏ sót. Cạnh `can_cu` và `ban_hanh_kem_theo` không có cờ chỉ được kiểm bằng script.

## Lỗi quan trọng nhất (ảnh hưởng câu hỏi hiệu lực)

- QĐ 1504/QĐ-ĐHH (hiệu lực 01/9/2026) **thay thế** QĐ 12, 1124, 551/QĐ-ĐHH (cả ba trong kho) và 1186/QĐ-ĐHH nhưng đang ghi `dan_chieu`.
- QĐ 555/QĐ-ĐHH **thay thế** QĐ 176, 623, 1089/QĐ-ĐHH (cả ba trong kho) nhưng 2/3 cạnh ghi `dan_chieu`. Đây là chuỗi trọn trong kho: 176 → sửa bởi 623 → sửa bởi 1089 → cả ba bị 555 thay thế.
- 8 cạnh `623/1089 → 176/QĐ-ĐHH` mới sinh bị gắn `dst_external: true` dù QĐ 176 có trong kho (trùng với cạnh tới `176/QĐ-ĐHH#kem`).
- 21 cạnh thay thế/sửa đổi/bãi bỏ thiếu `effective_from` (đã điền đề xuất trong `ai_fix`).
- Bỏ sót: Quy định kèm 3416/QĐ-ĐHQGHN thay thế 124/ĐHQGHN-KHCN, 2695/HD-ĐHQGHN, khoản 3 Điều 20 quy định kèm 3839/QĐ-ĐHQGHN; QĐ 3828 thay thế 1666/HD-ĐHQGHN; Quy chế kèm QĐ 1989/QĐ-ĐHH làm hết hiệu lực NQ 36, 50, 14/NQ-HĐĐH.

## Cần học viên quyết định

- #82 `sua_doi` 771/QĐ-ĐHNT#kem → 771/QĐ-ĐHNT#kem: 771 không sửa chính nó; đây là điều chuyển tiếp dẫn chiếu QĐ 1112/QĐ-ĐHNT và 728/QĐ-ĐHNT (đã có cạnh dan_chieu riêng) -> xoá
- #188 `dan_chieu` 1889/QĐ-ĐHH → 1042/QĐ-ĐHH: QĐ 1889 'Điều chỉnh, bổ sung phân công nhiệm vụ'; nội dung không bị điều chỉnh của 899/2026 và 1042 tiếp tục thực hiện -> đề xuất sua_doi
- #208 `sua_doi` 5129/QĐ-ĐHYD → 2583/QĐ-ĐHYD: văn bản: 'có hiệu lực thi hành kể từ năm học 2025-2026', ký 29/9/2025. Chọn 2025-09-29 (ngày ký) hay 2025-09-01 (đầu năm học)?
- Đề xuất thêm 1889/QĐ-ĐHH `sua_doi` 899/QĐ-ĐHH (năm 2026): xem `reference_graph_ai_additions.jsonl`.

## Cách dùng

1. Mở `reference_graph_ai_review.jsonl`, lọc `ai_review != "dung"` (khoảng 65 dòng) và kiểm kỹ; các dòng `dung` kiểm nhanh/lấy mẫu.
2. Điền `verified: true/false` (và sửa `ai_fix` nếu không đồng ý).
3. Kiểm `reference_graph_ai_additions.jsonl` (7 dòng).
4. Sau đó cho Codex áp các sửa đã được học viên xác nhận vào `reference_graph.jsonl`.
