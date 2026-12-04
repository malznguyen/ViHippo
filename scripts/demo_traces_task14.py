"""Generate three verified demo traces and subgraphs without any network access."""
import hashlib
import json
import os
import shutil
import socket
import sqlite3
from pathlib import Path

from scripts.rank_tuned_test import validate_lock
from vihippo import config
from vihippo.corpus import load_corpus
from vihippo.eval.dataset import load_questions

IDS = ('r0337', 'r0030', 'b0032')
RUN = Path('outputs/runs/real-reviewed')
OUT = Path('outputs/demo_traces')


class CacheMiss(BaseException):
    """Never swallowed by the reranker's ordinary exception handling."""


def block_network(*_args, **_kwargs):
    raise CacheMiss('network access prohibited')


def cached_embeddings(encoder, counters):
    def encode(texts, **_kwargs):
        texts = [texts] if isinstance(texts, str) else list(texts)
        missing = encoder.missing(texts)
        if missing:
            counters['embedding_misses'] += len(missing)
            raise CacheMiss('query embedding cache miss; stopped before network request')
        counters['embedding_hits'] += len(texts)
        return encoder(texts)
    return encode


def cached_filter(llm, counters):
    from hipporag.llm.base import normalize_generation_token_params

    def infer(*args, **kwargs):
        messages = args[0] if args else kwargs.get('messages')
        params = normalize_generation_token_params(llm.llm_config.generate_params, kwargs, '_max_tokens')
        params.update({'messages': messages, '_cache_schema': 3,
                       '_provider_class': f'{llm.__class__.__module__}.{llm.__class__.__qualname__}',
                       '_endpoint': getattr(llm.global_config, 'azure_endpoint', None) or getattr(llm.global_config, 'llm_base_url', None),
                       '_azure_api_version': getattr(llm.global_config, 'azure_api_version', None),
                       '_azure_chat_deployment': getattr(llm.global_config, 'azure_chat_deployment', None)})
        key = hashlib.sha256(json.dumps(params, sort_keys=True, default=str).encode('utf-8')).hexdigest()
        with sqlite3.connect(f'file:{Path(llm.cache_file_name).as_posix()}?mode=ro', uri=True) as db:
            row = db.execute('SELECT message, metadata FROM cache WHERE key=?', (key,)).fetchone()
        if row is None:
            counters['filter_misses'] += 1
            raise CacheMiss('filter cache miss; stopped before network request')
        counters['filter_hits'] += 1
        return row[0], json.loads(row[1]), True
    return infer


def subgraph(engine, result):
    graph = engine.graph
    names = {v['name']: v.index for v in graph.vs}
    seed_weights = {names[s['name']]: s['weight'] for s in result.seeds[:10] if s['name'] in names}
    ranked = [pid for pid, _ in result.ranking[:5]]
    keep = set(seed_weights)
    for pid in ranked:
        key = engine.pid_to_key[pid]
        keep.add(names[key])
        keep.add(names['doc::' + engine.corpus.passages[pid].doc_id])
    if len(keep) > 40:
        raise ValueError('required seed/passage/document nodes exceed graph limit')
    candidates = []
    for idx in sorted(keep):
        for edge_id in graph.incident(idx):
            edge = graph.es[edge_id]
            other = edge.target if edge.source == idx else edge.source
            if other not in keep:
                kind = edge['edge_kind'] or 'fact'
                priority = 0 if kind in {'sua_doi', 'bo_sung', 'thay_the', 'bai_bo', 'can_cu', 'dan_chieu', 'ban_hanh'} else 1
                candidates.append((priority, -float(edge['weight'] or 0), other))
    for _, _, idx in sorted(candidates):
        if len(keep) == 40:
            break
        keep.add(idx)
    result_graph = engine.subgraph(sorted(keep), highlight=seed_weights, extra_neighbors=False)
    rank_by_pid = {pid: n for n, pid in enumerate(ranked, 1)}
    for node in result_graph['nodes']:
        node['rank'] = rank_by_pid.get(node.get('pid'))
    return result_graph


def main():
    counters = {'embedding_hits': 0, 'embedding_misses': 0, 'filter_hits': 0, 'filter_misses': 0}
    OUT.mkdir(parents=True, exist_ok=True)
    config.load_env()
    tuning = json.loads((RUN / 'dev_tuning.json').read_text(encoding='utf-8'))
    validate_lock(Path('data/viadmin_mhqa.jsonl'), tuning, (config.RRF_WEIGHT_DENSE, config.VALIDITY_MODE, config.DOC_SEED_WEIGHT), run=RUN)
    config.OUTPUT_DIR = Path('outputs/hipporag-real').resolve()
    os.environ['LITELLM_LOCAL_MODEL_COST_MAP'] = 'True'
    socket.socket.connect = block_network
    socket.socket.connect_ex = block_network
    socket.create_connection = block_network
    from vihippo.engine import ViHippoRAG
    from vihippo.retrievers.dense import AzureEncoder
    from vihippo.retrievers.hippo import retrieve_pipeline

    corpus = load_corpus(Path('data/corpus_flat'), reference_date=config.REFERENCE_DATE)
    engine = ViHippoRAG(corpus, profile='v2')
    if not engine._graph_state_available:
        raise RuntimeError('existing index unavailable')
    engine.prepare_retrieval_objects()
    encoder = AzureEncoder(config.embedding_settings()[1], client=object())
    engine.embedding_model.batch_encode = cached_embeddings(encoder, counters)
    engine.rerank_filter.llm_infer_fn = cached_filter(engine.extraction_llm, counters)
    questions = {q.id: q for q in load_questions(Path('data/viadmin_mhqa.jsonl')) if q.split == 'test'}
    saved = {r['id']: r for r in (json.loads(x) for x in (RUN / 'tuned-test/ranks.jsonl').read_text(encoding='utf-8').splitlines()) if r['method'] == 'vihippo' and r['id'] in IDS}
    qa = {r['id']: r for r in (json.loads(x) for x in Path('data/eval/task12_qa/answers.jsonl').read_text(encoding='utf-8').splitlines()) if r['method'] == 'vihippo' and r['id'] in IDS}
    checks = {}
    completed = False
    try:
        for qid in IDS:
            result = retrieve_pipeline(engine, questions[qid].question, 'vihippo')
            top = [pid for pid, _ in result.ranking[:5]]
            checks[qid] = {'matches_saved_ranks': top == saved[qid]['top'][:5], 'matches_qa': top == qa[qid]['top']}
            if not all(checks[qid].values()):
                raise ValueError(f'{qid}: final ranking mismatch; trace is not usable')
            def rows(ranking, statuses=result.statuses):
                return [{'pid': pid, 'citation': corpus.passages[pid].citation, 'score': score, 'status': statuses[pid]} for pid, score in ranking[:5]]
            scope = result.time_scope
            trace = {'id': qid, 'doc_refs': result.doc_refs, 'time_scope': {'kind': scope.kind, 'as_of': scope.as_of.isoformat() if scope.as_of else None, 'evidence': scope.evidence},
                     'seeds': result.seeds[:10], 'ppr': rows(result.ppr_ranking), 'vector': rows(result.vector_ranking), 'rrf': rows(result.fused_ranking), 'final': rows(result.ranking), 'subgraph': subgraph(engine, result)}
            (OUT / f'{qid}.json').write_text(json.dumps(trace, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        completed = True
    except CacheMiss as exc:
        print(f'STOP: {exc}; counters={counters}', flush=True)
        raise SystemExit(1) from None
    finally:
        (OUT / 'verification.json').write_text(json.dumps({'completed': completed, 'cache': counters, 'rankings': checks, 'usd': 0}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    archive = Path('data/eval/demo_traces')
    archive.mkdir(parents=True, exist_ok=True)
    for name in (*IDS, 'verification'):
        shutil.copyfile(OUT / f'{name}.json', archive / f'{name}.json')
    print(json.dumps({'cache': counters, 'rankings': checks, 'usd': 0}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
