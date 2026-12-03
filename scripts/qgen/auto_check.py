"""Check generated drafts offline against corpus passages and reference paths."""
from __future__ import annotations

import argparse
import json
import re
import unicodedata
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path

from vihippo.corpus import load_corpus
from vihippo.retrievers.bm25 import BM25Retriever

from .anchors import read_jsonl


def norm(value):
    value = unicodedata.normalize("NFC", value).casefold()
    value = re.sub(r"\d+", lambda match: str(int(match.group())), value)
    return " ".join(value.split())


def literal_norm(value):
    return " ".join(unicodedata.normalize("NFC", value).casefold().split())


def check(row, corpus, bm25):
    draft, seed = row["draft"], row["seed"]
    flags = []
    if row.get("generation_status") == "rejected":
        flags.append("generation_rejected")
    question = draft.get("question", "")
    answers = draft.get("answers", [])
    gold = draft.get("gold_pids", [])
    if not isinstance(question, str) or not question.strip():
        flags.append("question_missing")
        question = ""
    max_answers = 4 if seed["qtype"] == "aggregate" and draft.get("answer_all") is True else 3
    if not isinstance(answers, list) or not 1 <= len(answers) <= max_answers or not all(isinstance(x, str) and x for x in answers):
        flags.append("invalid_answers")
        answers = []
    if not isinstance(gold, list) or not all(isinstance(x, str) for x in gold):
        flags.append("invalid_gold")
        gold = []
    if draft.get("qtype") != seed["qtype"]:
        flags.append("qtype_mismatch")
    if draft.get("hops") != seed["hops"]:
        flags.append("hops_mismatch")
    if any(p not in corpus.passages for p in gold):
        flags.append("unknown_gold")
    if any(p not in seed["pids"] for p in gold):
        flags.append("gold_outside_seed")
    if any(norm(a) in norm(question) for a in answers):
        flags.append("answer_in_question")
    top = []
    if seed["qtype"] == "unanswerable":
        if gold:
            flags.append("unanswerable_has_gold")
        top = [pid for pid, _ in bm25.retrieve(question, k=20)]
        # The absence marker is a label, not a predicted answer span to search for.
        search_answers = [a for a in answers if norm(a) != "không có thông tin"]
        if any(norm(a) in norm(p.content) for a in search_answers for p in corpus.passages.values()):
            flags.append("answer_exists_in_corpus")
        if row["seed_id"].startswith("b"):
            terms = draft.get("search_terms")
            if not isinstance(terms, list) or not 2 <= len(terms) <= 4 or any(
                not isinstance(term, str) or len(term.strip()) < 3 for term in terms
            ):
                flags.append("invalid_search_terms")
    else:
        if not gold:
            flags.append("missing_gold")
        if any(not any(norm(a) in norm(corpus.passages[p].text) for p in gold if p in corpus.passages)
               for a in answers):
            flags.append("answer_not_in_gold")
        if len(gold) != seed["hops"]:
            flags.append("gold_hops_mismatch")
        if seed["qtype"] == "aggregate":
            if draft.get("answer_all") is not True:
                flags.append("aggregate_requires_all")
            if any(not any(literal_norm(a) in literal_norm(corpus.passages[p].content)
                           for p in gold if p in corpus.passages) for a in answers):
                flags.append("aggregate_component_not_verbatim")
        if seed["qtype"] == "comparison" and draft.get("answer_all") is True and len(answers) != 2:
            flags.append("comparison_requires_two_components")
    if seed["qtype"] == "historical":
        as_of = str(draft.get("as_of") or "")
        if not as_of and "trước khi sửa đổi" not in norm(question):
            flags.append("missing_time")
        effective = (seed.get("relation") or {}).get("effective_from")
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", as_of) and effective:
            try:
                if date.fromisoformat(as_of) >= date.fromisoformat(effective):
                    flags.append("time_after_change")
            except ValueError:
                flags.append("invalid_time")
    terms = draft.get("search_terms", []) if seed["qtype"] == "unanswerable" else []
    hits = {term: [pid for pid, passage in corpus.passages.items() if norm(term) in norm(passage.content)]
            for term in terms if isinstance(term, str) and term.strip()}
    return {"seed_id": row["seed_id"], "draft": draft, "seed": seed, "flags": flags,
            "bm25_top20": top, "keyword_hits": hits}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", nargs="+", type=Path, default=[Path("data/qgen/generated.jsonl"),
                                                                    Path("data/qgen/supplement_generated.jsonl")])
    parser.add_argument("--output", type=Path, default=Path("data/qgen/auto_checked.jsonl"))
    args = parser.parse_args()
    corpus = load_corpus(Path("data/corpus_flat"), reference_date="2026-12-03")
    bm25 = BM25Retriever({pid: p.content for pid, p in corpus.passages.items()})
    rows = [r for path in args.input for r in read_jsonl(path)]
    rows.sort(key=lambda r: r["seed_id"])
    results = [check(row, corpus, bm25) for row in rows]
    previous = []
    for row in results:
        q = norm(row["draft"].get("question", ""))
        gold = tuple(sorted(row["draft"].get("gold_pids", [])))
        if any((gold and gold == old_gold) or (q and old_q and SequenceMatcher(None, q, old_q).ratio() >= 0.9)
               for old_gold, old_q in previous):
            row["flags"].append("near_duplicate")
        elif not row["flags"]:
            previous.append((gold, q))
    args.output.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in results), encoding="utf-8")
    print(f"checked={len(results)} accepted={sum(not r['flags'] for r in results)}")


if __name__ == "__main__":
    main()
