import json
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("fastapi")

from vihippo.chat import context
from vihippo.chat.context import build_sources
from vihippo.chat.library import Library
from vihippo.chat.schools import member_of
from vihippo.chat.service import ANSWER_NOTE, RealService
from vihippo.eval.qa import answer_prompt, validate_answer


def _doc(so, day, kind, title, body, school="ĐẠI HỌC NHA TRANG", unit=""):
    head = f"{school}\n{unit}\n" if unit else f"{school}\n"
    return f"{head}Số: {so}\nKhánh Hòa, ngày {day}\n\n{kind}\n{title}\n\n{body}\n"


CLAUSES = ["Bảo vệ luận văn đạt yêu cầu theo quy chế.", "Nộp luận văn về Thư viện của Trường đúng hạn.",
           "Đóng đủ học phí toàn khóa theo quy định.", "Không bị truy cứu trách nhiệm hình sự."]


def _article(number, title, clauses):
    return f"Điều {number}. {title}\n" + "\n".join(f"{n}. {text}" for n, text in enumerate(clauses, 1))


def _library(tmp_path, **files):
    root = tmp_path / "corpus"
    root.mkdir()
    for name, text in files.items():
        (root / f"{name}.txt").write_text(text, encoding="utf-8")
    return Library(root, "2026-12-24")


def _pids(library, so, dieu):
    return [p.pid for p in library.corpus().passages.values() if p.doc_id.startswith(so) and p.dieu == dieu]


def test_one_hit_brings_whole_article_and_frees_slots(tmp_path):
    body = "\n".join(_article(n, f"Điều kiện {n}", [f"Ý {n} {c}" for c in CLAUSES]) for n in range(1, 8))
    library = _library(tmp_path, a=_doc("1/QĐ-A", "1 tháng 2 năm 2024", "QUYẾT ĐỊNH", "Về tốt nghiệp", body))
    ranking = [(pid, 1.0) for n in range(1, 8) for pid in reversed(_pids(library, "1/", n))]
    passages, sources = build_sources(library, ranking, {})
    assert [s["locator"] for s in sources] == [f"Điều {n}" for n in range(1, 6)]
    assert [s["n"] for s in sources] == [1, 2, 3, 4, 5]
    for n, (passage, source) in enumerate(zip(passages, sources), 1):
        positions = [passage["content"].index(f"Khoản {k}: Ý {n} {text}") for k, text in enumerate(CLAUSES, 1)]
        assert positions == sorted(positions)
        assert "Khoản" not in passage["citation"]
        assert source["pid"] == passage["pid"] == _pids(library, "1/", n)[-1]  # mở đúng khoản tìm trúng
        assert source["text"] in passage["content"]


def test_newer_copy_replaces_older_copy_at_same_rank(tmp_path):
    title = "Đào tạo thạc sĩ của Trường"
    library = _library(
        tmp_path,
        cu=_doc("1/QĐ-A", "1 tháng 2 năm 2022", "QUY CHẾ", title, _article(5, "Tốt nghiệp", CLAUSES)),
        moi=_doc("2/QĐ-A", "1 tháng 2 năm 2025", "QUY CHẾ", title, _article(5, "Tốt nghiệp", [*CLAUSES, "Đạt chuẩn ngoại ngữ."])),
        khac=_doc("3/QĐ-A", "1 tháng 2 năm 2023", "QUY CHẾ", title, _article(5, "Học bổng", ["Xét theo điểm trung bình học kỳ.", "Công bố trên website mỗi năm."])),
    )
    docs = {d.ngay_ban_hanh[:4]: d.doc_id for d in library.corpus().docs.values()}
    first = {year: next(p.pid for p in library.corpus().passages.values() if p.doc_id == doc) for year, doc in docs.items()}
    for order in (["2022", "2023", "2025"], ["2025", "2023", "2022"]):
        _passages, sources = build_sources(library, [first[year] for year in order], {})
        assert [s["doc_id"] for s in sources] == [docs["2025"], docs["2023"]]
    # Hai bản khác trạng thái (hỏi về thời điểm cũ) thì giữ cả hai.
    _passages, sources = build_sources(library, [first["2022"], first["2025"]], {first["2025"]: "not_yet"})
    assert len(sources) == 2


def test_status_of_other_clause_is_told(tmp_path):
    library = _library(tmp_path, a=_doc("1/QĐ-A", "1 tháng 2 năm 2024", "QUYẾT ĐỊNH", "Về tốt nghiệp", _article(1, "Điều kiện", CLAUSES)))
    pids = _pids(library, "1/", 1)
    passages, sources = build_sources(library, pids[:1], {pids[2]: "amended"})
    assert sources[0]["status"] == "amended"
    assert "Khoản 3 (đã sửa đổi): Đóng đủ" in passages[0]["content"]
    assert "Khoản 1: Bảo vệ" in passages[0]["content"]


def test_long_article_keeps_hit_and_says_what_is_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(context, "MAX_ARTICLE_CHARS", 100)
    library = _library(tmp_path, a=_doc("1/QĐ-A", "1 tháng 2 năm 2024", "QUYẾT ĐỊNH", "Về tốt nghiệp", _article(1, "Điều kiện", CLAUSES)))
    passages, _sources = build_sources(library, _pids(library, "1/", 1)[2:3], {})
    content = passages[0]["content"]
    assert "Khoản 3: Đóng đủ" in content
    assert "còn 2 khoản khác" in content and content.count("\nKhoản ") == 2


def test_member_school_is_named_for_ai_and_ui(tmp_path):
    body = _article(25, "Trách nhiệm", ["Đóng học phí theo từng học kỳ.", "Báo cáo tiến độ học tập."])
    library = _library(
        tmp_path,
        nl=_doc("1/QĐ-NL", "1 tháng 2 năm 2024", "QUYẾT ĐỊNH", "Về đào tạo tại Trường Đại học Nông Lâm", body, "ĐẠI HỌC HUẾ", "TRƯỜNG ĐẠI HỌC NÔNG LÂM"),
        hue=_doc("2/QĐ-ĐHH", "1 tháng 2 năm 2024", "QUYẾT ĐỊNH", "Về đào tạo", body, "ĐẠI HỌC HUẾ"),
    )
    passages, sources = build_sources(library, _pids(library, "1/", 25)[:1] + _pids(library, "2/", 25)[:1], {}, "Đại học Huế")
    assert [s["unit"] for s in sources] == ["Trường Đại học Nông Lâm", None]
    assert passages[0]["content"].startswith("Áp dụng cho: Trường Đại học Nông Lâm, Đại học Huế\n")
    assert passages[1]["content"].startswith("Áp dụng cho: Đại học Huế\n")
    doc_id = sources[0]["doc_id"]
    assert library.get_document(doc_id)["unit"] == "Trường Đại học Nông Lâm"


def test_member_of_ignores_standalone_schools():
    assert member_of("BỘ GIÁO DỤC VÀ ĐÀO TẠO\nTRƯỜNG ĐẠI HỌC VĂN HIẾN\nQUYẾT ĐỊNH") is None
    assert member_of("ĐẠI HỌC HUẾ\nQUYẾT ĐỊNH\nVề Trường Đại học Kinh tế") is None
    assert member_of("ĐẠI HỌC HUẾ\nTRƯỜNG ĐẠI HỌC Y - DƯỢC\nQUYẾT ĐỊNH") == "Trường Đại học Y - Dược"


def test_real_corpus_nha_trang_article_is_complete():
    library = Library(Path("data/corpus_flat"), "2026-12-24")
    hits = [p.pid for p in library.corpus().passages.values()
            if p.dieu == 56 and "thạc sĩ của trường đại học nha trang" in p.doc_id.lower()]
    assert len(hits) == 11
    passages, sources = build_sources(library, hits, {}, "Đại học Nha Trang")
    assert len(sources) == 1
    for text in ("Đóng đủ học phí", "tối thiểu 01 tháng", "chuẩn ngoại ngữ đầu ra"):
        assert text in passages[0]["content"]


def test_default_generate_adds_note_and_every_source_is_citable(tmp_path, monkeypatch):
    openai = pytest.importorskip("openai")
    from vihippo import config

    library = Library(Path("data/corpus_flat"), "2026-12-24")
    sent = []

    class Client:
        def __init__(self, **_kwargs):
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

        def create(self, *, messages, **_kwargs):
            sent.append(messages)
            answer = {"answer": "Đủ", "citations": [1, 5], "refused": False, "explanation": ""}
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(answer)))])

        def close(self):
            pass

    monkeypatch.setattr(openai, "AzureOpenAI", Client)
    monkeypatch.setattr(config, "load_env", lambda: None)
    monkeypatch.setenv("VIHIPPO_APP_DIR", str(tmp_path))
    for name in ("AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_API_VERSION", "AZURE_OPENAI_API_KEY", "AZURE_OPENAI_DEPLOYMENT"):
        monkeypatch.setenv(name, "x")
    ranking = [(pid, 1.0) for pid in library.corpus().passages]
    service = RealService(library, engine_factory=object, retrieve=lambda _engine, _question: SimpleNamespace(ranking=ranking, statuses={}))
    result = service.answer("Điều kiện?", [], lambda _stage: None)
    assert [s["n"] for s in result["sources"] if s["cited"]] == [1, 5]
    assert sent[0][1]["content"].endswith("Câu hỏi: Điều kiện?" + ANSWER_NOTE)
    assert sent[0][0] == answer_prompt("", [])[0]  # prompt hệ thống của đề án giữ nguyên
    validate_answer({"answer": "", "citations": [5], "refused": False, "explanation": ""}, 5)
