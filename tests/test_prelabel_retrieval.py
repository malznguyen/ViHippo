import json

import pytest

from scripts.prelabel_retrieval import (
    draft_questions,
    estimate_budget,
    latency_summary,
    prepare_output,
    require_finished_index,
    run_questions,
)


def test_prelabel_discards_gold_and_never_scores(tmp_path, monkeypatch):
    graph = [{"seed_id": f"g{i}", "draft": {"question": f"query {i}", "answers": ["secret"],
                                                 "gold_pids": ["gold"]}} for i in range(222)]
    manual = [{"id": f"m{i}", "question": f"manual {i}", "gold_pids": ["gold"], "split": "test"}
              for i in range(50)]
    questions = draft_questions(graph, manual)
    assert all(set(q) == {"id", "question", "source"} for q in questions)
    assert len(questions) == 272
    prepare_output(tmp_path, questions)

    def forbidden(*_args, **_kwargs):
        raise AssertionError("must never compute gold metrics")

    monkeypatch.setattr("vihippo.eval.runner.retrieval_scores", forbidden)
    monkeypatch.setattr("vihippo.eval.runner.gold_ranks", forbidden)

    class Fake:
        calls = 0

        def retrieve(self, query, k):
            self.calls += 1
            assert query and k == 20
            return [("p1", 1.0), ("p2", 0.5)]

    fake = Fake()
    assert run_questions(questions, {"bm25": fake}, tmp_path) == []
    assert fake.calls == 272
    assert run_questions(questions, {"bm25": fake}, tmp_path) == []
    assert fake.calls == 272  # resumable without duplicate work
    rows = [json.loads(line) for line in (tmp_path / "ranks.jsonl").read_text(encoding="utf-8").splitlines()]
    assert all(set(r) == {"method", "id", "top", "elapsed_ms"} for r in rows)
    assert latency_summary(tmp_path)["bm25"]["n"] == 272
    assert not (tmp_path / "summary.json").exists()
    assert "gold" not in (tmp_path / "draft_questions.jsonl").read_text(encoding="utf-8")
    with pytest.raises(ValueError, match="snapshot changed"):
        prepare_output(tmp_path, list(reversed(questions)))


def test_prelabel_records_errors_and_continues(tmp_path):
    class Fake:
        def retrieve(self, query, k):
            if query == "bad":
                raise RuntimeError("unavailable")
            return [("p", 1)]

    errors = run_questions([{"id": "a", "question": "bad"}, {"id": "b", "question": "good"}],
                           {"dense": Fake()}, tmp_path)
    assert len(errors) == 1 and errors[0]["id"] == "a"
    assert latency_summary(tmp_path)["dense"]["n"] == 1


def test_latency_percentiles_without_relevance_metrics(tmp_path):
    rows = [{"method": "bm25", "elapsed_ms": value} for value in range(1, 11)]
    (tmp_path / "ranks.jsonl").write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
    assert latency_summary(tmp_path)["bm25"] == {"n": 10, "median_ms": 5.5, "p90_ms": 9.1}


def test_index_must_finish_on_latest_attempt(tmp_path):
    log = tmp_path / "index-real-v2.log"
    log.write_text("Starting v2, workers=24\nProcess exit: 0\nStarting v2, workers=24\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="not finished"):
        require_finished_index("v2", tmp_path)
    with log.open("a", encoding="utf-8") as stream:
        stream.write("Process exit: 0\n")
    require_finished_index("v2", tmp_path)


def test_budget_blocks_high_cost_groups_without_assuming_cache_hits():
    class Cache:
        batch_size = 16

        def missing(self, texts):
            return list(dict.fromkeys(texts))

    questions = [{"question": f"câu {i}"} for i in range(272)]
    baseline = estimate_budget("baseline", questions, {}, Cache())
    orig = estimate_budget("orig", questions, {}, Cache())
    assert baseline["llm_calls_upper_estimate"] == 0 and baseline["estimated_usd"] < 3
    assert orig["llm_calls_upper_estimate"] == 544 and orig["estimated_usd"] > 3
