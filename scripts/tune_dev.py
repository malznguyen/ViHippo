"""Tune ViHippo on dev only; require completed rankings and cache-only inference."""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import time
from pathlib import Path

from scripts.prelabel_retrieval import GROUPS, require_finished_index, require_fixed_filter_cache, use_query_cache
from scripts.qgen.anchors import read_jsonl
from vihippo import config
from vihippo.eval.dataset import load_questions
from vihippo.eval.metrics import mean, retrieval_scores


def grid_search(questions, retriever, *, expected_dev=60):
    dev = [q for q in questions if q.split == "dev"]
    if len(dev) != expected_dev:
        raise ValueError(f"expected {expected_dev} dev questions, got {len(dev)}")
    scored = [q for q in dev if q.gold_pids]
    if not scored:
        raise ValueError("no answerable dev questions")
    original = (config.RRF_WEIGHT_DENSE, config.VALIDITY_MODE, config.DOC_SEED_WEIGHT)
    results = []
    try:
        for weight, mode, seed in itertools.product((0.0, 0.5, 1.0), ("penalty", "demote"), (0.5, 1.0)):
            config.RRF_WEIGHT_DENSE, config.VALIDITY_MODE, config.DOC_SEED_WEIGHT = weight, mode, seed
            scores, rank_rows = [], []
            for q in dev:
                started = time.perf_counter()
                ranked = [pid for pid, _score in retriever.retrieve(q.question, 20)]
                elapsed = round((time.perf_counter() - started) * 1000, 3)
                rank_rows.append({"id": q.id, "method": "vihippo", "top": ranked, "elapsed_ms": elapsed})
                if q.gold_pids:
                    scores.append(retrieval_scores(ranked, q.gold_pids))
            aggregate = mean(scores)
            results.append({"rrf_weight_dense": weight, "validity_mode": mode, "doc_seed_weight": seed,
                            "n": len(scores), "_ranks": rank_rows, **aggregate})
    finally:
        config.RRF_WEIGHT_DENSE, config.VALIDITY_MODE, config.DOC_SEED_WEIGHT = original
    # Stable preference for current defaults only when both reported metrics tie.
    best = max(results, key=lambda row: (row["ndcg@10"], row["recall@5"],
                                         row["rrf_weight_dense"] == original[0],
                                         row["validity_mode"] == original[1],
                                         row["doc_seed_weight"] == original[2]))
    best_ranks = best["_ranks"]
    clean_results = [{key: value for key, value in row.items() if key != "_ranks"} for row in results]
    clean_best = {key: value for key, value in best.items() if key != "_ranks"}
    return clean_results, clean_best, best_ranks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=Path("data/viadmin_mhqa.jsonl"))
    parser.add_argument("--run", type=Path, default=Path("outputs/runs/real-reviewed"))
    args = parser.parse_args()
    require_finished_index("v2")
    questions = load_questions(args.dataset)
    if len(questions) != 272:
        raise ValueError("reviewed dataset must contain 272 questions")
    ranks = read_jsonl(args.run / "ranks.jsonl")
    expected = {q.id for q in questions}
    for method in (name for group in GROUPS.values() for name in group):
        if {r["id"] for r in ranks if r["method"] == method} != expected:
            raise ValueError(f"reviewed retrieval incomplete for {method}; finish it before dev tuning")
    from vihippo.corpus import load_corpus
    from vihippo.engine import ViHippoRAG
    from vihippo.eval.runner import build_retrievers
    from vihippo.retrievers.dense import AzureEncoder

    config.load_env()
    corpus = load_corpus(Path("data/corpus_flat"), reference_date=config.REFERENCE_DATE)

    def no_index(*_args, **_kwargs):
        raise RuntimeError("dev tuning cannot rebuild an index")

    ViHippoRAG.index_corpus = no_index
    retrievers = build_retrievers(["vihippo"], corpus, yes=True)
    encoder = AzureEncoder(config.embedding_settings()[1])

    def cached_embeddings(texts):
        if encoder.missing(texts):
            raise RuntimeError("dev tuning query embedding cache miss; no paid call made")
        return encoder(texts)

    use_query_cache(retrievers, cached_embeddings)
    require_fixed_filter_cache(retrievers, profiles={"v2"})
    print("Dự toán chỉnh dev: 0 lượt LLM, 0 token; 0 lượt embedding, 0 token; 0 USD (chỉ cache).", flush=True)
    results, best, best_ranks = grid_search(questions, retrievers["vihippo"])
    output = {"split": "dev", "dataset_sha256": hashlib.sha256(args.dataset.read_bytes()).hexdigest(),
              "retrieval_sha256": hashlib.sha256((args.run / "ranks.jsonl").read_bytes()).hexdigest(),
              "grid": results, "selected": best,
              "selection": "max nDCG@10, then Recall@5, then prefer existing defaults"}
    (args.run / "dev_selected_ranks.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in best_ranks), encoding="utf-8")
    (args.run / "dev_tuning.json").write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(best, ensure_ascii=False))


if __name__ == "__main__":
    main()
