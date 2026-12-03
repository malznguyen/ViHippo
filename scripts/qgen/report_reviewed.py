"""Create blinded repeat-review samples and dataset composition statistics."""
from __future__ import annotations

import argparse
import csv
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from vihippo.corpus import load_corpus
from vihippo.eval.dataset import load_questions, unknown_gold

from .anchors import read_jsonl


def samples(rows, seed=20261203):
    ids = sorted(row["id"] for row in rows)
    random.Random(seed).shuffle(ids)
    count = round(len(ids) * .1)
    return set(ids[:count]), set(ids[count:2 * count])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=Path("data/viadmin_mhqa.jsonl"))
    parser.add_argument("--sample-dir", type=Path, default=Path("data/qgen"))
    parser.add_argument("--stats", type=Path, default=Path("outputs/reviewed_stats.md"))
    args = parser.parse_args()
    path = args.dataset
    rows = read_jsonl(path)
    corpus = load_corpus(Path("data/corpus_flat"), reference_date="2026-12-03")
    if len(load_questions(path)) != 272 or unknown_gold(load_questions(path), set(corpus.passages)):
        raise ValueError("invalid final dataset")
    student, supervisor = samples(rows)
    for name, chosen in (("repeat_student_20261217.csv", student), ("review_supervisor.csv", supervisor)):
        args.sample_dir.mkdir(parents=True, exist_ok=True)
        with (args.sample_dir / name).open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, ["id", "question", "answers", "gold_evidence", "valid", "note"])
            writer.writeheader()
            for row in rows:
                if row["id"] in chosen:
                    evidence = "\n\n".join(corpus.passages[p].citation + "\n" + corpus.passages[p].content
                                            for p in row["gold_pids"])
                    writer.writerow({"id": row["id"], "question": row["question"],
                                     "answers": json.dumps(row["answers"], ensure_ascii=False),
                                     "gold_evidence": evidence, "valid": "", "note": ""})
    graph = {r["seed_id"]: r for r in read_jsonl(Path("data/qgen/repaired_graph.jsonl"))}
    manifest = read_jsonl(Path("data/corpus_manifest.jsonl"))
    by_key = {r["doc_key"]: r for r in manifest}
    by_flat = {f"{r['group_id']}__{Path(r['txt_path']).name}": r for r in manifest if r.get("txt_path")}
    strata = Counter((r["qtype"], r["source"], r["split"]) for r in rows)
    hops = Counter((r["hops"], r["source"]) for r in rows)
    institutions, groups = Counter(), Counter()
    sizes = defaultdict(list)
    reasons = Counter()
    unmatched = 0
    for row in rows:
        sizes[row["source"]].append((len(row["question"].split()), sum(len(a.split()) for a in row["answers"])))
        if row["source"] == "graph":
            docs = [by_key[key] for key in graph[row["id"]]["seed"]["docs"]]
        else:
            docs = []
            for pid in row["gold_pids"]:
                filename = corpus.docs[corpus.passages[pid].doc_id].file
                if filename in by_flat:
                    docs.append(by_flat[filename])
                else:
                    unmatched += 1
        institutions.update({d.get("co_quan") or "Không rõ" for d in docs})
        groups.update({d["group_id"] for d in docs})
        note = row.get("student_fix_note", "").casefold()
        if row.get("student_fixed"):
            reasons["Bổ sung/làm rõ ngữ cảnh"] += any(s in note for s in ("thêm", "mơ hồ", "nêu rõ"))
            reasons["Đáp án hoặc bằng chứng"] += any(s in note for s in ("đáp án", "bằng chứng", "thiếu"))
            reasons["Có câu hỏi thay thế nguyên văn"] += "?\"" in note
    lines = ["## 3.1.3. Thống kê bộ dữ liệu ViAdmin-MHQA", "",
             ("Bộ đã sửa và chia seed 20261203: **272 câu (222 graph + 50 manual), dev 60 / test 212**. "
             "Lệch đề cương 60/240 vì chỉ có 222 câu graph đạt bước chọn trước rà soát; không sinh bù giảm chất lượng."),
             "", "| qtype | nguồn | dev | test | tổng |", "|---|---|---:|---:|---:|"]
    for kind, source in sorted({(r["qtype"], r["source"]) for r in rows}):
        dev, test = strata[(kind, source, "dev")], strata[(kind, source, "test")]
        lines.append(f"| {kind} | {source} | {dev} | {test} | {dev + test} |")
    lines += ["", "Số bước (số câu theo nguồn): " + "; ".join(
        f"{hop}: graph {hops[(hop, 'graph')]}, manual {hops[(hop, 'manual')]}" for hop in sorted({r['hops'] for r in rows})) + "."]
    for source, data in sorted(sizes.items()):
        lines.append(f"Độ dài trung bình {source}: câu hỏi {sum(q for q, _ in data) / len(data):.1f} từ; "
                     f"tổng đáp án {sum(a for _, a in data) / len(data):.1f} từ (tách theo khoảng trắng).")
    lines += ["", "Phân bố theo cơ quan (một câu có thể thuộc nhiều cơ quan): " +
              "; ".join(f"{k}: {v}" for k, v in institutions.most_common()) + ".",
              "Phân bố theo nhóm (một câu có thể thuộc nhiều nhóm): " +
              "; ".join(f"{k}: {v}" for k, v in groups.most_common()) + ".",
              f"Số lần PID manual không ánh xạ được manifest: {unmatched}.",
              "", ("Nhãn dùng nguyên trạng: học viên–judge đồng thuận 48/222; bảng nhầm lẫn "
              "(học viên Đ/S × judge Đ/S) = [[48, 0], [174, 0]], κ = 0. "
              "Judge đã chọn toàn bộ 222 câu là Đ trước khi học viên duyệt; không diễn giải κ này cho tập ứng viên ban đầu."),
              "Học viên xác nhận 272/272 dùng sau sửa; 174 graph và 5 manual được đánh dấu `student_fixed`. "
              "Các nhóm lý do có thể chồng lấn: " + "; ".join(f"{k}: {v}" for k, v in reasons.items()) + ".",
              ("Hai mẫu 27 câu không trùng, seed 20261203: học viên gán lại sớm nhất 17/12/2026 và người hướng dẫn kiểm. "
              "Nguồn: `data/viadmin_mhqa.jsonl`, `data/qgen/disagreements.md`, "
              "`data/qgen/repeat_student_20261217.csv`, `data/qgen/review_supervisor.csv`."), ""]
    args.stats.write_text("\n".join(lines), encoding="utf-8")
    print(f"samples=27+27; manifest_unmatched={unmatched}")


if __name__ == "__main__":
    main()
