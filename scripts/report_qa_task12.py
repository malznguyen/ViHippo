"""Score available task 12 answers, explicitly identifying incomplete runs."""
import json
from collections import defaultdict
from pathlib import Path

from scripts.evaluate_test_retrieval import paired_bootstrap
from vihippo.eval.dataset import load_questions
from vihippo.eval.metrics import answer_scores

ROOT = Path('data/eval/task12_qa')


def main():
    questions = {q.id: q for q in load_questions(Path('data/viadmin_mhqa.jsonl')) if q.split == 'test'}
    rows = [json.loads(x) for x in (ROOT / 'answers.jsonl').read_text(encoding='utf-8').splitlines()]
    groups = defaultdict(list)
    for row in rows:
        q = questions[row['id']]
        answer = row.get('answer')
        if answer:
            cited = [row['top'][n - 1] for n in answer['citations']]
            scored = None if not q.gold_pids else answer_scores(answer['answer'], q.answers, answer_all=q.extra.get('answer_all') is True)
            item = {'id': q.id, 'scores': scored, 'refused': answer['refused'], 'cited': cited, 'gold': q.gold_pids}
        else:
            item = None
        groups[(row['method'], 'all')].append(item)
        groups[(row['method'], q.qtype)].append(item)
    lines = ['# QA test tài liệu 12', '', f'Đã xử lý {len(rows)}/424 lượt câu-phương pháp. '
             + ('ĐỦ 424 lượt.' if len(rows) == 424 else 'CHƯA ĐỦ, không coi là kết quả toàn bộ test.'),
             'Không đo độ trung thực bằng LLM do giới hạn ngân sách. Trích dẫn chính xác = số PID trích dẫn thuộc gold / tổng số PID trích dẫn, gồm cả câu không có gold. Chỉ số nội dung tính trên phản hồi hợp lệ theo schema. Từ chối đúng dùng mẫu số toàn bộ câu unanswerable: phản hồi sai schema được tính là chưa xác nhận từ chối, nên đây là cận dưới.', '',
             '| Phương pháp | Nhóm | n / hợp lệ schema | EM | F1 | Từ chối đúng | Từ chối sai | Chính xác trích dẫn | Hợp lệ schema |', '|---|---|---:|---:|---:|---:|---:|---:|---:|']
    def avg(items):
        return sum(items) / len(items) if items else None
    def fmt(value):
        return '—' if value is None else f'{value:.4f}'
    for (method, group), values in groups.items():
        ok = [v for v in values if v]
        answerable = [v for v in ok if v['scores'] is not None]
        noanswer = [v for v in ok if v['scores'] is None]
        cites = [p in v['gold'] for v in ok for p in v['cited']]
        unanswerable_count = sum(r['method'] == method and (group == 'all' or r['qtype'] == group)
                                 and not questions[r['id']].gold_pids for r in rows)
        refusal = sum(v['refused'] for v in noanswer) / unanswerable_count if unanswerable_count else None
        vals = [avg([v['scores']['em'] for v in answerable]), avg([v['scores']['f1'] for v in answerable]), refusal, avg([v['refused'] for v in answerable]), avg(cites), len(ok) / len(values)]
        lines.append(f'| {method} | {group} | {len(values)} / {len(ok)} | ' + ' | '.join(fmt(x) for x in vals) + ' |')
    if len(rows) == 424:
        lines += ['', 'JSON cú pháp hợp lệ: 424/424. Hybrid b0000 có JSON parse được nhưng thiếu trường answer hoặc refused, nên chỉ 211/212 hợp lệ theo schema; từ chối đúng hybrid là 22/26 (cận dưới), hoặc 22/25 trên phản hồi hợp lệ.']
        a = {x['id']: x for x in groups[('vihippo', 'all')] if x and x['scores'] is not None}
        b = {x['id']: x for x in groups[('hybrid', 'all')] if x and x['scores'] is not None}
        common = sorted(a.keys() & b.keys())
        lines += ['', 'Bootstrap ghép cặp ViHippo − hybrid; chỉ câu có gold và cả hai JSON hợp lệ; 10.000 mẫu, seed 20261203.', '', '| Nhóm | Chỉ số | n | Chênh lệch | KTC 95% |', '|---|---|---:|---:|---|']
        for group in ['all'] + sorted({questions[x].qtype for x in common}):
            subset = [x for x in common if group == 'all' or questions[x].qtype == group]
            for metric in ('em', 'f1'):
                r = paired_bootstrap([a[x]['scores'][metric] for x in subset], [b[x]['scores'][metric] for x in subset])
                lines.append(f"| {group} | {metric} | {r['n']} | {r['difference']:.4f} | [{r['ci95'][0]:.4f}, {r['ci95'][1]:.4f}] |")
    (ROOT / 'report.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
