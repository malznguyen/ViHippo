"""Tạo data/corpus_flat/ (thư mục phẳng, tên file có tiền tố group_id) để chạy vihippo.corpus.load_corpus."""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path


def flatten(src: Path, dst: Path, groups: set[str] | None = None) -> int:
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    n = 0
    for group_dir in sorted(p for p in src.iterdir() if p.is_dir()):
        if groups and group_dir.name not in groups:
            continue
        for f in sorted(group_dir.glob("*.txt")):
            shutil.copyfile(f, dst / f"{group_dir.name}__{f.name}")
            n += 1
    return n


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--src", type=Path, default=Path("data/corpus"))
    ap.add_argument("--dst", type=Path, default=Path("data/corpus_flat"))
    ap.add_argument("--group", action="append", help="chỉ lấy các nhóm này (lặp được)")
    args = ap.parse_args(argv)
    n = flatten(args.src, args.dst, set(args.group) if args.group else None)
    print(f"{n} file -> {args.dst}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
