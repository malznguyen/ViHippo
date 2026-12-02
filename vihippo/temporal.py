"""Nhận diện mốc hiệu lực trong câu hỏi bằng quy tắc, không gọi LLM."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal

from .normalize import normalize


@dataclass(frozen=True)
class TimeScope:
    kind: Literal["current", "as_of", "historical"]
    as_of: date | None = None
    evidence: str = ""


def detect_time_scope(question: str) -> TimeScope:
    """Tháng lấy ngày 1, năm lấy 01/01, năm học lấy 01/09 của năm đầu.

    "đợt tháng m/yyyy" được coi là tên đợt, không tự đặt mốc hiệu lực;
    các ngày tương đối như "trước ngày họp" là thời hạn, không phải mốc lịch.
    "trước ngày D" lấy ngày liền trước D; các mốc khác bao gồm ngày nêu ra.
    """
    text = normalize(question)
    day = r"(\d{1,2})/(\d{1,2})/(\d{4})"
    match = re.search(rf"\b(trước|vào|tại)(?:\s+thời\s+điểm)?(?:\s+ngày)?\s+{day}\b", text, re.IGNORECASE)
    if match:
        try:
            value = date(int(match[4]), int(match[3]), int(match[2]))
            if match[1].casefold() == "trước":
                value -= timedelta(days=1)
            return TimeScope("as_of", value, match.group())
        except (ValueError, OverflowError):
            pass
    year_school = re.search(r"\bnăm\s+học\s+(\d{4})\s*[-/]\s*(\d{4})\b", text, re.IGNORECASE)
    if year_school:
        first, last = map(int, year_school.groups())
        if 1 <= first <= 9999 and last == first + 1:
            return TimeScope("as_of", date(first, 9, 1), year_school.group())
    for month in re.finditer(r"\btháng\s+(\d{1,2})\s*/\s*(\d{4})\b", text, re.IGNORECASE):
        if re.search(r"\bđợt\s*$", text[:month.start()], re.IGNORECASE):
            continue
        try:
            return TimeScope("as_of", date(int(month[2]), int(month[1]), 1), month.group())
        except ValueError:
            continue
    year = re.search(r"\bnăm\s+(\d{4})\b", text, re.IGNORECASE)
    if year:
        try:
            return TimeScope("as_of", date(int(year[1]), 1, 1), year.group())
        except ValueError:
            pass
    historical = re.search(
        r"\b(?:trước\s+khi\s+(?:được\s+)?(?:sửa\s+đổi|thay\s+thế)|ban\s+đầu|bản\s+cũ|"
        r"trước\s+đây|theo\s+quy\s+định\s+cũ)\b", text, re.IGNORECASE,
    )
    if historical:
        return TimeScope("historical", evidence=historical.group())
    return TimeScope("current")
