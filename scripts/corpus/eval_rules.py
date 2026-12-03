"""Đánh giá quan hệ tầng quy tắc so với đồ thị tham chiếu chưa thẩm định."""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from vihippo.corpus import load_corpus

PILOT = {"DHH-QD-1858-2021", "DHH-QD-1858-2021+1", "DHH-QC-TS-1528-2021",
         "DHH-QD-1115-2022", "DHH-QD-70-2023", "DHNT-QD-780-2013", "DHNT-QD-780-2013+1",
         "DHNT-QD-597-2017", "DHNT-QC-TS-770-2022", "CP-QD-2333-2026", "CP-QD-2334-2026"}
KINDS = ("can_cu", "ban_hanh", "dan_chieu", "sua_doi", "bo_sung", "thay_the", "bai_bo")


def load_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def location(value):
    if not value:
        return None, None
    article = re.search(r"điều\s+(\d+)", value, re.IGNORECASE)
    clause = re.search(r"khoản\s+(\d+)", value, re.IGNORECASE)
    return (int(article[1]) if article else None, int(clause[1]) if clause else None)


def locations(value):
    article, clause = location(value)
    if not value or clause is None:
        return [(article, clause)]
    match = re.search(r"khoản\s+\d+(?:\s*(?:,|và)\s*(?:khoản\s+)?\d+)*", value, re.IGNORECASE)
    clauses = [int(n) for n in re.findall(r"\d+", match.group(0))] if match else [clause]
    return [(article, number) for number in clauses]


def evaluate(manifest, graph, corpus):
    by_file = {d.file: d for d in corpus.docs.values() if d.file}
    keys = {}
    for row in manifest:
        name = f"{row['group_id']}__{Path(row['txt_path']).name}"
        if name in by_file:
            keys[row['doc_key']] = by_file[name].doc_id
    reverse = {value: key for key, value in keys.items()}
    docs = corpus.docs
    gold = []
    manifest_keys = {row["doc_key"] for row in manifest}
    for edge in graph:
        if edge.get("src_doc_key") not in manifest_keys:
            continue
        target = keys.get(edge.get("dst_doc_key"))
        if not target and edge.get("dst_doc_key") in manifest_keys:
            target = "missing:" + edge["dst_doc_key"]
        if not target and edge.get("dst_external"):
            target = edge["dst"] + ("#kem" if edge.get("dst_attached") else "")
        if not target:
            continue
        kind = "ban_hanh" if edge["kind"] == "ban_hanh_kem_theo" else edge["kind"]
        if kind in KINDS:
            for src_loc in locations(edge.get("src_loc")):
                for dst_loc in locations(edge.get("dst_loc")):
                    gold.append((edge["src_doc_key"], kind, target, src_loc, dst_loc))
    predictions = []
    for edge in corpus.relations:
        src = reverse.get(edge.src_doc)
        if not src or edge.kind not in KINDS:
            continue
        target = edge.dst_doc
        if docs[target].external:
            target = (docs[target].so or target) + ("#kem" if target.endswith("#kem") else "")
        sp = corpus.passages.get(edge.src_pid)
        dp = corpus.passages.get(edge.dst_pid)
        dst_loc = (dp.dieu, dp.khoan) if dp else (location(getattr(edge, "dst_loc", None) or edge.evidence)
                                                   if docs[edge.dst_doc].external and
                                                   edge.kind in {"sua_doi", "bo_sung", "bai_bo"} else (None, None))
        predictions.append((src, edge.kind, target, (sp.dieu, sp.khoan) if sp else (None, None), dst_loc))
    gold, predictions = list(set(gold)), list(set(predictions))
    out = {}
    for split in ("chinh", "giu_lai"):
        def included(key, selected=split):
            return (key in PILOT) == (selected == "chinh")
        out[split] = {}
        for kind in KINDS:
            g = [item for item in gold if item[1] == kind and included(item[0])]
            p = [item for item in predictions if item[1] == kind and included(item[0])]
            used = set()
            for item in g:
                for i, candidate in enumerate(p):
                    if i in used or item[:3] != candidate[:3]:
                        continue
                    if any(expected is not None and expected != actual
                           for gloc, ploc in zip(item[3:], candidate[3:])
                           for expected, actual in zip(gloc, ploc)):
                        continue
                    used.add(i)
                    break
            tp = len(used)
            precision = tp / len(p) if p else 0.0
            recall = tp / len(g) if g else 0.0
            out[split][kind] = {"tp": tp, "predicted": len(p), "reference": len(g),
                                "precision": precision, "recall": recall,
                                "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0}
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("data/rule_evaluation.json"))
    parser.add_argument("--report", type=Path, default=Path("data/rule_evaluation.md"))
    args = parser.parse_args()
    manifest = load_jsonl(Path("data/corpus_manifest.jsonl"))
    graph = load_jsonl(Path("data/reference_graph.jsonl"))
    corpus = load_corpus(Path("data/corpus_flat"), reference_date="2026-12-03")
    result = {"note": "Tạm thời: đồ thị tham chiếu chưa được kiểm thủ công.",
              "metrics": evaluate(manifest, graph, corpus),
              "documents": sum(not d.external for d in corpus.docs.values()), "passages": len(corpus.passages),
              "zero_passage_documents": sum(not d.passages for d in corpus.docs.values() if not d.external),
              "missing_number_documents": sum(not d.so for d in corpus.docs.values() if not d.external),
              "missing_date_documents": sum(not d.ngay_ban_hanh for d in corpus.docs.values() if not d.external),
              "passages_per_document": dict(sorted(Counter(len(d.passages) for d in corpus.docs.values()
                                                            if not d.external).items()))}
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    before = json.loads(Path("data/parser_before_06.json").read_text(encoding="utf-8"))
    earlier = json.loads(Path("data/rule_evaluation_before_06.json").read_text(encoding="utf-8"))
    lines = ["# Đánh giá parser tầng quy tắc", "", result["note"], "",
             ("Tập chỉnh gồm 11 văn bản thí điểm; tập giữ lại gồm các văn bản còn lại. "
              "Đếm quan hệ duy nhất theo nguồn, đích, loại và vị trí có thể đọc được. "
              "Mỗi quan hệ dự đoán ghép tối đa một quan hệ tham chiếu. "
              "Giá trị bằng 0 khi mẫu số bằng 0; các cạnh chưa được thẩm định nên số liệu chưa phải kết luận cuối."),
             "", "| Chỉ số | Trước | Sau |", "|---|---:|---:|"]
    for label, old, new in (
        ("Tệp", before["files"], len(manifest)), ("Văn bản được giữ", before["documents_retained"], result["documents"]),
        ("Đoạn được giữ", before["passages"], result["passages"]),
        ("Không có đoạn", before["zero"], result["zero_passage_documents"]),
        ("Thiếu số", before["missing_number"], result["missing_number_documents"]),
        ("Thiếu ngày", before["missing_date"], result["missing_date_documents"]),
    ):
        lines.append(f"| {label} | {old} | {new} |")
    lines += ["", ("Trước sửa, số thiếu và phân bố được tính trên từng tệp trước khi các định danh trùng bị ghi đè; "
                    "sau sửa tính trên văn bản được giữ sau khi đối chiếu quyết định kèm theo."), ""]
    for split in ("chinh", "giu_lai"):
        lines += [f"## {'Tập chỉnh' if split == 'chinh' else 'Tập giữ lại'}", "",
                  "| Quan hệ | Trước P/R/F1 | Sau P/R/F1 | Đúng / dự đoán / tham chiếu sau |",
                  "|---|---|---|---|"]
        for kind in KINDS:
            old, new = earlier["metrics"][split][kind], result["metrics"][split][kind]
            fmt = lambda row: "/".join(f"{row[k]:.3f}" for k in ("precision", "recall", "f1"))
            lines.append(f"| {kind} | {fmt(old)} | {fmt(new)} | {new['tp']}/{new['predicted']}/{new['reference']} |")
        lines += [""]
    lines += ["## Phân bố số đoạn trên văn bản", "", "| Số đoạn | Trước (tệp) | Sau (văn bản) |",
              "|---:|---:|---:|"]
    old_dist = {int(k): v for k, v in before["passages_per_file"].items()}
    new_dist = {int(k): v for k, v in result["passages_per_document"].items()}
    for n in sorted(old_dist.keys() | new_dist.keys()):
        lines.append(f"| {n} | {old_dist.get(n, 0)} | {new_dist.get(n, 0)} |")
    args.report.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"Đã ghi {args.out}")


if __name__ == "__main__":
    main()
