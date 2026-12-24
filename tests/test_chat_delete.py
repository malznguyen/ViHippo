"""API xóa văn bản: từ chối văn bản gốc, một job, xem trước, lỗi giữa chừng."""
import json
import os
import threading
import time
import urllib.error
import urllib.request

import pytest

pytest.importorskip("fastapi")

from test_chat_upload import HOST, Plenty, _client, _prepare

from vihippo.chat.jobs import execute, process_created_at, reconcile_jobs, retry_delete_cleanup
from vihippo.chat.store import Store
from vihippo.corpus import load_corpus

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

RULE = """QUY CHẾ
Đào tạo
(Ban hành kèm theo Quyết định số 100/QĐ-ĐHABC ngày 15 tháng 8 năm 2023)

Điều 1. Phạm vi
1. Khoản một của quy chế đào tạo ABC.
2. Khoản hai của quy chế đào tạo ABC.
"""


def _indexed_upload(app, text: str, name: str = "upload-x__01.txt") -> tuple[str, str]:
    store = Store(app / "app.sqlite")
    upload = store.create_upload(name, "", "indexed", {"can_index": True})
    folder = app / "corpus" / "gen-0001"
    (folder / f"upload-{upload['id']}__01.txt").write_text(text, encoding="utf-8")
    store.update_upload(upload["id"], status="indexed")
    store.close()
    doc_id = next(
        doc.doc_id
        for doc in load_corpus(folder, reference_date="2026-12-21").docs.values()
        if doc.file and doc.file.startswith(f"upload-{upload['id']}__")
    )
    return upload["id"], doc_id


def test_original_document_cannot_be_deleted(tmp_path, monkeypatch):
    app = _prepare(monkeypatch, tmp_path)
    (app / "corpus" / "gen-0001" / "qc.txt").write_text(RULE, encoding="utf-8")
    client, store, library = _client(app)
    library.reload()
    original = next(item for item in client.get("/api/documents", headers=HOST).json() if item["source"] == "corpus")
    preview = client.get("/api/documents/delete-preview", params={"id": original["id"]}, headers=HOST)
    deleted = client.post("/api/documents/delete", params={"id": original["id"]}, headers=HOST)
    assert preview.status_code == 403
    assert deleted.status_code == 403
    missing = client.post("/api/documents/delete", params={"id": "khong-co/van-ban"}, headers=HOST)
    assert missing.status_code == 404
    store.close()


def test_delete_preview_lists_documents_and_status_changes(tmp_path, monkeypatch):
    app = _prepare(monkeypatch, tmp_path)
    (app / "corpus" / "gen-0001" / "qc.txt").write_text(RULE, encoding="utf-8")
    _upload_id, doc_id = _indexed_upload(app, AMEND)
    client, store, library = _client(app)
    library.reload()
    before = load_corpus(app / "corpus" / "gen-0001", reference_date="2026-12-21")
    assert any(passage.status == "amended" for passage in before.passages.values())
    preview = client.get("/api/documents/delete-preview", params={"id": doc_id}, headers=HOST)
    assert preview.status_code == 200, preview.text
    body = preview.json()
    assert body["documents"]
    assert body["passages"] >= 1
    assert any(change["before"] == "amended" and change["after"] == "valid" for change in body["status_changes"])
    store.close()


def test_failed_delete_keeps_the_document(tmp_path, monkeypatch):
    app = _prepare(monkeypatch, tmp_path)
    upload_id, doc_id = _indexed_upload(app, AMEND)
    store = Store(app / "app.sqlite")
    job = store.create_job(upload_id, "gen-0002", 0, kind="delete")
    store.close()

    def boom(_ctx):
        raise RuntimeError("dừng giữa chừng")

    execute(job["id"], machine=Plenty(), engine_runner=boom)
    store = Store(app / "app.sqlite")
    finished = store.get_job(job["id"])
    assert finished["status"] == "failed"
    assert "vẫn còn" in finished["error"]
    store.close()
    current = json.loads((app / "current.json").read_text(encoding="utf-8"))
    assert current["generation"] == "gen-0001"
    client, store, library = _client(app)
    library.reload()
    assert client.get("/api/document", params={"id": doc_id}, headers=HOST).status_code == 200
    store.close()

    def finish(_ctx):
        return None

    execute(job["id"], machine=Plenty(), engine_runner=finish)
    store = Store(app / "app.sqlite")
    retried = store.get_job(job["id"])
    store.close()
    assert retried["status"] == "succeeded", retried["error"]
    current = json.loads((app / "current.json").read_text(encoding="utf-8"))
    assert current["generation"] == "gen-0002"
    client, store, library = _client(app)
    library.reload()
    assert client.get("/api/document", params={"id": doc_id}, headers=HOST).status_code == 404
    store.close()


def test_cancel_and_dead_delete_process_keep_the_document(tmp_path, monkeypatch):
    app = _prepare(monkeypatch, tmp_path)
    upload_id, doc_id = _indexed_upload(app, AMEND)
    client, store, library = _client(app)
    library.reload()
    job = store.create_job(upload_id, "gen-0002", 0, kind="delete")
    store.update_job(job["id"], pid=999999, pid_created=1)
    cancelled = client.post(f"/api/uploads/{upload_id}/cancel", headers=HOST)
    assert cancelled.status_code == 200
    assert client.get("/api/document", params={"id": doc_id}, headers=HOST).status_code == 200
    dead = store.create_job(upload_id, "gen-0003", 0, kind="delete")
    store.update_job(dead["id"], pid=999998, pid_created=1, status="running")
    from datetime import datetime, timedelta, timezone

    old = (datetime.now(timezone.utc) - timedelta(seconds=30)).replace(microsecond=0).isoformat()
    store._db.execute("UPDATE jobs SET updated_at=? WHERE id=?", (old, dead["id"]))
    store._db.commit()
    status = client.get("/api/status", headers=HOST)
    assert status.status_code == 200
    assert store.get_job(dead["id"])["status"] == "interrupted"
    assert "vẫn còn" in (store.get_job(dead["id"])["error"] or "")
    assert json.loads((app / "current.json").read_text(encoding="utf-8"))["generation"] == "gen-0001"
    store.close()


def test_two_delete_requests_start_only_one_job(tmp_path, monkeypatch):
    import socket

    import uvicorn

    from vihippo.chat.app import create_app
    from vihippo.chat.fake import FakeService
    from vihippo.chat.library import Library

    app_dir = _prepare(monkeypatch, tmp_path)
    _upload_id, doc_id = _indexed_upload(app_dir, AMEND)
    library = Library()
    store = Store(app_dir / "app.sqlite")
    app = create_app(FakeService(library), store, library)
    spawned = []

    def fake_spawn(job_id: str):
        spawned.append(job_id)
        return os.getpid(), process_created_at(os.getpid())

    monkeypatch.setattr("vihippo.chat.app.spawn_job", fake_spawn)
    probe = socket.socket()
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
    probe.close()
    monkeypatch.setenv("VIHIPPO_CHAT_PORT", str(port))
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.time() + 5
    while time.time() < deadline and not server.started:
        time.sleep(0.02)
    results = []

    def post():
        request = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/documents/delete?id={urllib.request.quote(doc_id)}",
            data=b"",
            headers={"Host": f"127.0.0.1:{port}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                results.append(response.status)
        except urllib.error.HTTPError as exc:
            results.append(exc.code)

    workers = [threading.Thread(target=post), threading.Thread(target=post)]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join(timeout=15)
    server.should_exit = True
    thread.join(timeout=5)
    assert sorted(results) == [200, 409]
    assert len(spawned) == 1
    store.close()


def test_successful_delete_removes_the_upload_folder(tmp_path, monkeypatch):
    app = _prepare(monkeypatch, tmp_path)
    upload_id, _doc_id = _indexed_upload(app, AMEND)
    folder = app / "uploads" / upload_id
    folder.mkdir(parents=True)
    (folder / "source.txt").write_text(AMEND, encoding="utf-8")
    store = Store(app / "app.sqlite")
    job = store.create_job(upload_id, "gen-0002", 0, kind="delete")
    store.close()
    execute(job["id"], machine=Plenty())
    store = Store(app / "app.sqlite")
    finished = store.get_job(job["id"])
    store.close()
    assert finished["status"] == "succeeded", finished["error"]
    assert not folder.exists()


@pytest.mark.parametrize("after_settle", [False, True])
def test_reconcile_after_current_switch_cleans_the_deleted_upload(tmp_path, monkeypatch, after_settle):
    app = _prepare(monkeypatch, tmp_path)
    upload_id, _doc_id = _indexed_upload(app, AMEND)
    folder = app / "uploads" / upload_id
    folder.mkdir(parents=True)
    (folder / "source.txt").write_text(AMEND, encoding="utf-8")
    (app / "corpus" / "gen-0002").mkdir(parents=True)
    (app / "index" / "gen-0002").mkdir(parents=True)
    (app / "corpus" / "gen-0002" / "base.txt").write_text((app / "corpus" / "gen-0001" / "base.txt").read_text(encoding="utf-8"), encoding="utf-8")
    (app / "corpus" / "gen-0002" / f"upload-{upload_id}__01.txt").write_text(AMEND, encoding="utf-8")
    (app / "index" / "gen-0002" / "marker.txt").write_text("index", encoding="utf-8")
    (app / "current.json").write_text(
        json.dumps({"generation": "gen-0002", "corpus": "corpus/gen-0002", "index": "index/gen-0002"}),
        encoding="utf-8",
    )
    store = Store(app / "app.sqlite")
    added = store.create_job(upload_id, "gen-0002", 1.0)
    store.update_job(added["id"], status="succeeded")
    job = store.create_job(upload_id, "gen-0003", 0, kind="delete")
    store.close()

    from vihippo.chat import jobs as jobs_mod

    settle = jobs_mod._settle

    def die_at_settle(*args, **kwargs):
        if after_settle:
            settle(*args, **kwargs)
        raise SystemExit("dừng sau khi đổi current.json")

    with monkeypatch.context() as patch:
        patch.setattr(jobs_mod, "_settle", die_at_settle)
        with pytest.raises(SystemExit):
            execute(job["id"], machine=Plenty())
    assert json.loads((app / "current.json").read_text(encoding="utf-8"))["generation"] == "gen-0003"

    store = Store(app / "app.sqlite")
    reconcile_jobs(store)
    assert store.get_job(job["id"])["status"] == "succeeded"
    retry_delete_cleanup(store)
    upload = store.get_upload(upload_id)
    store.close()
    assert upload["status"] == "deleted"
    assert not folder.exists()
    assert not (app / "corpus" / "gen-0002").exists()
    assert not (app / "index" / "gen-0002").exists()
    assert (app / "corpus" / "gen-0001").is_dir()
    assert (app / "corpus" / "gen-0003").is_dir()


def test_delete_upload_refuses_when_corpus_still_has_the_files(tmp_path, monkeypatch):
    app = _prepare(monkeypatch, tmp_path)
    upload_id, doc_id = _indexed_upload(app, AMEND)
    folder = app / "uploads" / upload_id
    folder.mkdir(parents=True)
    (folder / "source.txt").write_text(AMEND, encoding="utf-8")
    client, store, library = _client(app)
    library.reload()
    for status in ("failed", "interrupted", "cancelled"):
        job = store.create_job(upload_id, "gen-0002", 0, kind="delete", status=status)
        store.update_job(job["id"], status=status)
        response = client.delete(f"/api/uploads/{upload_id}", headers=HOST)
        assert response.status_code == 409, status
        assert store.get_upload(upload_id) is not None
        assert (folder / "source.txt").read_text(encoding="utf-8") == AMEND
        assert client.get("/api/document", params={"id": doc_id}, headers=HOST).status_code == 200
        preview = client.get("/api/documents/delete-preview", params={"id": doc_id}, headers=HOST)
        assert preview.status_code == 200
    store.close()


def test_start_index_does_not_reuse_a_failed_delete_job(tmp_path, monkeypatch):
    app = _prepare(monkeypatch, tmp_path)
    upload_id, _doc_id = _indexed_upload(app, AMEND)
    parts = app / "uploads" / upload_id / "parts"
    parts.mkdir(parents=True)
    (parts / f"upload-{upload_id}__01.txt").write_text(AMEND, encoding="utf-8")
    store = Store(app / "app.sqlite")
    store.update_upload(
        upload_id,
        status="indexed",
        preview={"can_index": True, "estimate_usd": 1.0, "new_passages": 2, "generation": "gen-0001"},
    )
    monkeypatch.setattr("vihippo.chat.store._now", lambda: "2026-12-21T12:00:00+00:00")
    index_job = store.create_job(upload_id, "gen-0002", 1.0)
    store.update_job(index_job["id"], status="succeeded")
    delete_job = store.create_job(upload_id, "gen-0003", 0, kind="delete")
    store.update_job(delete_job["id"], status="failed", error="Xóa văn bản chưa xong. Văn bản vẫn còn trong kho.")
    store.close()
    client, store, library = _client(app)
    library.reload()
    spawned = []
    monkeypatch.setattr("vihippo.chat.uploads.spawn_job", lambda job_id: spawned.append(job_id) or (os.getpid(), process_created_at(os.getpid())))
    response = client.post(f"/api/uploads/{upload_id}/index", headers=HOST, json={"estimate_usd": 1.0})
    latest = store.latest_job(upload_id)
    store.close()
    assert response.status_code == 409
    assert latest["id"] == delete_job["id"]
    assert latest["kind"] == "delete"
    assert latest["status"] == "failed"
    assert spawned == []


def test_index_creates_its_own_job_when_latest_is_delete(tmp_path, monkeypatch):
    app = _prepare(monkeypatch, tmp_path)
    client, store, _ = _client(app)
    preview = {"can_index": True, "estimate_usd": 1.0, "generation": "gen-0001"}
    upload = store.create_upload("new.txt", "", "previewed", preview)
    failed = store.create_job(upload["id"], "gen-0002", 0, kind="delete", status="failed")
    monkeypatch.setattr("vihippo.chat.uploads.spawn_job", lambda _: (os.getpid(), process_created_at(os.getpid())))
    response = client.post(f"/api/uploads/{upload['id']}/index", headers=HOST, json={"estimate_usd": 1.0})
    assert response.status_code == 200
    assert response.json()["kind"] == "index"
    assert response.json()["id"] != failed["id"]
    assert store.get_job(failed["id"])["status"] == "failed"
    store.close()


def test_delete_log_error_does_not_prevent_cleanup(tmp_path, monkeypatch):
    from vihippo.chat import jobs

    app = _prepare(monkeypatch, tmp_path)
    upload_id, _ = _indexed_upload(app, AMEND)
    store = Store(app / "app.sqlite")
    job = store.create_job(upload_id, "gen-0002", 0, kind="delete")
    write = jobs.write_log

    def fail_final_log(path, message):
        if message == "xong":
            raise PermissionError
        write(path, message)

    monkeypatch.setattr(jobs, "write_log", fail_final_log)
    execute(job["id"], machine=Plenty())
    assert store.get_job(job["id"])["status"] == "succeeded"
    assert store.get_upload(upload_id)["status"] == "deleted"
    assert not (app / "uploads" / upload_id).exists()
    assert "PermissionError" in (app / "delete-cleanup.log").read_text(encoding="utf-8")
    store.close()


def test_delete_upload_uses_current_files_over_old_index_success(tmp_path, monkeypatch):
    app = _prepare(monkeypatch, tmp_path)
    client, store, _ = _client(app)
    upload = store.create_upload("old.txt", "", "previewed", None)
    store.create_job(upload["id"], "gen-0002", 1, status="succeeded")
    response = client.delete(f"/api/uploads/{upload['id']}", headers=HOST)
    assert response.status_code == 200
    assert store.get_upload(upload["id"]) is None
    store.close()
