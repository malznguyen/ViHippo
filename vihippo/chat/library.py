"""Danh sách và chi tiết văn bản. Đọc kho thật, không cần engine."""
from __future__ import annotations

import threading
import unicodedata
from collections import Counter
from pathlib import Path

from vihippo.corpus import RELATION_LABELS, Corpus, load_corpus

from .paths import corpus_dir, reference_date
from .schools import STATE, UNKNOWN, member_of, school_of


def fold(text: str) -> str:
    text = unicodedata.normalize("NFC", text or "").casefold().replace("đ", "d")
    decomposed = unicodedata.normalize("NFD", text)
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


def passage_label(passage) -> str:
    if passage.unit == "Khoản":
        return f"Điều {passage.dieu}, Khoản {passage.khoan}"
    if passage.unit == "Điều":
        return f"Điều {passage.dieu}"
    return f"Mục {passage.khoan}"


class Library:
    def __init__(self, corpus_path: Path | None = None, ref_date: str | None = None):
        self._pinned_corpus = corpus_path is not None
        self.corpus_path = Path(corpus_path) if corpus_path else corpus_dir()
        self.ref_date = ref_date or reference_date()
        self._lock = threading.Lock()
        self._corpus: Corpus | None = None
        self._schools: tuple[Corpus, dict[str, str], dict[str, str | None]] | None = None

    def corpus(self) -> Corpus:
        with self._lock:
            if self._corpus is None:
                self._corpus = load_corpus(self.corpus_path, reference_date=self.ref_date)
            return self._corpus

    def reload(self) -> None:
        with self._lock:
            if self.corpus_path is None or not getattr(self, "_pinned_corpus", False):
                self.corpus_path = corpus_dir()
            self._corpus = None

    def doc_schools(self) -> dict[str, str]:
        """Trường của từng văn bản trong kho hiện tại."""
        return self._school_maps()[0]

    def doc_units(self) -> dict[str, str | None]:
        """Trường thành viên của từng văn bản, None khi do cả đại học ban hành."""
        return self._school_maps()[1]

    def scope_label(self, doc_id: str) -> str:
        """Nơi văn bản áp dụng, ví dụ "Trường Đại học Nông Lâm, Đại học Huế". Rỗng khi không rõ."""
        school = self.doc_schools().get(doc_id, UNKNOWN)
        if school in {STATE, UNKNOWN}:
            return ""
        unit = self.doc_units().get(doc_id)
        return f"{unit}, {school}" if unit else school

    @staticmethod
    def locator(passage) -> str:
        return passage_label(passage)

    def _school_maps(self) -> tuple[dict[str, str], dict[str, str | None]]:
        corpus = self.corpus()
        cached = self._schools
        if cached is None or cached[0] is not corpus:
            docs = [doc for doc in corpus.docs.values() if not doc.external]
            cached = (corpus, {doc.doc_id: school_of(doc.raw) for doc in docs}, {doc.doc_id: member_of(doc.raw) for doc in docs})
            self._schools = cached
        return cached[1], cached[2]

    def list_schools(self) -> list[dict]:
        """Các trường chọn được, nhiều văn bản trước. Văn bản nhà nước áp dụng cho mọi trường nên không là một lựa chọn."""
        counts = Counter(self.doc_schools().values())
        counts.pop(STATE, None)
        names = sorted(counts, key=lambda name: (name == UNKNOWN, -counts[name], name))
        return [{"name": name, "count": counts[name]} for name in names]

    def in_school(self, pid: str, school: str | None) -> bool:
        passage = self.corpus().passages.get(pid)
        if passage is None:
            return False
        return not school or self.doc_schools().get(passage.doc_id) in {school, STATE}

    def document_count(self) -> int:
        return sum(1 for doc in self.corpus().docs.values() if not doc.external)

    def list_documents(self, q: str = "", status: str = "", source: str = "", school: str = "") -> list[dict]:
        corpus = self.corpus()
        schools = self.doc_schools()
        needle = fold(q)
        items = []
        for doc in corpus.docs.values():
            if doc.external:
                continue
            src = "upload" if doc.file and doc.file.startswith("upload-") else "corpus"
            if source and src != source:
                continue
            if status and doc.status != status:
                continue
            if school and schools[doc.doc_id] != school:
                continue
            hay = fold(" ".join(part for part in (doc.so or "", doc.short, doc.trich_yeu, doc.doc_id) if part))
            if needle and needle not in hay:
                continue
            items.append(self._summary(doc, src, schools[doc.doc_id]))
        items.sort(key=lambda item: (item["ngay_ban_hanh"] or "", item["short"]), reverse=True)
        return items

    def get_document(self, doc_id: str) -> dict | None:
        corpus = self.corpus()
        doc = corpus.docs.get(doc_id)
        if doc is None or doc.external:
            return None
        src = "upload" if doc.file and doc.file.startswith("upload-") else "corpus"
        passages = []
        for pid in doc.passages:
            passage = corpus.passages[pid]
            passages.append({
                "pid": passage.pid,
                "label": passage_label(passage),
                "citation": passage.citation,
                "dieu": passage.dieu,
                "khoan": passage.khoan,
                "unit": passage.unit,
                "text": passage.text,
                "dieu_title": passage.dieu_title,
                "char_start": passage.char_start,
                "char_end": passage.char_end,
                "status": passage.status,
                "status_note": passage.status_note,
                "superseded_by": passage.superseded_by,
            })
        relations = []
        for rel in corpus.relations:
            if rel.src_doc == doc_id:
                other = corpus.docs.get(rel.dst_doc)
                relations.append(self._relation(rel, "out", other, rel.dst_doc, rel.dst_pid))
            elif rel.dst_doc == doc_id:
                other = corpus.docs.get(rel.src_doc)
                relations.append(self._relation(rel, "in", other, rel.src_doc, rel.src_pid))
        return {
            **self._summary(doc, src, self.doc_schools()[doc_id]),
            "unit": self.doc_units()[doc_id],
            "loai": doc.loai,
            "hieu_luc": doc.hieu_luc,
            "het_hieu_luc": doc.het_hieu_luc,
            "status_note": doc.status_note,
            "kem_theo": doc.kem_theo,
            "raw": doc.raw,
            "passages": passages,
            "relations": relations,
            "reference_date": corpus.reference_date,
        }

    def passage(self, pid: str):
        return self.corpus().passages.get(pid)

    def source_snapshot(self, pid: str, n: int, cited: bool, status: str | None = None) -> dict | None:
        corpus = self.corpus()
        passage = corpus.passages.get(pid)
        if passage is None:
            return None
        doc = corpus.docs.get(passage.doc_id)
        return {
            "n": n,
            "cited": cited,
            "pid": passage.pid,
            "doc_id": passage.doc_id,
            "citation": passage.citation,
            "locator": passage_label(passage),
            "doc_title": doc.short if doc else passage.doc_id,
            "unit": self.doc_units().get(passage.doc_id),
            "text": passage.text,
            "status": status or passage.status,
            "status_note": passage.status_note,
            "superseded_by": passage.superseded_by,
        }

    def search_passages(self, question: str, limit: int = 5, school: str | None = None) -> list:
        corpus = self.corpus()
        tokens = [tok for tok in fold(question).split() if len(tok) > 1]
        scored = []
        for passage in corpus.passages.values():
            doc = corpus.docs.get(passage.doc_id)
            if doc is None or doc.external or not self.in_school(passage.pid, school):
                continue
            hay = fold(passage.content + " " + passage.citation)
            score = sum(hay.count(tok) for tok in tokens) if tokens else 0
            scored.append((score, passage.pid, passage))
        scored.sort(key=lambda item: (-item[0], item[1]))
        picked = [item[2] for item in scored[:limit]]
        if len(picked) < limit:
            for passage in corpus.passages.values():
                if passage not in picked and self.in_school(passage.pid, school):
                    picked.append(passage)
                if len(picked) >= limit:
                    break
        return picked[:limit]

    def first_amended(self, school: str | None = None):
        for passage in self.corpus().passages.values():
            if passage.status == "amended" and self.in_school(passage.pid, school):
                return passage
        return None

    @staticmethod
    def _summary(doc, source: str, school: str) -> dict:
        return {
            "id": doc.doc_id,
            "so": doc.so,
            "short": doc.short,
            "trich_yeu": doc.trich_yeu,
            "ngay_ban_hanh": doc.ngay_ban_hanh,
            "status": doc.status,
            "source": source,
            "school": school,
        }

    @staticmethod
    def _relation(rel, direction: str, other, other_id: str, other_pid: str | None) -> dict:
        return {
            "kind": rel.kind,
            "label": RELATION_LABELS.get(rel.kind, rel.kind),
            "direction": direction,
            "doc_id": other_id,
            "pid": other_pid,
            "short": other.short if other else other_id,
            "external": bool(other.external) if other else True,
            "evidence": rel.evidence,
        }
