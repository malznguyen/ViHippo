from types import SimpleNamespace

import pytest

from scripts.qgen.anchors import evidence_pids, location_pids, map_anchors


def test_evidence_normalizes_whitespace_and_unicode():
    doc = SimpleNamespace(passages=["p"])
    passages = {"p": SimpleNamespace(text="Ban hành\n  quyết định này")}
    assert evidence_pids("Ban hành quyết định", doc, passages) == ["p"]


def test_locations_do_not_guess_clauses():
    passages = {"a": SimpleNamespace(dieu=2, khoan=1), "b": SimpleNamespace(dieu=2, khoan=2)}
    doc = SimpleNamespace(passages=["a", "b"])
    assert location_pids("Điều 2 khoản 1", doc, passages) == ["a"]
    assert location_pids("điểm b khoản 1 Điều 2", doc, passages) == ["a"]
    assert location_pids("khoản 1, Điều 2", doc, passages) == ["a"]
    assert location_pids("khoản 1 và khoản 2 Điều 2", doc, passages) == ["a", "b"]
    assert location_pids("Điều 2 khoản 1, 2", doc, passages) == ["a", "b"]
    assert location_pids("Điều 2", doc, passages) == ["a", "b"]
    assert location_pids("một số điều", doc, passages) == []
    assert location_pids("phần căn cứ", doc, passages) == []
    assert location_pids("Điều 2 khoản 3", doc, passages) == []


def test_mapping_uses_keys_and_rejects_missing_files():
    doc = SimpleNamespace(file="g__a.txt", passages=["a"])
    corpus = SimpleNamespace(docs={"x": doc}, passages={"a": SimpleNamespace(dieu=2, khoan=1)})
    manifest = [{"doc_key": "x", "txt_path": "data/corpus/g/a.txt"}]
    graph = [{"src_doc_key": "x", "src_loc": "Điều 2 khoản 1", "dst_loc": "tiêu đề"}]
    relations, documents = map_anchors(corpus, manifest, graph)
    assert relations[0]["src_pids"] == ["a"]
    assert relations[0]["dst_pids"] == []
    assert documents == {"x": ["a"]}
    with pytest.raises(ValueError):
        map_anchors(corpus, [{"doc_key": "bad", "txt_path": "g/b.txt"}], [])
