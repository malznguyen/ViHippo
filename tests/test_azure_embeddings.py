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


def test_missing_embedding_usage_is_explicit(tmp_path):
    def create(**kwargs):
        return SimpleNamespace(data=[SimpleNamespace(index=i, embedding=[3, 4])
                                     for i, _ in enumerate(kwargs["input"])], usage=None)

    encoder = AzureEncoder("demo", cache_dir=tmp_path, client=SimpleNamespace(embeddings=SimpleNamespace(create=create)))
    encoder(["đoạn"])
    assert encoder.tokens == 0 and encoder.usage_unknown == 1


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
    assert encoder.embedded == 3 and encoder.tokens == 14 and encoder.requests == 2


def test_hippo_configuration_selects_azure(monkeypatch):
    pytest.importorskip("hipporag")
    from vihippo import engine

    monkeypatch.setattr(config, "load_env", lambda: None)
    monkeypatch.setenv("AZURE_OPENAI_DEPLOYMENT", "chat")
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", "https://example.openai.azure.com")
    monkeypatch.setenv("AZURE_OPENAI_API_VERSION", "2024-10-21")
    monkeypatch.setenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "custom-name")
    monkeypatch.delenv("VIHIPPO_EMBEDDING_PROVIDER", raising=False)
    cfg = engine.make_config()
    assert cfg.embedding_provider == "openai"
    assert cfg.azure_embedding_deployment == "custom-name"
    assert cfg.embedding_api_key_env == "AZURE_OPENAI_API_KEY"
    monkeypatch.setenv("VIHIPPO_EMBEDDING_PROVIDER", "local")
    assert engine.make_config().embedding_model_name == "Transformers/BAAI/bge-m3"


def test_hippo_preflight_refuses_missing_openie(monkeypatch):
    pytest.importorskip("hipporag")
    from vihippo.engine import ViHippoRAG

    engine = ViHippoRAG.__new__(ViHippoRAG)
    engine.profile = "v2"
    engine._preprocess_docs = lambda chunks: chunks
    engine.chunk_embedding_store = SimpleNamespace(get_hash_id=lambda text: text)
    engine.load_existing_openie = lambda ids: ([], {"missing"})
    with pytest.raises(RuntimeError, match="không gọi lại OpenIE"):
        engine._confirm_azure_index([SimpleNamespace(content="đoạn")], yes=True)


def test_length_check_reports_overlong_count():
    from vihippo.retrievers.dense import validate_lengths

    with pytest.raises(ValueError, match="2 chuỗi"):
        validate_lengths(["hello " * 8200, "hello " * 8200])


def test_hippo_preflight_works_with_empty_vector_stores(capsys):
    pytest.importorskip("hipporag")
    from hipporag.utils.misc_utils import compute_mdhash_id

    from vihippo.engine import ViHippoRAG

    engine = ViHippoRAG.__new__(ViHippoRAG)
    engine.profile = "v2"
    engine._preprocess_docs = lambda chunks: chunks
    store = SimpleNamespace(get_all_texts=list)
    engine.chunk_embedding_store = engine.entity_embedding_store = engine.fact_embedding_store = store
    row = {"idx": compute_mdhash_id("passage", "chunk-"), "passage": "passage",
           "extracted_entities": ["a", "b"], "extracted_triples": [["a", "has", "b"]]}
    engine.load_existing_openie = lambda ids: ([row], set(ids) - {row["idx"]})
    engine._confirm_azure_index([SimpleNamespace(content="passage")], yes=True)
    assert "1 đoạn" in capsys.readouterr().out


def test_hippo_reports_missing_embedding_before_chat_config(monkeypatch):
    pytest.importorskip("hipporag")
    from vihippo import engine

    monkeypatch.setattr(config, "load_env", lambda: None)
    monkeypatch.delenv("VIHIPPO_EMBEDDING_PROVIDER", raising=False)
    monkeypatch.delenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", raising=False)
    monkeypatch.delenv("AZURE_OPENAI_DEPLOYMENT", raising=False)
    with pytest.raises(ValueError, match="AZURE_OPENAI_EMBEDDING_DEPLOYMENT"):
        engine.make_config()
