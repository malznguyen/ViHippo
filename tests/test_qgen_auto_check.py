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
