"""Lập chỉ mục văn bản do Đại học Huế ban hành từ hệ thống quản lý văn bản của chính Đại học Huế (hueuni.edu.vn/qlvb).

Mỗi bản ghi: số hiệu, ngày ban hành, loại, lĩnh vực, trích yếu, URL tệp đính kèm và URL trang chi tiết (dùng làm
nguồn "listing_page" khi bổ sung số/ngày). Chỉ GET, theo robots.txt và giới hạn tốc độ của http_cache.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import http_cache
from bs4 import BeautifulSoup

BASE = "https://hueuni.edu.vn/qlvb/index.php/Home"


def list_ids(client, filt: str, max_pages: int = 60) -> list[tuple[str, str, str]]:
    rows: list[tuple[str, str, str]] = []
    for page in range(1, max_pages + 1):
        data, _ = http_cache.fetch(client, f"{BASE}/index/{filt}/page/{page}")
        soup = BeautifulSoup(data, "html.parser")
        found = soup.select("a.viewInfo")
        if not found:
            break
        new = 0
        for a in found:
            tds = [t.get_text(" ", strip=True) for t in a.find_parent("tr").find_all("td")]
            key = (a["data"], tds[0], tds[1])
            if key not in rows:
                rows.append(key)
                new += 1
        if new == 0:
            break
    return rows


def detail(client, doc_id: str) -> dict:
    url = f"{BASE}/modalVanBan/id/{doc_id}"
    data, _ = http_cache.fetch(client, url)
    soup = BeautifulSoup(data, "html.parser")
    text = soup.get_text("|", strip=True)

    def field(label: str) -> str | None:
        m = re.search(re.escape(label) + r"\|([^|]*)", text)
        return m.group(1).strip() if m else None

    return {"id": doc_id, "detail_url": url, "so": field("Số hiệu văn bản"), "ngay": field("Ngày ban hành"),
            "loai": field("Loại văn bản"), "linh_vuc": field("Lĩnh vực hoạt động"),
            "co_quan": field("Cơ quan ban hành"), "nguoi_ky": field("Người ký"),
            "trich_yeu": field("Trích yếu"), "files": [a["href"] for a in soup.find_all("a", href=True)
                                                       if a["href"].lower().endswith((".pdf", ".docx", ".doc"))]}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=Path("data/corpus_cache/qlvb_hue_index.jsonl"))
    ap.add_argument("--filter", default="CoQuanBanHanh_id/4", help="vd CoQuanBanHanh_id/4 (Đại học Huế)")
    a = ap.parse_args(argv)
    client = http_cache.make_client()
    rows = list_ids(client, a.filter)
    print(f"{len(rows)} văn bản trong danh sách", flush=True)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if a.out.exists():
        done = {json.loads(l)["id"] for l in a.out.read_text(encoding="utf-8").splitlines() if l.strip()}
    with a.out.open("a", encoding="utf-8", newline="\n") as f:
        for i, (doc_id, _so, _ngay) in enumerate(rows, 1):
            if doc_id in done:
                continue
            f.write(json.dumps(detail(client, doc_id), ensure_ascii=False) + "\n")
            f.flush()
            if i % 25 == 0:
                print(f"{i}/{len(rows)}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
