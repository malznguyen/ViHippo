from types import SimpleNamespace

from scripts.qgen.supplement import paths


def test_reverse_amendment_requires_shared_affected_passage():
    manifest = [{"doc_key": key, "role": "member"} for key in ("a", "b", "c")]
    first = {"src_doc_key": "a", "dst_doc_key": "b", "kind": "dan_chieu",
             "src_pids": ["a1"], "dst_pids": ["b1"]}
    amendment = {"src_doc_key": "c", "dst_doc_key": "b", "kind": "sua_doi",
                 "src_pids": ["c1"], "dst_pids": ["b1"]}
    anchors = {"relations": [first, amendment], "documents": {"a": ["a1"], "b": ["b1"], "c": ["c1"]}}
    found = paths(anchors, manifest, SimpleNamespace(passages={}))
    assert len(found) == 1
    assert found[0]["pids"] == ["a1", "b1", "c1"]
    amendment["dst_pids"] = ["other"]
    assert paths(anchors, manifest, SimpleNamespace(passages={})) == []
