"""Baseline khối cố định độ dài theo câu, bỏ qua cấu trúc Điều/Khoản."""
from __future__ import annotations

import copy
import re
import statistics

from . import config as C
from .corpus import Corpus, Passage, Relation

_SENTENCE_END = re.compile(r"[.;](?=\s)|:(?=[ \t]*(?:\r?\n|$))|\r?\n")


def sentence_spans(raw):
    """Trả khoảng ký tự của các câu/kết thúc dòng, không cắt giữa từ."""
    spans = []
    start = 0
    for match in _SENTENCE_END.finditer(raw):
        end = match.end()
        if re.search(r"\S", raw[start:end]):
            spans.append((start, end, len(raw[start:end].split())))
        start = end
    if re.search(r"\S", raw[start:]):
        spans.append((start, len(raw), len(raw[start:].split())))
    return spans


def sentence_chunks(raw, size, overlap):
    """Chọn ranh giới câu gần độ dài đích; phần chồng lấn gồm các câu nguyên vẹn."""
    sentences = sentence_spans(raw)
    start = 0
    while start < len(sentences):
        end = start
        count = 0
        while end < len(sentences):
            candidate = count + sentences[end][2]
            if end > start and abs(count - size) <= abs(candidate - size):
                break
            count = candidate
            end += 1
            if count >= size:
                break
        yield sentences[start][0], sentences[end - 1][1]
        if end == len(sentences):
            break
        target = count * overlap
        best_start, best_error, tail = end, target, 0
        for index in range(end - 1, start, -1):
            tail += sentences[index][2]
            if abs(tail - target) < best_error:
                best_start, best_error = index, abs(tail - target)
            if tail > target:
                break
        start = best_start


def fixed_corpus(corpus, size=None, overlap=None):
    size = size if size is not None else C.FIXED_CHUNK_SYLLABLES
    overlap = overlap if overlap is not None else C.FIXED_CHUNK_OVERLAP
    if size < 0 or not 0 <= overlap < 1:
        raise ValueError("invalid fixed chunk size or overlap")
    if not size:
        lengths = [len(p.text.split()) for p in corpus.passages.values() if p.text.split()]
        size = max(1, round(statistics.median(lengths))) if lengths else 1
    docs = copy.deepcopy(corpus.docs)
    chunks = {}
    chunk_to_pids = {}
    pid_to_chunks = {pid: [] for pid in corpus.passages}
    for doc_id, doc in docs.items():
        original_pids = list(doc.passages)
        doc.passages = []
        for number, (begin, end) in enumerate(sentence_chunks(doc.raw, size, overlap), 1):
            pids = [pid for pid in original_pids if corpus.passages[pid].char_start < end and
                    corpus.passages[pid].char_end > begin]
            chunk_id = f"{doc_id}#C{number:04d}"
            statuses = [corpus.passages[pid].status for pid in pids]
            status = "valid" if not statuses or "valid" in statuses else statuses[0]
            text = doc.raw[begin:end]
            chunk = Passage(chunk_id, doc_id, None, None, None, "Khối", text,
                            citation=f"{doc.short}, khối {number}", content=f"[{doc.short} – {doc.trich_yeu}] {text}",
                            status=status, status_note="; ".join(corpus.passages[p].status_note for p in pids
                                                                if corpus.passages[p].status_note),
                            char_start=begin, char_end=end)
            chunks[chunk_id] = chunk
            doc.passages.append(chunk_id)
            chunk_to_pids[chunk_id] = pids
            for pid in pids:
                pid_to_chunks[pid].append(chunk_id)
    relations = []
    for relation in corpus.relations:
        sources = pid_to_chunks.get(relation.src_pid, []) if relation.src_pid else [None]
        targets = pid_to_chunks.get(relation.dst_pid, []) if relation.dst_pid else [None]
        for src in sources:
            for dst in targets:
                relations.append(Relation(relation.kind, relation.src_doc, relation.dst_doc, src, dst, relation.evidence))
    for old, targets in pid_to_chunks.items():
        successor = corpus.passages[old].superseded_by
        if successor:
            for chunk_id in targets:
                if chunks[chunk_id].status == "amended" and pid_to_chunks.get(successor):
                    chunks[chunk_id].superseded_by = pid_to_chunks[successor][0]
    fixed = Corpus(docs, chunks, relations, corpus.reference_date)
    fixed.chunk_to_pids = chunk_to_pids
    fixed.original = corpus
    return fixed


def expand_chunk_ranking(ranked, chunk_to_pids):
    out, seen = [], set()
    for chunk, score in ranked:
        for pid in chunk_to_pids.get(chunk, []):
            if pid not in seen:
                out.append((pid, score))
                seen.add(pid)
    return out


class ChunkMappedRetriever:
    def __init__(self, base, corpus):
        self.base, self.corpus = base, corpus
        self.name = base.name

    def retrieve(self, question, k):
        ranked = self.base.retrieve(question, len(self.corpus.passages))
        return expand_chunk_ranking(ranked, self.corpus.chunk_to_pids)[:k]
