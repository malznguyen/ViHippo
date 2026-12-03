"""Chuẩn hoá thực thể và nhận diện tham chiếu văn bản bằng quy tắc."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

DOC_TYPES = {
    "QUYẾT ĐỊNH": "QĐ", "QUY CHẾ": "Quy chế", "QUY ĐỊNH": "Quy định", "THÔNG BÁO": "TB",
    "HƯỚNG DẪN": "HD", "KẾ HOẠCH": "KH", "CÔNG VĂN": "CV", "THÔNG TƯ": "Thông tư",
    "NGHỊ ĐỊNH": "NĐ-CP", "NGHỊ QUYẾT": "Nghị quyết",
}
_NUMBER = re.compile(r"\b\d+(?:/\d{4})?/[\wĐđ-]+(?:/[\wĐđ-]+)*", re.UNICODE)
_DATE = re.compile(r"\b(?:ngày\s+)?(\d{1,2})(?:\s*/\s*|\s*-\s*|\s+tháng\s+)(\d{1,2})"
                   r"(?:\s*/\s*|\s*-\s*|\s+năm\s+)(\d{4})\b", re.IGNORECASE)
_LOC1 = re.compile(r"\bkhoản\s+(\d+)\s+điều\s+(\d+)\b", re.IGNORECASE)
_LOC2 = re.compile(r"\bđiều\s+(\d+)(?:\s+khoản\s+(\d+))?\b", re.IGNORECASE)
_TYPES = "|".join(sorted((re.escape(v) for pair in DOC_TYPES.items() for v in pair), key=len, reverse=True))
_PREFIX = re.compile(rf"\b(?:{_TYPES}|TT)\s+(?:số\s+)?(?=\d+(?:/\d{{4}})?/)", re.IGNORECASE)


def normalize(text: str, corpus=None) -> str:
    text = unicodedata.normalize("NFC", text).translate(str.maketrans("–—−‘’“”", "---''\"\""))
    text = " ".join(text.split())
    if corpus:
        canonical = [d.short for d in corpus.docs.values() if (not d.so or d.so_inherited) and text.casefold() in {
            d.short.casefold(), _PREFIX.sub("", d.short).casefold()
        }]
        if len(canonical) == 1:
            return canonical[0]
    text = _DATE.sub(lambda m: f"{int(m[1]):02d}/{int(m[2]):02d}/{m[3]}", text)
    text = _LOC1.sub(lambda m: f"Điều {int(m[2])} Khoản {int(m[1])}", text)
    text = _LOC2.sub(lambda m: f"Điều {int(m[1])}" + (f" Khoản {int(m[2])}" if m[2] else ""), text)
    text = _PREFIX.sub("", text)
    text = _NUMBER.sub(lambda m: m[0].upper(), text)
    text = re.sub(r"(?<![\w/])0+(\d+)(?=\s+(?:thành\s+viên|người|ngày|tháng|năm|lần|bản)\b)",
                  lambda m: str(int(m[1])), text, flags=re.IGNORECASE)
    if corpus:
        matches = [d for d in corpus.docs.values() if (not d.so or d.so_inherited) and
                   text.casefold() == f"{d.loai} {d.trich_yeu}".casefold()]
        if len(matches) == 1:
            return matches[0].short
    return text


@dataclass(frozen=True)
class DocRef:
    doc_id: str
    dieu: int | None = None
    khoan: int | None = None


def find_doc_refs(question: str, corpus) -> list[DocRef]:
    question = normalize(question)
    refs = []
    matches = []
    for doc in corpus.docs.values():
        if doc.so and not doc.so_inherited:
            needle = normalize(doc.so)
            for m in re.finditer(rf"(?<![\w/]){re.escape(needle)}(?![\w/])", question, re.IGNORECASE):
                matches.append((m.start(), m.end(), doc.doc_id))
        elif not doc.external:
            needle = normalize(f"{doc.loai} {doc.trich_yeu}")
            peers = [d for d in corpus.docs.values() if (not d.so or d.so_inherited) and not d.external and
                     normalize(f"{d.loai} {d.trich_yeu}").casefold() == needle.casefold()]
            if len(peers) == 1:
                for m in re.finditer(re.escape(needle), question, re.IGNORECASE):
                    matches.append((m.start(), m.end(), doc.doc_id))
    locations = list(_LOC2.finditer(question))
    for start, end, doc_id in sorted(matches):
        candidates = [m for m in locations if not any(
            a != start and a > min(start, m.start()) and a < max(end, m.end()) for a, _, _ in matches)]
        loc = min(candidates, key=lambda m: min(abs(m.end() - start), abs(end - m.start())), default=None)
        if loc and min(abs(loc.end() - start), abs(end - loc.start())) <= 20:
            ref = DocRef(doc_id, int(loc[1]), int(loc[2]) if loc[2] else None)
        else:
            ref = DocRef(doc_id)
        if ref not in refs:
            refs.append(ref)
    # "Quy chế ... ban hành kèm QĐ X, Điều ..." nói về quy chế, không phải QĐ.
    for issuing in list(refs):
        if issuing.dieu is None:
            continue
        issue_doc = corpus.docs[issuing.doc_id]
        if not issue_doc.so or issue_doc.so_inherited:
            continue
        issue_positions = [start for start, _, doc_id in matches if doc_id == issuing.doc_id]
        for attached in list(refs):
            attached_doc = corpus.docs[attached.doc_id]
            if attached.dieu is not None or attached_doc.kem_theo != issue_doc.so:
                continue
            for pos in issue_positions:
                ends = [end for _, end, doc_id in matches if doc_id == attached.doc_id and end <= pos]
                if ends and re.search(r"ban\s+hành\s+kèm(?:\s+theo)?", question[max(ends):pos], re.IGNORECASE):
                    refs[refs.index(attached)] = DocRef(attached.doc_id, issuing.dieu, issuing.khoan)
                    refs[refs.index(issuing)] = DocRef(issuing.doc_id)
                    break
            else:
                continue
            break
    return list(dict.fromkeys(refs))
