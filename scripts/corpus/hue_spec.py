"""Sinh đặc tả build từ chỉ mục hệ thống văn bản của Đại học Huế (qlvb_hue.py).

Chỉ lấy văn bản do Đại học Huế ban hành, đúng 7 loại của đề cương; bỏ văn bản QPPL của Bộ, nghị quyết, và văn bản
có tiêu đề cho thấy dữ liệu cá nhân. Số và ngày ban hành lấy từ chính trang chi tiết của hệ thống (listing_page),
chỉ được dùng khi tệp thiếu số/ngày (xem build_corpus.rescue).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import http_cache
import supplement

LOAI_OK = {"Quyết định", "Quy chế", "Thông báo", "Kế hoạch", "Hướng dẫn - Biểu mẫu",
           "Công văn - Văn bản điều hành khác"}
PERSONAL_TITLE = re.compile(
    r"danh sách|công nhận (?:tốt nghiệp|học vị|danh hiệu)|khen thưởng|kỷ luật|bổ nhiệm|miễn nhiệm|điều động|"
    r"nghỉ hưu|chuyển công tác|cử (?:cán bộ|viên chức|đi)|thành lập (?:hội đồng|tiểu ban|ban|tổ)|công nhận kết quả|"
    r"cấp bằng|học bổng cho|điểm trúng tuyển|trúng tuyển|thí sinh|phê duyệt kết quả|nâng lương|đặc cách|"
    r"hội đồng chức danh|công nhận.*giáo sư|tặng", re.IGNORECASE)


def slug_words(text: str, n: int = 8) -> str:
    return " ".join(re.sub(r"^\S+\s*:\s*", "", text).split()[:n])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--index", type=Path, nargs="+", default=sorted(Path("data/corpus_cache").glob("qlvb_hue_index*.jsonl")))
    ap.add_argument("--out", type=Path, default=Path("scripts/corpus/specs/hue_auto.json"))
    a = ap.parse_args(argv)
    client = http_cache.make_client()
    rows, seen_ids = [], set()
    for idx in a.index:
        for line in idx.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r0 = json.loads(line)
                if r0["id"] not in seen_ids:
                    seen_ids.add(r0["id"])
                    rows.append(r0)
    specs, skipped = [], {"co_quan": 0, "loai": 0, "ca_nhan": 0, "khong_co_tep": 0}
    for r in rows:
        if r["co_quan"] != "Đại học Huế":
            skipped["co_quan"] += 1
            continue
        if r["loai"] not in LOAI_OK:
            skipped["loai"] += 1
            continue
        if PERSONAL_TITLE.search(r["trich_yeu"] or ""):
            skipped["ca_nhan"] += 1
            continue
        files = [f for f in r["files"] if f.lower().endswith((".pdf", ".docx"))]
        if not files:
            skipped["khong_co_tep"] += 1
            continue
        data, _ = http_cache.fetch(client, r["detail_url"])
        text = supplement.page_text(data)
        m = re.search(r"Số hiệu văn bản \S+ Thời điểm tạo [\d\-: ]+ Ngày ban hành \d{4}-\d{2}-\d{2}", text)
        if not m:
            skipped["khong_co_tep"] += 1
            continue
        for k, f in enumerate(files):
            spec = {"doc_key": f"DHH-{r['id']}-{k}", "group_id": "pool", "seq": 90 + k,
                    "slug": slug_words(r["trich_yeu"]), "co_quan": "Đại học Huế", "file_url": f,
                    "source_page": r["detail_url"], "issuer_hosts": ["hueuni.edu.vn"], "qlvb_id": r["id"],
                    "qlvb_loai": r["loai"], "qlvb_so": r["so"], "qlvb_ngay": r["ngay"]}
            if k == 0:
                spec["so_ngay"] = {"so": r["so"], "ngay": r["ngay"], "trich": m.group(0),
                                   "nguon": f"listing_page:{r['detail_url']}"}
            specs.append(spec)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(specs, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(f"{len(specs)} tệp từ {len(rows)} bản ghi; bỏ: {skipped}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
