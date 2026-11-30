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
