"""Inspect orig HippoRAG 1 against local cache with networking disabled."""
import json
import re
import socket
from pathlib import Path

import numpy as np

from vihippo import config
from vihippo.corpus import load_corpus
from vihippo.eval.dataset import load_questions
from vihippo.retrievers.dense import AzureEncoder
from vihippo.retrievers.hipporag1 import HippoRAG1Retriever


def no_network(*_args, **_kwargs):
    raise RuntimeError('Network disabled for offline audit')


def main():
    config.load_env()
    config.OUTPUT_DIR = Path('outputs/hipporag-real').resolve()
    socket.socket.connect = no_network
    socket.create_connection = no_network
    from hipporag.utils.misc_utils import text_processing

    from vihippo.engine import ViHippoRAG

    engine = ViHippoRAG(load_corpus(Path('data/corpus_flat'), reference_date='2026-11-13'), profile='orig')
    engine.prepare_retrieval_objects()
    retriever = HippoRAG1Retriever(engine)
    enc = AzureEncoder(config.embedding_settings()[1])
    keys = set(engine.passage_node_keys)
    occurrence_keys = {p for chunks in engine.ent_node_to_chunk_ids.values() for p in chunks}
    lines = ['# A1. Kiểm tra HippoRAG 1 offline', '',
             (f'{len(retriever.phrase_keys)} phrase keys, {len(retriever.phrase_embeddings)} embeddings; '
              f'thứ tự được lấy trực tiếp bằng get_embeddings(phrase_graph.vs["name"]).'),
             f'{len(occurrence_keys)} chunk key trong ent_node_to_chunk_ids, {len(occurrence_keys - keys)} không thuộc passage_node_keys.', '',
             '| Câu | NER | Seed gần nhất (cosine) |', '|---|---|---|']
    empty = misses = 0
    for q in [q for q in load_questions(Path('data/viadmin_mhqa.jsonl')) if q.split == 'test'][:20]:
        try:
            messages = engine.prompt_template_manager.render(name='ner_query', query=q.question)
            response, _, hit = engine.extraction_llm.infer(messages=messages)
            if not hit:
                raise RuntimeError('NER cache miss')
            match = re.search(r'\{.*\}', response, re.DOTALL)
            entities = json.loads(match.group())['named_entities'] if match else []
            if not entities:
                empty += 1
            norm = [text_processing(x) for x in entities]
            if enc.missing(norm):
                seed_text = 'embedding cache miss'
            elif norm:
                vectors = enc(norm)
                matrix = retriever.phrase_embeddings
                similarity = vectors @ (matrix / np.maximum(np.linalg.norm(matrix, axis=1, keepdims=True), 1e-12)).T
                seed_text = ', '.join(f"{entities[i]} → {engine.entity_embedding_store.get_row(retriever.phrase_keys[j])['content']} ({similarity[i, j]:.3f}; {len(engine.ent_node_to_chunk_ids.get(retriever.phrase_keys[j], ())) } đoạn)" for i, j in enumerate(np.argmax(similarity, axis=1)))
            else:
                seed_text = '—'
            lines.append(f'| {q.id} | {len(entities)} | {seed_text} |')
        except (RuntimeError, ValueError, KeyError, json.JSONDecodeError) as exc:
            misses += 1
            lines.append(f'| {q.id} | không xác định | {exc} |')
    lines += ['', f'NER rỗng: {empty}/20; không xác định do cache/lỗi: {misses}/20.',
              'Runner lưu depth=20; 211/212 câu test có 20 kết quả, một câu có danh sách rỗng. MRR bị giới hạn bởi danh sách đã lưu độ sâu 20.']
    Path('data/eval/task12_hipporag1.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'NER empty={empty}, unknown={misses}')


if __name__ == '__main__':
    main()
