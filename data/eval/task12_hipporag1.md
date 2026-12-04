# A1. Kiểm tra HippoRAG 1 offline

23869 phrase keys, 23869 embeddings; thứ tự được lấy trực tiếp bằng get_embeddings(phrase_graph.vs["name"]).
6756 chunk key trong ent_node_to_chunk_ids, 0 không thuộc passage_node_keys.

| Câu | NER | Seed gần nhất (cosine) |
|---|---|---|
| m030 | 3 | Thông báo xử lý học vụ học kỳ 2 năm học 2025-2026 → xử lý học vụ học kỳ 1 năm học 2025 2026 (0.797; 1 đoạn), Trường Đại học Văn Hiến → trường đại học văn hiến (1.000; 241 đoạn), Quy chế đào tạo của Trường Đại học Văn Hiến → quy chế quy định của trường đại học văn hiến (0.911; 1 đoạn) |
| b0040 | 3 | Điều 10 → điều 10 (1.000; 186 đoạn), Quy chế đào tạo tín chỉ → quy chế đào tạo tín chỉ hiện hành (0.890; 3 đoạn), Trường Đại học Văn Hiến → trường đại học văn hiến (1.000; 241 đoạn) |
| r0204 | 2 | Đại học Huế → đại học huế (1.000; 1781 đoạn), Quy chế tổ chức và hoạt động của Đại học Huế → quy chế tổ chức và hoạt động của đại học huế (1.000; 223 đoạn) |
| m015 | 1 | Đại học Huế → đại học huế (1.000; 1781 đoạn) |
| r0114 | 2 | Đại học Huế → đại học huế (1.000; 1781 đoạn), kỳ thi đánh giá năng lực ngoại ngữ đầu vào cao học → kỳ thi đánh giá năng lực ngoại ngữ đầu vào làm điều kiện dự tuyển cao học (0.924; 3 đoạn) |
| m011 | 1 | Đại học Huế → đại học huế (1.000; 1781 đoạn) |
| m007 | 2 | Đại học Huế → đại học huế (1.000; 1781 đoạn), 2025 → 2025 (1.000; 12 đoạn) |
| m016 | 1 | Đại học Huế → đại học huế (1.000; 1781 đoạn) |
| r0225 | 2 | ĐHQGHN → đhqghn (1.000; 218 đoạn), Quy định quản lý hoạt động KH&CN ở ĐHQGHN → quy định về quản lý nhiệm vụ kh cn cấp đhqghn (0.864; 1 đoạn) |
| r0270 | 2 | 1291/TB-ĐHVH → tb 1291 tb đhvh (0.848; 3 đoạn), 202/2021/VHU/TB → tb 202 2021 vhu tb (0.903; 3 đoạn) |
| m037 | 3 | Trường Đại học Văn Hiến → trường đại học văn hiến (1.000; 241 đoạn), học kỳ 1 năm học 2025-2026 → học kỳ 1 năm học 2025 2026 (0.999; 11 đoạn), học kỳ 1 năm học 2026-2027 → học kỳ 1 năm học 2026 2027 (0.999; 6 đoạn) |
| r0315 | 3 | TB 91/MYH26/VHU/TB → tb 91 myh26 vhu tb (1.000; 4 đoạn), TB 123/MYH23/VHU/TB → tb 123 myh23 vhu tb (1.000; 4 đoạn), Trường Đại học Văn Hiến → trường đại học văn hiến (1.000; 241 đoạn) |
| r0035 | 4 | Phó Giám đốc → phó giám đốc (1.000; 2 đoạn), chứng chỉ Giáo dục quốc phòng và an ninh → chứng chỉ giáo dục quốc phòng và an ninh (1.000; 3 đoạn), QĐ 2017/QĐ-ĐHH → qđ 2017 qđ đhh (1.000; 17 đoạn), Đại học Huế → đại học huế (1.000; 1781 đoạn) |
| m043 | 3 | Quy chế tuyển sinh đại học hệ chính quy → quy chế tuyển sinh đại học hệ chính quy (1.000; 6 đoạn), Đại học Huế → đại học huế (1.000; 1781 đoạn), tháng 4/2026 → tháng 4 2025 (0.903; 1 đoạn) |
| m034 | 2 | Quyết định số 3416/QĐ-ĐHQGHN → quyết định số 3416 qđ đhqghn (1.000; 1 đoạn), ĐHQGHN → đhqghn (1.000; 218 đoạn) |
| r0009 | 3 | QĐ 1115/QĐ-ĐHH → qđ 1115 qđ đhh (1.000; 5 đoạn), tiêu chuẩn giảng viên đào tạo tiến sĩ → tiêu chuẩn giảng viên giảng dạy chương trình đào tạo trình độ tiến sĩ (0.937; 2 đoạn), Đại học Huế → đại học huế (1.000; 1781 đoạn) |
| r0314 | 2 | Trường Đại học Nha Trang → trường đại học nha trang (1.000; 762 đoạn), 2016 → 2016 (1.000; 7 đoạn) |
| r0293 | 1 | Trường Đại học Sư phạm Hà Nội 2 → trường đại học sư phạm hà nội 2 (1.000; 164 đoạn) |
| r0047 | 2 | Trường Đại học Nha Trang → trường đại học nha trang (1.000; 762 đoạn), 2016 → 2016 (1.000; 7 đoạn) |
| b0032 | 2 | Quy định về biên soạn, thẩm định, xuất bản và sử dụng giáo trình giáo dục đại học → quy định việc biên soạn thẩm định xuất bản và sử dụng giáo trình giáo dục đại học (0.975; 1 đoạn), Đại học Huế → đại học huế (1.000; 1781 đoạn) |

NER rỗng: 0/20; không xác định do cache/lỗi: 0/20.
Runner lưu depth=20; 211/212 câu test có 20 kết quả, một câu có danh sách rỗng. MRR bị giới hạn bởi danh sách đã lưu độ sâu 20.
