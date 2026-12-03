"""Sample held-out errors and explain observable retrieval/answer failure stages."""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from scripts.prelabel_retrieval import require_finished_index, require_fixed_filter_cache, use_query_cache
from scripts.qgen.anchors import read_jsonl
from scripts.rank_tuned_test import validate_lock
from vihippo import config
from vihippo.eval.dataset import load_questions
from vihippo.eval.metrics import gold_ranks


def select_failures(questions, rankings, qa, *, limit=30, seed=20261203):
    by_type = defaultdict(list)
    for q in questions:
        if q.split != "test" or not q.gold_pids:
            continue
        rank, answer = rankings[q.id], qa[q.id]
        retrieval_failed = not set(q.gold_pids).issubset(rank["top"][:5])
        qa_failed = answer.get("scores") is not None and answer["scores"]["em"] == 0
        if retrieval_failed or qa_failed:
            by_type[q.qtype].append(q)
    rng = random.Random(seed)
    for values in by_type.values():
        values.sort(key=lambda item: item.id)
        rng.shuffle(values)
    output = []
    while len(output) < limit and any(by_type.values()):
        for kind in sorted(by_type):
            if by_type[kind] and len(output) < limit:
                output.append(by_type[kind].pop())
    return output


def classify(trace, gold, qa_row, openie_failed=False, filter_parse_failed=False):
    def in_top5(ranking):
        return bool(set(gold).intersection(pid for pid, _ in ranking[:5]))

    if openie_failed:
        return "OpenIE lỗi trên đoạn vàng"
    if filter_parse_failed:
        return "LLM lọc bộ ba sai định dạng"
    if trace.fallback == "dense" and not trace.seeds:
        return "Nhận diện thực thể hoặc hạt giống"
    if in_top5(trace.ppr_ranking) and not in_top5(trace.fused_ranking):
        return "RRF kéo tụt"
    if in_top5(trace.fused_ranking) and not in_top5(trace.ranking):
        return "Lọc hiệu lực làm tụt hạng"
    if in_top5(trace.ranking) and qa_row.get("scores") is not None and qa_row["scores"]["em"] == 0:
        return "Cần xem đáp án dù truy xuất có đoạn vàng"
    return "Chưa đủ căn cứ phân loại"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=Path("data/viadmin_mhqa.jsonl"))
    parser.add_argument("--run", type=Path, default=Path("outputs/runs/real-reviewed"))
    parser.add_argument("--out", type=Path, default=Path("data/error_analysis.md"))
    args = parser.parse_args()
    require_finished_index("v2")
    tuning = json.loads((args.run / "dev_tuning.json").read_text(encoding="utf-8"))
    validate_lock(args.dataset, tuning, (config.RRF_WEIGHT_DENSE, config.VALIDITY_MODE, config.DOC_SEED_WEIGHT),
                  run=args.run)
    qa_summary = json.loads((args.run / "qa-test" / "qa_summary.json").read_text(encoding="utf-8"))
    if qa_summary["meta"]["split"] != "test":
        raise ValueError("test QA is not complete")
    questions = load_questions(args.dataset)
    rankings = {r["id"]: r for r in read_jsonl(args.run / "tuned-test" / "ranks.jsonl") if r["method"] == "vihippo"}
    qa = {r["id"]: r for r in read_jsonl(args.run / "qa-test" / "qa.jsonl") if r["method"] == "vihippo"}
    needed = {q.id for q in questions if q.split == "test"}
    if set(rankings) != needed or set(qa) != needed or any("error" in row for row in qa.values()):
        raise ValueError("test ViHippo rankings or QA are incomplete")
    selected = select_failures(questions, rankings, qa)
    from vihippo.corpus import load_corpus
    from vihippo.engine import ViHippoRAG
    from vihippo.eval.runner import build_retrievers
    from vihippo.fixed_reuse import chunk_key
    from vihippo.retrievers.dense import AzureEncoder
    from vihippo.retrievers.hippo import retrieve_pipeline

    config.load_env()
    corpus = load_corpus(Path("data/corpus_flat"), reference_date=config.REFERENCE_DATE)

    def no_index(*_args, **_kwargs):
        raise RuntimeError("error analysis cannot rebuild an index")

    ViHippoRAG.index_corpus = no_index
    retrievers = build_retrievers(["vihippo"], corpus, yes=True)
    encoder = AzureEncoder(config.embedding_settings()[1])

    def cached_embeddings(texts):
        if encoder.missing(texts):
            raise RuntimeError("trace embedding cache miss; no paid call made")
        return encoder(texts)

    use_query_cache(retrievers, cached_embeddings)
    require_fixed_filter_cache(retrievers, profiles={"v2"})
    retriever = retrievers["vihippo"]
    original_parse = retriever.engine.rerank_filter.parse_filter
    parse_state = {"failed": False}

    def track_filter_parse(response):
        captured = io.StringIO()
        with contextlib.redirect_stdout(captured):
            result = original_parse(response)
        if "Error parsing field fact_after_filter" in captured.getvalue():
            parse_state["failed"] = True
        return result

    retriever.engine.rerank_filter.parse_filter = track_filter_parse
    failure_path = retriever.engine.openie.output_path
    failure_data = json.loads(failure_path.read_text(encoding="utf-8")) if failure_path.is_file() else None
    failed_chunks = set(failure_data["chunks"]) if failure_data else set()
    print("Dự toán trace: 0 lượt LLM, 0 token; 0 lượt embedding, 0 token; 0 USD (chỉ cache).", flush=True)
    rows = []
    for q in selected:
        parse_state["failed"] = False
        # The wrapper surfaces cache misses even if HippoRAG's filter catches them internally.
        retriever.retrieve(q.question, 20)
        trace = retrieve_pipeline(retriever.engine, q.question, "vihippo", graphs=retriever)
        ranks = {name: gold_ranks([pid for pid, _ in values], q.gold_pids) for name, values in (
            ("PPR", trace.ppr_ranking), ("vector", trace.vector_ranking),
            ("RRF", trace.fused_ranking), ("hiệu lực", trace.ranking))}
        openie_failed = any(chunk_key(corpus.passages[pid].content) in failed_chunks for pid in q.gold_pids)
        rows.append({"id": q.id, "qtype": q.qtype, "question": q.question,
                     "cause": classify(trace, q.gold_pids, qa[q.id], openie_failed, parse_state["failed"]),
                     "gold_ranks": ranks,
                     "seeds": trace.seeds, "time_scope": str(trace.time_scope), "fallback": trace.fallback,
                     "openie_failure_on_gold": openie_failed if failure_data is not None else None,
                     "filter_parse_failed": parse_state["failed"]})
    counts = Counter(row["cause"] for row in rows)
    lines = ["# Phân tích lỗi ViHippo trên test", "", f"Mẫu {len(rows)} câu, seed 20261203; ưu tiên phủ qtype.",
             "Phân loại là dấu hiệu quan sát được, không tự kết luận lỗi parser/OpenIE hay nhãn khi thiếu bằng chứng.",
             "", "| Dấu hiệu | Số câu |", "|---|---:|"]
    lines += [f"| {name} | {count} |" for name, count in counts.most_common()]
    for row in rows:
        lines += ["", f"## {row['id']} ({row['qtype']})", f"- Câu hỏi: {row['question']}",
                  f"- Dấu hiệu: {row['cause']}; time_scope: {row['time_scope']}; fallback: {row['fallback']}",
                  f"- Hạng gold theo tầng: {json.dumps(row['gold_ranks'], ensure_ascii=False)}",
                  f"- Hạt giống: {json.dumps(row['seeds'], ensure_ascii=False, default=str)}",
                  (f"- OpenIE lỗi trên gold: {row['openie_failure_on_gold']}; "
                   f"lọc sai định dạng: {row['filter_parse_failed']}; lỗi parser văn bản: chưa kiểm chứng tự động.")]
    args.out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    (args.run / "error_analysis.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(f"Wrote {len(rows)} error traces")


if __name__ == "__main__":
    main()
