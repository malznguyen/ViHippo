"""Gán OpenIE khoản cho khối cố định theo chồng lấn ký tự.

Ablation (a) giữ nguyên tập bộ ba trích xuất ở mức khoản, chỉ thay đơn vị đoạn văn;
không trích xuất lại trên khối cố định do giới hạn chi phí.
"""
from __future__ import annotations

import hashlib


def chunk_key(content):
    return "chunk-" + hashlib.md5(content.encode("utf-8"), usedforsecurity=False).hexdigest()


def inherit_openie(corpus, fixed, source_rows):
    """Union source entities and triples for every original pid overlapping a fixed chunk."""
    by_key = {row["idx"]: row for row in source_rows}
    if len(by_key) != len(source_rows):
        raise ValueError("duplicate source OpenIE chunk IDs")
    needed = {chunk_key(p.content) for p in corpus.passages.values()}
    if needed != by_key.keys():
        raise ValueError(f"OpenIE source mismatch: {len(needed - by_key.keys())} missing, "
                         f"{len(by_key.keys() - needed)} extra")
    assigned = set()
    result = []
    for chunk in fixed.passages.values():
        entities, triples = set(), set()
        for pid in fixed.chunk_to_pids[chunk.pid]:
            assigned.add(pid)
            row = by_key[chunk_key(corpus.passages[pid].content)]
            entities.update(row["extracted_entities"])
            triples.update(tuple(triple) for triple in row["extracted_triples"])
        result.append({"idx": chunk_key(chunk.content), "passage": chunk.content,
                       "extracted_entities": sorted(entities),
                       "extracted_triples": [list(t) for t in sorted(triples)]})
    uncovered = set(corpus.passages) - assigned
    if uncovered:
        raise ValueError(f"{len(uncovered)} source passages do not overlap any fixed chunk")
    # Identical text maps to a single HippoRAG chunk key; merge evidence instead of overwriting.
    merged = {}
    for row in result:
        prev = merged.setdefault(row["idx"], {"idx": row["idx"], "passage": row["passage"],
                                             "extracted_entities": set(), "extracted_triples": set()})
        prev["extracted_entities"].update(row["extracted_entities"])
        prev["extracted_triples"].update(tuple(t) for t in row["extracted_triples"])
    return [{"idx": row["idx"], "passage": row["passage"], "extracted_entities": sorted(row["extracted_entities"]),
             "extracted_triples": [list(t) for t in sorted(row["extracted_triples"])]} for row in merged.values()]


def reuse_phrase_edges(source, target):
    """Replace target phrase-to-phrase edges with the original edges and all their attributes."""
    source_names = source.vs["name"]
    target_names = target.vs["name"]
    old_entities = {name for name in source_names if name.startswith("entity-")}
    new_entities = {name for name in target_names if name.startswith("entity-")}
    if old_entities != new_entities:
        raise ValueError("entity nodes differ between source and derived graph")
    target_index = {name: i for i, name in enumerate(target_names)}
    delete = [e.index for e in target.es
              if target_names[e.source] in new_entities and target_names[e.target] in new_entities]
    target.delete_edges(delete)
    edges = [e for e in source.es if source_names[e.source] in old_entities and source_names[e.target] in old_entities]
    pairs = [(target_index[source_names[e.source]], target_index[source_names[e.target]]) for e in edges]
    attributes = {name: [edge[name] for edge in edges] for name in source.es.attribute_names()}
    target.add_edges(pairs, attributes=attributes)
