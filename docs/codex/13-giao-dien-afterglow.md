# 13 – Làm lại giao diện ViHippo theo design system Afterglow + chụp lại ảnh cho đề án

Giữ nguyên mọi ràng buộc của tài liệu 10–12 (không đọc/in/commit `.env`; không sửa `third_party/`; commit bằng đường dẫn cụ thể; số liệu không đổi). KHÔNG copy mã hay asset từ bất kỳ dự án nào khác ngoài repo này; chỉ dùng design system nằm trong `docs/design/afterglow/`.

**Nhắc bắt buộc: không emoji ở bất kỳ đâu trong UI (tên, badge, trạng thái rỗng, nút). Chỉ dùng icon Lucide, outline, stroke 1.5.**

## 0. Đọc trước

`docs/design/afterglow/SKILL.md` (quy tắc + checklist), `references/brand-book.md`, `references/components.md`, và các ví dụ `references/examples/{AppHeader,PageHeader,Button,Badge,SearchInput,SegmentedTabs,DataTable}.html`. Bắt đầu từ `assets/starter.html`; liên kết `tokens.css` + `bundle.css` + `bundle.js` nguyên bản, không chép lại style bằng tay, không thêm màu xám mới, không gõ hex khi đã có token.

## 1. Phạm vi sửa

Chỉ sửa `vihippo/web/static/` (index.html, nap-van-ban.html, app.css, app.js; bỏ `tokens.css` cũ nếu trùng vai trò) và thêm asset Afterglow vào `vihippo/web/static/afterglow/`. **Không đổi API** (`/api/status`, `/api/estimate`, `/api/ask`) và hành vi server. Lucide ghim bản 0.460.0, **vendor vào static** (app chạy cục bộ, không phụ thuộc CDN).

## 2. Bố cục trang tra cứu (desktop ≥ 1280px)

- `ag-frame` > `ag-header` (brand slot: icon Lucide `landmark` + "ViHippo"; bên phải: badge trạng thái chỉ mục có chữ, ví dụ "Chỉ mục v2 sẵn sàng") + `ag-groove`. Không cần rail.
- `ag-page-head`: icon tile `search`, tiêu đề "Tra cứu văn bản hành chính", mô tả một dòng.
- Hai cột: trái (~60%) = ô câu hỏi + kết quả; phải (~40%) = panel "Giải thích truy xuất" luôn mở trên desktop.
- Ô câu hỏi: textarea theo phong cách `ag-field`/`ag-input`; dưới là dòng dự toán dạng số sáng + đơn vị mờ (`ag-num` + `ag-unit`): "2 lượt LLM · 20.078 token vào · 0,069 USD". **Đúng một nút primary** trong view: "Tra cứu" (icon `arrow-right`); trạng thái chờ dùng `data-busy` + `ag-spinner`.
- Kết quả: panel `ag-panel` gồm câu trả lời (chữ lớn), giải thích ngắn, rồi danh sách trích dẫn dạng `ag-table` (cột: số thứ tự, văn bản – điều – khoản, trạng thái hiệu lực). Bấm một dòng thì mở nguyên văn đoạn bên dưới (collapse bằng `grid-template-rows 0fr → 1fr`).
- Badge hiệu lực luôn có chữ: "Còn hiệu lực", "Đã sửa đổi", "Bị bãi bỏ/thay thế", "Văn bản hết hiệu lực", "Chưa có hiệu lực". Dùng các biến thể badge sẵn có; màu không bao giờ đứng một mình.
- Từ chối: cùng panel, icon `shield-alert` (không dùng màu đỏ chói), câu "Không đủ căn cứ trong kho văn bản" + lý do.
- Panel giải thích: `ag-tabs` 4 tab "Nhận diện" (tham chiếu văn bản, mốc thời gian, loại mốc), "Hạt giống" (bảng nút + trọng số), "PageRank / Vector" (hai bảng top-5 cạnh nhau hoặc chồng nhau), "Sau hợp nhất" (top-5 cuối kèm trạng thái). Số dùng `ag-num`.
- Mobile: một cột, gutter 16px, bảng cuộn ngang có `min-width`, không cuộn ngang cả trang.
- Copy tiếng Việt viết hoa chữ đầu câu (sentence case); không áp quy tắc Title Case của tiếng Anh.

## 3. Trang nạp văn bản

Cùng khung header/page-head; giữ nội dung hướng dẫn hiện có, trình bày bằng panel + table. Không thêm chức năng mới.

## 4. Kiểm tra

- Checklist cuối `docs/design/afterglow/SKILL.md` (một primary, không emoji, không viền xám làm phân cách, icon-only có `aria-label`, focus ring giữ nguyên, `prefers-reduced-motion`).
- `grep` toàn bộ `vihippo/web/static` để chắc không có ký tự emoji (dải Unicode emoji/pictograph).
- Kiểm thử offline hiện có vẫn đạt; Ruff sạch.

## 5. Chụp lại ảnh cho đề án (không phát sinh lượt gọi mới)

Dùng đúng cơ chế phát lại cache của tài liệu 12 (B4), cùng 3 câu: đa bước, amended (QĐ 70/QĐ-ĐHH bãi bỏ…), từ chối đúng. Viewport **1440 × 900**, deviceScaleFactor 2, chụp **toàn trang**, panel giải thích **đang mở ở tab "Sau hợp nhất"**. Thêm một ảnh thứ tư cho câu đa bước ở tab "Hạt giống". Lưu vào `docs/screenshots/afterglow-{multihop,amended,refusal,multihop-seeds}.png`, giữ ảnh cũ. Ghi rõ trong `docs/screenshots/README.md`: phát lại kết quả đã lưu, không gọi LLM/embedding; dòng dự toán là ước tính mặc định của giao diện.

## 6. Commit

Commit theo đường dẫn: `vihippo/web/static/**`, `docs/design/afterglow/**`, `docs/screenshots/**`, và **cả `docs/de-an/**` + `docs/codex/11..13-*.md`** (đang có trong thư mục nhưng chưa commit).

Báo cáo: danh sách file đổi, kết quả checklist, đường dẫn 4 ảnh, tổng USD dùng (kỳ vọng 0).
