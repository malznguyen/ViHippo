"""Replay saved test answers and real-index rankings in the demo, without network calls."""
import json
from pathlib import Path

from fastapi import HTTPException

from vihippo.corpus import load_corpus
from vihippo.eval.dataset import load_questions
from vihippo.temporal import detect_time_scope
from vihippo.web.app import create_app


def read_verified_trace(qid):
    root = Path('outputs/demo_traces')
    if not (root / 'verification.json').is_file():
        root = Path('data/eval/demo_traces')
    check_path, trace_path = root / 'verification.json', root / f'{qid}.json'
    if not trace_path.is_file() or not check_path.is_file():
        return None
    check = json.loads(check_path.read_text(encoding='utf-8'))
    if (check.get('completed') is not True or check.get('cache', {}).get('embedding_misses') != 0 or check.get('cache', {}).get('filter_misses') != 0
            or check.get('rankings', {}).get(qid) != {'matches_saved_ranks': True, 'matches_qa': True}):
        raise ValueError('Trace chưa qua kiểm tra cache và thứ hạng')
    trace = json.loads(trace_path.read_text(encoding='utf-8'))
    if trace.get('id') != qid:
        raise ValueError('Trace không khớp câu hỏi')
    return trace


class CachedService:
    def __init__(self):
        self.questions = {q.question: q for q in load_questions(Path('data/viadmin_mhqa.jsonl')) if q.split == 'test'}
        self.corpus = load_corpus(Path('data/corpus_flat'), reference_date='2026-11-13')

    def ready(self):
        return True

    def ask(self, question, _estimate):
        q = self.questions[question]
        path = Path('data/eval/task12_qa/answers.jsonl')
        rows = [json.loads(x) for x in path.read_text(encoding='utf-8').splitlines()]
        matches = [r for r in rows if r['method'] == 'vihippo' and r['id'] == q.id and r.get('answer')]
        if len(matches) != 1:
            raise ValueError('Câu hỏi chưa có kết quả ViHippo trong cache')
        row = matches[0]
        passages = []
        for pid in row['top']:
            p = self.corpus.passages[pid]
            passages.append({'pid': pid, 'citation': p.citation, 'content': p.content, 'status': p.status,
                             'status_note': p.status_note, 'superseded_note': p.superseded_note})
        trace = read_verified_trace(q.id)
        if trace is not None:
            if [p['pid'] for p in trace['final']] != row['top']:
                raise ValueError('Trace không khớp thứ hạng đã lưu')
        else:
            scope = detect_time_scope(question)
            trace = {'doc_refs': [], 'time_scope': {'kind': scope.kind,
                     'as_of': scope.as_of.isoformat() if scope.as_of else None, 'evidence': scope.evidence},
                     'seeds': [], 'ppr': [], 'vector': [], 'rrf': [],
                     'final': [{'pid': p['pid'], 'citation': p['citation']} for p in passages]}
        return {**{k: row['answer'][k] for k in ('answer', 'refused', 'citations', 'explanation')},
                'passages': passages, 'trace': {k: v for k, v in trace.items() if k != 'subgraph'},
                'trace_id': q.id if trace is not None and 'subgraph' in trace else None}


app = create_app(CachedService())


@app.get('/api/subgraph')
def cached_subgraph(id: str):
    if id not in {'r0337', 'r0030', 'b0032'}:
        raise HTTPException(404, 'Không có đồ thị đã lưu cho câu hỏi này')
    try:
        trace = read_verified_trace(id)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    if trace is None:
        raise HTTPException(404, 'Chưa có đồ thị đã lưu')
    return trace['subgraph']
