"""Inspect the existing v2 index with network access disabled."""
import json
import socket
from collections import Counter
from pathlib import Path

from vihippo import config
from vihippo.corpus import load_corpus


def offline(*_args, **_kwargs):
    raise RuntimeError('network disabled')


def main():
    config.load_env()
    config.OUTPUT_DIR = Path('outputs/hipporag-real').resolve()
    socket.socket.connect = offline
    socket.create_connection = offline
    from vihippo.engine import ViHippoRAG

    engine = ViHippoRAG(load_corpus(Path('data/corpus_flat'), reference_date='2026-11-13'), profile='v2')
    engine.prepare_retrieval_objects()
    result = {'passages': len(engine.passage_node_keys), 'phrases': len(engine.entity_node_keys),
              'documents': len(engine._doc_vertex_names), 'facts': len(engine.fact_node_keys),
              'edges': engine.graph.ecount(), 'edge_kind': dict(Counter(k or 'unlabelled' for k in engine.graph.es['edge_kind']))}
    Path('data/eval/task12_index_stats.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
