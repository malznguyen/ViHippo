"""Score the locked test retrieval, including paired bootstrap confidence intervals."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.prelabel_retrieval import GROUPS
from scripts.qgen.anchors import read_jsonl
from scripts.rank_tuned_test import validate_lock
from vihippo import config
from vihippo.corpus import load_corpus
from vihippo.eval.dataset import load_questions
from vihippo.eval.metrics import mean, retrieval_scores

BASELINES = GROUPS["baseline"] + GROUPS["orig"]
VIHIPPO = GROUPS["v2"] + GROUPS["v2-fixed"]


def paired_bootstrap(a, b, *, iterations=10000, seed=20261203):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if a.size == 0 or a.shape != b.shape or a.ndim != 1:
        raise ValueError("paired bootstrap requires equal non-empty one-dimensional samples")
    differences = a - b
    rng = np.random.default_rng(seed)
    indices = rng.integers(0, len(differences), size=(iterations, len(differences)))
    replicates = differences[indices].mean(axis=1)
    lo, hi = np.quantile(replicates, (.025, .975))
    return {"n": int(a.size), "difference": float(differences.mean()), "ci95": [float(lo), float(hi)],
            "p_two_sided": min(1.0, 2 * min(float(np.mean(replicates <= 0)), float(np.mean(replicates >= 0)))),
            "iterations": iterations, "seed": seed}


def evaluate(questions, rankings, vhu_ids):
    # Never read gold from any non-test row in this function.
    test = [q for q in questions if q.split == "test" and q.gold_pids]
    if not test:
        raise ValueError("no answerable test questions")
    per_question = {}
    for method in BASELINES + VIHIPPO:
        per_question[method] = {}
        for q in test:
            key = (method, q.id)
            if key not in rankings:
                raise ValueError(f"missing test ranking for {method}, {q.id}")
            per_question[method][q.id] = retrieval_scores(rankings[key], q.gold_pids)
    groups = {"all": test}
    for field in ("source", "qtype", "hops"):
        for value in sorted({getattr(q, field) for q in test}, key=str):
            groups[f"{field}: {value}"] = [q for q in test if getattr(q, field) == value]
    groups["multihop excluding Văn Hiến"] = [q for q in test if q.qtype == "multihop" and q.id not in vhu_ids]
    summary = {method: {group: {"n": len(qs), **mean(per_question[method][q.id] for q in qs)}
                        for group, qs in groups.items()} for method in per_question}
    bootstrap = {}
    for baseline in BASELINES:
        bootstrap[baseline] = {}
        for metric in ("ndcg@10", "recall@5"):
            bootstrap[baseline][metric] = paired_bootstrap(
                [per_question["vihippo"][q.id][metric] for q in test],
                [per_question[baseline][q.id][metric] for q in test])
    return summary, bootstrap, per_question


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=Path("data/viadmin_mhqa.jsonl"))
    parser.add_argument("--run", type=Path, default=Path("outputs/runs/real-reviewed"))
    args = parser.parse_args()
    tuning = json.loads((args.run / "dev_tuning.json").read_text(encoding="utf-8"))
    chosen = validate_lock(args.dataset, tuning, (config.RRF_WEIGHT_DENSE, config.VALIDITY_MODE, config.DOC_SEED_WEIGHT),
                           run=args.run)
    raw_path = args.run / "ranks.jsonl"
    if hashlib.sha256(raw_path.read_bytes()).hexdigest() != tuning["retrieval_sha256"]:
        raise ValueError("default ranks changed after tuning")
    meta = json.loads((args.run / "tuned-test" / "meta.json").read_text(encoding="utf-8"))
    if meta != {"dataset_sha256": tuning["dataset_sha256"], "dev_tuning": list(chosen)}:
        raise ValueError("tuned test ranks do not match dev lock")
    questions = load_questions(args.dataset)
    if sum(q.split == "test" for q in questions) != 212:
        raise ValueError("expected 212 held-out questions")
    rankings = {}
    for path, methods in ((raw_path, BASELINES), (args.run / "tuned-test" / "ranks.jsonl", VIHIPPO)):
        for row in read_jsonl(path):
            if row["method"] in methods:
                key = (row["method"], row["id"])
                if key in rankings:
                    raise ValueError("duplicate ranking")
                rankings[key] = row["top"]
    graph = {r["seed_id"]: r for r in read_jsonl(Path("data/qgen/repaired_graph.jsonl"))}
    manifest = read_jsonl(Path("data/corpus_manifest.jsonl"))
    by_key = {r["doc_key"]: r for r in manifest}
    by_flat = {f"{r['group_id']}__{Path(r['txt_path']).name}": r for r in manifest if r.get("txt_path")}
    corpus = load_corpus(Path("data/corpus_flat"), reference_date=config.REFERENCE_DATE)
    vhu = set()
    for q in (q for q in questions if q.split == "test"):
        docs = ([by_key[k] for k in graph[q.id]["seed"]["docs"]] if q.source == "graph" else
                [by_flat[corpus.docs[corpus.passages[p].doc_id].file] for p in q.gold_pids])
        if any("văn hiến" in (doc.get("co_quan") or "").casefold() for doc in docs):
            vhu.add(q.id)
    summary, bootstrap, per_question = evaluate(questions, rankings, vhu)
    result = {"split": "test", "dev_selected": tuning["selected"], "summary": summary,
              "paired_bootstrap": bootstrap, "per_question": per_question}
    (args.run / "test_retrieval_summary.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["| Phương pháp | Nhóm | n | Recall@5 | nDCG@10 | MRR |", "|---|---|---:|---:|---:|---:|"]
    for method, groups in summary.items():
        for group, values in groups.items():
            if values["n"]:
                lines.append(f"| {method} | {group} | {values['n']} | {values['recall@5']:.4f} | "
                             f"{values['ndcg@10']:.4f} | {values['mrr']:.4f} |")
    lines += ["", "So sánh bootstrap ghép cặp (10.000 mẫu, seed 20261203):", "",
              "| Đối chứng | Chỉ số | Chênh lệch | CI 95% | p hai phía |", "|---|---|---:|---|---:|"]
    for method, metrics in bootstrap.items():
        for metric, value in metrics.items():
            p_value = (f"< {2 / value['iterations']:.4f}" if value["p_two_sided"] == 0
                       else f"{value['p_two_sided']:.4f}")
            lines.append(f"| {method} | {metric} | {value['difference']:.4f} | "
                         f"[{value['ci95'][0]:.4f}, {value['ci95'][1]:.4f}] | {p_value} |")
    (args.run / "test_retrieval_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Scored {sum(bool(q.gold_pids) and q.split == 'test' for q in questions)} answerable test questions")


if __name__ == "__main__":
    main()
