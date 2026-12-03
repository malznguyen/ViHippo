from types import SimpleNamespace

import pytest

from scripts.evaluate_test_retrieval import BASELINES, VIHIPPO, evaluate, paired_bootstrap


def test_paired_bootstrap_known_constant_difference_and_reproducible():
    result = paired_bootstrap([1, 1, 1], [0, 0, 0], iterations=200)
    assert result["difference"] == 1 and result["ci95"] == [1, 1]
    assert result == paired_bootstrap([1, 1, 1], [0, 0, 0], iterations=200)
    with pytest.raises(ValueError):
        paired_bootstrap([], [])


def test_test_report_ignores_dev_and_unanswerable():
    questions = [SimpleNamespace(id="test", split="test", gold_pids=["gold"], source="graph", qtype="single", hops=1),
                 SimpleNamespace(id="dev", split="dev", gold_pids=["gold"], source="graph", qtype="single", hops=1),
                 SimpleNamespace(id="unanswerable", split="test", gold_pids=[], source="graph", qtype="unanswerable", hops=1)]
    rankings = {(method, "test"): ["gold"] for method in BASELINES + VIHIPPO}
    summary, bootstrap, per_question = evaluate(questions, rankings, set())
    assert summary["vihippo"]["all"]["n"] == 1
    assert summary["vihippo"]["all"]["recall@5"] == 1
    assert set(per_question["vihippo"]) == {"test"}
    assert bootstrap["bm25"]["ndcg@10"]["n"] == 1
