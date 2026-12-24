import threading
import time
from types import SimpleNamespace

import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient

from vihippo.chat.app import create_app
from vihippo.chat.library import Library
from vihippo.chat.service import RealService
from vihippo.chat.store import Store

HOST = {"Host": "127.0.0.1:8766"}


@pytest.fixture(scope="module")
def library():
    return Library()


class FakeEngine:
    def __init__(self, tracker):
        self.tracker = tracker
        tracker["live"] += 1
        tracker["max"] = max(tracker["max"], tracker["live"])
        tracker["loads"] += 1

    def close(self):
        self.tracker["live"] -= 1


def _service(library, **kwargs):
    tracker = {"live": 0, "max": 0, "loads": 0}
    rewrites = []

    def factory():
        return FakeEngine(tracker)

    def rewrite(question, history):
        rewrites.append((question, history))
        if kwargs.get("rewrite_error"):
            raise RuntimeError("rewrite failed")
        return f"độc lập: {question}"

    def retrieve(engine, question):
        pid = next(iter(library.corpus().passages))
        return SimpleNamespace(ranking=[(pid, 1.0)], statuses={pid: "valid"}, time_scope=SimpleNamespace(kind="current", as_of=None))

    def generate(question, passages):
        return {"answer": "10 ngày", "refused": False, "citations": [1], "explanation": "Theo đoạn 1."}

    service = RealService(
        library,
        engine_factory=factory,
        rewrite=kwargs.get("rewrite", rewrite),
        retrieve=retrieve,
        generate=generate,
    )
    service.tracker = tracker
    service.rewrites = rewrites
    return service


def _client(tmp_path, library, service):
    store = Store(tmp_path / "app.sqlite")
    app = create_app(service, store, library)
    return store, TestClient(app, base_url="http://127.0.0.1:8766")


def _ask(client, conv_id, content):
    response = client.post(f"/api/conversations/{conv_id}/messages", json={"content": content}, headers=HOST)
    assert response.status_code == 200
    return response.text


def test_first_turn_skips_rewrite_follow_up_rewrites(tmp_path, library):
    service = _service(library)
    store, client = _client(tmp_path, library, service)
    with client:
        conv = client.post("/api/conversations", headers=HOST).json()
        first = _ask(client, conv["id"], "Quyết định 1089/QĐ-ĐHH có hiệu lực từ khi nào?")
        assert "rewriting" not in first
        assert service.rewrites == []
        second = _ask(client, conv["id"], "Còn ngày ký?")
        assert "rewriting" in second
        assert service.rewrites and service.rewrites[0][0] == "Còn ngày ký?"
        loaded = client.get(f"/api/conversations/{conv['id']}", headers=HOST).json()
        assert loaded["messages"][-1]["standalone_question"] == "độc lập: Còn ngày ký?"
    store.close()


def test_rewrite_error_uses_original_question(tmp_path, library):
    service = _service(library, rewrite_error=True)
    seen = []

    def retrieve(engine, question):
        seen.append(question)
        pid = next(iter(library.corpus().passages))
        return SimpleNamespace(ranking=[(pid, 1.0)], statuses={pid: "valid"}, time_scope=SimpleNamespace(kind="current", as_of=None))

    service._retrieve = retrieve
    store, client = _client(tmp_path, library, service)
    with client:
        conv = client.post("/api/conversations", headers=HOST).json()
        _ask(client, conv["id"], "Câu đầu")
        _ask(client, conv["id"], "Còn ngày ký?")
        assert seen[-1] == "Còn ngày ký?"
        loaded = client.get(f"/api/conversations/{conv['id']}", headers=HOST).json()
        assert loaded["messages"][-1]["standalone_question"] == "Còn ngày ký?"
    store.close()


def test_disconnect_still_saves_answer(tmp_path, library):
    service = _service(library)
    started = threading.Event()

    def generate(question, passages):
        started.set()
        time.sleep(0.4)
        return {"answer": "đã lưu", "refused": False, "citations": [1], "explanation": "ok"}

    service._generate = generate
    store, client = _client(tmp_path, library, service)
    with client:
        conv = client.post("/api/conversations", headers=HOST).json()
        with client.stream(
            "POST",
            f"/api/conversations/{conv['id']}/messages",
            json={"content": "Hỏi rồi ngắt"},
            headers=HOST,
        ) as response:
            assert response.status_code == 200
            next(response.iter_lines())
        assert started.wait(2)
        deadline = time.time() + 3
        loaded = None
        while time.time() < deadline:
            loaded = client.get(f"/api/conversations/{conv['id']}", headers=HOST).json()
            if any(msg["role"] == "assistant" for msg in loaded["messages"]):
                break
            time.sleep(0.05)
        assert loaded is not None
        assert loaded["messages"][-1]["role"] == "assistant"
        assert loaded["messages"][-1]["content"] == "đã lưu"
    store.close()


def test_real_service_error_hides_endpoint_and_key(tmp_path, library):
    service = _service(library)

    def generate(question, passages):
        raise RuntimeError("Azure failed at https://secret.openai.azure.com api-key=abcd")

    service._generate = generate
    store, client = _client(tmp_path, library, service)
    with client:
        conv = client.post("/api/conversations", headers=HOST).json()
        text = _ask(client, conv["id"], "Hỏi thử").lower()
        assert "secret.openai.azure.com" not in text
        assert "api-key" not in text
        assert "abcd" not in text
    store.close()


def test_engine_loads_lazily_and_never_two_at_once(tmp_path, library):
    service = _service(library)
    assert service.status()["engine"] == "cold"
    assert service.tracker["loads"] == 0
    store, client = _client(tmp_path, library, service)
    with client:
        conv = client.post("/api/conversations", headers=HOST).json()
        _ask(client, conv["id"], "Câu một")
        _ask(client, conv["id"], "Câu hai")
        assert service.tracker["loads"] == 1
        assert service.tracker["max"] == 1
        assert service.max_live_engines == 1
        assert service.status()["engine"] == "ready"
    store.close()


def test_retrieving_stage_waits_until_engine_loaded(library):
    service = _service(library)
    stages: list[str] = []
    started = threading.Event()
    release = threading.Event()

    def factory():
        started.set()
        assert release.wait(2)
        assert "loading" in stages
        assert "retrieving" not in stages
        return FakeEngine(service.tracker)

    service._engine_factory = factory

    def run():
        service.answer("Hỏi khi đang nạp", [], stages.append)

    worker = threading.Thread(target=run)
    worker.start()
    assert started.wait(2)
    assert stages == ["loading"]
    release.set()
    worker.join(2)
    assert stages == ["loading", "retrieving", "answering"]


def test_engine_load_logs_original_error_type_and_location(tmp_path, library, caplog):
    service = _service(library)

    def factory():
        raise MemoryError("secret https://hidden.example api-key=abcd")

    service._engine_factory = factory
    store, client = _client(tmp_path, library, service)
    with client:
        conv = client.post("/api/conversations", headers=HOST).json()
        with caplog.at_level("ERROR", logger="vihippo.chat"):
            text = client.post(
                f"/api/conversations/{conv['id']}/messages",
                json={"content": "Hỏi khi nạp lỗi"},
                headers=HOST,
            ).text
        assert "MemoryError" in caplog.text
        assert "test_chat_service.py" in caplog.text
        assert "hidden.example" not in caplog.text
        assert "api-key" not in caplog.text
        assert "abcd" not in caplog.text
        assert "hidden.example" not in text
    store.close()


def test_load_error_can_retry_without_restart(tmp_path, library):
    service = _service(library)
    attempts = {"n": 0}

    def factory():
        attempts["n"] += 1
        if attempts["n"] == 1:
            raise MemoryError("không đủ RAM")
        return FakeEngine(service.tracker)

    service._engine_factory = factory
    store, client = _client(tmp_path, library, service)
    with client:
        conv = client.post("/api/conversations", headers=HOST).json()
        first = client.post(
            f"/api/conversations/{conv['id']}/messages",
            json={"content": "Lần đầu lỗi nạp"},
            headers=HOST,
        )
        assert first.status_code == 200
        assert "error" in first.text
        assert service.status()["engine"] == "error"
        retry = _ask(client, conv["id"], "Lần đầu lỗi nạp")
        assert "done" in retry
        assert service.status()["engine"] == "ready"
        assert attempts["n"] == 2
    store.close()


def test_state_consistency_error_becomes_mismatch(tmp_path, library):
    class StateConsistencyError(RuntimeError):
        pass

    service = _service(library)

    def factory():
        raise StateConsistencyError("Index schema/config mismatch at https://secret.example")

    service._engine_factory = factory
    store, client = _client(tmp_path, library, service)
    with client:
        conv = client.post("/api/conversations", headers=HOST).json()
        failed = client.post(
            f"/api/conversations/{conv['id']}/messages",
            json={"content": "Hỏi khi lệch cấu hình"},
            headers=HOST,
        )
        assert failed.status_code == 200
        assert "không khớp cấu hình" in failed.text
        assert "secret.example" not in failed.text
        status = client.get("/api/status", headers=HOST).json()
        assert status["engine"] == "mismatch"
        blocked = client.post(
            f"/api/conversations/{conv['id']}/messages",
            json={"content": "Thử lại"},
            headers=HOST,
        )
        assert blocked.status_code == 503
        docs = client.get("/api/documents", headers=HOST)
        assert docs.status_code == 200 and docs.json()
    store.close()


def test_partial_engine_is_closed_when_prepare_fails(tmp_path, library, monkeypatch):
    closed = {"n": 0}

    class BoomEngine:
        _graph_state_available = True

        def prepare_retrieval_objects(self):
            raise RuntimeError("prepare failed")

        def close(self):
            closed["n"] += 1

    monkeypatch.setattr("vihippo.chat.service.index_dir", lambda: tmp_path / "index")
    monkeypatch.setattr("vihippo.corpus.load_corpus", lambda *_args, **_kwargs: object())
    monkeypatch.setattr("vihippo.engine.ViHippoRAG", lambda *_args, **_kwargs: BoomEngine())
    service = RealService(library)
    with pytest.raises(RuntimeError, match="prepare failed"):
        service._default_engine()
    assert closed["n"] == 1


def test_ensure_engine_drops_previous_before_factory(library):
    service = _service(library)
    order = []

    class Tracked(FakeEngine):
        def close(self):
            order.append("close")
            super().close()

    def factory():
        order.append("factory")
        return Tracked(service.tracker)

    service._engine_factory = factory
    service._retrieve = lambda engine, question: SimpleNamespace(
        ranking=[(next(iter(library.corpus().passages)), 1.0)],
        statuses={},
        time_scope=SimpleNamespace(kind="current", as_of=None),
    )
    service.answer("Câu một", [], lambda _stage: None)
    service._state = "cold"
    service.answer("Câu hai", [], lambda _stage: None)
    assert order == ["factory", "close", "factory"]
    assert service.tracker["max"] == 1


def test_public_error_uses_allowlist_and_logs_location(tmp_path, library, caplog):
    service = _service(library)

    def generate(question, passages):
        raise RuntimeError("library exploded in English at worker")

    service._generate = generate
    store, client = _client(tmp_path, library, service)
    with client:
        conv = client.post("/api/conversations", headers=HOST).json()
        with caplog.at_level("ERROR", logger="vihippo.chat"):
            text = _ask(client, conv["id"], "Hỏi thử")
        assert "library exploded" not in text
        assert "Không trả lời được lúc này" in text
        assert "RuntimeError" in caplog.text
        assert "library exploded" not in caplog.text
    store.close()


def test_real_and_fake_use_separate_sqlite_files(tmp_path, library, monkeypatch):
    monkeypatch.setenv("VIHIPPO_APP_DIR", str(tmp_path / "appdata"))
    fake_app = create_app(service=__import__("vihippo.chat.fake", fromlist=["FakeService"]).FakeService(library), library=library)
    real_app = create_app(service=RealService(library, engine_factory=lambda: FakeEngine({"live": 0, "max": 0, "loads": 0})), library=library)
    assert fake_app.state.store.path.name == "app.sqlite"
    assert real_app.state.store.path.name == "chat.sqlite"
    fake_app.state.store.close()
    real_app.state.store.close()


def test_missing_index_keeps_library_and_history(tmp_path, library, monkeypatch):
    monkeypatch.setattr("vihippo.chat.service.index_dir", lambda: None)
    service = RealService(library)
    store, client = _client(tmp_path, library, service)
    with client:
        status = client.get("/api/status", headers=HOST).json()
        assert status["engine"] == "missing"
        assert status["document_count"] > 0
        docs = client.get("/api/documents", headers=HOST)
        assert docs.status_code == 200 and docs.json()
        conv = client.post("/api/conversations", headers=HOST).json()
        listed = client.get("/api/conversations", headers=HOST).json()
        assert any(item["id"] == conv["id"] for item in listed)
        blocked = client.post(
            f"/api/conversations/{conv['id']}/messages",
            json={"content": "Hỏi khi chưa có chỉ mục"},
            headers=HOST,
        )
        assert blocked.status_code == 503
    store.close()
