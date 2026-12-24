"""FastAPI: hội thoại, SSE, thư viện văn bản, phục vụ bản build UI."""
from __future__ import annotations

import json
import logging
import os
import threading
import traceback
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool
from starlette.middleware.base import BaseHTTPMiddleware

from .errors import GENERIC_FAILURE, INDEX_MISMATCH, MISSING_INDEX, ChatError
from .fake import FakeService
from .jobs import next_generation, retry_generation, spawn_job
from .library import Library
from .paths import UI_DIST, app_dir, fake_enabled
from .service import RealService
from .store import Store
from .uploads import busy_message, register_upload_routes, status_payload, sync_runtime

log = logging.getLogger("vihippo.chat")

WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
DEFAULT_PORT = 8766


class MessageIn(BaseModel):
    content: str = Field(min_length=1, max_length=2000)
    retry_message_id: str | None = None
    school: str | None = Field(default=None, max_length=200)


class TitleIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)


def _port() -> int:
    try:
        return int(os.getenv("VIHIPPO_CHAT_PORT", str(DEFAULT_PORT)))
    except ValueError:
        return DEFAULT_PORT


def allowed_hosts() -> set[str]:
    port = _port()
    hosts = {
        f"127.0.0.1:{port}",
        f"localhost:{port}",
        "127.0.0.1:5173",
        "localhost:5173",
        "127.0.0.1",
        "localhost",
    }
    extra = os.getenv("VIHIPPO_CHAT_ALLOWED_HOSTS", "")
    hosts.update(h.strip() for h in extra.split(",") if h.strip())
    return hosts


def allowed_origins() -> set[str]:
    port = _port()
    origins = {
        f"http://127.0.0.1:{port}",
        f"http://localhost:{port}",
        "http://127.0.0.1:5173",
        "http://localhost:5173",
    }
    extra = os.getenv("VIHIPPO_CHAT_ALLOWED_ORIGINS", "")
    origins.update(o.strip() for o in extra.split(",") if o.strip())
    return origins


class LocalGuard(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        host = (request.headers.get("host") or "").split("%")[0].strip().lower()
        if host not in {h.lower() for h in allowed_hosts()}:
            return JSONResponse({"detail": "Host không hợp lệ."}, status_code=403)
        if request.method in WRITE_METHODS:
            origin = request.headers.get("origin")
            if origin:
                parsed = urlparse(origin)
                origin_norm = f"{parsed.scheme}://{parsed.netloc}".lower()
                if origin_norm not in {o.lower() for o in allowed_origins()}:
                    return JSONResponse({"detail": "Origin không hợp lệ."}, status_code=403)
        return await call_next(request)


def _sse(event: str, data) -> str:
    payload = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False)
    return f"event: {event}\ndata: {payload}\n\n"


def create_app(service=None, store: Store | None = None, library: Library | None = None) -> FastAPI:
    library = library or Library()
    if service is None:
        service = FakeService(library) if fake_enabled() else RealService(library)
    if store is None:
        db_name = "app.sqlite" if getattr(service, "fake", False) else "chat.sqlite"
        store = Store(app_dir() / db_name)

    app = FastAPI(title="ViHippo Chat", docs_url=None, redoc_url=None)
    app.add_middleware(LocalGuard)
    app.state.service = service
    app.state.store = store
    app.state.library = library
    app.state.ask_lock = threading.Lock()

    @app.get("/api/status")
    def status():
        return status_payload(app)

    register_upload_routes(app)

    @app.get("/api/conversations")
    def list_conversations():
        return store.list_conversations()

    @app.post("/api/conversations")
    def create_conversation():
        return store.create_conversation()

    @app.get("/api/conversations/{conv_id}")
    def get_conversation(conv_id: str):
        item = store.get_conversation(conv_id)
        if item is None:
            raise HTTPException(404, "Không tìm thấy cuộc trò chuyện.")
        return item

    @app.patch("/api/conversations/{conv_id}")
    def rename_conversation(conv_id: str, body: TitleIn):
        item = store.rename_conversation(conv_id, body.title)
        if item is None:
            raise HTTPException(404, "Không tìm thấy cuộc trò chuyện.")
        return item

    @app.delete("/api/conversations/{conv_id}")
    def delete_conversation(conv_id: str):
        if not store.delete_conversation(conv_id):
            raise HTTPException(404, "Không tìm thấy cuộc trò chuyện.")
        return {"ok": True}

    @app.post("/api/conversations/{conv_id}/messages")
    async def post_message(conv_id: str, body: MessageIn, request: Request):
        content = body.content.strip()
        if not content:
            raise HTTPException(422, "Hãy nhập câu hỏi.")
        if not store.conversation_exists(conv_id):
            raise HTTPException(404, "Không tìm thấy cuộc trò chuyện.")
        sync_runtime(app)
        engine = service.status().get("engine")
        if engine == "indexing" or store.running_job():
            raise HTTPException(409, busy_message(store))
        if engine == "missing" and not getattr(service, "fake", False):
            raise HTTPException(503, MISSING_INDEX)
        if engine == "mismatch" and not getattr(service, "fake", False):
            raise HTTPException(503, INDEX_MISMATCH)

        school = (body.school or "").strip()
        if school and school not in {item["name"] for item in library.list_schools()}:
            raise HTTPException(422, f"Kho không còn văn bản của {school}. Hãy chọn trường khác.")
        scope = {"school": school} if school else {}

        history = store.history_pairs(conv_id, 3)
        existing = store.get_conversation(conv_id)
        last = existing["messages"][-1] if existing and existing["messages"] else None
        retrying = bool(last and last["role"] == "user")
        if body.retry_message_id:
            if not retrying or last["id"] != body.retry_message_id:
                raise HTTPException(409, "Chỉ thử lại được câu hỏi cuối chưa có trả lời.")
            content = last["content"]
        elif not (retrying and last["content"] == content):
            store.add_user_message(conv_id, content)

        async def events():
            stages: list[str] = []

            def on_stage(name: str):
                stages.append(name)

            def work():
                with app.state.ask_lock:
                    sync_runtime(app)
                    if service.status().get("engine") == "indexing" or store.running_job():
                        raise ChatError(busy_message(store))
                    return service.answer(content, history, on_stage, **scope)

            saved = {"message": None, "error": None}

            def run_and_save():
                try:
                    result = work()
                    saved["message"] = store.add_assistant_message(conv_id, result)
                except Exception as exc:  # noqa: BLE001 — map to a Vietnamese SSE error
                    _log_failure(exc)
                    saved["error"] = exc

            worker = threading.Thread(target=run_and_save, daemon=True)
            worker.start()

            # Phát stage khi bước thật bắt đầu: chờ worker ghi nhận từng stage.
            seen = 0
            while worker.is_alive() or seen < len(stages):
                if await request.is_disconnected() and not worker.is_alive():
                    break
                while seen < len(stages):
                    yield _sse("stage", {"stage": stages[seen]})
                    seen += 1
                if worker.is_alive():
                    await run_in_threadpool(worker.join, 0.05)
            worker.join()
            while seen < len(stages):
                yield _sse("stage", {"stage": stages[seen]})
                seen += 1
            if saved["error"] is not None:
                yield _sse("error", {"code": "answer_failed", "message": _public_error(saved["error"])})
                return
            if saved["message"] is not None:
                yield _sse("done", saved["message"])

        return StreamingResponse(events(), media_type="text/event-stream", headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        })

    @app.get("/api/documents")
    def list_documents(q: str = "", status: str = "", source: str = "", school: str = ""):
        return library.list_documents(q=q, status=status, source=source, school=school)

    @app.get("/api/schools")
    def list_schools():
        return library.list_schools()

    @app.get("/api/document")
    def get_document(id: str):
        item = library.get_document(id)
        if item is None:
            raise HTTPException(404, "Không tìm thấy văn bản.")
        return item

    @app.get("/api/documents/delete-preview")
    async def delete_preview(id: str):
        return await run_in_threadpool(_delete_preview, id)

    @app.post("/api/documents/delete")
    async def delete_document(id: str):
        return await run_in_threadpool(_start_delete, id)

    def _upload_id_for(doc_id: str) -> tuple[dict, str]:
        sync_runtime(app)
        item = library.get_document(doc_id)
        if item is None:
            raise HTTPException(404, "Không tìm thấy văn bản.")
        if item.get("source") != "upload":
            raise HTTPException(403, "Không xóa được văn bản gốc của kho.")
        corpus = library.corpus()
        doc = corpus.docs.get(doc_id)
        name = doc.file if doc is not None else ""
        if not name.startswith("upload-") or "__" not in name:
            raise HTTPException(404, "Không tìm thấy văn bản.")
        upload_id = name[len("upload-"):].split("__", 1)[0]
        upload = store.get_upload(upload_id)
        if upload is None or upload.get("status") == "deleted":
            raise HTTPException(404, "Không tìm thấy văn bản.")
        if not name.startswith(f"upload-{upload_id}__"):
            raise HTTPException(404, "Không tìm thấy văn bản.")
        return item, upload_id

    def _delete_preview(doc_id: str) -> dict:
        _item, upload_id = _upload_id_for(doc_id)
        from .ingest import delete_preview

        return delete_preview(upload_id)

    def _start_delete(doc_id: str) -> dict:
        _item, upload_id = _upload_id_for(doc_id)
        busy = "Đang có một lần lập chỉ mục hoặc xóa văn bản. Hãy đợi xong rồi thử lại."
        app.state.ask_lock.acquire()
        try:
            if store.running_job():
                raise HTTPException(409, busy)
            job = store.latest_job(upload_id)
            app.state.service.begin_indexing()
            try:
                if job and job.get("kind") == "delete" and job["status"] in {"failed", "interrupted"}:
                    store.update_job(
                        job["id"],
                        status="running",
                        error=None,
                        generation=retry_generation(store, job),
                        progress={"stage": "copy", "label": "sao chép", "done": 0, "total": 0},
                    )
                    job_id = job["id"]
                else:
                    created = store.create_job(upload_id, next_generation(store=store), 0, kind="delete")
                    job_id = created["id"]
            except Exception as exc:
                if store.running_job() is None:
                    release = getattr(app.state.service, "release_indexing", None)
                    if callable(release):
                        release()
                import sqlite3

                if isinstance(exc, sqlite3.IntegrityError):
                    raise HTTPException(409, busy) from None
                raise
            try:
                pid, created_at = spawn_job(job_id)
            except Exception:  # noqa: BLE001
                store.update_job(job_id, status="failed", error="Không mở được tiến trình xóa. Văn bản vẫn còn trong kho.", pid=None, pid_created=None)
                release = getattr(app.state.service, "release_indexing", None)
                if callable(release):
                    release()
                raise HTTPException(500, "Không mở được tiến trình xóa. Văn bản vẫn còn trong kho.") from None
            store.update_job(job_id, pid=pid, pid_created=created_at)
        finally:
            app.state.ask_lock.release()
        return store.get_job(job_id)

    dist = UI_DIST

    @app.get("/{full_path:path}")
    def spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(404, "Không tìm thấy.")
        if dist.is_dir():
            candidate = (dist / full_path).resolve()
            try:
                candidate.relative_to(dist.resolve())
            except ValueError:
                raise HTTPException(404, "Không tìm thấy.") from None
            if full_path and candidate.is_file():
                return FileResponse(candidate)
            index = dist / "index.html"
            if index.is_file():
                return FileResponse(index)
        return JSONResponse({"detail": "UI chưa được build. Chạy npm --prefix chat_ui run build."}, status_code=503)

    return app


def _public_error(exc: Exception) -> str:
    if isinstance(exc, ChatError):
        text = str(exc).strip()
        return text or GENERIC_FAILURE
    return GENERIC_FAILURE


def _log_failure(exc: Exception) -> None:
    frames = traceback.extract_tb(exc.__traceback__)
    last = frames[-1] if frames else None
    where = f"{last.filename}:{last.lineno}" if last is not None else "unknown"
    log.error("chat failure type=%s at %s", type(exc).__name__, where)


def _default_app() -> FastAPI:
    return create_app()


app = _default_app()
