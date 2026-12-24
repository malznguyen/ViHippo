import json
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient

from vihippo.chat.app import create_app
from vihippo.chat.fake import TRIGGER_AMENDED, FakeService
from vihippo.chat.library import Library
from vihippo.chat.schools import STATE, UNKNOWN, school_of
from vihippo.chat.service import RealService
from vihippo.chat.store import Store

HOST = {"Host": "127.0.0.1:8766"}
HUE, VAN_HIEN = "Đại học Huế", "Đại học Văn Hiến"


@pytest.fixture(scope="module")
def library():
    return Library(Path("data/corpus_flat"), "2026-12-24")


def _client(tmp_path, library, service):
    store = Store(tmp_path / "app.sqlite")
    return store, TestClient(create_app(service, store, library), base_url="http://127.0.0.1:8766")


def _ask(client, conv_id, **body):
    response = client.post(f"/api/conversations/{conv_id}/messages", json=body, headers=HOST)
    assert response.status_code == 200, response.text
    return json.loads(response.text.split("event: done\ndata: ", 1)[1].split("\n\n", 1)[0])


@pytest.mark.parametrize(("raw", "expected"), [
    ("BỘ GIÁO DỤC VÀ ĐÀO TẠO\nĐẠI HỌC HUẾ Độc lập – Tự do – Hạnh phúc\nSố: 1/QĐ-ĐHH", HUE),
    ("ĐẠI HỌC HUẾ\nTRƯỜNG ĐẠI HỌC NÔNG LÂM\nSố: 1/QĐ", HUE),
    ("TRƯỜNG ĐẠI HỌC KHOA HỌC\nSố: 1/TB\nHuế, ngày 10 tháng 11 năm 2026\nTHÔNG BÁO", HUE),
    ("TRƯỜNG ĐẠI HỌC KHOA HỌC\nSố: 1/TB\nThái Nguyên, ngày 10 tháng 11 năm 2026", "Đại học Khoa Học"),
    ("BỘ CÔNG THƯƠNG\nTRƯỜNG ĐẠI HỌC CÔNG NGHIỆP\nTHÀNH PHỐ H Ồ CHÍ MINH", "Đại học Công nghiệp TP.HCM"),
    ("QUY CHẾ\nTUYỂN SINH\n(Ban hành kèm theo Quyết định 9 của Hiệu trưởng Trường Đại học Cần Thơ)", "Đại học Cần Thơ"),
    ("BỘ GIÁO DỤC VÀ ĐÀO TẠO\nHỌC VIỆN NGÂN HÀNG\nQUYẾT ĐỊNH", "Học viện Ngân Hàng"),
    ("BỘ GIÁO DỤC VÀ ĐÀO TẠO\nSố: 08/2021/TT-BGDĐT\nTHÔNG TƯ\nQuy chế đào tạo trình độ đại học", STATE),
    ("QUY ĐỊNH\nVề đào tạo trình độ đại học", UNKNOWN),
    ("", UNKNOWN),
])
def test_school_of_reads_header(raw, expected):
    assert school_of(raw) == expected


def test_whole_corpus_matches_manifest(library):
    rows = [json.loads(line) for line in Path("data/corpus_manifest.jsonl").read_text(encoding="utf-8").splitlines()]
    issuers = {f"{Path(row['txt_path']).parent.name}__{Path(row['txt_path']).name}": row["co_quan"] for row in rows}
    schools = library.doc_schools()
    assert len(schools) == 250
    for doc_id, school in schools.items():
        issuer = issuers[library.corpus().docs[doc_id].file]
        expected = STATE if issuer == "Thủ tướng Chính phủ" else issuer.split(", ")[-1].replace("Trường ", "")
        assert school == expected, doc_id


def test_schools_endpoint_and_document_filter(tmp_path, library):
    store, client = _client(tmp_path, library, FakeService(library))
    schools = client.get("/api/schools", headers=HOST).json()
    assert schools[0] == {"name": VAN_HIEN, "count": 125}
    assert STATE not in {item["name"] for item in schools}
    listed = client.get("/api/documents", params={"school": HUE}, headers=HOST).json()
    assert len(listed) == next(item["count"] for item in schools if item["name"] == HUE)
    assert {item["school"] for item in listed} == {HUE}
    assert client.get("/api/document", params={"id": listed[0]["id"]}, headers=HOST).json()["school"] == HUE
    store.close()


@pytest.mark.parametrize("question", ["Học phí nộp khi nào?", f"{TRIGGER_AMENDED} văn bằng", "zzz"])
def test_fake_answer_uses_only_chosen_school(tmp_path, library, question):
    store, client = _client(tmp_path, library, FakeService(library))
    conv = client.post("/api/conversations", headers=HOST).json()["id"]
    message = _ask(client, conv, content=question, school=HUE)
    assert message["school"] == HUE
    assert len(message["sources"]) == 5
    assert {library.doc_schools()[src["doc_id"]] for src in message["sources"]} <= {HUE, STATE}
    assert client.get(f"/api/conversations/{conv}", headers=HOST).json()["messages"][-1]["school"] == HUE
    store.close()


def test_unknown_school_is_rejected_and_question_not_saved(tmp_path, library):
    store, client = _client(tmp_path, library, FakeService(library))
    conv = client.post("/api/conversations", headers=HOST).json()["id"]
    response = client.post(f"/api/conversations/{conv}/messages", json={"content": "Hỏi", "school": "Đại học Mặt Trăng"}, headers=HOST)
    assert response.status_code == 422
    assert "Đại học Mặt Trăng" in response.json()["detail"]
    assert store.get_conversation(conv)["messages"] == []
    store.close()


def _real(library, seen, **kwargs):
    def retrieve(_engine, _question):
        # Đoạn của Văn Hiến đứng trước hết, như khi hỏi chung chung.
        pids = sorted(library.corpus().passages, key=lambda pid: not library.in_school(pid, VAN_HIEN))
        return SimpleNamespace(ranking=[(pid, 1.0 / n) for n, pid in enumerate(pids, 1)], statuses={},
                               time_scope=SimpleNamespace(kind="current", as_of=None))

    def generate(question, passages):
        seen.append((question, [p["pid"] for p in passages]))
        return {"answer": "Trả lời", "refused": False, "citations": [1], "explanation": ""}

    return RealService(library, engine_factory=object, retrieve=retrieve, generate=generate, **kwargs)


def test_real_service_filters_before_taking_top_five(tmp_path, library):
    seen = []
    store, client = _client(tmp_path, library, _real(library, seen))
    for school in (HUE, None):
        conv = client.post("/api/conversations", headers=HOST).json()["id"]
        message = _ask(client, conv, content="Học phí?", **({"school": school} if school else {}))
        used = {library.doc_schools()[library.passage(pid).doc_id] for pid in seen[-1][1]}
        assert len(seen[-1][1]) == 5
        assert [src["n"] for src in message["sources"]] == [1, 2, 3, 4, 5]
        assert used <= {HUE, STATE} if school else used <= {VAN_HIEN, STATE}
    store.close()


def test_follow_up_rewrite_knows_current_school(tmp_path, library):
    seen, prompts = [], []
    service = _real(library, seen)
    service._chat = lambda _system, prompt: prompts.append(prompt) or json.dumps({"question": "câu đã viết lại"})
    store, client = _client(tmp_path, library, service)
    conv = client.post("/api/conversations", headers=HOST).json()["id"]
    _ask(client, conv, content="Học phí Đại học Huế?", school=HUE)
    _ask(client, conv, content="Còn hạn nộp?", school=VAN_HIEN)
    assert f"Trường đang chọn: {VAN_HIEN}" in prompts[0]
    assert seen[-1][0] == "câu đã viết lại"
    _ask(client, conv, content="Còn gì nữa?")
    assert "Trường đang chọn" not in prompts[1]
    store.close()


def test_schools_follow_corpus_reload(tmp_path):
    source = tmp_path / "corpus"
    source.mkdir()
    (source / "a.txt").write_text("ĐẠI HỌC HUẾ\nSố: 1/QĐ-ĐHH\nHuế, ngày 1 tháng 2 năm 2024\n\nQUYẾT ĐỊNH\nVề học phí\n\nĐiều 1. Học phí\nNộp trước ngày 5.\n", encoding="utf-8")
    library = Library(source, "2026-12-24")
    assert library.list_schools() == [{"name": HUE, "count": 1}]
    (source / "b.txt").write_text("TRƯỜNG ĐẠI HỌC VĂN HIẾN\nSố: 2/QĐ-VHU\nTP. Hồ Chí Minh, ngày 1 tháng 2 năm 2024\n\nQUYẾT ĐỊNH\nVề học phí\n\nĐiều 1. Học phí\nNộp trước ngày 9.\n", encoding="utf-8")
    library.reload()
    assert {item["name"] for item in library.list_schools()} == {HUE, VAN_HIEN}
