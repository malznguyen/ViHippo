"""Project full reviewed retrieval cost from actual per-call pilot usage."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from scripts.prelabel_retrieval import estimate_budget, reviewed_questions
from scripts.qgen.anchors import read_jsonl


def observed(path):
    rows = read_jsonl(path)
    if not 1 <= len(rows) <= 20 or any(not isinstance(row.get(key), int) for row in rows
                                       for key in ("prompt_tokens", "completion_tokens")):
        raise ValueError(f"{path}: expected 1–20 calls with complete token usage")
    return {"n_queries": 20, "n_calls": len(rows), "hits": sum(row["cache_hit"] for row in rows),
            "input_total": sum(row["prompt_tokens"] for row in rows),
            "output_total": sum(row["completion_tokens"] for row in rows),
            "reasoning_total": sum(row.get("reasoning_tokens") or 0 for row in rows)}


def project(orig, ner, v2, baseline_embedding_usd, query_embedding_usd, fixed_embedding_usd, sample_usd):
    def forecast(sample):
        return 272 * (sample["input_total"] + 6 * sample["output_total"]) / sample["n_queries"] / 1_000_000

    groups = {"baseline": baseline_embedding_usd,
              "orig": forecast(orig) + forecast(ner) + query_embedding_usd,
              "v2": forecast(v2) + query_embedding_usd,
              "v2-fixed": 0.0, "fixed_index": fixed_embedding_usd, "already_spent_pilots": sample_usd}
    total = sum(groups.values())
    return {"group_usd": groups, "llm_components_usd": {"hipporag2": forecast(orig),
            "hipporag1_ner": forecast(ner), "v2_shared_filter": forecast(v2), "fixed_filter": 0.0},
            "total_usd": total,
            "allowed": max(groups.values()) <= 3 and total <= 8,
            "assumptions": ("All full-run LLM calls assumed cache misses; pilot calls are also included, "
                            "so completed calls may be counted twice. Fixed filter is cache-only. "
                            "NER entity embeddings use a stated allowance; retries are not predictable.")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=Path("data/viadmin_mhqa.jsonl"))
    parser.add_argument("--run", type=Path, default=Path("outputs/runs/real-reviewed"))
    parser.add_argument("--old-orig", type=Path, default=Path("outputs/runs/real-prelabel/pilot/orig/usage.jsonl"))
    args = parser.parse_args()
    sources = {"orig_filter": args.old_orig, "orig_ner": args.run / "pilot_orig-ner_usage.jsonl",
               "v2_filter": args.run / "pilot_v2_usage.jsonl"}
    reviewed_ranks = read_jsonl(args.run / "ranks.jsonl")
    old_ranks = read_jsonl(args.old_orig.parent / "ranks.jsonl")
    if (len(reviewed_ranks) != 40 or sum(row["method"] == "hipporag2" for row in old_ranks) != 20
            or any(sum(row["method"] == method for row in reviewed_ranks) != 20
                   for method in ("hipporag1", "vihippo"))):
        raise ValueError("budget projection requires only the two completed 20-question reviewed pilots")
    samples = {name: observed(path) for name, path in sources.items()}
    from vihippo import config
    from vihippo.corpus import load_corpus
    from vihippo.retrievers.dense import AzureEncoder

    config.load_env()
    questions = reviewed_questions(read_jsonl(args.dataset))
    corpus = load_corpus(Path("data/corpus_flat"), reference_date=config.REFERENCE_DATE)
    encoder = AzureEncoder(config.embedding_settings()[1])
    baseline = estimate_budget("baseline", questions, corpus.passages, encoder)
    # Both original and normalized queries plus an allowance of 100 embedding tokens per NER call.
    from vihippo.normalize import normalize
    from vihippo.retrievers.dense import token_counts

    query_texts = [q["question"] for q in questions] + [normalize(q["question"]) for q in questions]
    query_tokens = sum(token_counts(encoder.missing(query_texts))) + 272 * 100
    query_usd = query_tokens * .13 / 1_000_000
    actual = sum((row["prompt_tokens"] + 6 * row["completion_tokens"]) / 1_000_000
                 for path in sources.values() for row in read_jsonl(path) if not row["cache_hit"])
    pilot_embedding = args.run / "pilot_embedding_usage.jsonl"
    if not pilot_embedding.is_file():
        raise ValueError("pilot embedding usage is missing")
    pilot_embeddings = read_jsonl(pilot_embedding)
    if sorted(row["group"] for row in pilot_embeddings) != ["orig-ner", "v2"]:
        raise ValueError("pilot embedding usage must cover orig-ner and v2 exactly once")
    if any(row.get("usage_unknown_requests") for row in pilot_embeddings):
        raise ValueError("pilot embedding usage incomplete; cannot safely estimate remaining budget")
    actual += sum(row["input_tokens"] for row in pilot_embeddings) * .13 / 1_000_000
    # Old orig pilot predates embedding logging; its preflight counted at most 867 input tokens.
    actual += 867 * .13 / 1_000_000
    plan = project(samples["orig_filter"], samples["orig_ner"], samples["v2_filter"],
                   baseline["estimated_usd"], query_usd, 0.317539, actual)
    plan.update({"dataset_sha256": hashlib.sha256(args.dataset.read_bytes()).hexdigest(),
                 "samples": samples, "source_sha256": {str(path): hashlib.sha256(path.read_bytes()).hexdigest()
                                                         for path in (*sources.values(), pilot_embedding)},
                 "query_embedding_token_allowance": query_tokens})
    args.run.mkdir(parents=True, exist_ok=True)
    (args.run / "budget_plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(plan, ensure_ascii=False, indent=2))
    return 0 if plan["allowed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
