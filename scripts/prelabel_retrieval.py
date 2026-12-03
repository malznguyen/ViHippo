"""Retrieve unlabeled draft questions without accessing gold or computing retrieval metrics."""
from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import time
from collections import defaultdict
from pathlib import Path

from scripts.qgen.anchors import read_jsonl

GROUPS = {
    "baseline": ("bm25", "dense", "hybrid", "hybrid+validity"),
    "orig": ("hipporag1", "hipporag2"),
    "v2": ("vihippo", "vihippo-nofuse", "vihippo-no-rules", "vihippo-uniform-weights", "vihippo-no-validity"),
    "v2-fixed": ("vihippo-no-structchunk",),
}


def draft_questions(graph, manual):
    """Keep only public query text and its source; no answers, gold, split, or qtype."""
    rows = [{"id": row["seed_id"], "question": row["draft"]["question"], "source": "graph"} for row in graph]
    rows += [{"id": row["id"], "question": row["question"], "source": "manual"} for row in manual]
    if len(graph) != 222 or len(manual) != 50 or len({r["id"] for r in rows}) != 272:
        raise ValueError("expected 222 graph and 50 manual drafts with distinct IDs")
    if any(not isinstance(r["question"], str) or not r["question"].strip() for r in rows):
        raise ValueError("draft question text must not be empty")
    return rows


def prepare_output(out, questions):
    out.mkdir(parents=True, exist_ok=True)
    content = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in questions)
    snapshot = out / "draft_questions.jsonl"
    if snapshot.exists() and snapshot.read_text(encoding="utf-8") != content:
        raise ValueError("draft snapshot changed; use a new run directory")
    if not snapshot.exists():
        snapshot.write_text(content, encoding="utf-8")
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def run_questions(questions, retrievers, out, depth=20):
    """Append successful rankings, resume by (method, id), and log retrieval errors separately."""
    path = out / "ranks.jsonl"
    existing = read_jsonl(path) if path.exists() else []
    allowed_ids = {r["id"] for r in questions}
    done = set()
    for row in existing:
        if set(row) != {"id", "method", "top", "elapsed_ms"} or row["id"] not in allowed_ids:
            raise ValueError("incompatible prelabel ranks; refusing to append")
        key = (row["method"], row["id"])
        if key in done:
            raise ValueError("duplicate prelabel rank row")
        done.add(key)
    failures = []
    with path.open("a", encoding="utf-8") as stream:
        for method, retriever in retrievers.items():
            for question in questions:
                if (method, question["id"]) in done:
                    continue
                started = time.perf_counter()
                try:
                    ranked = retriever.retrieve(question["question"], depth)
                    top = [pid for pid, _score in ranked[:depth]]
                    if any(not isinstance(pid, str) for pid in top) or len(set(top)) != len(top):
                        raise ValueError("retriever returned invalid or duplicate pids")
                    result = {"id": question["id"], "method": method, "top": top,
                              "elapsed_ms": round((time.perf_counter() - started) * 1000, 3)}
                    stream.write(json.dumps(result, ensure_ascii=False) + "\n")
                    stream.flush()
                    done.add((method, question["id"]))
                except Exception as exc:  # noqa: BLE001 - preserve results for all other questions
                    failures.append({"id": question["id"], "method": method,
                                     "error": f"{type(exc).__name__}: {exc}"})
    if failures:
        with (out / "errors.jsonl").open("a", encoding="utf-8") as stream:
            stream.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in failures)
    return failures


def latency_summary(out):
    path = out / "ranks.jsonl"
    rows = read_jsonl(path) if path.exists() else []
    elapsed = defaultdict(list)
    for row in rows:
        elapsed[row["method"]].append(row["elapsed_ms"])
    def percentile_90(values):
        ordered = sorted(values)
        position = (len(ordered) - 1) * 0.9
        lower = int(position)
        upper = min(lower + 1, len(ordered) - 1)
        return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)

    return {method: {"n": len(values), "median_ms": statistics.median(values), "p90_ms": percentile_90(values)}
            for method, values in elapsed.items()}


def require_finished_index(profile, log_dir=Path("outputs")):
    path = log_dir / f"index-real-{profile}.log"
    if not path.is_file():
        raise RuntimeError(f"{profile} indexing log is missing")
    # Logs are append-only; a previous successful run does not certify a newer one.
    log = path.read_text(encoding="utf-8", errors="replace")
    latest = log.rsplit(f"Starting {profile},", 1)
    if len(latest) != 2 or "Process exit: 0" not in latest[1]:
        raise RuntimeError(f"{profile} index has not finished successfully")


def estimate_budget(group, questions, passages, encoder):
    """Plan the whole group, accounting for known embedding cache entries, not unseen LLM hits."""
    from vihippo.retrievers.dense import token_counts

    texts = [q["question"] for q in questions]
    if group == "baseline":
        texts += [p.content for p in passages.values()]
    pending = encoder.missing(texts)
    emb_tokens = sum(token_counts(pending))
    emb_calls = (len(pending) + encoder.batch_size - 1) // encoder.batch_size
    # Retrieval may perform one LLM rerank per query; HippoRAG1 also performs query NER.
    llm_calls = len(questions) * (2 if group == "orig" else 1 if group in {"v2", "v2-fixed"} else 0)
    llm_in, llm_out = llm_calls * 4000, llm_calls * 4096
    dollars = (llm_in + 6 * llm_out + 0.13 * emb_tokens) / 1_000_000
    return {"group": group, "llm_calls_upper_estimate": llm_calls, "llm_input_tokens_estimate": llm_in,
            "llm_output_tokens_estimate": llm_out, "embedding_calls_estimate": emb_calls,
            "embedding_input_tokens_estimate": emb_tokens, "embedding_output_tokens": 0,
            "estimated_usd": dollars,
            "assumptions": "4000 input and 4096 output tokens per uncached LLM call; cache may lower costs"}


def use_query_cache(retrievers, encoder):
    """Reuse AzureEncoder's endpoint/deployment-scoped cache for query/entity embeddings."""
    engines = {}
    for retriever in retrievers.values():
        candidate = getattr(retriever, "base", retriever)
        engine = getattr(candidate, "engine", None)
        if engine is not None:
            engines[id(engine)] = engine
    for engine in engines.values():
        if getattr(engine.embedding_model, "query_instruction_mode", "ignored") != "ignored":
            raise RuntimeError("query cache cannot replace an encoder with distinct instructions")

        def cached_encode(texts, **kwargs):
            if kwargs.get("norm", True) is False:
                raise RuntimeError("query cache only contains normalized vectors")
            return encoder([texts] if isinstance(texts, str) else texts)

        engine.embedding_model.batch_encode = cached_encode


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--group", choices=tuple(GROUPS), required=True)
    parser.add_argument("--out", type=Path, default=Path("outputs/runs/real-prelabel"))
    parser.add_argument("--graph", type=Path, default=Path("data/qgen/final_graph.jsonl"))
    parser.add_argument("--manual", type=Path, default=Path("data/qgen/manual_50.jsonl"))
    parser.add_argument("--corpus", type=Path, default=Path("data/corpus_flat"))
    parser.add_argument("--budget-approved", action="store_true", help="học viên đã phê duyệt lượt ước > 3 USD")
    args = parser.parse_args(argv)
    require_finished_index("v2")
    if args.group in {"orig", "v2-fixed"}:
        require_finished_index("v2-fixed-reuse" if args.group == "v2-fixed" else args.group)
    from vihippo import config
    from vihippo.corpus import load_corpus
    from vihippo.eval.runner import build_retrievers

    config.load_env()
    questions = draft_questions(read_jsonl(args.graph), read_jsonl(args.manual))
    fingerprint = prepare_output(args.out, questions)
    settings = {name: getattr(config, name) for name in (
        "REFERENCE_DATE", "FIXED_CHUNK_SYLLABLES", "FIXED_CHUNK_OVERLAP", "FUSE_DENSE", "RRF_K",
        "RRF_WEIGHT_DENSE", "PROMPT_VERSION", "NORMALIZE_QUERY", "DOC_SEED_WEIGHT", "TEMPORAL_SCOPE",
        "VALIDITY_MODE", "TOP_K", "SUPERSEDED_FACTOR", "BELONG_WEIGHT")}
    metadata = {"draft_sha256": fingerprint, "depth": 20, "n_questions": len(questions),
                "corpus": str(args.corpus.resolve()), "index_root": str(config.OUTPUT_DIR.resolve()),
                "embedding": list(config.embedding_settings()), "settings": settings, "prelabel": True}
    meta_path = args.out / "meta.json"
    if meta_path.exists() and json.loads(meta_path.read_text(encoding="utf-8")) != metadata:
        raise ValueError("run settings changed; use a new run directory")
    if not meta_path.exists():
        meta_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    corpus = load_corpus(args.corpus, reference_date=config.REFERENCE_DATE)
    from vihippo.retrievers.dense import AzureEncoder

    provider, deployment = config.embedding_settings()
    if provider != "azure":
        raise RuntimeError("budget preflight expects the configured Azure embedding provider")
    encoder = AzureEncoder(deployment)
    estimate = estimate_budget(args.group, questions, corpus.passages, encoder)
    print("Trước khi gọi: " + json.dumps(estimate, ensure_ascii=False), flush=True)
    if estimate["estimated_usd"] > 3 and not args.budget_approved:
        raise RuntimeError("Ước tính vượt 3 USD; cần học viên phê duyệt lượt này trước khi gọi")
    if args.group != "baseline":
        # Never allow the standard factory to rebuild or re-extract an index during this run.
        from vihippo.engine import ViHippoRAG

        def prohibit_index(*_args, **_kwargs):
            raise RuntimeError("prelabel retrieval requires a completed existing index")

        ViHippoRAG.index_corpus = prohibit_index
    retrievers = build_retrievers(list(GROUPS[args.group]), corpus, yes=True)
    if args.group != "baseline":
        use_query_cache(retrievers, encoder)
    failures = run_questions(questions, retrievers, args.out)
    for method, values in latency_summary(args.out).items():
        print(f"{method}: n={values['n']} median_ms={values['median_ms']:.3f} p90_ms={values['p90_ms']:.3f}")
    print(f"errors={len(failures)}")
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
