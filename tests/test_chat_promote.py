"""Thử lại và hủy sau khi đổi tên thư mục nhưng chưa đổi current.json."""
import os
from contextlib import closing
from pathlib import Path

import pytest
from test_chat_delete_real import AMEND, OTHER, _add, _prepare
from test_chat_index_real import _LLM, _Plenty

from vihippo.chat import jobs
from vihippo.chat.delete_engine import run_real_delete
from vihippo.chat.index_engine import run_real_index
from vihippo.chat.lean_store import lean_parquet_stores
from vihippo.chat.paths import corpus_dir, current_generation, index_dir
from vihippo.chat.store import Store
from vihippo.corpus import load_corpus


def _interrupt(app, store, monkeypatch, kind, stop_after):
    if kind == "delete":
        upload_id = _add(app, AMEND, "gen-0002")
        runner = run_real_delete
    else:
        upload_id = store.create_upload("a.txt", "", "previewed", {"estimate_usd": 1.0})["id"]
        parts = app / "uploads" / upload_id / "parts"
        parts.mkdir(parents=True)
        (parts / f"upload-{upload_id}__01.txt").write_text(AMEND, encoding="utf-8")
        runner = run_real_index
    job = store.create_job(upload_id, "gen-0003", 1.0, kind=kind)
    before = current_generation()
    replace = os.replace

    def cut(src, dst):
        replace(src, dst)
        if Path(dst) == app / stop_after / job["generation"]:
            raise SystemExit("mất điện")

    with monkeypatch.context() as patch:
        patch.setattr(os, "replace", cut)
        with pytest.raises(SystemExit, match="mất điện"):
            jobs.execute(job["id"], machine=_Plenty(), engine_runner=runner)
    assert current_generation() == before
    assert (app / "corpus" / "gen-0003").is_dir()
    assert (app / "index" / "gen-0003").is_dir() == (stop_after == "index")
    store.update_job(job["id"], pid=999999, pid_created=1)
    jobs.reconcile_jobs(store)
    assert store.get_job(job["id"])["status"] == "interrupted"
    return job, runner


def _assert_clean(app):
    for kind in ("corpus", "index"):
        assert not (app / kind / "gen-0003").exists()
        assert not list((app / kind).glob("*.partial"))


@pytest.mark.parametrize("kind", ["delete", "index"])
@pytest.mark.parametrize("stop_after", ["corpus", "index"])
@pytest.mark.parametrize("later", [1, 0, 2], ids=["with-B", "immediate", "with-B-C"])
def test_retry_interrupted_promotion(tmp_path, monkeypatch, kind, stop_after, later):
    from vihippo import config as C
    from vihippo.engine import ViHippoRAG

    app = _prepare(tmp_path, monkeypatch)
    calls = []
    infer = _LLM.infer

    def count(self, messages, **kwargs):
        calls.append(1)
        return infer(self, messages, **kwargs)

    monkeypatch.setattr(_LLM, "infer", count)
    with closing(Store(app / "app.sqlite")) as store:
        job, runner = _interrupt(app, store, monkeypatch, kind, stop_after)
        assert calls
        if later:
            _add(app, OTHER, jobs.next_generation())
            assert current_generation() == "gen-0004"
        if later == 2:
            third = OTHER.replace("300/QĐ", "400/QĐ").replace("ZEBRA-NOI-TRU-991", "CHARLIE-992")
            _add(app, third, jobs.next_generation())
        calls.clear()
        jobs.execute(job["id"], machine=_Plenty(), engine_runner=runner)
        finished = store.get_job(job["id"])
        assert finished["status"] == "succeeded", finished["error"]
        assert finished["generation"] == current_generation()

    corpus = load_corpus(corpus_dir(), reference_date="2026-12-21")
    texts = {p.content for p in corpus.passages.values()}
    assert any("ZEBRA-NOI-TRU-991" in text for text in texts) == bool(later)
    assert any("CHARLIE-992" in text for text in texts) == (later == 2)
    assert any("Khoản một đã được sửa" in text for text in texts) == (kind == "index")
    assert not calls, "Đã gọi LLM lần nữa khi thử lại"
    monkeypatch.setattr(C, "OUTPUT_DIR", index_dir())
    with lean_parquet_stores():
        engine = ViHippoRAG(corpus, profile="v2")
    with closing(engine):
        engine.prepare_retrieval_objects()
        assert engine.chunk_embedding_store.get_all_texts() == texts
    _assert_clean(app)


def test_retry_keeps_paid_openie_when_index_destination_was_occupied(tmp_path, monkeypatch):
    app = _prepare(tmp_path, monkeypatch)
    with closing(Store(app / "app.sqlite")) as store:
        job, runner = _interrupt(app, store, monkeypatch, "index", "corpus")
        # Chỉ mục đã trích xuất còn ở .partial, đích trùng tên chưa có OpenIE.
        (app / "index" / job["generation"]).mkdir()

        def refuse(*args, **kwargs):
            pytest.fail("Không được trích xuất lại đoạn đã xong")

        monkeypatch.setattr(_LLM, "infer", refuse)
        jobs.execute(job["id"], machine=_Plenty(), engine_runner=runner)
        assert store.get_job(job["id"])["status"] == "succeeded"
    _assert_clean(app)


@pytest.mark.parametrize("stop_after", ["corpus", "index"])
def test_cancel_interrupted_delete(tmp_path, monkeypatch, stop_after):
    from test_chat_upload import HOST, _client

    with monkeypatch.context() as patch:
        app = _prepare(tmp_path, patch)
        with closing(Store(app / "app.sqlite")) as store:
            job, _ = _interrupt(app, store, patch, "delete", stop_after)
    monkeypatch.setenv("VIHIPPO_APP_DIR", str(app))
    monkeypatch.setenv("VIHIPPO_CHAT_FAKE", "1")
    client, store, _ = _client(app)
    with closing(store):
        response = client.post(f"/api/uploads/{job['upload_id']}/cancel", headers=HOST)
        assert response.status_code == 200
        assert store.get_job(job["id"])["status"] == "cancelled"
    assert current_generation() == "gen-0002"
    assert (corpus_dir() / f"upload-{job['upload_id']}__01.txt").is_file()
    assert next(index_dir().rglob("graph.pickle")).is_file()
    _assert_clean(app)


@pytest.mark.parametrize("target", ["corpus", "index"])
def test_promote_refuses_a_destination_created_during_job(tmp_path, monkeypatch, target):
    from test_chat_upload import _prepare as prepare_fake

    app = prepare_fake(monkeypatch, tmp_path)
    destination = app / target / "gen-0002"

    def collide(ctx):
        destination.mkdir()
        (destination / "keep").touch()

    with closing(Store(app / "app.sqlite")) as store:
        upload = store.create_upload("a.txt", "", "previewed", None)
        job = store.create_job(upload["id"], "gen-0002", 1)
        jobs.execute(job["id"], machine=_Plenty(), engine_runner=collide)
        assert store.get_job(job["id"])["status"] == "failed"
    assert current_generation() == "gen-0001"
    assert (destination / "keep").is_file()
    for kind in ("corpus", "index"):
        assert (app / kind / "gen-0002.partial").is_dir()


def test_cleanup_never_drops_current_even_when_higher_generations_exist(tmp_path, monkeypatch):
    from test_chat_upload import _prepare as prepare_fake

    app = prepare_fake(monkeypatch, tmp_path)
    for generation in ("gen-0002", "gen-0003"):
        (app / "index" / generation).mkdir()
    jobs.cancel_generation(app, "gen-0001")
    jobs._prune_old_indexes(app, set())
    assert (app / "index/gen-0001/marker.txt").is_file()
    assert (app / "corpus/gen-0001/base.txt").is_file()
