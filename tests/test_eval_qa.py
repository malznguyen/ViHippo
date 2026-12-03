import json

import pytest

from vihippo.eval.metrics import answer_scores
from vihippo.eval.qa import PromptCache, answer_prompt, generate_answer, judge_faithfulness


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
