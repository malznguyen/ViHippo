"""Estimate dev and test QA costs from saved rankings without calling an LLM."""
from __future__ import annotations

import hashlib
import inspect
import json
import os
from pathlib import Path

from vihippo import config
from vihippo.corpus import load_corpus
from vihippo.eval import qa
from vihippo.eval.dataset import load_questions


def main():
    run = Path("outputs/runs/real-reviewed")
    dataset = Path("data/viadmin_mhqa.jsonl")
    config.load_env()
    questions = load_questions(dataset)
    corpus = load_corpus(Path("data/corpus_flat"), reference_date=config.REFERENCE_DATE)
    deployment = os.getenv("VIHIPPO_QA_DEPLOYMENT") or os.environ["AZURE_OPENAI_DEPLOYMENT"]
    raw = [json.loads(line) for line in (run / "ranks.jsonl").read_text(encoding="utf-8").splitlines()]
    plan = json.loads((run / "budget_plan.json").read_text(encoding="utf-8"))
    results = {}
    for split in ("dev", "test"):
        subset = [q for q in questions if q.split == split]
        ids = {q.id for q in subset}
        ranks = [r for r in raw if r["id"] in ids and r["method"] in qa.METHODS and r["method"] != "vihippo"]
        selected = run / ("dev_selected_ranks.jsonl" if split == "dev" else "tuned-test/ranks.jsonl")
        ranks += [r for r in (json.loads(line) for line in selected.read_text(encoding="utf-8").splitlines())
                  if r["id"] in ids and r["method"] == "vihippo"]
        if len(ranks) != len(subset) * len(qa.METHODS):
            raise ValueError(f"incomplete {split} rankings")
        results[split] = qa.estimate_reviewed_qa(subset, ranks, corpus, run / "qa_cache.sqlite", deployment)
    prompt = qa.QA_SYSTEM + qa.FAITH_SYSTEM + inspect.getsource(qa.answer_prompt) + inspect.getsource(qa.judge_faithfulness)
    report = {"dataset_sha256": hashlib.sha256(dataset.read_bytes()).hexdigest(),
              "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(), "qa_called": False,
              "retrieval_total_usd": plan["total_usd"], "qa": results,
              "projected_total_usd": plan["total_usd"] + sum(item["estimated_usd"] for item in results.values()),
              "note": ("Judge input assumes all top-5 passages and non-refusal; 400 completion tokens per call. "
                       "Actual citations, refusals, cache hits and token usage may change cost.")}
    out = Path("data/eval/qa_budget_estimate.json")
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
