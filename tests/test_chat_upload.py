import json
import os
import time
from pathlib import Path

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("docx")
from fastapi.testclient import TestClient

from vihippo.chat.app import create_app
from vihippo.chat.fake import FakeService
from vihippo.chat.ingest import PASSAGE_USD
from vihippo.chat.jobs import (
    CostOverrun,
    Machine,
    OpenIEFailed,
    cancel_generation,
    execute,
    next_generation,
    reconcile_jobs,
)
from vihippo.chat.library import Library
from vihippo.chat.store import Store
from vihippo.corpus import load_corpus

DECISION = """TRƯỜNG ĐẠI HỌC ABC
Số: 100/QĐ-ĐHABC
Hà Nội, ngày 15 tháng 8 năm 2023

QUYẾT ĐỊNH
Về việc ban hành Quy chế đào tạo trình độ thạc sĩ

HIỆU TRƯỞNG TRƯỜNG ĐẠI HỌC ABC

Căn cứ Thông tư số 23/2021/TT-BGDĐT ngày 30 tháng 8 năm 2021 của Bộ trưởng Bộ Giáo dục và Đào tạo;
Theo đề nghị của Trưởng phòng Đào tạo.

QUYẾT ĐỊNH:

Điều 1. Ban hành kèm theo Quyết định này Quy chế đào tạo trình độ thạc sĩ.
Điều 2. Quyết định này có hiệu lực từ ngày 01/9/2023.
Điều 3. Trưởng phòng Đào tạo chịu trách nhiệm thi hành Quyết định này.
"""

NEW_DECISION = DECISION.replace("100/QĐ-ĐHABC", "200/QĐ-ĐHABC").replace(
    "Quy chế đào tạo trình độ thạc sĩ", "Quy chế lưu trú nội trú"
)

HOST = {"Host": "127.0.0.1:8766"}


class Plenty(Machine):
    def free_ram(self) -> int:
        return 8 * 1024**3

    def free_disk(self, path):
        return 8 * 1024**3


def _prepare(monkeypatch, tmp_path: Path, text: str = DECISION) -> Path:
    monkeypatch.setenv("VIHIPPO_APP_DIR", str(tmp_path))
    monkeypatch.setenv("VIHIPPO_CHAT_FAKE", "1")
    monkeypatch.setenv("VIHIPPO_REFERENCE_DATE", "2026-12-21")
    corpus = tmp_path / "corpus" / "gen-0001"
    index = tmp_path / "index" / "gen-0001"
    corpus.mkdir(parents=True)
    index.mkdir(parents=True)
    (index / "marker.txt").write_text("index", encoding="utf-8")
    (corpus / "base.txt").write_text(text, encoding="utf-8")
    (tmp_path / "current.json").write_text(
        json.dumps({"generation": "gen-0001", "corpus": "corpus/gen-0001", "index": "index/gen-0001"}, ensure_ascii=False),
        encoding="utf-8",
    )
    return tmp_path


def _client(tmp_path: Path):
    library = Library()
    store = Store(tmp_path / "app.sqlite")
    app = create_app(FakeService(library), store, library)
    client = TestClient(app, base_url="http://127.0.0.1:8766")
    return client, store, library


def _docx(path: Path, text: str) -> None:
    import docx

    document = docx.Document()
    for line in text.splitlines():
        document.add_paragraph(line)
    document.save(path)


def _pdf(path: Path, text: str | None) -> None:
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas

    font = Path(r"C:\Windows\Fonts\arial.ttf")
    if font.is_file() and "ArialVi" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("ArialVi", str(font)))
    doc = canvas.Canvas(str(path))
    if text:
        doc.setFont("ArialVi" if font.is_file() else "Helvetica", 11)
        y = 800
        for line in text.splitlines():
            doc.drawString(40, y, line)
            y -= 14
    doc.save()


def test_price_constant_is_marked_as_a_repo_estimate():
    assert 0.005 < PASSAGE_USD < 0.007
    source = Path("vihippo/chat/ingest.py").read_text(encoding="utf-8")
    assert "ước tính theo đơn giá dùng trong repo" in source


def test_upload_accepts_docx_and_pdf_and_rejects_the_bad_cases(tmp_path, monkeypatch):
    app_dir = _prepare(monkeypatch, tmp_path)
    client, store, _library = _client(app_dir)
    docx_path = tmp_path / "new.docx"
    pdf_path = tmp_path / "new.pdf"
    _docx(docx_path, NEW_DECISION)
    _pdf(pdf_path, NEW_DECISION.replace("200/QĐ-ĐHABC", "201/QĐ-ĐHABC"))

    docx = client.post("/api/uploads", headers=HOST, files={"file": ("quy-che.docx", docx_path.read_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")})
    assert docx.status_code == 200, docx.text
    body = docx.json()
    assert body["preview"]["can_index"] is True
    assert body["preview"]["new_passages"] >= 1
    assert "khoảng" in body["preview"]["estimate_label"]
    assert "ước tính" in Path("chat_ui/src/screens/UploadScreen.tsx").read_text(encoding="utf-8")
    assert body["preview"]["estimate_usd"] <= 3

    pdf = client.post("/api/uploads", headers=HOST, files={"file": ("quy-che.pdf", pdf_path.read_bytes(), "application/pdf")})
    assert pdf.status_code == 200, pdf.text
    assert pdf.json()["preview"]["can_index"] is True

    bad = client.post("/api/uploads", headers=HOST, files={"file": ("no.pdf", b"not-a-pdf", "application/pdf")})
    assert bad.json()["preview"]["refusal"]["code"] == "bad_signature"
    assert bad.json()["preview"]["refusal"]["next"]

    huge = b"%PDF-1.4\n" + b"0" * (20 * 1024 * 1024)
    large = client.post("/api/uploads", headers=HOST, files={"file": ("big.pdf", huge, "application/pdf")})
    assert large.json()["preview"]["refusal"]["code"] == "too_large"

    empty_pdf = tmp_path / "empty.pdf"
    _pdf(empty_pdf, None)
    scanned = client.post("/api/uploads", headers=HOST, files={"file": ("scan.pdf", empty_pdf.read_bytes(), "application/pdf")})
    assert scanned.json()["preview"]["refusal"]["code"] == "no_text"
    assert "OCR" in scanned.json()["preview"]["refusal"]["message"]

    note = tmp_path / "note.docx"
    _docx(note, "Ghi chú nội bộ.\nKhông có điều khoản.")
    plain = client.post("/api/uploads", headers=HOST, files={"file": ("note.docx", note.read_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")})
    assert plain.json()["preview"]["refusal"]["code"] == "no_passages"

    duplicate = client.post("/api/uploads", headers=HOST, files={"file": ("again.docx", docx_path.read_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")})
    # The first file used a new number. Re-upload the base number.
    _docx(tmp_path / "same.docx", DECISION)
    duplicate = client.post(
        "/api/uploads",
        headers=HOST,
        files={"file": ("same.docx", (tmp_path / "same.docx").read_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert duplicate.json()["preview"]["refusal"]["code"] == "duplicate"
    assert duplicate.json()["preview"]["duplicate"]["doc_id"]

    slipped = tmp_path / "outside"
    slipped.mkdir()
    _docx(tmp_path / "travel.docx", NEW_DECISION.replace("200/QĐ-ĐHABC", "202/QĐ-ĐHABC"))
    travel = client.post(
        "/api/uploads",
        headers=HOST,
        files={"file": ("../evil.docx", (tmp_path / "travel.docx").read_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert travel.status_code == 200
    saved = list((app_dir / "uploads").rglob("source.docx"))
    assert saved
    assert all(".." not in path.name for path in saved)
    assert not (app_dir / "evil.docx").exists()
    assert not (app_dir.parent / "evil.docx").exists()
    store.close()


def test_external_number_is_encouraged_and_old_passages_stay(tmp_path, monkeypatch):
    app_dir = _prepare(monkeypatch, tmp_path)
    before = load_corpus(app_dir / "corpus" / "gen-0001", reference_date="2026-12-21")
    cited = next(doc.so for doc in before.docs.values() if doc.external)
    text = DECISION.replace("100/QĐ-ĐHABC", cited).replace("Quy chế đào tạo trình độ thạc sĩ", "Quy chế được trích dẫn")
    _docx(tmp_path / "cited.docx", text)
    client, store, _library = _client(app_dir)
    response = client.post(
        "/api/uploads",
        headers=HOST,
        files={"file": ("cited.docx", (tmp_path / "cited.docx").read_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    body = response.json()["preview"]
    assert body["refusal"] is None
    assert any("trích dẫn" in warning for warning in body["warnings"])
    after = load_corpus(app_dir / "corpus" / "gen-0001", reference_date="2026-12-21")
    for pid, passage in before.passages.items():
        assert after.passages[pid].content == passage.content
    store.close()


def test_job_success_switches_generation_and_keeps_conversations(tmp_path, monkeypatch):
    app_dir = _prepare(monkeypatch, tmp_path)
    client, store, library = _client(app_dir)
    _docx(tmp_path / "new.docx", NEW_DECISION)
    uploaded = client.post(
        "/api/uploads",
        headers=HOST,
        files={"file": ("new.docx", (tmp_path / "new.docx").read_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    ).json()
    conversation = client.post("/api/conversations", headers=HOST).json()
    job = store.create_job(uploaded["id"], "gen-0002", uploaded["preview"]["estimate_usd"])
    execute(job["id"], machine=Plenty(), library=library)
    current = json.loads((app_dir / "current.json").read_text(encoding="utf-8"))
    assert current["generation"] == "gen-0002"
    assert current["corpus"] == "corpus/gen-0002"
    assert current["index"] == "index/gen-0002"
    assert (app_dir / "index" / "gen-0001" / "marker.txt").is_file()
    assert list((app_dir / "corpus" / "gen-0002").glob("upload-*.txt"))
    assert library.corpus_path.name == "gen-0002"
    assert client.get(f"/api/conversations/{conversation['id']}", headers=HOST).status_code == 200
    log = (app_dir / "uploads" / uploaded["id"] / "job.log").read_text(encoding="utf-8")
    assert "sao chép" in log and "trích xuất" in log and "kiểm tra" in log
    assert "Quy chế lưu trú" not in log
    assert "endpoint" not in log.lower() and "sk-" not in log
    finished = store.get_job(job["id"])
    assert finished["status"] == "succeeded"
    store.close()


def test_openie_failure_low_ram_and_cost_keep_the_old_generation(tmp_path, monkeypatch):
    app_dir = _prepare(monkeypatch, tmp_path)
    _docx(tmp_path / "new.docx", NEW_DECISION)
    client, store, library = _client(app_dir)
    uploaded = client.post(
        "/api/uploads",
        headers=HOST,
        files={"file": ("new.docx", (tmp_path / "new.docx").read_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    ).json()

    def fail_openie(_ctx):
        raise OpenIEFailed()

    job = store.create_job(uploaded["id"], "gen-0002", uploaded["preview"]["estimate_usd"])
    execute(job["id"], machine=Plenty(), engine_runner=fail_openie, library=library)
    assert json.loads((app_dir / "current.json").read_text(encoding="utf-8"))["generation"] == "gen-0001"
    assert store.get_job(job["id"])["status"] == "failed"
    assert "Chỉ mục cũ vẫn dùng được" in store.get_job(job["id"])["error"]
    assert (app_dir / "index" / "gen-0002.partial").is_dir()

    class Tight(Machine):
        def free_ram(self) -> int:
            return 512 * 1024**2

        def free_disk(self, path):
            return 8 * 1024**3

    ram = store.create_job(uploaded["id"], "gen-0003", uploaded["preview"]["estimate_usd"])
    execute(ram["id"], machine=Tight(), library=library)
    assert store.get_job(ram["id"])["status"] == "failed"
    assert "4 GB" in store.get_job(ram["id"])["error"]
    assert "đóng bớt ứng dụng" in store.get_job(ram["id"])["error"]
    assert not (app_dir / "index" / "gen-0003.partial").exists()

    def overrun(_ctx):
        raise CostOverrun(9)

    cost = store.create_job(uploaded["id"], "gen-0004", uploaded["preview"]["estimate_usd"])
    execute(cost["id"], machine=Plenty(), engine_runner=overrun, library=library)
    assert store.get_job(cost["id"])["status"] == "needs_confirmation"
    assert store.get_job(cost["id"])["revised_usd"] == 9
    assert json.loads((app_dir / "current.json").read_text(encoding="utf-8"))["generation"] == "gen-0001"
    store.close()


def test_retry_reuses_partial_and_cancel_removes_only_that_partial(tmp_path, monkeypatch):
    app_dir = _prepare(monkeypatch, tmp_path)
    (app_dir / "index" / "gen-0005.partial").mkdir(parents=True)
    (app_dir / "index" / "gen-0005.partial" / "other.txt").write_text("giữ", encoding="utf-8")
    partial = app_dir / "index" / "gen-0002.partial"
    partial.mkdir(parents=True)
    (partial / "copy.done").write_text("ok\n", encoding="utf-8")
    (partial / "paid.txt").write_text("đã trả", encoding="utf-8")
    (app_dir / "corpus" / "gen-0002.partial").mkdir(parents=True)
    shutil_copy = (app_dir / "corpus" / "gen-0001" / "base.txt").read_text(encoding="utf-8")
    (app_dir / "corpus" / "gen-0002.partial" / "base.txt").write_text(shutil_copy, encoding="utf-8")
    client, store, library = _client(app_dir)
    _docx(tmp_path / "new.docx", NEW_DECISION)
    uploaded = client.post(
        "/api/uploads",
        headers=HOST,
        files={"file": ("new.docx", (tmp_path / "new.docx").read_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    ).json()
    job = store.create_job(uploaded["id"], "gen-0002", uploaded["preview"]["estimate_usd"], status="failed")
    execute(job["id"], machine=Plenty(), library=library)
    assert not (app_dir / "index" / "gen-0003").exists()
    assert (app_dir / "index" / "gen-0002" / "paid.txt").read_text(encoding="utf-8") == "đã trả"
    assert next_generation(app_dir) == "gen-0006"
    cancel_generation(app_dir, "gen-0005")
    assert not (app_dir / "index" / "gen-0005.partial").exists()
    assert (app_dir / "index" / "gen-0002").is_dir()
    store.close()


def test_killed_job_leaves_the_old_generation(tmp_path, monkeypatch):
    import subprocess
    import sys

    from vihippo.chat.jobs import pid_alive, process_created_at

    app_dir = _prepare(monkeypatch, tmp_path)
    store = Store(app_dir / "app.sqlite")
    job = store.create_job("missing", "gen-0002", 0.01)
    proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        store.update_job(job["id"], pid=proc.pid, pid_created=process_created_at(proc.pid), status="running")
        proc.kill()
        proc.wait(timeout=5)
        for _ in range(50):
            if not pid_alive(proc.pid):
                break
            time.sleep(0.05)
        reconcile_jobs(store)
        assert store.get_job(job["id"])["status"] == "interrupted"
        assert json.loads((app_dir / "current.json").read_text(encoding="utf-8"))["generation"] == "gen-0001"
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)
    store.close()


def test_second_job_and_chat_are_blocked_while_indexing(tmp_path, monkeypatch):
    app_dir = _prepare(monkeypatch, tmp_path)
    client, store, _library = _client(app_dir)
    _docx(tmp_path / "new.docx", NEW_DECISION)
    uploaded = client.post(
        "/api/uploads",
        headers=HOST,
        files={"file": ("new.docx", (tmp_path / "new.docx").read_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    ).json()
    from vihippo.chat.jobs import process_created_at

    monkeypatch.setattr("vihippo.chat.uploads.spawn_job", lambda _job_id: (os.getpid(), process_created_at(os.getpid())))
    first = client.post(
        f"/api/uploads/{uploaded['id']}/index",
        headers=HOST,
        json={"estimate_usd": uploaded["preview"]["estimate_usd"]},
    )
    assert first.status_code == 200, first.text
    _docx(tmp_path / "other.docx", NEW_DECISION.replace("200/QĐ-ĐHABC", "203/QĐ-ĐHABC"))
    other = client.post(
        "/api/uploads",
        headers=HOST,
        files={"file": ("other.docx", (tmp_path / "other.docx").read_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    ).json()
    second = client.post(
        f"/api/uploads/{other['id']}/index",
        headers=HOST,
        json={"estimate_usd": other["preview"]["estimate_usd"]},
    )
    assert second.status_code == 409
    conversation = client.post("/api/conversations", headers=HOST).json()
    chat = client.post(f"/api/conversations/{conversation['id']}/messages", headers=HOST, json={"content": "Hỏi trong lúc lập chỉ mục"})
    assert chat.status_code == 409
    assert "lập chỉ mục" in chat.json()["detail"].lower()
    assert client.get("/api/documents", headers=HOST).status_code == 200
    assert client.get("/api/conversations", headers=HOST).status_code == 200
    store.close()


def test_changed_estimate_is_rejected(tmp_path, monkeypatch):
    app_dir = _prepare(monkeypatch, tmp_path)
    client, store, _library = _client(app_dir)
    _docx(tmp_path / "new.docx", NEW_DECISION)
    uploaded = client.post(
        "/api/uploads",
        headers=HOST,
        files={"file": ("new.docx", (tmp_path / "new.docx").read_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    ).json()
    response = client.post(f"/api/uploads/{uploaded['id']}/index", headers=HOST, json={"estimate_usd": 123})
    assert response.status_code == 409
    store.close()


def test_upload_security_and_library_reload(tmp_path, monkeypatch):
    app_dir = _prepare(monkeypatch, tmp_path)
    client, store, library = _client(app_dir)
    foreign = client.post(
        "/api/uploads",
        headers={"Host": "127.0.0.1:8766", "Origin": "http://evil.example"},
        files={"file": ("a.pdf", b"%PDF-1.4", "application/pdf")},
    )
    assert foreign.status_code == 403
    bad_host = client.get("/api/uploads", headers={"Host": "evil.example"})
    assert bad_host.status_code == 403

    def leak(_path):
        raise RuntimeError("failed at https://secret.openai.azure.com api-key=sk-secret")

    monkeypatch.setattr("vihippo.chat.uploads.convert_file", leak)
    _docx(tmp_path / "new.docx", NEW_DECISION)
    leaked = client.post(
        "/api/uploads",
        headers=HOST,
        files={"file": ("new.docx", (tmp_path / "new.docx").read_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    text = leaked.text.lower()
    assert "sk-secret" not in text
    assert "openai.azure" not in text
    assert "api-key" not in text

    (app_dir / "corpus" / "gen-0009").mkdir(parents=True)
    (app_dir / "corpus" / "gen-0009" / "only.txt").write_text(NEW_DECISION, encoding="utf-8")
    (app_dir / "index" / "gen-0009").mkdir(parents=True)
    (app_dir / "current.json").write_text(
        json.dumps({"generation": "gen-0009", "corpus": "corpus/gen-0009", "index": "index/gen-0009"}),
        encoding="utf-8",
    )
    assert library.corpus_path.name == "gen-0001"
    library.reload()
    assert library.corpus_path.name == "gen-0009"
    assert any("200/QĐ-ĐHABC" in (doc["so"] or "") for doc in library.list_documents())
    store.close()
