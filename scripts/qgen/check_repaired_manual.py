"""Offline validation of corrected manual questions and their gold passages."""
from __future__ import annotations

import json
from pathlib import Path

from vihippo.corpus import load_corpus

from .anchors import read_jsonl
from .auto_check import norm


def check(row, passages):
    flags = []
    gold = row.get("gold_pids", [])
    if any(pid not in passages for pid in gold):
        flags.append("unknown_gold")
    answers = row.get("answers", [])
    texts = [norm(passages[pid].content) for pid in gold if pid in passages]
    if row.get("qtype") != "unanswerable" and not row.get("computed"):
        matches = [any(norm(answer) in text for text in texts) for answer in answers]
        if not answers or (not all(matches) if row.get("answer_all") else not any(matches)):
            flags.append("answer_not_supported_by_literal_gold")
    return {"id": row["id"], "flags": flags}


def main():
    corpus = load_corpus(Path("data/corpus_flat"), reference_date="2026-12-03")
    rows = read_jsonl(Path("data/qgen/repaired_manual.jsonl"))
    checked = [check(row, corpus.passages) for row in rows if row.get("student_fixed")]
    Path("data/qgen/repaired_manual_checked.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in checked), encoding="utf-8")
    print(f"checked={len(checked)}; flags={sum(bool(row['flags']) for row in checked)}")


if __name__ == "__main__":
    main()
