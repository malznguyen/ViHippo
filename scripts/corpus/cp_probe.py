"""Thăm dò sản lượng vanban.chinhphu.vn (chỉ đạo điều hành, classid=2): lấy mẫu theo năm, đo lớp chữ và mật độ chuỗi.

Dùng form tìm kiếm công khai của trang (lọc theo năm, 200 bản ghi/trang), không đăng nhập.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import http_cache
from bs4 import BeautifulSoup

BASE = "https://vanban.chinhphu.vn/he-thong-van-ban?classid=2&mode=1"
PREFIX = "ctrl_191017_163$"


def search(client, year: str, keyword: str = "", per_page: str = "200") -> list[dict]:
    html, _ = http_cache.fetch(client, BASE)
    soup = BeautifulSoup(html, "html.parser")
    form = soup.find("form")
    data = {i["name"]: i.get("value", "") for i in form.find_all("input")
            if i.get("name") and i.get("type") in ("hidden", None, "text")}
    for sel in form.find_all("select"):
        name = sel.get("name", "")
        if name.startswith(PREFIX):
            opt = sel.find("option", selected=True) or sel.find("option")
            data[name] = opt.get("value")
    data[PREFIX + "drdDocYear"] = year
    data[PREFIX + "drdRecordPerPage"] = per_page
    data[PREFIX + "txtSearchKeyword"] = keyword
    data[PREFIX + "btnSearch"] = "Tìm kiếm"
    http_cache._wait("vanban.chinhphu.vn")
    resp = client.post(BASE, data=data)
    resp.raise_for_status()
    s2 = BeautifulSoup(resp.text, "html.parser")
    rows, seen = [], set()
    for a in s2.find_all("a", href=True):
        m = re.search(r"docid=(\d+)&classid=2", a["href"])
        if not m or m.group(1) in seen:
            continue
        txt = a.get_text(" ", strip=True)
        mm = re.match(r"(\S+)\s+(\d{2}/\d{2}/\d{4})$", txt)
        if mm:
            seen.add(m.group(1))
            rows.append({"docid": m.group(1), "so": mm.group(1), "ngay": mm.group(2)})
    return rows


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--years", nargs="+", default=[str(y) for y in range(2020, 2027)])
    ap.add_argument("--out", type=Path, default=Path("data/corpus_cache/cp_year_lists.json"))
    a = ap.parse_args(argv)
    client = http_cache.make_client()
    res = {}
    for y in a.years:
        res[y] = search(client, y)
        print(y, len(res[y]), flush=True)
    a.out.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8", newline="\n")
    random.seed(7)
    return 0


if __name__ == "__main__":
    sys.exit(main())


RE_YEAR_SO = re.compile(r"/(?:19|20)\d{2}/|^\d+/(?:19|20)\d{2}")
RE_PTR = re.compile(r"(sửa đổi|bổ sung|thay thế|bãi bỏ|điều chỉnh)[^.;\n]{0,200}?(?:Quyết định|Chỉ thị|Kế hoạch|Thông báo)\s+số\s+"
                    r"(\d{1,5}/[A-ZĐ][\w\-ĐÂ]*)", re.IGNORECASE)


def probe(per_year: int = 14) -> dict:
    import pdfplumber

    client = http_cache.make_client()
    lists = json.loads(Path("data/corpus_cache/cp_year_lists.json").read_text(encoding="utf-8"))
    hi = {y: max(int(r["docid"]) for r in rows) for y, rows in lists.items()}
    years = sorted(hi)
    rnd = random.Random(11)
    out = []
    for i, y in enumerate(years):
        lo = hi[years[i - 1]] if i else hi[y] - 8000
        for d in rnd.sample(range(lo, hi[y]), per_year):
            rec = {"year": y, "docid": d}
            try:
                html, _ = http_cache.fetch(client, f"https://vanban.chinhphu.vn/?docid={d}&pageid=27160")
            except Exception as exc:  # noqa: BLE001
                rec["err"] = type(exc).__name__
                out.append(rec)
                continue
            soup = BeautifulSoup(html, "html.parser")
            for s in soup(["script", "style"]):
                s.decompose()
            t = " ".join(soup.get_text(" ", strip=True).split())
            so = re.search(r"Số ký hiệu (\S+) Ngày ban hành", t)
            loai = re.search(r"Loại văn bản (.+?) Cơ quan ban hành (.+?) Người ký", t)
            files = [a["href"] for a in soup.find_all("a", href=True) if "datafiles.chinhphu.vn" in a["href"]]
            if not (so and files):
                rec["skip"] = "không có số/tệp"
                out.append(rec)
                continue
            rec.update(so=so.group(1), loai=loai.group(1) if loai else "?", co_quan=loai.group(2) if loai else "?")
            if RE_YEAR_SO.search(rec["so"]):
                rec["skip"] = "QPPL (số có năm)"
                out.append(rec)
                continue
            if not files[0].lower().endswith(".pdf"):
                rec["skip"] = "không phải PDF"
                out.append(rec)
                continue
            try:
                http_cache.fetch(client, files[0])
                with pdfplumber.open(http_cache._cache_path(files[0])) as pdf:
                    n = len(pdf.pages)
                    sample = pdf.pages[: min(n, 5)]
                    counts = [len((p.extract_text() or "").strip()) for p in sample]
                    rec["pages"], rec["chars_per_page"] = n, sum(counts) // max(len(counts), 1)
                    rec["text_ok"] = rec["chars_per_page"] >= 300 and sum(c >= 30 for c in counts) / len(counts) >= 0.8
                    if rec["text_ok"]:
                        text = "\n".join((p.extract_text() or "") for p in pdf.pages[:12])
                        rec["pointers"] = sorted({m.group(2) for m in RE_PTR.finditer(text)})
            except Exception as exc:  # noqa: BLE001
                rec["err"] = type(exc).__name__
            out.append(rec)
        print(y, len(out), flush=True)
    Path("data/corpus_cache/cp_probe.json").write_text(json.dumps(out, ensure_ascii=False, indent=1),
                                                       encoding="utf-8", newline="\n")
    return {"n": len(out)}


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "probe":
    probe()
    sys.exit(0)
