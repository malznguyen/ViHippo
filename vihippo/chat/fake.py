"""Backend giả tất định: không mạng, trả đoạn thật từ kho."""
from __future__ import annotations

import time
from datetime import datetime, timezone

from .errors import ChatError
from .library import Library

# Cụm kích hoạt từng trường hợp khi kiểm thử UI. Không gọi Azure.
TRIGGER_REFUSE = "giả lập: từ chối"
TRIGGER_AMENDED = "giả lập: sửa đổi"
TRIGGER_ERROR = "giả lập: lỗi"
TRIGGER_SLOW = "giả lập: chậm"


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class FakeService:
    fake = True

    def __init__(self, library: Library):
        self.library = library
        self.engine_state = "ready"

    def close(self) -> None:
        return None

    def begin_indexing(self) -> None:
        self.engine_state = "indexing"

    def release_indexing(self) -> None:
        if self.engine_state == "indexing":
            self.engine_state = "ready"

    def status(self) -> dict:
        return {
            "engine": self.engine_state,
            "reference_date": self.library.ref_date,
            "document_count": self.library.document_count(),
            "fake": True,
        }

    def answer(self, question: str, history: list[tuple[str, str]], on_stage, school: str | None = None) -> dict:
        folded = question.casefold()
        slow = TRIGGER_SLOW in folded
        follow_up = bool(history)
        standalone = None
        if follow_up:
            on_stage("rewriting")
            if slow:
                time.sleep(0.8)
            standalone = self._rewrite(question, history)
        on_stage("retrieving")
        if slow:
            time.sleep(0.8)
        if TRIGGER_ERROR in folded:
            raise ChatError("Không trả lời được lúc này. Hãy thử lại.")
        passages = self._pick(standalone or question, folded, school)
        on_stage("answering")
        if slow:
            time.sleep(0.8)
        sources = []
        cited_ns = []
        refuse = TRIGGER_REFUSE in folded
        for i, passage in enumerate(passages, 1):
            cited = (not refuse) and i == 1
            if cited:
                cited_ns.append(i)
            snap = self.library.source_snapshot(passage.pid, i, cited)
            if snap:
                sources.append(snap)
        if refuse:
            content = "Không đủ căn cứ trong kho văn bản"
            explanation = "Các đoạn gần nhất không chứa thông tin để trả lời câu hỏi này."
        elif TRIGGER_AMENDED in folded and sources:
            content = sources[0]["text"][:240]
            explanation = "Đoạn được nêu đã bị sửa đổi; xem trạng thái hiệu lực bên dưới."
        else:
            content = (sources[0]["text"][:240] if sources else "Không có đoạn phù hợp.")
            explanation = "Câu trả lời giả lập lấy từ đoạn thật trong kho để kiểm tra trích dẫn."
        return {
            "role": "assistant",
            "content": content,
            "refused": refuse,
            "explanation": explanation,
            "standalone_question": standalone,
            "sources": sources,
            "time_scope": {"kind": "current", "as_of": None},
            "school": school,
            "created_at": _now(),
        }

    def _rewrite(self, question: str, history: list[tuple[str, str]]) -> str:
        last_q, _ = history[-1]
        stripped = question.strip()
        if len(stripped) >= 40 or any(ch.isdigit() for ch in stripped):
            return stripped
        return f"{last_q} {stripped}".strip()

    def _pick(self, question: str, folded: str, school: str | None = None):
        if TRIGGER_AMENDED in folded:
            amended = self.library.first_amended(school)
            rest = [p for p in self.library.search_passages(question, 5, school) if amended is None or p.pid != amended.pid]
            picked = ([amended] if amended else []) + rest
            return picked[:5]
        return self.library.search_passages(question, 5, school)
