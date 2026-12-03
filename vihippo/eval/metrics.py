"""Chỉ số đánh giá theo đề cương: Recall@5, nDCG@10, MRR (truy xuất) và EM, F1 (câu trả lời).

Quy ước:
- `ranked` là danh sách pid theo thứ hạng (hạng 1 ở đầu), `gold` là tập pid đúng.
- Recall@k = |gold ∩ top-k| / |gold| (cách HippoRAG/HippoRAG 2 báo cáo "passage recall@k").
- nDCG@k nhị phân: đoạn đúng = 1, còn lại = 0.
- MRR lấy hạng của đoạn đúng đầu tiên trên toàn danh sách (không cắt), 0 nếu không có.
- EM/F1 so sánh sau `normalize` và tách âm tiết; nhiều đáp án đúng thì lấy max.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Iterable, Sequence

from ..text import normalize


def recall_at_k(ranked: Sequence[str], gold: Iterable[str], k: int) -> float:
    gold = set(gold)
    if not gold:
        raise ValueError("gold is empty")
    return len(gold & set(ranked[:k])) / len(gold)


def ndcg_at_k(ranked: Sequence[str], gold: Iterable[str], k: int) -> float:
    gold = set(gold)
    if not gold:
        raise ValueError("gold is empty")
    dcg = sum(1.0 / math.log2(rank + 1) for rank, pid in enumerate(ranked[:k], start=1) if pid in gold)
    ideal = sum(1.0 / math.log2(rank + 1) for rank in range(1, min(len(gold), k) + 1))
    return dcg / ideal


def reciprocal_rank(ranked: Sequence[str], gold: Iterable[str]) -> float:
    gold = set(gold)
    for rank, pid in enumerate(ranked, start=1):
        if pid in gold:
            return 1.0 / rank
    return 0.0


def gold_ranks(ranked: Sequence[str], gold: Iterable[str]) -> dict[str, int | None]:
    """Hạng (bắt đầu từ 1) của từng đoạn đúng, None nếu không có trong danh sách."""
    position = {pid: rank for rank, pid in enumerate(ranked, start=1)}
    return {pid: position.get(pid) for pid in gold}


def _answer_text(text: str) -> str:
    return " ".join(_answer_tokens(text))


def _answer_tokens(text: str) -> list[str]:
    tokens = re.findall(r"\d+|[^\W\d_]+", normalize(text), flags=re.UNICODE)
    return [str(int(token)) if token.isdecimal() else token for token in tokens]


def exact_match(prediction: str, answers: Iterable[str]) -> float:
    pred = _answer_text(prediction)
    return float(any(pred == _answer_text(a) for a in answers))


def _f1(prediction: str, answer: str) -> float:
    pred, gold = _answer_tokens(prediction), _answer_tokens(answer)
    if not pred or not gold:
        return float(pred == gold)
    common = sum((Counter(pred) & Counter(gold)).values())
    if common == 0:
        return 0.0
    precision, recall = common / len(pred), common / len(gold)
    return 2 * precision * recall / (precision + recall)


def f1(prediction: str, answers: Iterable[str]) -> float:
    answers = list(answers)
    if not answers:
        raise ValueError("answers is empty")
    return max(_f1(prediction, a) for a in answers)


def answer_scores(prediction: str, answers: Iterable[str], *, answer_all: bool = False) -> dict[str, float]:
    answers = list(answers)
    if not answers:
        raise ValueError("answers is empty")
    if not answer_all:
        return {"em": exact_match(prediction, answers), "f1": f1(prediction, answers)}
    pred = f" {_answer_text(prediction)} "
    present = sum(bool(_answer_text(a)) and f" {_answer_text(a)} " in pred for a in answers)
    return {"em": float(present == len(answers)), "f1": present / len(answers)}


def retrieval_scores(ranked: Sequence[str], gold: Iterable[str]) -> dict[str, float]:
    gold = list(gold)
    return {
        "recall@5": recall_at_k(ranked, gold, 5),
        "ndcg@10": ndcg_at_k(ranked, gold, 10),
        "mrr": reciprocal_rank(ranked, gold),
    }


def mean(rows: Iterable[dict[str, float]]) -> dict[str, float]:
    rows = list(rows)
    if not rows:
        return {}
    return {key: sum(r[key] for r in rows) / len(rows) for key in rows[0]}


__all__ = [
    "exact_match",
    "f1",
    "gold_ranks",
    "mean",
    "ndcg_at_k",
    "normalize",
    "recall_at_k",
    "reciprocal_rank",
    "retrieval_scores",
]
