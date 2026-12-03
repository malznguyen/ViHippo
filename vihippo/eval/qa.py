"""Answer saved retrieval results and evaluate QA without running retrieval again."""
from __future__ import annotations

import argparse
import hashlib
import inspect
import json
import os
import re
import sqlite3
import statistics
import time
from collections.abc import Callable
from pathlib import Path

from .. import config
from ..corpus import load_corpus
from .dataset import load_questions
from .metrics import answer_scores

METHODS = ("bm25", "dense", "hybrid", "hybrid+validity", "hipporag1", "hipporag2", "vihippo")

QA_SYSTEM = """Bạn là trợ lý tra cứu văn bản hành chính. CHỈ dựa trên các đoạn được cung cấp.
Trả JSON gồm answer (ngắn, ưu tiên trích nguyên văn), citations (danh sách số thứ tự đoạn),
refused (boolean: true nếu không đủ căn cứ trả lời), explanation (tối đa hai câu).
Chỉ trích dẫn đoạn thực sự hỗ trợ; nêu rõ nếu đoạn cho thấy nội dung đã sửa đổi hoặc hết hiệu lực.
Không dùng kiến thức bên ngoài và không suy đoán. Nếu thiếu căn cứ, từ chối."""

FAITH_SYSTEM = """Bạn kiểm tra mức độ trung thực của câu trả lời so với các đoạn trích dẫn.
Không dùng kiến thức bên ngoài. Trả JSON: supported là full, partial hoặc none; reason giải thích ngắn.
full: mọi thông tin trả lời được hỗ trợ; partial: chỉ một phần; none: không có thông tin nào được hỗ trợ."""


def answer_prompt(question: str, passages: list[dict]) -> list[dict]:
    blocks = [f"[{i}] {p['citation']}\n{p['content']}" for i, p in enumerate(passages, 1)]
    return [{"role": "system", "content": QA_SYSTEM},
            {"role": "user", "content": "Các đoạn:\n\n" + "\n\n".join(blocks) + "\n\nCâu hỏi: " + question}]


def validate_answer(result: object, n_passages: int) -> dict:
    if not isinstance(result, dict):
        raise TypeError("QA response must be an object")
    if not isinstance(result.get("answer"), str) or not isinstance(result.get("refused"), bool):
        raise TypeError("QA response must include answer and refused")
    citations = result.get("citations")
    if (not isinstance(citations, list) or any(type(i) is not int or not 1 <= i <= n_passages for i in citations)
            or len(citations) != len(set(citations))):
        raise ValueError("invalid citation indices")
    if not isinstance(result.get("explanation"), str):
        raise TypeError("QA response must include explanation")
    if len([s for s in re.split(r"(?<=[.!?])\s+", result["explanation"].strip()) if s]) > 2:
        raise ValueError("explanation exceeds two sentences")
    return {key: result[key] for key in ("answer", "citations", "refused", "explanation")}


class PromptCache:
    """Cache validated JSON under the exact deployment and messages."""

    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, value TEXT NOT NULL)")

    def call(self, deployment: str, messages: list[dict], llm: Callable, validate: Callable) -> tuple[dict, bool, float]:
        key = hashlib.sha256(json.dumps([deployment, messages], ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        found = self.db.execute("SELECT value FROM cache WHERE key=?", (key,)).fetchone()
        start = time.perf_counter()
        if found:
            return validate(json.loads(found[0])), True, 0.0
        raw = llm(deployment, messages)
        result = validate(json.loads(raw) if isinstance(raw, str) else raw)
        elapsed = (time.perf_counter() - start) * 1000
        self.db.execute("INSERT INTO cache VALUES (?, ?)", (key, json.dumps(result, ensure_ascii=False)))
        self.db.commit()
        return result, False, elapsed

    def close(self):
        self.db.close()


def generate_answer(question: str, passages: list[dict], llm: Callable, cache: PromptCache,
                    deployment: str) -> dict:
    passages = passages[:5]
    messages = answer_prompt(question, passages)
    result, hit, elapsed = cache.call(deployment, messages, llm, lambda value: validate_answer(value, len(passages)))
    return {**result, "cache_hit": hit, "generation_ms": elapsed}


def validate_faithfulness(value: object) -> dict:
    if not isinstance(value, dict):
        raise TypeError("faithfulness response must be an object")
    if value.get("supported") not in {"full", "partial", "none"} or not isinstance(value.get("reason"), str):
        raise ValueError("invalid faithfulness response")
    return {"supported": value["supported"], "reason": value["reason"]}


def judge_faithfulness(question: str, answer: dict, passages: list[dict], llm: Callable,
                       cache: PromptCache, deployment: str) -> dict | None:
    if answer["refused"]:
        return None
    cited = [passages[i - 1] for i in answer["citations"]]
    evidence = [{"citation": p["citation"], "content": p["content"]} for p in cited]
    messages = [{"role": "system", "content": FAITH_SYSTEM},
                {"role": "user", "content": json.dumps({"question": question, "answer": answer["answer"],
                                                         "cited_passages": evidence}, ensure_ascii=False)}]
    result, hit, elapsed = cache.call(deployment, messages, llm, validate_faithfulness)
    return {**result, "score": {"full": 1.0, "partial": 0.5, "none": 0.0}[result["supported"]],
            "cache_hit": hit, "judge_ms": elapsed}


def estimate_reviewed_qa(questions, ranks, corpus, cache_path, deployment):
    """Count unique uncached prompts; estimate judge input before an uncached answer exists."""
    from ..retrievers.dense import token_counts

    by_id = {q.id: q for q in questions}
    unique = {}
    for rank in ranks:
        q = by_id[rank["id"]]
        passages = [{"pid": pid, "citation": corpus.passages[pid].citation,
                     "content": corpus.passages[pid].content} for pid in rank["top"][:5]]
        messages = answer_prompt(q.question, passages)
        key = hashlib.sha256(json.dumps([deployment, messages], ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        unique.setdefault(key, (q.question, passages, messages))
    cached = {}
    if cache_path.is_file():
        with sqlite3.connect(cache_path) as db:
            cached = dict(db.execute("SELECT key, value FROM cache"))
    answer_calls = judge_calls = input_tokens = 0
    judge_keys = set()
    for key, (question, passages, messages) in unique.items():
        if key not in cached:
            answer_calls += 1
            input_tokens += sum(token_counts([json.dumps(messages, ensure_ascii=False)])) + 100
            # The answer and its citations are not known yet: budget the full top-5 and a short answer.
            judge_calls += 1
            input_tokens += sum(token_counts([FAITH_SYSTEM, question] + [p["content"] for p in passages])) + 300
            continue
        answer = validate_answer(json.loads(cached[key]), len(passages))
        if answer["refused"]:
            continue
        cited = [{"citation": passages[i - 1]["citation"], "content": passages[i - 1]["content"]}
                 for i in answer["citations"]]
        judge_messages = [{"role": "system", "content": FAITH_SYSTEM},
                          {"role": "user", "content": json.dumps({"question": question, "answer": answer["answer"],
                                                                      "cited_passages": cited}, ensure_ascii=False)}]
        judge_key = hashlib.sha256(json.dumps([deployment, judge_messages], ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        if judge_key not in cached and judge_key not in judge_keys:
            judge_keys.add(judge_key)
            judge_calls += 1
            input_tokens += sum(token_counts([json.dumps(judge_messages, ensure_ascii=False)])) + 100
    output_tokens = 400 * (answer_calls + judge_calls)
    return {"unique_answer_prompts": len(unique), "answer_calls": answer_calls, "judge_calls": judge_calls,
            "input_tokens": input_tokens, "output_tokens": output_tokens,
            "estimated_usd": (input_tokens + 6 * output_tokens) / 1_000_000,
            "assumptions": "400 completion tokens per uncached call; unknown judge sees all top-5 passages"}


def evaluate_rows(questions, ranks, corpus, llm, cache, deployment):
    """Score saved rankings; failure rows are explicit and excluded from metric denominators."""
    questions = {q.id: q for q in questions}
    rows = []
    for rank in ranks:
        q = questions[rank["id"]]
        passages = []
        for pid in rank["top"][:5]:
            if pid not in corpus.passages:
                raise ValueError(f"unknown retrieved pid {pid}")
            p = corpus.passages[pid]
            passages.append({"pid": pid, "citation": p.citation, "content": p.content})
        row = {"method": rank["method"], "id": q.id, "source": q.source, "qtype": q.qtype,
               "retrieval_ms": rank.get("elapsed_ms"), "top": [p["pid"] for p in passages]}
        try:
            answer = generate_answer(q.question, passages, llm, cache, deployment)
            faith = judge_faithfulness(q.question, answer, passages, llm, cache, deployment)
            citations = [passages[i - 1]["pid"] for i in answer["citations"]]
            unanswerable = q.qtype == "unanswerable"
            scores = None if unanswerable else answer_scores(answer["answer"], q.answers,
                                                              answer_all=q.extra.get("answer_all") is True)
            row.update(answer=answer, faithfulness=faith, cited_pids=citations, scores=scores,
                       correct_refusal=float(answer["refused"]) if unanswerable else None,
                       false_refusal=float(answer["refused"]) if not unanswerable else None,
                       citation_hits=sum(pid in q.gold_pids for pid in citations) if q.gold_pids else 0,
                       citation_count=len(citations) if q.gold_pids else 0,
                       citation_precision=(sum(pid in q.gold_pids for pid in citations) / len(citations)
                                           if citations and q.gold_pids else None))
        except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
            row["error"] = f"{type(exc).__name__}: {exc}"
        rows.append(row)
    return rows


def _average(values):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def _latency(values):
    values = sorted(v for v in values if v is not None)
    if not values:
        return {"n": 0, "median_ms": None, "p90_ms": None}
    position = (len(values) - 1) * 0.9
    lo = int(position)
    hi = min(lo + 1, len(values) - 1)
    return {"n": len(values), "median_ms": statistics.median(values),
            "p90_ms": values[lo] + (values[hi] - values[lo]) * (position - lo)}


def summarize_qa(rows):
    summary = {}
    for method in dict.fromkeys(r["method"] for r in rows):
        mine = [r for r in rows if r["method"] == method]
        groups = {"all": mine}
        for field in ("source", "qtype"):
            for value in dict.fromkeys(r[field] for r in mine if r.get(field) is not None):
                groups[f"{field}: {value}"] = [r for r in mine if r.get(field) == value]
        summary[method] = {}
        for group, subset in groups.items():
            ok = [r for r in subset if "error" not in r]
            scores = [r["scores"] for r in ok if r["scores"] is not None]
            fresh = [r["answer"]["generation_ms"] for r in ok if not r["answer"]["cache_hit"]]
            n_citations = sum(r["citation_count"] for r in ok)
            n_faith = sum(r["faithfulness"] is not None for r in ok)
            summary[method][group] = {
                "n": len(subset), "n_scored": len(ok), "n_errors": len(subset) - len(ok),
                "n_answerable": len(scores), "n_unanswerable": len(ok) - len(scores), "n_faithfulness": n_faith,
                "em": _average([s["em"] for s in scores]), "f1": _average([s["f1"] for s in scores]),
                "faithfulness": _average([r["faithfulness"]["score"] for r in ok if r["faithfulness"]]),
                "correct_refusal": _average([r["correct_refusal"] for r in ok]),
                "false_refusal": _average([r["false_refusal"] for r in ok]),
                "citation_precision": sum(r["citation_hits"] for r in ok) / n_citations if n_citations else None,
                "n_citations": n_citations,
                "retrieval_latency": _latency([r["retrieval_ms"] for r in ok]),
                "generation_latency": _latency(fresh), "generation_cache_hits": len(ok) - len(fresh),
            }
    return summary


def markdown(summary):
    lines = [("| Phương pháp | Nhóm | n | EM | F1 | Trung thực | Từ chối đúng | Từ chối sai | Trích dẫn | "
              "Truy xuất median / p90 (ms) | Sinh median / p90 (ms) |"),
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    def fmt(value):
        return "—" if value is None else f"{value:.3f}"
    for method, groups in summary.items():
        for group, value in groups.items():
            fields = [fmt(value[k]) for k in ("em", "f1", "faithfulness", "correct_refusal", "false_refusal",
                                             "citation_precision")]
            times = [f"{fmt(value[k]['median_ms'])} / {fmt(value[k]['p90_ms'])}"
                     for k in ("retrieval_latency", "generation_latency")]
            lines.append(f"| {method} | {group} | {value['n_scored']}/{value['n']} | "
                         + " | ".join(fields + times) + " |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--methods", required=True)
    parser.add_argument("--split", choices=("dev", "test"), required=True)
    parser.add_argument("--questions", type=Path)
    parser.add_argument("--corpus", type=Path)
    parser.add_argument("--yes", action="store_true")
    args = parser.parse_args(argv)
    methods = [m.strip() for m in args.methods.split(",") if m.strip()]
    if not methods or len(set(methods)) != len(methods) or any(m not in METHODS for m in methods):
        parser.error("methods must be distinct QA methods: " + ", ".join(METHODS))
    reviewed_run = (args.run / "meta.json").is_file() and not (args.run / "summary.json").is_file()
    meta = (json.loads((args.run / "meta.json").read_text(encoding="utf-8")) if reviewed_run else
            json.loads((args.run / "summary.json").read_text(encoding="utf-8"))["meta"])
    if not reviewed_run and meta.get("split") not in (args.split, "all"):
        raise ValueError("retrieval run split differs from requested split")
    question_path = args.questions or Path("data/viadmin_mhqa.jsonl" if reviewed_run else meta["questions"])
    questions = [q for q in load_questions(question_path) if q.split == args.split]
    if not questions:
        raise ValueError("no questions in requested split")
    by_id = {q.id for q in questions}
    ranks = [json.loads(line) for line in (args.run / "ranks.jsonl").read_text(encoding="utf-8").splitlines()
             if line.strip()]
    ranks = [r for r in ranks if r["method"] in methods and r["id"] in by_id]
    output_dir = args.run
    if reviewed_run:
        from scripts.rank_tuned_test import validate_lock

        tuning = json.loads((args.run / "dev_tuning.json").read_text(encoding="utf-8"))
        validate_lock(question_path, tuning, (config.RRF_WEIGHT_DENSE, config.VALIDITY_MODE, config.DOC_SEED_WEIGHT),
                      run=args.run)
        ranks = [r for r in ranks if r["method"] != "vihippo"]
        selected_path = (args.run / "dev_selected_ranks.jsonl" if args.split == "dev"
                         else args.run / "tuned-test" / "ranks.jsonl")
        ranks += [r for r in (json.loads(line) for line in selected_path.read_text(encoding="utf-8").splitlines())
                  if r["method"] == "vihippo" and r["id"] in by_id and "vihippo" in methods]
        output_dir = args.run / f"qa-{args.split}"
        output_dir.mkdir(parents=True, exist_ok=True)
        prompt_material = QA_SYSTEM + FAITH_SYSTEM + inspect.getsource(answer_prompt) + inspect.getsource(judge_faithfulness)
        current_prompt_hash = hashlib.sha256(prompt_material.encode()).hexdigest()
        if args.split == "test":
            dev_summary = json.loads((args.run / "qa-dev" / "qa_summary.json").read_text(encoding="utf-8"))
            if dev_summary["meta"]["prompt_hash"] != current_prompt_hash:
                raise ValueError("QA prompt changed since dev; lock it before test")
    expected = {(m, q.id) for m in methods for q in questions}
    actual = [(r["method"], r["id"]) for r in ranks]
    if len(actual) != len(set(actual)) or set(actual) != expected:
        raise ValueError("rankings are incomplete or contain duplicate method/question pairs")
    corpus = load_corpus(args.corpus or Path(meta["corpus"]), reference_date=meta.get("reference_date"))
    config.load_env()
    deployment = os.getenv("VIHIPPO_QA_DEPLOYMENT") or os.environ["AZURE_OPENAI_DEPLOYMENT"]
    if reviewed_run:
        estimate = estimate_reviewed_qa(questions, ranks, corpus, args.run / "qa_cache.sqlite", deployment)
        estimated_usd = estimate["estimated_usd"]
        print("Trước khi gọi QA: " + json.dumps(estimate, ensure_ascii=False), flush=True)
        plan = json.loads((args.run / "budget_plan.json").read_text(encoding="utf-8"))
        prior_qa = 0.0
        for split in ("dev", "test"):
            path = args.run / f"qa-{split}" / "usage.jsonl"
            if path.is_file():
                prior_qa += sum((row["prompt_tokens"] + 6 * row["completion_tokens"]) / 1_000_000
                                for row in (json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()))
        if estimated_usd > 3 or plan["total_usd"] + prior_qa + estimated_usd > 8:
            raise RuntimeError("dự toán QA vượt 3 USD/lượt hoặc 8 USD tổng; dừng để báo học viên")
    else:
        estimate = sum((len(q.question) + sum(len(corpus.passages[p].content) for p in r["top"][:5])) // 3 + 600
                       for r in ranks for q in questions if q.id == r["id"])
        estimated_usd = (estimate * 2 + 6 * 800 * len(ranks)) / 1_000_000
        print(f"Tối đa {2 * len(ranks)} lượt LLM (sinh + judge), ước tính {estimate * 2} token đầu vào "
              f"và {800 * len(ranks)} token đầu ra; ước {estimated_usd:.6f} USD; "
              "cache và từ chối có thể giảm số lượt.", flush=True)
    if not args.yes and input("Gọi LLM Azure? [y/N] ").strip().casefold() not in {"y", "yes"}:
        return 1
    from openai import AzureOpenAI

    client = AzureOpenAI(azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
                         api_version=os.environ["AZURE_OPENAI_API_VERSION"], api_key=os.environ["AZURE_OPENAI_API_KEY"])
    incurred = 0.0
    def call(model, messages):
        nonlocal incurred
        if reviewed_run and (incurred >= 3 or plan["total_usd"] + prior_qa + incurred >= 8):
            raise RuntimeError("đã đến giới hạn chi phí QA; dừng trước lượt tiếp theo")
        response = client.chat.completions.create(model=model, messages=messages, response_format={"type": "json_object"})
        if reviewed_run:
            usage = response.usage
            if usage is None:
                raise RuntimeError("provider omitted token usage; cannot safely continue")
            details = getattr(usage, "completion_tokens_details", None)
            record = {"prompt_tokens": usage.prompt_tokens, "completion_tokens": usage.completion_tokens,
                      "reasoning_tokens": getattr(details, "reasoning_tokens", None)}
            incurred += (usage.prompt_tokens + 6 * usage.completion_tokens) / 1_000_000
            with (output_dir / "usage.jsonl").open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(record) + "\n")
        return response.choices[0].message.content
    cache = PromptCache(args.run / "qa_cache.sqlite")
    try:
        rows = evaluate_rows(questions, ranks, corpus, call, cache, deployment)
    finally:
        cache.close()
    (output_dir / "qa.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    summary = summarize_qa(rows)
    prompt_material = QA_SYSTEM + FAITH_SYSTEM + inspect.getsource(answer_prompt) + inspect.getsource(judge_faithfulness)
    prompt_hash = hashlib.sha256(prompt_material.encode()).hexdigest()
    data = {"meta": {"deployment": deployment, "split": args.split, "prompt_hash": prompt_hash,
                     "questions": str(question_path), "generation_latency_excludes_cache_hits": True},
            "summary": summary}
    (output_dir / "qa_summary.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    (output_dir / "qa_summary.md").write_text(markdown(summary), encoding="utf-8")
    return int(any("error" in row for row in rows))


if __name__ == "__main__":
    raise SystemExit(main())
