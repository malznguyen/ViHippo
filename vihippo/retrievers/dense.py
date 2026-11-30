"""Truy xuất vector (cosine) bằng sentence-transformers.

Mặc định cùng model embedding với ViHippo (`config.EMBEDDING_MODEL`) để so sánh công bằng.
Có thể truyền `encode` tự viết (dùng trong test, hoặc để gọi một dịch vụ embedding khác).
"""
from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np

from .. import config as C
from .base import top_k

Encoder = Callable[[Sequence[str]], np.ndarray]


def sentence_transformer_encoder(model_name: str = C.EMBEDDING_MODEL, batch_size: int = 16) -> Encoder:
    from sentence_transformers import SentenceTransformer  # nạp chậm: nặng, chỉ cần khi chạy thật

    model = SentenceTransformer(model_name)

    def encode(texts: Sequence[str]) -> np.ndarray:
        return model.encode(list(texts), batch_size=batch_size, normalize_embeddings=True, show_progress_bar=False)

    return encode


class DenseRetriever:
    name = "dense"

    def __init__(self, passages: dict[str, str], encode: Encoder | None = None):
        if not passages:
            raise ValueError("passages is empty")
        self.encode = encode or sentence_transformer_encoder()
        self.pids = list(passages)
        self.matrix = _unit_rows(np.asarray(self.encode([passages[pid] for pid in self.pids]), dtype=np.float32))

    def scores(self, question: str) -> dict[str, float]:
        query = _unit_rows(np.asarray(self.encode([question]), dtype=np.float32))[0]
        sims = self.matrix @ query
        return {pid: float(s) for pid, s in zip(self.pids, sims)}

    def retrieve(self, question: str, k: int) -> list[tuple[str, float]]:
        return top_k(self.scores(question), k)


def _unit_rows(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    return matrix / np.where(norms == 0, 1, norms)
