import json

import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient

from vihippo.chat.app import create_app
from vihippo.chat.fake import FakeService
from vihippo.chat.library import Library
from vihippo.chat.store import Store

HOST = {"Host": "127.0.0.1:8766"}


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


def _parse_sse(text: str) -> list[tuple[str, object]]:
    events = []
    for block in text.split("\n\n"):
        if not block.strip():
            continue
        event = "message"
        data_lines = []
        for line in block.splitlines():
            if line.startswith("event:"):
                event = line.split(":", 1)[1].strip()
            elif line.startswith("data:"):
                data_lines.append(line.split(":", 1)[1].strip())
        raw = "\n".join(data_lines)
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            data = raw
        events.append((event, data))
    return events


def _ask(client, conv_id, content):
    response = client.post(f"/api/conversations/{conv_id}/messages", json={"content": content}, headers=HOST)
    assert response.status_code == 200
    return _parse_sse(response.text)


def test_sse_first_turn_skips_rewrite_and_returns_sources(client):
    conv = client.post("/api/conversations", headers=HOST).json()
    events = _ask(client, conv["id"], "Quyết định 1089/QĐ-ĐHH của Đại học Huế có hiệu lực từ thời điểm nào?")
    stages = [data["stage"] for event, data in events if event == "stage"]
    assert stages == ["retrieving", "answering"]
    assert events[-1][0] == "done"
    message = events[-1][1]
    assert message["standalone_question"] is None
    assert message["refused"] is False
    assert len(message["sources"]) == 5
    assert any(src["cited"] for src in message["sources"])
    assert message["sources"][0]["pid"]
    assert message["sources"][0]["text"]


def test_sse_follow_up_rewrites(client):
    conv = client.post("/api/conversations", headers=HOST).json()
    _ask(client, conv["id"], "Quyết định 1089/QĐ-ĐHH có hiệu lực từ thời điểm nào?")
    events = _ask(client, conv["id"], "Còn ngày ký?")
    stages = [data["stage"] for event, data in events if event == "stage"]
    assert stages[0] == "rewriting"
    assert "retrieving" in stages and "answering" in stages
    message = events[-1][1]
    assert message["standalone_question"]
    loaded = client.get(f"/api/conversations/{conv['id']}", headers=HOST).json()
    assert loaded["messages"][-1]["standalone_question"] == message["standalone_question"]


def test_sse_refuse_and_error(client):
    conv = client.post("/api/conversations", headers=HOST).json()
    refused = _ask(client, conv["id"], "Câu này giả lập: từ chối")
    assert refused[-1][0] == "done"
    assert refused[-1][1]["refused"] is True
    assert refused[-1][1]["sources"]

    conv2 = client.post("/api/conversations", headers=HOST).json()
    failed = _ask(client, conv2["id"], "Câu này giả lập: lỗi")
    assert failed[-1][0] == "error"
    assert "azure" not in failed[-1][1]["message"].lower()
    assert "http" not in failed[-1][1]["message"].lower()
    loaded = client.get(f"/api/conversations/{conv2['id']}", headers=HOST).json()
    assert loaded["messages"][0]["role"] == "user"


def test_sse_amended_source(client):
    conv = client.post("/api/conversations", headers=HOST).json()
    events = _ask(client, conv["id"], "Nội dung giả lập: sửa đổi")
    message = events[-1][1]
    assert message["sources"][0]["status"] == "amended"


def test_retry_last_unanswered_does_not_duplicate_user_message(client):
    conv = client.post("/api/conversations", headers=HOST).json()
    failed = _ask(client, conv["id"], "Câu này giả lập: lỗi")
    assert failed[-1][0] == "error"
    loaded = client.get(f"/api/conversations/{conv['id']}", headers=HOST).json()
    users = [msg for msg in loaded["messages"] if msg["role"] == "user"]
    assert len(users) == 1
    user_id = users[0]["id"]
    retry = client.post(
        f"/api/conversations/{conv['id']}/messages",
        json={"content": "Câu này giả lập: lỗi", "retry_message_id": user_id},
        headers=HOST,
    )
    assert retry.status_code == 200
    loaded = client.get(f"/api/conversations/{conv['id']}", headers=HOST).json()
    users = [msg for msg in loaded["messages"] if msg["role"] == "user"]
    assert len(users) == 1
    assert users[0]["id"] == user_id


def test_retry_old_error_after_later_success_is_rejected(client):
    conv = client.post("/api/conversations", headers=HOST).json()
    _ask(client, conv["id"], "Câu này giả lập: lỗi")
    first = client.get(f"/api/conversations/{conv['id']}", headers=HOST).json()["messages"][0]
    _ask(client, conv["id"], "Quyết định 1089/QĐ-ĐHH có hiệu lực từ thời điểm nào?")
    retry = client.post(
        f"/api/conversations/{conv['id']}/messages",
        json={"content": first["content"], "retry_message_id": first["id"]},
        headers=HOST,
    )
    assert retry.status_code == 409
    loaded = client.get(f"/api/conversations/{conv['id']}", headers=HOST).json()
    users = [msg for msg in loaded["messages"] if msg["role"] == "user"]
    assert len(users) == 2
    assert users[0]["id"] == first["id"]
