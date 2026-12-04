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
không phải chi phí phát lại. Chế độ phát lại không lưu các hạt giống hay tầng trung gian,
vì vậy ảnh tab Hạt giống thể hiện trạng thái không có dữ liệu.

Ảnh toàn trang được chụp tại viewport 1440 × 900; trình duyệt chụp báo devicePixelRatio 1,
không đạt yêu cầu mật độ 2. File PNG được chuyển từ ảnh JPEG do trình duyệt cung cấp.
