import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from vihippo.eval import qa
from vihippo.eval.dataset import parse_question
from vihippo.eval.metrics import answer_scores
from vihippo.eval.qa import PromptCache, answer_prompt, evaluate_rows, generate_answer, judge_faithfulness, summarize_qa


def test_generation_uses_top_five_and_cache(tmp_path):
    passages = [{"pid": str(i), "citation": f"Điều {i}", "content": f"Nội dung {i}"} for i in range(6)]
    calls = []

    def fake(deployment, messages):
        calls.append(messages)
        return json.dumps({"answer": "Nội dung 1", "citations": [2], "refused": False, "explanation": "Đủ căn cứ."})

    cache = PromptCache(tmp_path / "cache.sqlite")
    a = generate_answer("Câu hỏi?", passages, fake, cache, "fake")
    b = generate_answer("Câu hỏi?", passages, fake, cache, "fake")
    cache.close()
    assert a["citations"] == [2] and not a["cache_hit"] and b["cache_hit"]
    assert len(calls) == 1 and "Nội dung 5" not in calls[0][1]["content"]
    assert "as_of" not in json.dumps(answer_prompt("Trước năm 2020?", passages[:1]))


def test_qa_metrics_and_faithfulness_only_sees_cited_passages(tmp_path):
    assert answer_scores("03 ngày!", ["3 ngày"]) == {"em": 1, "f1": 1}
    assert answer_scores("A và B", ["A", "B", "C"], answer_all=True) == {"em": 0, "f1": 2 / 3}
    assert answer_scores("10", ["10"]) == {"em": 1, "f1": 1}  # computed gold
    seen = []

    def fake(_deployment, messages):
        seen.append(messages)
        return {"supported": "partial", "reason": "Một phần"}

    cache = PromptCache(tmp_path / "faith.sqlite")
    passages = [{"citation": "a", "content": "được trích"}, {"citation": "b", "content": "không trích"}]
    result = judge_faithfulness("?", {"refused": False, "answer": "x", "citations": [1]},
                                passages, fake, cache, "fake")
    assert result["score"] == 0.5 and "không trích" not in str(seen)
    assert judge_faithfulness("?", {"refused": True}, passages, fake, cache, "fake") is None
    cache.close()


def test_invalid_response_is_not_cached(tmp_path):
    cache = PromptCache(tmp_path / "cache.sqlite")
    with pytest.raises((ValueError, json.JSONDecodeError)):
        generate_answer("?", [], lambda *_: "{bad", cache, "fake")
    with pytest.raises(ValueError):
        generate_answer("?", [], lambda *_: '{"answer":"a","citations":[1],"refused":false,"explanation":""}',
                        cache, "fake")
    cache.close()


def test_runner_fake_llm_refusals_aggregate_and_bad_json(tmp_path):
    def q(id, qtype, answers, **extra):
        return parse_question({"id": id, "source": "graph", "question": id, "qtype": qtype,
                               "answers": answers, "gold_pids": [] if qtype == "unanswerable" else ["p"], **extra})

    questions = [q("list", "aggregate", ["A", "B"], answer_all=True),
                 q("compute", "single", ["3"], computed=True), q("missing", "unanswerable", []),
                 q("bad", "single", ["3"])]
    corpus = SimpleNamespace(passages={"p": SimpleNamespace(citation="Điều 1", content="A B 03")})
    ranks = [{"method": "bm25", "id": q.id, "top": ["p"], "elapsed_ms": 3} for q in questions]

    def fake(_deployment, messages):
        if "mức độ trung thực" in messages[0]["content"]:
            return {"supported": "full", "reason": "ok"}
        text = messages[1]["content"]
        if text.endswith("bad"):
            return "{bad"
        if text.endswith("missing"):
            return {"answer": "Không đủ căn cứ", "refused": True, "citations": [], "explanation": ""}
        return {"answer": "A B" if text.endswith("list") else "03", "refused": False,
                "citations": [1], "explanation": ""}

    cache = PromptCache(tmp_path / "qa.sqlite")
    rows = evaluate_rows(questions, ranks, corpus, fake, cache, "fake")
    cache.close()
    assert rows[0]["scores"] == {"em": 1, "f1": 1}
    assert rows[1]["scores"] == {"em": 1, "f1": 1}
    assert rows[2]["scores"] is None and rows[2]["correct_refusal"] == 1
    assert "error" in rows[3]
    total = summarize_qa(rows)["bm25"]["all"]
    assert total["n_errors"] == 1 and total["em"] == 1 and total["correct_refusal"] == 1
    assert total["faithfulness"] == 1 and total["citation_precision"] == 1
    rows[1]["citation_count"] = 2
    rows[1]["citation_hits"] = 0
    assert summarize_qa(rows)["bm25"]["all"]["citation_precision"] == 1 / 3


def test_cli_uses_saved_ranks_and_fake_client(tmp_path, monkeypatch):
    questions = tmp_path / "questions.jsonl"
    questions.write_text(json.dumps({"id": "q1", "source": "graph", "qtype": "single", "question": "Bao lâu?",
                                     "answers": ["3 ngày"], "gold_pids": ["p"], "split": "dev"}), encoding="utf-8")
    (tmp_path / "summary.json").write_text(json.dumps({"meta": {"questions": str(questions), "split": "dev",
                                                                "corpus": "unused"}}), encoding="utf-8")
    (tmp_path / "ranks.jsonl").write_text(json.dumps({"id": "q1", "method": "bm25", "top": ["p"],
                                                       "elapsed_ms": 12}), encoding="utf-8")
    corpus = SimpleNamespace(passages={"p": SimpleNamespace(content="03 ngày", citation="Điều 1")})
    monkeypatch.setattr(qa, "load_corpus", lambda *_args, **_kwargs: corpus)
    monkeypatch.setattr(qa.config, "load_env", lambda: None)
    for key in ("AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_API_VERSION", "AZURE_OPENAI_API_KEY",
                "AZURE_OPENAI_DEPLOYMENT"):
        monkeypatch.setenv(key, "fake")

    class FakeClient:
        def __init__(self, **_kwargs):
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

        def create(self, *, model, messages, response_format):
            if "mức độ trung thực" in messages[0]["content"]:
                value = {"supported": "full", "reason": "ok"}
            else:
                value = {"answer": "03 ngày", "refused": False, "citations": [1], "explanation": ""}
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(value)))])

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(AzureOpenAI=FakeClient))
    assert qa.main(["--run", str(tmp_path), "--methods", "bm25", "--split", "dev", "--yes"]) == 0
    output = json.loads((tmp_path / "qa_summary.json").read_text(encoding="utf-8"))
    assert output["summary"]["bm25"]["all"]["em"] == 1
    assert output["meta"]["deployment"] == "fake" and len(output["meta"]["prompt_hash"]) == 64
    assert (tmp_path / "qa.jsonl").exists() and (tmp_path / "qa_summary.md").exists()


def test_reviewed_cli_refuses_overall_budget_before_calling_llm(tmp_path, monkeypatch):
    import hashlib

    import pytest

    questions = tmp_path / "questions.jsonl"
    questions.write_text(json.dumps({"id": "q1", "source": "graph", "qtype": "single", "question": "Bao lâu?",
                                     "answers": ["3 ngày"], "gold_pids": ["p"], "split": "dev"}), encoding="utf-8")
    (tmp_path / "meta.json").write_text(json.dumps({"corpus": "unused"}), encoding="utf-8")
    tuning = {"split": "dev", "dataset_sha256": hashlib.sha256(questions.read_bytes()).hexdigest(),
              "selected": {"rrf_weight_dense": qa.config.RRF_WEIGHT_DENSE, "validity_mode": qa.config.VALIDITY_MODE,
                           "doc_seed_weight": qa.config.DOC_SEED_WEIGHT}}
    (tmp_path / "dev_tuning.json").write_text(json.dumps(tuning), encoding="utf-8")
    (tmp_path / "dev_selected_ranks.jsonl").write_text("", encoding="utf-8")
    receipt = {"dataset_sha256": tuning["dataset_sha256"],
               "tuning_sha256": hashlib.sha256((tmp_path / "dev_tuning.json").read_bytes()).hexdigest(),
               "dev_ranks_sha256": hashlib.sha256((tmp_path / "dev_selected_ranks.jsonl").read_bytes()).hexdigest(),
               "config_sha256": hashlib.sha256(Path("vihippo/config.py").read_bytes()).hexdigest()}
    (tmp_path / "dev_lock.json").write_text(json.dumps(receipt), encoding="utf-8")
    rank = {"id": "q1", "method": "bm25", "top": ["p"], "elapsed_ms": 1}
    (tmp_path / "ranks.jsonl").write_text(json.dumps(rank), encoding="utf-8")
    (tmp_path / "dev_selected_ranks.jsonl").write_text("", encoding="utf-8")
    (tmp_path / "budget_plan.json").write_text(json.dumps({"total_usd": 7.999999}), encoding="utf-8")
    monkeypatch.setattr(qa, "load_corpus", lambda *_a, **_k: SimpleNamespace(
        passages={"p": SimpleNamespace(content="03 ngày", citation="Điều 1")}))
    monkeypatch.setattr(qa.config, "load_env", lambda: None)
    monkeypatch.setenv("AZURE_OPENAI_DEPLOYMENT", "fake")
    with pytest.raises(RuntimeError, match="8 USD"):
        qa.main(["--run", str(tmp_path), "--questions", str(questions), "--methods", "bm25", "--split", "dev", "--yes"])


def test_reviewed_qa_estimate_deduplicates_prompts_and_cache_hits(tmp_path):
    question = SimpleNamespace(id="q", question="Bao lâu?")
    corpus = SimpleNamespace(passages={"p": SimpleNamespace(content="03 ngày", citation="Điều 1")})
    ranks = [{"id": "q", "method": method, "top": ["p"]} for method in ("bm25", "dense")]
    path = tmp_path / "cache.sqlite"
    estimate = qa.estimate_reviewed_qa([question], ranks, corpus, path, "fake")
    assert estimate["answer_calls"] == 1 and estimate["judge_calls"] == 1
    cache = PromptCache(path)
    try:
        generate_answer(question.question, [{"pid": "p", "content": "03 ngày", "citation": "Điều 1"}],
                        lambda *_args: {"answer": "Không đủ căn cứ", "citations": [], "refused": True,
                                       "explanation": ""}, cache, "fake")
    finally:
        cache.close()
    estimate = qa.estimate_reviewed_qa([question], ranks, corpus, path, "fake")
    assert estimate["answer_calls"] == 0 and estimate["judge_calls"] == 0
