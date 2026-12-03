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


def reviewed_questions(rows):
    """Extract only public query fields from the final reviewed dataset."""
    questions = [{"id": row["id"], "question": row["question"], "source": row["source"]} for row in rows]
    if len(questions) != 272 or len({row["id"] for row in questions}) != 272:
        raise ValueError("expected exactly 272 unique reviewed questions")
    if any(row["source"] not in {"graph", "manual"} or not row["question"].strip() for row in questions):
        raise ValueError("invalid reviewed query fields")
    return questions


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

    query_texts = [q["question"] for q in questions]
    if group in {"v2", "v2-fixed"}:
        from vihippo import config
        from vihippo.normalize import normalize

        if config.NORMALIZE_QUERY:
            query_texts = [normalize(text) for text in query_texts]
    missing_documents = []
    if group == "baseline":
        missing_documents = encoder.missing([p.content for p in passages.values()])
    documents = set(missing_documents)
    missing_queries = [text for text in encoder.missing(query_texts) if text not in documents]
    pending = missing_documents + missing_queries
    emb_tokens = sum(token_counts(pending))
    # Corpus strings are batched at initialization; query embeddings are requested one query at a time.
    emb_calls = (len(missing_documents) + encoder.batch_size - 1) // encoder.batch_size + len(missing_queries)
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


def share_v2_filter_cache(retrievers):
    """Use v2's complete request-keyed LLM cache for the fixed-chunk filter as well."""
    import os

    for retriever in retrievers.values():
        engine = getattr(getattr(retriever, "base", retriever), "engine", None)
        if engine is None or engine.profile != "v2-fixed-reuse":
            continue
        path = Path(engine.extraction_llm.cache_file_name)
        parts = list(path.parts)
        index = parts.index("v2-fixed-reuse")
        parts[index:index + 2] = ["v2", "idempotent-v1"]
        shared = Path(os.path.join(*parts))
        if not shared.is_file():
            raise RuntimeError("v2 LLM cache is missing; cannot guarantee reuse")
        engine.extraction_llm.cache_file_name = str(shared)


def record_filter_usage(retrievers, path):
    """Persist per-filter-call token usage and cache status; no questions or relevance labels."""
    engines = {}
    for retriever in retrievers.values():
        engine = getattr(getattr(retriever, "base", retriever), "engine", None)
        if engine is not None:
            engines[id(engine)] = engine
    for engine in engines.values():
        original = engine.rerank_filter.llm_infer_fn

        def measured(*args, _original=original, _profile=engine.profile, **kwargs):
            answer, metadata, hit = _original(*args, **kwargs)
            record = {"profile": _profile, "cache_hit": bool(hit),
                      **{key: metadata.get(key) for key in
                         ("prompt_tokens", "completion_tokens", "reasoning_tokens", "total_tokens")}}
            with path.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(record, ensure_ascii=False) + "\n")
            return answer, metadata, hit

        engine.rerank_filter.llm_infer_fn = measured


def record_ner_usage(retrievers, path):
    retriever = retrievers.get("hipporag1")
    if retriever is None:
        return
    engine = retriever.engine
    original = engine.extraction_llm.infer

    def measured(*args, **kwargs):
        answer, metadata, hit = original(*args, **kwargs)
        record = {"profile": "orig-ner", "cache_hit": bool(hit),
                  **{key: metadata.get(key) for key in
                     ("prompt_tokens", "completion_tokens", "reasoning_tokens", "total_tokens")}}
        with path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")
        return answer, metadata, hit

    engine.extraction_llm.infer = measured


def require_fixed_filter_cache(retrievers, profiles=frozenset({"v2-fixed-reuse"})):
    """Refuse a selected-profile filter miss before it can create a paid request."""
    import sqlite3

    from hipporag.llm.base import normalize_generation_token_params

    states = {}
    for retriever in retrievers.values():
        engine = getattr(getattr(retriever, "base", retriever), "engine", None)
        if engine is None or engine.profile not in profiles:
            continue
        if id(engine) in states:
            state = states[id(engine)]
            original_retrieve = retriever.retrieve

            def checked_existing(*args, _original=original_retrieve, _state=state, **kwargs):
                _state["miss"] = False
                result = _original(*args, **kwargs)
                if _state["miss"]:
                    raise RuntimeError("filter cache miss was swallowed by the reranker")
                return result

            retriever.retrieve = checked_existing
            continue
        llm = engine.extraction_llm
        original = engine.rerank_filter.llm_infer_fn
        state = {"miss": False}
        states[id(engine)] = state

        def cached_only(*args, _llm=llm, _original=original, _state=state, **kwargs):
            messages = args[0] if args else kwargs.get("messages")
            params = normalize_generation_token_params(_llm.llm_config.generate_params, kwargs, "_max_tokens")
            params.update({"messages": messages, "_cache_schema": 3,
                           "_provider_class": f"{_llm.__class__.__module__}.{_llm.__class__.__qualname__}",
                           "_endpoint": getattr(_llm.global_config, "azure_endpoint", None)
                           or getattr(_llm.global_config, "llm_base_url", None),
                           "_azure_api_version": getattr(_llm.global_config, "azure_api_version", None),
                           "_azure_chat_deployment": getattr(_llm.global_config, "azure_chat_deployment", None)})
            key = hashlib.sha256(json.dumps(params, sort_keys=True, default=str).encode("utf-8")).hexdigest()
            with sqlite3.connect(_llm.cache_file_name) as conn:
                hit = conn.execute("SELECT 1 FROM cache WHERE key = ?", (key,)).fetchone()
            if not hit:
                _state["miss"] = True
                raise RuntimeError("fixed filter cache miss: refusing a paid request")
            return _original(*args, **kwargs)

        engine.rerank_filter.llm_infer_fn = cached_only
        original_retrieve = retriever.retrieve

        def checked_retrieve(*args, _original=original_retrieve, _state=state, **kwargs):
            _state["miss"] = False
            result = _original(*args, **kwargs)
            if _state["miss"]:
                raise RuntimeError("fixed filter cache miss was swallowed by the reranker")
            return result

        retriever.retrieve = checked_retrieve


def validate_budget_plan(plan_path, dataset, group):
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    if plan.get("dataset_sha256") != hashlib.sha256(dataset.read_bytes()).hexdigest():
        raise ValueError("budget plan refers to a different dataset")
    for name, digest in plan.get("source_sha256", {}).items():
        if hashlib.sha256(Path(name).read_bytes()).hexdigest() != digest:
            raise ValueError("pilot usage changed after the budget plan")
    if len(plan.get("source_sha256", {})) != 4:
        raise ValueError("budget plan must include all three pilots and their embedding usage")
    groups = plan["group_usd"]
    if (group not in groups or any(not isinstance(value, (int, float)) or value < 0 for value in groups.values())
            or abs(sum(groups.values()) - plan["total_usd"]) > 1e-8
            or max(groups.values()) > 3 or plan["total_usd"] > 8 or plan.get("allowed") is not True):
        raise RuntimeError("dự toán vượt 3 USD/lượt hoặc 8 USD tổng; dừng theo chỉ thị học viên")
    return plan


def run_v2_shared(questions, retrievers, out):
    """Fill v2 filter cache first, then prohibit paid filter calls for its variants."""
    failures = run_questions(questions, {"vihippo": retrievers["vihippo"]}, out)
    if failures:
        return failures
    variants = {name: retriever for name, retriever in retrievers.items() if name != "vihippo"}
    require_fixed_filter_cache(variants, profiles={"v2"})
    return run_questions(questions, variants, out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--group", choices=tuple(GROUPS), required=True)
    parser.add_argument("--out", type=Path, default=Path("outputs/runs/real-reviewed"))
    parser.add_argument("--dataset", type=Path, default=Path("data/viadmin_mhqa.jsonl"),
                        help="reviewed final JSONL; excludes answers and splits from snapshot")
    parser.add_argument("--corpus", type=Path, default=Path("data/corpus_flat"))
    parser.add_argument("--budget-plan", type=Path, help="measured budget plan; defaults to <out>/budget_plan.json")
    args = parser.parse_args(argv)
    require_finished_index("v2")
    if args.group in {"orig", "v2-fixed"}:
        require_finished_index("v2-fixed-reuse" if args.group == "v2-fixed" else args.group)
    from vihippo import config
    from vihippo.corpus import load_corpus
    from vihippo.eval.runner import build_retrievers

    config.load_env()
    questions = reviewed_questions(read_jsonl(args.dataset))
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
    plan = validate_budget_plan(args.budget_plan or args.out / "budget_plan.json", args.dataset, args.group)
    sample_names = ({"orig": ("orig_filter", "orig_ner"), "v2": ("v2_filter",)}.get(args.group, ()))
    llm_calls = sum(272 * plan["samples"][name]["n_calls"] / 20 for name in sample_names)
    llm_input = sum(272 * plan["samples"][name]["input_total"] / 20 for name in sample_names)
    llm_output = sum(272 * plan["samples"][name]["output_total"] / 20 for name in sample_names)
    print("Trước khi gọi: " + json.dumps({"group": args.group, "llm_calls_estimate": llm_calls,
          "llm_input_tokens_estimate": llm_input, "llm_output_tokens_estimate": llm_output,
          "embedding_calls_estimate": estimate["embedding_calls_estimate"],
          "embedding_input_tokens_estimate": estimate["embedding_input_tokens_estimate"],
          "ner_embedding_allowance": ("272 requests and 27200 tokens; actual entities may vary"
                                       if args.group == "orig" else "not applicable"),
          "measured_plan_usd": plan["group_usd"][args.group], "total_usd": plan["total_usd"],
          "samples": plan["samples"]}, ensure_ascii=False), flush=True)
    if args.group == "baseline" and estimate["estimated_usd"] > plan["group_usd"]["baseline"] + 1e-9:
        raise RuntimeError("embedding cache changed; calculate a new budget plan")
    if args.group != "baseline":
        # Never allow the standard factory to rebuild or re-extract an index during this run.
        from vihippo.engine import ViHippoRAG

        def prohibit_index(*_args, **_kwargs):
            raise RuntimeError("prelabel retrieval requires a completed existing index")

        ViHippoRAG.index_corpus = prohibit_index
    retrievers = build_retrievers(list(GROUPS[args.group]), corpus, yes=True)
    if args.group != "baseline":
        if args.group == "v2-fixed":
            def cached_only_embeddings(texts):
                if encoder.missing(texts):
                    raise RuntimeError("fixed query embedding cache miss; no paid call made")
                return encoder(texts)

            use_query_cache(retrievers, cached_only_embeddings)
        else:
            use_query_cache(retrievers, encoder)
        share_v2_filter_cache(retrievers)
        require_fixed_filter_cache(retrievers)
        record_filter_usage(retrievers, args.out / "filter_usage.jsonl")
        record_ner_usage(retrievers, args.out / "ner_usage.jsonl")
    failures = (run_v2_shared(questions, retrievers, args.out) if args.group == "v2"
                else run_questions(questions, retrievers, args.out))
    actual_encoder = retrievers["dense"].encode if args.group == "baseline" else encoder
    with (args.out / "embedding_usage.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(json.dumps({"group": args.group, "input_tokens": actual_encoder.tokens,
                                 "strings": actual_encoder.embedded,
                                 "successful_requests": actual_encoder.requests,
                                 "usage_unknown_requests": actual_encoder.usage_unknown}, ensure_ascii=False) + "\n")
    for method, values in latency_summary(args.out).items():
        print(f"{method}: n={values['n']} median_ms={values['median_ms']:.3f} p90_ms={values['p90_ms']:.3f}")
    print(f"errors={len(failures)}")
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
