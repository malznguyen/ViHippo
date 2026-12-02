from datetime import date

import pytest

from vihippo.temporal import detect_time_scope


@pytest.mark.parametrize(("text", "expected"), [
    ("trước ngày 01/04/2025", date(2025, 3, 31)),
    ("trước ngày 1 tháng 4 năm 2025", date(2025, 3, 31)),
    ("vào ngày 5/3/2020", date(2020, 3, 5)),
    ("tại ngày 05-03-2020", date(2020, 3, 5)),
    ("tại thời điểm ngày 5/3/2020", date(2020, 3, 5)),
    ("tháng 3/2020", date(2020, 3, 1)),
    ("năm 2020", date(2020, 1, 1)),
    ("năm học 2020–2021", date(2020, 9, 1)),
])
def test_explicit_time_scope(text, expected):
    scope = detect_time_scope(text)
    assert scope.kind == "as_of"
    assert scope.as_of == expected
    assert scope.evidence


@pytest.mark.parametrize("text", ["trước khi sửa đổi", "trước khi được thay thế", "ban đầu", "bản cũ",
                                  "trước đây", "theo quy định cũ"])
def test_historical_scope(text):
    assert detect_time_scope(text).kind == "historical"


@pytest.mark.parametrize("text", ["nộp trước ngày họp hội đồng 15 ngày",
                                  "Hồ sơ bảo vệ đợt tháng 1/2027 nộp khi nào?", "Quy định hiện hành là gì?"])
def test_relative_deadlines_and_event_names_are_not_effective_dates(text):
    assert detect_time_scope(text).kind == "current"
