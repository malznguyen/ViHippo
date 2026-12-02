import json
from types import SimpleNamespace

import pytest

from vihippo.openie import ResilientOpenIE, parse_response


def test_response_aliases_fences_and_malformed_triples():
    assert parse_response('```json\n{"triple_list": [["a", "b", "c"], ["bad"]]}\n```', "triples") == [
        ["a", "b", "c"]]
    assert parse_response('{"triplets": []}', "triples") == []
    assert parse_response('{"entities": ["x", "x"]}', "ner") == ["x"]
    assert parse_response('[]', "ner") == []
    with pytest.raises(ValueError):
        parse_response('', "triples")


class FakeLLM:
    def __init__(self, initial, retries=()):
        self.initial = initial
        self.retries = iter(retries)
        self.retry_count = 0

    def infer(self, **kwargs):
        return self.initial, {}, True

    def infer_uncached(self, **kwargs):
        self.retry_count += 1
        return next(self.retries), {}


def wrap(llm, path):
    delegate = SimpleNamespace(prompt_template_manager=None, llm_model=llm)
    return ResilientOpenIE(delegate, path)


def test_cached_alias_parses_without_retry(tmp_path):
    llm = FakeLLM('{"triple_list": [["a", "b", "c"]]}')
    wrapper = wrap(llm, tmp_path)
    assert wrapper._extract("c", "triples", [], 10)[0] == [["a", "b", "c"]]
    assert wrapper.counts == {"cache_hit": 1, "cache_miss": 0}
    assert llm.retry_count == 0


def test_retry_bypasses_cache_and_exhaustion_is_recorded(tmp_path):
    llm = FakeLLM('not json', ['bad', '{"triples": []}'])
    wrapper = wrap(llm, tmp_path)
    assert wrapper._extract("ok", "triples", [], 10)[0] == []
    assert not wrapper.failures
    assert wrapper.counts == {"cache_hit": 1, "cache_miss": 2}
    llm2 = FakeLLM('', ['garbage', 'garbage'])
    wrapper2 = wrap(llm2, tmp_path)
    assert wrapper2._extract("broken", "ner", [], 10)[0] == []
    wrapper2.save_failures()
    assert json.loads((tmp_path / "openie_failures.json").read_text(encoding="utf-8"))["count"] == 1
    assert llm2.retry_count == 2


def test_truncated_entity_object_is_not_accepted_as_bare_array():
    with pytest.raises(ValueError):
        parse_response('{"entities": ["x"]', "ner")
