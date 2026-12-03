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
    fuse_dense: bool = True


VARIANTS = {
    v.name: v
    for v in (
        HippoVariant("hipporag2-legacy", doc_layer=False, penalty=False, inherit=False),
        HippoVariant("hipporag2", doc_layer=False, penalty=False, inherit=False),
        HippoVariant("vihippo-doc", doc_layer=True, penalty=False, inherit=False),
        HippoVariant("vihippo-legacy", doc_layer=True, penalty=True, inherit=False),
        HippoVariant("vihippo", doc_layer=True, penalty=False, inherit=False, validity="configured"),
        HippoVariant("vihippo-nofuse", doc_layer=True, penalty=False, inherit=False, validity="configured",
                     fuse_dense=False),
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
        return retrieve_pipeline(self.engine, question, self.variant, graphs=self).ranking

    def retrieve(self, question: str, k: int) -> list[tuple[str, float]]:
        return self.ranked_pids(question)[:k]


@dataclass
class PipelineResult:
    question: str
    normalized_query: str
    variant: str
    doc_refs: list[dict]
    seeds: list[dict]
    kept: list
    ppr_ranking: list[tuple[str, float]]
    vector_ranking: list[tuple[str, float]]
    fused_ranking: list[tuple[str, float]]
    ranking: list[tuple[str, float]]
    statuses: dict[str, str]
    fallback: str | None
    ppr_vector: list[float]
    time_scope: object


def retrieve_pipeline(engine, question, variant, graphs=None) -> PipelineResult:
    """Một luồng duy nhất cho truy xuất và giải thích, khôi phục đồ thị kể cả khi có lỗi."""
    from .. import config as C
    from ..temporal import TimeScope, detect_time_scope
    from ..validity import apply_validity, statuses_for_scope
    from .base import reciprocal_rank_fusion

    v = VARIANTS[variant] if isinstance(variant, str) else variant
    scope = (detect_time_scope(question) if C.TEMPORAL_SCOPE and v.validity not in (None, "off")
             else TimeScope("current"))
    graphs = graphs or HippoRetriever(engine, v.name)
    eng = engine
    if not eng.ready_to_retrieve:
        eng.prepare_retrieval_objects()
    full_graph, superseded = eng.graph, eng.superseded_idx
    try:
        if not v.doc_layer:
            eng.graph = graphs._graph_without_doc_layer()
        elif v.graph_mode != "full":
            eng.graph = graphs._graph_for_mode(v.graph_mode)
        eng.superseded_idx = superseded if v.penalty else set()
        normalized = eng.prepare_query(question)
        refs = [vars(ref).copy() for ref in eng._query_refs]
        eng.get_query_embeddings([normalized])
        fact_scores = eng.get_fact_scores(normalized)
        top_idx, top_facts, _ = eng.rerank_facts(normalized, fact_scores)
        used_ppr = bool(top_facts or eng._query_refs)
        fallback = None
        if top_facts:
            eng.graph_search_with_fact_entities(normalized, eng.global_config.linking_top_k, fact_scores,
                                                top_facts, top_idx, eng.global_config.passage_node_weight)
            raw = eng._last_raw_doc_scores
        elif eng._query_refs:
            fallback = "ppr_doc_refs"
            eng.run_ppr(np.zeros(eng.graph.vcount()), eng.global_config.damping)
            raw = eng._last_raw_doc_scores
        else:
            fallback = "dense"
            ids, scores = eng.dense_passage_retrieval(normalized)
            raw = np.zeros(len(eng.passage_node_keys))
            raw[ids] = scores
        def pid_for(index):
            return eng.key_to_pid[eng.passage_node_keys[index]]
        vector_ids, vector_scores = eng.dense_passage_retrieval(normalized)
        dense = [(pid_for(i), float(score)) for i, score in zip(vector_ids, vector_scores)]
        order = np.argsort(raw)[::-1]
        ranked = [(pid_for(i), float(raw[i])) for i in order]
        ppr_ranking = list(ranked) if used_ppr else []
        fused = (reciprocal_rank_fusion([ranked, dense], C.RRF_K, weights=[1.0, C.RRF_WEIGHT_DENSE])
                 if v.validity is not None and v.fuse_dense and C.FUSE_DENSE and used_ppr else list(ranked))
        if v.validity is not None:
            mode = C.VALIDITY_MODE if v.validity == "configured" else v.validity
            final = apply_validity(fused, eng.corpus, mode, inherit=v.inherit, time_scope=scope)
        else:
            legacy_order, legacy_scores = eng.apply_validity(raw, inherit=v.inherit)
            final = [(pid_for(i), float(score)) for i, score in zip(legacy_order, legacy_scores)]
        statuses = statuses_for_scope(eng.corpus, scope)
        seeds = []
        reset = getattr(eng, "_last_reset", None) if used_ppr else None
        if reset is not None and hasattr(eng, "_node_info"):
            for idx in np.flatnonzero(reset > 0):
                info = eng._node_info(int(idx))
                info["weight"] = float(reset[idx])
                seeds.append(info)
            seeds.sort(key=lambda seed: -seed["weight"])
        ppr = getattr(eng, "_last_ppr", None) if used_ppr else None
        return PipelineResult(question, normalized, v.name, refs, seeds, [list(f) for f in top_facts],
                              ppr_ranking, dense, fused, final, statuses, fallback,
                              [] if ppr is None else np.asarray(ppr, dtype=float).tolist(), scope)
    finally:
        eng.graph, eng.superseded_idx = full_graph, superseded
