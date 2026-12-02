import numpy as np
import pytest

from vihippo.retrievers.hippo import VARIANTS, HippoRetriever


def test_explain_and_retriever_share_all_variants():
    igraph = pytest.importorskip("igraph")
    pytest.importorskip("hipporag")
    from types import SimpleNamespace

    from vihippo.engine import ViHippoRAG

    graph = igraph.Graph(n=4, edges=[(0, 1), (0, 2), (1, 3), (2, 3)])
    graph.vs["name"] = ["entity-a", "chunk-a", "chunk-b", "doc::d"]
    graph.es["edge_kind"] = ["fact", "fact", "sua_doi", "thuoc_van_ban"]
    graph.es["weight"] = [1.0, 1.0, 3.0, 0.5]

    class Fake:
        def __init__(self):
            self.graph = graph.copy()
            self.ready_to_retrieve = True
            self.superseded_idx = {0}
            self.doc_vertex_range = (3, 4)
            self.passage_node_keys = ["chunk-a", "chunk-b"]
            self.key_to_pid = {"chunk-a": "a", "chunk-b": "b"}
            self.corpus = SimpleNamespace(passages={
                "a": SimpleNamespace(status="amended", superseded_by="b", citation="A"),
                "b": SimpleNamespace(status="valid", superseded_by=None, citation="B")})
            self.global_config = SimpleNamespace(linking_top_k=1, passage_node_weight=0.05, damping=0.5)
            self.profile = "v2"
            self._query_refs = []

        def prepare_query(self, q):
            return q

        def get_query_embeddings(self, queries):
            pass

        def get_fact_scores(self, q):
            return np.array([1.0])

        def rerank_facts(self, q, scores):
            return [0], [["a", "r", "b"]], None

        def dense_passage_retrieval(self, q):
            return np.array([1, 0]), np.array([0.8, 0.2])

        def graph_search_with_fact_entities(self, *args):
            reset = [1, 0, 0] + ([0] if self.graph.vcount() == 4 else [])
            self._last_reset = np.array(reset)
            self._last_ppr = np.array(self.graph.personalized_pagerank(reset=reset, directed=False,
                                                                         damping=0.5, weights="weight"))
            self._last_raw_doc_scores = self._last_ppr[[1, 2]]

        def apply_validity(self, raw, inherit=False):
            scores = raw.copy()
            for index in self.superseded_idx:
                scores[index] *= 0.5
            if inherit:
                scores[1] = max(scores[1], raw[0])
            order = np.argsort(scores)[::-1]
            return order, scores[order]

        def _node_info(self, index):
            return {"name": self.graph.vs[index]["name"], "type": "test"}

    for variant in VARIANTS:
        engine = Fake()
        retriever = HippoRetriever(engine, variant)
        expected = retriever.retrieve("question", 2)
        explained = ViHippoRAG.explain(engine, "question", top_k=2, variant=variant)
        assert [(r["pid"], r["score"]) for r in explained["passages"]] == expected
        assert engine.graph.es["weight"] == [1.0, 1.0, 3.0, 0.5]

    import json
    from pathlib import Path

    from vihippo.corpus import load_corpus
    from vihippo.retrievers.hippo import retrieve_pipeline

    engine = Fake()
    engine.corpus = load_corpus(Path(__file__).parent / "fixtures" / "relations", reference_date="2026-06-01")
    old, new = "1/QĐ-ĐHXYZ#Đ1.K1", "2/QĐ-ĐHXYZ#Đ1.K1"
    engine.key_to_pid = {"chunk-a": old, "chunk-b": new}
    question = "Trước ngày 01/01/2025 quy định thế nào?"
    result = retrieve_pipeline(engine, question, "vihippo")
    assert result.time_scope.kind == "as_of"
    assert result.statuses[old] == "valid" and result.statuses[new] == "not_yet"
    assert result.ranking[0][0] == old
    trace = ViHippoRAG.explain(engine, question, top_k=2, variant="vihippo")
    assert trace["time_scope"]["as_of"] == "2024-12-31"
    assert trace["passages"][0]["status"] == "valid"
    json.dumps(trace)
    no_validity = retrieve_pipeline(engine, question, "vihippo-no-validity")
    assert no_validity.time_scope.kind == "current"
    assert no_validity.statuses[old] == "doc_expired"
