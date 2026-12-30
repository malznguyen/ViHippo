"""Mở chỉ mục cũ bằng Azure khác. Engine thật, client giả, không gọi mạng."""
import json
import socket
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from test_chat_index_real import _Embed

pytest.importorskip("igraph")

from vihippo.chat import azure
from vihippo.chat.errors import EMBEDDING_DIFFERENT, EMBEDDING_FAILED, ChatError
from vihippo.corpus import load_corpus

OLD = "https://old.openai.azure.com/"
NEW = "https://new.openai.azure.com/"
TEXT = """TRƯỜNG ĐẠI HỌC ABC
Số: 100/QĐ-ĐHABC
Hà Nội, ngày 15 tháng 8 năm 2023

QUYẾT ĐỊNH
Về việc ban hành Quy chế đào tạo

HIỆU TRƯỞNG TRƯỜNG ĐẠI HỌC ABC

QUYẾT ĐỊNH:

""" + "\n".join(f"Điều {n}. Nội dung số {n} của Trường Đại học ABC." for n in range(1, 8))


def _env(monkeypatch, endpoint, chat, embedding="text-embedding-3-large"):
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", endpoint)
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "k")
    monkeypatch.setenv("AZURE_OPENAI_DEPLOYMENT", chat)
    monkeypatch.setenv("AZURE_OPENAI_API_VERSION", "2024-10-21")
    monkeypatch.setenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", embedding)


@pytest.fixture
def built(tmp_path, monkeypatch):
    """Chỉ mục nhỏ dựng bằng Azure cũ. calls ghi lại (endpoint, model) của từng lệnh gọi."""
    from hipporag.embedding_model.OpenAI import OpenAIEmbeddingModel
    from hipporag.llm.openai_gpt import CacheOpenAI
    from hipporag.utils.misc_utils import Chunk

    from vihippo import config as C
    from vihippo import engine as E

    def refuse(*_a, **_k):
        raise AssertionError("không được gọi mạng")

    calls = []

    def infer(self, messages, **_kwargs):
        calls.append((str(self.openai_client.base_url), self.llm_config.generate_params["model"]))
        last = messages[-1]["content"].casefold()
        body = ({"triples": [["Trường Đại học ABC", "ban hành", "quy chế"]]} if "bộ ba" in last or "triples" in last
                else {"named_entities": ["Trường Đại học ABC"]})
        return json.dumps(body, ensure_ascii=False), {}, False

    def encode(self, texts, **_kwargs):
        calls.append((str(self.client.base_url), self.request_model_name))
        return _Embed().batch_encode([texts] if isinstance(texts, str) else texts)

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(C, "load_env", lambda: None)
    monkeypatch.setattr(CacheOpenAI, "infer", infer)
    monkeypatch.setattr(OpenAIEmbeddingModel, "batch_encode", encode)
    for name in ("AZURE_OPENAI_EMBEDDING_ENDPOINT", "AZURE_OPENAI_EMBEDDING_API_VERSION", "LLM_TEMPERATURE",
                 "VIHIPPO_EMBEDDING_PROVIDER"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("VIHIPPO_APP_DIR", str(tmp_path / "app"))
    _env(monkeypatch, OLD, "gpt-old")
    root = tmp_path / "index"
    monkeypatch.setattr(C, "OUTPUT_DIR", root)
    monkeypatch.setattr(C, "REFERENCE_DATE", "2026-12-21")
    docs = tmp_path / "corpus"
    docs.mkdir()
    (docs / "qd.txt").write_text(TEXT, encoding="utf-8")
    corpus = load_corpus(docs, reference_date="2026-12-21")
    engine = E.ViHippoRAG(corpus, profile="v2")
    with pytest.raises(RuntimeError, match="Offline OpenIE completed"):
        engine.pre_openie([Chunk(content=p.content, metadata={"pid": p.pid}) for p in corpus.passages.values()])
    engine.index_corpus(yes=True)
    engine.close()
    calls.clear()
    return SimpleNamespace(root=root, corpus=corpus, calls=calls)


def _same(texts):
    return _Embed().batch_encode(texts)


def test_other_azure_opens_old_index_and_calls_go_to_new_azure(built, monkeypatch):
    _env(monkeypatch, NEW, "gpt-4o-mini", "embed-moi")
    monkeypatch.setattr(azure, "azure_embed_fn", _same)
    manifest = next(built.root.rglob("index_manifest.json"))
    before = manifest.read_bytes()
    engine = azure.open_engine(built.corpus, built.root)
    try:
        assert engine._graph_state_available
        engine.prepare_retrieval_objects()
        engine.extraction_llm.infer([{"role": "user", "content": "x"}])
        engine.rerank_filter.llm_infer_fn([{"role": "user", "content": "x"}])
        engine.embedding_model.batch_encode(["x"])
    finally:
        engine.close()
    assert manifest.read_bytes() == before
    assert {model for _url, model in built.calls} == {"gpt-4o-mini", "embed-moi"}
    assert all(url.startswith(NEW) for url, _model in built.calls)


def test_empty_folder_from_wrong_model_name_is_ignored(built, monkeypatch):
    from vihippo import engine as E

    _env(monkeypatch, NEW, "gpt-4o-mini")
    E.ViHippoRAG(built.corpus, profile="v2").close()
    assert len(list(built.root.rglob("index_manifest.json"))) == 2
    monkeypatch.setattr(azure, "azure_embed_fn", _same)
    engine = azure.open_engine(built.corpus, built.root)
    assert engine._graph_state_available
    engine.close()


def test_only_chat_changed_does_not_check_embedding(built, monkeypatch):
    _env(monkeypatch, OLD, "gpt-4o-mini")
    monkeypatch.setattr(azure, "azure_embed_fn", lambda _texts: pytest.fail("không cần đối chiếu"))
    engine = azure.open_engine(built.corpus, built.root)
    assert engine._graph_state_available
    engine.close()


def test_delete_needs_no_model_call(built, monkeypatch):
    _env(monkeypatch, NEW, "gpt-4o-mini")
    monkeypatch.setattr(azure, "azure_embed_fn", lambda _texts: pytest.fail("không được gọi mô hình"))
    engine = azure.open_engine(built.corpus, built.root, calls_models=False)
    assert engine._graph_state_available
    engine.close()
    assert built.calls == []


def _boom(_texts):
    raise RuntimeError(f"401 {NEW}")


@pytest.mark.parametrize("embed, message", [
    (lambda texts: np.ones((len(texts), 32), dtype=np.float32), EMBEDDING_DIFFERENT),
    (lambda texts: -_same(texts), EMBEDDING_DIFFERENT),
    (_boom, EMBEDDING_FAILED),
])
def test_wrong_embedding_is_refused_with_clear_message(built, monkeypatch, embed, message):
    _env(monkeypatch, NEW, "gpt-4o-mini")
    monkeypatch.setattr(azure, "azure_embed_fn", embed)
    with pytest.raises(ChatError) as caught:
        azure.open_engine(built.corpus, built.root)
    assert str(caught.value) == message
    assert not (Path(azure.app_dir()) / azure.CHECK_FILE).exists()


def test_embedding_is_checked_once(built, monkeypatch):
    _env(monkeypatch, NEW, "gpt-4o-mini")
    seen = []
    monkeypatch.setattr(azure, "azure_embed_fn", lambda texts: seen.append(len(texts)) or _same(texts))
    for _ in range(2):
        azure.open_engine(built.corpus, built.root).close()
    assert seen == [5]
