"""Giao diện chung cho 5 phương pháp đối chứng và ViHippo."""
from __future__ import annotations

from typing import Protocol


class Retriever(Protocol):
    name: str

    def retrieve(self, question: str, k: int) -> list[tuple[str, float]]:
        """Trả tối đa `k` cặp (pid, điểm), điểm giảm dần."""
        ...


def top_k(scores: dict[str, float], k: int) -> list[tuple[str, float]]:
    """Sắp theo điểm giảm dần; hoà điểm thì theo pid để kết quả chạy lại giống hệt."""
    return sorted(scores.items(), key=lambda item: (-item[1], item[0]))[:k]
