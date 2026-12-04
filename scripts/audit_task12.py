"""Offline audits of saved, locked test results for task 12."""
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

from scripts.corpus.eval_rules import evaluate, load_jsonl
from scripts.evaluate_test_retrieval import paired_bootstrap
from vihippo.corpus import load_corpus
from vihippo.eval.dataset import load_questions
from vihippo.temporal import detect_time_scope
from vihippo.validity import statuses_for_scope


def main():
    out = Path('data/eval/task12_offline.md')
    q = [x for x in load_questions(Path('data/viadmin_mhqa.jsonl')) if x.split == 'test' and x.gold_pids]
    result = json.loads(Path('data/eval/test_retrieval_summary.json').read_text(encoding='utf-8'))
    scores = result['per_question']
    lines = ['# Tài liệu 12: kiểm tra offline', '', '## A3. Bootstrap ablation', '',
             'Ghép cặp, ViHippo trừ biến thể; 10.000 mẫu, seed 20261203; nhóm thời gian gộp amended/as_of/historical.', '',
             '| Biến thể | Chỉ số | Tất cả (n=186) | Thời gian (n=33) | Multihop (n=46) |', '|---|---|---|---|---|']
    for method in ('vihippo-nofuse', 'vihippo-no-rules', 'vihippo-uniform-weights', 'vihippo-no-validity', 'vihippo-no-structchunk'):
        for metric in ('recall@5', 'ndcg@10', 'mrr'):
            vals = []
            for group in (q, [x for x in q if x.qtype in {'amended', 'as_of', 'historical'}], [x for x in q if x.qtype == 'multihop']):
                b = paired_bootstrap([scores['vihippo'][x.id][metric] for x in group], [scores[method][x.id][metric] for x in group])
                vals.append(f"{b['difference']:.4f} [{b['ci95'][0]:.4f}, {b['ci95'][1]:.4f}]")
            lines.append(f"| {method} | {metric} | " + ' | '.join(vals) + ' |')
    corpus = load_corpus(Path('data/corpus_flat'), reference_date='2026-11-13')
    affected, states, bytype = [], Counter(), Counter()
    for x in q:
        scope = detect_time_scope(x.question)
        status = statuses_for_scope(corpus, scope)
        bad = [(pid, status[pid]) for pid in x.gold_pids if status[pid] != 'valid']
        if bad:
            affected.append((x, scope, bad))
            states.update({s for _, s in bad})
            bytype[x.qtype] += 1
    lines += ['', '## A2. Gold khác valid', '', f'{len(affected)}/186 câu có ít nhất một gold khác valid. Đếm theo câu, một câu có thể thuộc nhiều trạng thái.',
              f'Trạng thái: {dict(states)}; qtype: {dict(bytype)}.', '',
              'Mốc và trạng thái tái hiện logic `hybrid+validity`; historical dùng trạng thái hiện tại nhưng không demote, as_of dùng ngày nhận diện. Các ví dụ cần đối chiếu văn bản gốc trước khi kết luận nhãn hay quan hệ sai.', '']
    lines += ['| qtype | amended | repealed | doc_expired | not_yet |', '|---|---:|---:|---:|---:|']
    for qtype in sorted({x.qtype for x in q}):
        counts = [sum(x.qtype == qtype and any(state == s for _, state in bad) for x, _, bad in affected)
                  for s in ('amended', 'repealed', 'doc_expired', 'not_yet')]
        lines.append(f"| {qtype} | " + ' | '.join(map(str, counts)) + ' |')
    lines.append('')
    for x, scope, bad in affected[:10]:
        lines += [f'### {x.id} ({x.qtype}; {scope.kind}; {scope.as_of}; {scope.evidence})', '', x.question, '']
        for pid, status in bad:
            p = corpus.passages[pid]
            doc = corpus.docs[p.doc_id]
            lines.append(f'- {pid}: {status}; văn bản {doc.short}; hiệu lực từ {doc.hieu_luc}; '
                         f'ghi chú tại ngày tham chiếu: {p.status_note or "không có"}.')
            for rel in corpus.relations:
                if rel.dst_pid == pid or (rel.dst_doc == p.doc_id and rel.kind in {'thay_the', 'bai_bo'}):
                    src = corpus.docs[rel.src_doc]
                    lines.append(f'  Quan hệ {rel.kind}; nguồn {src.short}; hiệu lực {src.hieu_luc}; bằng chứng {rel.evidence}.')
        lines.append('')
    lines += ['Trong các ví dụ trên, m030/m037 dùng năm học để chỉ sự kiện, r0314/r0047/r0339/r0064/r0044 dùng năm tuyển sinh để chỉ đối tượng: nhận diện những năm này thành mốc hiệu lực có dấu hiệu không phù hợp ngữ cảnh. M007 và m043 đặt mốc đầu năm/tháng, có thể đứng trước ngày ban hành thực tế; cần kiểm tra ý định câu hỏi. R0003 có dấu hiệu cần kiểm tra lại gold vì hỏi trước ngày sửa nhưng gold thuộc văn bản sửa đổi; chưa đủ căn cứ khẳng định lỗi nhãn. Không suy ra toàn bộ 57 trường hợp có cùng nguyên nhân.', '']
    captured = {}
    def capture(frame, event, _arg):
        if event == 'return' and frame.f_code is evaluate.__code__:
            captured.update({key: frame.f_locals[key] for key in ('gold', 'predictions')})
        return capture
    sys.setprofile(capture)
    try:
        metrics = evaluate(load_jsonl(Path('data/corpus_manifest.jsonl')), load_jsonl(Path('data/reference_graph.jsonl')), load_corpus(Path('data/corpus_flat'), reference_date='2026-12-03'))
    finally:
        sys.setprofile(None)
    lines += ['## A5. Đánh giá đồ thị đã kiểm', '', 'Tính bằng hàm evaluate hiện tại; 415 cạnh tham chiếu đã kiểm, lọc/khai triển theo quy tắc của phép đo.', '', '| Tập | Loại | Khớp/dự đoán/tham chiếu | P | R | F1 |', '|---|---|---|---:|---:|---:|']
    for split, kinds in metrics.items():
        for kind, m in kinds.items():
            lines.append(f"| {split} | {kind} | {m['tp']}/{m['predicted']}/{m['reference']} | {m['precision']:.3f} | {m['recall']:.3f} | {m['f1']:.3f} |")
    from scripts.corpus.eval_rules import PILOT
    lines += ['', '### Đối chiếu sửa đổi tập giữ lại', '', 'Mỗi tuple: (nguồn, loại, đích, vị trí nguồn, vị trí đích). Các hàng không khớp được liệt kê để kiểm tra mức vị trí, hướng và định danh; chưa kết luận parser sai.', '']
    for name in ('predictions', 'gold'):
        rows = sorted((v for v in captured[name] if v[1] == 'sua_doi' and v[0] not in PILOT), key=str)
        lines += [f'**{name}: {len(rows)}**', ''] + [f'- `{row}`' for row in rows] + ['']
    tuning = json.loads(Path('outputs/runs/real-reviewed/dev_tuning.json').read_text(encoding='utf-8'))
    lines += ['', '## A5. Lưới dev 12 cấu hình', '', '| Dense | Hiệu lực | Doc-seed | Recall@5 | nDCG@10 | MRR |', '|---:|---|---:|---:|---:|---:|']
    for row in tuning['grid']:
        lines.append(f"| {row['rrf_weight_dense']} | {row['validity_mode']} | {row['doc_seed_weight']} | {row['recall@5']:.4f} | {row['ndcg@10']:.4f} | {row['mrr']:.4f} |")
    test_ids = {x.id for x in load_questions(Path('data/viadmin_mhqa.jsonl')) if x.split == 'test'}
    times = {}
    for path, use in ((Path('outputs/runs/real-reviewed/ranks.jsonl'), {'bm25', 'dense', 'hybrid', 'hybrid+validity', 'hipporag1', 'hipporag2'}),
                      (Path('outputs/runs/real-reviewed/tuned-test/ranks.jsonl'), {'vihippo', 'vihippo-nofuse', 'vihippo-no-rules', 'vihippo-uniform-weights', 'vihippo-no-validity', 'vihippo-no-structchunk'})):
        for row in load_jsonl(path):
            if row['id'] in test_ids and row['method'] in use:
                times.setdefault(row['method'], []).append(row['elapsed_ms'])
    lines += ['', '## A5. Độ trễ test', '', 'Thời gian end-to-end đã lưu, gồm cache hit và miss; không có dữ liệu thời gian riêng cho lọc LLM. Các lượt tuned-test dùng cache ấm.', '', '| Phương pháp | n | median ms | p90 ms |', '|---|---:|---:|---:|']
    for method, values in sorted(times.items()):
        s = sorted(values)
        p = (len(s) - 1) * .9
        lo = int(p)
        p90 = s[lo] + (s[min(lo + 1, len(s) - 1)] - s[lo]) * (p - lo)
        lines.append(f'| {method} | {len(s)} | {statistics.median(s):.3f} | {p90:.3f} |')
    out.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'Wrote {out}; affected={len(affected)}; states={dict(states)}')


if __name__ == '__main__':
    main()
