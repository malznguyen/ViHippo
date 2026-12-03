import json

import pytest

from vihippo.eval.qa import PromptCache, answer_prompt, generate_answer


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


def test_invalid_response_is_not_cached(tmp_path):
    cache = PromptCache(tmp_path / "cache.sqlite")
    with pytest.raises((ValueError, json.JSONDecodeError)):
        generate_answer("?", [], lambda *_: "{bad", cache, "fake")
    with pytest.raises(ValueError):
        generate_answer("?", [], lambda *_: '{"answer":"a","citations":[1],"refused":false,"explanation":""}',
                        cache, "fake")
    cache.close()
