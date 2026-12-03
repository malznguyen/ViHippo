"""Tái cài đặt truy xuất HippoRAG 1 (Gutiérrez et al., 2024, §2 và Phụ lục).

Đây không phải mã gốc: OpenIE và embedding được lấy từ chỉ mục HippoRAG 2 gốc dùng chung.
"""
from __future__ import annotations

import json
import re

import numpy as np

from .base import top_k


def score_phrase_graph(graph, phrase_keys, passage_keys, occurrences, seed_keys, damping=0.5):
    """PPR trên cụm từ, trọng số khởi tạo theo độ đặc hiệu và cộng điểm vào đoạn."""
    reset = np.zeros(len(phrase_keys))
    positions = {key: i for i, key in enumerate(phrase_keys)}
    for key in seed_keys:
        if key in positions and occurrences.get(key):
            reset[positions[key]] += 1 / len(occurrences[key])
    if not np.any(reset):
        return np.zeros(len(passage_keys))
    ppr = np.asarray(graph.personalized_pagerank(directed=False, damping=damping, weights="weight", reset=reset))
    passage_pos = {key: i for i, key in enumerate(passage_keys)}
    scores = np.zeros(len(passage_keys))
    for key, idx in positions.items():
        for passage in occurrences.get(key, ()):
            if passage in passage_pos:
                scores[passage_pos[passage]] += ppr[idx]
    return scores


class HippoRAG1Retriever:
    name = "hipporag1"

    def __init__(self, engine):
        self.engine = engine
        if not engine.ready_to_retrieve:
            engine.prepare_retrieval_objects()
        self.phrase_keys = list(engine.entity_node_keys)
        self.phrase_graph = engine.graph.induced_subgraph(engine.entity_node_idxs)
        # induced_subgraph có thể giữ thứ tự đỉnh gốc, không phải thứ tự embedding store.
        self.phrase_keys = self.phrase_graph.vs["name"]
        self.phrase_embeddings = np.asarray(engine.entity_embedding_store.get_embeddings(self.phrase_keys))

    def retrieve(self, question, k):
        eng = self.engine
        messages = eng.prompt_template_manager.render(name="ner_query", query=question)
        response, _, _ = eng.extraction_llm.infer(messages=messages)
        match = re.search(r"\{.*\}", response, re.DOTALL)
        entities = json.loads(match.group())["named_entities"] if match else []
        if not entities or not self.phrase_keys:
            return []
        from hipporag.utils.misc_utils import text_processing

        entities = [text_processing(entity) for entity in entities]
        query_embeddings = np.asarray(eng.embedding_model.batch_encode(entities, norm=True))
        query_norm = np.linalg.norm(query_embeddings, axis=1, keepdims=True)
        phrase_norm = np.linalg.norm(self.phrase_embeddings, axis=1, keepdims=True)
        similarities = (query_embeddings / np.maximum(query_norm, 1e-12)) @ (
            self.phrase_embeddings / np.maximum(phrase_norm, 1e-12)).T
        seeds = [self.phrase_keys[i] for i in np.argmax(similarities, axis=1)]
        scores = score_phrase_graph(self.phrase_graph, self.phrase_keys, eng.passage_node_keys,
                                    eng.ent_node_to_chunk_ids, seeds)
        return top_k({eng.key_to_pid[key]: float(score) for key, score in zip(eng.passage_node_keys, scores)}, k)
