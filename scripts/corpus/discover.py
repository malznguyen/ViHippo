"""Tìm tệp PDF/DOCX trên trang danh sách chính thức của một trường (theo tên miền .edu.vn), ghi vào specs/candidates.

Chỉ GET, theo robots.txt, giới hạn tốc độ của http_cache. Có thể đi sâu 1 mức vào các trang tin cùng tên miền
có từ khoá trong liên kết (quy che, quyet dinh, ...) để lấy tệp đính kèm.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urldefrag, urljoin, urlsplit

sys.path.insert(0, str(Path(__file__).parent))

import http_cache
from bs4 import BeautifulSoup

FILE_EXT = (".pdf", ".docx", ".doc")
KEYWORDS = re.compile(r"quy[-_ ]?che|quy[-_ ]?dinh|quyet[-_ ]?dinh|qd|thong[-_ ]?bao|huong[-_ ]?dan|ke[-_ ]?hoach|"
                      r"cong[-_ ]?van|van[-_ ]?ban|quy-chế|quyết|thông|hướng|kế-hoạch", re.IGNORECASE)


def anchors(html: bytes, base: str):
    soup = BeautifulSoup(html, "html.parser")
    for a in soup.find_all("a", href=True):
        href = urldefrag(urljoin(base, a["href"]))[0]
        yield href, " ".join(a.get_text(" ", strip=True).split())


def discover(client, pages: list[str], hosts: set[str], depth: int, max_follow: int) -> list[dict]:
    found: dict[str, dict] = {}
    follow: list[tuple[str, str]] = []
    for page in pages:
        try:
            data, _ = http_cache.fetch(client, page)
        except Exception as exc:  # noqa: BLE001
            print("bỏ qua", page, type(exc).__name__)
            continue
        for href, text in anchors(data, page):
            host = urlsplit(href).netloc
            if host not in hosts:
                continue
            if unquote(urlsplit(href).path).lower().endswith(FILE_EXT):
                found.setdefault(href, {"file_url": href, "source_page": page, "anchor": text})
            elif depth > 0 and KEYWORDS.search(unquote(href) + " " + text):
                follow.append((href, text))
    n = 0
    for page, _text in follow:
        if n >= max_follow:
            break
        n += 1
        try:
            data, ctype = http_cache.fetch(client, page)
        except Exception as exc:  # noqa: BLE001
            print("bỏ qua", page, type(exc).__name__)
            continue
        if "html" not in ctype.lower():
            continue
        for href, text in anchors(data, page):
            if urlsplit(href).netloc in hosts and unquote(urlsplit(href).path).lower().endswith(FILE_EXT):
                found.setdefault(href, {"file_url": href, "source_page": page, "anchor": text})
    return list(found.values())


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("name", help="mã trường, vd haui")
    ap.add_argument("--page", action="append", required=True, help="trang danh sách (lặp được)")
    ap.add_argument("--host", action="append", help="tên miền được phép (mặc định: tên miền các trang)")
    ap.add_argument("--depth", type=int, default=0)
    ap.add_argument("--max-follow", type=int, default=60)
    ap.add_argument("--out", type=Path, default=Path("scripts/corpus/candidates"))
    a = ap.parse_args(argv)
    hosts = set(a.host or [urlsplit(p).netloc for p in a.page])
    client = http_cache.make_client()
    res = discover(client, a.page, hosts, a.depth, a.max_follow)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / f"{a.name}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8",
                                          newline="\n")
    print(f"{a.name}: {len(res)} tệp")
    return 0


if __name__ == "__main__":
    sys.exit(main())
