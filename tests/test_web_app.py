import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient

from vihippo.web.app import create_app


def test_local_app_with_fake_service():
    class Fake:
        def ready(self):
            return True

        def ask(self, question, estimate):
            assert question == "Hạn nộp?" and estimate["llm_calls"] == 2
            return {"answer": "10 ngày", "citations": [1], "refused": False, "explanation": "",
                    "passages": [{"pid": "p1", "citation": "Điều 1", "content": "10 ngày"}],
                    "trace": {"ppr": [], "vector": [], "rrf": [], "final": []}}

    client = TestClient(create_app(Fake()))
    assert client.get("/").status_code == 200
    assert client.get("/api/status").json()["ready"] is True
    estimate = client.post("/api/estimate", json={"question": "Hạn nộp?"}).json()
    assert estimate["estimated_usd"] < 3 and estimate["embedding_calls"] == 2
    result = client.post("/api/ask", json={"question": "Hạn nộp?"}).json()
    assert result["answer"] == "10 ngày" and result["citations"] == [1]
    assert client.post("/api/ask", json={"question": "   "}).status_code == 422
