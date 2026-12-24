"""Xóa văn bản trên ViHippoRAG thật với mô hình giả. Không gọi mạng."""
import json
import pickle
from pathlib import Path

import pyarrow.parquet as pq
import pytest
from test_chat_index_real import _LLM, _Embed, _offline, _Plenty

from vihippo.chat.delete_engine import run_real_delete
from vihippo.chat.index_engine import run_real_index
from vihippo.chat.ingest import delete_preview
from vihippo.chat.jobs import execute
from vihippo.chat.store import Store
from vihippo.corpus import load_corpus

pytest.importorskip("igraph")

DECISION = """TRƯỜNG ĐẠI HỌC ABC
Số: 100/QĐ-ĐHABC
Hà Nội, ngày 15 tháng 8 năm 2023

QUYẾT ĐỊNH
Về việc ban hành Quy chế đào tạo

HIỆU TRƯỞNG TRƯỜNG ĐẠI HỌC ABC

QUYẾT ĐỊNH:

Điều 1. Ban hành kèm theo Quyết định này Quy chế đào tạo.
Điều 2. Quyết định này có hiệu lực từ ngày 01/9/2023.
"""

RULE = """QUY CHẾ
Đào tạo
(Ban hành kèm theo Quyết định số 100/QĐ-ĐHABC ngày 15 tháng 8 năm 2023)

Điều 1. Phạm vi
1. Khoản một của quy chế đào tạo ABC.
2. Khoản hai của quy chế đào tạo ABC.
"""

AMEND = """TRƯỜNG ĐẠI HỌC ABC
Số: 200/QĐ-ĐHABC
Hà Nội, ngày 2 tháng 3 năm 2024

QUYẾT ĐỊNH
Về việc sửa đổi một số điều của Quy chế đào tạo ban hành kèm theo Quyết định số 100/QĐ-ĐHABC

HIỆU TRƯỞNG TRƯỜNG ĐẠI HỌC ABC

QUYẾT ĐỊNH:

Điều 1. Nội dung sửa đổi
1. Sửa đổi khoản 1, Điều 1 như sau: Khoản một đã được sửa.
Điều 2. Quyết định này có hiệu lực từ ngày 01/4/2024.
"""

OTHER = """TRƯỜNG ĐẠI HỌC ABC
Số: 300/QĐ-ĐHABC
Hà Nội, ngày 4 tháng 4 năm 2024

QUYẾT ĐỊNH
Về việc mã ký túc xá

HIỆU TRƯỞNG TRƯỜNG ĐẠI HỌC ABC

QUYẾT ĐỊNH:

Điều 1. Ban hành mã ZEBRA-NOI-TRU-991 cho ký túc xá của Trường Đại học ABC.
Điều 2. Quyết định này có hiệu lực từ ngày 01/5/2024.
"""

SHARED_A = """QUY CHẾ
Nội trú dùng chung
(Ban hành kèm theo Quyết định số 100/QĐ-ĐHABC ngày 15 tháng 8 năm 2023)

Điều 1. Phạm vi
1. Đoạn dùng chung ENTITY-CHUNG của Trường Đại học ABC.
"""

SHARED_B = """QUY CHẾ
Nội trú dùng chung
(Ban hành kèm theo Quyết định số 100/QĐ-ĐHABC ngày 15 tháng 8 năm 2023)

Điều 1. Phạm vi
1. Đoạn dùng chung ENTITY-CHUNG của Trường Đại học ABC.
2. Đoạn riêng của bản B mã RIENG-B-772.
"""


def _write_base(app: Path) -> None:
    corpus = app / "corpus" / "gen-0001"
    index = app / "index" / "gen-0001"
    corpus.mkdir(parents=True)
    index.mkdir(parents=True)
    (corpus / "qd.txt").write_text(DECISION, encoding="utf-8")
    (corpus / "qc.txt").write_text(RULE, encoding="utf-8")
    from hipporag.utils.misc_utils import Chunk

    from vihippo import config as C
    from vihippo.engine import ViHippoRAG

    C.OUTPUT_DIR = index
    C.REFERENCE_DATE = "2026-12-21"
    loaded = load_corpus(corpus, reference_date="2026-12-21")
    engine = ViHippoRAG(loaded, profile="v2")
    chunks = [Chunk(content=passage.content, metadata={"pid": passage.pid}) for passage in loaded.passages.values()]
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


def _prepare(tmp_path, monkeypatch) -> Path:
    monkeypatch.setenv("VIHIPPO_APP_DIR", str(tmp_path))
    monkeypatch.setenv("VIHIPPO_CHAT_FAKE", "1")
    monkeypatch.setenv("VIHIPPO_REFERENCE_DATE", "2026-12-21")
    _offline(monkeypatch)
    import sys

    def infer_uncached(self, messages, **kwargs):
        message, metadata, _hit = self.infer(messages, **kwargs)
        return message, metadata

    _LLM.infer_uncached = infer_uncached
    module = sys.modules["hipporag.HippoRAG"]
    monkeypatch.setattr(module, "_get_llm_class", lambda _config: _LLM())
    _write_base(tmp_path)
    return tmp_path


def _add(app: Path, text: str, generation: str) -> str:
    store = Store(app / "app.sqlite")
    upload = store.create_upload("them.txt", "", "previewed", {"estimate_usd": 1.0, "can_index": True, "new_passages": 2})
    parts = app / "uploads" / upload["id"] / "parts"
    parts.mkdir(parents=True)
    (parts / f"upload-{upload['id']}__01.txt").write_text(text, encoding="utf-8")
    job = store.create_job(upload["id"], generation, 1.0)
    store.close()
    execute(job["id"], machine=_Plenty(), engine_runner=run_real_index)
    store = Store(app / "app.sqlite")
    finished = store.get_job(job["id"])
    store.close()
    assert finished["status"] == "succeeded", finished["error"]
    return upload["id"]


def _delete(app: Path, upload_id: str, generation: str, runner=run_real_delete) -> dict:
    store = Store(app / "app.sqlite")
    job = store.create_job(upload_id, generation, 0, kind="delete")
    store.close()
    execute(job["id"], machine=_Plenty(), engine_runner=runner)
    store = Store(app / "app.sqlite")
    finished = store.get_job(job["id"])
    store.close()
    return finished


def _rows(path: Path) -> list[tuple]:
    table = pq.read_table(path, columns=["hash_id", "content", "embedding"])
    rows = []
    for hash_id, content, embedding in zip(
        table.column("hash_id").to_pylist(),
        table.column("content").to_pylist(),
        table.column("embedding").to_pylist(),
    ):
        rows.append((hash_id, content, tuple(embedding)))
    return rows


def _snapshot(index: Path) -> dict:
    stores = {}
    for path in sorted(index.rglob("vdb_*.parquet")):
        stores[path.relative_to(index).as_posix()] = _rows(path)
    openie = json.loads(next(index.rglob("openie_state.json")).read_text(encoding="utf-8"))
    metadata = json.loads(next(index.rglob("chunk_metadata.json")).read_text(encoding="utf-8"))
    graph = pickle.loads(next(index.rglob("graph.pickle")).read_bytes())
    nodes = sorted(graph.vs["name"])
    edges = []
    for edge in graph.es:
        attrs = tuple(sorted((name, _freeze(edge[name])) for name in edge.attributes()))
        edges.append((graph.vs[edge.source]["name"], graph.vs[edge.target]["name"], attrs))
    return {
        "stores": stores,
        "openie": openie.get("docs"),
        "metadata": metadata,
        "nodes": nodes,
        "edges": sorted(edges),
    }


def _freeze(value):
    if isinstance(value, dict):
        return tuple(sorted((str(key), _freeze(item)) for key, item in value.items()))
    if isinstance(value, list):
        return tuple(_freeze(item) for item in value)
    return value


def _same(before: dict, after: dict) -> None:
    assert after["stores"] == before["stores"]
    assert after["openie"] == before["openie"]
    assert after["metadata"] == before["metadata"]
    assert after["nodes"] == before["nodes"]
    assert after["edges"] == before["edges"]


def test_add_then_delete_restores_the_previous_index(tmp_path, monkeypatch):
    app = _prepare(tmp_path, monkeypatch)
    corpus = load_corpus(app / "corpus" / "gen-0001", reference_date="2026-12-21")
    before = _snapshot(app / "index" / "gen-0001")
    upload_id = _add(app, AMEND, "gen-0002")
    amended = load_corpus(app / "corpus" / "gen-0002", reference_date="2026-12-21")
    assert any(rel.kind == "sua_doi" and rel.src_pid and rel.dst_pid for rel in amended.relations)
    assert any(passage.status == "amended" for passage in amended.passages.values())
    finished = _delete(app, upload_id, "gen-0003")
    assert finished["status"] == "succeeded", finished["error"]
    current = json.loads((app / "current.json").read_text(encoding="utf-8"))
    assert current["generation"] == "gen-0003"
    _same(before, _snapshot(app / "index" / "gen-0003"))
    restored = load_corpus(app / "corpus" / "gen-0003", reference_date="2026-12-21")
    assert restored.passages[next(iter(corpus.passages))].content
    assert all(passage.status == "valid" for passage in restored.passages.values())
    assert not any(path.name.startswith(f"upload-{upload_id}__") for path in (app / "corpus" / "gen-0003").glob("*.txt"))


def test_delete_reverts_status_to_match_the_preview(tmp_path, monkeypatch):
    app = _prepare(tmp_path, monkeypatch)
    upload_id = _add(app, AMEND, "gen-0002")
    preview = delete_preview(upload_id)
    assert any(change["before"] == "amended" and change["after"] == "valid" for change in preview["status_changes"])
    finished = _delete(app, upload_id, "gen-0003")
    assert finished["status"] == "succeeded", finished["error"]
    after = load_corpus(app / "corpus" / "gen-0003", reference_date="2026-12-21")
    for change in preview["status_changes"]:
        assert after.passages[change["pid"]].status == change["after"]


def test_direct_engine_delete_does_not_restore_the_index(tmp_path, monkeypatch):
    app = _prepare(tmp_path, monkeypatch)
    before = _snapshot(app / "index" / "gen-0001")
    upload_id = _add(app, AMEND, "gen-0002")

    def naive(ctx):
        from vihippo import config as C
        from vihippo.chat.lean_store import DeleteEmbeddingStore, lean_parquet_stores
        from vihippo.engine import ViHippoRAG

        C.OUTPUT_DIR = ctx.index_partial
        C.REFERENCE_DATE = "2026-12-21"
        corpus = load_corpus(ctx.corpus_partial, reference_date="2026-12-21")
        with lean_parquet_stores(DeleteEmbeddingStore):
            engine = ViHippoRAG(corpus, profile="v2")
        try:
            engine.delete(list(ctx.new_contents))
        finally:
            engine.close()

    finished = _delete(app, upload_id, "gen-0003", runner=naive)
    restored = False
    if finished["status"] == "succeeded":
        try:
            _same(before, _snapshot(app / "index" / "gen-0003"))
            from vihippo import config as C
            from vihippo.chat.lean_store import lean_parquet_stores
            from vihippo.engine import ViHippoRAG

            C.OUTPUT_DIR = app / "index" / "gen-0003"
            corpus = load_corpus(app / "corpus" / "gen-0003", reference_date="2026-12-21")
            with lean_parquet_stores():
                engine = ViHippoRAG(corpus, profile="v2")
            try:
                engine.prepare_retrieval_objects()
                restored = True
            finally:
                engine.close()
        except Exception:  # noqa: BLE001 — mở lại hoặc so khớp thất bại đều là kết quả cần bắt
            restored = False
    assert restored is False


def _shared(year: str, extra: str = "") -> str:
    return (
        "QUY CHẾ\nNội trú dùng chung\n"
        f"(Ban hành kèm theo Quyết định số 100/QĐ-ĐHABC ngày 15 tháng 8 năm {year})\n\n"
        "Điều 1. Phạm vi\n"
        "1. Đoạn dùng chung ENTITY-CHUNG của Trường Đại học ABC.\n"
        f"{extra}"
    )


def test_shared_passage_entity_and_triple_stay(tmp_path, monkeypatch):
    app = _prepare(tmp_path, monkeypatch)
    store = Store(app / "app.sqlite")
    first = store.create_upload("a.txt", "", "indexed", {"can_index": True})
    second = store.create_upload("b.txt", "", "indexed", {"can_index": True})
    store.close()
    corpus_dir = app / "corpus" / "gen-0001"
    (corpus_dir / "qc-chung.txt").write_text(_shared("2023"), encoding="utf-8")
    (corpus_dir / f"upload-{first['id']}__01.txt").write_text(_shared("2024", "2. Đoạn riêng A mã RIENG-A-111.\n"), encoding="utf-8")
    (corpus_dir / f"upload-{second['id']}__01.txt").write_text(_shared("2025", "2. Đoạn riêng B mã RIENG-B-772.\n"), encoding="utf-8")
    from hipporag.utils.misc_utils import Chunk

    from vihippo import config as C
    from vihippo.engine import ViHippoRAG

    C.OUTPUT_DIR = app / "index" / "gen-0001"
    loaded = load_corpus(corpus_dir, reference_date="2026-12-21")
    shared = [passage.content for passage in loaded.passages.values() if "ENTITY-CHUNG" in passage.text]
    assert len(shared) == 3 and len(set(shared)) == 1
    engine = ViHippoRAG(loaded, profile="v2")
    chunks = [Chunk(content=passage.content, metadata={"pid": passage.pid}) for passage in loaded.passages.values()]
    try:
        engine.pre_openie(chunks)
    except RuntimeError as exc:
        if not str(exc).startswith("Offline OpenIE completed."):
            raise
    engine.index_corpus(yes=True)
    engine.prepare_retrieval_objects()
    engine.close()

    finished = _delete(app, first["id"], "gen-0002")
    assert finished["status"] == "succeeded", finished["error"]
    kept = load_corpus(app / "corpus" / "gen-0002", reference_date="2026-12-21")
    assert any("RIENG-B-772" in passage.content for passage in kept.passages.values())
    assert any(passage.content == shared[0] for passage in kept.passages.values())
    state = json.loads(next((app / "index" / "gen-0002").rglob("openie_state.json")).read_text(encoding="utf-8"))
    assert any(row.get("passage") == shared[0] for row in state["docs"])
    chunks_left = set()
    entities = set()
    facts = set()
    for path in (app / "index" / "gen-0002").rglob("vdb_chunk.parquet"):
        chunks_left.update(pq.read_table(path, columns=["content"]).column("content").to_pylist())
    for path in (app / "index" / "gen-0002").rglob("vdb_entity.parquet"):
        entities.update(pq.read_table(path, columns=["content"]).column("content").to_pylist())
    for path in (app / "index" / "gen-0002").rglob("vdb_fact.parquet"):
        facts.update(pq.read_table(path, columns=["content"]).column("content").to_pylist())
    assert shared[0] in chunks_left
    assert any("trường đại học abc" in item.casefold() for item in entities)
    assert facts
    assert second["id"]


def test_delete_one_upload_keeps_the_other_and_allows_reupload(tmp_path, monkeypatch):
    app = _prepare(tmp_path, monkeypatch)
    first = _add(app, AMEND, "gen-0002")
    second = _add(app, OTHER, "gen-0003")
    finished = _delete(app, first, "gen-0004")
    assert finished["status"] == "succeeded", finished["error"]
    corpus = load_corpus(app / "corpus" / "gen-0004", reference_date="2026-12-21")
    assert any("ZEBRA-NOI-TRU-991" in passage.content for passage in corpus.passages.values())
    assert not any("Khoản một đã được sửa" in passage.content for passage in corpus.passages.values())

    from vihippo import config as C
    from vihippo.chat.lean_store import lean_parquet_stores
    from vihippo.engine import ViHippoRAG
    from vihippo.retrievers.hippo import retrieve_pipeline

    C.OUTPUT_DIR = app / "index" / "gen-0004"
    with lean_parquet_stores():
        engine = ViHippoRAG(corpus, profile="v2")
    try:
        result = retrieve_pipeline(engine, "Mã ZEBRA-NOI-TRU-991 của ký túc xá là gì?", "vihippo")
        found = [pid for pid, _score in result.ranking[:5]]
        assert any("ZEBRA-NOI-TRU-991" in corpus.passages[pid].content for pid in found)
    finally:
        engine.close()

    again = _add(app, AMEND, "gen-0005")
    assert again != first
    restored = load_corpus(app / "corpus" / "gen-0005", reference_date="2026-12-21")
    assert any("Khoản một đã được sửa" in passage.content for passage in restored.passages.values())
    assert second


def test_delete_calls_no_model(tmp_path, monkeypatch):
    app = _prepare(tmp_path, monkeypatch)
    upload_id = _add(app, OTHER, "gen-0002")
    calls = {"llm": 0, "embed": 0}
    original_infer = _LLM.infer
    original_encode = _Embed.batch_encode

    def counting_infer(self, messages, **kwargs):
        calls["llm"] += 1
        return original_infer(self, messages, **kwargs)

    def counting_encode(self, texts, **kwargs):
        calls["embed"] += 1
        return original_encode(self, texts, **kwargs)

    monkeypatch.setattr(_LLM, "infer", counting_infer)
    monkeypatch.setattr(_Embed, "batch_encode", counting_encode)
    finished = _delete(app, upload_id, "gen-0003")
    assert finished["status"] == "succeeded", finished["error"]
    assert calls == {"llm": 0, "embed": 0}


@pytest.mark.parametrize("point", ["entity", "fact", "chunk", "metadata", "graph"])
def test_retry_after_mid_delete_cut_restores_the_previous_index(tmp_path, monkeypatch, point):
    app = _prepare(tmp_path, monkeypatch)
    before = _snapshot(app / "index" / "gen-0001")
    upload_id = _add(app, AMEND, "gen-0002")

    from hipporag import HippoRAG

    original_delete = HippoRAG.delete
    reached = []

    def interrupt(engine, contents):
        if point in {"entity", "fact", "chunk"}:
            owner, method = getattr(engine, f"{point}_embedding_store"), "delete"
        else:
            owner, method = engine, "save_igraph" if point == "graph" else "_save_chunk_metadata"
        original = getattr(owner, method)

        def cut(*args):
            if point != "graph":  # Dừng ngay trước khi lưu đồ thị, sau khi ghi các kho khác.
                original(*args)
            reached.append(point)
            raise RuntimeError(f"cắt tại {point}")

        setattr(owner, method, cut)
        original_delete(engine, contents)

    store = Store(app / "app.sqlite")
    job = store.create_job(upload_id, "gen-0003", 0, kind="delete")
    store.close()
    with monkeypatch.context() as patch:
        patch.setattr(HippoRAG, "delete", interrupt)
        execute(job["id"], machine=_Plenty(), engine_runner=run_real_delete)
    assert reached == [point]
    store = Store(app / "app.sqlite")
    failed = store.get_job(job["id"])
    store.close()
    assert failed["status"] == "failed"
    assert json.loads((app / "current.json").read_text(encoding="utf-8"))["generation"] == "gen-0002"

    execute(job["id"], machine=_Plenty(), engine_runner=run_real_delete)
    store = Store(app / "app.sqlite")
    retried = store.get_job(job["id"])
    store.close()
    assert retried["status"] == "succeeded", retried["error"]
    _same(before, _snapshot(app / "index" / "gen-0003"))
