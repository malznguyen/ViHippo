"""Replay saved test answers and real-index rankings in the demo, without network calls."""
import json
from pathlib import Path

from vihippo.corpus import load_corpus
from vihippo.eval.dataset import load_questions
from vihippo.temporal import detect_time_scope
from vihippo.web.app import create_app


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
        scope = detect_time_scope(question)
        final = [{'pid': p['pid'], 'citation': p['citation']} for p in passages]
        return {**{k: row['answer'][k] for k in ('answer', 'refused', 'citations', 'explanation')},
                'passages': passages, 'trace': {'doc_refs': [], 'time_scope': {'kind': scope.kind,
                    'as_of': scope.as_of.isoformat() if scope.as_of else None, 'evidence': scope.evidence},
                    'seeds': [], 'ppr': [], 'vector': [], 'rrf': [], 'final': final}}


app = create_app(CachedService())
