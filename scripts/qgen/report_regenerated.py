"""Report regenerated drafts, validation, judge decisions, and recorded token usage."""
from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path

from .anchors import read_jsonl

QUOTA = {"single": 74, "multihop_2": 67, "multihop_3": 8, "amended": 30, "historical": 6,
         "comparison": 20, "aggregate": 20, "unanswerable": 25}


def category(row):
    kind = row["seed"]["qtype"]
    return f"multihop_{row['seed']['hops']}" if kind == "multihop" else kind


def usage(rows, judge=False):
    counts = Counter()
    for row in rows:
        attempts = [row] if judge else row.get("attempts", [])
        for attempt in attempts:
            info = attempt.get("usage") or {}
            for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
                counts[f"logical_{key}"] += info.get(key, 0) or 0
                if not attempt.get("cache_hit", False):
                    counts[f"new_{key}"] += info.get(key, 0) or 0
            counts["cache_hits" if attempt.get("cache_hit", False) else "new_calls"] += 1
    return counts


def main():
    generated = read_jsonl(Path("data/qgen/regenerated.jsonl"))
    checked = read_jsonl(Path("data/qgen/regenerated_checked.jsonl"))
    judgments = read_jsonl(Path("data/qgen/regenerated_judge.jsonl"))
    metadata = {r["doc_key"]: r for r in read_jsonl(Path("data/corpus_manifest.jsonl"))}
    by_id = {row["seed_id"]: row for row in judgments}
    totals = Counter(category(r) for r in generated)
    passed = Counter(category(r) for r in checked if not r["flags"])
    valid = Counter(category(r) for r in checked if not r["flags"] and r["seed_id"] in by_id
                    and by_id[r["seed_id"]]["judgment"]["valid"])
    examples = defaultdict(list)
    for row in checked:
        if (not row["flags"] and row["seed_id"] in by_id and by_id[row["seed_id"]]["judgment"]["valid"]
                and len(examples[category(row)]) < 3):
            examples[category(row)].append(row)
    lines = ["# Kết quả sinh lại ViAdmin-MHQA", "", "| Loại | Nháp | Qua tự động | Judge valid | Quota | Thiếu |",
             "|---|---:|---:|---:|---:|---:|"]
    for q, quota in QUOTA.items():
        lines.append(f"| {q} | {totals[q]} | {passed[q]} | {valid[q]} | {quota} | {max(0, quota-valid[q])} |")
    multi = [r for r in checked if r["seed"]["qtype"] == "multihop"]
    outside = [r for r in multi if not any("văn hiến" in (metadata[k].get("co_quan") or "").casefold()
                                           for k in r["seed"]["docs"])]
    lines += ["", "## Độ nhạy: multihop không tính Văn Hiến", "",
              "| Nhóm | Nháp | Qua tự động | Judge valid |", "|---|---:|---:|---:|"]
    for label, rows in (("Tất cả", multi), ("Không tính Văn Hiến", outside)):
        eligible = [r for r in rows if not r["flags"]]
        ok = sum(r["seed_id"] in by_id and by_id[r["seed_id"]]["judgment"]["valid"] for r in eligible)
        lines.append(f"| {label} | {len(rows)} | {len(eligible)} | {ok} |")
    lines += ["", f"Sinh lại: {dict(usage(generated))}", f"Judge: {dict(usage(judgments, judge=True))}",
              "", "## Ví dụ judge đánh giá valid", ""]
    for q in QUOTA:
        lines += [f"### {q}", ""]
        for row in examples[q]:
            lines.append(f"- {row['draft']['question']} — Đáp án: {', '.join(row['draft']['answers'])}")
        if not examples[q]:
            lines.append("- Chưa có.")
        lines.append("")
    Path("data/qgen/regenerated_report.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines[:13]))


if __name__ == "__main__":
    main()
