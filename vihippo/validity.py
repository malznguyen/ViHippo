"""Lọc theo pid, dùng chung cho các hệ truy xuất.

Đề cương yêu cầu bỏ văn bản hết hiệu lực: `filter` thực hiện loại cứng;
`demote` giữ chúng ở cuối để hỗ trợ câu hỏi về trạng thái trong quá khứ.
"""
from __future__ import annotations

from . import config as C
from .status import statuses_at
from .temporal import TimeScope, detect_time_scope

MODES = ("off", "penalty", "demote", "filter")


def statuses_for_scope(corpus, time_scope=None):
    """Tính trạng thái của mọi pid theo mốc, hoặc trạng thái hiện tại nếu không có mốc."""
    if time_scope and time_scope.kind == "as_of" and time_scope.as_of is not None:
        return statuses_at(corpus, time_scope.as_of)[1]
    return {pid: passage.status for pid, passage in corpus.passages.items()}


def apply_validity(ranked, corpus, mode, inherit=False, time_scope=None):
    """Áp dụng chế độ hiệu lực; kế thừa điểm gốc cho đoạn sửa đổi nếu được yêu cầu."""
    if mode not in MODES:
        raise ValueError(f"unknown validity mode: {mode}")
    statuses = statuses_for_scope(corpus, time_scope if mode != "off" else None)
    original = dict(ranked)
    scores = dict(ranked)
    if mode == "penalty" and not (time_scope and time_scope.kind == "historical"):
        for pid in scores:
            if statuses[pid] == "amended":
                scores[pid] *= C.SUPERSEDED_FACTOR
    if inherit:
        for pid, score in original.items():
            successor = corpus.passages[pid].superseded_by
            if successor in scores:
                scores[successor] = max(scores[successor], score)
    ordered = [(pid, scores[pid]) for pid, _ in ranked]
    if mode != "off" and time_scope and time_scope.kind == "historical":
        ordered = [(pid, score) for pid, score in ordered if statuses[pid] != "not_yet"]
        return sorted(ordered, key=lambda item: -item[1]) if inherit else ordered
    if mode == "filter":
        ordered = [(pid, score) for pid, score in ordered if statuses[pid] == "valid"]
    if mode == "demote":
        return sorted(ordered, key=lambda item: (statuses[item[0]] != "valid", -item[1]))
    if mode == "penalty" or inherit:
        return sorted(ordered, key=lambda item: -item[1])
    return ordered


class ValidityRetriever:
    name = "hybrid+validity"

    def __init__(self, base, corpus, mode):
        if mode not in MODES:
            raise ValueError(f"unknown validity mode: {mode}")
        self.base, self.corpus, self.mode = base, corpus, mode

    def retrieve(self, question, k):
        ranked = self.base.retrieve(question, max(k, len(self.corpus.passages)))
        scope = detect_time_scope(question) if C.TEMPORAL_SCOPE and self.mode != "off" else TimeScope("current")
        return apply_validity(ranked, self.corpus, self.mode, time_scope=scope)[:k]
