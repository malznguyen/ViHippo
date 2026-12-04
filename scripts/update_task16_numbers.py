"""Annotate changed published table cells with their previous values."""
import subprocess
from pathlib import Path


def old_file(path):
    return subprocess.check_output(['git', 'show', f'b26781c:{path}']).decode('utf-8')


def update_tables(section, path):
    before = [x for x in old_file(path).splitlines() if x.startswith('| ')]
    after = [x for x in Path(path).read_text(encoding='utf-8').splitlines() if x.startswith('| ')]
    if len(before) != len(after):
        raise ValueError(f'table structure changed: {path}')
    changed = 0
    for old, new in zip(before, after, strict=True):
        if old == new:
            continue
        left, right = old.split('|'), new.split('|')
        if len(left) != len(right) or old not in section:
            raise ValueError(f'cannot locate original row: {old}')
        merged = '|'.join(a if a == b else f' ~~{a.strip()}~~ → {b.strip()} '
                          for a, b in zip(left, right, strict=True))
        section = section.replace(old, merged, 1)
        changed += 1
    return section, changed


def main():
    path = Path('docs/so-lieu/SO_LIEU.md')
    text = path.read_text(encoding='utf-8')
    for begin, end, source in [
        ('## 3.4.1 / 3.5.', '## 3.4.2.', 'data/eval/test_retrieval_summary.md'),
        ('### A3. Bootstrap ablation', '### A4.', 'data/eval/task12_offline.md'),
        ('# QA test tài liệu 12', 'Ảnh demo:', 'data/eval/task12_qa/report.md'),
    ]:
        start = text.index(begin)
        stop = text.index(end, start)
        section, changed = update_tables(text[start:stop], source)
        text = text[:start] + section + text[stop:]
        print(source, 'changed rows:', changed)
    old = ('Hai mẫu 27 câu không trùng, seed 20261203: học viên gán lại sớm nhất 17/12/2026 và người hướng dẫn kiểm. '
           'Nguồn: `data/viadmin_mhqa.jsonl`, `data/qgen/disagreements.md`, `data/qgen/repeat_student_20261217.csv`, `data/qgen/review_supervisor.csv`.')
    stats = Path('outputs/reviewed_stats.md').read_text(encoding='utf-8')
    review = stats.split('Hai mẫu 27 câu không trùng', 1)[1]
    review = 'Hai mẫu 27 câu không trùng' + review
    if old not in text:
        raise ValueError('original review paragraph missing')
    text = text.replace(old, review.strip(), 1)
    text = text.replace('tổng đáp án 8.4 từ', 'tổng đáp án ~~8.4~~ → 9.1 từ', 1)
    marker = 'Bảng dưới tách all, nguồn, qtype, số bước'
    text = text.replace(marker, ('Tài liệu 16: đã chấm lại từ top-20 lưu sẵn với gold b0043 bổ sung; '
                                 'MRR giới hạn ở độ sâu 20. Số cũ gạch, số mới sau mũi tên; '
                                 'thay đổi ở chữ số thập phân thứ ba được thể hiện đầy đủ. '
                                 'Gold r0126 thuộc dev được sửa sau khi khóa, không chạy lại lưới hoặc chọn lại cấu hình; '
                                 'khóa và hash đối chiếu với bộ trước sửa tại commit `b26781c`. '
                                 'Không có lượt LLM/embedding mới, chi phí tài liệu 16 là 0 USD.\n\n' + marker), 1)
    path.write_text(text, encoding='utf-8')


if __name__ == '__main__':
    main()
