"""Hồi quy parser bằng các mẫu rút ngắn từ nhóm thí điểm."""
from vihippo.corpus import load_corpus, parse_document


def test_quoted_clauses_are_not_new_passages(tmp_path):
    path = tmp_path / "decision.txt"
    path.write_text('Số: 623/QĐ-ĐHH\nQUYẾT ĐỊNH\nSửa đổi\nĐiều 1. Nội dung\n'
                    '1. Sửa đổi như sau: “1. Đoạn một.\n2. Đoạn hai.”\n'
                    '2. Khoản tiếp theo.\n', encoding="utf-8")
    c = load_corpus(tmp_path)
    assert len(c.passages) == 2
    assert "Đoạn hai" in c.passages["623/QĐ-ĐHH#Đ1.K1"].text
    assert c.passages["623/QĐ-ĐHH#Đ1.K2"].text == "Khoản tiếp theo."


def test_restarted_numbers_stay_in_current_clause(tmp_path):
    (tmp_path / "duplicate.txt").write_text(
        "Số: 1/QĐ-ĐHH\nQUYẾT ĐỊNH\nNội dung\nĐiều 1. Nội dung\n1. Một\n1. Hai\n", encoding="utf-8")
    c = load_corpus(tmp_path)
    assert len(c.passages) == 1
    assert "1. Hai" in c.passages["1/QĐ-ĐHH#Đ1.K1"].text


def test_appendix_stops_body_and_duplicate_ids_get_suffix(tmp_path):
    (tmp_path / "duplicate.txt").write_text(
        "Số: 1/QĐ-ĐHH\nQUYẾT ĐỊNH\nNội dung\nĐiều 1. Thứ nhất\n1. Một\n"
        "Điều 1. Thứ hai\n1. Hai\nPHỤ LỤC I\n1. Không thuộc thân\n", encoding="utf-8")
    c = load_corpus(tmp_path)
    assert list(c.passages) == ["1/QĐ-ĐHH#Đ1.K1", "1/QĐ-ĐHH#Đ1.K1~2"]
    assert c.passages["1/QĐ-ĐHH#Đ1.K1~2"].text == "Hai"
    assert "PHỤ LỤC" not in c.docs["1/QĐ-ĐHH"].raw[c.passages["1/QĐ-ĐHH#Đ1.K1~2"].char_start:
                                                              c.passages["1/QĐ-ĐHH#Đ1.K1~2"].char_end]


def test_number_whitespace_and_year_suffix(tmp_path):
    for year in (2020, 2025):
        (tmp_path / f"{year}.txt").write_text(
            f"Số: 899 /QĐ-ĐHH\nHuế, ngày 1 tháng 1 năm {year}\nQUYẾT ĐỊNH\nNội dung\nĐiều 1. Quy định\n",
            encoding="utf-8")
    c = load_corpus(tmp_path)
    assert {"899/QĐ-ĐHH@2020", "899/QĐ-ĐHH@2025"} <= c.docs.keys()


def test_colon_separated_replacements_and_effective_date(tmp_path):
    (tmp_path / "new.txt").write_text(
        "Số: 1504/QĐ-ĐHH\nHuế, ngày 27 tháng 8 năm 2026\nQUYẾT ĐỊNH\nBan hành\n"
        "Điều 1. Có hiệu lực kể từ ngày 01 tháng 9 năm 2026. Quyết định này thay thế: "
        "Quyết định số 12/QĐ-ĐHH; Quyết định số 1124/QĐ-ĐHH; Quyết định số 551/QĐ-ĐHH.\n",
        encoding="utf-8")
    c = load_corpus(tmp_path, reference_date="2026-09-01")
    assert {"12/QĐ-ĐHH", "1124/QĐ-ĐHH", "551/QĐ-ĐHH"} <= {
        r.dst_doc for r in c.relations if r.kind == "thay_the"}
    assert c.docs["12/QĐ-ĐHH"].status == "expired"


def test_duplicate_titles_keep_both_years(tmp_path):
    for year in (2013, 2017):
        (tmp_path / f"{year}.txt").write_text(
            f"ĐẠI HỌC\nNha Trang, ngày 21 tháng 6 năm {year}\nQUY ĐỊNH\n"
            "Đào tạo trình độ tiến sĩ\nĐiều 1. Phạm vi\n1. Nội dung.\n", encoding="utf-8")
    corpus = load_corpus(tmp_path)
    assert "Quy định|Đào tạo trình độ tiến sĩ@2013#Đ1.K1" in corpus.passages
    assert "Quy định|Đào tạo trình độ tiến sĩ@2017#Đ1.K1" in corpus.passages


def test_external_replacement_and_references(tmp_path):
    path = tmp_path / "decision.txt"
    path.write_text("Số: 1858/QĐ-ĐHH\nHuế, ngày 29 tháng 11 năm 2021\nQUYẾT ĐỊNH\n"
                    "Tuyển sinh\nĐiều 1. Nội dung.\n"
                    "Điều 2. Thay thế cho Quyết định số 1697/QĐ-ĐHH ngày 20 tháng 12 năm 2019.\n",
                    encoding="utf-8")
    c = load_corpus(tmp_path, reference_date="2026-01-01")
    assert c.docs["1697/QĐ-ĐHH"].external
    assert c.docs["1697/QĐ-ĐHH"].status == "expired"
    assert any(x.kind == "thay_the" and x.dst_doc == "1697/QĐ-ĐHH" for x in c.relations)


def test_attached_metadata_and_fallback_section(tmp_path):
    path = tmp_path / "rule.txt"
    path.write_text("TRƯỜNG\nQUY CHẾ\nĐào tạo trình độ tiến sĩ\n"
                    "(Ban hành theo Quyết định số 780/QĐ-ĐHNT ngày 21 tháng 6 năm 2013)\n"
                    "I. Phạm vi\n- Nội dung một\n- Nội dung hai\n", encoding="utf-8")
    doc, passages, _ = parse_document(path)
    assert (doc.so, doc.ngay_ban_hanh) == ("780/QĐ-ĐHNT", "2013-06-21")
    assert doc.doc_id == "Quy chế|Đào tạo trình độ tiến sĩ"
    assert passages and passages[0].pid.endswith("#M1")


def test_reference_date_resolves_duplicate_numbers(tmp_path):
    for year in (2015, 2022):
        (tmp_path / f"{year}.txt").write_text(
            f"Số: 286/QĐ-ĐHQGHN\nHà Nội, ngày 8 tháng 2 năm {year}\nQUYẾT ĐỊNH\n"
            "Quản lý\nĐiều 1. Nội dung\n", encoding="utf-8")
    (tmp_path / "source.txt").write_text(
        "Số: 1/QĐ-ĐHH\nHuế, ngày 3 tháng 3 năm 2023\nQUYẾT ĐỊNH\nÁp dụng\n"
        "Căn cứ Quyết định số 286/QĐ-ĐHQGHN ngày 08/02/2022;\nĐiều 1. Nội dung\n", encoding="utf-8")
    c = load_corpus(tmp_path)
    assert any(x.kind == "can_cu" and x.dst_doc == "286/QĐ-ĐHQGHN@2022" for x in c.relations)
    assert not any(x.kind == "can_cu" and x.dst_doc == "286/QĐ-ĐHQGHN@2015" for x in c.relations)


def test_title_boundary_and_number_formats(tmp_path):
    path = tmp_path / "notice.txt"
    path.write_text("Số: 237/MYH26/VHU/TB\nNgày 01-02-2026\nTHÔNG BÁO\n"
                    "Tuyển sinh đợt 4 Trường Đại học Văn Hiến thông báo tuyển sinh\n"
                    "I. Nội dung\n- Thời gian tiếp nhận\n", encoding="utf-8")
    doc, passages, _ = parse_document(path)
    assert doc.so == "237/MYH26/VHU/TB" and doc.ngay_ban_hanh == "2026-02-01"
    assert doc.trich_yeu == "Tuyển sinh đợt 4"
    assert passages[0].pid == "237/MYH26/VHU/TB#M1"



def test_transition_citations_include_external_documents(tmp_path):
    path = tmp_path / "rule.txt"
    path.write_text("QUY CHẾ\nTuyển sinh và đào tạo trình độ tiến sĩ\n"
                    "Điều 41. Điều khoản chuyển tiếp\n"
                    "Quyết định số 253/QĐ-ĐHH ngày 11 tháng 3 năm 2015 và "
                    "Quyết định số 1019/QĐ-ĐHH ngày 19 tháng 9 năm 2017.\n", encoding="utf-8")
    c = load_corpus(tmp_path)
    assert {"253/QĐ-ĐHH", "1019/QĐ-ĐHH"} <= {
        edge.dst_doc for edge in c.relations if edge.kind == "dan_chieu"}


def test_citing_two_replaced_documents(tmp_path):
    path = tmp_path / "decision.txt"
    path.write_text("Số: 2333/QĐ-TTg\nHà Nội, ngày 28 tháng 11 năm 2026\nQUYẾT ĐỊNH\n"
                    "Kế hoạch\nĐiều 2. Thay thế Quyết định số 1281/QĐ-TTg ngày 29 tháng 10 năm 2024 "
                    "và Quyết định số 1337/QĐ-TTg.\n", encoding="utf-8")
    c = load_corpus(tmp_path, reference_date="2026-12-03")
    assert {"1281/QĐ-TTg", "1337/QĐ-TTg"} <= {
        edge.dst_doc for edge in c.relations if edge.kind == "thay_the"}


def test_inherits_unique_issuing_decision_in_same_group(tmp_path):
    (tmp_path / "g__decision.txt").write_text(
        "Số: 1858/QĐ-ĐHH\nHuế, ngày 29 tháng 11 năm 2021\nQUYẾT ĐỊNH\n"
        "Ban hành Quy định tuyển sinh và đào tạo dự bị tiến sĩ\nĐiều 1. Nội dung\n", encoding="utf-8")
    (tmp_path / "g__rule.txt").write_text(
        "QUY ĐỊNH\nTuyển sinh và đào tạo dự bị tiến sĩ\n"
        "(Ban hành kèm theo Quyết định số /QĐ-ĐHH ngày tháng năm)\nĐiều 1. Phạm vi\n", encoding="utf-8")
    c = load_corpus(tmp_path)
    doc = c.docs["Quy định|Tuyển sinh và đào tạo dự bị tiến sĩ"]
    assert (doc.so, doc.ngay_ban_hanh) == ("1858/QĐ-ĐHH", "2021-11-29")


def test_external_partial_repeal_keeps_document_valid(tmp_path):
    path = tmp_path / "decision.txt"
    path.write_text("Số: 70/QĐ-ĐHH\nHuế, ngày 27 tháng 1 năm 2023\nQUYẾT ĐỊNH\n"
                    "Về việc sửa đổi một số điều của Quy chế đào tạo ban hành kèm theo Quyết định số 1528/QĐ-ĐHH\n"
                    "Điều 1. Thay đổi\n1. Bãi bỏ điểm d, khoản 8 Điều 10.\n", encoding="utf-8")
    c = load_corpus(tmp_path, reference_date="2026-01-01")
    target = c.docs["1528/QĐ-ĐHH#kem"]
    edge = next(x for x in c.relations if x.kind == "bai_bo" and x.dst_doc == target.doc_id)
    assert edge.dst_loc == "Điều 10 khoản 8" and target.status == "valid"
    from datetime import date

    from vihippo.status import document_status_at
    assert document_status_at(c, target.doc_id, date(2026, 1, 1)) == "valid"
