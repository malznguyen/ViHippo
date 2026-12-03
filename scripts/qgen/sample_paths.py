"""Enumerate reproducible question seeds from the independently reviewed graph."""
from __future__ import annotations

import itertools
import json
import random
import re
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

from vihippo.corpus import load_corpus

from .anchors import read_jsonl


def substantive(passage):
    text = passage.text.casefold()
    title = (passage.dieu_title or "").casefold()
    return len(text.split()) >= 25 and not re.search(
        r"điều khoản thi hành|trách nhiệm thi hành|chịu trách nhiệm thi hành", title + " " + text
    )


def candidates(corpus, anchors, manifest):
    docs = {row["doc_key"]: row for row in manifest}
    pids = anchors["documents"]
    edges = [r for r in anchors["relations"] if r.get("src_pids")
             and r.get("src_doc_key") in docs and r["src_doc_key"] != r.get("dst_doc_key")
             and docs[r["src_doc_key"]].get("role") != "distractor"
             and (r.get("dst_doc_key") not in docs or docs[r["dst_doc_key"]].get("role") != "distractor")]
    pool = defaultdict(list)
    for key, row in sorted(docs.items()):
        articles = defaultdict(list)
        for pid in pids[key]:
            if substantive(corpus.passages[pid]):
                for kind in ("single", "unanswerable"):
                    pool[kind].append({"qtype": kind, "docs": [key], "pids": [pid], "hops": 1})
                if row.get("role") != "distractor" and corpus.passages[pid].dieu is not None:
                    articles[corpus.passages[pid].dieu].append(pid)
        for article_pids in articles.values():
            for pair in itertools.combinations(article_pids, 2):
                pool["aggregate"].append({"qtype": "aggregate", "docs": [key], "pids": list(pair), "hops": 2})
    for r in edges:
        if r["kind"] in {"sua_doi", "thay_the", "bai_bo", "bo_sung"}:
            for src in r["src_pids"]:
                pool["amended"].append({"qtype": "amended", "docs": [r["src_doc_key"]], "pids": [src],
                                        "hops": 1, "relation": r})
        if r.get("dst_doc_key") not in docs:
            continue
        targets = r["dst_pids"] or [pid for pid in pids[r["dst_doc_key"]] if substantive(corpus.passages[pid])]
        for src in r["src_pids"]:
            for dst in targets:
                base = {"docs": [r["src_doc_key"], r["dst_doc_key"]], "pids": [src, dst], "hops": 2,
                        "relation": r}
                if r["kind"] in {"dan_chieu", "can_cu", "ban_hanh_kem_theo"}:
                    pool["multihop_2"].append({"qtype": "multihop", **base})
                if r["kind"] in {"sua_doi", "thay_the", "bai_bo", "bo_sung"} and r.get("effective_from") and r["dst_pids"]:
                    for kind in ("historical", "comparison"):
                        pool[kind].append({"qtype": kind, **base})
    notices = [(key, row) for key, row in docs.items() if row.get("loai", "").casefold() == "thông báo"
               and row.get("role") != "distractor" and row.get("ngay_ban_hanh")]
    for i, (left, a) in enumerate(notices):
        for right, b in notices[i + 1:]:
            if (a.get("co_quan") != b.get("co_quan") or a["ngay_ban_hanh"][:4] == b["ngay_ban_hanh"][:4]
                    or SequenceMatcher(None, a.get("trich_yeu", "").casefold(),
                                       b.get("trich_yeu", "").casefold()).ratio() < 0.8):
                continue
            left_pids = [p for p in pids[left] if substantive(corpus.passages[p])]
            right_pids = [p for p in pids[right] if substantive(corpus.passages[p])]
            for a_pid in left_pids:
                for b_pid in right_pids:
                    pool["comparison"].append({"qtype": "comparison", "docs": [left, right],
                                               "pids": [a_pid, b_pid], "hops": 2})
    links = defaultdict(list)
    for edge in edges:
        if edge["kind"] in {"dan_chieu", "can_cu", "ban_hanh_kem_theo"} and edge.get("dst_doc_key") in docs:
            links[edge["src_doc_key"]].append(edge)
    for first in edges:
        mid = first.get("dst_doc_key")
        if first["kind"] not in {"dan_chieu", "can_cu", "ban_hanh_kem_theo"}:
            continue
        for second in links[mid]:
            last = second["dst_doc_key"]
            if last == first["src_doc_key"]:
                continue
            targets = second["dst_pids"] or [p for p in pids[last] if substantive(corpus.passages[p])]
            for a, b, c in itertools.product(first["src_pids"], second["src_pids"], targets):
                pool["multihop_3"].append({"qtype": "multihop", "docs": [first["src_doc_key"], mid, last],
                                           "pids": [a, b, c], "hops": 3,
                                           "relations": [first, second]})
    return pool


def select(pool, manifest):
    """Apply provisional quotas and corpus-level ceilings to distinct passage sets."""
    metadata = {row["doc_key"]: row for row in manifest}
    quotas = {"historical": 6, "amended": 30, "multihop_3": 20, "multihop_2": 80, "comparison": 20,
              "aggregate": 20, "unanswerable": 25, "single": 49}
    groups: Counter = Counter()
    used = set()
    chosen = []
    vhu = distractor = 0
    shortfall = 0
    for kind, requested in quotas.items():
        quota = requested + (shortfall if kind == "single" else 0)
        count = 0
        for item in pool.get(kind, []):
            signature = tuple(sorted(item["pids"]))
            if (kind, signature) in used:
                continue
            records = [metadata[key] for key in item["docs"]]
            item_groups = {r["group_id"] for r in records if r.get("role") != "distractor"}
            item_vhu = any("văn hiến" in (r.get("co_quan") or "").casefold() for r in records)
            item_distractor = any(r.get("role") == "distractor" for r in records)
            if (any(groups[group] >= 37 for group in item_groups) or vhu + item_vhu > 62
                    or distractor + item_distractor > 20):
                continue
            chosen.append(item)
            used.add((kind, signature))
            groups.update(item_groups)
            vhu += item_vhu
            distractor += item_distractor
            count += 1
            if count == quota:
                break
        if kind != "single":
            shortfall += quota - count
    return chosen, quotas, groups, vhu, distractor


def main():
    corpus = load_corpus(Path("data/corpus_flat"), reference_date="2026-12-03")
    manifest = read_jsonl(Path("data/corpus_manifest.jsonl"))
    anchors = json.loads(Path("data/qgen/anchors.json").read_text(encoding="utf-8"))
    pool = candidates(corpus, anchors, manifest)
    rng = random.Random(20261203)
    for values in pool.values():
        rng.shuffle(values)
    output = Path("data/qgen/path_candidates.jsonl")
    output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for values in pool.values()
                              for row in values), encoding="utf-8")
    print(dict(Counter({kind: len(values) for kind, values in pool.items()})))
    chosen, quotas, groups, vhu, distractor = select(pool, manifest)
    Path("data/qgen/selected_paths.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in chosen), encoding="utf-8")
    used = {(row["qtype"], tuple(sorted(row["pids"]))) for row in chosen}
    reserves = []
    reserve_order = ["single", "multihop_2", "comparison", "aggregate", "unanswerable", "amended", "historical"]
    for kind in itertools.cycle(reserve_order):
        if len(reserves) >= 75:
            break
        candidates_left = pool.get(kind, [])
        while candidates_left:
            item = candidates_left.pop()
            signature = (item["qtype"], tuple(sorted(item["pids"])))
            if signature not in used:
                used.add(signature)
                reserves.append(item)
                break
        if not any(pool.get(name) for name in reserve_order):
            break
    Path("data/qgen/reserve_paths.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in reserves), encoding="utf-8")
    print("quota:", quotas)
    print("selected:", dict(Counter(r["qtype"] for r in chosen)), "total:", len(chosen),
          "max_group:", max(groups.values(), default=0), "vhu:", vhu, "distractor:", distractor,
          "reserves:", len(reserves))


if __name__ == "__main__":
    main()
