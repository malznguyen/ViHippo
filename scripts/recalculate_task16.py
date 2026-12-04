"""Apply two reviewed gold corrections and rescore stored rankings offline."""
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

from scripts.evaluate_test_retrieval import BASELINES, VIHIPPO, evaluate
from scripts.qgen.anchors import read_jsonl
from scripts.rank_tuned_test import validate_lock
from vihippo import config
from vihippo.corpus import load_corpus
from vihippo.eval.dataset import load_questions

DATA = Path('data/viadmin_mhqa.jsonl')
RUN = Path('outputs/runs/real-reviewed')


def main():
    original = subprocess.check_output(['git', 'show', 'b26781c:data/viadmin_mhqa.jsonl'])
    tuning = json.loads((RUN / 'dev_tuning.json').read_text(encoding='utf-8'))
    if hashlib.sha256(original).hexdigest() != tuning['dataset_sha256']:
        original = original.replace(b'\n', b'\r\n')
    with tempfile.TemporaryDirectory() as d:
        locked = Path(d) / 'dataset.jsonl'
        locked.write_bytes(original)
        chosen = validate_lock(locked, tuning, (config.RRF_WEIGHT_DENSE, config.VALIDITY_MODE,
                                                config.DOC_SEED_WEIGHT), run=RUN)
    raw = RUN / 'ranks.jsonl'
    if hashlib.sha256(raw.read_bytes()).hexdigest() != tuning['retrieval_sha256']:
        raise ValueError('saved rankings differ from locked rankings')
    meta = json.loads((RUN / 'tuned-test/meta.json').read_text(encoding='utf-8'))
    if meta != {'dataset_sha256': tuning['dataset_sha256'], 'dev_tuning': list(chosen)}:
        raise ValueError('saved tuned test metadata differs from lock')
    corpus = load_corpus(Path('data/corpus_flat'), reference_date=config.REFERENCE_DATE)
    records = [json.loads(line) for line in original.decode('utf-8').splitlines()]
    current = [json.loads(line) for line in DATA.read_text(encoding='utf-8').splitlines()]
    for r in records:
        if r['id'] not in {'r0126', 'b0043'}:
            continue
        r['answers_original'] = r['answers'].copy()
        r['gold_pids_original'] = r['gold_pids'].copy()
        base = r['gold_pids'][0].rsplit('.', 1)[0]
        additions = [2] if r['id'] == 'r0126' else [2, 3]
        for k in additions:
            pid = f'{base}.K{k}'
            text = corpus.passages[pid].text
            answer = 'chấm bài thi trên giấy' if r['id'] == 'r0126' else text
            if answer not in text:
                raise ValueError(f'answer is not verbatim from {pid}')
            r['gold_pids'].append(pid)
            r['answers'].append(answer)
        r['fixed_by'] = 'annotator2_review'
    if current != [json.loads(line) for line in original.decode('utf-8').splitlines()] and current != records:
        raise ValueError('dataset has other changes; refusing overwrite')
    DATA.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in records), encoding='utf-8')
    questions = load_questions(DATA)
    rankings = {}
    for path, methods in ((raw, BASELINES), (RUN / 'tuned-test/ranks.jsonl', VIHIPPO)):
        for row in read_jsonl(path):
            if row['method'] in methods:
                key = (row['method'], row['id'])
                if key in rankings:
                    raise ValueError(f'duplicate ranking {key}')
                rankings[key] = row['top']
    graph = {r['seed_id']: r for r in read_jsonl(Path('data/qgen/repaired_graph.jsonl'))}
    manifest = read_jsonl(Path('data/corpus_manifest.jsonl'))
    by_key = {r['doc_key']: r for r in manifest}
    by_flat = {f"{r['group_id']}__{Path(r['txt_path']).name}": r for r in manifest if r.get('txt_path')}
    vhu = set()
    for q in (q for q in questions if q.split == 'test'):
        docs = ([by_key[k] for k in graph[q.id]['seed']['docs']] if q.source == 'graph' else
                [by_flat[corpus.docs[corpus.passages[p].doc_id].file] for p in q.gold_pids])
        if any('văn hiến' in (doc.get('co_quan') or '').casefold() for doc in docs):
            vhu.add(q.id)
    summary, bootstrap, per_question = evaluate(questions, rankings, vhu)
    result = {'split': 'test', 'dev_selected': tuning['selected'], 'summary': summary,
              'paired_bootstrap': bootstrap, 'per_question': per_question,
              'gold_revision': 'annotator2_review', 'locked_dataset_commit': 'b26781c',
              'mrr_depth': 20}
    dest = Path('data/eval/test_retrieval_summary.json')
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    lines = ['| Phương pháp | Nhóm | n | Recall@5 | nDCG@10 | MRR |', '|---|---|---:|---:|---:|---:|']
    for method, groups in summary.items():
        for group, values in groups.items():
            if values['n']:
                lines.append(f"| {method} | {group} | {values['n']} | {values['recall@5']:.4f} | "
                             f"{values['ndcg@10']:.4f} | {values['mrr']:.4f} |")
    lines += ['', 'So sánh bootstrap ghép cặp (10.000 mẫu, seed 20261203):', '',
              '| Đối chứng | Chỉ số | Chênh lệch | CI 95% | p hai phía |', '|---|---|---:|---|---:|']
    for method, metrics in bootstrap.items():
        for metric, value in metrics.items():
            p = f"< {2 / value['iterations']:.4f}" if value['p_two_sided'] == 0 else f"{value['p_two_sided']:.4f}"
            lines.append(f"| {method} | {metric} | {value['difference']:.4f} | "
                         f"[{value['ci95'][0]:.4f}, {value['ci95'][1]:.4f}] | {p} |")
    Path('data/eval/test_retrieval_summary.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('Lock and saved ranks verified; 2 gold records updated; no retrieval or API calls.')


if __name__ == '__main__':
    main()
