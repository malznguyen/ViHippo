"""Chạy đánh giá truy xuất: mỗi phương pháp × mỗi câu hỏi → Recall@5, nDCG@10, MRR.

    python -m vihippo.eval.runner --questions data/demo/questions.jsonl --methods bm25
    python -m vihippo.eval.runner --questions ... --methods bm25,dense,hybrid,hipporag2,vihippo

Kết quả ghi vào outputs/runs/<thời điểm>/:
    ranks.jsonl    thứ hạng từng câu (top-`depth` pid + hạng của từng gold pid), để phân tích lỗi
    summary.json   trung bình theo phương pháp, tách nhóm "graph" / "manual" / "all"
    summary.md     bảng Markdown dán thẳng vào đề án
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from collections.abc import Callable
from pathlib import Path

from .. import config as C
from ..corpus import Corpus, load_corpus
from ..retrievers.base import Retriever
from .dataset import SOURCES, Question, load_questions, unknown_gold
from .metrics import gold_ranks, mean, retrieval_scores

METRICS = ("recall@5", "ndcg@10", "mrr")
HIPPO_METHODS = ("hipporag1", "hipporag2", "vihippo", "vihippo-nofuse", "vihippo-no-structchunk", "vihippo-no-rules",
                 "vihippo-uniform-weights", "vihippo-no-validity", "hipporag2-legacy", "vihippo-doc",
                 "vihippo-legacy", "vihippo-inherit")
LEGACY_METHODS = {"hipporag2-legacy", "vihippo-doc", "vihippo-legacy", "vihippo-inherit"}
METHODS = ("bm25", "dense", "hybrid", "hybrid+validity", *HIPPO_METHODS)


def passage_texts(corpus: Corpus) -> dict[str, str]:
    """Cùng chuỗi `content` mà HippoRAG lập chỉ mục (có tiêu đề ngữ cảnh), để so sánh công bằng."""
    return {pid: p.content for pid, p in corpus.passages.items()}


def build_retrievers(names: list[str], corpus: Corpus, yes: bool = False,
                     index_stats: dict | None = None) -> dict[str, Retriever]:
    from ..retrievers.bm25 import BM25Retriever

    texts = passage_texts(corpus)
    built: dict[str, Retriever] = {}
    cache: dict[str, object] = {}

    def dense():
        if "dense" not in cache:
            from ..retrievers.dense import AzureEncoder, DenseRetriever, default_encoder, validate_lengths

            encoder = default_encoder()
            if isinstance(encoder, AzureEncoder):
                pending = encoder.missing(list(texts.values()))
                counts = validate_lengths(pending)
                print(f"dense: {len(pending)} đoạn cần embedding, ước tính {sum(counts)} token.")
                if pending and not yes and input("Gọi Azure embedding? [y/N] ").strip().casefold() not in {"y", "yes"}:
                    raise RuntimeError("Đã huỷ embedding")
            cache["dense"] = DenseRetriever(texts, encode=encoder)
        return cache["dense"]

    def bm25():
        if "bm25" not in cache:
            cache["bm25"] = BM25Retriever(texts)
        return cache["bm25"]

    def engine(profile):
        if profile not in cache:
            from ..engine import ViHippoRAG

            index_corpus = corpus
            if profile in {"v2-fixed", "v2-fixed-reuse"}:
                from ..chunking import fixed_corpus

                index_corpus = fixed_corpus(corpus)
            eng = ViHippoRAG(index_corpus, profile=profile)
            state_paths = [Path(eng.openie_state_path), Path(eng.openie_results_path)]
            existing = next((p for p in state_paths if p.is_file()), None)
            known = set()
            if existing:
                state = json.loads(existing.read_text(encoding="utf-8"))
                known = {"chunk-" + hashlib.md5(row["passage"].encode(), usedforsecurity=False).hexdigest()
                         for row in state["docs"]}
            required = {"chunk-" + hashlib.md5(p.content.encode(), usedforsecurity=False).hexdigest()
                        for p in index_corpus.passages.values()}
            missing = len(required - known)
            if missing and getattr(eng, "_azure_embedding", False):
                raise RuntimeError(f"Hồ sơ {profile}: thiếu OpenIE cho {missing} đoạn; dừng, không gọi lại OpenIE")
            if missing:
                print(f"Hồ sơ {profile}: {missing} đoạn cần gọi OpenIE.")
                if not yes and input("Tiếp tục lập chỉ mục? [y/N] ").strip().casefold() not in {"y", "yes"}:
                    raise RuntimeError("Đã huỷ lập chỉ mục")
            if (profile == "orig" and not getattr(eng, "_graph_state_available", True)
                    and eng.chunk_embedding_store.get_all_ids()):
                eng.global_config.force_index_from_scratch = True
            started = time.perf_counter()
            reused = not missing and getattr(eng, "_graph_state_available", False)
            if not reused:
                eng.index_corpus(yes=yes)
            elapsed = time.perf_counter() - started
            openie = getattr(eng, "openie", None)
            if openie is not None:
                openie.save_failures()
            info = {"elapsed_seconds": round(elapsed, 3), "reused_existing_index": reused,
                    "openie_chunks": missing,
                    "openie_failures": len(getattr(openie, "failures", {})),
                    "llm_calls": dict(getattr(openie, "counts", {"cache_hit": 0, "cache_miss": 0}))}
            if index_stats is not None:
                index_stats[profile] = info
            print(f"Hồ sơ {profile}: {info['openie_failures']} đoạn lỗi OpenIE.")
            cache[profile] = eng
        return cache[profile]

    factories: dict[str, Callable[[], Retriever]] = {"bm25": bm25, "dense": dense}
    for name in names:
        if name in factories:
            built[name] = factories[name]()
        elif name in ("hybrid", "hybrid+validity"):
            from ..retrievers.hybrid import HybridRetriever

            hybrid = HybridRetriever([bm25(), dense()])
            if name == "hybrid+validity":
                from ..validity import ValidityRetriever

                built[name] = ValidityRetriever(hybrid, corpus, C.VALIDITY_MODE)
            else:
                built[name] = hybrid
        elif name in HIPPO_METHODS:
            from ..retrievers.hippo import HippoRetriever

            profile = ("legacy-v1" if name in LEGACY_METHODS else "orig" if name in {"hipporag1", "hipporag2"}
                       else "v2-fixed-reuse" if name == "vihippo-no-structchunk" else "v2")
            if name == "hipporag1":
                from ..retrievers.hipporag1 import HippoRAG1Retriever

                built[name] = HippoRAG1Retriever(engine(profile))
            else:
                eng = engine(profile)
                built[name] = HippoRetriever(eng, name)
                if profile in {"v2-fixed", "v2-fixed-reuse"}:
                    from ..chunking import ChunkMappedRetriever

                    built[name] = ChunkMappedRetriever(built[name], eng.corpus)
        else:
            raise ValueError(f"unknown method {name!r}; choose from {', '.join(METHODS)}")
    return built


def evaluate(
    questions: list[Question], retrievers: dict[str, Retriever], depth: int = 20
) -> tuple[list[dict], dict[str, dict[str, dict[str, float]]]]:
    rows = []
    for name, retriever in retrievers.items():
        for q in questions:
            started = time.perf_counter()
            ranked = [pid for pid, _ in retriever.retrieve(q.question, depth)]
            rows.append(
                {
                    "method": name,
                    "id": q.id,
                    "source": q.source,
                    "hops": q.hops,
                    "qtype": q.qtype,
                    "scores": None if q.qtype == "unanswerable" else retrieval_scores(ranked, q.gold_pids),
                    "gold_ranks": gold_ranks(ranked, q.gold_pids),
                    "top": ranked,
                    "elapsed_ms": round((time.perf_counter() - started) * 1000, 1),
                }
            )
    return rows, summarize(rows)


def summarize(rows: list[dict]) -> dict[str, dict[str, dict[str, float]]]:
    summary: dict[str, dict[str, dict[str, float]]] = {}
    for method in dict.fromkeys(r["method"] for r in rows):
        mine = [r for r in rows if r["method"] == method]
        groups = {"all": mine, **{s: [r for r in mine if r["source"] == s] for s in SOURCES}}
        for field in ("qtype", "hops"):
            for value in dict.fromkeys(r.get(field) for r in mine if r.get(field) is not None):
                groups[f"{field}: {value}"] = [r for r in mine if r.get(field) == value]
        summary[method] = {}
        for group, subset in groups.items():
            if subset:
                scored = [r["scores"] for r in subset if r["scores"] is not None]
                summary[method][group] = {
                    **mean(scored), "n": len(scored), "n_unanswerable": len(subset) - len(scored)
                }
    return summary


def to_markdown(summary: dict[str, dict[str, dict[str, float]]]) -> str:
    lines = []
    for group in dict.fromkeys(group for groups in summary.values() for group in groups):
        present = [(m, s[group]) for m, s in summary.items() if group in s]
        if not present:
            continue
        n = present[0][1]["n"]
        n_unanswerable = present[0][1]["n_unanswerable"]
        lines += [f"### Nhóm: {group} (n = {n}, n_unanswerable = {n_unanswerable})", "", "| Phương pháp | " + " | ".join(METRICS) + " |"]
        lines.append("|---|" + "---:|" * len(METRICS))
        for method, scores in present:
            lines.append(f"| {method} | " + " | ".join(f"{scores[m]:.3f}" if m in scores else "—" for m in METRICS) + " |")
        lines.append("")
    return "\n".join(lines)


def write_run(out_dir: Path, rows: list[dict], summary: dict, meta: dict) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "ranks.jsonl").open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    (out_dir / "summary.json").write_text(
        json.dumps({"meta": meta, "summary": summary}, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out_dir / "summary.md").write_text(to_markdown(summary), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--questions", type=Path, required=True)
    parser.add_argument("--corpus", type=Path, default=C.CORPUS_DIR)
    parser.add_argument("--methods", default="bm25", help=f"phân tách bằng dấu phẩy: {', '.join(METHODS)}")
    parser.add_argument("--split", choices=("dev", "test", "all"), default="all")
    parser.add_argument("--yes", action="store_true", help="đồng ý lập chỉ mục cần OpenIE")
    parser.add_argument("--depth", type=int, default=20, help="số pid giữ lại mỗi câu (>= 10 cho nDCG@10)")
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    if args.depth < 10:
        parser.error("--depth must be at least 10 (nDCG@10)")

    C.load_env()
    corpus = load_corpus(args.corpus, reference_date=C.REFERENCE_DATE)
    questions = load_questions(args.questions)
    if args.split != "all":
        questions = [q for q in questions if q.split == args.split]
    bad = unknown_gold(questions, set(corpus.passages))
    if bad:
        for qid, pids in bad.items():
            print(f"{qid}: gold pid không có trong kho: {', '.join(pids)}", file=sys.stderr)
        return 2

    methods = [m.strip() for m in args.methods.split(",") if m.strip()]
    if any(m != "bm25" for m in methods) and C.embedding_settings()[0] == "azure":
        from ..retrievers.dense import validate_lengths

        counts = validate_lengths([q.question for q in questions])
        print(f"Truy vấn: {len(questions)} câu, ít nhất {sum(counts)} token embedding; "
              "các chuỗi thực thể truy vấn có thể phát sinh thêm.")
        if not args.yes and input("Tiếp tục dùng Azure embedding? [y/N] ").strip().casefold() not in {"y", "yes"}:
            raise RuntimeError("Đã huỷ embedding")
    index_stats = {}
    rows, summary = evaluate(questions, build_retrievers(methods, corpus, yes=args.yes,
                                                        index_stats=index_stats), depth=args.depth)
    out_dir = args.out or C.RUNS_DIR / time.strftime("%Y%m%d-%H%M%S")
    meta = {
        "questions": str(args.questions),
        "split": args.split,
        "corpus": str(args.corpus),
        "n_questions": len(questions),
        "n_passages": len(corpus.passages),
        "methods": methods,
        "index_profiles": index_stats,
        "embedding_model": C.embedding_settings()[1] if any(m != "bm25" for m in methods) else None,
        "reference_date": C.REFERENCE_DATE,
    }
    write_run(out_dir, rows, summary, meta)
    print(to_markdown(summary))
    print(f"Đã ghi kết quả vào {out_dir}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
