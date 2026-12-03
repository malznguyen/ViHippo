from types import SimpleNamespace

import pytest

from vihippo.fixed_reuse import chunk_key, inherit_openie, reuse_phrase_edges


def test_overlap_union_and_deduplicate():
    corpus = SimpleNamespace(passages={"p1": SimpleNamespace(content="old one"),
                                       "p2": SimpleNamespace(content="old two")})
    fixed = SimpleNamespace(passages={"c1": SimpleNamespace(pid="c1", content="chunk A"),
                                      "c2": SimpleNamespace(pid="c2", content="chunk B")},
                            chunk_to_pids={"c1": ["p1", "p2"], "c2": ["p2"]})
    source = [{"idx": chunk_key("old one"), "extracted_entities": ["A"],
               "extracted_triples": [["A", "rel", "B"]]},
              {"idx": chunk_key("old two"), "extracted_entities": ["B"],
               "extracted_triples": [["A", "rel", "B"], ["B", "rel", "C"]]}]
    rows = inherit_openie(corpus, fixed, source)
    assert rows[0]["extracted_entities"] == ["A", "B"]
    assert rows[0]["extracted_triples"] == [["A", "rel", "B"], ["B", "rel", "C"]]
    assert rows[1]["extracted_entities"] == ["B"]
    fixed.chunk_to_pids = {"c1": ["p1"], "c2": []}
    with pytest.raises(ValueError, match="do not overlap"):
        inherit_openie(corpus, fixed, source)


def test_phrase_edges_are_preserved():
    igraph = pytest.importorskip("igraph")
    source = igraph.Graph(n=3, edges=[(0, 1), (0, 2)])
    source.vs["name"] = ["entity-a", "entity-b", "chunk-old"]
    source.es["weight"] = [3.0, 1.0]
    source.es["edge_kind"] = ["fact", "passage"]
    target = igraph.Graph(n=3, edges=[(0, 1), (1, 2)])
    target.vs["name"] = ["entity-a", "entity-b", "chunk-new"]
    target.es["weight"] = [7.0, 1.0]
    target.es["edge_kind"] = ["fact", "passage"]
    reuse_phrase_edges(source, target)
    edges = {(target.vs[e.source]["name"], target.vs[e.target]["name"]): e["weight"] for e in target.es}
    assert edges[("entity-a", "entity-b")] == 3.0
    assert edges[("entity-b", "chunk-new")] == 1.0
