from copy import deepcopy

import pytest

from scripts.qgen.apply_repairs import repair_graph, repair_manual, repair_question
from scripts.qgen.check_repaired_manual import check
from scripts.qgen.kappa import compare
from scripts.qgen.report_reviewed import samples


def test_context_fragment_and_complete_replacement_are_not_confused():
    assert repair_question("x", "Ai quyết định?", 'Sửa câu hỏi: thêm "tại Đại học Huế".') == (
        "Ai quyết định (tại Đại học Huế)?")
    assert repair_question("x", "Quy định này là gì?", 'Câu hỏi mơ hồ ("Quy định này"). Sửa: "Quy định A là gì?"') == (
        "Quy định A là gì?")
    with pytest.raises(ValueError, match="cannot safely interpret"):
        repair_question("x", "Câu hỏi?", "Làm rõ thêm.")


def test_repair_preserves_original_and_student_label_meaning():
    graph = [{"seed_id": "g1", "draft": {"question": "Ai?", "answers": ["A"]}}]
    original = deepcopy(graph)
    result = repair_graph(graph, [{"id": "g1", "student_valid": "S", "student_fix": 'thêm "tại Huế"'}])
    assert graph == original
    assert result[0]["draft"]["question_original"] == "Ai?"
    assert result[0]["draft"]["student_fixed"] is True
    manual = [{"id": "m1", "question": "Khi nào?", "answers": ["hôm nay"]}]
    fixed = repair_manual(manual, [{"id": "m1", "student_ok (Đ/S)": "S", "sửa (nếu có)": "xem bằng chứng"}])
    assert fixed[0]["student_fixed"] and fixed[0]["student_reviewed"]


def test_kappa_uses_original_binary_labels():
    reviews = [{"id": "a", "student_valid": "Đ"}, {"id": "b", "student_valid": "S"}]
    judges = [{"seed_id": "a", "judgment": {"valid": True}},
              {"seed_id": "b", "judgment": {"valid": True}}]
    matrix, agreement, kappa, disagreement = compare(reviews, judges)
    assert matrix[(True, True)] == 1 and matrix[(False, True)] == 1
    assert agreement == .5 and kappa == 0 and len(disagreement) == 1


def test_manual_check_all_components_and_seeded_samples():
    from types import SimpleNamespace

    passages = {"p": SimpleNamespace(content="Một và hai")}
    row = {"id": "m", "gold_pids": ["p"], "answers": ["Một", "hai"], "answer_all": True}
    assert check(row, passages)["flags"] == []
    row["answers"].append("ba")
    assert check(row, passages)["flags"] == ["answer_not_supported_by_literal_gold"]
    dataset = [{"id": str(i)} for i in range(272)]
    first, second = samples(dataset)
    assert len(first) == len(second) == 27 and first.isdisjoint(second)
    assert (first, second) == samples(dataset)
