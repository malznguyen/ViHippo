"""Giao diện chung cho 5 phương pháp đối chứng và ViHippo."""
from __future__ import annotations

import math
from typing import Protocol


class Retriever(Protocol):
    name: str

    def retrieve(self, question: str, k: int) -> list[tuple[str, float]]:
        """Trả tối đa `k` cặp (pid, điểm), điểm giảm dần."""
        ...


def top_k(scores: dict[str, float], k: int) -> list[tuple[str, float]]:
    """Sắp theo điểm giảm dần; hoà điểm thì theo pid để kết quả chạy lại giống hệt."""
    return sorted(scores.items(), key=lambda item: (-item[1], item[0]))[:k]


def reciprocal_rank_fusion(rankings, rrf_k=60, weights=None):
    """Gộp danh sách xếp hạng theo RRF, với trọng số tuỳ chọn cho từng danh sách."""
    rankings = list(rankings)
    weights = [1.0] * len(rankings) if weights is None else list(weights)
    if len(weights) != len(rankings) or any(not math.isfinite(w) or w < 0 for w in weights):
        raise ValueError("RRF weights must be finite non-negative numbers, one per ranking")
    scores = {}
    for ranking, weight in zip(rankings, weights):
        if weight == 0:
            continue
        for rank, (pid, _) in enumerate(ranking, start=1):
            scores[pid] = scores.get(pid, 0.0) + weight / (rrf_k + rank)
    return top_k(scores, len(scores))
