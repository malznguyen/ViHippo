from types import SimpleNamespace

from scripts.qgen.auto_check import check


def test_checks_normalized_answer_and_gold_scope():
    corpus = SimpleNamespace(passages={"a": SimpleNamespace(text="Thời hạn 03 ngày", content="Thời hạn 03 ngày")})
    seed = {"qtype": "single", "hops": 1, "pids": ["a"]}
    draft = {"qtype": "single", "hops": 1, "question": "Thời hạn bao lâu?", "answers": ["3 ngày"],
             "gold_pids": ["a"]}
    assert check({"seed_id": "s1", "seed": seed, "draft": draft}, corpus, None)["flags"] == []
    draft["answers"] = ["5 ngày"]
    assert "answer_not_in_gold" in check({"seed_id": "s1", "seed": seed, "draft": draft}, corpus, None)["flags"]


def test_unanswerable_absence_label_is_not_a_predicted_answer():
    corpus = SimpleNamespace(passages={"a": SimpleNamespace(content="Không có thông tin về lệ phí.")})
    bm25 = SimpleNamespace(retrieve=lambda question, k: [("a", 1.0)])
    seed = {"qtype": "unanswerable", "hops": 1, "pids": ["a"]}
    draft = {"qtype": "unanswerable", "hops": 1, "question": "Lệ phí là bao nhiêu?",
             "answers": ["KHÔNG CÓ THÔNG TIN"], "gold_pids": [], "search_terms": ["lệ phí", "thông tin"]}
    result = check({"seed_id": "b1", "seed": seed, "draft": draft}, corpus, bm25)
    assert result["flags"] == []
    assert result["bm25_top20"] == ["a"]
    assert result["keyword_hits"]["lệ phí"] == ["a"]
    draft["answers"] = ["lệ phí"]
    assert "answer_exists_in_corpus" in check({"seed_id": "b1", "seed": seed, "draft": draft}, corpus, bm25)["flags"]
