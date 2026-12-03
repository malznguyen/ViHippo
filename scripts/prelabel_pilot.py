"""Measure filter usage on the first 20 drafts, without computing relevance scores."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from scripts.prelabel_retrieval import (
    estimate_budget,
    prepare_output,
    record_filter_usage,
    require_finished_index,
    reviewed_questions,
    run_questions,
    use_query_cache,
)
from scripts.qgen.anchors import read_jsonl


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("profile", choices=("orig", "orig-ner", "v2"))
    parser.add_argument("--dataset", type=Path, default=Path("data/viadmin_mhqa.jsonl"))
    parser.add_argument("--out", type=Path, default=Path("outputs/runs/real-reviewed"))
    args = parser.parse_args()
    require_finished_index("orig" if args.profile == "orig-ner" else args.profile)
    from vihippo import config
    from vihippo.corpus import load_corpus
    from vihippo.engine import ViHippoRAG
    from vihippo.eval.runner import build_retrievers
    from vihippo.retrievers.dense import AzureEncoder

    config.load_env()
    all_questions = reviewed_questions(read_jsonl(args.dataset))
    prepare_output(args.out, all_questions)
    questions = all_questions[:20]
    corpus = load_corpus(Path("data/corpus_flat"), reference_date=config.REFERENCE_DATE)
    encoder = AzureEncoder(config.embedding_settings()[1])
    estimate = estimate_budget("orig" if args.profile == "orig-ner" else args.profile, questions, corpus.passages, encoder)
    print("Trước khi gọi pilot: " + json.dumps(estimate, ensure_ascii=False), flush=True)
    if estimate["estimated_usd"] > 3:
        raise RuntimeError("Dự toán pilot vượt 3 USD")

    def no_index(*_args, **_kwargs):
        raise RuntimeError("pilot requires an existing index")

    ViHippoRAG.index_corpus = no_index
    name = {"orig": "hipporag2", "orig-ner": "hipporag1", "v2": "vihippo"}[args.profile]
    retrievers = build_retrievers([name], corpus, yes=True)
    use_query_cache(retrievers, encoder)
    usage_path = args.out / f"pilot_{args.profile}_usage.jsonl"
    if args.profile == "orig-ner":
        engine = retrievers[name].engine
        original = engine.extraction_llm.infer

        def measured(*args, **kwargs):
            answer, metadata, hit = original(*args, **kwargs)
            record = {"profile": "orig-ner", "cache_hit": bool(hit),
                      **{key: metadata.get(key) for key in
                         ("prompt_tokens", "completion_tokens", "reasoning_tokens", "total_tokens")}}
            with usage_path.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(record, ensure_ascii=False) + "\n")
            return answer, metadata, hit

        engine.extraction_llm.infer = measured
    else:
        record_filter_usage(retrievers, usage_path)
    failures = run_questions(questions, retrievers, args.out)
    print(f"{name}: đã chạy {20 - len(failures)}/20; lỗi={len(failures)}", flush=True)
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
