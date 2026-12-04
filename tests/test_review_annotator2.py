import csv

import pytest

from scripts.qgen.report_reviewed import completed_sample, repeat_statistics, review_report


def write_sample(path, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=['id', 'question', 'valid', 'note'])
        writer.writeheader()
        writer.writerows(rows)


def test_completed_sample_requires_all_labels_and_matching_ids(tmp_path):
    path = tmp_path / 'sample.csv'
    rows = [{'id': str(i), 'question': f'Câu {i}', 'valid': 'Đ', 'note': ''} for i in range(27)]
    rows[4]['valid'] = ''
    write_sample(path, rows)
    with pytest.raises(ValueError, match='điền đủ'):
        completed_sample(path, {str(i) for i in range(27)}, require_error_notes=True)
    rows[4]['valid'] = 'S'
    write_sample(path, rows)
    with pytest.raises(ValueError, match='ghi lý do'):
        completed_sample(path, {str(i) for i in range(27)}, require_error_notes=True)
    rows[4]['note'] = 'thiếu căn cứ'
    write_sample(path, rows)
    assert completed_sample(path, {str(i) for i in range(27)}, require_error_notes=True) == rows
    rows[5]['id'] = rows[4]['id']
    write_sample(path, rows)
    with pytest.raises(ValueError, match='không trùng'):
        completed_sample(path, {str(i) for i in range(27)})


def test_repeat_agreement_compares_original_labels_and_reports_undefined_kappa():
    graph = [{'id': 'g1', 'student_valid': 'Đ'}, {'id': 'g2', 'student_valid': 'S'}]
    manual = [{'id': 'm1', 'student_ok (Đ/S)': 'Đ'}, {'id': 'm2', 'student_ok (Đ/S)': 'S'}]
    repeat = [{'id': 'g1', 'valid': 'Đ'}, {'id': 'g2', 'valid': 'Đ'},
              {'id': 'm1', 'valid': 'S'}, {'id': 'm2', 'valid': 'S'}]
    matrix, agreement, kappa = repeat_statistics(repeat, graph, manual)
    assert agreement == .5 and kappa == 0 and all(matrix[pair] == 1 for pair in matrix)
    _, agreement, kappa = repeat_statistics([{'id': 'g1', 'valid': 'Đ'}], graph, manual)
    assert agreement == 1 and kappa is None


def test_independent_report_uses_27_and_five_percent_threshold():
    annotator = [{'id': str(i), 'question': 'Câu hỏi', 'valid': 'Đ', 'note': ''} for i in range(27)]
    annotator[0].update(valid='S', note='thiếu | căn cứ')
    repeat = [{'id': 'g1', 'valid': 'Đ'}]
    graph = [{'id': 'g1', 'student_valid': 'Đ'}]
    report = '\n'.join(review_report(annotator, repeat, graph, []))
    assert '1/27' in report and '3.70%' in report and 'không vượt' in report
    assert 'thiếu \\| căn cứ' in report and 'κ suy biến' in report
    annotator[1].update(valid='S', note='sai đáp án')
    report = '\n'.join(review_report(annotator, repeat, graph, []))
    assert '2/27' in report and '7.41%' in report and 'vượt ngưỡng' in report
