"""Hồi quy: hạng của gold pid trên kho demo phải khớp bảng "Hạng của đoạn cần tìm" trong README của bản demo.

Cần HippoRAG 2, bge-m3 và chỉ mục đã lập trong outputs/hipporag (chép từ bản demo thì không gọi lại LLM
để lập chỉ mục). Bỏ qua khi thiếu: chạy bằng `pytest -m hippo`.
"""
import importlib.util
import os

import pytest

from vihippo import config as C

pytestmark = [
    pytest.mark.hippo,
    pytest.mark.skipif(os.getenv("VIHIPPO_EMBEDDING_PROVIDER", "azure") != "local",
                       reason="BGE-M3 regression requires VIHIPPO_EMBEDDING_PROVIDER=local"),
    pytest.mark.skipif(importlib.util.find_spec("hipporag") is None, reason="HippoRAG 2 not installed"),
    pytest.mark.skipif(not (C.ROOT / ".env").exists() and "AZURE_OPENAI_API_KEY" not in os.environ,
                       reason="Azure OpenAI is not configured"),
]

Q1 = "Hồ sơ bảo vệ đợt tháng 1/2027 phải nộp chậm nhất bao lâu trước ngày hội đồng họp?"
Q2 = "Hội đồng đánh giá đề án gồm mấy thành viên?"
Q3 = "Học viên cao học cần đạt IELTS tối thiểu bao nhiêu để đạt chuẩn ngoại ngữ đầu ra?"

# (câu hỏi, pid): hạng với hipporag2, vihippo-doc, vihippo, vihippo-inherit
EXPECTED = {
    (Q1, "245/QĐ-ĐHABC#Đ1.K1"): (3, 4, 4, 2),
    (Q1, "58/TB-ĐHABC#M3"): (4, 3, 3, 4),
    (Q1, "Quy chế|Đào tạo trình độ thạc sĩ#Đ1.K3"): (16, 16, 16, 16),
    (Q2, "245/QĐ-ĐHABC#Đ1.K2"): (2, 3, 3, 1),
    (Q3, "12/HD-ĐHABC#M2"): (3, 3, 3, 3),
}
VARIANTS = ("hipporag2-legacy", "vihippo-doc", "vihippo-legacy", "vihippo-inherit")


@pytest.fixture(scope="module")
def retrievers():
    from vihippo.corpus import load_corpus
    from vihippo.eval.runner import build_retrievers

    C.load_env()
    corpus = load_corpus(C.DEMO_CORPUS_DIR, reference_date=C.REFERENCE_DATE)
    return build_retrievers(list(VARIANTS), corpus)


@pytest.mark.parametrize("question,pid", list(EXPECTED))
def test_gold_rank_matches_demo(retrievers, question, pid):
    got = []
    for name in VARIANTS:
        ranked = [p for p, _ in retrievers[name].ranked_pids(question)]
        got.append(ranked.index(pid) + 1)
    assert tuple(got) == EXPECTED[(question, pid)]


def test_explain_matches_retriever_for_all_legacy_variants(retrievers):
    for name, retriever in retrievers.items():
        result = retriever.retrieve(Q1, 5)
        explained = retriever.engine.explain(Q1, top_k=5, variant=name)
        assert [(p["pid"], p["score"]) for p in explained["passages"]] == result


def test_explain_matches_new_variants_when_indexes_exist():
    from vihippo.corpus import load_corpus
    from vihippo.eval.runner import build_retrievers

    profiles = ("orig/corpus-v2", "v2/idempotent-v1/corpus-v2", "v2-fixed/sentence-v1/corpus-v2")
    if any(not list((C.OUTPUT_DIR / profile).rglob("openie_state.json")) for profile in profiles):
        pytest.skip("new profile indexes are not present")
    C.load_env()
    corpus = load_corpus(C.DEMO_CORPUS_DIR, reference_date=C.REFERENCE_DATE)
    names = ["hipporag2", "vihippo", "vihippo-no-structchunk", "vihippo-no-rules",
             "vihippo-uniform-weights", "vihippo-no-validity"]
    built = build_retrievers(names, corpus)
    for name, retriever in built.items():
        expected = retriever.retrieve(Q1, 5)
        engine = retriever.base.engine if name == "vihippo-no-structchunk" else retriever.engine
        explained = engine.explain(Q1, top_k=5, variant=name)
        assert [(p["pid"], p["score"]) for p in explained["passages"]] == expected


def test_uniform_weights_change_demo_ppr():
    import numpy as np

    from vihippo.corpus import load_corpus
    from vihippo.eval.runner import build_retrievers
    from vihippo.retrievers.hippo import retrieve_pipeline

    if not list((C.OUTPUT_DIR / "v2/idempotent-v1/corpus-v2").glob("*/openie_state.json")):
        pytest.skip("v2 index is not present")
    C.load_env()
    corpus = load_corpus(C.DEMO_CORPUS_DIR, reference_date=C.REFERENCE_DATE)
    engine = build_retrievers(["vihippo"], corpus)["vihippo"].engine
    original = list(engine.graph.es["weight"])
    normal = retrieve_pipeline(engine, Q1, "vihippo")
    uniform = retrieve_pipeline(engine, Q1, "vihippo-uniform-weights")
    assert np.max(np.abs(np.asarray(normal.ppr_vector) - np.asarray(uniform.ppr_vector))) > 1e-12
    assert engine.graph.es["weight"] == original
