"""Bộ câu hỏi ViAdmin-MHQA (JSONL, mỗi dòng một câu).

    {"id": "q001", "question": "...", "answers": ["15 ngày làm việc"],
     "gold_pids": ["245/QĐ-ĐHABC#Đ1.K1", "58/TB-ĐHABC#M3"],
     "source": "graph", "hops": 2, "qtype": "amended"}

- `source`: "graph" (sinh bán tự động từ đồ thị tham chiếu riêng) hoặc "manual" (50 câu tự viết).
  Kết quả báo cáo riêng từng nhóm để phát hiện thiên lệch (giải trình, Câu hỏi 1).
- `gold_pids` theo định dạng pid của `vihippo.corpus` (`<doc_id>#Đ<điều>.K<khoản>` hoặc `#M<mục>`).
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

SOURCES = ("graph", "manual")


@dataclass(frozen=True)
class Question:
    id: str
    question: str
    answers: list[str]
    gold_pids: list[str]
    source: str
    hops: int | None = None
    qtype: str | None = None
    split: str | None = None
    extra: dict = field(default_factory=dict)


def parse_question(row: dict) -> Question:
    missing = [key for key in ("id", "question", "answers", "gold_pids", "source") if key not in row]
    if missing:
        raise ValueError(f"question {row.get('id', '?')}: missing {', '.join(missing)}")
    if row["source"] not in SOURCES:
        raise ValueError(f"question {row['id']}: source must be one of {SOURCES}, got {row['source']!r}")
    if row.get("split") not in (None, "dev", "test"):
        raise ValueError(f"question {row['id']}: split must be dev or test")
    if not row["gold_pids"] and row.get("qtype") != "unanswerable":
        raise ValueError(f"question {row['id']}: gold_pids is empty")
    if not row["answers"] and row.get("qtype") != "unanswerable":
        raise ValueError(f"question {row['id']}: answers is empty")
    known = {"id", "question", "answers", "gold_pids", "source", "hops", "qtype", "split"}
    return Question(
        id=str(row["id"]),
        question=row["question"],
        answers=list(row["answers"]),
        gold_pids=list(row["gold_pids"]),
        source=row["source"],
        hops=row.get("hops"),
        qtype=row.get("qtype"),
        split=row.get("split"),
        extra={k: v for k, v in row.items() if k not in known},
    )


def load_questions(path: Path) -> list[Question]:
    questions = []
    seen = set()
    with Path(path).open(encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, start=1):
            if not line.strip():
                continue
            try:
                q = parse_question(json.loads(line))
            except (json.JSONDecodeError, ValueError) as err:
                raise ValueError(f"{path}:{line_no}: {err}") from err
            if q.id in seen:
                raise ValueError(f"{path}:{line_no}: duplicate id {q.id}")
            seen.add(q.id)
            questions.append(q)
    return questions


def unknown_gold(questions: list[Question], pids: set[str]) -> dict[str, list[str]]:
    """Các gold pid không có trong kho, theo id câu hỏi (rỗng = bộ câu hỏi khớp kho)."""
    out = {}
    for q in questions:
        bad = [pid for pid in q.gold_pids if pid not in pids]
        if bad:
            out[q.id] = bad
    return out
