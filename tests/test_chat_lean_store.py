import hashlib
import os
import sys
import threading
import time
from types import SimpleNamespace

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from hipporag.embedding_store import EmbeddingStore

from vihippo.chat.lean_store import AppendEmbeddingStore, LeanEmbeddingStore, lean_parquet_stores
from vihippo.chat.service import RealService


def _write(path, rows, row_group_size=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    table = pa.table({
        "hash_id": [row[0] for row in rows],
        "content": [row[1] for row in rows],
        "embedding": pa.array([row[2] for row in rows], type=pa.list_(pa.float32())),
    })
    if row_group_size:
        pq.write_table(table, path, row_group_size=row_group_size)
    else:
        pq.write_table(table, path)


def _rows(count=6, dim=3):
    rows = []
    for i in range(count):
        vec = np.arange(dim, dtype=np.float32) * 0.1 + np.float32(i)
        vec[0] = np.float32(0.1 + i / 7)
        rows.append((f"id-{i}", f"đoạn {i}", vec.tolist()))
    return rows


def _pair(tmp_path, rows, row_group_size=None):
    folder = tmp_path / "db"
    _write(folder / "vdb_chunk.parquet", rows, row_group_size=row_group_size)
    lean = LeanEmbeddingStore(None, str(folder), 8, "chunk")
    original = EmbeddingStore(None, str(folder), 8, "chunk")
    return lean, original


def _bits(left, right):
    assert type(left) is type(right) or (isinstance(left, np.ndarray) and isinstance(right, np.ndarray))
    if isinstance(left, list):
        assert left == right == []
        return
    assert left.shape == right.shape
    assert left.dtype == right.dtype
    assert left.tobytes() == right.tobytes()


def test_embeddings_match_original_bit_for_bit(tmp_path, monkeypatch):
    rows = _rows()
    lean, original = _pair(tmp_path, rows, row_group_size=2)
    ids = lean.hash_ids
    _bits(lean.get_embeddings(ids), original.get_embeddings(ids))
    _bits(lean.get_embeddings(ids, dtype=np.float64), original.get_embeddings(ids, dtype=np.float64))
    subset = [ids[4], ids[1], ids[1]]
    _bits(lean.get_embeddings(subset), original.get_embeddings(subset))
    _bits(lean.get_embeddings(list(reversed(ids))), original.get_embeddings(list(reversed(ids))))
    _bits(lean.get_embeddings([]), original.get_embeddings([]))
    _bits(lean.get_embedding(ids[2]), original.get_embedding(ids[2]))
    _bits(lean.get_embedding(ids[2], dtype=np.float64), original.get_embedding(ids[2], dtype=np.float64))

    shapes = []
    real_empty = np.empty

    def spy(shape, dtype=None, order="C", **kwargs):
        shapes.append(tuple(shape))
        return real_empty(shape, dtype=dtype, order=order)

    monkeypatch.setattr("vihippo.chat.lean_store.np.empty", spy)
    lean.get_embeddings([ids[0]])
    assert shapes == [(1, 3)]
    lean.get_embeddings(ids)
    assert shapes[-1] == (len(ids), 3)


def test_lookup_tables_match_original(tmp_path):
    lean, original = _pair(tmp_path, _rows())
    assert lean.hash_ids == original.hash_ids
    assert lean.texts == original.texts
    assert lean.hash_id_to_idx == original.hash_id_to_idx
    assert lean.hash_id_to_row == original.hash_id_to_row
    assert lean.hash_id_to_text == original.hash_id_to_text
    assert lean.text_to_hash_id == original.text_to_hash_id
    with pytest.raises(RuntimeError, match="không giữ vector"):
        _ = lean.embeddings


def test_corrupt_files_raise_value_error(tmp_path):
    folder = tmp_path / "bad"
    rows = _rows(4, 3)
    rows[2] = (rows[0][0], "trùng", rows[2][2])
    _write(folder / "vdb_chunk.parquet", rows)
    with pytest.raises(ValueError, match="Duplicate"):
        LeanEmbeddingStore(None, str(folder), 8, "chunk")

    finite = _rows(3, 3)
    finite[1] = (finite[1][0], finite[1][1], [1.0, np.nan, 2.0])
    _write(folder / "vdb_chunk.parquet", finite)
    store = LeanEmbeddingStore(None, str(folder), 8, "chunk")
    with pytest.raises(ValueError, match="finite"):
        store.get_embeddings(store.hash_ids)

    uneven = [
        ("a", "một", [1.0, 2.0, 3.0]),
        ("b", "hai", [1.0, 2.0]),
    ]
    _write(folder / "vdb_chunk.parquet", uneven)
    store = LeanEmbeddingStore(None, str(folder), 8, "chunk")
    with pytest.raises(ValueError, match="dimension"):
        store.get_embeddings(store.hash_ids)

    _write(folder / "vdb_chunk.parquet", _rows(3, 3))
    store = LeanEmbeddingStore(None, str(folder), 8, "chunk")
    store.hash_ids = store.hash_ids[:-1]
    with pytest.raises(ValueError, match="inconsistent lengths"):
        store.get_embeddings(["id-0"])


def test_writes_rejected_and_file_hash_unchanged(tmp_path):
    folder = tmp_path / "db"
    path = folder / "vdb_chunk.parquet"
    _write(path, _rows())
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    store = LeanEmbeddingStore(None, str(folder), 8, "chunk")
    with pytest.raises(RuntimeError, match="chỉ đọc"):
        store.insert_strings(["mới"])
    with pytest.raises(RuntimeError, match="chỉ đọc"):
        store.delete(["id-0"])
    with pytest.raises(RuntimeError, match="chỉ đọc"):
        store._upsert(["id-x"], ["mới"], [[0.0, 0.0, 0.0]])
    with pytest.raises(RuntimeError, match="chỉ đọc"):
        store._save_data()
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    assert not list(folder.glob("*.tmp"))
    assert not list(folder.glob("*.lock"))


def test_parquet_can_be_renamed_after_read_and_error(tmp_path):
    folder = tmp_path / "db"
    path = folder / "vdb_chunk.parquet"
    _write(path, _rows())
    store = LeanEmbeddingStore(None, str(folder), 8, "chunk")
    store.get_embeddings(store.hash_ids)
    moved = folder / "moved.parquet"
    os.replace(path, moved)
    assert moved.is_file()

    bad = folder / "vdb_chunk.parquet"
    rows = _rows(2, 2)
    rows[0] = (rows[0][0], rows[0][1], [np.inf, 1.0])
    _write(bad, rows)
    store = LeanEmbeddingStore(None, str(folder), 8, "chunk")
    with pytest.raises(ValueError):
        store.get_embeddings(store.hash_ids)
    renamed = folder / "after-error.parquet"
    os.replace(bad, renamed)
    assert renamed.is_file()


def test_missing_file_does_not_create_anything(tmp_path):
    folder = tmp_path / "missing"
    before = set(tmp_path.iterdir())
    with pytest.raises(FileNotFoundError, match="Thiếu chỉ mục"):
        LeanEmbeddingStore(None, str(folder), 8, "chunk")
    assert set(tmp_path.iterdir()) == before
    assert not folder.exists()


def test_original_factory_restored_after_success_and_failure():
    module = sys.modules["hipporag.HippoRAG"]
    original = module.get_embedding_store
    sentinel = object()

    def other_store(*_args, **_kwargs):
        return sentinel

    module.get_embedding_store = other_store
    try:
        config = SimpleNamespace(vector_store_type="qdrant")
        with lean_parquet_stores():
            assert module.get_embedding_store is not original
            assert module.get_embedding_store(None, "path", 1, "chunk", config) is sentinel
        assert module.get_embedding_store is other_store
        with pytest.raises(RuntimeError, match="dựng lỗi"), lean_parquet_stores():
            raise RuntimeError("dựng lỗi")
        assert module.get_embedding_store is other_store
    finally:
        module.get_embedding_store = original


def test_default_engine_uses_lean_store_and_restores_factory(tmp_path, monkeypatch):
    monkeypatch.setenv("VIHIPPO_APP_DIR", str(tmp_path / "app"))
    monkeypatch.setattr("vihippo.chat.service.index_dir", lambda: tmp_path / "index")
    monkeypatch.setattr("vihippo.config.load_env", lambda: None)
    monkeypatch.setattr("vihippo.config.embedding_settings", lambda: ("azure", "text-embedding-3-large"))
    monkeypatch.setattr("vihippo.corpus.load_corpus", lambda *_args, **_kwargs: object())
    monkeypatch.setattr("vihippo.retrievers.dense.AzureEncoder", lambda *_args, **_kwargs: SimpleNamespace())
    folder = tmp_path / "chunk_embeddings"
    _write(folder / "vdb_chunk.parquet", _rows(2, 3))
    module = sys.modules["hipporag.HippoRAG"]
    original = module.get_embedding_store
    seen = []

    class FakeEngine:
        _graph_state_available = True
        embedding_model = SimpleNamespace(batch_encode=None)

        def __init__(self, corpus, profile=None):
            seen.append(module.get_embedding_store(None, str(folder), 8, "chunk", None))

        def prepare_retrieval_objects(self):
            pass

        def close(self):
            pass

    class Boom:
        def __init__(self, corpus, profile=None):
            raise RuntimeError("không dựng được")

    monkeypatch.setattr("vihippo.engine.ViHippoRAG", FakeEngine)
    from vihippo import config as vihippo_config

    saved = (vihippo_config.OUTPUT_DIR, vihippo_config.REFERENCE_DATE)
    library = SimpleNamespace(ref_date="2026-12-21", corpus_path=tmp_path / "corpus")
    try:
        service = RealService(library)
        service._default_engine()
        assert module.get_embedding_store is original
        assert isinstance(seen[0], LeanEmbeddingStore)
        monkeypatch.setattr("vihippo.engine.ViHippoRAG", Boom)
        with pytest.raises(RuntimeError, match="không dựng được"):
            service._default_engine()
        assert module.get_embedding_store is original
    finally:
        vihippo_config.OUTPUT_DIR, vihippo_config.REFERENCE_DATE = saved
        module.get_embedding_store = original


def test_overlapping_builds_restore_the_original_factory():
    module = sys.modules["hipporag.HippoRAG"]
    original = module.get_embedding_store
    started = threading.Event()
    release = threading.Event()

    def hold():
        with lean_parquet_stores():
            started.set()
            assert release.wait(2)

    first = threading.Thread(target=hold)

    def overlap():
        with lean_parquet_stores():
            time.sleep(0.05)

    first.start()
    assert started.wait(2)
    second = threading.Thread(target=overlap)
    second.start()
    time.sleep(0.1)
    release.set()
    first.join(2)
    second.join(2)
    assert not first.is_alive()
    assert not second.is_alive()
    assert module.get_embedding_store is original


class _Encoder:
    def batch_encode(self, texts):
        rows = []
        for text in texts:
            digest = hashlib.sha256(text.encode("utf-8")).digest()
            rows.append(np.frombuffer(digest[:12], dtype=np.uint8).astype(np.float32)[:3])
        return np.vstack(rows)


def _same_as_original(ours: AppendEmbeddingStore, base: EmbeddingStore):
    fresh = EmbeddingStore(ours.embedding_model, os.path.dirname(ours.filename), 2, "chunk")
    assert fresh.hash_ids == base.hash_ids
    assert fresh.texts == base.texts
    left = np.asarray(fresh.embeddings, dtype=np.float32)
    right = np.asarray(base.embeddings, dtype=np.float32)
    assert left.shape == right.shape
    assert np.array_equal(left, right)


def test_append_matches_original_store_for_new_duplicate_mixed_and_empty(tmp_path):
    encoder = _Encoder()
    seed = EmbeddingStore(encoder, str(tmp_path / "seed"), 2, "chunk")
    old_texts = ["đoạn cũ một", "đoạn cũ hai", "đoạn cũ ba", "đoạn cũ bốn"]
    seed.insert_strings(old_texts)
    ours_dir = tmp_path / "ours"
    base_dir = tmp_path / "base"
    ours_dir.mkdir()
    base_dir.mkdir()
    shutil_src = tmp_path / "seed" / "vdb_chunk.parquet"
    import shutil
    shutil.copy2(shutil_src, ours_dir / "vdb_chunk.parquet")
    shutil.copy2(shutil_src, base_dir / "vdb_chunk.parquet")
    ours = AppendEmbeddingStore(encoder, str(ours_dir), 2, "chunk")
    base = EmbeddingStore(encoder, str(base_dir), 2, "chunk")
    path = ours_dir / "vdb_chunk.parquet"
    before = path.read_bytes()
    ours.insert_strings([])
    base.insert_strings([])
    assert path.read_bytes() == before
    ours.insert_strings(old_texts[:2])
    base.insert_strings(old_texts[:2])
    assert path.read_bytes() == before
    mixed = [old_texts[0], "đoạn mới một", old_texts[2], "đoạn mới hai", "đoạn mới một"]
    ours.insert_strings(mixed)
    base.insert_strings(mixed)
    _same_as_original(ours, base)


def test_append_rejects_a_different_dimension_and_a_mid_write_failure(tmp_path, monkeypatch):
    rows = _rows(3, 3)
    folder = tmp_path / "db"
    path = folder / "vdb_chunk.parquet"
    _write(path, rows)
    store = AppendEmbeddingStore(_Encoder(), str(folder), 2, "chunk")
    before = path.read_bytes()
    remembered = list(store.hash_ids)

    class Narrow:
        def batch_encode(self, texts):
            return np.ones((len(texts), 2), dtype=np.float32)

    store.embedding_model = Narrow()
    with pytest.raises(ValueError, match="dimension"):
        store.insert_strings(["chiều khác"])
    assert path.read_bytes() == before
    assert store.hash_ids == remembered

    store.embedding_model = _Encoder()

    def boom(self, batch):
        raise RuntimeError("đĩa đầy")

    monkeypatch.setattr(pq.ParquetWriter, "write_batch", boom)
    with pytest.raises(RuntimeError, match="đĩa đầy"):
        store.insert_strings(["dòng chưa ghi"])
    assert path.read_bytes() == before
    assert store.hash_ids == remembered
    assert not os.path.exists(str(path) + ".tmp")


def test_append_delete_stays_rejected_and_missing_file_creates_nothing(tmp_path):
    folder = tmp_path / "db"
    _write(folder / "vdb_chunk.parquet", _rows(2, 3))
    store = AppendEmbeddingStore(_Encoder(), str(folder), 2, "chunk")
    with pytest.raises(RuntimeError, match="chỉ đọc"):
        store.delete(["id-0"])
    missing = tmp_path / "absent"
    before = set(tmp_path.iterdir())
    with pytest.raises(FileNotFoundError, match="Thiếu chỉ mục"):
        AppendEmbeddingStore(_Encoder(), str(missing), 2, "chunk")
    assert set(tmp_path.iterdir()) == before


def test_context_manager_can_select_the_append_store(tmp_path):
    folder = tmp_path / "db"
    _write(folder / "vdb_chunk.parquet", _rows(2, 3))
    module = sys.modules["hipporag.HippoRAG"]
    original = module.get_embedding_store
    try:
        with lean_parquet_stores(AppendEmbeddingStore):
            store = module.get_embedding_store(None, str(folder), 2, "chunk", None)
        assert isinstance(store, AppendEmbeddingStore)
        assert module.get_embedding_store is original
    finally:
        module.get_embedding_store = original
