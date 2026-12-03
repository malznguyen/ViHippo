"""Compare student and original judge labels on the graph review set."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from .anchors import read_jsonl
from .export import read_review


def compare(review, judges):
    by_id = {row["seed_id"]: row["judgment"] for row in judges}
    if len(by_id) != len(judges) or {str(row["id"]) for row in review} != set(by_id):
        raise ValueError("review and judge IDs must match exactly")
    matrix = Counter()
    disagreements = []
    for row in review:
        label = str(row.get("student_valid") or "").strip().casefold()
        if label not in {"đ", "đúng", "s", "sai"}:
            raise ValueError(f"{row['id']}: missing or invalid student label")
        student = label in {"đ", "đúng"}
        judge = by_id[str(row["id"])].get("valid")
        if not isinstance(judge, bool):
            raise TypeError(f"{row['id']}: invalid judge label")
        matrix[(student, judge)] += 1
        if student != judge:
            disagreements.append((row, by_id[str(row["id"])]))
    n = len(review)
    if not n:
        raise ValueError("empty reviews")
    agreement = (matrix[(True, True)] + matrix[(False, False)]) / n
    expected = sum(sum(matrix[(s, j)] for j in (True, False)) *
                   sum(matrix[(s2, s)] for s2 in (True, False)) for s in (True, False)) / n**2
    kappa = (agreement - expected) / (1 - expected) if expected < 1 else None
    return matrix, agreement, kappa, disagreements


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review", type=Path, default=Path("data/qgen/review_graph_222.xlsx"))
    parser.add_argument("--judge", type=Path, default=Path("data/qgen/final_judge.jsonl"))
    parser.add_argument("--out", type=Path, default=Path("data/qgen/disagreements.md"))
    args = parser.parse_args()
    matrix, agreement, kappa, disagreements = compare(read_review(args.review), read_jsonl(args.judge))
    lines = ["# Bất đồng giữa học viên và judge", "", "| | Judge Đ | Judge S |", "|---|---:|---:|",
             f"| Học viên Đ | {matrix[(True, True)]} | {matrix[(True, False)]} |",
             f"| Học viên S | {matrix[(False, True)]} | {matrix[(False, False)]} |", "",
             f"Đồng thuận {agreement:.4f}; Cohen κ {kappa:.4f}." if kappa is not None else "Cohen κ không xác định.",
             "Bộ graph đã được chọn qua judge trước khi học viên gán nhãn; κ chỉ mô tả tập đã chọn này.", ""]
    for row, judge in disagreements:
        lines.extend([f"## {row['id']}", f"- Câu hỏi: {row.get('question') or ''}",
                      f"- Ghi chú học viên: {row.get('student_fix') or row.get('note') or '(trống)'}",
                      f"- Lý do judge: {judge.get('reason') or '(trống)'}", ""])
    args.out.write_text("\n".join(lines), encoding="utf-8")
    print(f"n={sum(matrix.values())}; agreement={agreement:.4f}; kappa={kappa}; disagreements={len(disagreements)}")


if __name__ == "__main__":
    main()
