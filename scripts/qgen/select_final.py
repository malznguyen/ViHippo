"""Select judged questions with seeded tie-breaks and actual-set ceilings."""
from __future__ import annotations

import csv
import json
import random
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import lil_matrix

from vihippo.corpus import load_corpus

from .anchors import read_jsonl
from .auto_check import norm
from .report_regenerated import QUOTA, category, usage

ROOT = Path("data/qgen")


def main():
    checked = read_jsonl(ROOT / "regenerated_checked.jsonl") + read_jsonl(ROOT / "final_supplement_checked.jsonl")
    judges = read_jsonl(ROOT / "regenerated_judge.jsonl") + read_jsonl(ROOT / "final_supplement_judge.jsonl")
    by_id = {r["seed_id"]: r["judgment"] for r in judges}
    metadata = {r["doc_key"]: r for r in read_jsonl(Path("data/corpus_manifest.jsonl"))}
    rows = [r for r in checked if not r["flags"] and by_id.get(r["seed_id"], {}).get("valid") is True]
    # The two old valid unanswerables fail a separate evidence/clarity review:
    # r0317 is answered in BM25 top-1; r0147 does not identify its institution or context.
    rows = [r for r in rows if r["seed_id"] not in {"r0317", "r0147"}]
    # Aggregate answers are a list of two to four verbatim components.
    rows = [r for r in rows if category(r) != "aggregate" or
            (r["draft"].get("answer_all") is True and 2 <= len(r["draft"]["answers"]) <= 4)]
    # A yes/no question can be answered by observing that a specified rule is absent.
    rows = [r for r in rows if category(r) != "unanswerable" or
            not (" có " in norm(r["draft"]["question"]) and norm(r["draft"]["question"]).endswith(" không?"))]
    rng = random.Random(20261203)
    rng.shuffle(rows)
    n = len(rows)
    groups = sorted({metadata[k]["group_id"] for row in rows for k in row["seed"]["docs"]
                     if metadata[k]["role"] != "distractor"})
    item_groups = [{metadata[k]["group_id"] for k in r["seed"]["docs"]
                    if metadata[k]["role"] != "distractor"} for r in rows]
    vhu = [any("văn hiến" in (metadata[k].get("co_quan") or "").casefold()
               for k in r["seed"]["docs"]) for r in rows]
    noise = [any(metadata[k]["role"] == "distractor" for k in r["seed"]["docs"]) for r in rows]
    constraints = []
    constraints.append(([1.0] * n, 250))
    constraints.append(([float(category(r) == "single") for r in rows], 74))
    constraints.append(([float(x) for x in noise], 20))
    constraints.append(([float(x) - 0.25 for x in vhu], 0))
    for group in groups:
        constraints.append(([float(group in x) - 0.2 for x in item_groups], 0))
    for i, a in enumerate(rows):
        aq = norm(a["draft"]["question"])
        ag = tuple(sorted(a["draft"]["gold_pids"]))
        for j in range(i):
            b = rows[j]
            bg = tuple(sorted(b["draft"]["gold_pids"]))
            if (ag and ag == bg) or SequenceMatcher(None, aq, norm(b["draft"]["question"])).ratio() >= 0.9:
                vec = [0.0] * n
                vec[i] = vec[j] = 1.0
                constraints.append((vec, 1))
    matrix = lil_matrix((len(constraints), n))
    for i, (coefficients, _) in enumerate(constraints):
        matrix[i, :] = coefficients
    # Maximizing cardinality dominates the tiny seeded tie-break term.
    objective = -np.array([1 + (n - i) / (n * n * 2) for i in range(n)])
    result = milp(objective, integrality=np.ones(n), bounds=Bounds(0, 1),
                  constraints=LinearConstraint(matrix.tocsr(), -np.inf, [x[1] for x in constraints]),
                  options={"time_limit": 120})
    if result.x is None or not result.success:
        raise RuntimeError(f"Selection did not prove an optimum: {result.message}")
    selected = [r for r, x in zip(rows, result.x, strict=True) if x > 0.5]
    selected_ids = {r["seed_id"] for r in selected}
    (ROOT / "final_judge.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in judges if r["seed_id"] in selected_ids),
        encoding="utf-8")
    counts = Counter(category(r) for r in selected)
    group_counts = Counter(g for r, gs in zip(rows, item_groups, strict=True)
                           if r in selected for g in gs)
    total = len(selected)
    assert all(5 * value <= total for value in group_counts.values())
    assert 4 * sum(v for r, v in zip(rows, vhu, strict=True) if r in selected) <= total
    assert sum(v for r, v in zip(rows, noise, strict=True) if r in selected) <= 20
    assert counts["single"] <= 74
    (ROOT / "final_graph.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in selected),
                                            encoding="utf-8")
    corpus = load_corpus(Path("data/corpus_flat"), reference_date="2026-12-03")
    columns = ["id", "qtype", "hops", "question", "answers", "answer_all", "gold_evidence", "as_of",
               "student_valid", "student_fix", "note"]
    with (ROOT / f"review_graph_{total}.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        for r in selected:
            d = r["draft"]
            evidence = "\n\n".join(f"{pid}\n{corpus.passages[pid].citation}\n{corpus.passages[pid].content}"
                                     for pid in d["gold_pids"])
            writer.writerow({"id": r["seed_id"], "qtype": r["seed"]["qtype"], "hops": r["seed"]["hops"],
                             "question": d["question"],
                             "answers": ("Không có thông tin trong kho" if category(r) == "unanswerable"
                                         else " | ".join(d["answers"])),
                             "answer_all": bool(d.get("answer_all", False)),
                             "gold_evidence": evidence, "as_of": d.get("as_of") or ""})
    generated = read_jsonl(ROOT / "final_supplement_generated.jsonl")
    fresh_judges = read_jsonl(ROOT / "final_supplement_judge.jsonl")
    lines = [f"\n### Bộ graph sau một lượt bù (seed 20261203): {total} câu\n",
             "| qtype | Quota dự kiến | Số cuối | Thiếu so với quota |",
             "|---|---:|---:|---:|"]
    for kind, quota in QUOTA.items():
        lines.append(f"| {kind} | {quota} | {counts[kind]} | {max(0, quota - counts[kind])} |")
    lines.extend([(f"\nTổng {total}/250; nhóm lớn nhất {max(group_counts.values(), default=0)}/{total}; "
                  f"Văn Hiến {sum(v for r, v in zip(rows, vhu, strict=True) if r in selected)}/{total}; "
                  f"nhiễu {sum(v for r, v in zip(rows, noise, strict=True) if r in selected)} (≤20)."),
                  ("Trần nhóm và Văn Hiến tính trên số câu thực tế, mỗi nhóm xuất hiện trong seed được tính một lần. "
                  "Tối ưu số lượng sau lọc, ràng buộc và khử trùng; không tăng single quá 74. "
                  "Thiếu theo bảng vì nguồn đạt judge và điều kiện chống trùng/trần nhóm không đủ; "
                  "historical và multihop ba bước không được ép sinh thêm. Judge valid chưa phải nhãn học viên."),
                  ("Cụ thể: multihop_2 thiếu do trùng bằng chứng và giới hạn nhóm; multihop_3 và historical "
                   "mỗi loại chỉ có một câu đạt từ lượt trước; amended thiếu do số câu đạt còn hạn chế; "
                   "aggregate thiếu do nháp không đủ hai thành phần nguyên văn hoặc không qua kiểm tra. "
                   "Hai unanswerable cũ bị loại thêm: r0317 có đáp án ở BM25 top-1, r0147 thiếu bối cảnh."),
                  f"Lượt bù sinh: {dict(usage(generated))}. Judge: {dict(usage(fresh_judges, judge=True))}.",
                  ("Nguồn: `data/qgen/final_graph.jsonl`, `final_supplement_checked.jsonl`, "
                   "`final_supplement_judge.jsonl`, `unanswerable_rejection_audit.md`.\n")])
    report = Path("docs/so-lieu/SO_LIEU.md")
    previous = report.read_text(encoding="utf-8").split("\n### Bộ graph sau một lượt bù", 1)[0]
    report.write_text(previous + "\n".join(lines), encoding="utf-8")
    print("total", total, "counts", dict(counts), "groups", dict(group_counts))


if __name__ == "__main__":
    main()
