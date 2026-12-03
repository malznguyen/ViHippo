from vihippo.retrievers import BM25Retriever, HybridRetriever
from vihippo.retrievers.dense import DenseRetriever
from vihippo.text import tokenize

PASSAGES = {
    "p1": "Học viên phải đạt IELTS 5.5 để đạt chuẩn ngoại ngữ đầu ra.",
    "p2": "Hội đồng đánh giá đề án gồm 03 người.",
    "p3": "Học phí năm học 2026-2027 là 30 triệu đồng.",
}


def test_tokenize_keeps_document_numbers_and_decimals():
    assert "245/qđ-đhabc" in tokenize("Quyết định số 245/QĐ-ĐHABC")
    assert "5.5" in tokenize("IELTS 5.5.")


def test_tokenize_adds_bigrams():
    assert "ngoại ngữ" in tokenize("chuẩn ngoại ngữ", max_ngram=2)


def test_bm25_ranks_matching_passage_first():
    top = BM25Retriever(PASSAGES).retrieve("IELTS tối thiểu bao nhiêu?", 2)
    assert top[0][0] == "p1"


def test_bm25_returns_nothing_for_unknown_terms():
    assert BM25Retriever(PASSAGES).retrieve("xyzzy", 3) == []


class Fixed:
    def __init__(self, name, order):
        self.name, self.order = name, order

    def retrieve(self, question, k):
        return [(pid, 1.0 / (i + 1)) for i, pid in enumerate(self.order[:k])]


def test_hybrid_rrf_rewards_agreement():
    hybrid = HybridRetriever([Fixed("a", ["x", "y", "z"]), Fixed("b", ["y", "z", "x"])])
    assert [pid for pid, _ in hybrid.retrieve("q", 3)] == ["y", "x", "z"]


def test_dense_uses_injected_encoder():
    vocab = ["ielts", "hội", "phí"]

    def encode(texts):
        import numpy as np

        return np.array([[t.lower().count(w) for w in vocab] for t in texts], dtype=float)

    dense = DenseRetriever(PASSAGES, encode=encode)
    assert dense.retrieve("ielts", 1)[0][0] == "p1"


def test_rrf_is_shared_and_uses_ranks():
    from vihippo.retrievers.base import reciprocal_rank_fusion

    fused = reciprocal_rank_fusion([[('a', 100), ('b', 1)], [('b', 0.1), ('a', 0.0)]])
    assert [pid for pid, _ in fused] == ["a", "b"]
    assert fused[0][1] == fused[1][1]


def test_hippo_fuses_ppr_and_dense_only_after_ppr(monkeypatch):
    from types import SimpleNamespace

    import numpy as np

    from vihippo.retrievers.hippo import HippoRetriever

    class Engine:
        def __init__(self):
            self.ready_to_retrieve = True
            self.graph = object()
            self.superseded_idx = set()
            self.passage_node_keys = ["a", "b"]
            self.key_to_pid = {"a": "a", "b": "b"}
            self.corpus = SimpleNamespace(passages={p: SimpleNamespace(status="valid", superseded_by=None) for p in "ab"})
            self.global_config = SimpleNamespace(linking_top_k=1, passage_node_weight=0.05)
            self._query_refs = []
            self.has_facts = True

        def prepare_query(self, query):
            return query

        def get_query_embeddings(self, queries):
            pass

        def get_fact_scores(self, query):
            return np.array([1.0])

        def rerank_facts(self, query, scores):
            return ([0], [["a", "r", "b"]], None) if self.has_facts else ([], [], None)

        def graph_search_with_fact_entities(self, *args):
            self._last_raw_doc_scores = np.array([0.9, 0.1])

        def dense_passage_retrieval(self, query):
            return np.array([1, 0]), np.array([0.8, 0.2])

    monkeypatch.setattr("vihippo.config.FUSE_DENSE", True)
    engine = Engine()
    retriever = HippoRetriever(engine, "vihippo-no-validity")
    fused = retriever.ranked_pids("q")
    assert fused[0][1] == fused[1][1]
    assert [pid for pid, _ in HippoRetriever(engine, "vihippo-nofuse").ranked_pids("q")] == ["a", "b"]
    monkeypatch.setattr("vihippo.config.RRF_WEIGHT_DENSE", 0.0)
    assert [pid for pid, _ in retriever.ranked_pids("q")] == ["a", "b"]
    engine.has_facts = False
    assert retriever.ranked_pids("q") == [("b", 0.8), ("a", 0.2)]


def test_graph_ablations_preserve_fact_and_synonym_edges():
    from types import SimpleNamespace

    import pytest

    from vihippo.retrievers.hippo import HippoRetriever

    igraph = pytest.importorskip("igraph")
    graph = igraph.Graph(n=4, edges=[(0, 1), (1, 2), (2, 3), (0, 3)])
    graph.es["edge_kind"] = ["fact", "synonym", "thuoc_van_ban", "sua_doi"]
    graph.es["weight"] = [3.0, 0.9, 0.5, 3.0]
    engine = SimpleNamespace(graph=graph, ready_to_retrieve=True)
    retriever = HippoRetriever(engine, "vihippo-no-rules")
    reduced = retriever._graph_for_mode("no-rules")
    assert reduced.es["edge_kind"] == ["fact", "synonym", "thuoc_van_ban"]
    uniform = retriever._graph_for_mode("uniform")
    assert uniform.es["weight"] == [3.0, 0.9, 0.5, 1.0]
    assert graph.es["weight"] == [3.0, 0.9, 0.5, 3.0]


def test_uniform_weights_cover_every_relation_kind_without_mutating_original():
    from types import SimpleNamespace

    import pytest

    from vihippo.corpus import RELATION_WEIGHTS
    from vihippo.retrievers.hippo import HippoRetriever

    igraph = pytest.importorskip("igraph")
    kinds = list(RELATION_WEIGHTS)
    graph = igraph.Graph(n=len(kinds) + 2, edges=[(i, i + 1) for i in range(len(kinds) + 1)])
    graph.es["edge_kind"] = [*kinds, "fact"]
    original = [float(i + 2) for i in range(len(kinds))] + [0.75]
    graph.es["weight"] = original
    engine = SimpleNamespace(graph=graph, ready_to_retrieve=True)
    uniform = HippoRetriever(engine, "vihippo-uniform-weights")._graph_for_mode("uniform")
    assert uniform.es["weight"] == [1.0] * len(kinds) + [0.75]
    assert engine.graph.es["weight"] == original


def test_weighted_rrf():
    import pytest

    from vihippo.retrievers.base import reciprocal_rank_fusion

    rankings = [[("a", 1), ("b", 0)], [("b", 1), ("a", 0)]]
    assert reciprocal_rank_fusion(rankings) == reciprocal_rank_fusion(rankings, weights=[1, 1])
    assert reciprocal_rank_fusion(rankings, weights=[1, 0])[0][0] == "a"
    assert reciprocal_rank_fusion(rankings, weights=[1, 2])[0][0] == "b"
    for weights in ([1], [1, -1], [1, float("nan")]):
        with pytest.raises(ValueError):
            reciprocal_rank_fusion(rankings, weights=weights)


def test_hipporag1_normalizes_query_entities_before_embedding():
    import json
    from types import SimpleNamespace

    import numpy as np
    import pytest

    pytest.importorskip("hipporag")
    from vihippo.retrievers.hipporag1 import HippoRAG1Retriever

    seen = []

    def encode(texts, **kwargs):
        seen.extend(texts)
        return np.array([[1.0, 0.0]])

    eng = SimpleNamespace(
        prompt_template_manager=SimpleNamespace(render=lambda **kwargs: []),
        extraction_llm=SimpleNamespace(infer=lambda **kwargs: (json.dumps({"named_entities": ["100/QĐ-ĐHABC"]}), {}, True)),
        embedding_model=SimpleNamespace(batch_encode=encode),
        passage_node_keys=["p"], ent_node_to_chunk_ids={"entity": {"p"}}, key_to_pid={"p": "pid"},
    )
    retriever = HippoRAG1Retriever.__new__(HippoRAG1Retriever)
    retriever.engine = eng
    retriever.phrase_keys = ["entity"]
    retriever.phrase_embeddings = np.array([[1.0, 0.0]])
    retriever.phrase_graph = SimpleNamespace(personalized_pagerank=lambda **kwargs: [1.0])
    assert retriever.retrieve("q", 1)[0][0] == "pid"
    assert seen == ["100 qđ đhabc"]
