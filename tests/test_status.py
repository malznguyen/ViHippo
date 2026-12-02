from datetime import date
from pathlib import Path

from vihippo.corpus import load_corpus
from vihippo.status import document_status_at, status_at, statuses_at

FIXTURES = Path(__file__).parent / "fixtures" / "relations"


def test_status_at_does_not_depend_on_load_date():
    early = load_corpus(FIXTURES, reference_date="2024-01-01")
    late = load_corpus(FIXTURES, reference_date="2026-06-01")
    old = "1/QĐ-ĐHXYZ"
    p = f"{old}#Đ1.K1"
    for as_of, expected in ((date(2024, 1, 1), "valid"), (date(2025, 6, 1), "repealed"),
                            (date(2026, 6, 1), "doc_expired")):
        assert status_at(early, p, as_of) == status_at(late, p, as_of) == expected
    assert document_status_at(early, old, date(2025, 6, 1)) == "valid"
    assert document_status_at(early, old, date(2026, 6, 1)) == "expired"
    assert document_status_at(late, "2/QĐ-ĐHXYZ", date(2024, 1, 1)) == "not_yet"
    assert document_status_at(early, "Quy chế|Đào tạo số 5", date(2025, 6, 1)) == "expired"


def test_status_at_reference_date_matches_existing_statuses():
    for day in ("2024-01-01", "2025-06-01", "2026-06-01"):
        corpus = load_corpus(FIXTURES, reference_date=day)
        docs, passages = statuses_at(corpus, date.fromisoformat(day))
        assert docs == {key: doc.status for key, doc in corpus.docs.items()}
        assert passages == {key: p.status for key, p in corpus.passages.items()}


def test_as_of_matches_demo_current_status_and_chunk_mapping():
    from vihippo import config as C
    from vihippo.chunking import fixed_corpus

    corpus = load_corpus(C.DEMO_CORPUS_DIR, reference_date=C.REFERENCE_DATE)
    docs, passages = statuses_at(corpus, date.fromisoformat(C.REFERENCE_DATE))
    assert docs == {key: d.status for key, d in corpus.docs.items()}
    assert passages == {key: p.status for key, p in corpus.passages.items()}
    fixed = fixed_corpus(corpus, size=8)
    _, chunk_status = statuses_at(fixed, date.fromisoformat(C.REFERENCE_DATE))
    assert chunk_status == {key: p.status for key, p in fixed.passages.items()}
    gold = "Quy chế|Đào tạo trình độ thạc sĩ#Đ5.K2"
    assert status_at(corpus, gold, date(2025, 3, 31)) == "valid"
    assert status_at(corpus, gold, date(2025, 4, 1)) == "amended"
