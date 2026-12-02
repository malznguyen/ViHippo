"""Chuyển candidates/<trường>.json (discover.py) thành specs/<trường>.json cho build_corpus.

Loại ngay các tệp mà tên hiển thị cho thấy là văn bản QPPL (thông tư, nghị định, luật, nghị quyết) hoặc đề án.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

EXCLUDE = re.compile(r"thông tư|nghị định|\bluật\b|nghị quyết|đề án|thư ngỏ|TT[_\-]BGDDT|/TT[-_]", re.IGNORECASE)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("name")
    ap.add_argument("--co-quan", required=True)
    ap.add_argument("--cand-dir", type=Path, default=Path("scripts/corpus/candidates"))
    ap.add_argument("--out-dir", type=Path, default=Path("scripts/corpus/specs"))
    a = ap.parse_args(argv)
    cands = json.loads((a.cand_dir / f"{a.name}.json").read_text(encoding="utf-8"))
    specs = []
    known = {x["file_url"] for f in a.out_dir.glob("*.json") if f.stem != a.name
             for x in json.loads(f.read_text(encoding="utf-8"))}
    for i, c in enumerate(cands):
        if c["file_url"] in known:
            continue
        text = c["anchor"] + " " + unquote(urlsplit(c["file_url"]).path)
        if EXCLUDE.search(text):
            continue
        slug = " ".join(re.sub(r"[_\-.]+", " ", c["anchor"] or Path(unquote(c["file_url"])).stem).split()[:8])
        host = urlsplit(c["file_url"]).netloc
        specs.append({"doc_key": f"{a.name.upper()}-{i:03d}", "group_id": "pool", "seq": 90, "slug": slug,
                      "co_quan": a.co_quan, "file_url": c["file_url"], "source_page": c["source_page"],
                      "issuer_hosts": [host]})
    (a.out_dir / f"{a.name}.json").write_text(json.dumps(specs, ensure_ascii=False, indent=1), encoding="utf-8",
                                              newline="\n")
    print(f"{a.name}: {len(specs)}/{len(cands)} tệp vào đặc tả")
    return 0


if __name__ == "__main__":
    sys.exit(main())
