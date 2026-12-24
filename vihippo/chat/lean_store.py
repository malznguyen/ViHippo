"""Kho embedding cho app chat.

Chat chỉ đọc. Job lập chỉ mục dùng AppendEmbeddingStore: chép từng lô dòng cũ
rồi nối dòng mới, không giữ vector cũ trong bộ nhớ.
"""
from __future__ import annotations

import os
import sys
import threading
from contextlib import contextmanager

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from filelock import FileLock
from hipporag.embedding_store import EmbeddingStore, _validate_embeddings

_build_lock = threading.Lock()


class LeanEmbeddingStore(EmbeddingStore):
    """Đọc parquet theo lô và không giữ vector sau khi trả về."""

    def __init__(self, embedding_model, db_filename: str, batch_size: int, namespace: str):
        self.embedding_model = embedding_model
        self.batch_size = batch_size
        self.namespace = namespace
        self.filename = os.path.join(db_filename, f"vdb_{self.namespace}.parquet")
        self._load_data()

    @property
    def embeddings(self):
        raise RuntimeError("Kho chỉ đọc không giữ vector sau khi trả về.")

    @embeddings.setter
    def embeddings(self, value):
        raise RuntimeError("Kho chỉ đọc không giữ vector sau khi trả về.")

    def _load_data(self):
        if not os.path.isfile(self.filename):
            raise FileNotFoundError(f"Thiếu chỉ mục: {self.filename}")
        parquet = pq.ParquetFile(self.filename, pre_buffer=False, buffer_size=1 << 20)
        try:
            table = parquet.read(columns=["hash_id", "content"], use_threads=False)
        finally:
            parquet.close()
        self.hash_ids = table.column("hash_id").to_pylist()
        self.texts = table.column("content").to_pylist()
        if len(set(self.hash_ids)) != len(self.hash_ids):
            raise ValueError(f"Duplicate hash IDs found in {self.filename}.")
        if len(self.hash_ids) != len(self.texts):
            raise ValueError(f"Embedding store columns have inconsistent lengths in {self.filename}.")
        self.hash_id_to_idx = {hash_id: idx for idx, hash_id in enumerate(self.hash_ids)}
        self.hash_id_to_row = {
            hash_id: {"hash_id": hash_id, "content": text}
            for hash_id, text in zip(self.hash_ids, self.texts)
        }
        self.hash_id_to_text = {hash_id: self.texts[idx] for idx, hash_id in enumerate(self.hash_ids)}
        self.text_to_hash_id = {self.texts[idx]: hash_id for idx, hash_id in enumerate(self.hash_ids)}

    def _reject_write(self):
        raise RuntimeError("Kho embedding chỉ đọc.")

    def insert_strings(self, texts):
        self._reject_write()

    def delete(self, hash_ids):
        self._reject_write()

    def _upsert(self, hash_ids, texts, embeddings):
        self._reject_write()

    def _save_data(self, hash_ids=None, texts=None, embeddings=None):
        self._reject_write()

    def get_embedding(self, hash_id: str, dtype=np.float32) -> np.ndarray:
        matrix = self.get_embeddings([hash_id], dtype=dtype)
        return np.asarray(matrix[0])

    def get_embeddings(self, hash_ids, dtype=np.float32):
        if not hash_ids:
            return []
        wanted = list(hash_ids)
        indices = [self.hash_id_to_idx[hash_id] for hash_id in wanted]
        same_order = wanted == self.hash_ids
        parquet = pq.ParquetFile(self.filename, pre_buffer=False, buffer_size=1 << 20)
        try:
            row_count = parquet.metadata.num_rows
            if row_count != len(self.hash_ids):
                raise ValueError(f"Embedding store columns have inconsistent lengths in {self.filename}.")
            if same_order:
                return _read_all(parquet, row_count, self.filename, dtype)
            return _read_selected(parquet, indices, self.filename, dtype)
        finally:
            parquet.close()


def _open_batches(parquet: pq.ParquetFile):
    return parquet.iter_batches(batch_size=512, columns=["embedding"], use_threads=False)


def _read_all(parquet: pq.ParquetFile, row_count: int, filename: str, dtype):
    matrix = None
    offset = 0
    dim = None
    for batch in _open_batches(parquet):
        rows = _vectors(batch.column("embedding"), filename)
        if rows.shape[0] == 0:
            continue
        if dim is None:
            dim = rows.shape[1]
            matrix = np.empty((row_count, dim), dtype=np.float32)
        elif rows.shape[1] != dim:
            raise ValueError("Embedding vectors must have the same dimension.")
        matrix[offset:offset + rows.shape[0]] = rows
        offset += rows.shape[0]
    if offset != row_count or matrix is None:
        raise ValueError(f"Embedding store columns have inconsistent lengths in {filename}.")
    return _cast(matrix, dtype)


def _read_selected(parquet: pq.ParquetFile, indices: list[int], filename: str, dtype):
    needed: dict[int, list[int]] = {}
    for out_index, src_index in enumerate(indices):
        needed.setdefault(src_index, []).append(out_index)
    out = None
    offset = 0
    dim = None
    seen = 0
    for batch in _open_batches(parquet):
        rows = _vectors(batch.column("embedding"), filename)
        count = rows.shape[0]
        if count == 0:
            continue
        if dim is None:
            dim = rows.shape[1]
            out = np.empty((len(indices), dim), dtype=np.float32)
        elif rows.shape[1] != dim:
            raise ValueError("Embedding vectors must have the same dimension.")
        for local in range(count):
            dests = needed.get(offset + local)
            if not dests:
                continue
            for dest in dests:
                out[dest] = rows[local]
                seen += 1
        offset += count
    if out is None or seen != len(indices) or offset != parquet.metadata.num_rows:
        raise ValueError(f"Embedding store columns have inconsistent lengths in {filename}.")
    return _cast(out, dtype)


def _cast(matrix: np.ndarray, dtype):
    if np.dtype(dtype) == np.dtype(np.float32):
        return matrix
    return matrix.astype(dtype, copy=False)


def _flat_numpy(values) -> np.ndarray:
    if isinstance(values, pa.ChunkedArray):
        values = values.combine_chunks()
    return values.to_numpy(zero_copy_only=False)


def _vectors(column, filename: str) -> np.ndarray:
    array = column.combine_chunks() if isinstance(column, pa.ChunkedArray) else column
    if len(array) == 0:
        return np.empty((0, 0), dtype=np.float32)
    if array.null_count:
        raise ValueError(f"Embedding store columns have inconsistent lengths in {filename}.")
    typ = array.type
    if pa.types.is_fixed_size_list(typ):
        dim = typ.list_size
        if dim <= 0:
            raise ValueError("Embedding vectors must have at least one dimension.")
        matrix = _flat_numpy(array.values).reshape(len(array), dim)
    elif pa.types.is_list(typ) or pa.types.is_large_list(typ):
        offsets = array.offsets.to_numpy(zero_copy_only=False)
        lengths = np.diff(offsets)
        dim = int(lengths[0])
        if dim <= 0 or not np.all(lengths == dim):
            raise ValueError("Embedding vectors must have the same dimension.")
        flat = _flat_numpy(array.values)
        piece = flat[int(offsets[0]):int(offsets[-1])]
        if piece.shape[0] != len(array) * dim:
            raise ValueError(f"Embedding store columns have inconsistent lengths in {filename}.")
        matrix = piece.reshape(len(array), dim)
    else:
        raise ValueError("Embedding column must be a list.")
    if matrix.dtype != np.float32:
        matrix = matrix.astype(np.float32, copy=False)
    if not np.isfinite(matrix).all():
        raise ValueError("Embedding vectors must contain only finite values.")
    return matrix


class DeleteEmbeddingStore(LeanEmbeddingStore):
    """Lọc dòng khỏi parquet theo lô. Không nạp vector cũ để ghi lại."""

    def insert_strings(self, texts):
        self._reject_write()

    def delete(self, hash_ids):
        drop = {str(hash_id) for hash_id in hash_ids}
        if not drop:
            return
        temporary = self.filename + ".tmp"
        reader = None
        writer = None
        kept_ids: list[str] = []
        kept_texts: list[str] = []
        try:
            with FileLock(self.filename + ".lock"):
                reader = pq.ParquetFile(self.filename, pre_buffer=False, buffer_size=1 << 20)
                writer = pq.ParquetWriter(temporary, reader.schema_arrow)
                for batch in reader.iter_batches(batch_size=512, use_threads=False):
                    ids = batch.column("hash_id").to_pylist()
                    texts = batch.column("content").to_pylist()
                    keep = [index for index, hash_id in enumerate(ids) if hash_id not in drop]
                    if not keep:
                        continue
                    writer.write_batch(batch if len(keep) == len(ids) else batch.take(keep))
                    kept_ids.extend(ids[index] for index in keep)
                    kept_texts.extend(texts[index] for index in keep)
                writer.close()
                writer = None
                reader.close()
                reader = None
                os.replace(temporary, self.filename)
        except Exception:
            if writer is not None:
                writer.close()
            if reader is not None:
                reader.close()
            if os.path.exists(temporary):
                os.unlink(temporary)
            raise
        self.hash_ids = kept_ids
        self.texts = kept_texts
        self.hash_id_to_idx = {hash_id: idx for idx, hash_id in enumerate(self.hash_ids)}
        self.hash_id_to_row = {
            hash_id: {"hash_id": hash_id, "content": text}
            for hash_id, text in zip(self.hash_ids, self.texts)
        }
        self.hash_id_to_text = {hash_id: self.texts[idx] for idx, hash_id in enumerate(self.hash_ids)}
        self.text_to_hash_id = {self.texts[idx]: hash_id for idx, hash_id in enumerate(self.hash_ids)}


class AppendEmbeddingStore(LeanEmbeddingStore):
    """Nối vector mới vào parquet có sẵn. Không nạp vector cũ vào bộ nhớ."""

    def insert_strings(self, texts):
        nodes: dict[str, str] = {}
        for text in texts:
            nodes[self._hash(text)] = text
        if not nodes:
            return
        missing_ids = [hash_id for hash_id in nodes if hash_id not in self.hash_id_to_row]
        if not missing_ids:
            return
        texts_to_encode = [nodes[hash_id] for hash_id in missing_ids]
        matrix = self._encode(texts_to_encode)
        stored = self._stored_dimension()
        if stored is not None and matrix.shape[1] != stored:
            raise ValueError(f"Embedding dimension changed from {stored} to {matrix.shape[1]}.")
        with FileLock(self.filename + ".lock"):
            self._append_parquet(missing_ids, texts_to_encode, matrix)
            self._remember(missing_ids, texts_to_encode)

    def _hash(self, text: str) -> str:
        from hipporag.embedding_store import compute_mdhash_id

        return compute_mdhash_id(text, prefix=self.namespace + "-")

    def _encode(self, texts: list[str]) -> np.ndarray:
        size = self.batch_size if isinstance(self.batch_size, int) and self.batch_size > 0 else len(texts)
        pieces = []
        for start in range(0, len(texts), size):
            chunk = texts[start:start + size]
            pieces.append(_validate_embeddings(self.embedding_model.batch_encode(chunk), len(chunk)))
        return np.vstack(pieces)

    def _stored_dimension(self) -> int | None:
        if not self.hash_ids:
            return None
        parquet = pq.ParquetFile(self.filename, pre_buffer=False, buffer_size=1 << 20)
        try:
            batch = next(parquet.iter_batches(batch_size=1, columns=["embedding"], use_threads=False))
            return int(_vectors(batch.column("embedding"), self.filename).shape[1])
        finally:
            parquet.close()

    def _append_parquet(self, ids: list[str], texts: list[str], matrix: np.ndarray) -> None:
        temporary = self.filename + ".tmp"
        reader = None
        writer = None
        try:
            reader = pq.ParquetFile(self.filename, pre_buffer=False, buffer_size=1 << 20)
            schema = reader.schema_arrow
            writer = pq.ParquetWriter(temporary, schema)
            for batch in reader.iter_batches(batch_size=512, use_threads=False):
                writer.write_batch(batch)
            writer.write_table(_new_rows(ids, texts, matrix, schema))
            writer.close()
            writer = None
            reader.close()
            reader = None
            os.replace(temporary, self.filename)
        except Exception:
            if writer is not None:
                writer.close()
            if reader is not None:
                reader.close()
            if os.path.exists(temporary):
                os.unlink(temporary)
            raise

    def _remember(self, ids: list[str], texts: list[str]) -> None:
        start = len(self.hash_ids)
        self.hash_ids.extend(ids)
        self.texts.extend(texts)
        for offset, (hash_id, text) in enumerate(zip(ids, texts)):
            index = start + offset
            self.hash_id_to_idx[hash_id] = index
            self.hash_id_to_row[hash_id] = {"hash_id": hash_id, "content": text}
            self.hash_id_to_text[hash_id] = text
            self.text_to_hash_id[text] = hash_id


def _new_rows(ids: list[str], texts: list[str], matrix: np.ndarray, schema: pa.Schema) -> pa.Table:
    dim = int(matrix.shape[1])
    flat = pa.array(np.ascontiguousarray(matrix, dtype=np.float32).reshape(-1), type=pa.float32())
    field = schema.field("embedding").type
    if pa.types.is_fixed_size_list(field):
        embedding = pa.FixedSizeListArray.from_arrays(flat, dim)
    else:
        offset_type = pa.int64() if pa.types.is_large_list(field) else pa.int32()
        offsets = pa.array(np.arange(0, (len(ids) + 1) * dim, dim), type=offset_type)
        embedding = pa.ListArray.from_arrays(offsets, flat)
    table = pa.table({"hash_id": list(ids), "content": list(texts), "embedding": embedding})
    return table.cast(schema)


@contextmanager
def lean_parquet_stores(store_cls: type = LeanEmbeddingStore):
    """Thay get_embedding_store trong lúc dựng engine, rồi trả lại hàm gốc.

    Hàm gốc được đọc sau khi đã giữ khóa, để hai lần dựng chồng nhau không lưu nhầm hàm đã thay.
    """
    module = sys.modules["hipporag.HippoRAG"]

    def patched(embedding_model, db_path, batch_size, namespace, global_config=None, _store_cls=store_cls):
        store_type = getattr(global_config, "vector_store_type", "parquet") if global_config else "parquet"
        if store_type != "parquet":
            return original(embedding_model, db_path, batch_size, namespace, global_config)
        return _store_cls(embedding_model, db_path, batch_size, namespace)

    with _build_lock:
        original = module.get_embedding_store
        module.get_embedding_store = patched
        try:
            yield
        finally:
            module.get_embedding_store = original
