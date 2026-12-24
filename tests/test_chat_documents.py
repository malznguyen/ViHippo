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


def test_documents_exclude_external_and_search_ignores_diacritics(client, library):
    listed = client.get("/api/documents", headers=HOST).json()
    ids = {item["id"] for item in listed}
    assert listed
    assert all(not library.corpus().docs[doc_id].external for doc_id in ids)
    external = next(doc.doc_id for doc in library.corpus().docs.values() if doc.external)
    assert external not in ids
    found = client.get("/api/documents", params={"q": "dai hoc hue"}, headers=HOST).json()
    assert found
    assert any("Huế" in (item["trich_yeu"] + item["short"]) or "ĐHH" in item["short"] for item in found)


def test_document_ids_with_slash_pipe_and_diacritics(client, library):
    pipe_id = next(doc.doc_id for doc in library.corpus().docs.values() if "|" in doc.doc_id and not doc.external)
    slash_id = next(doc.doc_id for doc in library.corpus().docs.values() if "/" in doc.doc_id and not doc.external)
    for doc_id in (pipe_id, slash_id, "1089/QĐ-ĐHH"):
        response = client.get("/api/document", params={"id": doc_id}, headers=HOST)
        assert response.status_code == 200, doc_id
        body = response.json()
        assert body["id"] == doc_id
        raw = body["raw"]
        assert body["passages"]
        for passage in body["passages"]:
            assert 0 <= passage["char_start"] <= passage["char_end"] <= len(raw)


def test_library_works_without_engine(client):
    status = client.get("/api/status", headers=HOST).json()
    assert status["fake"] is True
    assert status["document_count"] >= 250
    assert client.get("/api/documents", headers=HOST).status_code == 200
