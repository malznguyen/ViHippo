"""Một lần xóa cỡ thật trên bản chép của gen-0001. Không gọi mạng."""
import gc
import json
import os
import pickle
import shutil
import socket
import time
from contextlib import closing
from pathlib import Path

import pytest

from vihippo.chat.delete_engine import run_real_delete
from vihippo.chat.index_engine import run_real_index
from vihippo.chat.jobs import MIN_FREE_RAM, _Cursor, execute, free_ram_bytes
from vihippo.chat.lean_store import lean_parquet_stores
from vihippo.chat.paths import APP_DIR
from vihippo.chat.store import Store
from vihippo.corpus import load_corpus

NEW = """TRƯỜNG ĐẠI HỌC ABC
Số: 909/QĐ-ĐHABC
Hà Nội, ngày 2 tháng 3 năm 2024

QUYẾT ĐỊNH
Về việc mã kiểm tra xóa cỡ thật

HIỆU TRƯỞNG TRƯỜNG ĐẠI HỌC ABC

QUYẾT ĐỊNH:

Điều 1. Ban hành mã XOA-THAT-909 cho lần kiểm tra xóa.
Điều 2. Quyết định này có hiệu lực từ ngày 01/4/2024.
"""


def _peak_bytes() -> int:
    if os.name != "nt":
        import resource
        import sys

        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return rss if sys.platform == "darwin" else rss * 1024

    import ctypes
    from ctypes import wintypes

    class PMC(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("PageFaultCount", wintypes.DWORD),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
        ]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
    psapi.GetProcessMemoryInfo.restype = wintypes.BOOL

    info = PMC()
    info.cb = ctypes.sizeof(PMC)
    if not psapi.GetProcessMemoryInfo(kernel32.GetCurrentProcess(), ctypes.byref(info), info.cb):
        raise ctypes.WinError(ctypes.get_last_error())
    return info.PeakWorkingSetSize


def _install_fakes(monkeypatch, dim: int) -> None:
    import re
    import zlib

    import numpy as np
    from hipporag.embedding_model.OpenAI import OpenAIEmbeddingModel
    from hipporag.llm.openai_gpt import CacheOpenAI

    def infer(self, messages, **kwargs):
        last = messages[-1]["content"] if messages else ""
        if "bộ ba" in last.casefold() or "triples" in last.casefold():
            payload = {"triples": [["Trường Đại học ABC", "ban hành", "quyết định"]]}
        else:
            payload = {"named_entities": ["Trường Đại học ABC"]}
        return json.dumps(payload, ensure_ascii=False), {}, False

    def infer_uncached(self, messages, **kwargs):
        message, metadata, _hit = infer(self, messages, **kwargs)
        return message, metadata

    def batch_encode(self, texts, **kwargs):
        matrix = np.zeros((len(texts), dim), dtype=np.float32)
        for row, text in enumerate(texts):
            for token in re.findall(r"\w+", str(text).casefold()):
                matrix[row, zlib.adler32(token.encode("utf-8")) % dim] += 1
            norm = np.linalg.norm(matrix[row])
            if norm:
                matrix[row] /= norm
        return matrix

    monkeypatch.setattr(CacheOpenAI, "infer", infer)
    monkeypatch.setattr(CacheOpenAI, "infer_uncached", infer_uncached)
    monkeypatch.setattr(OpenAIEmbeddingModel, "batch_encode", batch_encode)


def _compare_parquet(before: Path, after: Path) -> None:
    with closing(_Cursor(before)) as left, closing(_Cursor(after)) as right:
        assert left.total == right.total
        remaining = left.total
        while remaining:
            count = min(512, remaining)
            ids_before, vectors_before = left.take(count)
            ids_after, vectors_after = right.take(count)
            assert ids_before == ids_after
            assert vectors_before.tobytes() == vectors_after.tobytes()
            remaining -= count


def _compare(before: Path, after: Path) -> None:
    before_files = {path.relative_to(before).as_posix(): path for path in before.rglob("vdb_*.parquet")}
    after_files = {path.relative_to(after).as_posix(): path for path in after.rglob("vdb_*.parquet")}
    assert len(before_files) == 3
    assert set(before_files) == set(after_files)
    for key, path in before_files.items():
        _compare_parquet(path, after_files[key])
    before_openie = json.loads(next(before.rglob("openie_state.json")).read_text(encoding="utf-8"))
    after_openie = json.loads(next(after.rglob("openie_state.json")).read_text(encoding="utf-8"))
    assert before_openie.get("docs") == after_openie.get("docs")
    before_meta = json.loads(next(before.rglob("chunk_metadata.json")).read_text(encoding="utf-8"))
    after_meta = json.loads(next(after.rglob("chunk_metadata.json")).read_text(encoding="utf-8"))
    assert before_meta == after_meta
    del before_openie, after_openie, before_meta, after_meta
    before_graph = pickle.loads(next(before.rglob("graph.pickle")).read_bytes())
    after_graph = pickle.loads(next(after.rglob("graph.pickle")).read_bytes())
    assert sorted(before_graph.vs["name"]) == sorted(after_graph.vs["name"])

    def edges(graph):
        found = []
        for edge in graph.es:
            attrs = tuple(sorted((name, repr(edge[name])) for name in edge.attributes()))
            found.append((graph.vs[edge.source]["name"], graph.vs[edge.target]["name"], attrs))
        return sorted(found)

    assert edges(before_graph) == edges(after_graph)


def _require_ram():
    free = free_ram_bytes()
    if free < MIN_FREE_RAM:
        pytest.skip(f"còn {free / 1024**3:.2f} GiB RAM trống, cần 4 GiB")


@pytest.mark.skipif(os.getenv("VIHIPPO_REAL_SIZE") != "1", reason="đặt VIHIPPO_REAL_SIZE=1 để chạy test cỡ thật")
def test_real_size_add_then_delete_restores_gen_0001(tmp_path, monkeypatch):
    _require_ram()
    pytest.importorskip("igraph")
    source = Path(os.getenv("VIHIPPO_APP_DIR") or APP_DIR)
    sources = [source / kind / "gen-0001" for kind in ("index", "corpus")]
    if not all(path.is_dir() for path in sources):
        pytest.skip("thiếu gen-0001")

    def refuse(*_args, **_kwargs):
        raise AssertionError("không được gọi mạng")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    from vihippo import config as C

    monkeypatch.setattr(C, "load_env", lambda: None)
    work = tmp_path / "app"
    index = work / "index" / "gen-0001"
    started = time.perf_counter()
    try:
        for path in sources:
            shutil.copytree(path, work / path.relative_to(source))
        (work / "current.json").write_text(
            json.dumps({"generation": "gen-0001", "corpus": "corpus/gen-0001", "index": "index/gen-0001"}),
            encoding="utf-8",
        )
        monkeypatch.setenv("VIHIPPO_APP_DIR", str(work))
        monkeypatch.setenv("VIHIPPO_CHAT_FAKE", "1")
        monkeypatch.setenv("VIHIPPO_REFERENCE_DATE", "2026-12-21")
        monkeypatch.setattr(C, "OUTPUT_DIR", index)
        monkeypatch.setattr(C, "REFERENCE_DATE", "2026-12-21")

        # Giữ định danh đã ghi trong chỉ mục, chỉ dùng khóa giả và mô hình giả.
        manifest = json.loads(next(index.rglob("index_manifest.json")).read_text(encoding="utf-8"))
        chat = manifest["openie"]["identity"]
        embed = manifest["embedding"]
        monkeypatch.setenv("VIHIPPO_EMBEDDING_PROVIDER", "azure")
        monkeypatch.setenv("AZURE_OPENAI_API_KEY", "offline")
        for prefix, identity in (("AZURE_OPENAI_", chat), ("AZURE_OPENAI_EMBEDDING_", embed)):
            for key in ("endpoint", "api_version", "deployment"):
                monkeypatch.setenv(prefix + key.upper(), identity["azure_" + key])

        import pyarrow.parquet as pq

        from vihippo.engine import ViHippoRAG

        with pq.ParquetFile(next(index.rglob("vdb_chunk.parquet"))) as chunks:
            batch = next(chunks.iter_batches(batch_size=1, columns=["embedding"]))
            _install_fakes(monkeypatch, len(batch.column("embedding")[0]))
        del batch
        _require_ram()
        corpus = load_corpus(work / "corpus" / "gen-0001", reference_date=C.REFERENCE_DATE)
        loading = time.perf_counter()
        with lean_parquet_stores():
            engine = ViHippoRAG(corpus, profile="v2")
        with closing(engine):
            engine.prepare_retrieval_objects()
        load_s = time.perf_counter() - loading
        del engine, corpus
        gc.collect()

        with closing(Store(work / "app.sqlite")) as store:
            preview = {"estimate_usd": 1.0, "can_index": True, "new_passages": 2}
            upload = store.create_upload("xoa-that.txt", "", "previewed", preview)
            parts = work / "uploads" / upload["id"] / "parts"
            parts.mkdir(parents=True)
            (parts / f"upload-{upload['id']}__01.txt").write_text(NEW, encoding="utf-8")
            add_job = store.create_job(upload["id"], "gen-0002", 1.0)
            _require_ram()
            execute(add_job["id"], engine_runner=run_real_index)
            added = store.get_job(add_job["id"])
            assert added["status"] == "succeeded", added["error"]
            gc.collect()
            _require_ram()
            delete_job = store.create_job(upload["id"], "gen-0003", 0, kind="delete")
            deleting = time.perf_counter()
            execute(delete_job["id"], engine_runner=run_real_delete)
            delete_s = time.perf_counter() - deleting
            deleted = store.get_job(delete_job["id"])
            assert deleted["status"] == "succeeded", deleted["error"]
        gc.collect()
        _compare(index, work / "index" / "gen-0003")
        print(json.dumps({
            "load_s": round(load_s, 2),
            "delete_s": round(delete_s, 2),
            "total_s": round(time.perf_counter() - started, 2),
            "peak_mb": round(_peak_bytes() / 1024**2, 1),
        }))
    finally:
        if work.exists():
            shutil.rmtree(work)
