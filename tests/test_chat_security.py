import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient

from vihippo.chat.app import create_app
from vihippo.chat.fake import FakeService
from vihippo.chat.library import Library
from vihippo.chat.store import Store


@pytest.fixture(scope="module")
def library():
    return Library()


@pytest.fixture
def client(tmp_path, library):
    store = Store(tmp_path / "app.sqlite")
    app = create_app(FakeService(library), store, library)
    with TestClient(app, base_url="http://127.0.0.1:8766") as test_client:
        yield test_client
    store.close()


def test_rejects_foreign_host_and_origin(client):
    bad_host = client.get("/api/status", headers={"Host": "evil.example"})
    assert bad_host.status_code == 403
    conv = client.post("/api/conversations", headers={"Host": "127.0.0.1:8766"}).json()
    foreign = client.post(
        f"/api/conversations/{conv['id']}/messages",
        json={"content": "Xin chào"},
        headers={"Host": "127.0.0.1:8766", "Origin": "http://evil.example"},
    )
    assert foreign.status_code == 403
    allowed = client.post(
        "/api/conversations",
        headers={"Host": "127.0.0.1:8766", "Origin": "http://127.0.0.1:5173"},
    )
    assert allowed.status_code == 200


def test_error_does_not_leak_endpoint_or_key(client):
    conv = client.post("/api/conversations", headers={"Host": "127.0.0.1:8766"}).json()

    class Boom(FakeService):
        def answer(self, question, history, on_stage):
            on_stage("retrieving")
            raise RuntimeError("Azure failed at https://secret.openai.azure.com api-key=abcd")

    boom_app = create_app(Boom(client.app.state.library), client.app.state.store, client.app.state.library)
    with TestClient(boom_app, base_url="http://127.0.0.1:8766") as boom:
        response = boom.post(
            f"/api/conversations/{conv['id']}/messages",
            json={"content": "Hỏi thử"},
            headers={"Host": "127.0.0.1:8766"},
        )
    text = response.text.lower()
    assert "secret.openai.azure.com" not in text
    assert "api-key" not in text
    assert "abcd" not in text
