"""Sao chép thế hệ chỉ mục và chạy job. Job giả không tạo engine."""
from __future__ import annotations

import ctypes
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from contextlib import closing
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import pyarrow.parquet as pq

from .ingest import format_usd
from .lean_store import _vectors
from .paths import ROOT, app_dir, corpus_dir, current_generation, current_state, fake_enabled, index_dir, reference_date
from .store import Store

MIN_FREE_RAM = 4 * 1024 ** 3
STAGES = {
    "copy": "sao chép",
    "extract": "trích xuất",
    "embed": "tạo vector",
    "graph": "dựng đồ thị",
    "delete": "xóa khỏi chỉ mục",
    "check": "kiểm tra",
}
INTERRUPTED = "Tiến trình lập chỉ mục đã dừng. Chỉ mục cũ vẫn dùng được."
FAILED = "Lập chỉ mục chưa xong. Chỉ mục cũ vẫn dùng được."
DELETE_INTERRUPTED = "Tiến trình xóa văn bản đã dừng. Văn bản vẫn còn trong kho."
DELETE_FAILED = "Xóa văn bản chưa xong. Văn bản vẫn còn trong kho."
DELETE_PASSAGE = "Đoạn còn lại đã đổi sau khi bỏ văn bản. Văn bản vẫn còn trong kho."
DELETE_VECTOR = "Vector còn lại không khớp từng bit với chỉ mục trước khi xóa. Văn bản vẫn còn trong kho."
LOW_DISK = "Ổ đĩa còn {free} GB, cần {need} GB. Hãy giải phóng dung lượng rồi thử lại. Chỉ mục cũ vẫn dùng được."
LOW_RAM = "Máy còn {free} GB trống, cần ít nhất 4 GB. Hãy đóng bớt ứng dụng rồi thử lại. Chỉ mục cũ vẫn dùng được."
COST_MESSAGE = "Chi phí ước tính mới là {label}, vượt mức đã duyệt quá 50%. Hãy xác nhận lại trước khi tiếp tục. Chỉ mục cũ vẫn dùng được."
OPENIE_MESSAGE = "Trích xuất chưa xong nên chưa tạo vector. Chỉ mục cũ vẫn dùng được."
VECTOR_MESSAGE = "Vector cũ không khớp từng bit với thế hệ trước. Chỉ mục cũ vẫn dùng được."
FOREIGN_OPENIE = "Danh sách lỗi OpenIE có đoạn không thuộc lần tải lên này. Chỉ mục cũ vẫn dùng được."
STALE_CURRENT = "Chỉ mục đã đổi trong lúc lập chỉ mục. Hãy thử lại. Chỉ mục cũ vẫn dùng được."
GENERATION_EXISTS = "Thư mục đích đã tồn tại. Hãy thử lại để tạo thế hệ mới."
PASSAGE_CHANGED = "Đoạn cũ đã đổi so với lúc xem trước. Hãy xem lại rồi thử lại. Chỉ mục cũ vẫn dùng được."
PROVENANCE_MISMATCH = "Provenance OpenIE không khớp nên không chuyển được phần đã trích xuất. Chỉ mục cũ vẫn dùng được."
PARTIAL_BUSY = "Chưa xóa được bản sao tạm vì tệp vẫn đang mở. Hãy thử lại sau vài giây."
STILL_ACTIVE = 259


class JobFailed(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class OpenIEFailed(JobFailed):
    def __init__(self):
        super().__init__(OPENIE_MESSAGE)


class CostOverrun(JobFailed):
    def __init__(self, revised: float):
        super().__init__(COST_MESSAGE.format(label=format_usd(revised)))
        self.revised = revised


class Machine:
    def free_ram(self) -> int:
        return free_ram_bytes()

    def free_disk(self, path: Path) -> int:
        return free_disk_bytes(path)


@dataclass
class JobContext:
    store: Store
    job_id: str
    upload_id: str
    generation: str
    approved_usd: float
    passage_usd: float
    app: Path
    index_partial: Path
    corpus_partial: Path
    index_final: Path
    corpus_final: Path
    previous_index: Path | None
    previous_corpus: Path
    log_path: Path
    base_generation: str | None = None
    new_contents: list[str] = field(default_factory=list)
    engine: object | None = None

    def report(self, stage: str, done: int = 0, total: int = 0) -> None:
        label = STAGES[stage]
        payload = {"stage": stage, "label": label, "done": done, "total": total}
        self.store.update_job(self.job_id, progress=payload)
        line = f"{label} {done}/{total}" if total else label
        write_log(self.log_path, line)


def execute(job_id: str, *, machine: Machine | None = None, engine_runner=None, library=None) -> None:
    """Chạy một job đến cùng. Ở chế độ giả thì không tạo engine và không đọc khóa."""
    store = Store(app_dir() / ("app.sqlite" if fake_enabled() else "chat.sqlite"))
    try:
        _execute_with_store(store, job_id, machine or Machine(), engine_runner, library)
    finally:
        store.close()


def _execute_with_store(store: Store, job_id: str, machine: Machine, engine_runner, library) -> None:
    job = store.get_job(job_id)
    if job is None:
        return
    if job.get("kind") == "delete":
        _execute_delete(store, job, machine, engine_runner, library)
        return
    upload = store.get_upload(job["upload_id"])
    if upload is None:
        _settle(store, job_id, status="failed", error=FAILED)
        return
    store.update_job(job_id, status="running", error=None)
    app = app_dir()
    generation = job["generation"]
    previous_index = index_dir()
    previous_corpus = corpus_dir()
    ctx = JobContext(
        store=store,
        job_id=job_id,
        upload_id=upload["id"],
        generation=generation,
        approved_usd=float(job["approved_usd"] or 0),
        passage_usd=float((upload.get("preview") or {}).get("estimate_usd") or 0),
        app=app,
        index_partial=app / "index" / f"{generation}.partial",
        corpus_partial=app / "corpus" / f"{generation}.partial",
        index_final=app / "index" / generation,
        corpus_final=app / "corpus" / generation,
        previous_index=previous_index,
        previous_corpus=previous_corpus,
        log_path=app / "uploads" / upload["id"] / "job.log",
        base_generation=current_generation(),
    )
    try:
        _require_resources(ctx, machine)
        ctx.report("copy")
        _ensure_copy(ctx)
        ctx.new_contents = _new_contents(ctx)
        _require_stable_passages(ctx)
        runner = engine_runner
        if runner is None:
            runner = _fake_runner if fake_enabled() else _real_runner
        runner(ctx)
        ctx.report("check")
        if ctx.previous_index is not None and not vectors_match(ctx.previous_index, ctx.index_partial):
            raise JobFailed(VECTOR_MESSAGE)
        if ctx.engine is not None:
            ctx.engine.prepare_retrieval_objects()
            ctx.engine.close()
            ctx.engine = None
        _promote(ctx)
        _settle(store, job_id, status="succeeded", error=None)
        try:
            _prune_old_indexes(app, store.unfinished_index_generations())
        except Exception as exc:  # noqa: BLE001 — đổi gen đã xong, dọn lỗi không được đổi trạng thái
            write_log(ctx.log_path, f"dọn gen cũ lỗi {type(exc).__name__}")
        write_log(ctx.log_path, "xong")
        if library is not None:
            library.reload()
    except CostOverrun as exc:
        _close_engine(ctx)
        _settle(store, job_id, status="needs_confirmation", revised_usd=exc.revised, error=exc.message)
        write_log(ctx.log_path, "cần xác nhận lại chi phí")
    except JobFailed as exc:
        _close_engine(ctx)
        _settle(store, job_id, status="failed", error=exc.message)
        write_log(ctx.log_path, "dừng")
    except Exception as exc:  # noqa: BLE001 — không ghi thông điệp gốc vào log
        _close_engine(ctx)
        _settle(store, job_id, status="failed", error=FAILED)
        write_log(ctx.log_path, f"dừng {type(exc).__name__}")


def _execute_delete(store: Store, job: dict, machine: Machine, engine_runner, library) -> None:
    job_id = job["id"]
    upload = store.get_upload(job["upload_id"])
    if upload is None:
        _settle(store, job_id, status="failed", error=DELETE_FAILED)
        return
    store.update_job(job_id, status="running", error=None)
    app = app_dir()
    generation = job["generation"]
    previous_index = index_dir()
    previous_corpus = corpus_dir()
    ctx = JobContext(
        store=store,
        job_id=job_id,
        upload_id=upload["id"],
        generation=generation,
        approved_usd=0,
        passage_usd=0,
        app=app,
        index_partial=app / "index" / f"{generation}.partial",
        corpus_partial=app / "corpus" / f"{generation}.partial",
        index_final=app / "index" / generation,
        corpus_final=app / "corpus" / generation,
        previous_index=previous_index,
        previous_corpus=previous_corpus,
        log_path=app / "uploads" / upload["id"] / "job.log",
        base_generation=current_generation(),
    )
    try:
        _require_resources(ctx, machine)
        ctx.report("copy")
        _ensure_delete_copy(ctx)
        _drop_upload_files(ctx)
        _require_remaining_passages(ctx)
        ctx.new_contents = _contents_to_delete(ctx)
        runner = engine_runner
        if runner is None:
            runner = _fake_delete_runner if fake_enabled() else _real_delete_runner
        runner(ctx)
        ctx.report("check")
        if ctx.previous_index is not None and _parquet_map(ctx.previous_index):
            if not vectors_are_subsequence(ctx.previous_index, ctx.index_partial):
                raise JobFailed(DELETE_VECTOR)
            if not chunk_keys_match_delete(ctx.previous_index, ctx.index_partial, ctx.new_contents):
                raise JobFailed(DELETE_VECTOR)
        real_delete = engine_runner is None and not fake_enabled()
        if engine_runner is not None and getattr(engine_runner, "__name__", "") == "run_real_delete":
            real_delete = True
        if real_delete:
            from .delete_engine import verify_deleted_index

            verify_deleted_index(ctx)
        elif ctx.engine is not None:
            ctx.engine.close()
            ctx.engine = None
        _promote(ctx)
        _settle(store, job_id, status="succeeded", error=None)
    except JobFailed as exc:
        _close_engine(ctx)
        _settle(store, job_id, status="failed", error=exc.message)
        write_log(ctx.log_path, "dừng")
    except Exception as exc:  # noqa: BLE001
        _close_engine(ctx)
        _settle(store, job_id, status="failed", error=DELETE_FAILED)
        write_log(ctx.log_path, f"dừng {type(exc).__name__}")
    else:
        try:
            write_log(ctx.log_path, "xong")
        except OSError as exc:
            write_log(app / "delete-cleanup.log", f"ghi log xóa lỗi {type(exc).__name__}")
        try:
            finish_delete_cleanup(app, upload["id"])
        except Exception as exc:  # noqa: BLE001 — đổi gen đã xong, dọn lỗi không được đổi trạng thái
            write_log(app / "delete-cleanup.log", f"dọn sau khi xóa lỗi {type(exc).__name__}")
        if library is not None:
            library.reload()


def _fake_delete_runner(ctx: JobContext) -> None:
    ctx.report("delete")


def _real_delete_runner(ctx: JobContext) -> None:
    from .delete_engine import run_real_delete

    run_real_delete(ctx)


def _ensure_delete_copy(ctx: JobContext) -> None:
    """Job xóa luôn chép lại từ gen hiện tại. Bản partial dở không được dùng lại."""
    current = current_generation()
    if ctx.corpus_final.exists() or ctx.index_final.exists():
        _rebase(ctx, current, delete=True)
        return
    _remove_partial(ctx.index_partial)
    _remove_partial(ctx.corpus_partial)
    _copy_tree(ctx.previous_index, ctx.index_partial)
    ctx.corpus_partial.mkdir(parents=True, exist_ok=True)
    for item in ctx.previous_corpus.glob("*.txt"):
        shutil.copy2(item, ctx.corpus_partial / item.name)
    _write_source(ctx.index_partial, current or "")
    ctx.base_generation = current
    (ctx.index_partial / "copy.done").write_text("ok\n", encoding="utf-8")


def upload_prefix(upload_id: str) -> str:
    return f"upload-{upload_id}__"


def _drop_upload_files(ctx: JobContext) -> None:
    prefix = upload_prefix(ctx.upload_id)
    for item in list(ctx.corpus_partial.glob("*.txt")):
        if item.name.startswith(prefix):
            item.unlink()


def _require_remaining_passages(ctx: JobContext) -> None:
    from vihippo.corpus import load_corpus

    prefix = upload_prefix(ctx.upload_id)
    old = load_corpus(ctx.previous_corpus, reference_date=reference_date())
    kept = load_corpus(ctx.corpus_partial, reference_date=reference_date())
    for pid, passage in old.passages.items():
        doc = old.docs.get(passage.doc_id)
        if doc and doc.file and doc.file.startswith(prefix):
            continue
        updated = kept.passages.get(pid)
        if updated is None or updated.content != passage.content:
            raise JobFailed(DELETE_PASSAGE)


def _contents_to_delete(ctx: JobContext) -> list[str]:
    from vihippo.corpus import load_corpus

    prefix = upload_prefix(ctx.upload_id)
    old = load_corpus(ctx.previous_corpus, reference_date=reference_date())
    kept = {passage.content for passage in load_corpus(ctx.corpus_partial, reference_date=reference_date()).passages.values()}
    found = []
    seen = set()
    for passage in old.passages.values():
        doc = old.docs.get(passage.doc_id)
        if not doc or not doc.file or not doc.file.startswith(prefix):
            continue
        if passage.content in kept or passage.content in seen:
            continue
        seen.add(passage.content)
        found.append(passage.content)
    return found


def vectors_are_subsequence(old_root: Path, new_root: Path) -> bool:
    old_files = _parquet_map(old_root)
    new_files = _parquet_map(new_root)
    if set(old_files) != set(new_files):
        return False
    for key, old_path in old_files.items():
        if not _subsequence_matches(old_path, new_files[key]):
            return False
    return True


def _subsequence_matches(old_path: Path, new_path: Path) -> bool:
    old = _Cursor(old_path)
    new = _Cursor(new_path)
    try:
        if new.total > old.total:
            return False
        pending_ids: list[str] = []
        pending_rows = None
        pending_at = 0

        def pull_new():
            nonlocal pending_ids, pending_rows, pending_at
            if pending_at < len(pending_ids):
                return True
            left = new.total - getattr(new, "_taken", 0)
            if left <= 0:
                return False
            take = min(512, left)
            pending_ids, pending_rows = new.take(take)
            new._taken = getattr(new, "_taken", 0) + take
            pending_at = 0
            return True

        if not pull_new() and new.total == 0:
            return True
        remaining = old.total
        matched = 0
        while remaining:
            take = min(512, remaining)
            old_ids, old_matrix = old.take(take)
            for index, hash_id in enumerate(old_ids):
                if pending_at >= len(pending_ids) and not pull_new():
                    break
                if pending_ids[pending_at] != hash_id:
                    continue
                if pending_rows[pending_at].tobytes() != old_matrix[index].tobytes():
                    return False
                pending_at += 1
                matched += 1
            remaining -= take
        return matched == new.total and (pending_at >= len(pending_ids) or not pending_ids)
    finally:
        old.close()
        new.close()


def chunk_keys_match_delete(old_root: Path, new_root: Path, deleted_contents: list[str]) -> bool:
    from hipporag.utils.misc_utils import compute_mdhash_id

    old_keys = _chunk_keys(old_root)
    new_keys = _chunk_keys(new_root)
    removed = {compute_mdhash_id(text, prefix="chunk-") for text in deleted_contents}
    return new_keys == old_keys - removed


def _chunk_keys(root: Path) -> set[str]:
    keys: set[str] = set()
    for path in root.rglob("vdb_chunk.parquet"):
        parquet = pq.ParquetFile(path, pre_buffer=False, buffer_size=1 << 20)
        try:
            for batch in parquet.iter_batches(batch_size=512, columns=["hash_id"], use_threads=False):
                keys.update(batch.column("hash_id").to_pylist())
        finally:
            parquet.close()
    return keys


def finish_delete_cleanup(app: Path, upload_id: str) -> None:
    folder = app / "uploads" / upload_id
    if folder.exists():
        shutil.rmtree(folder)
    _drop_old_upload_generations(app, upload_id)


def retry_delete_cleanup(store: Store) -> None:
    app = app_dir()
    for item in store.list_uploads():
        if item.get("status") != "deleted":
            continue
        try:
            finish_delete_cleanup(app, item["id"])
        except Exception as exc:  # noqa: BLE001
            write_log(app / "delete-cleanup.log", f"dọn lại {item['id']} lỗi {type(exc).__name__}")


def _drop_old_upload_generations(app: Path, upload_id: str) -> None:
    prefix = upload_prefix(upload_id)
    current = current_generation()
    for kind in ("index", "corpus"):
        root = app / kind
        if not root.is_dir():
            continue
        for path in root.iterdir():
            name = path.name
            if not path.is_dir() or not name.startswith("gen-") or not name[4:].isdigit():
                continue
            if name in {current, "gen-0001"}:
                continue
            if kind == "corpus" and any(item.name.startswith(prefix) for item in path.glob("*.txt")) or kind == "index" and _generation_has_upload(app / "corpus" / name, prefix):
                shutil.rmtree(path)


def _generation_has_upload(corpus: Path, prefix: str) -> bool:
    return corpus.is_dir() and any(item.name.startswith(prefix) for item in corpus.glob("*.txt"))


def _settle(store: Store, job_id: str, **fields) -> None:
    fields["pid"] = None
    fields["pid_created"] = None
    store.update_job(job_id, **fields)


def _close_engine(ctx: JobContext) -> None:
    engine = ctx.engine
    ctx.engine = None
    closer = getattr(engine, "close", None)
    if callable(closer):
        closer()


def _fake_runner(ctx: JobContext) -> None:
    """Không tạo engine, không đọc khóa, không gọi mạng."""
    total = len(ctx.new_contents)
    ctx.report("extract", total, total)
    ctx.report("embed")
    ctx.report("graph")


def _real_runner(ctx: JobContext) -> None:
    from .index_engine import run_real_index

    run_real_index(ctx)


def _require_resources(ctx: JobContext, machine: Machine) -> None:
    if ctx.previous_index is None or not ctx.previous_index.is_dir():
        raise JobFailed("Chưa có chỉ mục app để nối thêm. Chỉ mục cũ vẫn dùng được.")
    free_ram = machine.free_ram()
    if free_ram < MIN_FREE_RAM:
        raise JobFailed(LOW_RAM.format(free=_gb(free_ram)))
    needed = 2 * (_tree_size(ctx.previous_index) + _tree_size(ctx.previous_corpus))
    free_disk = machine.free_disk(ctx.app)
    if free_disk < needed:
        raise JobFailed(LOW_DISK.format(free=_gb(free_disk), need=_gb(needed)))


def _ensure_copy(ctx: JobContext) -> None:
    current = current_generation()
    if ctx.corpus_final.exists() or ctx.index_final.exists():
        _rebase(ctx, current)
        return
    marker = ctx.index_partial / "copy.done"
    if marker.is_file() and ctx.corpus_partial.is_dir():
        source = _read_source(ctx.index_partial)
        if source and current and source != current:
            _rebase(ctx, current)
            return
        ctx.base_generation = source or current
        _add_parts(ctx)
        _prepare_retry_openie(ctx.index_partial, _upload_chunk_ids(ctx.corpus_partial, ctx.upload_id))
        return
    _remove_partial(ctx.index_partial)
    _remove_partial(ctx.corpus_partial)
    _copy_tree(ctx.previous_index, ctx.index_partial)
    ctx.corpus_partial.mkdir(parents=True, exist_ok=True)
    for item in ctx.previous_corpus.glob("*.txt"):
        shutil.copy2(item, ctx.corpus_partial / item.name)
    _add_parts(ctx)
    _write_source(ctx.index_partial, current_generation() or "")
    ctx.base_generation = current_generation()
    marker.write_text("ok\n", encoding="utf-8")


def _rebase(ctx: JobContext, current: str | None, *, delete: bool = False) -> None:
    if not current or ctx.generation == current:
        raise JobFailed(STALE_CURRENT)
    generation = next_generation(ctx.app, store=ctx.store)
    index_partial = ctx.app / "index" / f"{generation}.partial"
    corpus_partial = ctx.app / "corpus" / f"{generation}.partial"
    try:
        _copy_tree(ctx.app / "index" / current, index_partial)
        corpus_partial.mkdir(parents=True, exist_ok=True)
        for item in (ctx.app / "corpus" / current).glob("*.txt"):
            shutil.copy2(item, corpus_partial / item.name)
        if not delete:
            # Nếu đích trùng tên, kết quả của job vẫn ở bản .partial đã chép xong.
            copied = (ctx.index_partial / "copy.done").is_file()
            old_index = ctx.index_partial if copied else ctx.index_final
            old_corpus = ctx.corpus_partial if ctx.corpus_partial.is_dir() else ctx.corpus_final
            allowed = _upload_chunk_ids(old_corpus, ctx.upload_id)
            _prepare_retry_openie(old_index, allowed)
            _transfer_openie(old_index, index_partial, allowed)
        _write_source(index_partial, current)
        (index_partial / "copy.done").write_text("ok\n", encoding="utf-8")
    except Exception:
        _remove_partial(index_partial)
        _remove_partial(corpus_partial)
        raise
    old_generation = ctx.generation
    ctx.store.update_job(ctx.job_id, generation=generation)
    ctx.previous_index = ctx.app / "index" / current
    ctx.previous_corpus = ctx.app / "corpus" / current
    ctx.base_generation = current
    ctx.generation = generation
    ctx.index_partial = index_partial
    ctx.corpus_partial = corpus_partial
    ctx.index_final = ctx.app / "index" / generation
    ctx.corpus_final = ctx.app / "corpus" / generation
    if not delete:
        _add_parts(ctx)
    cancel_generation(ctx.app, old_generation, store=ctx.store, job_id=ctx.job_id)


def _require_stable_passages(ctx: JobContext) -> None:
    from vihippo.corpus import load_corpus

    old = load_corpus(ctx.previous_corpus, reference_date=reference_date())
    merged = load_corpus(ctx.corpus_partial, reference_date=reference_date())
    for pid, passage in old.passages.items():
        updated = merged.passages.get(pid)
        if updated is None or updated.content != passage.content:
            raise JobFailed(PASSAGE_CHANGED)


def _upload_chunk_ids(corpus_path: Path, upload_id: str) -> set[str]:
    from hipporag.utils.misc_utils import compute_mdhash_id

    from vihippo.corpus import load_corpus

    if not corpus_path.is_dir():
        return set()
    merged = load_corpus(corpus_path, reference_date=reference_date())
    prefix = f"upload-{upload_id}__"
    return {
        compute_mdhash_id(passage.content, prefix="chunk-")
        for passage in merged.passages.values()
        if (doc := merged.docs.get(passage.doc_id)) and doc.file and doc.file.startswith(prefix)
    }


def _prepare_retry_openie(root: Path, allowed: set[str]) -> None:
    failed = _failure_ids(root)
    if not failed:
        return
    foreign = failed - allowed
    if foreign:
        raise JobFailed(FOREIGN_OPENIE)
    for path in _openie_documents(root):
        _drop_openie_rows(path, failed)
    for path in root.rglob("openie_failures.json"):
        if path.is_file():
            _atomic_json(path, {"count": 0, "chunks": {}})


def _transfer_openie(old_root: Path, new_root: Path, allowed: set[str]) -> None:
    new_files = {path.relative_to(new_root).as_posix(): path for path in _openie_documents(new_root)}
    for path in _openie_documents(old_root):
        relative = path.relative_to(old_root).as_posix()
        target = new_files.get(relative)
        if target is None or not target.is_file():
            continue
        old_payload = json.loads(path.read_text(encoding="utf-8"))
        new_payload = json.loads(target.read_text(encoding="utf-8"))
        if old_payload.get("provenance") != new_payload.get("provenance"):
            raise JobFailed(PROVENANCE_MISMATCH)
        docs = list(new_payload.get("docs") or [])
        present = {row.get("idx") for row in docs}
        moved = [
            row for row in (old_payload.get("docs") or [])
            if row.get("idx") in allowed and row.get("idx") not in present
        ]
        if not moved:
            continue
        docs.extend(moved)
        new_payload["docs"] = docs
        new_payload["avg_ent_chars"], new_payload["avg_ent_words"] = _openie_averages(docs)
        _atomic_json(target, new_payload)


def _drop_openie_rows(path: Path, failed: set[str]) -> None:
    payload = json.loads(path.read_text(encoding="utf-8"))
    docs = [row for row in (payload.get("docs") or []) if row.get("idx") not in failed]
    if len(docs) == len(payload.get("docs") or []):
        return
    payload["docs"] = docs
    payload["avg_ent_chars"], payload["avg_ent_words"] = _openie_averages(docs)
    _atomic_json(path, payload)


def _openie_documents(root: Path) -> list[Path]:
    if not root.is_dir():
        return []
    return [
        path for path in root.rglob("openie_*.json")
        if path.is_file() and (path.name == "openie_state.json" or path.name.startswith("openie_results_"))
    ]


def _failure_ids(root: Path) -> set[str]:
    found: set[str] = set()
    if not root.is_dir():
        return found
    for path in root.rglob("openie_failures.json"):
        if not path.is_file():
            continue
        chunks = json.loads(path.read_text(encoding="utf-8")).get("chunks") or {}
        found.update(str(key) for key in chunks)
    return found


def _openie_averages(docs: list[dict]) -> tuple[float, float]:
    entities = [entity for row in docs for entity in (row.get("extracted_entities") or [])]
    if not entities:
        return 0, 0
    chars = sum(len(entity) for entity in entities)
    words = sum(len(str(entity).split()) for entity in entities)
    count = len(entities)
    return round(chars / count, 4), round(words / count, 4)


def _atomic_json(path: Path, payload: dict) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    os.replace(temporary, path)


def _write_source(partial: Path, generation: str) -> None:
    _atomic_json(partial / "source.json", {"generation": generation})


def _read_source(partial: Path) -> str | None:
    path = partial / "source.json"
    if not path.is_file():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8")).get("generation")
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, str) and value else None


def _add_parts(ctx: JobContext) -> None:
    parts = ctx.app / "uploads" / ctx.upload_id / "parts"
    ctx.corpus_partial.mkdir(parents=True, exist_ok=True)
    if not parts.is_dir():
        return
    for item in parts.glob("*.txt"):
        shutil.copy2(item, ctx.corpus_partial / item.name)


def _new_contents(ctx: JobContext) -> list[str]:
    from vihippo.corpus import load_corpus

    old = {passage.content for passage in load_corpus(ctx.previous_corpus, reference_date=reference_date()).passages.values()}
    merged = load_corpus(ctx.corpus_partial, reference_date=reference_date())
    found = []
    prefix = f"upload-{ctx.upload_id}__"
    for passage in merged.passages.values():
        doc = merged.docs.get(passage.doc_id)
        if doc and doc.file and doc.file.startswith(prefix) and passage.content not in old:
            found.append(passage.content)
    return found


def _promote(ctx: JobContext) -> None:
    live = current_generation()
    if ctx.base_generation and live != ctx.base_generation:
        raise JobFailed(STALE_CURRENT)
    if ctx.corpus_final.exists() or ctx.index_final.exists():
        raise JobFailed(GENERATION_EXISTS)
    # Corpus luôn được đổi tên trước. Dấu này xác nhận chủ của gen khi chưa ghi current.json.
    (ctx.corpus_partial / ".job-id").write_text(ctx.job_id, encoding="utf-8")
    os.replace(ctx.corpus_partial, ctx.corpus_final)
    os.replace(ctx.index_partial, ctx.index_final)
    _write_current(ctx.app, ctx.generation, ctx.job_id)


def _write_current(app: Path, generation: str, job_id: str) -> None:
    payload = {
        "generation": generation,
        "job_id": job_id,
        "corpus": f"corpus/{generation}",
        "index": f"index/{generation}",
    }
    tmp = app / "current.json.tmp"
    final = app / "current.json"
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, final)


def _prune_old_indexes(app: Path, unfinished: set[str]) -> None:
    root = (app / "index").resolve()
    if not root.is_dir():
        return
    gens = []
    for path in root.iterdir():
        name = path.name
        if path.is_dir() and name.startswith("gen-") and name[4:].isdigit():
            gens.append((int(name[4:]), path))
    gens.sort()
    current = current_generation()
    for _number, path in gens[:-2]:
        if path.name == current or path.name in unfinished:
            continue
        resolved = path.resolve()
        if resolved.parent == root:
            shutil.rmtree(resolved)


def next_generation(app: Path | None = None, *, store: Store | None = None) -> str:
    app = app or app_dir()
    names = {current_state(app).get("generation") or ""}
    if store is not None:
        names.update(store.job_generations())
    else:
        db = app / ("app.sqlite" if fake_enabled() else "chat.sqlite")
        if db.is_file():
            with closing(Store(db)) as existing:
                names.update(existing.job_generations())
    for kind in ("index", "corpus"):
        root = app / kind
        if root.is_dir():
            names.update(path.name.removesuffix(".partial") for path in root.iterdir())
    numbers = (int(name[4:]) for name in names if name.startswith("gen-") and name[4:].isdigit())
    return f"gen-{max(numbers, default=0) + 1:04d}"


def retry_generation(store: Store, job: dict) -> str:
    generation = job.get("generation")
    if not generation or generation == current_generation() or generation in store.job_generations(exclude_job_id=job["id"]):
        return next_generation(store=store)
    return generation


def cancel_generation(app: Path, generation: str, *, store: Store | None = None, job_id: str = "") -> None:
    if not generation or not generation.startswith("gen-") or not generation[4:].isdigit():
        raise JobFailed("Không xác định được bản sao tạm.")
    current = current_state(app).get("generation")
    if generation == current or (store is not None and generation in store.job_generations(exclude_job_id=job_id)):
        return
    owner = app / "corpus" / generation / ".job-id"
    owned = current and job_id and owner.is_file() and owner.read_text(encoding="utf-8") == job_id
    for kind in ("index", "corpus"):
        partial = app / kind / f"{generation}.partial"
        _remove_partial_retry(partial)
        final = app / kind / generation
        if owned and final.is_dir():
            os.replace(final, partial)
            _remove_partial_retry(partial)


def reconcile_jobs(store: Store) -> None:
    job = store.running_job()
    if job is None:
        return
    current = current_state()
    if job.get("generation") and job["generation"] == current.get("generation") and job["id"] == current.get("job_id"):
        _settle(store, job["id"], status="succeeded", error=None)
        return
    pid = job.get("pid")
    if pid and process_matches(int(pid), job.get("pid_created")):
        return
    if not pid and _age_seconds(job["updated_at"]) < 15:
        return
    message = DELETE_INTERRUPTED if job.get("kind") == "delete" else INTERRUPTED
    _settle(store, job["id"], status="interrupted", error=message)


def spawn_job(job_id: str) -> tuple[int, int | None]:
    env = os.environ.copy()
    proc = subprocess.Popen([sys.executable, "-m", "vihippo.chat.index_job", job_id], env=env, cwd=str(ROOT))
    pid = int(proc.pid)
    return pid, process_created_at(pid)


def stop_process(pid: int, created: int | None = None) -> bool:
    if not process_matches(pid, created):
        return False
    os.kill(pid, signal.SIGTERM)
    return True


def wait_process_exit(pid: int, timeout: float = 5) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not pid_alive(pid):
            return True
        time.sleep(0.05)
    return not pid_alive(pid)


def vectors_match(old_root: Path, new_root: Path) -> bool:
    old_files = _parquet_map(old_root)
    if not old_files:
        return True
    new_files = _parquet_map(new_root)
    if not set(old_files).issubset(new_files):
        return False
    for key, old_path in old_files.items():
        if not _prefix_matches(old_path, new_files[key]):
            return False
    return True


def _parquet_map(root: Path) -> dict[str, Path]:
    if not root.is_dir():
        return {}
    return {
        path.relative_to(root).as_posix(): path
        for path in root.rglob("vdb_*.parquet")
        if path.is_file()
    }


def _prefix_matches(old_path: Path, new_path: Path) -> bool:
    old = _Cursor(old_path)
    new = _Cursor(new_path)
    try:
        if new.total < old.total:
            return False
        remaining = old.total
        while remaining:
            take = min(512, remaining)
            old_ids, old_matrix = old.take(take)
            new_ids, new_matrix = new.take(take)
            if old_ids != new_ids or old_matrix.tobytes() != new_matrix.tobytes():
                return False
            remaining -= take
        return True
    finally:
        old.close()
        new.close()


class _Cursor:
    def __init__(self, path: Path):
        self.file = pq.ParquetFile(path, pre_buffer=False, buffer_size=1 << 20)
        self.total = self.file.metadata.num_rows
        self._iter = self.file.iter_batches(batch_size=512, columns=["hash_id", "embedding"], use_threads=False)
        self.ids: list[str] = []
        self.matrix = None
        self.offset = 0

    def take(self, count: int):
        import numpy as np

        ids: list[str] = []
        parts = []
        while len(ids) < count:
            if self.matrix is None or self.offset >= len(self.ids):
                batch = next(self._iter)
                self.ids = batch.column("hash_id").to_pylist()
                self.matrix = _vectors(batch.column("embedding"), "compare")
                self.offset = 0
            piece = min(count - len(ids), len(self.ids) - self.offset)
            ids.extend(self.ids[self.offset:self.offset + piece])
            parts.append(self.matrix[self.offset:self.offset + piece])
            self.offset += piece
        matrix = parts[0] if len(parts) == 1 else np.vstack(parts)
        return ids, matrix

    def close(self) -> None:
        self.file.close()


def write_log(path: Path, text: str) -> None:
    lowered = text.lower()
    if any(token in lowered for token in ("sk-", "api_key", "api-key", "endpoint", "openai.azure", "azure.com")):
        text = "bỏ một dòng vì có thể chứa bí mật"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(text + "\n")


def free_ram_bytes() -> int:
    if os.name != "nt":
        page = os.sysconf("SC_AVPHYS_PAGES")
        size = os.sysconf("SC_PAGE_SIZE")
        return int(page) * int(size)
    class MemoryStatus(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    status = MemoryStatus()
    status.dwLength = ctypes.sizeof(MemoryStatus)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        raise OSError("không đọc được bộ nhớ trống")
    return int(status.ullAvailPhys)


def free_disk_bytes(path: Path) -> int:
    probe = path if path.exists() else path.parent
    probe.mkdir(parents=True, exist_ok=True)
    return int(shutil.disk_usage(probe).free)


class _FileTime(ctypes.Structure):
    _fields_ = [("dwLowDateTime", ctypes.c_ulong), ("dwHighDateTime", ctypes.c_ulong)]


def _filetime_to_int(value: _FileTime) -> int:
    return (int(value.dwHighDateTime) << 32) | int(value.dwLowDateTime)


def _open_process(pid: int):
    if os.name != "nt" or not pid:
        return None
    handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, int(pid))
    return handle or None


def process_created_at(pid: int) -> int | None:
    if not pid:
        return None
    if os.name != "nt":
        stat = Path(f"/proc/{int(pid)}/stat")
        if not stat.is_file():
            return None
        try:
            fields = stat.read_text(encoding="utf-8").rsplit(")", 1)[1].split()
            return int(fields[19])
        except (OSError, IndexError, ValueError):
            return None
    handle = _open_process(pid)
    if not handle:
        return None
    created, exited, kernel, user = _FileTime(), _FileTime(), _FileTime(), _FileTime()
    try:
        if not ctypes.windll.kernel32.GetProcessTimes(
            handle, ctypes.byref(created), ctypes.byref(exited), ctypes.byref(kernel), ctypes.byref(user)
        ):
            return None
        return _filetime_to_int(created)
    finally:
        ctypes.windll.kernel32.CloseHandle(handle)


def process_matches(pid: int, created: int | None) -> bool:
    if not pid or created is None or not pid_alive(pid):
        return False
    actual = process_created_at(pid)
    return actual is not None and int(actual) == int(created)


def pid_alive(pid: int) -> bool:
    if not pid:
        return False
    if os.name != "nt":
        try:
            os.kill(pid, 0)
        except OSError:
            return False
        return True
    handle = _open_process(pid)
    if not handle:
        return False
    code = ctypes.c_ulong()
    try:
        if not ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
            return False
        return int(code.value) == STILL_ACTIVE
    finally:
        ctypes.windll.kernel32.CloseHandle(handle)


def _age_seconds(stamp: str) -> float:
    then = datetime.fromisoformat(stamp)
    if then.tzinfo is None:
        then = then.replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - then).total_seconds()


def _gb(amount: int) -> str:
    return f"{amount / (1024 ** 3):.1f}".replace(".", ",")


def _tree_size(path: Path | None) -> int:
    if path is None or not path.exists():
        return 0
    total = 0
    for item in path.rglob("*"):
        if item.is_file() and not item.name.endswith(".lock"):
            total += item.stat().st_size
    return total


def _copy_tree(src: Path, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    for item in src.rglob("*"):
        if item.name.endswith(".lock"):
            continue
        target = dest / item.relative_to(src)
        if item.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, target)


def _remove_partial_retry(path: Path) -> None:
    if not path.exists():
        return
    deadline = time.monotonic() + 5
    while True:
        try:
            _remove_partial(path)
            return
        except OSError as exc:
            if time.monotonic() >= deadline:
                raise JobFailed(PARTIAL_BUSY) from exc
            time.sleep(0.25)


def _remove_partial(path: Path) -> None:
    if not path.exists():
        return
    resolved = path.resolve()
    if resolved.parent.parent != app_dir().resolve() or not resolved.name.endswith(".partial"):
        raise JobFailed("Từ chối xóa thư mục ngoài bản sao tạm.")
    if resolved.is_dir():
        shutil.rmtree(resolved)
