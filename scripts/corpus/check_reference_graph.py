"""Kiểm tra data/reference_graph.jsonl: mỗi quan hệ có evidence trích nguyên văn (≤ 40 từ) trong văn bản nguồn.

Không import vihippo: đồ thị tham chiếu phải lập độc lập với bộ parser của hệ thống.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

KINDS = {"sua_doi", "bo_sung", "thay_the", "bai_bo", "ban_hanh_kem_theo", "can_cu", "dan_chieu"}


def squash(s: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s)).strip()


def check(graph: Path, manifest: Path, root: Path) -> list[str]:
    docs = {}
    for line in manifest.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            docs[r["doc_key"]] = r
    errors = []
    for n, line in enumerate(graph.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        r = json.loads(line)
        if r["kind"] not in KINDS:
            errors.append(f"dòng {n}: kind lạ {r['kind']}")
        if len(r["evidence"].split()) > 40:
            errors.append(f"dòng {n}: evidence dài {len(r['evidence'].split())} từ")
        d = docs.get(r.get("src_doc_key", ""))
        if d is None:
            errors.append(f"dòng {n}: src_doc_key {r.get('src_doc_key')} không có trong danh mục")
            continue
        text = squash((root / d["txt_path"]).read_text(encoding="utf-8"))
        if squash(r["evidence"]) not in text:
            errors.append(f"dòng {n}: evidence không có nguyên văn trong {d['txt_path']}: {r['evidence'][:60]}")
        if r.get("dst_doc_key") and r["dst_doc_key"] not in docs:
            errors.append(f"dòng {n}: dst_doc_key {r['dst_doc_key']} không có trong danh mục")
    return errors


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--graph", type=Path, default=Path("data/reference_graph.jsonl"))
    ap.add_argument("--manifest", type=Path, default=Path("data/corpus_manifest.jsonl"))
    ap.add_argument("--root", type=Path, default=Path("."))
    a = ap.parse_args(argv)
    errs = check(a.graph, a.manifest, a.root)
    for e in errs:
        print(e)
    print("OK" if not errs else f"{len(errs)} lỗi")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
