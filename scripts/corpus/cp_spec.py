"""Thêm văn bản của vanban.chinhphu.vn (mục chỉ đạo điều hành) vào đặc tả theo docid. Tệp ở datafiles.chinhphu.vn."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import http_cache
from bs4 import BeautifulSoup


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("docid", nargs="+")
    ap.add_argument("--group", default="pool")
    ap.add_argument("--out", type=Path, default=Path("scripts/corpus/specs/chinhphu.json"))
    a = ap.parse_args(argv)
    client = http_cache.make_client()
    specs = json.loads(a.out.read_text(encoding="utf-8")) if a.out.exists() else []
    have = {s["doc_key"] for s in specs}
    for d in a.docid:
        page = f"https://vanban.chinhphu.vn/?docid={d}&pageid=27160"
        html, _ = http_cache.fetch(client, page)
        soup = BeautifulSoup(html, "html.parser")
        for s in soup(["script", "style"]):
            s.decompose()
        text = " ".join(soup.get_text(" ", strip=True).split())
        so = re.search(r"Số ký hiệu (\S+)", text)
        ty = re.search(r"Trích yếu (.+?) Tài liệu đính kèm", text)
        files = [x["href"] for x in soup.find_all("a", href=True) if "datafiles.chinhphu.vn" in x["href"]]
        if not (so and files):
            print("bỏ qua", d)
            continue
        key = f"CP-{d}"
        if key in have:
            continue
        specs.append({"doc_key": key, "group_id": a.group, "seq": 90,
                      "slug": " ".join((ty.group(1) if ty else so.group(1)).split()[:8]),
                      "co_quan": "Thủ tướng Chính phủ", "file_url": files[0], "source_page": page,
                      "issuer_hosts": ["datafiles.chinhphu.vn"]})
        print("thêm", key, so.group(1))
    a.out.write_text(json.dumps(specs, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
