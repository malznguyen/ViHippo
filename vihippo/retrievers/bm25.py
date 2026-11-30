"""BM25 Okapi trên âm tiết tiếng Việt (không phụ thuộc thư viện ngoài)."""
from __future__ import annotations

import math
from collections import Counter

from ..text import tokenize
from .base import top_k


class BM25Retriever:
    name = "bm25"

    def __init__(self, passages: dict[str, str], k1: float = 1.5, b: float = 0.75, max_ngram: int = 1):
        if not passages:
            raise ValueError("passages is empty")
        self.k1, self.b, self.max_ngram = k1, b, max_ngram
        self.pids = list(passages)
        self.term_freqs = [Counter(tokenize(passages[pid], max_ngram)) for pid in self.pids]
        self.lengths = [sum(tf.values()) for tf in self.term_freqs]
        self.avg_length = sum(self.lengths) / len(self.lengths)
        doc_freq: Counter[str] = Counter()
        for tf in self.term_freqs:
            doc_freq.update(tf.keys())
        n = len(self.pids)
        # IDF kiểu Lucene (luôn dương), tránh điểm âm với từ xuất hiện ở hơn nửa kho.
        self.idf = {term: math.log(1 + (n - df + 0.5) / (df + 0.5)) for term, df in doc_freq.items()}

    def scores(self, question: str) -> dict[str, float]:
        terms = [t for t in tokenize(question, self.max_ngram) if t in self.idf]
        out: dict[str, float] = {}
        for pid, tf, length in zip(self.pids, self.term_freqs, self.lengths):
            norm = self.k1 * (1 - self.b + self.b * length / self.avg_length)
            score = 0.0
            for term in terms:
                f = tf.get(term)
                if f:
                    score += self.idf[term] * f * (self.k1 + 1) / (f + norm)
            if score > 0:
                out[pid] = score
        return out

    def retrieve(self, question: str, k: int) -> list[tuple[str, float]]:
        return top_k(self.scores(question), k)
