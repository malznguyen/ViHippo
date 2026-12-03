"""Enumerate graph paths that connect references to affected provisions."""
from __future__ import annotations

import itertools
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

from vihippo.corpus import load_corpus

from .anchors import read_jsonl
from .sample_paths import substantive

FIRST = {"dan_chieu", "can_cu", "ban_hanh_kem_theo"}
SECOND = {"sua_doi", "thay_the", "bai_bo", "dan_chieu"}


def paths(anchors, manifest, corpus):
    docs = {r["doc_key"]: r for r in manifest}
    by_source, by_target = defaultdict(list), defaultdict(list)
    for edge in anchors["relations"]:
        if edge.get("src_doc_key") in docs and edge.get("dst_doc_key") in docs and edge.get("src_pids"):
            by_source[edge["src_doc_key"]].append(edge)
            by_target[edge["dst_doc_key"]].append(edge)
    result = []
    seen = set()

    def add(first, second, pids, keys, direction):
        if len(set(keys)) != 3 or len(set(pids)) != 3:
            return
        if any(docs[k].get("role") == "distractor" for k in keys):
            return
        signature = tuple(pids)
        if signature in seen:
            return
        seen.add(signature)
        result.append({"qtype": "multihop", "hops": 3, "docs": keys, "pids": pids,
                       "relations": [first, second], "second_direction": direction})

    for source, edges in by_source.items():
        for first in edges:
            mid = first["dst_doc_key"]
            if first["kind"] not in FIRST:
                continue
            for second in by_source.get(mid, []):
                last = second["dst_doc_key"]
                if second["kind"] not in SECOND:
                    continue
                candidates = second["dst_pids"] or [pid for pid in anchors["documents"][last]
                                                     if substantive(corpus.passages[pid])]
                for a, b, c in itertools.product(first["src_pids"], second["src_pids"], candidates):
                    add(first, second, [a, b, c], [source, mid, last], "forward")
            for second in by_target.get(mid, []):
                if second["kind"] not in {"sua_doi", "thay_the", "bai_bo"}:
                    continue
                # Reverse traversal requires an actual shared affected provision.
                overlap = set(first["dst_pids"]) & set(second["dst_pids"])
                for a, b, c in itertools.product(first["src_pids"], sorted(overlap), second["src_pids"]):
                    add(first, second, [a, b, c], [source, mid, second["src_doc_key"]], "reverse")
    return result


def main():
    anchors = json.loads(Path("data/qgen/anchors.json").read_text(encoding="utf-8"))
    manifest = read_jsonl(Path("data/corpus_manifest.jsonl"))
    corpus = load_corpus(Path("data/corpus_flat"), reference_date="2026-12-03")
    result = paths(anchors, manifest, corpus)
    rng = random.Random(20261203)
    rng.shuffle(result)
    path = Path("data/qgen/supplement_candidates.jsonl")
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in result), encoding="utf-8")
    groups = {r["doc_key"]: r["group_id"] for r in manifest}
    print("3-hop candidates", len(result), "source groups", dict(Counter(groups[r["docs"][0]] for r in result)))
    original = read_jsonl(Path("data/qgen/selected_paths.jsonl"))
    by_key = {r["doc_key"]: r for r in manifest}
    singles = [r for r in original if r["qtype"] == "single"]
    rng.shuffle(singles)
    removed = singles[:25]
    removed_ids = {id(row) for row in removed}
    retained = [row for row in original if id(row) not in removed_ids]
    group_counts = Counter()
    vhu = distractor = 0

    def info(row):
        rows = [by_key[k] for k in row["docs"]]
        return ({r["group_id"] for r in rows if r.get("role") != "distractor"},
                any("văn hiến" in (r.get("co_quan") or "").casefold() for r in rows),
                any(r.get("role") == "distractor" for r in rows))

    for row in retained:
        groups_for_row, is_vhu, is_distractor = info(row)
        group_counts.update(groups_for_row)
        vhu += is_vhu
        distractor += is_distractor
    existing = {tuple(sorted(r["pids"])) for r in retained if r["qtype"] == "multihop"}
    old = [r for r in read_jsonl(Path("data/qgen/path_candidates.jsonl")) if r["qtype"] == "multihop"]
    rng.shuffle(old)
    old.sort(key=lambda r: (info(r)[1], group_counts[by_key[r["docs"][0]]["group_id"]]))
    selected = []
    for item in result + old:
        if len(selected) >= 25:
            break
        signature = tuple(sorted(item["pids"]))
        item_groups, is_vhu, is_distractor = info(item)
        if signature in existing or any(group_counts[g] >= 50 for g in item_groups) or vhu + is_vhu > 62:
            continue
        if distractor + is_distractor > 20:
            continue
        selected.append(item)
        existing.add(signature)
        group_counts.update(item_groups)
        vhu += is_vhu
        distractor += is_distractor
    # Restore unmatched single seeds if available graph paths cannot fill every replacement.
    retained += removed[len(selected):]
    updated = retained + selected
    for name, rows in (("supplement_selected.jsonl", selected), ("final_seed_plan.jsonl", updated)):
        Path("data/qgen", name).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                                            encoding="utf-8")
    used = {tuple(sorted(row["pids"])) for row in original + read_jsonl(Path("data/qgen/reserve_paths.jsonl"))}
    used.update(tuple(sorted(row["pids"])) for row in selected)
    extra = []
    for item in result + old:
        signature = tuple(sorted(item["pids"]))
        if signature in used:
            continue
        extra.append(item)
        used.add(signature)
        if len(extra) == math.ceil(len(selected) * 0.3):
            break
    Path("data/qgen/supplement_reserve.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in extra), encoding="utf-8")
    multi_groups = set()
    for item in updated:
        if item["qtype"] == "multihop":
            multi_groups.update(info(item)[0])
    print("replaced singles", len(selected), "final singles", sum(r["qtype"] == "single" for r in updated),
          "multihop groups", len(multi_groups), "max group", max(group_counts.values()), "VHU", vhu,
          "reserve", len(extra))


if __name__ == "__main__":
    main()
