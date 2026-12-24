import pytest

pytest.importorskip("fastapi")

from vihippo.chat.store import Store


def test_store_create_read_delete_and_keeps_sources(tmp_path):
    store = Store(tmp_path / "app.sqlite")
    conv = store.create_conversation()
    assert conv["title"] == "Cuộc trò chuyện mới"
    store.add_user_message(conv["id"], "Hạn nộp hồ sơ?")
    payload = {
        "role": "assistant",
        "content": "10 ngày làm việc",
        "refused": False,
        "explanation": "Theo điều 1.",
        "standalone_question": None,
        "sources": [{
            "n": 1, "cited": True, "pid": "70/QĐ-ĐHH#Đ1.K2", "doc_id": "70/QĐ-ĐHH",
            "citation": "QĐ 70/QĐ-ĐHH, Điều 1, Khoản 2", "text": "10 ngày làm việc",
            "status": "amended", "status_note": "sửa đổi", "superseded_by": None,
        }],
        "time_scope": {"kind": "current", "as_of": None},
    }
    saved = store.add_assistant_message(conv["id"], payload)
    loaded = store.get_conversation(conv["id"])
    assert loaded is not None
    assert loaded["title"].startswith("Hạn nộp")
    assistant = loaded["messages"][1]
    assert assistant["sources"][0]["pid"] == "70/QĐ-ĐHH#Đ1.K2"
    assert assistant["sources"][0]["text"] == "10 ngày làm việc"
    assert saved["id"] == assistant["id"]
    renamed = store.rename_conversation(conv["id"], "Hồ sơ")
    assert renamed["title"] == "Hồ sơ"
    assert store.delete_conversation(conv["id"]) is True
    assert store.get_conversation(conv["id"]) is None
    store.close()
