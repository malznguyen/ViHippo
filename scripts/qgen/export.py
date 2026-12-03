"""Export student-reviewed graph and manual questions, with a seeded stratified split."""
from __future__ import annotations

import argparse
import csv
import json
import random
from collections import defaultdict
from pathlib import Path

from vihippo.corpus import load_corpus
from vihippo.eval.dataset import parse_question, unknown_gold

from .anchors import read_jsonl

SEED = 20261203


def stratified_split(rows, dev_size=60, seed=SEED):
    if not 0 <= dev_size <= len(rows):
        raise ValueError("invalid dev size")
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("duplicate question ids")
    groups = defaultdict(list)
    for row in rows:
        groups[(row["qtype"], row["source"])].append(row)
    rng = random.Random(seed)
    keys = sorted(groups)
    rng.shuffle(keys)
    exact = {key: len(groups[key]) * dev_size / len(rows) for key in keys} if rows else {}
    quota = {key: int(exact[key]) for key in keys}
    for key in sorted(keys, key=lambda k: -(exact[k] - quota[k]))[:dev_size - sum(quota.values())]:
        quota[key] += 1
    assigned = []
    for key in keys:
        items = sorted(groups[key], key=lambda r: r["id"])
        rng.shuffle(items)
        assigned.extend({**row, "split": "dev" if i < quota[key] else "test"} for i, row in enumerate(items))
    rng.shuffle(assigned)
    return assigned


def read_review(path):
    if path.suffix.lower() == ".xlsx":
        try:
            import openpyxl
        except ImportError as exc:
            raise RuntimeError("Install openpyxl to read the reviewed XLSX, or provide the CSV") from exc
        book = openpyxl.load_workbook(path, read_only=True, data_only=True)
        try:
            values = iter(book.active.values)
            headers = next(values)
            return [dict(zip(headers, row, strict=True)) for row in values if row[0] is not None]
        finally:
            book.close()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def reviewed_graph(graph, review):
    review_by_id = {str(r["id"]): r for r in review}
    if len(review_by_id) != len(review):
        raise ValueError("duplicate ids in review")
    if set(review_by_id) != {r["seed_id"] for r in graph}:
        raise ValueError("review ids do not match graph ids")
    output = []
    for item in graph:
        review_row = review_by_id[item["seed_id"]]
        valid = str(review_row.get("student_valid") or "").strip().casefold()
        if valid not in {"đ", "đúng", "s", "sai"}:
            raise ValueError(f"{item['seed_id']}: student_valid must be Đ or S")
        if valid in {"s", "sai"}:
            continue
        draft = item["draft"]
        result = {"id": item["seed_id"], "question": draft["question"],
                  "answers": [] if item["seed"]["qtype"] == "unanswerable" else draft["answers"],
                  "gold_pids": draft["gold_pids"], "source": "graph", "qtype": item["seed"]["qtype"],
                  "hops": item["seed"]["hops"]}
        for field in ("answer_all", "computed", "as_of", "question_original", "student_fixed", "student_fix_note",
                      "fixed_by", "gold_pids_original"):
            if field in draft:
                result[field] = draft[field]
        fix = str(review_row.get("student_fix") or "").strip()
        if fix:
            try:
                changes = json.loads(fix)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{result['id']}: student_fix must be a JSON object with corrected fields") from exc
            allowed = {"question", "answers", "gold_pids", "qtype", "hops", "answer_all", "computed", "as_of"}
            if not isinstance(changes, dict) or not changes.keys() <= allowed:
                raise ValueError(f"{result['id']}: invalid student_fix fields")
            result.update(changes)
        output.append(result)
    return output


def prepare(graph, review, manual, dev_size=60, expected_graph=222, expected_manual=50, seed=SEED):
    graph_rows = reviewed_graph(graph, review)
    if any(row.get("student_reviewed") is not True or row.get("source") != "manual" for row in manual):
        raise ValueError("all manual questions must be student_reviewed and have source=manual")
    if len(graph_rows) != expected_graph or len(manual) != expected_manual:
        raise ValueError(f"expected {expected_graph} reviewed graph and {expected_manual} manual questions; "
                         f"got {len(graph_rows)} and {len(manual)}")
    rows = stratified_split(graph_rows + manual, dev_size, seed)
    for row in rows:
        if (not isinstance(row.get("question"), str) or not row["question"].strip()
                or not isinstance(row.get("answers"), list)
                or not all(isinstance(v, str) and v.strip() for v in row["answers"])
                or not isinstance(row.get("gold_pids"), list)
                or not all(isinstance(v, str) and v.strip() for v in row["gold_pids"])
                or not isinstance(row.get("qtype"), str) or not row["qtype"].strip()
                or type(row.get("hops")) is not int or not 1 <= row["hops"] <= 3):
            raise ValueError(f"{row['id']}: invalid question, answers, gold_pids, qtype or hops")
        parse_question(row)
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", type=Path, default=Path("data/qgen/final_graph.jsonl"))
    parser.add_argument("--review", type=Path, default=Path("data/qgen/review_graph_222.xlsx"))
    parser.add_argument("--manual", type=Path, default=Path("data/qgen/manual_50.jsonl"))
    parser.add_argument("--repaired", action="store_true", help="use previously applied student repairs")
    parser.add_argument("--corpus", type=Path, default=Path("data/corpus_flat"))
    parser.add_argument("--out", type=Path, default=Path("data/viadmin_mhqa.jsonl"))
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args(argv)
    graph = read_jsonl(Path("data/qgen/repaired_graph.jsonl") if args.repaired else args.graph)
    manual = read_jsonl(Path("data/qgen/repaired_manual.jsonl") if args.repaired else args.manual)
    # Repaired records have already been checked against every review ID and student decision.
    review = ([{"id": row["seed_id"], "student_valid": "Đ"} for row in graph]
              if args.repaired else read_review(args.review))
    rows = prepare(graph, review, manual, seed=args.seed)
    corpus = load_corpus(args.corpus, reference_date="2026-12-03")
    invalid = unknown_gold([parse_question(r) for r in rows], set(corpus.passages))
    if invalid:
        raise ValueError(f"unknown gold pids: {invalid}")
    args.out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(f"Exported {len(rows)} questions: dev 60, test {len(rows) - 60}, seed {args.seed}")


if __name__ == "__main__":
    main()
