# Ảnh demo tài liệu 12

Ba ảnh dùng giao diện ứng dụng và câu trả lời, top-5 đã lưu từ chỉ mục v2 thật:

- `task12-multihop.jpg`: câu test `r0337`, EM = 1.
- `task12-amended.jpg`: câu test `r0030`, EM = 1.
- `task12-refusal.jpg`: câu test `b0032`, từ chối đúng theo nhãn.

Ảnh được chụp bằng chế độ phát lại trong `scripts/demo_task12_cached.py`; lúc chụp không gọi
LLM hoặc embedding. Dòng dự toán hiện trên giao diện là ước tính cho truy vấn thông thường,
không phải chi phí thực của lượt phát lại. Các tầng trung gian không được lưu trong dữ liệu
phát lại, nên khung giải thích được để đóng và không coi là bằng chứng về các tầng đó.

## Ảnh Afterglow của tài liệu 13

`afterglow-multihop.png`, `afterglow-amended.png`, `afterglow-refusal.png` và
`afterglow-multihop-seeds.png` phát lại cùng ba câu và thứ hạng đã lưu từ tài liệu 12;
không gọi LLM hoặc embedding. Dòng dự toán vẫn là ước tính mặc định của giao diện,
không phải chi phí phát lại. Tài liệu 14 đã bổ sung trace hạt giống và các tầng trung gian từ cache.

~~Ảnh tài liệu 13 có devicePixelRatio 1, không đạt mật độ 2.~~ Tài liệu 14 đã chụp lại bằng
Playwright Python headless: viewport 1440 × 900, `window.devicePixelRatio = 2`, PNG toàn trang.
Hai ảnh bổ sung `afterglow-multihop-graph.png` và `afterglow-amended-graph.png` hiển thị
đồ thị con từ chỉ mục v2 thật; trace được đối chiếu với top-5 đã lưu. Không phát sinh lượt gọi mới.
