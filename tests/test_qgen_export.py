import pytest

from scripts.qgen.export import prepare, stratified_split


def test_seeded_stratified_split_exact_and_reproducible():
    rows = [{"id": f"g{i}", "qtype": "single" if i % 3 else "aggregate", "source": "graph"} for i in range(222)]
    rows += [{"id": f"m{i}", "qtype": "single" if i % 2 else "historical", "source": "manual"}
             for i in range(50)]
    result = stratified_split(rows)
    assert result == stratified_split(rows)
    assert sum(x["split"] == "dev" for x in result) == 60
    assert sum(x["split"] == "test" for x in result) == 212
    for group in {(x["qtype"], x["source"]) for x in rows}:
        n = sum((x["qtype"], x["source"]) == group for x in rows)
        dev = sum((x["qtype"], x["source"]) == group and x["split"] == "dev" for x in result)
        assert abs(dev - n * 60 / 272) < 1


def test_export_requires_student_review_and_validates_corrections():
    graph = [{"seed_id": "g1", "seed": {"qtype": "single", "hops": 1},
              "draft": {"question": "?", "answers": ["a"], "gold_pids": ["p"]}}]
    manual = [{"id": "m1", "question": "?", "answers": ["a"], "gold_pids": ["p"],
               "source": "manual", "qtype": "single", "hops": 1, "student_reviewed": False}]
    review = [{"id": "g1", "student_valid": "", "student_fix": ""}]
    with pytest.raises(ValueError, match="student_valid"):
        prepare(graph, review, manual, dev_size=1, expected_graph=1, expected_manual=1)
    review[0]["student_valid"] = "Đ"
    with pytest.raises(ValueError, match="student_reviewed"):
        prepare(graph, review, manual, dev_size=1, expected_graph=1, expected_manual=1)
    manual[0]["student_reviewed"] = True
    review[0]["student_fix"] = '{"answers": ["b"]}'
    rows = prepare(graph, review, manual, dev_size=1, expected_graph=1, expected_manual=1)
    assert next(row for row in rows if row["source"] == "graph")["answers"] == ["b"]
    review[0]["student_fix"] = "đáp án mới"
    with pytest.raises(ValueError, match="JSON"):
        prepare(graph, review, manual, dev_size=1, expected_graph=1, expected_manual=1)
    review[0]["student_fix"] = '{"answers": "incorrect type"}'
    with pytest.raises(ValueError, match="invalid question"):
        prepare(graph, review, manual, dev_size=1, expected_graph=1, expected_manual=1)
