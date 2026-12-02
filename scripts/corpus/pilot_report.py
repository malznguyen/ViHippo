"""So sánh kết quả parser của ViHippo (load_corpus) với đồ thị tham chiếu độc lập; ghi báo cáo Markdown.

Script này chỉ DÙNG parser để kiểm tra; đồ thị tham chiếu không được sinh bằng parser.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path


def load_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--flat", type=Path, default=Path("data/corpus_flat"))
    ap.add_argument("--manifest", type=Path, default=Path("data/corpus_manifest.jsonl"))
    ap.add_argument("--graph", type=Path, default=Path("data/reference_graph.jsonl"))
    ap.add_argument("--external", type=Path, default=Path("data/external_refs.jsonl"))
    ap.add_argument("--out", type=Path, default=Path("data/corpus_pilot_report.md"))
    ap.add_argument("--reference-date", default="2026-12-02")
    a = ap.parse_args(argv)

    from vihippo.corpus import load_corpus

    corpus = load_corpus(a.flat, reference_date=a.reference_date)
    manifest = {r["doc_key"]: r for r in load_jsonl(a.manifest)}
    graph = load_jsonl(a.graph)
    ext = {r["so_ky_hieu"] for r in load_jsonl(a.external)} if a.external.exists() else set()

    def flat_name(key: str) -> str:
        t = Path(manifest[key]["txt_path"])
        return f"{t.parent.name}__{t.name}"

    by_file = {d.file: d for d in corpus.docs.values() if d.file}
    by_so = {d.so: d.doc_id for d in corpus.docs.values() if d.so}
    by_kem = {d.kem_theo: d.doc_id for d in corpus.docs.values() if d.kem_theo}

    def resolve(ident: str, key: str | None) -> str:
        if key and key in manifest:
            d = by_file.get(flat_name(key))
            return d.doc_id if d else f"[mất khỏi parser: trùng doc_id] {key}"
        if ident.endswith("#kem"):
            return by_kem.get(ident[:-4], ident)
        return by_so.get(ident, ident)

    kind_map = {"ban_hanh_kem_theo": "ban_hanh"}
    want = {}
    for r in graph:
        k = (resolve(r["src"], r.get("src_doc_key")), resolve(r["dst"], None),
             kind_map.get(r["kind"], r["kind"]))
        want[k] = r
    got = {}
    for r in corpus.relations:
        got.setdefault((r.src_doc, r.dst_doc, r.kind), r)

    matched = [k for k in want if k in got]
    missing = [k for k in want if k not in got]
    extra = [k for k in got if k not in want]
    extra_ext = [k for k in extra if k[1] in ext or corpus.docs[k[1]].external and k[2] == "can_cu"]
    extra_real = [k for k in extra if k not in extra_ext]

    L = ["# Báo cáo thí điểm: parser ViHippo trên kho thật", "",
         (
         f"Ngày tham chiếu hiệu lực: {a.reference_date}. {len(manifest)} văn bản trong danh mục, "
         f"{sum(1 for d in corpus.docs.values() if not d.external)} văn bản parser đọc được."), "",
         "## 1. Từng văn bản", "",
         "| file | loại | Số | ngày ban hành | hiệu lực | đoạn | Điều | khoản/mục | trạng thái |",
         "|---|---|---|---|---|---|---|---|---|"]
    for d in corpus.docs.values():
        if d.external:
            continue
        ps = [corpus.passages[p] for p in d.passages]
        dieu = len({p.dieu for p in ps if p.dieu})
        L.append(f"| {d.file} | {d.loai} | {d.so or '(không)'} | {d.ngay_ban_hanh or '(không)'} | "
                 f"{d.hieu_luc or '(không)'} | {len(ps)} | {dieu} | {sum(1 for p in ps if p.unit != 'Điều')} | {d.status} |")
    lost = [k for k in manifest if flat_name(k) not in by_file]
    if lost:
        L += ["", "Văn bản trong danh mục nhưng parser KHÔNG giữ lại (bị văn bản khác cùng doc_id ghi đè trong "
              "`Corpus.docs`, vì doc_id của văn bản không có Số là `loại|trích yếu`): "
              + ", ".join(f"`{k}`" for k in lost) + "."]
    L += ["", "## 2. Quan hệ: parser so với đồ thị tham chiếu", "",
          f"- Đồ thị tham chiếu: {len(want)} quan hệ; parser: {len(got)} quan hệ.",
          f"- Khớp: {len(matched)}; thiếu (đồ thị có, parser không): {len(missing)}; "
          f"thừa (parser có, đồ thị không): {len(extra)}, trong đó {len(extra_ext)} là căn cứ tới văn bản "
          "ngoài kho (QPPL, ghi ở external_refs) và {} là thừa thật.".format(len(extra_real)), "",
          "### Khớp", ""]
    for k in matched:
        L.append(f"- {k[2]}: {k[0][:40]} -> {k[1][:40]}")
    L += ["", "### Thiếu", ""]
    for k in missing:
        r = want[k]
        L.append(f"- {r['kind']}: {r['src']} -> {r['dst']} (loc: {r['src_loc']}): \"{r['evidence'][:90]}\"")
    L += ["", "### Thừa thật (không phải căn cứ ngoài kho)", ""]
    for k in extra_real:
        L.append(f"- {k[2]}: {k[0][:40]} -> {k[1][:40]}: \"{got[k].evidence[:90]}\"")
    L += ["", "### Thừa: căn cứ ngoài kho", "",
          ", ".join(sorted({f'{k[0][:18]}→{k[1]}' for k in extra_ext})), ""]
    cnt = Counter(k[2] for k in extra)
    L += [f"Phân loại phần thừa theo kind: {dict(cnt)}", ""]
    a.out.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print(f"khớp {len(matched)}, thiếu {len(missing)}, thừa {len(extra)} (ngoài kho {len(extra_ext)}) -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
