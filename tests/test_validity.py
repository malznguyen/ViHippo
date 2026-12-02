from types import SimpleNamespace

import pytest

from vihippo.validity import ValidityRetriever, apply_validity


def test_modes_and_inherit():
    def p(status, successor=None):
        return SimpleNamespace(status=status, superseded_by=successor)

    corpus = SimpleNamespace(passages={"old": p("amended", "new"), "new": p("valid"),
                                       "expired": p("doc_expired"), "future": p("not_yet")})
    ranked = [("old", 8.0), ("expired", 7.0), ("new", 3.0), ("future", 2.0)]
    assert apply_validity(ranked, corpus, "off") == ranked
    assert apply_validity(ranked, corpus, "penalty") == [
        ("expired", 7.0), ("old", 4.0), ("new", 3.0), ("future", 2.0)]
    assert [x[0] for x in apply_validity(ranked, corpus, "demote")] == ["new", "old", "expired", "future"]
    assert apply_validity(ranked, corpus, "filter") == [("new", 3.0)]
    assert apply_validity(ranked, corpus, "penalty", inherit=True)[0] == ("new", 8.0)
    with pytest.raises(ValueError):
        apply_validity(ranked, corpus, "bad")

    class Base:
        def retrieve(self, question, k):
            return ranked[:k]

    assert ValidityRetriever(Base(), corpus, "filter").retrieve("q", 1) == [("new", 3.0)]


def test_as_of_and_historical_modes_use_shared_temporal_status():
    from datetime import date
    from pathlib import Path

    from vihippo.corpus import load_corpus
    from vihippo.temporal import TimeScope

    corpus = load_corpus(Path(__file__).parent / "fixtures" / "relations", reference_date="2026-06-01")
    old = "1/QĐ-ĐHXYZ#Đ1.K1"
    new = "2/QĐ-ĐHXYZ#Đ1.K1"
    ranked = [(old, 10.0), (new, 5.0)]
    assert apply_validity(ranked, corpus, "demote")[0][0] == new
    earlier = TimeScope("as_of", date(2024, 6, 1), "2024")
    assert apply_validity(ranked, corpus, "demote", time_scope=earlier)[0][0] == old
    assert apply_validity(ranked, corpus, "filter", time_scope=earlier) == [(old, 10.0)]
    assert apply_validity(ranked, corpus, "off", time_scope=earlier) == ranked
    historic = TimeScope("historical")
    assert apply_validity(ranked, corpus, "penalty", time_scope=historic) == ranked
    assert apply_validity(ranked, corpus, "filter", time_scope=historic) == ranked
    future = "3/QĐ-ĐHXYZ#Đ1.K1"
    earlier_corpus = load_corpus(Path(__file__).parent / "fixtures" / "relations", reference_date="2025-06-01")
    assert apply_validity([(old, 10), (future, 9)], earlier_corpus, "demote", time_scope=historic) == [(old, 10)]


def test_hybrid_wrapper_detects_same_scope():
    from pathlib import Path

    from vihippo.corpus import load_corpus

    corpus = load_corpus(Path(__file__).parent / "fixtures" / "relations", reference_date="2026-06-01")
    old, new = "1/QĐ-ĐHXYZ#Đ1.K1", "2/QĐ-ĐHXYZ#Đ1.K1"

    class Base:
        def retrieve(self, question, k):
            return [(old, 10), (new, 5)]

    wrapper = ValidityRetriever(Base(), corpus, "demote")
    assert wrapper.retrieve("Trước ngày 01/01/2025 quy định thế nào?", 1)[0][0] == old
    assert wrapper.retrieve("Quy định hiện hành thế nào?", 1)[0][0] == new
