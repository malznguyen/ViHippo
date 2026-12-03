"""Tính trạng thái văn bản và đoạn tại một ngày, độc lập ngày tham chiếu khi nạp kho."""
from __future__ import annotations

from datetime import date


def statuses_at(corpus, as_of: date):
    """Tính trạng thái theo cùng quy tắc đang dùng khi nạp kho, ở mốc bất kỳ."""
    original = getattr(corpus, "original", corpus)
    docs = original.docs
    doc_status = {}
    for doc_id, doc in docs.items():
        if doc.hieu_luc and date.fromisoformat(doc.hieu_luc) > as_of:
            doc_status[doc_id] = "not_yet"
        elif doc.het_hieu_luc and date.fromisoformat(doc.het_hieu_luc) <= as_of:
            doc_status[doc_id] = "expired"
        else:
            doc_status[doc_id] = "valid"
    passage_status = {pid: "valid" for pid in original.passages}
    for relation in original.relations:
        source = docs[relation.src_doc]
        if (doc_status[relation.src_doc] == "not_yet" or not source.hieu_luc
                or date.fromisoformat(source.hieu_luc) > as_of):
            continue
        if relation.kind in ("thay_the", "bai_bo"):
            if relation.dst_pid and relation.dst_pid in passage_status:
                passage_status[relation.dst_pid] = "repealed"
            elif relation.dst_pid is None and not getattr(relation, "dst_loc", None):
                doc_status[relation.dst_doc] = "expired"
    by_so = {doc.so: doc.doc_id for doc in docs.values() if doc.so and not doc.so_inherited}
    for doc_id, doc in docs.items():
        issuing = by_so.get(doc.kem_theo) if doc.kem_theo else None
        if issuing and doc_status[issuing] == "expired":
            doc_status[doc_id] = "expired"
    for pid, passage in original.passages.items():
        if doc_status[passage.doc_id] == "expired":
            passage_status[pid] = "doc_expired"
        elif doc_status[passage.doc_id] == "not_yet":
            passage_status[pid] = "not_yet"
    for relation in original.relations:
        source = docs[relation.src_doc]
        if (relation.kind == "sua_doi" and relation.dst_pid in passage_status and source.hieu_luc
                and date.fromisoformat(source.hieu_luc) <= as_of and passage_status[relation.dst_pid] == "valid"):
            passage_status[relation.dst_pid] = "amended"
    if hasattr(corpus, "chunk_to_pids"):
        passage_status = {
            chunk: ("valid" if not pids or any(passage_status[pid] == "valid" for pid in pids)
                    else passage_status[pids[0]])
            for chunk, pids in corpus.chunk_to_pids.items()
        }
    return doc_status, passage_status


def status_at(corpus, pid: str, as_of: date) -> str:
    """Trạng thái đoạn tại ngày `as_of`."""
    return statuses_at(corpus, as_of)[1][pid]


def document_status_at(corpus, doc_id: str, as_of: date) -> str:
    """Trạng thái văn bản tại ngày `as_of`."""
    return statuses_at(corpus, as_of)[0][doc_id]
