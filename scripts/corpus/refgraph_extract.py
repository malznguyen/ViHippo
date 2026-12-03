"""Rút quan hệ tham chiếu ứng viên từ văn bản trong kho để lập data/reference_graph.jsonl và external_refs.jsonl.

Độc lập với ViHippoRAG: không import vihippo, và các mẫu dưới đây được viết riêng cho bước này.
Mỗi quan hệ mang `evidence` là đoạn trích NGUYÊN VĂN (≤ 40 từ) trong văn bản nguồn; `verified` luôn là false để học viên
kiểm thủ công. Quan hệ tới văn bản ngoài kho chỉ được giữ khi là sửa đổi/bổ sung/thay thế/bãi bỏ/ban hành kèm theo;
căn cứ và dẫn chiếu tới văn bản ngoài kho chỉ ghi vào external_refs khi là văn bản QPPL.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

SO = r"(\d{1,5}(?:/\s*[A-ZĐ0-9][\wĐÂ]*(?:\s*-\s*[\wĐÂ]+)*)+)"
KIND_WORD = r"(Quyết định|Quy chế|Quy định|Thông báo|Kế hoạch|Hướng dẫn|Công văn|Thông tư|Nghị định|Nghị quyết|Luật|Pháp lệnh)"
RE_CITE = re.compile(KIND_WORD + r"[^.;\n]{0,160}?\bsố\s+" + SO)
RE_CITE_DIRECT = re.compile(KIND_WORD + r"\s+số\s+" + SO + r"(?:\s+ngày\s+\d{1,2}(?:\s+tháng\s+\d{1,2}\s+năm|/\d{1,2}/)\s*\d{4})?")
RE_REPLACE = re.compile(r"(thay thế|bãi bỏ)(?: cho)?\s+" + KIND_WORD + r"\s+số\s+" + SO
                        + r"(?:\s+ngày\s+\d{1,2}(?:\s+tháng\s+\d{1,2}\s+năm|/\d{1,2}/)\s*\d{4})?", re.IGNORECASE)
RE_REPEAL_PROVISIONS = re.compile(
    r"bãi bỏ\s+((?:điều|khoản|điểm)\s+[^;\n]{1,200}?)\s+của\s+(?:Quy định|Quy chế)\b"
    r"[^;\n]{0,200}?\bQuyết định số\s+" + SO, re.IGNORECASE)
RE_AMEND = re.compile(r"(Sửa đổi, bổ sung|Sửa đổi|Bổ sung|Bãi bỏ)\s+((?:điểm\s+\w\s+)?(?:khoản\s+[\d, và]+\s+)?"
                      r"(?:Điều\s+\d+(?:\s*,\s*\d+)*)|một số điều|một số nội dung)", re.IGNORECASE)
RE_KEM = re.compile(r"\(Ban hành\s+(?:kèm\s+)?theo Quyết định số:?\s+" + SO + r"[^\n)]*\)?", re.IGNORECASE)
RE_KEM_BLANK = re.compile(r"\(Ban hành\s+(?:kèm\s+)?theo Quyết định số:?\s*/[\w\-Đ]+[^\n)]*\)?", re.IGNORECASE)
RE_TITLE_KEM = re.compile(r"ban hành kèm theo Quyết định số\s+" + SO, re.IGNORECASE)
QPPL_SO = re.compile(r"/(?:TT|NĐ|NQ|UBTVQH|PL|QH|L)\b|/TT-|/NĐ-CP|/QH\d*|/NQ-|TTLT|/VBHN", re.IGNORECASE)
QPPL_KIND = {"Thông tư", "Nghị định", "Nghị quyết", "Luật", "Pháp lệnh"}
RE_DATE = re.compile(r"ngày\s+(\d{1,2})(?:\s+tháng\s+(\d{1,2})\s*năm\s*|/(\d{1,2})/)(\d{4})", re.IGNORECASE)


def clip(s: str, n: int = 38) -> str:
    w = s.split(" ")
    return " ".join(w[:n]) if len(w) > n else s


def head_body(text: str) -> tuple[str, str]:
    m = re.search(r"^QUYẾT ĐỊNH:\s*$|^Điều 1\.", text, re.MULTILINE)
    return (text[:m.start()], text[m.start():]) if m else (text, "")


def extract(manifest: dict[str, dict], texts: dict[str, str]):
    by_so: dict[str, list[str]] = defaultdict(list)
    by_kem: dict[str, list[str]] = defaultdict(list)
    for k, r in manifest.items():
        if r["so_ky_hieu"]:
            by_so[r["so_ky_hieu"]].append(k)
        if r["kem_theo_so"]:
            by_kem[r["kem_theo_so"]].append(k)
    rels: list[dict] = []
    ext: dict[str, dict] = {}

    def add(src_key, kind, dst_so, evidence, src_loc, dst_loc=None, eff=None, dst_is_attached=False):
        dst_so = re.sub(r"/\s*", "/", dst_so)
        dst_so = re.sub(r"\s*-\s*", "-", dst_so)
        src = manifest[src_key]
        src_id = src["so_ky_hieu"] or (f"{src['kem_theo_so']}#kem" if src["kem_theo_so"] else src_key)
        def resolve(options: list[str]) -> str | None:
            candidates = [k for k in options if k != src_key]
            cited_dates = set()
            date_matches = []
            if m := RE_DATE.search(evidence):
                date_matches.append(m)
            else:
                for mention in re.finditer(re.escape(dst_so), texts[src_key]):
                    tail = texts[src_key][mention.end():mention.end() + 80].lstrip(" ,")
                    if m := RE_DATE.match(tail):
                        date_matches.append(m)
            for m in date_matches:
                try:
                    cited_dates.add(date(int(m[4]), int(m[2] or m[3]), int(m[1])).isoformat())
                except ValueError:
                    return None
            if len(cited_dates) > 1:
                return None
            if cited_dates:
                candidates = [k for k in candidates if manifest[k].get("ngay_ban_hanh") in cited_dates]
            src_date = src.get("ngay_ban_hanh")
            candidates = [k for k in candidates if not src_date or not manifest[k].get("ngay_ban_hanh")
                          or src_date >= manifest[k]["ngay_ban_hanh"]]
            identities = {(manifest[k].get("co_quan"), manifest[k].get("ngay_ban_hanh")) for k in candidates}
            return candidates[0] if len(identities) == 1 and candidates else None

        options = by_kem.get(dst_so, []) if dst_is_attached else by_so.get(dst_so, [])
        dst_key = resolve(options)
        if dst_key == src_key:
            return
        in_kho = dst_key is not None
        if not in_kho and options:
            return
        if not in_kho:
            match = RE_DATE.search(evidence)
            try:
                cited_date = date(int(match[4]), int(match[2] or match[3]), int(match[1])).isoformat() if match else None
            except ValueError:
                cited_date = None
            entry = ext.setdefault(dst_so, {"so_ky_hieu": dst_so, "loai": "Văn bản hành chính",
                                             "ngay_ban_hanh": cited_date, "trich_yeu": clip(evidence, 30),
                                             "cited_by": [], "verified": False,
                                             "kind": "legal" if QPPL_SO.search(dst_so) else "administrative"})
            if src_key not in entry["cited_by"]:
                entry["cited_by"].append(src_key)
        rels.append({"src": src_id, "kind": kind,
                     "dst": dst_so + ("#kem" if dst_is_attached and in_kho else ""),
                     "src_loc": src_loc, "dst_loc": dst_loc, "evidence": clip(evidence), "effective_from": eff,
                     "verified": False, "src_doc_key": src_key, "dst_doc_key": dst_key,
                     "dst_external": not in_kho, "dst_attached": dst_is_attached})

    for key, text in texts.items():
        r = manifest[key]
        head, body = head_body(text)
        eff = r["hieu_luc_tu"]
        if m := RE_KEM.search(text[:900]):
            add(key, "ban_hanh_kem_theo", m.group(1), m.group(0), "tiêu đề")
        elif r.get("kem_so_tu_van_ban_nguon") and (m := RE_KEM_BLANK.search(text[:900])):
            add(key, "ban_hanh_kem_theo", r["kem_theo_so"], m.group(0), "tiêu đề")
        title = " ".join(text.splitlines()[5:8])
        amend_target = (m.group(1) if r.get("loai") == "Quyết định"
                        and re.search(r"sửa đổi|bổ sung|bãi bỏ", title, re.IGNORECASE)
                        and (m := RE_TITLE_KEM.search(title)) else None)
        # căn cứ (phần đầu)
        for line in head.splitlines():
            if not line.startswith("Căn cứ"):
                continue
            for c in RE_CITE_DIRECT.finditer(line):
                kind_w, so = c.group(1), c.group(2)
                if kind_w in QPPL_KIND or QPPL_SO.search(so):
                    ext.setdefault(so, {"so_ky_hieu": so, "loai": kind_w, "ngay_ban_hanh": None,
                                        "trich_yeu": clip(line, 30), "cited_by": [], "verified": False,
                                        "kind": "legal"})
                    if key not in ext[so]["cited_by"]:
                        ext[so]["cited_by"].append(key)
                else:
                    add(key, "can_cu", so, c.group(0), "phần căn cứ")
        # thân văn bản
        for line in body.splitlines():
            for c in RE_REPEAL_PROVISIONS.finditer(line):
                add(key, "bai_bo", c.group(2), c.group(0), "Điều hiệu lực/thi hành", c.group(1), eff,
                    dst_is_attached=True)
            for c in RE_REPLACE.finditer(line):
                kind = "thay_the" if c.group(1).lower().startswith("thay") else "bai_bo"
                add(key, kind, c.group(3), c.group(0), "Điều hiệu lực/thi hành", None, eff,
                    dst_is_attached=c.group(2) in ("Quy chế", "Quy định"))
            if amend_target:
                previous_amend = False
                for c in RE_AMEND.finditer(line):
                    # A later amendment phrase in the same sentence can describe the
                    # earlier decision, rather than introduce another operative change.
                    if previous_amend:
                        continue
                    previous_amend = True
                    kind = "bai_bo" if c.group(1).lower().startswith("bãi") else (
                        "bo_sung" if c.group(1).lower().startswith("bổ") else "sua_doi")
                    explicit = re.match(r"\s+của\s+Quyết định\s+số\s+" + SO,
                                        line[c.end():], re.IGNORECASE)
                    target = explicit.group(1) if explicit else amend_target
                    end = c.end() + (explicit.end() if explicit else 40)
                    add(key, kind, target, clip(line[c.start():end]), "khoản sửa đổi", c.group(2),
                        eff, dst_is_attached=not explicit)
            for c in RE_CITE_DIRECT.finditer(line):
                kind_w, so = c.group(1), c.group(2)
                if RE_REPLACE.search(line[max(0, c.start() - 30):c.end()]):
                    continue
                if kind_w in QPPL_KIND or QPPL_SO.search(so):
                    ext.setdefault(so, {"so_ky_hieu": so, "loai": kind_w, "ngay_ban_hanh": None,
                                        "trich_yeu": clip(line, 30), "cited_by": [], "verified": False,
                                        "kind": "legal"})
                    if key not in ext[so]["cited_by"]:
                        ext[so]["cited_by"].append(key)
                else:
                    normalized_so = re.sub(r"\s*-\s*", "-", re.sub(r"/\s*", "/", so))
                    prefix = line[:c.start()]
                    attached_context = re.search(r"Quy (?:chế|định)[^.;]{0,180}\(Ban hành kèm theo\s*$",
                                                 prefix, re.IGNORECASE)
                    attached = normalized_so in by_kem and (
                        kind_w in ("Quy chế", "Quy định") or bool(attached_context))
                    evidence = line[attached_context.start():c.end()] if attached_context else c.group(0)
                    add(key, "dan_chieu", so, evidence, "thân văn bản", None, None, dst_is_attached=attached)
    seen, uniq = set(), []
    for x in rels:
        k = (x["src_doc_key"], x["kind"], x["dst"], x["evidence"])
        if k not in seen:
            seen.add(k)
            uniq.append(x)
    return uniq, list(ext.values())


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--manifest", type=Path, default=Path("data/corpus_manifest.jsonl"))
    ap.add_argument("--graph", type=Path, default=Path("data/reference_graph.jsonl"))
    ap.add_argument("--external", type=Path, default=Path("data/external_refs.jsonl"))
    ap.add_argument("--keep-hand", action="store_true",
                    help="giữ các dòng đã lập tay (src_doc_key thuộc nhóm pilot) thay vì ghi đè")
    a = ap.parse_args(argv)
    manifest = {r["doc_key"]: r for r in map(json.loads, a.manifest.read_text(encoding="utf-8").splitlines()) if r}
    texts = {k: Path(r["txt_path"]).read_text(encoding="utf-8") for k, r in manifest.items()}
    rels, ext = extract(manifest, texts)
    hand: list[dict] = []
    if a.keep_hand and a.graph.exists():
        for line in a.graph.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            item = json.loads(line)
            if item.get("src_doc_key") not in manifest:
                continue
            source = manifest[item["src_doc_key"]]
            own = source.get("so_ky_hieu") or source.get("kem_theo_so") or ""
            if (source.get("loai") in ("Quy chế", "Quy định")
                    and item.get("kind") in ("sua_doi", "bo_sung", "bai_bo")
                    and own and item.get("dst", "").split("/")[0] == own.split("/")[0]
                    and re.search(r"luật|thông tư", item.get("evidence", ""), re.IGNORECASE)):
                continue
            if item.get("dst_doc_key") and item["dst_doc_key"] not in manifest:
                item["dst_doc_key"] = None
            hand.append(item)
        hand_keys = {(h.get("src_doc_key"), h.get("kind"), h.get("dst"), h.get("evidence")) for h in hand}
        rels = [x for x in rels if (x["src_doc_key"], x["kind"], x["dst"], x["evidence"]) not in hand_keys]
    out = hand + rels
    # Loại cạnh cũ bị cắt cụt số khi cùng câu đã có cạnh với số đầy đủ hơn.
    out = [edge for edge in out if not any(
        other["src_doc_key"] == edge["src_doc_key"] and other["kind"] == edge["kind"]
        and other["evidence"] == edge["evidence"]
        and other["dst"].startswith(edge["dst"] + "/") for other in out)]
    for edge in out:
        edge["dst_external"] = not bool(edge.get("dst_doc_key"))
        if edge["dst_external"] and edge["dst"].endswith("#kem"):
            edge["dst"] = edge["dst"][:-4]
            edge["dst_attached"] = True
    a.graph.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in out), encoding="utf-8", newline="\n")
    old_ext = {}
    if a.external.exists():
        old_ext = {r["so_ky_hieu"]: r for r in map(json.loads, a.external.read_text(encoding="utf-8").splitlines()) if r}
    for e in ext:
        old = old_ext.setdefault(e["so_ky_hieu"], e)
        old["cited_by"] = sorted(set(old.get("cited_by", [])) | set(e["cited_by"]))
        old["kind"] = e["kind"]
    for edge in out:
        if not edge["dst_external"]:
            continue
        so = edge["dst"]
        entry = old_ext.setdefault(so, {"so_ky_hieu": so, "loai": "Văn bản hành chính",
                                        "ngay_ban_hanh": None, "trich_yeu": edge.get("evidence", ""),
                                        "cited_by": [], "verified": False, "kind": "administrative"})
        entry.setdefault("kind", "legal" if QPPL_SO.search(so) else "administrative")
        entry["cited_by"] = sorted(set(entry["cited_by"]) | {edge["src_doc_key"]})
    for old in old_ext.values():
        old.setdefault("kind", "legal")
        old["cited_by"] = [key for key in old.get("cited_by", []) if key in manifest]
    a.external.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in old_ext.values()),
                          encoding="utf-8", newline="\n")
    print(f"{len(out)} quan hệ ({len(hand)} lập tay), {len(old_ext)} văn bản ngoài kho")
    return 0


if __name__ == "__main__":
    sys.exit(main())
