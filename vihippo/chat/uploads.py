"""Route tải lên. Xem trước chạy cục bộ; job nằm ở tiến trình khác."""
from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from .ingest import MAX_BYTES, build_preview, check_bytes, convert_file, note_appendix, refusal, suffix_of, write_parts
from .jobs import (
    JobFailed,
    cancel_generation,
    next_generation,
    reconcile_jobs,
    retry_delete_cleanup,
    retry_generation,
    spawn_job,
    stop_process,
    wait_process_exit,
)
from .paths import app_dir, corpus_dir, current_generation

INDEXING = "Đang lập chỉ mục. Chat tạm dừng cho đến khi xong."
DELETING = "Đang xóa văn bản. Chat tạm dừng cho đến khi xong."
REUSABLE = {"failed", "interrupted", "needs_confirmation"}
CONVERT_CODES = {"no_text", "timeout", "convert_failed"}


class IndexIn(BaseModel):
    estimate_usd: float


def sync_runtime(app: FastAPI) -> None:
    store = app.state.store
    service = app.state.service
    library = app.state.library
    reconcile_jobs(store)
    retry_delete_cleanup(store)
    if store.running_job():
        service.begin_indexing()
        return
    release = getattr(service, "release_indexing", None)
    if callable(release):
        release()
    current = corpus_dir()
    if not getattr(library, "_pinned_corpus", False) and Path(library.corpus_path).resolve() != current.resolve():
        library.reload()


def status_payload(app: FastAPI) -> dict:
    sync_runtime(app)
    payload = app.state.service.status()
    running = app.state.store.running_job()
    if running:
        payload["engine"] = "indexing"
        payload["upload_id"] = running["upload_id"]
        payload["job_id"] = running["id"]
        payload["job_kind"] = running.get("kind") or "index"
        payload["job_progress"] = running.get("progress")
    return payload


def busy_message(store) -> str:
    job = store.running_job()
    if job and job.get("kind") == "delete":
        return DELETING
    return INDEXING


def register_upload_routes(app: FastAPI) -> None:
    store = app.state.store

    def present(upload_id: str) -> dict:
        item = store.get_upload(upload_id)
        if item is None:
            raise HTTPException(404, "Không tìm thấy lần tải lên.")
        return {
            "id": item["id"],
            "original_name": item["original_name"],
            "status": item["status"],
            "created_at": item["created_at"],
            "preview": item.get("preview"),
            "job": store.latest_job(upload_id),
        }

    @app.get("/api/uploads")
    def list_uploads():
        sync_runtime(app)
        return [present(item["id"]) for item in store.list_uploads()]

    @app.post("/api/uploads")
    async def create_upload(file: UploadFile):
        name = file.filename or ""
        data, too_big = await _read_capped(file, MAX_BYTES)
        return await run_in_threadpool(_store_upload, name, data, too_big)

    def _store_upload(name: str, data: bytes, too_big: bool) -> dict:
        sync_runtime(app)
        problem = refusal("too_large") if too_big else check_bytes(name, data)
        suffix = suffix_of(name) or ".bin"
        row = store.create_upload(name, "", "received", None)
        upload_id = row["id"]
        folder = app_dir() / "uploads" / upload_id
        folder.mkdir(parents=True, exist_ok=True)
        if problem:
            store.update_upload(upload_id, status="refused", preview=_empty_preview(problem))
            return present(upload_id)
        source = folder / f"source{suffix}"
        source.write_bytes(data)
        store.update_upload(upload_id, stored_name=str(source))
        try:
            converted = convert_file(source)
        except Exception:  # noqa: BLE001 — không đưa thông điệp thư viện ra HTTP
            converted = {"ok": False, "code": "convert_failed"}
        if not converted.get("ok"):
            code = converted.get("code") if converted.get("code") in CONVERT_CODES else "convert_failed"
            store.update_upload(upload_id, status="refused", preview=_empty_preview(refusal(code)))
            return present(upload_id)
        parts = converted.get("parts") or []
        part_dir = folder / "parts"
        write_parts(upload_id, parts, part_dir)
        note_appendix(part_dir, upload_id, parts)
        preview = build_preview(upload_id, part_dir)
        status = "previewed" if preview.get("can_index") else "refused"
        store.update_upload(upload_id, status=status, preview=preview)
        return present(upload_id)

    @app.get("/api/uploads/{upload_id}")
    def get_upload(upload_id: str):
        sync_runtime(app)
        return present(upload_id)

    @app.delete("/api/uploads/{upload_id}")
    def delete_upload(upload_id: str):
        sync_runtime(app)
        if store.get_upload(upload_id) is None:
            raise HTTPException(404, "Không tìm thấy lần tải lên.")
        job = store.latest_job(upload_id)
        if job and job["status"] == "running":
            raise HTTPException(409, "Chỉ xóa được lần tải lên khi chưa lập chỉ mục.")
        if _corpus_has_upload(upload_id):
            raise HTTPException(409, "Văn bản đã lập chỉ mục vẫn còn trong kho. Hãy xóa văn bản trước.")
        if job and job.get("generation") and job["status"] not in {"succeeded", "cancelled"}:
            cancel_generation(app_dir(), job["generation"], store=store, job_id=job["id"])
        _remove_tree(app_dir() / "uploads" / upload_id)
        store.delete_upload(upload_id)
        return {"ok": True}

    @app.get("/api/uploads/{upload_id}/file")
    def download_upload(upload_id: str):
        item = store.get_upload(upload_id)
        if item is None or not item["stored_name"]:
            raise HTTPException(404, "Không tìm thấy tệp.")
        path = Path(item["stored_name"])
        root = (app_dir() / "uploads" / upload_id).resolve()
        try:
            path.resolve().relative_to(root)
        except ValueError:
            raise HTTPException(404, "Không tìm thấy tệp.") from None
        if not path.is_file():
            raise HTTPException(404, "Không tìm thấy tệp.")
        return FileResponse(path, filename=Path(item["original_name"]).name or path.name)

    @app.post("/api/uploads/{upload_id}/index")
    async def start_index(upload_id: str, body: IndexIn):
        return await run_in_threadpool(_start_index, upload_id, body)

    def _start_index(upload_id: str, body: IndexIn):
        sync_runtime(app)
        item = store.get_upload(upload_id)
        if item is None:
            raise HTTPException(404, "Không tìm thấy lần tải lên.")
        if item.get("status") == "indexed" or _corpus_has_upload(upload_id):
            raise HTTPException(409, "Văn bản này đã được lập chỉ mục.")
        preview = _refresh_preview(store, item)
        if not preview.get("can_index"):
            reason = (preview.get("refusal") or {}).get("message") or "Bản xem trước không cho lập chỉ mục."
            raise HTTPException(409, reason)
        busy = "Đang có một lần lập chỉ mục. Hãy đợi xong rồi thử lại."
        app.state.ask_lock.acquire()
        try:
            if store.running_job():
                raise HTTPException(409, busy)
            job = store.latest_job(upload_id)
            expected = float(preview.get("estimate_usd") or 0)
            if job and job["status"] == "needs_confirmation" and job.get("revised_usd") is not None:
                expected = float(job["revised_usd"])
            if abs(float(body.estimate_usd) - expected) > 1e-6:
                raise HTTPException(409, "Chi phí ước tính đã đổi. Hãy xem lại trước khi lập chỉ mục.")
            if job and job["status"] == "succeeded":
                raise HTTPException(409, "Văn bản này đã được lập chỉ mục.")
            app.state.service.begin_indexing()
            try:
                if job and job.get("kind") == "index" and job["status"] in REUSABLE:
                    generation = retry_generation(store, job)
                    store.update_job(
                        job["id"],
                        status="running",
                        approved_usd=float(body.estimate_usd),
                        error=None,
                        generation=generation,
                        progress={"stage": "copy", "label": "sao chép", "done": 0, "total": 0},
                    )
                    job_id = job["id"]
                else:
                    created = store.create_job(upload_id, next_generation(store=store), float(body.estimate_usd))
                    job_id = created["id"]
            except sqlite3.IntegrityError:
                if store.running_job() is None:
                    release = getattr(app.state.service, "release_indexing", None)
                    if callable(release):
                        release()
                raise HTTPException(409, busy) from None
            try:
                pid, created = spawn_job(job_id)
            except Exception:  # noqa: BLE001
                store.update_job(job_id, status="failed", error="Không mở được tiến trình lập chỉ mục. Chỉ mục cũ vẫn dùng được.", pid=None, pid_created=None)
                release = getattr(app.state.service, "release_indexing", None)
                if callable(release):
                    release()
                raise HTTPException(500, "Không mở được tiến trình lập chỉ mục. Chỉ mục cũ vẫn dùng được.") from None
            store.update_job(job_id, pid=pid, pid_created=created)
        finally:
            app.state.ask_lock.release()
        return store.get_job(job_id)

    @app.post("/api/uploads/{upload_id}/cancel")
    def cancel_upload(upload_id: str):
        sync_runtime(app)
        job = store.latest_job(upload_id)
        if job is None:
            raise HTTPException(404, "Không có job để hủy.")
        if job["status"] == "succeeded":
            raise HTTPException(409, "Đã lập chỉ mục xong, không hủy được.")
        if job["status"] == "cancelled":
            return job
        pid = int(job["pid"]) if job["status"] == "running" and job.get("pid") else 0
        if pid and stop_process(pid, job.get("pid_created")) and not wait_process_exit(pid):
            raise HTTPException(409, "Tiến trình chưa thoát nên chưa xóa bản sao tạm. Hãy thử lại.")
        if job.get("generation"):
            try:
                cancel_generation(app_dir(), job["generation"], store=store, job_id=job["id"])
            except JobFailed as exc:
                raise HTTPException(409, exc.message) from None
        store.update_job(job["id"], status="cancelled", error=None, pid=None, pid_created=None)
        release = getattr(app.state.service, "release_indexing", None)
        if callable(release):
            release()
        return store.get_job(job["id"])

    @app.get("/api/jobs/{job_id}")
    def get_job(job_id: str):
        sync_runtime(app)
        job = store.get_job(job_id)
        if job is None:
            raise HTTPException(404, "Không tìm thấy job.")
        return job


def _refresh_preview(store, item: dict) -> dict:
    preview = dict(item.get("preview") or {})
    current = current_generation()
    if preview.get("generation") == current:
        return preview
    rebuilt = build_preview(item["id"], app_dir() / "uploads" / item["id"] / "parts")
    status = "previewed" if rebuilt.get("can_index") else "refused"
    store.update_upload(item["id"], status=status, preview=rebuilt)
    changed = (
        not rebuilt.get("can_index")
        or rebuilt.get("new_passages") != preview.get("new_passages")
        or abs(float(rebuilt.get("estimate_usd") or 0) - float(preview.get("estimate_usd") or 0)) > 1e-6
        or (rebuilt.get("status_changes") or []) != (preview.get("status_changes") or [])
    )
    if changed:
        reason = rebuilt.get("refusal") or {}
        message = reason.get("message") or "Bản xem trước đã đổi vì kho văn bản vừa được cập nhật. Hãy xem lại trước khi lập chỉ mục."
        raise HTTPException(409, {"message": message, "preview": rebuilt})
    return rebuilt


def _empty_preview(problem: dict) -> dict:
    return {
        "documents": [],
        "relations": [],
        "warnings": [],
        "status_changes": [],
        "new_passages": 0,
        "estimate_usd": 0,
        "estimate_label": "khoảng 0,00 USD",
        "can_index": False,
        "refusal": problem,
        "duplicate": None,
    }


async def _read_capped(upload: UploadFile, limit: int) -> tuple[bytes, bool]:
    chunks: list[bytes] = []
    total = 0
    while True:
        block = await upload.read(1024 * 1024)
        if not block:
            return b"".join(chunks), False
        if total + len(block) > limit:
            return b"", True
        chunks.append(block)
        total += len(block)


def _corpus_has_upload(upload_id: str) -> bool:
    folder = corpus_dir()
    prefix = f"upload-{upload_id}__"
    return any(path.is_file() for path in folder.glob(f"{prefix}*"))


def _remove_tree(path: Path) -> None:
    root = (app_dir() / "uploads").resolve()
    resolved = path.resolve()
    try:
        resolved.relative_to(root)
    except ValueError:
        return
    if resolved.is_dir():
        shutil.rmtree(resolved)
