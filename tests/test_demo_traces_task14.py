import hashlib
import json
import sqlite3
from types import SimpleNamespace

import pytest

from scripts.demo_traces_task14 import CacheMiss, cached_embeddings, cached_filter


def test_embedding_cache_miss_stops_before_encoder():
    class Encoder:
        def missing(self, texts):
            return [t for t in texts if t == 'missing']

        def __call__(self, texts):
            assert 'missing' not in texts
            return texts

    counters = {'embedding_hits': 0, 'embedding_misses': 0}
    encode = cached_embeddings(Encoder(), counters)
    assert encode(['cached']) == ['cached']
    with pytest.raises(CacheMiss):
        encode(['cached', 'missing'])
    assert counters == {'embedding_hits': 1, 'embedding_misses': 1}


def test_filter_cache_hit_and_miss_never_call_provider(tmp_path):
    from hipporag.llm.base import normalize_generation_token_params

    path = tmp_path / 'cache.sqlite'
    llm = SimpleNamespace(llm_config=SimpleNamespace(generate_params={}), global_config=SimpleNamespace(),
                          cache_file_name=str(path))
    messages = [{'role': 'user', 'content': 'test'}]
    params = normalize_generation_token_params({}, {'messages': messages}, '_max_tokens')
    params.update({'messages': messages, '_cache_schema': 3,
                   '_provider_class': f'{llm.__class__.__module__}.{llm.__class__.__qualname__}',
                   '_endpoint': None, '_azure_api_version': None, '_azure_chat_deployment': None})
    key = hashlib.sha256(json.dumps(params, sort_keys=True, default=str).encode()).hexdigest()
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE cache (key TEXT PRIMARY KEY, message TEXT, metadata TEXT)')
        db.execute('INSERT INTO cache VALUES (?, ?, ?)', (key, 'cached response', '{}'))
    counters = {'filter_hits': 0, 'filter_misses': 0}
    call = cached_filter(llm, counters)
    assert call(messages=messages) == ('cached response', {}, True)
    with pytest.raises(CacheMiss):
        call(messages=[{'role': 'user', 'content': 'missing'}])
    assert counters == {'filter_hits': 1, 'filter_misses': 1}


def test_replay_rejects_partial_or_mismatched_verification(tmp_path, monkeypatch):
    from scripts.demo_task12_cached import read_verified_trace

    monkeypatch.chdir(tmp_path)
    directory = tmp_path / 'outputs/demo_traces'
    directory.mkdir(parents=True)
    (directory / 'r0337.json').write_text(json.dumps({'id': 'r0337'}), encoding='utf-8')
    receipt = {'completed': False, 'cache': {'embedding_misses': 0, 'filter_misses': 0},
               'rankings': {'r0337': {'matches_saved_ranks': True, 'matches_qa': True}}}
    path = directory / 'verification.json'
    path.write_text(json.dumps(receipt), encoding='utf-8')
    with pytest.raises(ValueError, match='chưa qua'):
        read_verified_trace('r0337')
    receipt['completed'] = True
    path.write_text(json.dumps(receipt), encoding='utf-8')
    assert read_verified_trace('r0337')['id'] == 'r0337'
    receipt['rankings']['r0337']['matches_qa'] = False
    path.write_text(json.dumps(receipt), encoding='utf-8')
    with pytest.raises(ValueError, match='chưa qua'):
        read_verified_trace('r0337')
