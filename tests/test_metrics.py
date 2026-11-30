import math

import pytest

from vihippo.eval.metrics import exact_match, f1, gold_ranks, ndcg_at_k, recall_at_k, reciprocal_rank

RANKED = ["a", "b", "c", "d", "e", "f"]


def test_recall_counts_gold_inside_cutoff():
    assert recall_at_k(RANKED, {"b", "f"}, 5) == 0.5
    assert recall_at_k(RANKED, {"b", "f"}, 6) == 1.0
    assert recall_at_k(RANKED, {"z"}, 5) == 0.0


def test_recall_rejects_empty_gold():
    with pytest.raises(ValueError):
        recall_at_k(RANKED, set(), 5)


def test_ndcg_is_one_when_gold_on_top():
    assert ndcg_at_k(RANKED, {"a", "b"}, 10) == pytest.approx(1.0)


def test_ndcg_single_gold_at_rank_three():
    assert ndcg_at_k(RANKED, {"c"}, 10) == pytest.approx(1 / math.log2(4))


def test_ndcg_ideal_is_capped_at_k():
    # 3 gold nhưng k = 2: lý tưởng chỉ có 2 vị trí
    assert ndcg_at_k(["x", "y"], {"x", "y", "z"}, 2) == pytest.approx(1.0)


def test_reciprocal_rank_uses_first_gold():
    assert reciprocal_rank(RANKED, {"d", "b"}) == 0.5
    assert reciprocal_rank(RANKED, {"z"}) == 0.0


def test_gold_ranks_reports_missing_as_none():
    assert gold_ranks(RANKED, ["c", "z"]) == {"c": 3, "z": None}


def test_exact_match_ignores_case_spacing_and_punctuation():
    assert exact_match("  15 Ngày làm việc. ", ["15 ngày làm việc"]) == 1.0
    assert exact_match("30 ngày", ["15 ngày làm việc"]) == 0.0


def test_exact_match_keeps_vietnamese_diacritics():
    assert exact_match("hoc", ["học"]) == 0.0


def test_f1_partial_overlap_and_best_answer():
    assert f1("15 ngày", ["15 ngày làm việc"]) == pytest.approx(2 * 1.0 * 0.5 / 1.5)
    assert f1("03 người", ["3 thành viên", "03 người"]) == 1.0
    assert f1("không biết", ["5.5"]) == 0.0
