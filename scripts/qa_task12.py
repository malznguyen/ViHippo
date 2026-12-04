"""Budgeted, resumable test-only QA experiment; never calls an LLM judge."""
import hashlib
import json
import os
from pathlib import Path

from openai import AzureOpenAI

from vihippo import config
from vihippo.corpus import load_corpus
from vihippo.eval.dataset import load_questions
from vihippo.eval.qa import answer_prompt, validate_answer
from vihippo.retrievers.dense import token_counts

RUN = Path('outputs/runs/real-reviewed')
OUT = Path('data/eval/task12_qa')
MAX_OUTPUT = 4096
LIMIT = 3.0


def read(path):
    return [json.loads(x) for x in path.read_text(encoding='utf-8').splitlines() if x.strip()] if path.exists() else []


def append(path, row):
    with path.open('a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')
        f.flush()
        os.fsync(f.fileno())


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    questions = [q for q in load_questions(Path('data/viadmin_mhqa.jsonl')) if q.split == 'test']
    if len(questions) != 212:
        raise ValueError('test set must contain 212 questions')
    ranks = {}
    for path, method in ((RUN / 'ranks.jsonl', 'hybrid'), (RUN / 'tuned-test/ranks.jsonl', 'vihippo')):
        for r in read(path):
            if r['method'] == method:
                ranks[(method, r['id'])] = r['top'][:5]
    corpus = load_corpus(Path('data/corpus_flat'), reference_date='2026-11-13')
    config.load_env()
    deployment = os.getenv('VIHIPPO_QA_DEPLOYMENT') or os.environ['AZURE_OPENAI_DEPLOYMENT']
    requests = []
    for method, subset in (('vihippo', questions[:20]), ('vihippo', questions[20:]), ('hybrid', questions)):
        for q in subset:
            top = ranks[(method, q.id)]
            passages = [{'pid': pid, 'citation': corpus.passages[pid].citation, 'content': corpus.passages[pid].content} for pid in top]
            messages = answer_prompt(q.question, passages)
            key = hashlib.sha256(json.dumps([deployment, messages], ensure_ascii=False, sort_keys=True).encode()).hexdigest()
            requests.append((method, q, top, messages, key))
    ledger = OUT / 'usage.jsonl'
    rows_path = OUT / 'answers.jsonl'
    usage = read(ledger)
    done = {(r['method'], r['id']): r for r in read(rows_path)}
    cache = {r['key']: r for r in done.values() if r.get('answer') is not None}
    spent = sum(r['usd'] for r in usage)
    if (OUT / 'inflight').exists():
        marker = json.loads((OUT / 'inflight').read_text(encoding='utf-8'))
        key = (marker['method'], marker['id'])
        if key not in done or not any((r['method'], r['id']) == key for r in usage):
            raise RuntimeError('Previous request has unknown usage; reconcile before resuming')
        (OUT / 'inflight').unlink()
    input_est = sum(sum(token_counts([json.dumps(req[3], ensure_ascii=False)])) + 100 for req in requests[:20])
    print(f'Pilot tối đa 20 lượt; ước {input_est} token vào, {20 * MAX_OUTPUT} token ra (gồm reasoning), {(input_est + 6 * 20 * MAX_OUTPUT) / 1e6:.6f} USD; tối đa đầu ra mỗi lượt {MAX_OUTPUT}.', flush=True)
    client = AzureOpenAI(azure_endpoint=os.environ['AZURE_OPENAI_ENDPOINT'], api_version=os.environ['AZURE_OPENAI_API_VERSION'], api_key=os.environ['AZURE_OPENAI_API_KEY'], max_retries=0, timeout=120)
    for i, (method, q, top, messages, key) in enumerate(requests):
        if i == 20:
            pilot_usage = [r for r in usage if r['stage'] == 'pilot']
            pilot_rows = [done[('vihippo', x.id)] for x in questions[:20]]
            pilot_cost = sum(r['usd'] for r in pilot_usage)
            # Scale measured per-uncached cost to distinct remaining prompts, avoiding known duplicates/cache.
            remaining = {r[4] for r in requests[20:] if r[4] not in cache}
            misses = len(pilot_usage)
            projected = spent + (pilot_cost / misses * len(remaining) if misses else (float('inf') if remaining else 0))
            report = {'pilot_rows': len(pilot_rows), 'pilot_calls': misses, 'pilot_cache_hits': len(pilot_rows) - misses, 'pilot_usd': pilot_cost, 'remaining_unique_uncached': len(remaining), 'projected_total_usd': projected, 'pilot_usage': pilot_usage}
            pilot_path = OUT / 'pilot.json'
            if not pilot_path.exists():
                pilot_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
            print('Pilot: ' + json.dumps({k: v for k, v in report.items() if k != 'pilot_usage'}, ensure_ascii=False), flush=True)
            if projected > LIMIT:
                print('DỪNG: ngoại suy vượt trần.', flush=True)
                return
        if (method, q.id) in done:
            continue
        stage = 'pilot' if i < 20 else 'full'
        if key in cache:
            row = {'method': method, 'id': q.id, 'qtype': q.qtype, 'top': top, 'key': key, 'answer': cache[key]['answer'], 'cache_hit': True}
        else:
            # UTF-8 bytes plus framing reserve upper-bound the tokenized input for this request.
            upper_input = len(json.dumps(messages, ensure_ascii=False).encode('utf-8')) + 1000
            max_cost = (upper_input + 6 * MAX_OUTPUT) / 1e6
            if spent + max_cost > LIMIT:
                print(f'DỪNG trước lượt {i + 1}: ngân sách còn lại không đủ cho cận trên {max_cost:.6f} USD.', flush=True)
                return
            (OUT / 'inflight').write_text(json.dumps({'method': method, 'id': q.id, 'upper_usd': max_cost}), encoding='utf-8')
            response = client.chat.completions.create(model=deployment, messages=messages, response_format={'type': 'json_object'}, max_completion_tokens=MAX_OUTPUT)
            u = response.usage
            if u is None:
                raise RuntimeError('Provider omitted usage; stopping with inflight marker')
            detail = getattr(u, 'completion_tokens_details', None)
            charge = (u.prompt_tokens + 6 * u.completion_tokens) / 1e6
            entry = {'method': method, 'id': q.id, 'stage': stage, 'prompt_tokens': u.prompt_tokens, 'completion_tokens': u.completion_tokens, 'reasoning_tokens': getattr(detail, 'reasoning_tokens', None), 'usd': charge}
            append(ledger, entry)
            usage.append(entry)
            spent += charge
            try:
                answer = validate_answer(json.loads(response.choices[0].message.content), len(top))
                error = None
            except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
                answer, error = None, str(exc)
            row = {'method': method, 'id': q.id, 'qtype': q.qtype, 'top': top, 'key': key, 'answer': answer, 'cache_hit': False, 'error': error}
            append(rows_path, row)
            (OUT / 'inflight').unlink()
            done[(method, q.id)] = row
            if answer is not None:
                cache[key] = row
            if len(usage) % 50 == 0:
                print(f'Đã gọi {len(usage)} lượt; chi phí {spent:.6f} USD.', flush=True)
            continue
        append(rows_path, row)
        done[(method, q.id)] = row
    print(f'Hoàn tất {len(done)} câu-phương pháp; {len(usage)} lượt; {spent:.6f} USD.', flush=True)


if __name__ == '__main__':
    main()
