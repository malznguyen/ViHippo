from pathlib import Path

from vihippo.corpus import load_corpus

FIXTURES = Path(__file__).parent / "fixtures" / "relations"


def test_relations_and_effective_dates():
    before = load_corpus(FIXTURES, reference_date="2024-01-01")
    later = load_corpus(FIXTURES, reference_date="2025-06-01")
    after = load_corpus(FIXTURES, reference_date="2026-06-01")
    old = "1/QĐ-ĐHXYZ"
    new = "2/QĐ-ĐHXYZ"
    assert before.passages[f"{old}#Đ1.K1"].status == "valid"
    assert before.docs[new].status == "not_yet"
    assert later.passages[f"{old}#Đ1.K1"].status == "repealed"
    assert later.passages[f"{old}#Đ1.K2"].status == "valid"
    assert later.docs["4/QĐ-ĐHXYZ"].status == "expired"
    assert after.docs[old].status == "expired"
    assert after.passages[f"{old}#Đ1.K2"].status == "doc_expired"
    relations = [r for r in later.relations if r.kind in {"bai_bo", "bo_sung", "thay_the"}
                 and r.src_doc in {new, "3/QĐ-ĐHXYZ"}]
    assert [(r.kind, r.src_pid, r.dst_pid) for r in relations] == [
        ("bai_bo", f"{new}#Đ1.K1", f"{old}#Đ1.K1"),
        ("bo_sung", f"{new}#Đ1.K2", None),
        ("bo_sung", f"{new}#Đ1.K3", None),
        ("thay_the", "3/QĐ-ĐHXYZ#Đ1.K1", None),
    ]


def test_legal_targets_and_attached_documents():
    corpus = load_corpus(FIXTURES, reference_date="2025-06-01")
    def old(n):
        return f"{n}/QĐ-ĐHXYZ"

    def attached(n):
        return f"Quy chế|Đào tạo số {n}"
    assert corpus.docs[old(5)].status == "expired"
    assert corpus.docs[attached(5)].status == "expired"
    assert old(5) in corpus.docs[attached(5)].status_note
    assert corpus.docs[old(6)].status == "valid"
    assert corpus.passages[f"{old(6)}#Đ2.K1"].status == "repealed"
    assert corpus.passages[f"{old(6)}#Đ2.K2"].status == "repealed"
    assert corpus.passages[f"{old(8)}#Đ2.K2"].status == "repealed"
    assert corpus.docs[old(8)].status == "valid"
    assert corpus.docs[old(7)].status == "expired"
    assert corpus.docs[attached(7)].status == "expired"
    assert corpus.docs[old(9)].status == "expired"
    assert corpus.docs[attached(9)].status == "expired"
    actions = [r for r in corpus.relations if r.src_doc == old(10)]
    assert not any(r.kind == "bo_sung" for r in actions)
    assert any(r.kind == "sua_doi" and r.dst_pid == f"{attached(8)}#Đ1.K1" for r in actions)
    assert corpus.passages[f"{attached(8)}#Đ1.K1"].status == "amended"
    early = load_corpus(FIXTURES, reference_date="2024-06-01")
    assert early.docs[old(5)].status == "valid"
    assert early.docs[attached(5)].status == "valid"
    assert early.passages[f"{old(6)}#Đ2.K1"].status == "valid"
