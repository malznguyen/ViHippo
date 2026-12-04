"""Report completed independent and repeat reviews without modifying labels or samples."""
from __future__ import annotations

import argparse
import csv
import random
from collections import Counter, defaultdict
from pathlib import Path

from vihippo.corpus import load_corpus
from vihippo.eval.dataset import load_questions, unknown_gold

from .anchors import read_jsonl
from .export import read_review


def samples(rows, seed=20261203):
    ids = sorted(row["id"] for row in rows)
    random.Random(seed).shuffle(ids)
    count = round(len(ids) * .1)
    return set(ids[:count]), set(ids[count:2 * count])


def binary_label(value, identifier):
    label = str(value or "").strip().casefold()
    if label in {"đ", "đúng"}:
        return True
    if label in {"s", "sai"}:
        return False
    raise ValueError(f"{identifier}: nhãn phải là Đ hoặc S; hai mẫu phải điền đủ trước khi báo cáo")


def completed_sample(path, expected_ids, require_error_notes=False):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not {"id", "question", "valid", "note"}.issubset(reader.fieldnames or ()):
            raise ValueError(f"{path}: thiếu cột bắt buộc")
        rows = list(reader)
    ids = [str(row["id"]).strip() for row in rows]
    if len(rows) != 27 or len(set(ids)) != 27 or set(ids) != expected_ids:
        raise ValueError(f"{path}: mẫu phải có đúng 27 ID đã chọn, không trùng")
    for row in rows:
        valid = binary_label(row["valid"], row["id"])
        if require_error_notes and not valid and not str(row["note"] or "").strip():
            raise ValueError(f"{row['id']}: cần ghi lý do cho nhãn S")
    return rows


def repeat_statistics(repeat_rows, original_graph, original_manual):
    original = {}
    for items, key in ((original_graph, "student_valid"), (original_manual, "student_ok (Đ/S)")):
        for row in items:
            identifier = str(row["id"]).strip()
            if identifier in original:
                raise ValueError(f"{identifier}: ID nhãn gốc trùng")
            original[identifier] = binary_label(row.get(key), identifier)
    matrix = Counter()
    for row in repeat_rows:
        identifier = str(row["id"]).strip()
        if identifier not in original:
            raise ValueError(f"{identifier}: không có nhãn học viên ban đầu")
        matrix[(original[identifier], binary_label(row["valid"], identifier))] += 1
    n = len(repeat_rows)
    if not n:
        raise ValueError("mẫu gán lại rỗng")
    agreement = (matrix[(True, True)] + matrix[(False, False)]) / n
    expected = sum(sum(matrix[(label, b)] for b in (True, False)) *
                   sum(matrix[(a, label)] for a in (True, False)) for label in (True, False)) / n**2
    kappa = (agreement - expected) / (1 - expected) if expected < 1 else None
    return matrix, agreement, kappa


def review_report(annotator, repeat, graph_review, manual_review):
    rejected = [row for row in annotator if not binary_label(row["valid"], row["id"])]
    rate = len(rejected) / len(annotator)
    matrix, agreement, kappa = repeat_statistics(repeat, graph_review, manual_review)
    def safe(value):
        return str(value or "").replace("|", "\\|").replace("\r", " ").replace("\n", " ")
    lines = ["## Kiểm tra người gán nhãn độc lập thứ hai", "",
             f"Số câu S: **{len(rejected)}/27**; tỉ lệ lỗi **{rate:.2%}**, "
             + ("không vượt" if rate <= .05 else "vượt") + " ngưỡng 5%.",
             ("Không tính Cohen κ cho mẫu này: nhãn đã chốt của học viên đều là Đ nên κ suy biến, "
              "không phản ánh hữu ích mức đồng thuận."), "",
             "| ID | Câu hỏi | Ghi chú người gán nhãn thứ hai |", "|---|---|---|"]
    lines.extend(f"| {safe(row['id'])} | {safe(row['question'])} | {safe(row['note'])} |" for row in rejected)
    if not rejected:
        lines.append("| — | Không có câu S | — |")
    lines += ["", "## Học viên gán nhãn lại", "",
              ("So với nhãn ban đầu trước sửa trong `review_graph_222.xlsx` / `manual_50_review.csv`; "
               "đây không phải so sánh với nhãn đã chốt sau sửa."), "",
              "| Nhãn ban đầu | Gán lại Đ | Gán lại S |", "|---|---:|---:|",
              f"| Đ | {matrix[(True, True)]} | {matrix[(True, False)]} |",
              f"| S | {matrix[(False, True)]} | {matrix[(False, False)]} |", "",
              f"Đồng thuận: **{agreement:.2%}** ({matrix[(True, True)] + matrix[(False, False)]}/{len(repeat)}).",
              f"Cohen κ: **{kappa:.4f}**." if kappa is not None else "Cohen κ không xác định do nhãn suy biến."]
    return lines


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=Path("data/viadmin_mhqa.jsonl"))
    parser.add_argument("--sample-dir", type=Path, default=Path("data/qgen"))
    parser.add_argument("--stats", type=Path, default=Path("outputs/reviewed_stats.md"))
    parser.add_argument("--graph-review", type=Path, default=Path("data/qgen/review_graph_222.xlsx"))
    parser.add_argument("--manual-review", type=Path, default=Path("data/qgen/manual_50_review.csv"))
    args = parser.parse_args()
    path = args.dataset
    rows = read_jsonl(path)
    student_ids, annotator_ids = samples(rows)
    repeat = completed_sample(args.sample_dir / "repeat_student_20261217.csv", student_ids)
    annotator = completed_sample(args.sample_dir / "review_annotator2.csv", annotator_ids,
                                 require_error_notes=True)
    graph_review = read_review(args.graph_review)
    manual_review = read_review(args.manual_review)
    review_lines = review_report(annotator, repeat, graph_review, manual_review)
    corpus = load_corpus(Path("data/corpus_flat"), reference_date="2026-12-03")
    if len(load_questions(path)) != 272 or unknown_gold(load_questions(path), set(corpus.passages)):
        raise ValueError("invalid final dataset")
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
              ("Hai mẫu 27 câu không trùng, seed 20261203: học viên gán lại ngày 04/12/2026 (theo thời điểm lưu tệp), khoảng một ngày sau lần duyệt đầu, không phải sau hai tuần; người gán nhãn độc lập thứ hai kiểm. "
              "Nguồn: `data/viadmin_mhqa.jsonl`, `data/qgen/disagreements.md`, "
              "`data/qgen/repeat_student_20261217.csv`, `data/qgen/review_annotator2.csv`."), ""]
    lines += review_lines + ["", "Lần đầu chấm câu hỏi gốc, lần gán lại chấm câu hỏi đã sửa; hai lần không hoàn toàn cùng đối tượng. Do đó đồng thuận và κ không đo độ ổn định thuần túy khi chấm lại cùng một câu hỏi.", ""]
    args.stats.write_text("\n".join(lines), encoding="utf-8")
    print(f"reviews=27+27; manifest_unmatched={unmatched}")


if __name__ == "__main__":
    main()
