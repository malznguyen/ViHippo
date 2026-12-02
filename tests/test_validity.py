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
