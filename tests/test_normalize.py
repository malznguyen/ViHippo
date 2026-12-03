from pathlib import Path

from vihippo.corpus import load_corpus
from vihippo.normalize import DocRef, find_doc_refs, normalize


def test_normalize_entities():
    for s in ("Quyết định số 245/QĐ-ĐHABC", "QĐ 245/QĐ-ĐHABC", "quyết định 245/qđ-đhabc"):
        assert normalize(s) == "245/QĐ-ĐHABC"
    assert normalize("khoản 2 Điều 5") == normalize("Điều 5 khoản 2") == "Điều 5 Khoản 2"
    for s in ("ngày 5 tháng 3 năm 2020", "05/3/2020", "5-3-2020"):
        assert normalize(s) == "05/03/2020"
    assert normalize("03 thành viên") == "3 thành viên"
    assert normalize("03/QĐ-ĐHABC") == "03/QĐ-ĐHABC"


def test_doc_references():
    corpus = load_corpus(Path(__file__).parent / "fixtures" / "relations", reference_date="2024-01-01")
    assert find_doc_refs("khoản 1 Điều 1 của Quyết định số 1/qđ-đhxyz", corpus) == [
        DocRef("1/QĐ-ĐHXYZ", 1, 1)]
    assert find_doc_refs("Quy chế Đào tạo số 8 quy định gì?", corpus) == [DocRef("Quy chế|Đào tạo số 8")]
    assert normalize("Quy chế Đào tạo số 8", corpus) == corpus.docs["Quy chế|Đào tạo số 8"].short
    assert find_doc_refs("hồ sơ là gì?", corpus) == []


def test_openie_and_seed_hooks_without_llm():
    import importlib.util
    from types import SimpleNamespace

    import numpy as np
    import pytest

    if importlib.util.find_spec("hipporag") is None:
        pytest.skip("HippoRAG not installed")
    from vihippo.engine import ViHippoRAG

    corpus = load_corpus(Path(__file__).parent / "fixtures" / "relations", reference_date="2024-01-01")
    engine = object.__new__(ViHippoRAG)
    engine.corpus = corpus
    engine.normalize_entities = True
    rows = [{"extracted_entities": ["QĐ 1/qđ-đhxyz"],
             "extracted_triples": [["QĐ 1/qđ-đhxyz", "quy định", "03 thành viên"]]}]
    engine._normalize_openie_rows(rows)
    assert rows[0]["extracted_entities"] == ["1/QĐ-ĐHXYZ"]
    assert rows[0]["extracted_triples"] == [["1/QĐ-ĐHXYZ", "quy định", "3 thành viên"]]
    query = engine.prepare_query("Khoản 1 Điều 1 của Quyết định số 1/qđ-đhxyz")
    assert query == "Điều 1 Khoản 1 của 1/QĐ-ĐHXYZ"

    class Vertex(dict):
        def __init__(self, name, index):
            super().__init__(name=name)
            self.index = index

    vertices = [Vertex("entity-1", 0), Vertex("doc::1/QĐ-ĐHXYZ", 1), Vertex("chunk-1", 2)]
    engine.graph = SimpleNamespace(vs=vertices, vcount=lambda: len(vertices))
    engine.entity_node_idxs = [0]
    engine.pid_to_key = {"1/QĐ-ĐHXYZ#Đ1.K1": "chunk-1"}
    assert engine._add_doc_seeds(np.array([0.7, 0.0, 0.0])).tolist() == [0.7, 0.7, 0.7]
    assert engine._add_doc_seeds(np.zeros(3)).tolist() == [0.0, 1.0, 1.0]


def test_normalization_of_attached_short_names_is_idempotent():
    corpus = load_corpus(Path(__file__).parent / "fixtures" / "relations", reference_date="2024-01-01")
    doc = corpus.docs["Quy chế|Đào tạo số 8"]
    short = doc.short
    assert normalize(short, corpus) == short
    once = normalize("Quy chế Đào tạo số 8", corpus)
    assert once == short
    assert normalize(once, corpus) == once
def test_openie_normalization_memoizes_repeated_phrases(monkeypatch):
    from vihippo import engine as engine_module

    calls = []

    def fake_normalize(value, corpus):
        calls.append((value, corpus))
        return value.upper()

    monkeypatch.setattr(engine_module, "normalize", fake_normalize)
    engine = engine_module.ViHippoRAG.__new__(engine_module.ViHippoRAG)
    engine.normalize_entities = True
    engine.corpus = object()
    rows = [{"extracted_entities": ["a", "a"], "extracted_triples": [["a", "rel", "b"], ["b", "rel", "a"]]}]
    assert engine._normalize_openie_rows(rows) == [{"extracted_entities": ["A", "A"],
                                                    "extracted_triples": [["A", "rel", "B"], ["B", "rel", "A"]]}]
    assert [value for value, _ in calls] == ["a", "b"]
