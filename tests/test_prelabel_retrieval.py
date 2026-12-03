import json
from types import SimpleNamespace

import pytest

from scripts.prelabel_retrieval import (
    draft_questions,
    estimate_budget,
    latency_summary,
    prepare_output,
    record_filter_usage,
    require_finished_index,
    require_fixed_filter_cache,
    run_questions,
    run_v2_shared,
    share_v2_filter_cache,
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


def test_baseline_budget_counts_sequential_query_embedding_requests():
    class Cache:
        batch_size = 16

        def missing(self, texts):
            return list(dict.fromkeys(texts))

    passages = {str(i): SimpleNamespace(content=f"passage {i}") for i in range(32)}
    questions = [{"question": "question one"}, {"question": "question two"}]
    estimate = estimate_budget("baseline", questions, passages, Cache())
    assert estimate["embedding_calls_estimate"] == 4  # two batches of passages and two separate queries


def test_fixed_filter_uses_v2_cache_and_usage_preserves_reasoning(tmp_path):
    source = tmp_path / "v2" / "idempotent-v1" / "corpus-v2" / "llm_cache" / "cache.sqlite"
    source.parent.mkdir(parents=True)
    source.touch()
    target = tmp_path / "v2-fixed-reuse" / "sentence-v1" / "corpus-v2" / "llm_cache" / "cache.sqlite"
    llm = SimpleNamespace(cache_file_name=str(target))
    llm_filter = SimpleNamespace(llm_infer_fn=lambda **_: ("answer", {
        "prompt_tokens": 100, "completion_tokens": 30, "reasoning_tokens": 20, "total_tokens": 130}, True))
    engine = SimpleNamespace(profile="v2-fixed-reuse", extraction_llm=llm, rerank_filter=llm_filter)
    retrievers = {"fixed": SimpleNamespace(base=SimpleNamespace(engine=engine))}
    share_v2_filter_cache(retrievers)
    assert llm.cache_file_name == str(source)
    record_filter_usage(retrievers, tmp_path / "usage.jsonl")
    assert llm_filter.llm_infer_fn(messages=[])[2] is True
    row = json.loads((tmp_path / "usage.jsonl").read_text(encoding="utf-8"))
    assert row["cache_hit"] and row["completion_tokens"] == 30 and row["reasoning_tokens"] == 20


def test_fixed_filter_cache_miss_cannot_call_provider(tmp_path):
    from hipporag.llm.openai_gpt import cache_response

    class FakeLLM:
        def __init__(self):
            self.cache_file_name = str(tmp_path / "cache.sqlite")
            self.llm_config = SimpleNamespace(generate_params={"model": "fake"})
            self.global_config = SimpleNamespace(azure_endpoint=None, llm_base_url="local",
                                                 azure_api_version=None, azure_chat_deployment=None)
            self.calls = 0

        @cache_response
        def infer(self, messages, **kwargs):
            self.calls += 1
            return "ok", {"prompt_tokens": 1, "completion_tokens": 1}

    llm = FakeLLM()
    assert llm.infer(messages=[{"role": "user", "content": "same"}])[2] is False
    filter_ = SimpleNamespace(llm_infer_fn=llm.infer)
    engine = SimpleNamespace(profile="v2-fixed-reuse", extraction_llm=llm, rerank_filter=filter_)
    def swallow_error(message):
        try:
            return filter_.llm_infer_fn(messages=[{"role": "user", "content": message}])
        except RuntimeError:
            return []

    retriever = SimpleNamespace(engine=engine, retrieve=swallow_error)
    other = SimpleNamespace(engine=engine, retrieve=swallow_error)
    require_fixed_filter_cache({"fixed": retriever, "other": other})
    assert filter_.llm_infer_fn(messages=[{"role": "user", "content": "same"}])[2] is True
    with pytest.raises(RuntimeError, match="cache miss"):
        filter_.llm_infer_fn(messages=[{"role": "user", "content": "different"}])
    with pytest.raises(RuntimeError, match="cache miss was swallowed"):
        retriever.retrieve("different")
    with pytest.raises(RuntimeError, match="cache miss was swallowed"):
        other.retrieve("different")
    assert llm.calls == 1


def test_v2_variants_are_cache_only_after_main_method(tmp_path, monkeypatch):
    order = []

    class Fake:
        def __init__(self, name):
            self.name = name

        def retrieve(self, question, k):
            order.append(self.name)
            return [("p", 1)]

    def enforce(retrievers, profiles):
        assert order == ["vihippo"] and set(retrievers) == {"variant"} and profiles == {"v2"}
        order.append("guard")

    monkeypatch.setattr("scripts.prelabel_retrieval.require_fixed_filter_cache", enforce)
    assert run_v2_shared([{"id": "q", "question": "?"}],
                         {"vihippo": Fake("vihippo"), "variant": Fake("variant")}, tmp_path) == []
    assert order == ["vihippo", "guard", "variant"]
