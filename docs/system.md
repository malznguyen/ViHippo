# Bản thử nghiệm hệ thống hỏi đáp ViHippo

ViHippo là ứng dụng web cục bộ một người dùng, không có chức năng quản trị hay phân quyền. Trang tra cứu
nhận câu hỏi tiếng Việt và hiển thị câu trả lời kèm đoạn trích. Người dùng có thể mở nội dung từng nguồn,
trạng thái hiệu lực và thông tin sửa đổi, rồi xem các tầng truy xuất. Khi thiếu căn cứ, hệ thống từ chối.

```mermaid
flowchart LR
    A[Trang tra cứu cục bộ] --> B[FastAPI]
    B --> C[Dự toán và kiểm tra chỉ mục v2]
    C --> D[ViHippoRAG: chuẩn hóa và nhận diện tham chiếu]
    D --> E[Truy xuất đồ thị và vector]
    E --> F[RRF và lọc hiệu lực theo thời gian]
    F --> G[Top 5 đoạn và trích dẫn]
    G --> H[LLM trả lời hoặc từ chối]
    H --> A
    D --> I[Hạt giống, phạm vi thời gian]
    E --> J[Top 5 PPR và vector]
    F --> K[Top 5 RRF và kết quả cuối]
    I --> A
    J --> A
    K --> A
    L[(Cache LLM và embedding)] --- D
    L --- H
```

Đoạn đầu vào lấy từ `content` của kho. Một truy vấn dùng cấu hình truy xuất mặc định, hồ sơ `v2` và
prompt trả lời nghiêm ngặt. Trình duyệt hiển thị dự toán trước khi gửi; server ghi dự toán vào
`outputs/demo_budget.jsonl` trước khi gọi, từ chối lượt ước tính trên 3 USD. Đây là dự toán, không phải
hóa đơn; retry hoặc độ dài ngữ cảnh có thể làm chi phí thực tế khác. Bộ nhớ đệm embedding chia sẻ theo
endpoint/deployment; câu trả lời được cache theo prompt và deployment.

## Chạy cục bộ

Sau khi cài các phụ thuộc HippoRAG, Azure và `pip install -e ".[dense,web]"`, chỉ chạy khi hồ sơ `v2`
đã hoàn tất và kiểm tra mã thoát thành công:

```powershell
$env:VIHIPPO_OUTPUT_DIR = "$PWD/outputs/hipporag-real"
$env:VIHIPPO_CORPUS_DIR = "$PWD/data/corpus_flat"
.\.venv\Scripts\python.exe -m uvicorn vihippo.web.app:app --host 127.0.0.1 --port 8765
```

Mở `http://127.0.0.1:8765`. Việc nạp văn bản mới thực hiện bằng các script thu thập/lập chỉ mục trong
README; ứng dụng không tự sửa kho hay lập chỉ mục. Các ảnh kiểm tra bằng backend giả trong `outputs/ui-check/`
chỉ kiểm tra giao diện. Năm câu dev và ảnh minh họa bằng chỉ mục thật phải chờ học viên duyệt nhãn và chia dev.
