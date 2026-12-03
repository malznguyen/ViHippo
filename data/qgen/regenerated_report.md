# Kết quả sinh lại ViAdmin-MHQA

| Loại | Nháp | Qua tự động | Judge valid | Quota | Thiếu |
|---|---:|---:|---:|---:|---:|
| single | 110 | 99 | 96 | 74 | 0 |
| multihop_2 | 89 | 65 | 62 | 67 | 5 |
| multihop_3 | 8 | 1 | 1 | 8 | 7 |
| amended | 33 | 28 | 27 | 30 | 3 |
| historical | 6 | 2 | 1 | 6 | 5 |
| comparison | 34 | 23 | 22 | 20 | 0 |
| aggregate | 34 | 12 | 12 | 20 | 8 |
| unanswerable | 39 | 12 | 2 | 25 | 23 |

## Độ nhạy: multihop không tính Văn Hiến

| Nhóm | Nháp | Qua tự động | Judge valid |
|---|---:|---:|---:|
| Tất cả | 97 | 66 | 63 |
| Không tính Văn Hiến | 97 | 66 | 63 |

Sinh lại: {'logical_prompt_tokens': 723136, 'new_prompt_tokens': 718178, 'logical_completion_tokens': 172085, 'new_completion_tokens': 170749, 'logical_total_tokens': 895221, 'new_total_tokens': 888927, 'new_calls': 360, 'cache_hits': 2}
Judge: {'logical_prompt_tokens': 151100, 'new_prompt_tokens': 151100, 'logical_completion_tokens': 51072, 'new_completion_tokens': 51072, 'logical_total_tokens': 202172, 'new_total_tokens': 202172, 'new_calls': 242}

## Ví dụ judge đánh giá valid

### single

- Có tối thiểu bao nhiêu trong số ba nhà khoa học phải thẩm định và đồng ý về chuyên môn? — Đáp án: tối thiểu 02 trong 03 nhà khoa học, tối thiểu 2 trong 3 nhà khoa học
- Thời hạn thực hiện hậu kiểm, cập nhật hồ sơ sinh viên là ngày nào? — Đáp án: ngày 29/9/2026
- Các thành viên tham gia Tổ xử lý bài thi không được sử dụng loại bút nào vào phòng chấm thi? — Đáp án: bút bi xanh

### multihop_2

- Theo quy định áp dụng cho khóa tuyển sinh năm 2016 trở về trước, giảng viên giảng dạy chương trình đào tạo tiến sĩ phải có bằng cấp hoặc chức danh gì? — Đáp án: Có bằng tiến sĩ hoặc chức danh giáo sư, phó giáo sư
- Đối với khóa tuyển sinh năm 2016 trở về trước, chương trình đào tạo được cập nhật định kỳ bao lâu một lần? — Đáp án: 2 năm 1 lần
- Đối với khóa tuyển sinh năm 2016 trở về trước, quy định được áp dụng điều chỉnh trình độ đào tạo nào? — Đáp án: đào tạo trình độ tiến sĩ

### multihop_3

- Quyết định nào ban hành quy định được QĐ 2017 sửa đổi, đồng thời thay thế QĐ 12/QĐ-ĐHH? — Đáp án: 1504/QĐ-ĐHH

### amended

- Sau khi kết thúc thời gian đăng ký nguyện vọng, Ban Thư ký hội đồng tuyển sinh tải dữ liệu gì về kết quả học tập? — Đáp án: kết quả học tập cấp trung học phổ thông
- Quyết định hiện hành này thay thế quyết định nào? — Đáp án: Quyết định số 109/QĐ-ĐHH
- Ai xây dựng kế hoạch tuyển sinh chi tiết? — Đáp án: Thủ trưởng các đơn vị đào tạo

### historical

- Trước ngày 02/08/2022, chỉ số H-index tối thiểu đối với giảng viên chưa có chức danh giáo sư, phó giáo sư là bao nhiêu? — Đáp án: 10 trở lên

### comparison

- Khoảng thời gian thực hiện công việc trong Mục 2 của Thông báo 91/MYH26/VHU/TB và Mục 3 của Thông báo 202/2021/VHU/TB lần lượt là khi nào? — Đáp án: Từ ngày 07/04/2026 đến hết ngày 16/04/2026, Từ ngày 16/09 đến ngày 23/09/2021
- Trong hai thông báo, thời hạn nêu ở Mục 1 và Mục 2 kết thúc vào ngày nào tương ứng? — Đáp án: 22/04/2025, 22/02/2019
- Thời điểm kết thúc thời gian tiếp nhận hồ sơ đợt 3 năm 2022 khác thời điểm kết thúc đăng ký xét tốt nghiệp đợt 2 năm 2021 thế nào? — Đáp án: 16h00 ngày 23/9/2022, 16h00 ngày 09/7/2021

### aggregate

- Theo điểm a, b khoản 2 và khoản 3 Điều 29, các nội dung công việc nào được nêu? — Đáp án: Xây dựng quy định, kế hoạch, Tổ chức tập huấn, hướng dẫn công tác bảo vệ bí mật nhà nước và an ninh mạng, Triển khai, đôn đốc thực hiện bảo vệ bí mật nhà nước và an ninh mạng của đơn vị, Xây dựng quy định (hoặc nội quy), kế hoạch thực hiện công tác bảo vệ bí mật nhà nước và an ninh mạng
- Những chủ thể nào có trách nhiệm hỗ trợ thương mại hóa tài sản trí tuệ? — Đáp án: Đơn vị thành viên, trực thuộc, Cơ quan nhận được đề xuất
- Theo quy định, thí sinh phải thực hiện những trách nhiệm nào khi tham dự kỳ thi? — Đáp án: Có mặt tại địa điểm thi đúng ngày, giờ quy định, Ngồi đúng chỗ theo số báo danh quy định trong phòng thi

### unanswerable

- Nghiên cứu sinh phải đáp ứng những yêu cầu nào trước khi luận án được đăng? — Đáp án: các yêu cầu tại khoản 1 Điều 20
- Cửa khu vực chấm thi được khóa bằng bao nhiêu khóa khác nhau? — Đáp án: 2 khóa khác nhau
