"""Truy xuất lai: gộp BM25 và vector bằng Reciprocal Rank Fusion (Cormack et al., 2009).

RRF chỉ dùng thứ hạng, không cần chuẩn hoá điểm của hai hệ khác thang đo.
"""
from __future__ import annotations

from collections.abc import Sequence

from .. import config as C
from .base import Retriever, reciprocal_rank_fusion


class HybridRetriever:
    name = "hybrid"

    def __init__(self, retrievers: Sequence[Retriever], rrf_k: int = C.RRF_K, depth: int = 50):
        if not retrievers:
            raise ValueError("retrievers is empty")
        self.retrievers = list(retrievers)
        self.rrf_k = rrf_k
        self.depth = depth

    def retrieve(self, question: str, k: int) -> list[tuple[str, float]]:
        rankings = [retriever.retrieve(question, max(k, self.depth)) for retriever in self.retrievers]
        return reciprocal_rank_fusion(rankings, self.rrf_k)[:k]
