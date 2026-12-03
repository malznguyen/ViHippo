from types import SimpleNamespace

import numpy as np
import pytest

from vihippo import config
from vihippo.retrievers.dense import AzureEncoder


def test_provider_selection_and_missing_deployment(monkeypatch):
    monkeypatch.delenv("VIHIPPO_EMBEDDING_PROVIDER", raising=False)
    monkeypatch.delenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", raising=False)
    with pytest.raises(ValueError, match="AZURE_OPENAI_EMBEDDING_DEPLOYMENT"):
        config.embedding_settings()
    monkeypatch.setenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "embed-demo")
    assert config.embedding_settings() == ("azure", "embed-demo")
    monkeypatch.setenv("VIHIPPO_EMBEDDING_PROVIDER", "local")
    assert config.embedding_settings() == ("local", "BAAI/bge-m3")


def test_azure_cache_batches_and_normalizes(tmp_path):
    calls = []

    def create(**kwargs):
        calls.append(kwargs["input"])
        return SimpleNamespace(data=[SimpleNamespace(index=i, embedding=[3, 4])
                                     for i, _ in enumerate(kwargs["input"])],
                               usage=SimpleNamespace(total_tokens=7))

    client = SimpleNamespace(embeddings=SimpleNamespace(create=create))
    encoder = AzureEncoder("test", cache_dir=tmp_path, batch_size=2, client=client)
    result = encoder(["a", "b", "a", "c"])
    assert calls == [["a", "b"], ["c"]]
    np.testing.assert_allclose(result, [[0.6, 0.8]] * 4)
    encoder(["c", "a"])
    assert len(calls) == 2
    assert encoder.embedded == 3 and encoder.tokens == 14
