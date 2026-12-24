"""Hồi quy trùng số gen qua API, chạy job thật cục bộ với AI giả."""
import json
from contextlib import closing

import pytest
from test_chat_delete_real import AMEND, OTHER, _prepare
from test_chat_index_real import _Plenty
from test_chat_upload import HOST, _client

from vihippo.chat import jobs
from vihippo.chat.delete_engine import run_real_delete
from vihippo.chat.index_engine import run_real_index
from vihippo.chat.lean_store import lean_parquet_stores
from vihippo.chat.paths import corpus_dir, current_generation, index_dir
from vihippo.corpus import load_corpus

THIRD = OTHER.replace("300/QĐ", "400/QĐ").replace("ZEBRA-NOI-TRU-991", "CHARLIE-992")


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("VIHIPPO_APP_DIR", str(tmp_path))
    monkeypatch.setenv("VIHIPPO_REFERENCE_DATE", "2026-12-21")
    client, store, _ = _client(tmp_path)
    # Khởi động vòng lặp TestClient trước khi _prepare chặn socket trên Windows.
    with closing(store), client:
        _prepare(tmp_path, monkeypatch)
        monkeypatch.setattr("vihippo.chat.app.spawn_job", lambda _: (12345, 42))
        monkeypatch.setattr("vihippo.chat.uploads.spawn_job", lambda _: (12345, 42))
        monkeypatch.setattr(jobs, "process_matches", lambda pid, created: (pid, created) == (12345, 42))

        def convert(path):
            return {"ok": True, "parts": [{"text": path.read_text(encoding="utf-8").removeprefix("%PDF\n")}]}

        monkeypatch.setattr("vihippo.chat.uploads.convert_file", convert)
        yield client, store


def _upload(client, text):
    response = client.post("/api/uploads", headers=HOST, files={"file": ("doc.pdf", ("%PDF\n" + text).encode())})
    assert response.status_code == 200
    upload = response.json()
    assert upload["preview"]["can_index"], upload
    return upload


def _start(client, upload, kind="index"):
    preview = upload["preview"]
    if kind == "delete":
        response = client.post("/api/documents/delete", headers=HOST, params={"id": preview["documents"][0]["id"]})
    else:
        response = client.post(
            f"/api/uploads/{upload['id']}/index", headers=HOST, json={"estimate_usd": preview["estimate_usd"]}
        )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "running"
    return response.json()


def _finish(api, job):
    client, store = api
    runner = run_real_delete if job["kind"] == "delete" else run_real_index
    jobs.execute(job["id"], machine=_Plenty(), engine_runner=runner)
    finished = store.get_job(job["id"])
    assert finished["status"] == "succeeded", finished["error"]
    assert client.get("/api/status", headers=HOST).json()["engine"] == "ready"


def _add(api, text):
    client, _ = api
    job = _start(client, _upload(client, text))
    _finish(api, job)
    return job


def _low_ram(api, kind):
    client, store = api
    a = _upload(client, AMEND)
    if kind == "delete":
        _finish(api, _start(client, a))
    job = _start(client, a, kind)
    machine = _Plenty()
    machine.free_ram = lambda: 0
    jobs.execute(job["id"], machine=machine)
    failed = store.get_job(job["id"])
    assert failed["status"] == "failed" and "4 GB" in failed["error"]
    for folder in ("index", "corpus"):
        assert not list((store.path.parent / folder).glob(job["generation"] + "*"))
    return a, job


@pytest.mark.parametrize("kind", ["delete", "index"])
@pytest.mark.parametrize("collision", ["low-ram", "current", "older"])
def test_retry_after_another_upload(api, monkeypatch, kind, collision):
    from vihippo import config as C
    from vihippo.engine import ViHippoRAG

    client, store = api
    a, failed = _low_ram(api, kind)
    b = _add(api, OTHER)
    if collision != "low-ram":
        store.update_job(failed["id"], generation=b["generation"])  # DB từ bản cũ
    if collision == "older":
        _add(api, THIRD)

    retry = _start(client, a, kind)
    assert retry["id"] == failed["id"]
    status = client.get("/api/status", headers=HOST).json()
    assert store.get_job(retry["id"])["status"] == "running"
    assert status["job_id"] == retry["id"] and status["engine"] == "indexing"
    assert (store.path.parent / "uploads" / a["id"] / "source.pdf").is_file()
    assert retry["generation"] not in {current_generation(), b["generation"]}
    if collision == "low-ram":
        assert failed["generation"] != b["generation"]
    _finish(api, retry)

    corpus = load_corpus(corpus_dir(), reference_date=C.REFERENCE_DATE)
    texts = {p.content for p in corpus.passages.values()}
    assert any("Khoản một đã được sửa" in text for text in texts) == (kind == "index")
    assert any("ZEBRA-NOI-TRU-991" in text for text in texts)
    assert any("CHARLIE-992" in text for text in texts) == (collision == "older")
    monkeypatch.setattr(C, "OUTPUT_DIR", index_dir())
    with lean_parquet_stores():
        engine = ViHippoRAG(corpus, profile="v2")
    with closing(engine):
        engine.prepare_retrieval_objects()
        assert engine.chunk_embedding_store.get_all_texts() == texts


@pytest.mark.parametrize("kind", ["delete", "index"])
def test_retry_never_targets_current_even_without_another_job(api, kind):
    client, store = api
    a, failed = _low_ram(api, kind)
    store.update_job(failed["id"], generation=current_generation())
    retry = _start(client, a, kind)
    assert retry["generation"] != current_generation()
    _finish(api, retry)  # Tiến trình con chạy trước khi giao diện hỏi trạng thái.


@pytest.mark.parametrize("kind", ["delete", "index"])
def test_cancel_cannot_remove_another_jobs_generation(api, tmp_path, kind):
    client, store = api
    a, failed = _low_ram(api, kind)
    b = _add(api, OTHER)
    store.update_job(failed["id"], generation=b["generation"])
    _add(api, THIRD)
    roots = [tmp_path / folder / b["generation"] for folder in ("corpus", "index")]

    def snapshot():
        return {path: path.read_bytes() for root in roots for path in root.rglob("*") if path.is_file()}

    before = snapshot()
    assert all(root.is_dir() for root in roots)
    response = client.post(f"/api/uploads/{a['id']}/cancel", headers=HOST)
    assert response.status_code == 200 and response.json()["status"] == "cancelled"
    assert snapshot() == before


@pytest.mark.parametrize("owner", [None, "other-job"])
def test_status_requires_matching_job_id(api, tmp_path, owner):
    client, store = api
    path = tmp_path / "current.json"
    current = json.loads(path.read_text(encoding="utf-8"))
    assert "job_id" not in current
    assert client.get("/api/status", headers=HOST).json()["document_count"] > 0
    if owner:
        path.write_text(json.dumps({**current, "job_id": owner}), encoding="utf-8")
    job = _start(client, _upload(client, AMEND))
    store.update_job(job["id"], generation=current["generation"])
    assert client.get("/api/status", headers=HOST).json().get("job_id") == job["id"]
    store.update_job(job["id"], pid=999999)
    client.get("/api/status", headers=HOST)
    assert store.get_job(job["id"])["status"] == "interrupted"


def test_cancel_keeps_unidentified_final_directories(api, tmp_path):
    client, _ = api
    a, failed = _low_ram(api, "index")
    paths = [tmp_path / kind / failed["generation"] / "keep" for kind in ("index", "corpus")]
    for path in paths:
        path.parent.mkdir()
        path.touch()
    response = client.post(f"/api/uploads/{a['id']}/cancel", headers=HOST)
    assert response.status_code == 200
    assert all(path.is_file() for path in paths)


def test_status_recovers_delete_after_writing_current(api, tmp_path, monkeypatch):
    client, store = api
    a = _upload(client, AMEND)
    added = _start(client, a)
    _finish(api, added)
    job = _start(client, a, "delete")

    def crash(*args, **kwargs):
        raise SystemExit("đã đổi current.json")

    with monkeypatch.context() as patch:
        patch.setattr(jobs, "_settle", crash)
        with pytest.raises(SystemExit):
            jobs.execute(job["id"], machine=_Plenty(), engine_runner=run_real_delete)
    store.update_job(job["id"], pid=999999)
    current = json.loads((tmp_path / "current.json").read_text(encoding="utf-8"))
    assert current.get("job_id") == job["id"]
    assert client.get("/api/status", headers=HOST).json()["engine"] == "ready"
    assert store.get_job(job["id"])["status"] == "succeeded"
    assert store.get_upload(a["id"])["status"] == "deleted"
    assert not (tmp_path / "uploads" / a["id"]).exists()
    for folder in ("index", "corpus"):
        assert not (tmp_path / folder / added["generation"]).exists()
        assert (tmp_path / folder / current["generation"]).is_dir()


@pytest.mark.parametrize("state", ["failed", "interrupted", "cancelled", "succeeded", "needs_confirmation"])
def test_index_reserves_generation_even_without_directory(api, state):
    client, store = api
    store.create_job("earlier", "gen-0042", 0, status=state)
    job = _start(client, _upload(client, AMEND))
    assert job["generation"] == "gen-0043"
