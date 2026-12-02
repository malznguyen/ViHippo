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


def test_old_doc_is_rejected(tmp_path):
    f = tmp_path / "a.doc"
    f.write_bytes(b"x")
    assert ctl.check_file(f).reasons == ["tệp .doc cũ"]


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
    assert [e["so_ky_hieu"] for e in ext] == ["23/2021/TT-BGDĐT"]


def test_inline_type_title_line_is_accepted_and_split():
    page = ("ĐẠI HỌC ABC\nQUY CHẾ ĐÀO TẠO TRÌNH ĐỘ THẠC SĨ\n(Ban hành kèm theo Quyết định số 1/QĐ-A ngày 1/1/2020)\n"
            + BODY)
    assert ctl.check_text([page]).ok
    (main, _), = convert.to_corpus_texts_ex(page.splitlines())
    lines = main.splitlines()
    assert "QUY CHẾ" in lines and lines[lines.index("QUY CHẾ") + 1] == "ĐÀO TẠO TRÌNH ĐỘ THẠC SĨ"
