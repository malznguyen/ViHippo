"""Lọc theo pid, dùng chung cho các hệ truy xuất.

Đề cương yêu cầu bỏ văn bản hết hiệu lực: `filter` thực hiện loại cứng;
`demote` giữ chúng ở cuối để hỗ trợ câu hỏi về trạng thái trong quá khứ.
"""
from __future__ import annotations

from . import config as C

MODES = ("off", "penalty", "demote", "filter")


def apply_validity(ranked, corpus, mode, inherit=False):
    """Áp dụng chế độ hiệu lực; kế thừa điểm gốc cho đoạn sửa đổi nếu được yêu cầu."""
    if mode not in MODES:
        raise ValueError(f"unknown validity mode: {mode}")
    original = dict(ranked)
    scores = dict(ranked)
    if mode == "penalty":
        for pid in scores:
            if corpus.passages[pid].status == "amended":
                scores[pid] *= C.SUPERSEDED_FACTOR
    if inherit:
        for pid, score in original.items():
            successor = corpus.passages[pid].superseded_by
            if successor in scores:
                scores[successor] = max(scores[successor], score)
    ordered = [(pid, scores[pid]) for pid, _ in ranked]
    if mode == "filter":
        ordered = [(pid, score) for pid, score in ordered if corpus.passages[pid].status == "valid"]
    if mode == "demote":
        return sorted(ordered, key=lambda item: (corpus.passages[item[0]].status != "valid", -item[1]))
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
        return apply_validity(ranked, self.corpus, self.mode)[:k]
