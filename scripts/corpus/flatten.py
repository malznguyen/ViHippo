"""Tạo data/corpus_flat/ (thư mục phẳng, tên file có tiền tố group_id) để chạy vihippo.corpus.load_corpus."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path


def flatten(src: Path, dst: Path, groups: set[str] | None = None, paths: set[Path] | None = None) -> int:
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    n = 0
    for group_dir in sorted(p for p in src.iterdir() if p.is_dir()):
        if groups and group_dir.name not in groups:
            continue
        for f in sorted(group_dir.glob("*.txt")):
            if paths is not None and f.resolve() not in paths:
                continue
            shutil.copyfile(f, dst / f"{group_dir.name}__{f.name}")
            n += 1
    return n


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--src", type=Path, default=Path("data/corpus"))
    ap.add_argument("--dst", type=Path, default=Path("data/corpus_flat"))
    ap.add_argument("--group", action="append", help="chỉ lấy các nhóm này (lặp được)")
    ap.add_argument("--include-formats", default="docx,pdf,html,doc-converted")
    ap.add_argument("--manifest", type=Path, default=Path("data/corpus_manifest.jsonl"))
    args = ap.parse_args(argv)
    formats = {x.strip() for x in args.include_formats.split(",")}
    if not formats or not formats <= {"docx", "pdf", "html", "doc-converted"}:
        ap.error("--include-formats chỉ nhận docx,pdf,html,doc-converted")
    rows = [json.loads(line) for line in args.manifest.read_text(encoding="utf-8").splitlines() if line.strip()]
    paths = {Path(r["txt_path"]).resolve() for r in rows if r.get("format", r.get("file_type")) in formats}
    n = flatten(args.src, args.dst, set(args.group) if args.group else None, paths)
    print(f"{n} file -> {args.dst}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
