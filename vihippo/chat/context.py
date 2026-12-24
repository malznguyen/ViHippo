"""Dựng các nguồn đưa cho AI từ bảng xếp hạng đoạn.

Kho cắt văn bản theo khoản, nên lấy thẳng 5 đoạn đầu dễ thiếu ý khi một điều có nhiều khoản. Ở đây mỗi nguồn là
trọn một điều: trúng một khoản thì đưa luôn các khoản còn lại của điều đó.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .library import Library, fold

MAX_SOURCES = 5
MAX_ARTICLE_CHARS = 6000
SAME_ARTICLE = 0.7  # tỉ lệ cụm 3 từ của bản ngắn hơn có mặt trong bản kia
RE_CLAUSE = re.compile(r", Khoản \S+$")
STATUS_TEXT = {
    "amended": "đã sửa đổi",
    "repealed": "đã bị bãi bỏ hoặc thay thế",
    "doc_expired": "hết hiệu lực",
    "expired": "hết hiệu lực",
    "not_yet": "chưa có hiệu lực",
}


@dataclass
class _Article:
    best: object  # đoạn xếp hạng cao nhất, là chỗ mở ra khi bấm vào nguồn
    members: list  # mọi đoạn của điều, theo thứ tự trong văn bản
    hits: set[str]


def build_sources(library: Library, ranking, statuses: dict, school: str | None = None) -> tuple[list[dict], list[dict]]:
    """Trả (đoạn cho AI, nguồn cho giao diện), cùng thứ tự và cùng số thứ tự."""
    def status_of(passage) -> str:
        return statuses.get(passage.pid) or passage.status

    passages, sources = [], []
    for n, article in enumerate(_pick(library, ranking, status_of, school), 1):
        best = article.best
        shown = _fit(article)
        status = _status([status_of(p) for p in shown], status_of(best))
        text, content, citation, locator = _render(library, article, shown, status_of)
        passages.append({
            "pid": best.pid,
            "citation": citation,
            "content": content,
            "status": status,
            "status_note": best.status_note,
            "superseded_note": best.superseded_note,
        })
        source = library.source_snapshot(best.pid, n, False, status=status)
        sources.append({**source, "citation": citation, "locator": locator, "text": text})
    return passages, sources


def _pick(library: Library, ranking, status_of, school: str | None) -> list[_Article]:
    corpus = library.corpus()
    found: dict[tuple, _Article] = {}
    dropped: set[tuple] = set()
    for item in ranking:
        passage = library.passage(item[0] if isinstance(item, tuple) else item)
        if passage is None or not library.in_school(passage.pid, school):
            continue
        key = (passage.doc_id, passage.dieu) if passage.unit == "Khoản" and passage.dieu is not None else (passage.pid,)
        if key in found:
            found[key].hits.add(passage.pid)
            continue
        if key in dropped:
            continue
        if len(found) == MAX_SOURCES:
            break
        members = [passage]
        if len(key) == 2:
            siblings = (corpus.passages[pid] for pid in corpus.docs[passage.doc_id].passages)
            members = [p for p in siblings if p.unit == "Khoản" and p.dieu == passage.dieu]
        article = _Article(passage, members, {passage.pid})
        twin = next((k for k, other in found.items() if _same_article(library, article, other, status_of)), None)
        if twin is None:
            found[key] = article
        elif _issued(library, passage) > _issued(library, found[twin].best):
            # Bản mới hơn thế chỗ bản cũ, giữ nguyên thứ hạng.
            found = {(key if k == twin else k): (article if k == twin else v) for k, v in found.items()}
            dropped.add(twin)
        else:
            dropped.add(key)
    return list(found.values())


def _issued(library: Library, passage) -> str:
    return library.corpus().docs[passage.doc_id].ngay_ban_hanh or ""


def _same_article(library: Library, a: _Article, b: _Article, status_of) -> bool:
    """Cùng một điều ở hai bản của một văn bản, ví dụ bản gốc và bản hợp nhất."""
    x, y = a.best, b.best
    docs, schools = library.corpus().docs, library.doc_schools()
    if x.dieu is None or x.dieu != y.dieu or x.doc_id == y.doc_id or status_of(x) != status_of(y):
        return False
    if schools.get(x.doc_id) != schools.get(y.doc_id) or library.doc_units().get(x.doc_id) != library.doc_units().get(y.doc_id):
        return False
    if (docs[x.doc_id].loai, fold(docs[x.doc_id].trich_yeu)) != (docs[y.doc_id].loai, fold(docs[y.doc_id].trich_yeu)):
        return False
    left, right = _shingles(a.members), _shingles(b.members)
    return bool(left and right) and len(left & right) / min(len(left), len(right)) >= SAME_ARTICLE


def _shingles(members) -> set[tuple]:
    out = set()
    for passage in members:
        words = re.findall(r"\w+", fold(passage.text))
        out.update(zip(words, words[1:], words[2:]))
    return out


def _fit(article: _Article) -> list:
    """Cả điều nếu vừa; điều quá dài thì giữ các khoản tìm trúng rồi thêm khoản gần nhất."""
    members = article.members
    if sum(len(p.text) for p in members) <= MAX_ARTICLE_CHARS:
        return members
    center = next(i for i, p in enumerate(members) if p.pid == article.best.pid)
    order = sorted(range(len(members)), key=lambda i: (i != center, members[i].pid not in article.hits, abs(i - center)))
    chosen, used = set(), 0
    for i in order:
        size = len(members[i].text)
        if chosen and used + size > MAX_ARTICLE_CHARS:
            continue
        chosen.add(i)
        used += size
    return [members[i] for i in sorted(chosen)]


def _status(statuses: list[str], best: str) -> str:
    if len(set(statuses)) == 1:
        return statuses[0]
    return "amended" if {"amended", "repealed"} & set(statuses) else best


def _render(library: Library, article: _Article, shown: list, status_of) -> tuple[str, str, str, str]:
    best = article.best
    scope = library.scope_label(best.doc_id)
    prefix = f"Áp dụng cho: {scope}\n" if scope else ""

    def note(passage) -> str:
        label = STATUS_TEXT.get(status_of(passage))
        if not label:
            return ""
        detail = passage.superseded_note or passage.status_note
        return f" ({label}: {detail})" if detail else f" ({label})"

    if len(article.members) == 1:
        extra = note(best)
        content = prefix + (f"Trạng thái{extra}\n" if extra else "") + best.content
        return best.text, content, best.citation, library.locator(best)
    lines = [f"Khoản {p.khoan}{note(p)}: {p.text}" for p in shown]
    missing = len(article.members) - len(shown)
    if missing:
        lines.append(f"(Điều này còn {missing} khoản khác không đưa vào đây vì quá dài.)")
    text = "\n".join(lines)
    head = best.content.split(f" – Khoản {best.khoan}: ", 1)[0]
    return text, f"{prefix}{head}\n{text}", RE_CLAUSE.sub("", best.citation), f"Điều {best.dieu}"
