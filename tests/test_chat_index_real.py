"""Chèn một văn bản qua ViHippoRAG thật, với OpenIE và embedding giả, rồi truy xuất đoạn mới."""
import json
import re
import socket
import zlib
from typing import ClassVar

import numpy as np
import pytest

from vihippo.chat.jobs import Machine, execute
from vihippo.chat.store import Store

pytest.importorskip("igraph")

BASE = """TRƯỜNG ĐẠI HỌC ABC
Số: 100/QĐ-ĐHABC
Hà Nội, ngày 15 tháng 8 năm 2023

QUYẾT ĐỊNH
Về việc ban hành Quy chế đào tạo

HIỆU TRƯỞNG TRƯỜNG ĐẠI HỌC ABC

QUYẾT ĐỊNH:

Điều 1. Ban hành quy chế đào tạo của Trường Đại học ABC.
Điều 2. Quyết định này có hiệu lực từ ngày 01/9/2023.
"""

NEW = """TRƯỜNG ĐẠI HỌC ABC
Số: 300/QĐ-ĐHABC
Hà Nội, ngày 2 tháng 3 năm 2024

QUYẾT ĐỊNH
Về việc mã ký túc xá

HIỆU TRƯỞNG TRƯỜNG ĐẠI HỌC ABC

QUYẾT ĐỊNH:

Điều 1. Ban hành mã ZEBRA-NOI-TRU-991 cho ký túc xá của Trường Đại học ABC.
Điều 2. Quyết định này có hiệu lực từ ngày 01/4/2024.
"""


class _Plenty(Machine):
    def free_ram(self) -> int:
        return 8 * 1024**3

    def free_disk(self, path):
        return 8 * 1024**3


class _LLM:
    def infer(self, messages, **kwargs):
        last = messages[-1]["content"] if messages else ""
        if "bộ ba" in last.casefold() or "triples" in last.casefold():
            payload = {"triples": [["Trường Đại học ABC", "ban hành", "quy chế"]]}
        else:
            payload = {"named_entities": ["Trường Đại học ABC"]}
        return json.dumps(payload, ensure_ascii=False), {}, False


class _Embed:
    def __init__(self, *args, **kwargs):
        return None

    def batch_encode(self, texts, **kwargs):
        matrix = np.zeros((len(texts), 64), dtype=np.float32)
        for row, text in enumerate(texts):
            for token in re.findall(r"\w+", str(text).casefold()):
                matrix[row, zlib.adler32(token.encode("utf-8")) % 64] += 1
            norm = np.linalg.norm(matrix[row])
            if norm:
                matrix[row] /= norm
        return matrix


def _offline(monkeypatch):
    from hipporag.utils.config_utils import BaseConfig

    def config():
        cfg = BaseConfig()
        cfg.llm_name = "fake-llm"
        cfg.embedding_model_name = "fake-embed"
        cfg.embedding_provider = None
        cfg.azure_endpoint = None
        cfg.azure_embedding_endpoint = None
        cfg.openie_mode = "online"
        cfg.embedding_batch_size = 8
        cfg.openie_max_workers = 1
        cfg.retrieval_top_k = 5
        cfg.linking_top_k = 5
        cfg.qa_top_k = 5
        cfg.force_index_from_scratch = False
        cfg.force_openie_from_scratch = False
        return cfg

    monkeypatch.setattr("vihippo.engine.make_config", config)
    import sys
    module = sys.modules["hipporag.HippoRAG"]

    monkeypatch.setattr(module, "_get_llm_class", lambda _config: _LLM())
    monkeypatch.setattr(module, "_get_embedding_model_class", lambda **_kwargs: _Embed)

    def refuse(*_args, **_kwargs):
        raise AssertionError("không được gọi mạng")

    monkeypatch.setattr(socket.socket, "connect", refuse)


def _index_base(app):
    from hipporag.utils.misc_utils import Chunk

    from vihippo import config as C
    from vihippo.corpus import load_corpus
    from vihippo.engine import ViHippoRAG

    corpus_dir = app / "corpus" / "gen-0001"
    index_dir = app / "index" / "gen-0001"
    corpus_dir.mkdir(parents=True)
    index_dir.mkdir(parents=True)
    (corpus_dir / "base.txt").write_text(BASE, encoding="utf-8")
    C.OUTPUT_DIR = index_dir
    C.REFERENCE_DATE = "2026-12-21"
    corpus = load_corpus(corpus_dir, reference_date="2026-12-21")
    engine = ViHippoRAG(corpus, profile="v2")
    chunks = [Chunk(content=passage.content, metadata={"pid": passage.pid}) for passage in corpus.passages.values()]
    try:
        engine.pre_openie(chunks)
    except RuntimeError as exc:
        if not str(exc).startswith("Offline OpenIE completed."):
            raise
    engine.index_corpus(yes=True)
    engine.prepare_retrieval_objects()
    engine.close()
    (app / "current.json").write_text(
        json.dumps({"generation": "gen-0001", "corpus": "corpus/gen-0001", "index": "index/gen-0001"}),
        encoding="utf-8",
    )


def test_real_engine_inserts_and_retrieves_a_new_passage(tmp_path, monkeypatch):
    monkeypatch.setenv("VIHIPPO_APP_DIR", str(tmp_path))
    monkeypatch.setenv("VIHIPPO_CHAT_FAKE", "1")
    monkeypatch.setenv("VIHIPPO_REFERENCE_DATE", "2026-12-21")
    _offline(monkeypatch)
    _index_base(tmp_path)

    store = Store(tmp_path / "app.sqlite")
    upload = store.create_upload("ky-tuc-xa.txt", "", "previewed", {"estimate_usd": 1.0, "can_index": True, "new_passages": 2})
    parts = tmp_path / "uploads" / upload["id"] / "parts"
    parts.mkdir(parents=True)
    (parts / f"upload-{upload['id']}__01.txt").write_text(NEW, encoding="utf-8")
    job = store.create_job(upload["id"], "gen-0002", 1.0)
    store.close()

    from vihippo.chat.index_engine import run_real_index

    execute(job["id"], machine=_Plenty(), engine_runner=run_real_index)
    current = json.loads((tmp_path / "current.json").read_text(encoding="utf-8"))
    assert current["generation"] == "gen-0002"

    from vihippo import config as C
    from vihippo.chat.lean_store import lean_parquet_stores
    from vihippo.corpus import load_corpus
    from vihippo.engine import ViHippoRAG
    from vihippo.retrievers.hippo import retrieve_pipeline

    C.OUTPUT_DIR = tmp_path / "index" / "gen-0002"
    corpus = load_corpus(tmp_path / "corpus" / "gen-0002", reference_date="2026-12-21")
    with lean_parquet_stores():
        engine = ViHippoRAG(corpus, profile="v2")
    try:
        result = retrieve_pipeline(engine, "Mã ZEBRA-NOI-TRU-991 của ký túc xá là gì?", "vihippo")
        found = [pid for pid, _score in result.ranking[:5]]
        assert any("ZEBRA-NOI-TRU-991" in corpus.passages[pid].content for pid in found)
    finally:
        engine.close()


FOUR = """TRƯỜNG ĐẠI HỌC ABC
Số: 410/QĐ-ĐHABC
Hà Nội, ngày 4 tháng 4 năm 2024

QUYẾT ĐỊNH
Về việc bốn đoạn thử lại

HIỆU TRƯỞNG TRƯỜNG ĐẠI HỌC ABC

QUYẾT ĐỊNH:

Điều 1. Ban hành mã ON-ROI-1 cho phòng một.
Điều 2. Ban hành mã ON-ROI-2 cho phòng hai.
Điều 3. Ban hành mã ON-ROI-3 cho phòng ba.
Điều 4. Ban hành mã LOI-DOAN-44 cho phòng bốn.
"""


class _Flaky:
    fail: ClassVar[bool] = True
    calls: ClassVar[list[str]] = []

    def infer(self, messages, **kwargs):
        last = messages[-1]["content"] if messages else ""
        type(self).calls.append(last)
        if type(self).fail and "LOI-DOAN-44" in last:
            return "not-json", {}, False
        if "bộ ba" in last.casefold() or "triples" in last.casefold():
            payload = {"triples": [["Trường Đại học ABC", "ban hành", "quy chế"]]}
        else:
            payload = {"named_entities": ["Trường Đại học ABC"]}
        return json.dumps(payload, ensure_ascii=False), {}, False

    def infer_uncached(self, messages, **kwargs):
        message, metadata, _hit = self.infer(messages, **kwargs)
        return message, metadata


def _calls(token: str) -> int:
    return sum(1 for text in _Flaky.calls if token in text)


def test_retry_reextracts_only_the_failed_passage(tmp_path, monkeypatch):
    monkeypatch.setenv("VIHIPPO_APP_DIR", str(tmp_path))
    monkeypatch.setenv("VIHIPPO_CHAT_FAKE", "1")
    monkeypatch.setenv("VIHIPPO_REFERENCE_DATE", "2026-12-21")
    _offline(monkeypatch)
    import sys

    module = sys.modules["hipporag.HippoRAG"]
    _Flaky.fail = True
    _Flaky.calls = []
    monkeypatch.setattr(module, "_get_llm_class", lambda _config: _Flaky())
    _index_base(tmp_path)

    store = Store(tmp_path / "app.sqlite")
    upload = store.create_upload("bon-doan.txt", "", "previewed", {"estimate_usd": 1.0, "can_index": True, "new_passages": 4})
    parts = tmp_path / "uploads" / upload["id"] / "parts"
    parts.mkdir(parents=True)
    (parts / f"upload-{upload['id']}__01.txt").write_text(FOUR, encoding="utf-8")
    job = store.create_job(upload["id"], "gen-0002", 1.0)
    store.close()

    from vihippo.chat.index_engine import run_real_index

    execute(job["id"], machine=_Plenty(), engine_runner=run_real_index)
    store = Store(tmp_path / "app.sqlite")
    assert store.get_job(job["id"])["status"] == "failed"
    assert _calls("LOI-DOAN-44") > 0
    done_before = {token: _calls(token) for token in ("ON-ROI-1", "ON-ROI-2", "ON-ROI-3", "LOI-DOAN-44")}
    state_path = next((tmp_path / "index" / "gen-0002.partial").rglob("openie_state.json"))
    before = json.loads(state_path.read_text(encoding="utf-8"))
    kept = next(row for row in before["docs"] if "ON-ROI-1" in row["passage"])

    _Flaky.fail = False
    execute(job["id"], machine=_Plenty(), engine_runner=run_real_index)
    finished = store.get_job(job["id"])
    assert finished["status"] == "succeeded", finished["error"]
    assert _calls("LOI-DOAN-44") > done_before["LOI-DOAN-44"]
    for token in ("ON-ROI-1", "ON-ROI-2", "ON-ROI-3"):
        assert _calls(token) == done_before[token]
    state_path = next((tmp_path / "index" / "gen-0002").rglob("openie_state.json"))
    after = json.loads(state_path.read_text(encoding="utf-8"))
    failed = next(row for row in after["docs"] if "LOI-DOAN-44" in row["passage"])
    assert failed["extracted_entities"]
    assert failed["extracted_triples"]
    still = next(row for row in after["docs"] if "ON-ROI-1" in row["passage"])
    assert still["extracted_entities"] == kept["extracted_entities"]
    assert still["extracted_triples"] == kept["extracted_triples"]
    assert after["provenance"] == before["provenance"]
    store.close()
