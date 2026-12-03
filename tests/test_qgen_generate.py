from types import SimpleNamespace

from scripts.qgen.generate import validate_span


def test_span_must_be_verbatim_and_in_gold():
    c = SimpleNamespace(passages={"p": SimpleNamespace(content="Thời hạn là 03 năm.")})
    seed = {"qtype": "single", "pids": ["p"]}
    draft = {"answer_span": "03 năm", "answer_pid": "p", "gold_pids": ["p"], "answers": ["03 năm"]}
    assert validate_span(draft, seed, c) == ""
    draft["answer_span"] = "04 năm"
    assert "not verbatim" in validate_span(draft, seed, c)
    draft["gold_pids"] = []
    assert "gold_pids" in validate_span(draft, seed, c)


def test_unanswerable_requires_no_gold_or_span():
    c = SimpleNamespace(passages={})
    seed = {"qtype": "unanswerable", "pids": ["p"]}
    assert validate_span({"gold_pids": [], "answer_span": None, "answer_pid": None}, seed, c) == ""
    assert validate_span({"gold_pids": ["p"], "answer_span": "foo", "answer_pid": "p"}, seed, c)
