"""Copy offline task 12 tables into the proposal numbers ledger."""
from pathlib import Path


def main():
    report = Path('data/eval/task12_offline.md').read_text(encoding='utf-8')
    ablation = report.split('## A3. Bootstrap ablation\n', 1)[1].split('\n## A2.', 1)[0]
    rules = report.split('## A5. Đánh giá đồ thị đã kiểm\n', 1)[1].split('\n### Đối chiếu', 1)[0]
    matrix = report.split('| qtype | amended', 1)[1].split('\n### ', 1)[0]
    grid = report.split('## A5. Lưới dev 12 cấu hình\n', 1)[1]
    section = f"""
## Tài liệu 12: kiểm tra bổ sung

Nguồn dữ liệu và thứ hạng đã khóa tại commit `6cacb8f`; phép đo offline ở `scripts/audit_task12.py`, `data/eval/task12_offline.md`. Phần A không phát sinh LLM/embedding.

### A1. HippoRAG 1

20 câu test đầu: NER rỗng **0/20**, cache đủ **20/20**; 23.869 key cụm từ và embedding cùng thứ tự truy xuất; 6.756 chunk key trong ánh xạ đều thuộc key đoạn. Seed và cosine ở `data/eval/task12_hipporag1.md`; một số seed rất chung, ví dụ Đại học Huế nối tới 1.781 đoạn và một số câu chỉ nhận diện thực thể này. Điều này có thể góp phần giải thích điểm thấp, chưa chứng minh nguyên nhân duy nhất. Top đã lưu: 211/212 câu có 20 PID, một câu rỗng; MRR chỉ trên danh sách depth 20. Chưa có căn cứ sửa bug hay thay số cũ.

### A2. Hiệu lực

**57/186** câu có gold khác valid: `not_yet` 53, `doc_expired` 3, `amended` 1, `repealed` 0 (đếm theo câu, các trạng thái có thể giao nhau). Theo qtype: multihop 36, as_of 2, comparison 6, aggregate 3, historical 1, single 6, amended 3. Mốc năm học hoặc năm tuyển sinh thường bị diễn giải thành mốc hiệu lực; mười ví dụ, ngày và bằng chứng ở báo cáo offline. Các trường hợp gold/trạng thái nghi vấn cần kiểm tra thủ công; chưa kết luận nhãn sai. Không sửa logic hay dữ liệu.

| qtype | amended{matrix}

### A3. Bootstrap ablation
{ablation}

### A4. Không chọn lại theo test

`hybrid+validity` và `vihippo-nofuse` không được dùng để chọn lại cấu hình. `vihippo-nofuse` chỉ là ablation bỏ hợp nhất RRF. Cấu hình chọn trên dev giữ nguyên.

### A5. Đồ thị, máy và lưới dev
{rules}

Đối chiếu 7 dự đoán/14 tham chiếu: ba dự đoán nguồn DHH-2635-0 có cùng vị trí đích với tham chiếu nhưng đích `176/QĐ-ĐHH#kem` so với `176/QĐ-ĐHH`; hai dự đoán DHH-2862-0 có cùng vị trí đích với tham chiếu nhưng đích là tên quy định kèm theo so với `1504/QĐ-ĐHH`. Hai dự đoán còn lại cùng nguồn có vị trí đích 4.4 và 4.5 không có dòng gold cùng vị trí; các nguồn khác không có dự đoán tương ứng. Chưa kiểm chứng đủ để coi mọi cặp khác định danh là cùng văn bản; cần đối chiếu và duyệt trước khi sửa cách ghép. Danh sách 21 tuple tại `data/eval/task12_offline.md`.

Máy hiện tại: Intel Core i3-12100, RAM 34.029.740.032 byte, Windows 11 Pro 10.0.26300 64-bit, Python 3.12.10, python-igraph 0.11.8; chưa có bằng chứng độc lập đây là cấu hình máy tại thời điểm chạy cũ.

{grid}

Chỉ mục v2: 6.763 nút đoạn, 28.298 nút thực thể, 502 nút văn bản, 66.064 bộ ba, 223.312 cạnh. `edge_kind`: fact 55.702, fact+synonym 399, passage 97.350, synonym 61.832, thuộc văn bản 7.244, căn cứ 461, ban hành 62, dẫn chiếu 212, sửa đổi 24, bãi bỏ 4, thay thế 22; synonym gồm 61.832 cạnh riêng và 399 cạnh fact+synonym, tổng 62.231. OpenIE 9.666.374 token vào / 4.992.031 token ra, 40.219,2 giây, 0 lỗi; token embedding không đo được. Nguồn: `data/eval/task12_index_stats.json`, `outputs/index-real-v2.log`. Bảng độ trễ test ở trên không tách được LLM khỏi phần còn lại.
"""
    path = Path('docs/so-lieu/SO_LIEU.md')
    text = path.read_text(encoding='utf-8')
    if '## Tài liệu 12: kiểm tra bổ sung' in text:
        text = text.split('## Tài liệu 12: kiểm tra bổ sung')[0].rstrip() + '\n'
    path.write_text(text + '\n' + section.strip() + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
