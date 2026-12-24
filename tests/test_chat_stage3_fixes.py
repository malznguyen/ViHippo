"""Các lỗi Giai đoạn 3 đã tái hiện: thử lại, hủy nhầm tiến trình, xem trước cũ, và server bị chặn."""
import json
import os
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

pytest.importorskip("fastapi")

from test_chat_upload import HOST, Plenty, _client, _docx, _prepare

from vihippo.chat.jobs import JobFailed, execute, reconcile_jobs
from vihippo.chat.store import Store
from vihippo.corpus import load_corpus

DECISION_A = """TRƯỜNG ĐẠI HỌC ABC
Số: 77/QĐ-TN
Hà Nội, ngày 2 tháng 3 năm 2024

QUYẾT ĐỊNH
Về việc thử chuyển kết quả đã trích xuất

HIỆU TRƯỞNG TRƯỜNG ĐẠI HỌC ABC

QUYẾT ĐỊNH:

Điều 1. Ban hành mã A-XONG cho phòng đã trích xuất xong.
Điều 2. Ban hành mã A-LOI cho phòng sẽ trích xuất lại.
"""

DECISION_B = """TRƯỜNG ĐẠI HỌC ABC
Số: 88/QĐ-TN
Hà Nội, ngày 3 tháng 3 năm 2024

QUYẾT ĐỊNH
Về việc mã B-GIU

HIỆU TRƯỞNG TRƯỜNG ĐẠI HỌC ABC

QUYẾT ĐỊNH:

Điều 1. Ban hành mã B-GIU cho văn bản đã lập chỉ mục.
Điều 2. Quyết định này có hiệu lực từ ngày 01/4/2024.
"""


def _decision(number: str, marker: str) -> str:
    return DECISION_B.replace("88/QĐ-TN", number).replace("B-GIU", marker).replace("văn bản đã lập chỉ mục", marker)


def _upload(client, path: Path, name: str):
    return client.post(
        "/api/uploads",
        headers=HOST,
        files={"file": (name, path.read_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    ).json()


def _corpus_text(app: Path) -> str:
    current = json.loads((app / "current.json").read_text(encoding="utf-8"))
    folder = app / current["corpus"]
    return "\n".join(path.read_text(encoding="utf-8") for path in folder.glob("*.txt"))


def test_retry_keeps_a_later_generation_and_transfers_finished_openie(tmp_path, monkeypatch):
    app = _prepare(monkeypatch, tmp_path)
    provenance = {"identity": {"name": "test"}, "producer": {"mode": "online", "class": "fake"}}
    (app / "index" / "gen-0001" / "openie_state.json").write_text(
        json.dumps({"docs": [{"idx": "chunk-base", "passage": "gốc", "extracted_entities": ["Gốc"], "extracted_triples": [["a", "b", "c"]]}], "provenance": provenance}, ensure_ascii=False),
        encoding="utf-8",
    )
    _docx(tmp_path / "a.docx", DECISION_A)
    _docx(tmp_path / "b.docx", DECISION_B)
    client, store, _library = _client(app)
    uploaded_a = _upload(client, tmp_path / "a.docx", "a.docx")
    uploaded_b = _upload(client, tmp_path / "b.docx", "b.docx")

    def fail_after_copy(_ctx):
        raise JobFailed("dừng để thử lại")

    job_a = store.create_job(uploaded_a["id"], "gen-0002", uploaded_a["preview"]["estimate_usd"])
    execute(job_a["id"], machine=Plenty(), engine_runner=fail_after_copy)
    partial = app / "index" / "gen-0002.partial"
    state_path = partial / "openie_state.json"
    merged = load_corpus(app / "corpus" / "gen-0002.partial", reference_date="2026-12-21")
    contents = [passage.content for passage in merged.passages.values() if "A-XONG" in passage.content or "A-LOI" in passage.content]
    from hipporag.utils.misc_utils import compute_mdhash_id

    finished = next(text for text in contents if "Điều 1:" in text)
    failed = next(text for text in contents if "Điều 2:" in text)
    finished_id = compute_mdhash_id(finished, prefix="chunk-")
    failed_id = compute_mdhash_id(failed, prefix="chunk-")
    payload = json.loads(state_path.read_text(encoding="utf-8"))
    payload["docs"].extend([
        {"idx": finished_id, "passage": finished, "extracted_entities": ["Đã xong"], "extracted_triples": [["A", "xong", "đoạn"]]},
        {"idx": failed_id, "passage": failed, "extracted_entities": [], "extracted_triples": []},
    ])
    state_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    (partial / "openie_failures.json").write_text(
        json.dumps({"count": 1, "chunks": {failed_id: {"stage": "ner", "error": "loi"}}}, ensure_ascii=False),
        encoding="utf-8",
    )

    job_b = store.create_job(uploaded_b["id"], "gen-0003", uploaded_b["preview"]["estimate_usd"])
    execute(job_b["id"], machine=Plenty())
    execute(job_a["id"], machine=Plenty())

    current = json.loads((app / "current.json").read_text(encoding="utf-8"))
    text = _corpus_text(app)
    finished_job = store.get_job(job_a["id"])
    assert finished_job["status"] == "succeeded", finished_job["error"]
    assert current["generation"] != "gen-0002"
    assert "B-GIU" in text and "A-XONG" in text and "A-LOI" in text
    final_state = json.loads((app / "index" / current["generation"] / "openie_state.json").read_text(encoding="utf-8"))
    ids = {row["idx"] for row in final_state["docs"]}
    assert finished_id in ids
    assert failed_id not in ids
    assert final_state["provenance"] == provenance
    assert not (app / "index" / "gen-0002.partial").exists()
    store.close()


def test_retry_stops_when_openie_failures_include_another_passage(tmp_path, monkeypatch):
    app = _prepare(monkeypatch, tmp_path)
    _docx(tmp_path / "a.docx", DECISION_A)
    client, store, _library = _client(app)
    uploaded = _upload(client, tmp_path / "a.docx", "a.docx")

    def fail_after_copy(_ctx):
        raise JobFailed("dừng")

    job = store.create_job(uploaded["id"], "gen-0002", uploaded["preview"]["estimate_usd"])
    execute(job["id"], machine=Plenty(), engine_runner=fail_after_copy)
    partial = app / "index" / "gen-0002.partial"
    (partial / "openie_state.json").write_text(
        json.dumps({"docs": [{"idx": "chunk-khac", "passage": "đoạn cũ", "extracted_entities": ["Cũ"], "extracted_triples": []}], "provenance": {"identity": {"name": "test"}}}, ensure_ascii=False),
        encoding="utf-8",
    )
    (partial / "openie_failures.json").write_text(
        json.dumps({"count": 1, "chunks": {"chunk-khac": {"stage": "ner", "error": "cu"}}}, ensure_ascii=False),
        encoding="utf-8",
    )
    before = (partial / "openie_state.json").read_text(encoding="utf-8")
    execute(job["id"], machine=Plenty())
    finished = store.get_job(job["id"])
    assert finished["status"] == "failed"
    assert "không thuộc lần tải lên" in finished["error"]
    assert (partial / "openie_state.json").read_text(encoding="utf-8") == before
    assert json.loads((app / "current.json").read_text(encoding="utf-8"))["generation"] == "gen-0001"
    store.close()


def test_promote_stops_when_current_generation_changes_mid_job(tmp_path, monkeypatch):
    app = _prepare(monkeypatch, tmp_path)
    _docx(tmp_path / "a.docx", DECISION_A)
    client, store, _library = _client(app)
    uploaded = _upload(client, tmp_path / "a.docx", "a.docx")
    job = store.create_job(uploaded["id"], "gen-0002", uploaded["preview"]["estimate_usd"])

    def switch_current(_ctx):
        (app / "current.json").write_text(
            json.dumps({"generation": "gen-0099", "corpus": "corpus/gen-0099", "index": "index/gen-0099"}),
            encoding="utf-8",
        )

    execute(job["id"], machine=Plenty(), engine_runner=switch_current)
    assert store.get_job(job["id"])["status"] == "failed"
    assert json.loads((app / "current.json").read_text(encoding="utf-8"))["generation"] == "gen-0099"
    assert not (app / "index" / "gen-0002").exists()
    store.close()


def test_index_rechecks_preview_after_the_corpus_changes(tmp_path, monkeypatch):
    app = _prepare(monkeypatch, tmp_path)
    same = _decision("77/QĐ-TN", "TRUNG-SO")
    _docx(tmp_path / "a.docx", same)
    _docx(tmp_path / "b.docx", same.replace("TRUNG-SO", "TRUNG-SO-B"))
    client, store, _library = _client(app)
    first = _upload(client, tmp_path / "a.docx", "a.docx")
    second = _upload(client, tmp_path / "b.docx", "b.docx")
    assert first["preview"]["can_index"] is True
    assert second["preview"]["can_index"] is True
    job = store.create_job(first["id"], "gen-0002", first["preview"]["estimate_usd"])
    execute(job["id"], machine=Plenty())

    response = client.post(
        f"/api/uploads/{second['id']}/index",
        headers=HOST,
        json={"estimate_usd": second["preview"]["estimate_usd"]},
    )
    assert response.status_code == 409
    detail = response.json()["detail"]
    assert detail["preview"]["can_index"] is False
    assert detail["preview"]["refusal"]["code"] == "duplicate"
    saved = store.get_upload(second["id"])["preview"]
    assert saved["can_index"] is False
    assert saved["generation"] == "gen-0002"
    store.close()


def test_unchanged_preview_records_the_new_generation(tmp_path, monkeypatch):
    app = _prepare(monkeypatch, tmp_path)
    text = _decision("79/QĐ-TN", "GIU-NGUYEN")
    _docx(tmp_path / "a.docx", text)
    client, store, _library = _client(app)
    uploaded = _upload(client, tmp_path / "a.docx", "a.docx")
    for kind in ("index", "corpus"):
        source = app / kind / "gen-0001"
        dest = app / kind / "gen-0002"
        dest.mkdir()
        for item in source.iterdir():
            (dest / item.name).write_bytes(item.read_bytes())
    (app / "current.json").write_text(
        json.dumps({"generation": "gen-0002", "corpus": "corpus/gen-0002", "index": "index/gen-0002"}),
        encoding="utf-8",
    )
    monkeypatch.setattr("vihippo.chat.uploads.spawn_job", lambda _job_id: (__import__("os").getpid(), None))
    response = client.post(
        f"/api/uploads/{uploaded['id']}/index",
        headers=HOST,
        json={"estimate_usd": uploaded["preview"]["estimate_usd"]},
    )
    assert response.status_code == 200, response.text
    assert store.get_upload(uploaded["id"])["preview"]["generation"] == "gen-0002"
    store.close()


def test_job_rechecks_old_passages_before_calling_the_model(tmp_path, monkeypatch):
    app = _prepare(monkeypatch, tmp_path)
    _docx(tmp_path / "a.docx", DECISION_A)
    client, store, _library = _client(app)
    uploaded = _upload(client, tmp_path / "a.docx", "a.docx")
    corpus_partial = app / "corpus" / "gen-0002.partial"
    index_partial = app / "index" / "gen-0002.partial"
    corpus_partial.mkdir(parents=True)
    index_partial.mkdir(parents=True)
    original = (app / "corpus" / "gen-0001" / "base.txt").read_text(encoding="utf-8")
    (corpus_partial / "base.txt").write_text(original.replace("Điều 1. Ban hành", "Điều 1. Nội dung cũ đã bị đổi"), encoding="utf-8")
    (index_partial / "copy.done").write_text("ok\n", encoding="utf-8")
    called = {"yes": False}

    def runner(_ctx):
        called["yes"] = True

    job = store.create_job(uploaded["id"], "gen-0002", uploaded["preview"]["estimate_usd"], status="failed")
    execute(job["id"], machine=Plenty(), engine_runner=runner)
    assert called["yes"] is False
    assert store.get_job(job["id"])["status"] == "failed"
    assert "đoạn cũ" in store.get_job(job["id"])["error"].lower()
    store.close()


def test_cancel_does_not_kill_a_pid_reused_by_another_process(tmp_path, monkeypatch):
    app = _prepare(monkeypatch, tmp_path)
    client, store, _library = _client(app)
    uploaded = store.create_upload("a.docx", "", "previewed", {"can_index": True, "estimate_usd": 0.01})
    proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        job = store.create_job(uploaded["id"], "gen-0002", 0.01, status="failed")
        store.update_job(job["id"], pid=proc.pid, pid_created=1)
        response = client.post(f"/api/uploads/{uploaded['id']}/cancel", headers=HOST)
        assert response.status_code == 200
        assert proc.poll() is None
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)
    store.close()


def test_reconcile_treats_a_reused_pid_as_dead_and_a_switched_gen_as_success(tmp_path, monkeypatch):
    app = _prepare(monkeypatch, tmp_path)
    store = Store(app / "app.sqlite")
    proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        reused = store.create_job("missing", "gen-0008", 0.01)
        store.update_job(reused["id"], status="running", pid=proc.pid, pid_created=1)
        reconcile_jobs(store)
        assert store.get_job(reused["id"])["status"] == "interrupted"
        assert proc.poll() is None

        switched = store.create_job("missing", "gen-0002", 0.01)
        store.update_job(switched["id"], status="running", pid=proc.pid, pid_created=1)
        (app / "current.json").write_text(
            json.dumps({
                "generation": "gen-0002", "job_id": switched["id"],
                "corpus": "corpus/gen-0001", "index": "index/gen-0001",
            }),
            encoding="utf-8",
        )
        reconcile_jobs(store)
        assert store.get_job(switched["id"])["status"] == "succeeded"
        assert store.get_job(switched["id"])["pid"] is None
        assert proc.poll() is None
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)
    store.close()


def test_pid_alive_is_false_after_the_process_exits():
    from vihippo.chat.jobs import pid_alive

    proc = subprocess.Popen([sys.executable, "-c", "import sys; sys.exit(0)"])
    proc.wait(timeout=10)
    assert pid_alive(proc.pid) is False


def test_cancel_reports_a_locked_partial_without_a_server_error(tmp_path, monkeypatch):
    app = _prepare(monkeypatch, tmp_path)
    client, store, _library = _client(app)
    uploaded = store.create_upload("a.docx", "", "previewed", {"can_index": True, "estimate_usd": 0.01})
    partial = app / "index" / "gen-0002.partial"
    partial.mkdir(parents=True)
    (partial / "kept.txt").write_text("giữ", encoding="utf-8")
    job = store.create_job(uploaded["id"], "gen-0002", 0.01, status="failed")

    def locked(_path):
        raise PermissionError("file is open")

    monkeypatch.setattr("vihippo.chat.jobs.shutil.rmtree", locked)
    response = client.post(f"/api/uploads/{uploaded['id']}/cancel", headers=HOST)
    assert response.status_code == 409
    assert "bản sao tạm" in response.json()["detail"].lower()
    assert job["id"]
    store.close()


def test_finished_job_clears_its_pid(tmp_path, monkeypatch):
    app = _prepare(monkeypatch, tmp_path)
    _docx(tmp_path / "a.docx", DECISION_A)
    client, store, _library = _client(app)
    uploaded = _upload(client, tmp_path / "a.docx", "a.docx")
    job = store.create_job(uploaded["id"], "gen-0002", uploaded["preview"]["estimate_usd"])
    store.update_job(job["id"], pid=12345)
    execute(job["id"], machine=Plenty())
    assert store.get_job(job["id"])["pid"] is None
    store.close()


def test_prune_failure_after_the_switch_still_succeeds(tmp_path, monkeypatch):
    app = _prepare(monkeypatch, tmp_path)
    _docx(tmp_path / "a.docx", DECISION_A)
    client, store, _library = _client(app)
    uploaded = _upload(client, tmp_path / "a.docx", "a.docx")

    def boom(_app, _unfinished):
        raise OSError("locked")

    monkeypatch.setattr("vihippo.chat.jobs._prune_old_indexes", boom)
    job = store.create_job(uploaded["id"], "gen-0002", uploaded["preview"]["estimate_usd"])
    execute(job["id"], machine=Plenty())
    assert store.get_job(job["id"])["status"] == "succeeded"
    assert json.loads((app / "current.json").read_text(encoding="utf-8"))["generation"] == "gen-0002"
    log = (app / "uploads" / uploaded["id"] / "job.log").read_text(encoding="utf-8")
    assert "OSError" in log
    store.close()


def test_slow_convert_does_not_block_other_requests(tmp_path, monkeypatch):
    import socket
    import urllib.request

    import uvicorn

    from vihippo.chat.app import create_app
    from vihippo.chat.fake import FakeService
    from vihippo.chat.library import Library

    app_dir = _prepare(monkeypatch, tmp_path)
    library = Library()
    store = Store(app_dir / "app.sqlite")
    app = create_app(FakeService(library), store, library)
    started = threading.Event()

    def slow(_path):
        started.set()
        time.sleep(2)
        return {"ok": False, "code": "timeout"}

    monkeypatch.setattr("vihippo.chat.uploads.convert_file", slow)
    _docx(tmp_path / "a.docx", DECISION_A)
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
    headers = {"Host": f"127.0.0.1:{port}"}
    body = (tmp_path / "a.docx").read_bytes()
    boundary = "----vihippo"
    payload = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="a.docx"\r\n'
        f"Content-Type: application/vnd.openxmlformats-officedocument.wordprocessingml.document\r\n\r\n"
    ).encode() + body + f"\r\n--{boundary}--\r\n".encode()

    def upload():
        request = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/uploads",
            data=payload,
            headers={**headers, "Content-Type": f"multipart/form-data; boundary={boundary}"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=10):
            return

    uploader = threading.Thread(target=upload)
    uploader.start()
    assert started.wait(5)
    began = time.perf_counter()
    with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/api/conversations", headers=headers), timeout=10) as response:
        assert response.status == 200
    elapsed = time.perf_counter() - began
    uploader.join(timeout=10)
    server.should_exit = True
    thread.join(timeout=5)
    assert elapsed < 0.5
    store.close()


def test_upload_stops_reading_after_twenty_megabytes(tmp_path, monkeypatch):
    from starlette.datastructures import UploadFile

    app = _prepare(monkeypatch, tmp_path)
    client, store, _library = _client(app)
    blob = tmp_path / "big.pdf"
    with blob.open("wb") as handle:
        handle.write(b"%PDF-1.4\n")
        handle.write(b"0" * (40 * 1024 * 1024))
    seen = {"n": 0}
    original = UploadFile.read

    async def counting(self, size=-1):
        data = await original(self, size)
        seen["n"] += len(data)
        return data

    monkeypatch.setattr(UploadFile, "read", counting)
    response = client.post("/api/uploads", headers=HOST, files={"file": ("big.pdf", blob.read_bytes(), "application/pdf")})
    assert response.status_code == 200
    assert response.json()["preview"]["refusal"]["code"] == "too_large"
    assert seen["n"] < 25 * 1024 * 1024
    store.close()


def _post_index(port: int, upload_id: str, estimate: float) -> tuple[int, dict]:
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/api/uploads/{upload_id}/index",
        data=json.dumps({"estimate_usd": estimate}).encode(),
        headers={"Host": f"127.0.0.1:{port}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read())


def _race_two_index_requests(tmp_path, monkeypatch, same_file: bool) -> None:
    import socket

    import uvicorn

    from vihippo.chat.app import create_app
    from vihippo.chat.fake import FakeService
    from vihippo.chat.jobs import process_created_at
    from vihippo.chat.library import Library
    from vihippo.chat.uploads import _refresh_preview

    app_dir = _prepare(monkeypatch, tmp_path)
    library = Library()
    store = Store(app_dir / "app.sqlite")
    app = create_app(FakeService(library), store, library)
    client, upload_store, _library = _client(app_dir)
    _docx(tmp_path / "a.docx", _decision("91/QĐ-TN", "RACE-A"))
    first = _upload(client, tmp_path / "a.docx", "a.docx")
    if same_file:
        second = first
    else:
        _docx(tmp_path / "b.docx", _decision("92/QĐ-TN", "RACE-B"))
        second = _upload(client, tmp_path / "b.docx", "b.docx")
    client.close()
    upload_store.close()

    spawned: list[str] = []
    spawn_lock = threading.Lock()

    def fake_spawn(job_id: str):
        with spawn_lock:
            spawned.append(job_id)
        return os.getpid(), process_created_at(os.getpid())

    gate = threading.Barrier(2)
    real_refresh = _refresh_preview

    def gated_refresh(store_arg, item):
        preview = real_refresh(store_arg, item)
        gate.wait(timeout=8)
        return preview

    monkeypatch.setattr("vihippo.chat.uploads.spawn_job", fake_spawn)
    monkeypatch.setattr("vihippo.chat.uploads._refresh_preview", gated_refresh)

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
    assert server.started

    results: list[tuple[int, dict] | BaseException] = [None, None]  # type: ignore[list-item]

    def run(slot: int, upload: dict) -> None:
        try:
            results[slot] = _post_index(port, upload["id"], float(upload["preview"]["estimate_usd"]))
        except BaseException as exc:  # noqa: BLE001
            results[slot] = exc

    workers = [
        threading.Thread(target=run, args=(0, first)),
        threading.Thread(target=run, args=(1, second)),
    ]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join(timeout=20)
    server.should_exit = True
    thread.join(timeout=5)

    assert all(not isinstance(item, BaseException) for item in results), results
    statuses = sorted(item[0] for item in results)  # type: ignore[index]
    assert statuses == [200, 409], results
    loser = next(item for item in results if item[0] == 409)  # type: ignore[index]
    assert "lập chỉ mục" in str(loser[1].get("detail", "")).lower()
    running = [job for job in (store.get_job(job_id) for job_id in spawned) if job and job["status"] == "running"]
    assert len(spawned) == 1
    assert len(running) == 1
    assert store.running_job()["id"] == spawned[0]
    store.close()


def test_two_threads_index_two_files_only_one_job_runs(tmp_path, monkeypatch):
    _race_two_index_requests(tmp_path, monkeypatch, same_file=False)


def test_two_threads_index_the_same_file_only_one_job_runs(tmp_path, monkeypatch):
    _race_two_index_requests(tmp_path, monkeypatch, same_file=True)


def test_sqlite_keeps_at_most_one_running_job(tmp_path, monkeypatch):
    import sqlite3

    app = _prepare(monkeypatch, tmp_path)
    store = Store(app / "app.sqlite")
    first = store.create_job("upload-a", "gen-0002", 0.01)
    with pytest.raises(sqlite3.IntegrityError):
        store.create_job("upload-b", "gen-0003", 0.01)
    failed = store.create_job("upload-c", "gen-0004", 0.01, status="failed")
    with pytest.raises(sqlite3.IntegrityError):
        store.update_job(failed["id"], status="running")
    assert store.running_job()["id"] == first["id"]
    assert store.get_job(failed["id"])["status"] == "failed"
    store.close()
