"""Truy xuất lai: gộp BM25 và vector bằng Reciprocal Rank Fusion (Cormack et al., 2009).

RRF chỉ dùng thứ hạng, không cần chuẩn hoá điểm của hai hệ khác thang đo.
"""
from __future__ import annotations

from collections.abc import Sequence

from .base import Retriever, top_k


class HybridRetriever:
    name = "hybrid"

    def __init__(self, retrievers: Sequence[Retriever], rrf_k: int = 60, depth: int = 50):
        if not retrievers:
            raise ValueError("retrievers is empty")
        self.retrievers = list(retrievers)
        self.rrf_k = rrf_k
        self.depth = depth

    def retrieve(self, question: str, k: int) -> list[tuple[str, float]]:
        fused: dict[str, float] = {}
        for retriever in self.retrievers:
            for rank, (pid, _) in enumerate(retriever.retrieve(question, max(k, self.depth)), start=1):
                fused[pid] = fused.get(pid, 0.0) + 1.0 / (self.rrf_k + rank)
        return top_k(fused, k)
