from types import SimpleNamespace

from scripts.tune_dev import grid_search
from vihippo import config


def test_grid_scores_only_dev_and_restores_defaults():
    original = (config.RRF_WEIGHT_DENSE, config.VALIDITY_MODE, config.DOC_SEED_WEIGHT)
    questions = [SimpleNamespace(split="dev", question="dev", gold_pids=["gold"]),
                 SimpleNamespace(split="test", question="NEVER", gold_pids=["gold"])]

    class Retriever:
        calls = 0

        def retrieve(self, question, k):
            assert question == "dev" and k == 20
            self.calls += 1
            return [("gold", 1.0)]

    retriever = Retriever()
    rows, best = grid_search(questions, retriever, expected_dev=1)
    assert len(rows) == 12 and retriever.calls == 12
    assert best["ndcg@10"] == 1 and best["recall@5"] == 1
    assert (config.RRF_WEIGHT_DENSE, config.VALIDITY_MODE, config.DOC_SEED_WEIGHT) == original
