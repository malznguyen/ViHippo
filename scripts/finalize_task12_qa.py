"""Record completed task 12 QA usage and results in the numbers ledger."""
import json
from pathlib import Path

from scripts.report_qa_task12 import main as report


def main():
    root = Path('data/eval/task12_qa')
    rows = [json.loads(x) for x in (root / 'answers.jsonl').read_text(encoding='utf-8').splitlines()]
    usage = [json.loads(x) for x in (root / 'usage.jsonl').read_text(encoding='utf-8').splitlines()]
    if len(rows) != 424 or (root / 'inflight').exists():
        raise RuntimeError('QA incomplete or usage uncertain')
    pilot = json.loads((root / 'pilot.json').read_text(encoding='utf-8'))
    # Preserve the decision made at the first 20 answers, before any full-run calls.
    if 'resume_projection' not in pilot:
        pilot['resume_projection'] = {'remaining_unique_uncached': pilot['remaining_unique_uncached'], 'projected_total_usd': pilot['projected_total_usd']}
    initial_keys = {r['key'] for r in rows[:20] if r['answer'] is not None}
    remaining = {r['key'] for r in rows[20:]} - initial_keys
    pilot['remaining_unique_uncached'] = len(remaining)
    pilot['projected_total_usd'] = pilot['pilot_usd'] * (1 + len(remaining) / pilot['pilot_calls'])
    (root / 'pilot.json').write_text(json.dumps(pilot, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    report()
    body = (root / 'report.md').read_text(encoding='utf-8')
    inp = sum(x['prompt_tokens'] for x in usage)
    out = sum(x['completion_tokens'] for x in usage)
    reasoning = sum(x['reasoning_tokens'] or 0 for x in usage)
    total = sum(x['usd'] for x in usage)
    cache_hits = sum(x['cache_hit'] for x in rows)
    section = f"""
## Tài liệu 12: hỏi đáp test và chi phí

Pilot 20 câu ViHippo: 20 lượt mới, 0 cache hit, **0,052889 USD**; ngoại suy ban đầu **1,115958 USD** cho toàn bộ hai phương pháp sau trừ prompt trùng cache, dưới trần 3 USD. Sau lần tạm dừng do Windows giữ khóa tệp, đã đối chiếu đầy đủ usage/câu trả lời của lượt cuối trước khi tiếp tục. Chi tiết ở `data/eval/task12_qa/pilot.json`.

Toàn bộ: 424 câu-phương pháp, {len(usage)} lượt LLM mới, {cache_hits} cache hit; {inp:,} token vào, {out:,} token ra (trong đó {reasoning:,} reasoning token, đã tính trong token ra), **{total:.6f} USD** theo 1/6 USD mỗi triệu token. Phần A và chụp ảnh: 0 USD. Tổng mới của tài liệu 12 **{total:.6f} USD**. Không gọi LLM chấm độ trung thực.

Nguồn: `data/eval/task12_qa/usage.jsonl`, `answers.jsonl`, `report.md`, `scripts/qa_task12.py`; cấu hình và dữ liệu đã khóa tại `6cacb8f`, audit offline ở `ee6c256`.

{body}

Ảnh demo: `docs/screenshots/task12-multihop.jpg`, `task12-amended.jpg`, `task12-refusal.jpg`; cách phát lại cache và giới hạn được ghi ở `docs/screenshots/README.md`.
"""
    ledger = Path('docs/so-lieu/SO_LIEU.md')
    text = ledger.read_text(encoding='utf-8')
    if '## Tài liệu 12: hỏi đáp test và chi phí' in text:
        text = text.split('## Tài liệu 12: hỏi đáp test và chi phí')[0].rstrip() + '\n'
    ledger.write_text(text + '\n' + section.strip() + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
