from vihippo.corpus import load_corpus


def test_locations_expand_multiple_clauses():
    from scripts.corpus.eval_rules import locations

    assert locations("Điều 14 khoản 2, 3") == [(14, 2), (14, 3)]
    assert locations("khoản 2 và khoản 3 Điều 14") == [(14, 2), (14, 3)]


def test_evaluation_requires_matching_article_and_clause(tmp_path):
    from scripts.corpus.eval_rules import evaluate

    p = tmp_path / "g__source.txt"
    p.write_text("Số: 1858/QĐ-ĐHH\nHuế, ngày 29 tháng 11 năm 2021\nQUYẾT ĐỊNH\n"
                 "Nội dung\nĐiều 2. Thay thế cho Quyết định số 1697/QĐ-ĐHH.\n", encoding="utf-8")
    c = load_corpus(tmp_path)
    m = [{"doc_key": "DHH-QD-1858-2021", "group_id": "g", "txt_path": "source.txt"}]
    edge = {"src_doc_key": "DHH-QD-1858-2021", "kind": "thay_the", "dst": "1697/QĐ-ĐHH",
            "dst_external": True, "dst_doc_key": None, "src_loc": "Điều 2", "dst_loc": None}
    result = evaluate(m, [edge], c)
    assert result["chinh"]["thay_the"]["tp"] == 1
    edge["src_loc"] = "Điều 3"
    assert evaluate(m, [edge], c)["chinh"]["thay_the"]["tp"] == 0
