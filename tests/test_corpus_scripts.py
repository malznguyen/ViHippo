"""Test offline cho scripts/corpus: kiểm tra lớp văn bản, DOCX -> txt, flatten."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "corpus"))

import check_text_layer as ctl
import convert
import flatten

FONT = Path("C:/Windows/Fonts/arial.ttf")
BODY = ("Điều 1. Phạm vi điều chỉnh và đối tượng áp dụng. Quy chế này quy định về tổ chức đào tạo trình độ thạc sĩ "
        "tại Trường, bao gồm chương trình đào tạo, đề án tốt nghiệp và quyền hạn của học viên cao học. ") * 4
GOOD_PAGE = ("TRƯỜNG ĐẠI HỌC ABC\nSố: 100/QĐ-ĐHABC\nHà Nội, ngày 15 tháng 8 năm 2023\nQUYẾT ĐỊNH\nVề việc ban hành quy chế\n"
             + BODY)


def test_crawler_fails_closed_when_robots_is_forbidden(tmp_path, monkeypatch):
    import http_cache
    import httpx

    requested = []
    def handler(request):
        requested.append(str(request.url))
        return httpx.Response(403, request=request)

    monkeypatch.setattr(http_cache, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(http_cache, "_robots", {})
    monkeypatch.setattr(http_cache, "_wait", lambda host: None)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client, pytest.raises(http_cache.Blocked):
        http_cache.fetch(client, "https://school.edu.vn/document.pdf")
    assert requested == ["https://school.edu.vn/robots.txt"]


def test_crawler_checks_redirect_scope_before_requesting_target(tmp_path, monkeypatch):
    import http_cache
    import httpx

    requested = []
    def handler(request):
        requested.append(str(request.url))
        if request.url.path == "/robots.txt":
            return httpx.Response(404, request=request)
        return httpx.Response(302, headers={"location": "https://external.example/file.pdf"}, request=request)

    monkeypatch.setattr(http_cache, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(http_cache, "_robots", {})
    monkeypatch.setattr(http_cache, "_wait", lambda host: None)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client, pytest.raises(http_cache.Blocked):
        http_cache.fetch(client, "https://school.edu.vn/document.pdf")
    assert all("external.example" not in url for url in requested)


def test_crawler_obeys_same_school_robots_redirect(tmp_path, monkeypatch):
    import http_cache
    import httpx

    requested = []

    def handler(request):
        requested.append(request.url.path)
        if request.url.path == "/robots.txt":
            return httpx.Response(301, headers={"location": "/vi/robots.txt"}, request=request)
        if request.url.path == "/vi/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /private", request=request)
        return httpx.Response(200, content=b"ok", request=request)

    monkeypatch.setattr(http_cache, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(http_cache, "_robots", {})
    monkeypatch.setattr(http_cache, "_wait", lambda host: None)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client, pytest.raises(http_cache.Blocked):
        http_cache.fetch(client, "https://school.edu.vn/private/document.pdf")
    assert requested == ["/robots.txt", "/vi/robots.txt"]


def _make_pdf(path: Path, texts: list[str | None]) -> None:
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas

    pdfmetrics.registerFont(TTFont("Arial", str(FONT)))
    c = canvas.Canvas(str(path))
    for t in texts:
        if t is None:
            c.rect(100, 100, 200, 200, fill=1)  # trang không có chữ (giả lập ảnh quét)
        else:
            c.setFont("Arial", 9)
            y = 800
            for line in t.splitlines():
                for i in range(0, len(line), 95):
                    c.drawString(40, y, line[i:i + 95])
                    y -= 12
        c.showPage()
    c.save()


needs_font = pytest.mark.skipif(not FONT.exists(), reason="cần arial.ttf để tạo PDF tiếng Việt")


@needs_font
def test_pdf_with_text_layer_is_accepted(tmp_path):
    f = tmp_path / "ok.pdf"
    _make_pdf(f, [GOOD_PAGE, BODY])
    res = ctl.check_file(f)
    assert res.ok, res.reasons
    assert res.chars_per_page >= 300


@needs_font
def test_pdf_without_text_is_rejected(tmp_path):
    f = tmp_path / "scan.pdf"
    _make_pdf(f, [None, None, None])
    res = ctl.check_file(f)
    assert not res.ok
    assert any("ảnh quét" in r for r in res.reasons)


@needs_font
def test_pdf_mostly_empty_pages_is_rejected(tmp_path):
    f = tmp_path / "half.pdf"
    _make_pdf(f, [GOOD_PAGE, None, None, None, None])
    res = ctl.check_file(f)
    assert not res.ok


def test_single_page_below_300_characters_is_rejected():
    page = "TRƯỜNG ĐẠI HỌC ABC\nSố: 1/QĐ-A\nHà Nội, ngày 1 tháng 1 năm 2023\nQUYẾT ĐỊNH\n" + "Quy định đào tạo. " * 8
    result = ctl.check_text([page])
    assert not result.ok
    assert any("ký tự/trang" in reason for reason in result.reasons)


def test_tcvn3_garbled_text_is_rejected():
    garbled = ("Tr¬êng §¹i häc C«ng nghiÖp Hµ Néi ®µo t¹o ngµnh c¬ khÝ vµ ®iÖn tö ¸p dông cho sinh viªn " * 12)
    res = ctl.check_text(["Sè: 12/Q§-§HCN\n" + garbled] * 3)
    assert not res.ok
    assert any("TCVN3" in r for r in res.reasons)


def test_vni_garbled_text_is_rejected():
    garbled = ("Tröôøng Ñaïi hoïc Coâng nghieäp Haø Noäi ñaøo taïo ngaønh cô khí vaø ñieän töû aùp duïng " * 12)
    res = ctl.check_text([garbled] * 3)
    assert not res.ok


def test_draft_without_number_or_date_is_rejected():
    page = GOOD_PAGE.replace("Số: 100/QĐ-ĐHABC", "Số: /QĐ-ĐHABC").replace("ngày 15 tháng 8 năm 2023", "ngày tháng năm 2023")
    res = ctl.check_text([page])
    assert not res.ok
    assert any("Số" in r for r in res.reasons)


def test_quy_che_attached_without_so_is_accepted():
    page = ("TRƯỜNG ĐẠI HỌC ABC\nQUY CHẾ\nĐào tạo trình độ thạc sĩ\n"
            "(Ban hành kèm theo Quyết định số 100/QĐ-ĐHABC ngày 15/8/2023 của Hiệu trưởng)\n" + BODY)
    assert ctl.check_text([page]).ok


def test_attached_metadata_handles_pdf_spacing_without_changing_evidence():
    import build_corpus
    import refgraph_extract

    for text, number, day in [
        ("(Ban hành kèm theo Quyết định số 1052/ QĐ-ĐHSPHN2 ngày 27/7/2021)",
         "1052/QĐ-ĐHSPHN2", "2021-07-27"),
        ("(Ban hành kèm theo Quyết định số 1542/QĐ-ĐHSPHN2 ngày 26 tháng 7năm 2023)",
         "1542/QĐ-ĐHSPHN2", "2023-07-26"),
        ("(Ban hành kèm theo quyết định số 562/QĐ-ĐHSPHN2, ngày 20/11/2009)",
         "562/QĐ-ĐHSPHN2", "2009-11-20"),
    ]:
        meta = build_corpus.meta_from_text("TRƯỜNG\nQUY ĐỊNH\nĐào tạo\n" + text)
        assert meta["kem_theo_so"] == number and meta["ngay_ban_hanh"] == day
        assert refgraph_extract.RE_KEM.search(text).group(0) == text


def test_effective_date_in_words_and_repeal_of_unavailable_attached_rule():
    import build_corpus
    import refgraph_extract

    decision = "TRƯỜNG\nQUYẾT ĐỊNH\nBan hành\nĐiều 2. Quyết định này có hiệu lực thi hành kể từ ngày 01 tháng 11 năm 2026."
    assert build_corpus.meta_from_text(decision)["hieu_luc_tu"] == "2026-11-01"
    man = {"source": _rec("source", None, "1989/QĐ-ĐHH", "Quy chế", ngay="2026-10-30"),
           "target_decision": _rec("target_decision", "1117/QĐ-ĐHH", ngay="2026-07-14")}
    body = ("Điều 1. Nội dung.\nĐiều 60. Bãi bỏ Điều 6, điểm d khoản 1 Điều 29 của Quy định về thi đua "
            "ban hành kèm theo Quyết định số 1117/QĐ-ĐHH.")
    edges, _ = refgraph_extract.extract(man, {"source": body, "target_decision": "Nội dung."})
    repeal = next(edge for edge in edges if edge["kind"] == "bai_bo")
    assert repeal["dst"] == "1117/QĐ-ĐHH" and repeal["dst_doc_key"] is None
    assert repeal["dst_external"] and repeal["dst_attached"]
    assert repeal["evidence"] in body


def test_attached_rule_does_not_amend_itself_when_citing_a_law(tmp_path):
    import json

    import refgraph_extract as rx

    row = _rec("rule", None, "1052/QĐ-ĐHSPHN2", "Quy định", ngay="2021-07-27")
    text = ("TRƯỜNG\n\nQUY ĐỊNH\nĐÀO TẠO\n"
            "(Ban hành kèm theo Quyết định số 1052/QĐ-ĐHSPHN2 ngày 27/7/2021)\n"
            "Điều 1. Áp dụng Luật sửa đổi, bổ sung một số điều của Luật Giáo dục đại học.")
    edges, _ = rx.extract({"rule": row}, {"rule": text})
    assert not any(edge["kind"] in ("sua_doi", "bo_sung") for edge in edges)
    path = tmp_path / "rule.txt"
    path.write_text(text, encoding="utf-8")
    row["txt_path"] = str(path)
    manifest, graph = tmp_path / "manifest.jsonl", tmp_path / "graph.jsonl"
    manifest.write_text(json.dumps(row) + "\n", encoding="utf-8")
    old = {"src_doc_key": "rule", "dst_doc_key": None, "kind": "sua_doi", "dst": "1052/QĐ-ĐHSPHN2",
           "evidence": "sửa đổi, bổ sung một số điều của Luật Giáo dục đại học"}
    graph.write_text(json.dumps(old) + "\n", encoding="utf-8")
    assert rx.main(["--manifest", str(manifest), "--graph", str(graph), "--external", str(tmp_path / "external"),
                    "--keep-hand"]) == 0
    assert not any(json.loads(line)["kind"] == "sua_doi" for line in graph.read_text(encoding="utf-8").splitlines())


def test_old_doc_is_rejected(tmp_path):
    f = tmp_path / "a.doc"
    f.write_bytes(b"x")
    assert ctl.check_file(f).reasons == ["tệp .doc cũ"]


def test_build_resume_keeps_existing_catalogue_for_another_batch(tmp_path):
    import json

    import build_corpus

    out = tmp_path / "data"
    out.mkdir()
    existing = {"doc_key": "old", "sha256": "abc", "so_ky_hieu": "1/QĐ-A", "co_quan": "A",
                "group_id": "group", "txt_path": "data/corpus/group/old.txt"}
    rejected = {"doc_key": "bad", "url": "https://example.edu.vn/bad", "reason": "ảnh quét"}
    (out / "corpus_manifest.jsonl").write_text(json.dumps(existing) + "\n", encoding="utf-8")
    (out / "corpus_rejected.jsonl").write_text(json.dumps(rejected) + "\n", encoding="utf-8")
    spec = tmp_path / "spec.json"
    spec.write_text("[]", encoding="utf-8")
    assert build_corpus.main(["--spec", str(spec), "--out", str(out), "--resume"]) == 0
    assert json.loads((out / "corpus_manifest.jsonl").read_text(encoding="utf-8")) == existing
    assert json.loads((out / "corpus_rejected.jsonl").read_text(encoding="utf-8")) == rejected


def test_retry_partial_restores_missing_part_without_replacing_existing(tmp_path, monkeypatch):
    import hashlib
    import json

    import build_corpus

    out = tmp_path / "data"
    out.mkdir()
    original = b"%PDF-test"
    existing = {"doc_key": "split+1", "sha256": hashlib.sha256(original).hexdigest(), "so_ky_hieu": None,
                "co_quan": "A", "group_id": "g", "txt_path": "already-there.txt"}
    (out / "corpus_manifest.jsonl").write_text(json.dumps(existing) + "\n", encoding="utf-8")
    spec = [{"doc_key": "split", "group_id": "pool", "seq": 90, "slug": "quyet-dinh", "co_quan": "A",
             "file_url": "https://abc.edu.vn/a.pdf"}]
    path = tmp_path / "spec.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    monkeypatch.setattr(build_corpus.http_cache, "fetch", lambda client, url: (original, "application/pdf"))
    monkeypatch.setattr(build_corpus.ctl, "check_file", lambda path: build_corpus.ctl.CheckResult(ok=True))
    primary = ("TRƯỜNG ĐẠI HỌC ABC\nSố: 2/QĐ-A\nHà Nội, ngày 1 tháng 1 năm 2025\n"
               "QUYẾT ĐỊNH\nBan hành quy định\n" + BODY)
    monkeypatch.setattr(build_corpus.convert, "convert_parts", lambda *args: [(primary, None), ("unused", None)])
    assert build_corpus.main(["--spec", str(path), "--out", str(out), "--resume", "--retry-partial"]) == 0
    rows = [json.loads(line) for line in (out / "corpus_manifest.jsonl").read_text(encoding="utf-8").splitlines()]
    assert {r["doc_key"] for r in rows} == {"split", "split+1"}
    assert next(r for r in rows if r["doc_key"] == "split+1") == existing


def test_attached_document_can_use_verified_issuer_listing_for_blank_number(tmp_path, monkeypatch):
    import json

    import build_corpus

    file_url = "https://abc.edu.vn/document.pdf"
    page_url = "https://abc.edu.vn/listing"
    evidence = "Ngày 16/2/2023, trường ban hành Quyết định số 430/QĐ-A"
    spec = [{"doc_key": "rule", "group_id": "pool", "seq": 90, "slug": "quy-che", "co_quan": "A",
             "file_url": file_url, "issuer_hosts": ["abc.edu.vn"], "skip_embedded_metadata": True,
             "so_ngay": {"so": "430/QĐ-A", "ngay": "2023-02-16", "nguon": "listing_page:" + page_url,
                         "trich": evidence}}]
    path = tmp_path / "spec.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    html = f'<a href="{file_url}">file</a><p>{evidence}</p>'.encode()
    monkeypatch.setattr(build_corpus.http_cache, "fetch",
                        lambda client, url: (html, "text/html") if url == page_url else (b"%PDF-test", "pdf"))
    monkeypatch.setattr(build_corpus.ctl, "check_file", lambda path: build_corpus.ctl.CheckResult(ok=True))
    source = ("TRƯỜNG ĐẠI HỌC ABC\nQUY CHẾ\nĐào tạo\n"
              "(Ban hành kèm theo Quyết định số: /QĐ-A ngày tháng 2 năm 2023)\n" + BODY)
    monkeypatch.setattr(build_corpus.convert, "convert_parts", lambda *args: [(source, None)])
    out = tmp_path / "data"
    assert build_corpus.main(["--spec", str(path), "--out", str(out)]) == 0
    row = json.loads((out / "corpus_manifest.jsonl").read_text(encoding="utf-8"))
    assert row["kem_theo_so"] == "430/QĐ-A" and row["ngay_ban_hanh"] == "2023-02-16"
    assert row["so_ngay_trich"] == evidence and Path(row["txt_path"]).read_text(encoding="utf-8") == source


def test_different_files_do_not_duplicate_same_attached_regulation(tmp_path, monkeypatch):
    import json

    import build_corpus

    out = tmp_path / "data"
    out.mkdir()
    existing = {"doc_key": "existing", "sha256": "different", "so_ky_hieu": None, "co_quan": "A",
                "kem_theo_so": "1538/QĐ-ĐHH", "ngay_ban_hanh": "2021-10-11", "loai": "Quy định",
                "trich_yeu": "Tuyển sinh và đào tạo trình độ thạc sĩ", "group_id": "g", "txt_path": "old.txt"}
    (out / "corpus_manifest.jsonl").write_text(json.dumps(existing) + "\n", encoding="utf-8")
    spec = [{"doc_key": "duplicate", "group_id": "pool", "seq": 90, "slug": "quy-dinh", "co_quan": "A",
             "file_url": "https://abc.edu.vn/document.pdf"}]
    path = tmp_path / "spec.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    monkeypatch.setattr(build_corpus.http_cache, "fetch", lambda client, url: (b"%PDF-other", "pdf"))
    monkeypatch.setattr(build_corpus.ctl, "check_file", lambda path: build_corpus.ctl.CheckResult(ok=True))
    source = ("ĐẠI HỌC HUẾ\nQUY ĐỊNH\nTuyển sinh và đào tạo trình độ thạc sĩ\n"
              "(Ban hành kèm theo Quyết định số 1538/QĐ-ĐHH ngày 11/10/2021)\n" + BODY)
    monkeypatch.setattr(build_corpus.convert, "convert_parts", lambda *args: [(source, None)])
    assert build_corpus.main(["--spec", str(path), "--out", str(out), "--resume"]) == 0
    assert len((out / "corpus_manifest.jsonl").read_text(encoding="utf-8").splitlines()) == 1
    assert "trùng văn bản kèm theo" in (out / "corpus_rejected.jsonl").read_text(encoding="utf-8")
    consolidated = "Văn bản hợp nhất\n" + source
    monkeypatch.setattr(build_corpus.convert, "convert_parts", lambda *args: [(consolidated, None)])
    assert build_corpus.main(["--spec", str(path), "--out", str(out), "--resume"]) == 0
    assert len((out / "corpus_manifest.jsonl").read_text(encoding="utf-8").splitlines()) == 2


def test_same_number_in_different_years_is_not_a_duplicate(tmp_path, monkeypatch):
    import json

    import build_corpus

    out = tmp_path / "data"
    out.mkdir()
    existing = {"doc_key": "old", "sha256": "old", "so_ky_hieu": "286/QĐ-A", "co_quan": "A",
                "ngay_ban_hanh": "2015-01-01", "group_id": "g", "txt_path": "old.txt"}
    (out / "corpus_manifest.jsonl").write_text(json.dumps(existing) + "\n", encoding="utf-8")
    spec = [{"doc_key": "new", "group_id": "pool", "seq": 90, "slug": "quyet-dinh", "co_quan": "A",
             "file_url": "https://abc.edu.vn/document.pdf"}]
    path = tmp_path / "spec.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    monkeypatch.setattr(build_corpus.http_cache, "fetch", lambda client, url: (b"%PDF-new", "pdf"))
    monkeypatch.setattr(build_corpus.ctl, "check_file", lambda path: build_corpus.ctl.CheckResult(ok=True))
    source = "TRƯỜNG\nSố: 286/QĐ-A\nHà Nội, ngày 1 tháng 1 năm 2022\nQUYẾT ĐỊNH\nBan hành\n" + BODY
    monkeypatch.setattr(build_corpus.convert, "convert_parts", lambda *args: [(source, None)])
    assert build_corpus.main(["--spec", str(path), "--out", str(out), "--resume"]) == 0
    assert len((out / "corpus_manifest.jsonl").read_text(encoding="utf-8").splitlines()) == 2


def test_html_lines_excludes_navigation_and_keeps_table_rows():
    import build_corpus

    html = ("<nav>Không thuộc văn bản</nav><article><h2>THÔNG BÁO</h2><p>Nội dung chính</p>"
            "<table><tr><td>Mục</td><td>Nội dung</td></tr></table></article>")
    assert build_corpus.html_lines(html.encode(), "article") == ["THÔNG BÁO", "Nội dung chính", "Mục | Nội dung"]
    with pytest.raises(ValueError):
        build_corpus.html_lines(html.encode(), "#missing")
    with pytest.raises(ValueError):
        build_corpus.html_lines(b"<article>Uncaptured text<p>Paragraph</p></article>", "article")


def test_build_html_accepts_complete_text_without_a_corpus_reference(tmp_path, monkeypatch):
    import json

    import build_corpus

    out = tmp_path / "data"
    out.mkdir()
    old = {"doc_key": "old", "sha256": "abc", "so_ky_hieu": "1/QĐ-A", "kem_theo_so": None,
           "co_quan": "A", "group_id": "g", "txt_path": "data/corpus/g/old.txt"}
    (out / "corpus_manifest.jsonl").write_text(json.dumps(old) + "\n", encoding="utf-8")
    spec = [{"doc_key": "html-1", "group_id": "pool", "seq": 90, "slug": "thong-bao",
             "co_quan": "A", "file_url": "https://abc.edu.vn/full", "source_page": "https://abc.edu.vn/full",
             "format": "html", "content_selector": "article"}]
    path = tmp_path / "spec.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    html = ("<article><p>TRƯỜNG ĐẠI HỌC ABC</p><p>Số: 2/TB-A</p><p>Hà Nội, ngày 1 tháng 1 năm 2025</p>"
            "<p>THÔNG BÁO</p><p>Về việc tổ chức đào tạo</p><p>"
            + BODY + "</p></article>").encode()
    monkeypatch.setattr(build_corpus.http_cache, "fetch", lambda client, url: (html, "text/html"))
    assert build_corpus.main(["--spec", str(path), "--out", str(out), "--resume"]) == 0
    records = [json.loads(line) for line in (out / "corpus_manifest.jsonl").read_text(encoding="utf-8").splitlines()]
    added = next(r for r in records if r["doc_key"] == "html-1")
    assert added["format"] == "html" and Path(added["raw_path"]).read_bytes() == html


def test_legacy_doc_conversion_preserves_original_format(tmp_path, monkeypatch):
    import json
    from types import SimpleNamespace

    import build_corpus

    out = tmp_path / "data"
    spec = [{"doc_key": "legacy", "group_id": "pool", "seq": 90, "slug": "quyet-dinh",
             "co_quan": "A", "file_url": "https://abc.edu.vn/old.doc"}]
    path = tmp_path / "spec.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    original = bytes.fromhex("D0CF11E0A1B11AE1") + b"sample"
    monkeypatch.setattr(build_corpus.http_cache, "fetch", lambda client, url: (original, "application/msword"))
    monkeypatch.setattr(build_corpus.shutil, "which", lambda name: "soffice")

    def fake_convert(args, **kwargs):
        output_dir = Path(args[args.index("--outdir") + 1])
        _make_docx(output_dir / f"{Path(args[-1]).stem}.docx")
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(build_corpus.subprocess, "run", fake_convert)
    assert build_corpus.main(["--spec", str(path), "--out", str(out)]) == 0
    record = json.loads((out / "corpus_manifest.jsonl").read_text(encoding="utf-8"))
    assert record["format"] == "doc-converted" and Path(record["raw_path"]).read_bytes() == original
    assert record["hieu_luc_tu"] == "2025-04-01"


@needs_font
def test_build_can_use_pypdf_text_engine(tmp_path, monkeypatch):
    import json

    import build_corpus

    pdf = tmp_path / "source.pdf"
    _make_pdf(pdf, [GOOD_PAGE])
    spec = [{"doc_key": "pdf", "group_id": "pool", "seq": 90, "slug": "van-ban", "co_quan": "A",
             "file_url": "https://abc.edu.vn/document.pdf", "pdf_engine": "pypdf"}]
    path = tmp_path / "spec.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    monkeypatch.setattr(build_corpus.http_cache, "fetch", lambda client, url: (pdf.read_bytes(), "application/pdf"))
    out = tmp_path / "data"
    assert build_corpus.main(["--spec", str(path), "--out", str(out)]) == 0
    record = json.loads((out / "corpus_manifest.jsonl").read_text(encoding="utf-8"))
    assert record["format"] == "pdf" and record["so_ky_hieu"] == "100/QĐ-ĐHABC"


@needs_font
def test_build_excludes_a_reviewed_unreadable_part(tmp_path, monkeypatch):
    import json

    import build_corpus

    pdf = tmp_path / "source.pdf"
    _make_pdf(pdf, [GOOD_PAGE])
    spec = [{"doc_key": "pdf", "group_id": "pool", "seq": 90, "slug": "van-ban", "co_quan": "A",
             "file_url": "https://abc.edu.vn/document.pdf", "pdf_engine": "pypdf",
             "exclude_parts": {"1": "lớp chữ mất ký tự"}}]
    path = tmp_path / "spec.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    monkeypatch.setattr(build_corpus.http_cache, "fetch", lambda client, url: (pdf.read_bytes(), "application/pdf"))
    monkeypatch.setattr(build_corpus.convert, "to_corpus_texts_ex", lambda *args: [(GOOD_PAGE, None), (GOOD_PAGE, None)])
    out = tmp_path / "data"
    assert build_corpus.main(["--spec", str(path), "--out", str(out)]) == 0
    records = (out / "corpus_manifest.jsonl").read_text(encoding="utf-8").splitlines()
    rejected = json.loads((out / "corpus_rejected.jsonl").read_text(encoding="utf-8"))
    assert len(records) == 1 and rejected["doc_key"] == "pdf+1"
    assert rejected["reason"] == "lớp chữ mất ký tự"


def _make_docx(path: Path) -> None:
    import docx

    d = docx.Document()
    t = d.add_table(rows=1, cols=2)
    t.cell(0, 0).text = "TRƯỜNG ĐẠI HỌC ABC\nSố: 245/QĐ-ĐHABC"
    t.cell(0, 1).text = "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM\nĐộc lập - Tự do - Hạnh phúc\nHà Nội, ngày 20 tháng 3 năm 2025"
    d.add_paragraph("QUYẾT ĐỊNH")
    d.add_paragraph("Về việc sửa đổi, bổ sung một số điều của Quy chế đào tạo trình độ thạc sĩ")
    d.add_paragraph("HIỆU TRƯỞNG TRƯỜNG ĐẠI HỌC ABC")
    d.add_paragraph("Căn cứ Quyết định số 100/QĐ-ĐHABC ngày 15 tháng 8 năm 2023 của Hiệu trưởng;")
    d.add_paragraph("QUYẾT ĐỊNH:")
    d.add_paragraph("Điều 1. Sửa đổi, bổ sung một số điều")
    d.add_paragraph("1. Sửa đổi khoản 2 Điều 5 như sau: hồ sơ nộp không muộn hơn")
    d.add_paragraph("15 ngày làm việc.")
    d.add_paragraph("a) Điểm a của khoản.")
    d.add_paragraph("Điều 2. Quyết định này có hiệu lực từ ngày 01/4/2025.")
    tb = d.add_table(rows=2, cols=2)
    tb.cell(0, 0).text, tb.cell(0, 1).text = "Mức", "Học phí"
    tb.cell(1, 0).text, tb.cell(1, 1).text = "Thạc sĩ", "1.000.000"
    d.add_paragraph("Nơi nhận:")
    d.add_paragraph("- Như Điều 2;")
    d.save(str(path))


def test_docx_to_corpus_text(tmp_path):
    f = tmp_path / "qd.docx"
    _make_docx(f)
    lines = convert.convert_file(f).splitlines()
    assert "Số: 245/QĐ-ĐHABC" in lines
    assert "Hà Nội, ngày 20 tháng 3 năm 2025" in lines
    assert not any("CỘNG HÒA" in l or "Độc lập" in l for l in lines)
    assert "QUYẾT ĐỊNH" in lines
    assert lines[lines.index("QUYẾT ĐỊNH") + 1].startswith("Về việc sửa đổi")
    assert any(l.startswith("Căn cứ Quyết định số 100/QĐ-ĐHABC") for l in lines)
    assert "1. Sửa đổi khoản 2 Điều 5 như sau: hồ sơ nộp không muộn hơn 15 ngày làm việc. a) Điểm a của khoản." in lines
    assert "Mức | Học phí" in lines and "Thạc sĩ | 1.000.000" in lines
    assert not any("Nơi nhận" in l or "Như Điều" in l for l in lines)
    assert ctl.check_file(f).ok


def test_docx_output_is_loadable_by_parser(tmp_path):
    from vihippo.corpus import load_corpus

    d = tmp_path / "flat"
    f = tmp_path / "qd.docx"
    _make_docx(f)
    d.mkdir()
    (d / "a.txt").write_text(convert.convert_file(f), encoding="utf-8")
    corpus = load_corpus(d)
    doc = corpus.docs["245/QĐ-ĐHABC"]
    assert doc.ngay_ban_hanh == "2025-03-20" and doc.hieu_luc == "2025-04-01"
    assert len(doc.passages) == 2 or len(doc.passages) >= 2


def test_flatten_prefixes_group_id(tmp_path):
    (tmp_path / "src" / "g1").mkdir(parents=True)
    (tmp_path / "src" / "g1" / "01_a.txt").write_text("x", encoding="utf-8")
    n = flatten.flatten(tmp_path / "src", tmp_path / "flat")
    assert n == 1 and (tmp_path / "flat" / "g1__01_a.txt").exists()


def test_flatten_limits_to_manifest_paths(tmp_path):
    src = tmp_path / "src" / "g1"
    src.mkdir(parents=True)
    selected = src / "one.txt"
    selected.write_text("one", encoding="utf-8")
    (src / "two.txt").write_text("two", encoding="utf-8")
    assert flatten.flatten(src.parent, tmp_path / "flat", paths={selected.resolve()}) == 1
    assert (tmp_path / "flat" / "g1__one.txt").exists()
    assert not (tmp_path / "flat" / "g1__two.txt").exists()


def test_pdf_meta_reads_freetext_annotation(tmp_path):
    import pdf_meta
    from pypdf import PdfReader, PdfWriter
    from pypdf.annotations import FreeText

    src = tmp_path / "a.pdf"
    _make_pdf(src, [GOOD_PAGE]) if FONT.exists() else None
    if not FONT.exists():
        pytest.skip("cần arial.ttf")
    w = PdfWriter(clone_from=PdfReader(str(src)))
    w.add_annotation(0, FreeText(text="Số: 1115/QĐ-ĐHH ngày 2 tháng 8 năm 2022", rect=(50, 700, 400, 740)))
    out = tmp_path / "b.pdf"
    w.write(str(out))
    info = pdf_meta.read_embedded(out)
    assert info.so == "1115/QĐ-ĐHH" and info.ngay == "2022-08-02" and info.nguon == "annotation"


def test_pdf_meta_nothing_embedded(tmp_path):
    import pdf_meta

    if not FONT.exists():
        pytest.skip("cần arial.ttf")
    f = tmp_path / "c.pdf"
    _make_pdf(f, [GOOD_PAGE])
    assert not pdf_meta.read_embedded(f).found


def test_pdf_annotation_stream_text_ignores_large_unclosed_arrays():
    import pdf_meta

    class Stream:
        def get_data(self):
            return b"[" * 1_000_000 + b" (First) Tj [(Second) -10 (Third)] TJ"

    assert pdf_meta._stream_text(Stream()) == "First SecondThird"


def test_blank_number_and_date_filled_from_verified_supplement():
    raw = ["ĐẠI HỌC HUẾ", "Số: /QĐ-ĐHH Thừa Thiên Huế, ngày tháng 8 năm 2022", "QUYẾT ĐỊNH",
           "Về việc sửa đổi một số điều của Quy chế", "Điều 1. Sửa đổi", "1. Sửa đổi khoản 2 Điều 5 như sau:"]
    (text, _), = convert.to_corpus_texts_ex(raw, "1115/QĐ-ĐHH", "2022-08-02")
    lines = text.splitlines()
    assert "Số: 1115/QĐ-ĐHH" in lines and "Thừa Thiên Huế, ngày 2 tháng 8 năm 2022" in lines
    (blank, _), = convert.to_corpus_texts_ex(raw)
    assert not any(l.startswith("Số:") for l in blank.splitlines())  # không đoán khi không có nguồn


def test_supplement_requires_evidence_in_source():
    import supplement

    page = "Số hiệu văn bản 70/QĐ-ĐHH Thời điểm tạo 2023-02-01 Ngày ban hành 2023-01-27 Trích yếu ..."
    ok = {"so": "70/QĐ-ĐHH", "ngay": "2023-01-27", "nguon": "listing_page:https://hueuni.edu.vn/x",
          "trich": "Số hiệu văn bản 70/QĐ-ĐHH Thời điểm tạo 2023-02-01 Ngày ban hành 2023-01-27"}
    sup = supplement.verify(ok, fetch_text=lambda u: page, doc_text=lambda k: None, issuer_hosts=["hueuni.edu.vn"])
    assert (sup.so, sup.ngay) == ("70/QĐ-ĐHH", "2023-01-27")
    for bad in ({**ok, "ngay": "2023-01-28"}, {**ok, "trich": "Số hiệu văn bản 71/QĐ-ĐHH"},
                {**ok, "nguon": "listing_page:https://thuvienphapluat.vn/x"}, {**ok, "nguon": "đoán"}):
        with pytest.raises(ValueError):
            supplement.verify(bad, fetch_text=lambda u: page, doc_text=lambda k: None, issuer_hosts=["hueuni.edu.vn"])


def test_supplement_accepts_partially_padded_official_date():
    import supplement

    evidence = "3888/QĐ-ĐHQGHN 3/01/2022 Văn bản của trường"
    block = {"so": "3888/QĐ-ĐHQGHN", "ngay": "2022-01-03",
             "nguon": "listing_page:https://vnu.edu.vn/list", "trich": evidence}
    result = supplement.verify(block, fetch_text=lambda url: evidence, doc_text=lambda key: None,
                               issuer_hosts=["vnu.edu.vn"])
    assert result.ngay == "2022-01-03"


def test_supplement_cited_by_document_in_corpus():
    import supplement

    cited = "Căn cứ Quyết định số 70/QĐ-ĐHH ngày 27 tháng 01 năm 2023 của Giám đốc Đại học Huế về việc sửa đổi"
    blk = {"so": "70/QĐ-ĐHH", "ngay": "2023-01-27", "nguon": "cited_by:DOC-A",
           "trich": "Quyết định số 70/QĐ-ĐHH ngày 27 tháng 01 năm 2023 của Giám đốc Đại học Huế"}
    sup = supplement.verify(blk, fetch_text=lambda u: "", doc_text=lambda k: cited if k == "DOC-A" else None)
    assert sup.nguon == "cited_by:DOC-A"
    with pytest.raises(ValueError):
        supplement.verify({**blk, "nguon": "cited_by:DOC-B"}, fetch_text=lambda u: "", doc_text=lambda k: None)


def test_appendix_split_and_signature_trim():
    raw = ["TRƯỜNG ĐẠI HỌC ABC", "QUY CHẾ", "Đào tạo thạc sĩ", "(Ban hành kèm theo Quyết định số 1/QĐ-A ngày 1/1/2020)",
           "Điều 1. Phạm vi", "1. Quy chế này áp dụng cho học viên.", "Điều 2. Hiệu lực", "1. Có hiệu lực từ ngày ký.",
           "GIÁM ĐỐC", "Nguyễn Quang Linh Phụ lục I", "MẪU ĐƠN", "Họ và tên: ....", "PHỤ LỤC II", "Bảng quy đổi"]
    (main, appendix), = convert.to_corpus_texts_ex(raw)
    assert "GIÁM ĐỐC" not in main and "Nguyễn" not in main and main.rstrip().endswith("Có hiệu lực từ ngày ký.")
    assert appendix.startswith("Phụ lục I") and "PHỤ LỤC II" in appendix


def test_appendix_title_with_description_precedes_later_articles():
    raw = ["TRƯỜNG ĐẠI HỌC ABC", "QUY ĐỊNH", "Công tác học viên",
           "(Ban hành kèm theo Quyết định số 1/QĐ-A ngày 1/1/2020)",
           "Điều 1. Phạm vi", "1. Quy định này được áp dụng.", "Phụ lục I LÝ LỊCH HỌC SINH SINH VIÊN",
           "Mẫu khai thông tin", "Điều 2. Nội dung biểu mẫu"]
    (main, appendix), = convert.to_corpus_texts_ex(raw)
    assert "LÝ LỊCH HỌC SINH" not in main
    assert appendix.startswith("Phụ lục I") and "Điều 2." in appendix


def test_appendix_title_may_include_issuing_decision():
    body = ["Điều 1. Phạm vi", "Nội dung văn bản.",
            "Phụ lục I (Ban hành kèm theo Quyết định số 1053/QĐ-ĐHCN ngày 19 tháng 6 năm 2023)",
            "Họ và tên nghiên cứu sinh:"]
    main, appendix = convert._split_appendix(body)
    assert "Họ và tên" not in " ".join(main)
    assert "Họ và tên" in " ".join(appendix)


def test_text_check_reports_missing_pages_and_draft():
    res = ctl.check_text([GOOD_PAGE, "", GOOD_PAGE, BODY, GOOD_PAGE, GOOD_PAGE])
    assert res.missing_pages == [2] and res.ok
    draft = ctl.check_text(["DỰ THẢO\n" + GOOD_PAGE])
    assert not draft.ok and ctl.REASON_DRAFT in draft.reasons


def _rec(key, so, kem=None, loai="Quyết định", ngay="2022-01-01", ty="x"):
    return {"doc_key": key, "so_ky_hieu": so, "kem_theo_so": kem, "loai": loai, "ngay_ban_hanh": ngay,
            "trich_yeu": ty, "co_quan": "Trường Đại học ABC", "hieu_luc_tu": ngay}


def test_cluster_components_any_relation_and_distractors():
    import cluster

    man = {"qd": _rec("qd", "1/QĐ-A"), "qc": _rec("qc", None, "1/QĐ-A", "Quy chế"),
           "tb": _rec("tb", "9/TB-A", ty="Thông báo"), "lone": _rec("lone", "7/QĐ-A"),
           "x": _rec("x", "8/QĐ-A"), "y": _rec("y", "6/QĐ-A")}
    texts = {"qd": "Điều 1. Ban hành kèm theo Quyết định này Quy chế.", "qc": "Điều 1. Phạm vi",
             "tb": "Thực hiện theo Quy chế ban hành kèm theo Quyết định số 1/QĐ-A.", "lone": "Cấp phép.",
             "x": "Căn cứ Quyết định số 6/QĐ-A ngày 1/1/2022.", "y": "Khác."}
    comps = cluster.components(man, texts)
    sizes = sorted(len(v) for v in comps.values())
    assert sizes == [1, 2, 3]  # lone | x-y | qd-qc-tb
    for r in man.values():
        r["role"] = "member"
    chosen = cluster.choose_distractors(["lone", "x"], man, 1)
    assert chosen == ["lone"] or chosen == ["x"]


def test_cluster_does_not_link_reused_number_from_a_different_year():
    import cluster

    man = {"old_citation": _rec("old_citation", "10/QĐ-A", ngay="2021-11-30"),
           "new": _rec("new", "286/QĐ-A", ngay="2022-02-08"),
           "other": _rec("other", "12/QĐ-A", ngay="2023-01-01")}
    texts = {"old_citation": ("Căn cứ Quyết định số 286/QĐ-A ngày 16 tháng 01 năm 2015. "
                              "Theo Quyết định số 286/QĐ-A."), "new": "Nội dung.",
             "other": "Căn cứ Quyết định số 286/QĐ-A ngày 08 tháng 02 năm 2022."}
    parts = list(cluster.components(man, texts).values())
    assert any(set(part) == {"new", "other"} for part in parts)
    assert any(part == ["old_citation"] for part in parts)


def test_cluster_preserves_records_of_excluded_formats(tmp_path):
    import json

    import cluster

    records = []
    for name, fmt in (("a", "pdf"), ("b", "html")):
        path = tmp_path / "corpus" / "pool" / f"{name}.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("Điều 1. Nội dung.", encoding="utf-8")
        records.append({**_rec(name, f"1/QĐ-{name.upper()}"), "group_id": "pool", "format": fmt,
                        "txt_path": str(path), "raw_path": str(tmp_path / "corpus_raw" / "pool" / name),
                        "file_url": "https://example.edu.vn/" + name, "source_page": None, "sha256": name})
    manifest = tmp_path / "corpus_manifest.jsonl"
    manifest.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")
    assert cluster.main(["--data", str(tmp_path), "--min-size", "1", "--include-formats", "pdf"]) == 0
    result = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines()]
    excluded = next(r for r in result if r["doc_key"] == "b")
    assert excluded["group_id"] == "pool" and Path(excluded["txt_path"]).exists()


def test_cluster_splits_disconnected_parts_of_an_existing_group(tmp_path):
    import json

    import cluster

    records = []
    for n in range(1, 7):
        path = tmp_path / "corpus" / "old" / f"{n}.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        cite = 1 if n in (2, 3) else 4
        path.write_text(f"Căn cứ Quyết định số {cite}/QĐ-A." if n not in (1, 4) else "Nội dung.",
                        encoding="utf-8")
        records.append({**_rec(str(n), f"{n}/QĐ-A"), "group_id": "old", "role": "member", "file_type": "pdf",
                        "txt_path": str(path), "raw_path": str(tmp_path / "corpus_raw" / "old" / str(n)),
                        "file_url": f"https://example.edu.vn/{n}", "source_page": None, "sha256": str(n)})
    manifest = tmp_path / "corpus_manifest.jsonl"
    manifest.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")
    assert cluster.main(["--data", str(tmp_path)]) == 0
    result = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines()]
    assert len({r["group_id"] for r in result}) == 2
    assert all(r["role"] == "member" for r in result)


def test_cluster_keeps_existing_government_documents_within_limit(tmp_path):
    import json

    import cluster

    records = []
    for n in range(1, 6):
        group = "pool" if n <= 3 else "chinhphu-quy-hoach-vung-2026"
        path = tmp_path / "corpus" / group / f"{n}.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("Căn cứ Quyết định số 1/QĐ-A." if n in (2, 3) else "Nội dung.", encoding="utf-8")
        records.append({**_rec(str(n), f"{n}/QĐ-A"), "group_id": group, "file_type": "pdf", "txt_path": str(path),
                        "raw_path": str(tmp_path / "corpus_raw" / group / str(n)),
                        "file_url": f"https://example.edu.vn/{n}", "source_page": None, "sha256": str(n)})
    manifest = tmp_path / "corpus_manifest.jsonl"
    manifest.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")
    assert cluster.main(["--data", str(tmp_path)]) == 0
    result = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines()]
    protected = [r for r in result if r["group_id"] == "chinhphu-quy-hoach-vung-2026"]
    assert len(protected) == 2 and all(r["role"] == "distractor" for r in protected)


def test_report_comparison_filters_formats_and_relations(tmp_path):
    import corpus_report

    rows = []
    for key, fmt in (("a", "pdf"), ("b", "html")):
        path = tmp_path / f"{key}.txt"
        path.write_text(GOOD_PAGE, encoding="utf-8")
        rows.append({**_rec(key, f"1/QĐ-{key.upper()}"), "group_id": "g", "role": "distractor",
                     "txt_path": str(path), "format": fmt})
    graph = [{"src_doc_key": "b", "dst_doc_key": "a", "kind": "sua_doi"}]
    plain = corpus_report.comparison(rows, graph, {"pdf", "docx"}, "2026-12-02")
    full = corpus_report.comparison(rows, graph, {"pdf", "docx", "html"}, "2026-12-02")
    assert (plain["documents"], plain["affected"]) == (1, 0)
    assert (full["documents"], full["affected"]) == (2, 1)


def test_number_with_space_before_slash_is_retained():
    import check_text_layer as ctl
    import convert

    assert ctl.RE_SO.search("Số: 1002 /QĐ-ĐHVH")
    head, _ = convert._extract_header(["TRƯỜNG ĐẠI HỌC", "Số: 1002 /QĐ-ĐHVH", "QUYẾT ĐỊNH"])
    assert "Số: 1002/QĐ-ĐHVH" in head


def test_report_source_domain_keeps_school_for_root_and_subdomain():
    import corpus_report

    assert corpus_report.source_domain("https://vhu.edu.vn/file.pdf") == "vhu.edu.vn"
    assert corpus_report.source_domain("https://qldt.vhu.edu.vn/file.pdf") == "vhu.edu.vn"
    assert corpus_report.source_domain("https://datafiles.chinhphu.vn/file.pdf") == "chinhphu.vn"


def test_affected_clauses_deduplicates_and_counts_expired_text(tmp_path):
    import corpus_report

    path = tmp_path / "expired.txt"
    path.write_text("Điều 1. Nội dung\n1. Một\n2. Hai\nĐiều 2. Khác\n1. Ba\n", encoding="utf-8")
    rows = [{"doc_key": "old", "txt_path": str(path)}, {"doc_key": "other", "txt_path": str(path)}]
    relations = [
        {"kind": "thay_the", "dst_doc_key": "old", "effective_from": "2025-01-01"},
        {"kind": "sua_doi", "dst_doc_key": "old", "dst_loc": "Điều 1 khoản 2, 3"},
        {"kind": "bai_bo", "dst_doc_key": "old", "dst_loc": "điểm a khoản 2 Điều 1"},
        {"kind": "sua_doi", "dst_doc_key": "other", "dst_loc": "một số điều"},
        {"kind": "sua_doi", "dst_doc_key": "other", "dst_loc": "khoản 1 Điều 1",
         "effective_from": "2027-01-01"},
        {"kind": "sua_doi", "dst_doc_key": None, "dst_loc": "khoản 1 Điều 2"},
    ]
    assert corpus_report.affected_clauses(rows, relations, "2026-12-03") == {
        ("old", 1, 1), ("old", 1, 2), ("old", 1, 3), ("old", 2, 1)}


def test_external_affected_clauses_require_precise_location():
    import corpus_report

    rows = [{"doc_key": "src"}]
    edges = [{"kind": "sua_doi", "dst_doc_key": None, "dst_external": True,
              "dst": "123/QĐ-A", "dst_loc": "khoản 2 Điều 5"},
             {"kind": "bai_bo", "dst_doc_key": None, "dst_external": True,
              "dst": "123/QĐ-A", "dst_loc": "một số điều"}]
    assert not corpus_report.affected_clauses(rows, edges, "2026-12-03")
    assert corpus_report.affected_clauses(rows, edges, "2026-12-03", True) == {("external:123/QĐ-A", 5, 2)}


def test_refgraph_extract_has_verbatim_evidence():
    import refgraph_extract as rx

    text = ("TRƯỜNG ĐẠI HỌC ABC\nSố: 5/QĐ-A\nHà Nội, ngày 1 tháng 3 năm 2025\n\nQUYẾT ĐỊNH\n"
            "Về việc sửa đổi Quy chế ban hành kèm theo Quyết định số 1/QĐ-A\n\nHIỆU TRƯỞNG\n"
            "Căn cứ Thông tư số 23/2021/TT-BGDĐT ngày 30 tháng 8 năm 2021 của Bộ;\n"
            "Căn cứ Quyết định số 1/QĐ-A ngày 1 tháng 1 năm 2022 của Hiệu trưởng;\nQUYẾT ĐỊNH:\n"
            "Điều 1. Sửa đổi khoản 2 Điều 5 như sau: abc\n"
            "Điều 2. Quyết định này thay thế Quyết định số 3/QĐ-A ngày 2 tháng 2 năm 2020.")
    man = {"a": {**_rec("a", "5/QĐ-A"), "hieu_luc_tu": "2025-03-01"}, "b": _rec("b", "1/QĐ-A")}
    rels, ext = rx.extract(man, {"a": text, "b": "x"})
    kinds = {(r["kind"], r["dst"]) for r in rels}
    assert ("can_cu", "1/QĐ-A") in kinds and ("thay_the", "3/QĐ-A") in kinds
    assert any(r["kind"] == "sua_doi" for r in rels)
    assert all(r["evidence"] in text for r in rels)
    assert {e["so_ky_hieu"]: e["kind"] for e in ext} == {
        "23/2021/TT-BGDĐT": "legal", "1/QĐ-A": "administrative", "3/QĐ-A": "administrative"}


def test_refgraph_amends_explicit_second_decision_not_first_rule():
    import refgraph_extract as rx

    text = ("TRƯỜNG ĐẠI HỌC ABC\nSố: 5/QĐ-A\nHà Nội, ngày 1 tháng 3 năm 2025\n\nQUYẾT ĐỊNH\n"
            "Sửa đổi Quy chế ban hành kèm theo Quyết định số 1/QĐ-A\n\nHIỆU TRƯỞNG\n"
            "QUYẾT ĐỊNH:\nĐiều 1. Sửa đổi khoản 2 Điều 18 như sau: abc\n"
            "Điều 2. Sửa đổi khoản 2, Điều 1 của Quyết định số 2/QĐ-A sửa đổi Điều 15 của Quy định cũ.")
    man = {"a": _rec("a", "5/QĐ-A"), "b": _rec("b", "2/QĐ-A")}
    rels, _ = rx.extract(man, {"a": text, "b": "x"})
    changes = [r for r in rels if r["kind"] == "sua_doi"]
    assert {(r["dst"], r["dst_loc"]) for r in changes} == {
        ("1/QĐ-A", "khoản 2 Điều 18"), ("2/QĐ-A", "khoản 2, Điều 1")}
    assert all(r["evidence"] in text for r in changes)


def test_refgraph_does_not_resolve_reused_number_to_wrong_date():
    import refgraph_extract as rx

    man = {"old_citation": _rec("old_citation", "10/QĐ-A", ngay="2021-11-30"),
           "new": _rec("new", "286/QĐ-A", ngay="2022-02-08"),
           "other": _rec("other", "12/QĐ-A", ngay="2023-01-01")}
    texts = {"old_citation": ("Căn cứ Quyết định số 286/QĐ-A ngày 16 tháng 01 năm 2015;\n"
                              "Căn cứ Quyết định số 286/QĐ-A;"),
             "new": "Nội dung.", "other": "Căn cứ Quyết định số 286/QĐ-A ngày 08 tháng 02 năm 2022;"}
    relations, _ = rx.extract(man, texts)
    assert not any(r["src_doc_key"] == "old_citation" for r in relations)
    assert any(r["src_doc_key"] == "other" and r["dst_doc_key"] == "new" for r in relations)


def test_refgraph_keeps_existing_edges_and_adds_new_targets_for_same_source(tmp_path):
    import json

    import refgraph_extract as rx

    man = {"src": _rec("src", "10/QĐ-A", ngay="2023-01-01"),
           "a": _rec("a", "1/QĐ-A"), "b": _rec("b", "2/QĐ-A")}
    texts = {"src": "Căn cứ Quyết định số 1/QĐ-A;\nCăn cứ Quyết định số 2/QĐ-A;", "a": "Nội dung.",
             "b": "Nội dung."}
    for key, row in man.items():
        path = tmp_path / f"{key}.txt"
        path.write_text(texts[key], encoding="utf-8")
        row["txt_path"] = str(path)
    edges, _ = rx.extract(man, texts)
    manifest = tmp_path / "manifest.jsonl"
    graph = tmp_path / "graph.jsonl"
    manifest.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in man.values()), encoding="utf-8")
    graph.write_text(json.dumps(edges[0], ensure_ascii=False) + "\n", encoding="utf-8")
    assert rx.main(["--manifest", str(manifest), "--graph", str(graph), "--external", str(tmp_path / "external"),
                    "--keep-hand"]) == 0
    result = [json.loads(line) for line in graph.read_text(encoding="utf-8").splitlines()]
    assert {r["dst_doc_key"] for r in result} == {"a", "b"}
    manifest.write_text("".join(json.dumps(man[k], ensure_ascii=False) + "\n" for k in ("src", "b")),
                        encoding="utf-8")
    assert rx.main(["--manifest", str(manifest), "--graph", str(graph), "--external", str(tmp_path / "external"),
                    "--keep-hand"]) == 0
    result = [json.loads(line) for line in graph.read_text(encoding="utf-8").splitlines()]
    assert {r["dst_doc_key"] for r in result} == {"b", None}
    assert next(r for r in result if r["dst_doc_key"] is None)["dst_external"]


def test_citations_with_multiple_slash_segments_resolve_to_full_number(tmp_path):
    import json

    import cluster
    import refgraph_extract as rx

    man = {"src": _rec("src", "5/MYH26/VHU/TB", ngay="2026-01-01"),
           "target": _rec("target", "979/2022/VHU/QĐ", ngay="2022-09-27")}
    texts = {"src": "Căn cứ Quyết định số 979/2022/VHU/QĐ ngày 27/9/2022;", "target": "Nội dung."}
    assert any(set(group) == {"src", "target"} for group in cluster.components(man, texts).values())
    edges, _ = rx.extract(man, texts)
    assert any(edge["dst_doc_key"] == "target" for edge in edges)
    for key, row in man.items():
        path = tmp_path / f"{key}.txt"
        path.write_text(texts[key], encoding="utf-8")
        row["txt_path"] = str(path)
    manifest, graph = tmp_path / "manifest.jsonl", tmp_path / "graph.jsonl"
    manifest.write_text("".join(json.dumps(row) + "\n" for row in man.values()), encoding="utf-8")
    old = {**edges[0], "dst": "979/2022/VHU", "dst_doc_key": None}
    graph.write_text(json.dumps(old) + "\n", encoding="utf-8")
    assert rx.main(["--manifest", str(manifest), "--graph", str(graph), "--external", str(tmp_path / "external"),
                    "--keep-hand"]) == 0
    rows = [json.loads(line) for line in graph.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 1 and rows[0]["dst"] == "979/2022/VHU/QĐ"


def test_cluster_matches_citation_with_pdf_spacing_around_hyphen():
    import cluster
    import refgraph_extract

    man = {"src": _rec("src", "2/QĐ-A", ngay="2021-09-17"),
           "rule": {**_rec("rule", None, ngay="2021-07-27"), "kem_theo_so": "1052/QĐ-ĐHSPHN2"}}
    texts = {"src": "Điều 1. Theo Quy định đào tạo (Ban hành kèm theo Quyết định số 1052/QĐ - ĐHSPHN2 "
                    "ngày 27 tháng 7 năm 2021)",
             "rule": "Nội dung."}
    assert any(set(group) == {"src", "rule"} for group in cluster.components(man, texts).values())
    edges, _ = refgraph_extract.extract(man, texts)
    assert any(edge["dst_doc_key"] == "rule" and edge["evidence"] in texts["src"] for edge in edges)


def test_cluster_shortens_long_names_consistently_for_appendices(tmp_path, monkeypatch):
    import cluster

    monkeypatch.chdir(tmp_path)
    name = "document_" + "a" * 85 + ".txt"
    src = Path("data/corpus/pool") / name
    appendix = src.parent / "appendix" / name
    src.parent.mkdir(parents=True)
    appendix.parent.mkdir()
    src.write_text("body", encoding="utf-8")
    appendix.write_text("appendix", encoding="utf-8")
    row = {"doc_key": "doc-1", "txt_path": str(src), "appendix_path": str(appendix), "raw_path": None}
    cluster.move_files(row, "pool", "group-" + "b" * 65)
    assert Path(row["txt_path"]).read_text(encoding="utf-8") == "body"
    assert Path(row["appendix_path"]).read_text(encoding="utf-8") == "appendix"
    assert Path(row["txt_path"]).name == Path(row["appendix_path"]).name
    assert len(str(Path(row["txt_path"]).resolve())) <= 230


def test_inline_type_title_line_is_accepted_and_split():
    page = ("ĐẠI HỌC ABC\nQUY CHẾ ĐÀO TẠO TRÌNH ĐỘ THẠC SĨ\n(Ban hành kèm theo Quyết định số 1/QĐ-A ngày 1/1/2020)\n"
            + BODY)
    assert ctl.check_text([page]).ok
    (main, _), = convert.to_corpus_texts_ex(page.splitlines())
    lines = main.splitlines()
    assert "QUY CHẾ" in lines and lines[lines.index("QUY CHẾ") + 1] == "ĐÀO TẠO TRÌNH ĐỘ THẠC SĨ"


def test_attached_header_without_closing_parenthesis_does_not_consume_body():
    import build_corpus
    import refgraph_extract

    lines = ["TRƯỜNG ĐẠI HỌC ABC", "QUY ĐỊNH", "Về công tác đào tạo",
             "(Ban hành kèm theo Quyết định số: 897/QĐ-ĐHTN ngày 20 tháng 8 năm 2012 của Giám đốc",
             "Chương I", "Điều 1. Phạm vi điều chỉnh", "1. Văn bản quy định nội dung đào tạo."]
    (text, _), = convert.to_corpus_texts_ex(lines)
    assert "Điều 1. Phạm vi điều chỉnh" in text.splitlines()
    assert build_corpus.meta_from_text(text)["kem_theo_so"] == "897/QĐ-ĐHTN"
    assert refgraph_extract.RE_KEM.search(text).group(0) in text


def test_blank_attached_number_uses_verified_parent_without_changing_evidence():
    import build_corpus
    import cluster
    import refgraph_extract

    text = ("QUY ĐỊNH\nVề quản lý tài sản trí tuệ\n"
            "(Ban hành kèm theo Quyết định số /QĐ-A ngày tháng năm 2021 của Giám đốc)\nĐiều 1. Nội dung.")
    meta = build_corpus.meta_from_text(text)
    primary = {"so_ky_hieu": "3416/QĐ-A", "ngay_ban_hanh": "2021-11-02"}
    assert build_corpus.attached_metadata_from_primary(meta, text, primary)
    assert meta["kem_theo_so"] == "3416/QĐ-A" and "3416/QĐ-A" not in text
    variant = text.replace("Ban hành kèm theo", "Ban hành theo")
    assert build_corpus.attached_metadata_from_primary(build_corpus.meta_from_text(variant), variant, primary)
    assert ctl.RE_KEM_THEO.search(variant)
    mismatch = build_corpus.meta_from_text(text)
    assert not build_corpus.attached_metadata_from_primary(mismatch, text, {**primary, "ngay_ban_hanh": "2022-01-01"})
    partial = text.replace("ngày tháng năm 2021", "ngày tháng 11 năm 2021")
    assert build_corpus.attached_metadata_from_primary(build_corpus.meta_from_text(partial), partial, primary)
    wrong_month = text.replace("ngày tháng năm 2021", "ngày tháng 10 năm 2021")
    assert not build_corpus.attached_metadata_from_primary(build_corpus.meta_from_text(wrong_month), wrong_month, primary)
    man = {"decision": _rec("decision", "3416/QĐ-A", ngay="2021-11-02"),
           "attached": {**_rec("attached", None, "3416/QĐ-A", "Quy định", ngay="2021-11-02"),
                        "kem_so_tu_van_ban_nguon": True},
           "notice": _rec("notice", "581/HD-A", ngay="2023-03-01")}
    texts = {"decision": "Nội dung.", "attached": text,
             "notice": "Căn cứ Quyết định số 3416/QĐ-A ngày 2 tháng 11 năm 2021;"}
    assert any(len(part) == 3 for part in cluster.components(man, texts).values())
    relations, _ = refgraph_extract.extract(man, texts)
    edge = next(r for r in relations if r["src_doc_key"] == "attached" and r["kind"] == "ban_hanh_kem_theo")
    assert edge["dst_doc_key"] == "decision" and edge["evidence"] in text


def test_decision_splits_attached_regulation_written_ban_hanh_theo():
    raw = ["ĐẠI HỌC ABC", "Số: 1/QĐ-A", "Hà Nội, ngày 1 tháng 1 năm 2023", "QUYẾT ĐỊNH", "Ban hành quy định",
           "GIÁM ĐỐC", *[f"Căn cứ văn bản số {n}/QĐ-A;" for n in range(2, 9)], "QUYẾT ĐỊNH:",
           "Điều 1. Ban hành quy định.", "Điều 2. Hiệu lực.", "QUY ĐỊNH", "Về quản lý hoạt động",
           "(Ban hành theo Quyết định số: /QĐ-A ngày tháng năm 2023 của Giám đốc)",
           "Điều 1. Phạm vi", "1. Nội dung quy định."]
    parts = convert.to_corpus_texts_ex(raw)
    assert len(parts) == 2
    assert "(Ban hành theo Quyết định số: /QĐ-A" in parts[1][0]
    assert "Điều 1. Phạm vi" in parts[1][0]


def test_report_review_status_requires_every_relation_verified():
    import corpus_report

    assert corpus_report.reference_review_status([{"verified": True}] * 415) == (
        "415 quan hệ đã được học viên kiểm tra thủ công (có lượt rà soát hỗ trợ bằng AI, xem data/review/)."
    )
    for graph in ([], [{"verified": True}, {}], [{"verified": True}, {"verified": False}]):
        assert "chưa được xác nhận" in corpus_report.reference_review_status(graph)
