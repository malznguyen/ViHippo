"""HippoRAG 2 gốc và các biến thể ViHippo trên cùng một chỉ mục (`ViHippoRAG`).

Bốn cấu hình ablation (chỉ ở khâu truy xuất), giống bảng "Gỡ dần từng thành phần" của bản demo:

    hipporag2         bỏ nút văn bản, không giảm điểm, không kế thừa  (HippoRAG 2 gốc)
    vihippo-doc       + nút văn bản & cạnh quan hệ (sửa đổi > dẫn chiếu > căn cứ)
    vihippo           + giảm điểm đoạn đã bị sửa (cấu hình mặc định của ViHippo)
    vihippo-inherit   + đoạn sửa đổi kế thừa điểm của đoạn nó sửa

Thành phần thứ tư của đề cương (prompt tiếng Việt cho OpenIE/NER/bộ lọc) đổi chỉ mục chứ không đổi
đồ thị lúc truy vấn, nên ablation của nó cần lập chỉ mục thứ hai (xem README, mục Lộ trình).

Cần cài HippoRAG 2 (`third_party/HippoRAG`) và khoá Azure OpenAI; chưa chạy được trong CI.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class HippoVariant:
    name: str
    doc_layer: bool
    penalty: bool
    inherit: bool
    validity: str | None = None
    graph_mode: str = "full"


VARIANTS = {
    v.name: v
    for v in (
        HippoVariant("hipporag2-legacy", doc_layer=False, penalty=False, inherit=False),
        HippoVariant("hipporag2", doc_layer=False, penalty=False, inherit=False),
        HippoVariant("vihippo-doc", doc_layer=True, penalty=False, inherit=False),
        HippoVariant("vihippo-legacy", doc_layer=True, penalty=True, inherit=False),
        HippoVariant("vihippo", doc_layer=True, penalty=False, inherit=False, validity="configured"),
        HippoVariant("vihippo-no-structchunk", doc_layer=True, penalty=False, inherit=False, validity="configured"),
        HippoVariant("vihippo-no-rules", doc_layer=True, penalty=False, inherit=False,
                     validity="configured", graph_mode="no-rules"),
        HippoVariant("vihippo-uniform-weights", doc_layer=True, penalty=False, inherit=False,
                     validity="configured", graph_mode="uniform"),
        HippoVariant("vihippo-no-validity", doc_layer=True, penalty=False, inherit=False, validity="off"),
        HippoVariant("vihippo-inherit", doc_layer=True, penalty=True, inherit=True),
    )
}


class HippoRetriever:
    """Bọc một `ViHippoRAG` đã lập chỉ mục. Nhiều biến thể dùng chung engine (đồ thị được đổi tạm)."""

    def __init__(self, engine, variant: str):
        if variant not in VARIANTS:
            raise ValueError(f"unknown variant {variant!r}; choose from {sorted(VARIANTS)}")
        self.engine = engine
        self.variant = VARIANTS[variant]
        self.name = variant
        if not engine.ready_to_retrieve:
            engine.prepare_retrieval_objects()

    def _graph_without_doc_layer(self):
        cached = getattr(self.engine, "_vihippo_graph_no_docs", None)
        if cached is None:
            lo, hi = self.engine.doc_vertex_range
            cached = self.engine.graph.copy()
            cached.delete_vertices(list(range(lo, hi)))
            self.engine._vihippo_graph_no_docs = cached
        return cached

    def _graph_for_mode(self, mode):
        key = f"_vihippo_graph_{mode}"
        cached = getattr(self.engine, key, None)
        if cached is None:
            cached = self.engine.graph.copy()
            from ..corpus import RELATION_WEIGHTS

            relation_edges = [e.index for e in cached.es if e["edge_kind"] in RELATION_WEIGHTS]
            if mode == "no-rules":
                cached.delete_edges(relation_edges)
            else:
                for index in relation_edges:
                    cached.es[index]["weight"] = 1.0
            setattr(self.engine, key, cached)
        return cached

    def ranked_pids(self, question: str) -> list[tuple[str, float]]:
        eng, v = self.engine, self.variant
        full_graph, superseded = eng.graph, eng.superseded_idx
        try:
            if not v.doc_layer:
                eng.graph = self._graph_without_doc_layer()
            elif v.graph_mode != "full":
                eng.graph = self._graph_for_mode(v.graph_mode)
            eng.superseded_idx = superseded if v.penalty else set()
            question = eng.prepare_query(question)
            eng.get_query_embeddings([question])
            fact_scores = eng.get_fact_scores(question)
            top_idx, top_facts, _ = eng.rerank_facts(question, fact_scores)
            used_ppr = bool(top_facts or eng._query_refs)
            if top_facts:
                eng.graph_search_with_fact_entities(
                    question,
                    eng.global_config.linking_top_k,
                    fact_scores,
                    top_facts,
                    top_idx,
                    eng.global_config.passage_node_weight,
                )
                raw = eng._last_raw_doc_scores
            elif eng._query_refs:
                eng.run_ppr(np.zeros(eng.graph.vcount()), eng.global_config.damping)
                raw = eng._last_raw_doc_scores
            else:  # không còn bộ ba sau khi lọc: HippoRAG 2 rơi về truy xuất vector
                ids, scores = eng.dense_passage_retrieval(question)
                raw = np.zeros(len(eng.passage_node_keys))
                raw[ids] = scores
            if v.validity is not None:
                from .. import config as C
                from ..validity import apply_validity

                order = np.argsort(raw)[::-1]
                ranked = [(eng.key_to_pid[eng.passage_node_keys[i]], float(raw[i])) for i in order]
                if C.FUSE_DENSE and used_ppr:
                    from .base import reciprocal_rank_fusion

                    dense_ids, dense_scores = eng.dense_passage_retrieval(question)
                    dense = [(eng.key_to_pid[eng.passage_node_keys[i]], float(score))
                             for i, score in zip(dense_ids, dense_scores)]
                    ranked = reciprocal_rank_fusion([ranked, dense], C.RRF_K)
                mode = C.VALIDITY_MODE if v.validity == "configured" else v.validity
                return apply_validity(ranked, eng.corpus, mode, inherit=v.inherit)
            order, ordered_scores = eng.apply_validity(raw, inherit=v.inherit)
        finally:
            eng.graph, eng.superseded_idx = full_graph, superseded
        return [(eng.key_to_pid[eng.passage_node_keys[i]], float(s)) for i, s in zip(order, ordered_scores)]

    def retrieve(self, question: str, k: int) -> list[tuple[str, float]]:
        return self.ranked_pids(question)[:k]
