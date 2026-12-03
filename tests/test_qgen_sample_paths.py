from types import SimpleNamespace

from scripts.qgen.sample_paths import candidates


def test_amendment_can_use_source_without_internal_target():
    corpus = SimpleNamespace(passages={"p": SimpleNamespace(text="thay đổi", dieu_title="")})
    manifest = [{"doc_key": "source", "role": "member", "group_id": "group"}]
    anchors = {"documents": {"source": ["p"]}, "relations": [{"kind": "sua_doi", "src_doc_key": "source",
               "dst_doc_key": None, "src_pids": ["p"], "dst_pids": [], "effective_from": "2026-01-01"}]}
    pool = candidates(corpus, anchors, manifest)
    assert pool["amended"][0]["pids"] == ["p"]
    assert not pool["historical"]
