"""Tải, kiểm tra lớp văn bản, chuyển .txt và lập danh mục từ các tệp đặc tả nhóm (scripts/corpus/specs/*.json).

Chạy lại được: response được cache ở data/corpus_cache; --resume bỏ qua văn bản đã có trong danh mục.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import check_text_layer as ctl
import convert
import http_cache
import pdf_meta
import supplement

LOAI_CODE = {"QUYẾT ĐỊNH": "qd", "QUY CHẾ": "quy_che", "QUY ĐỊNH": "quy_dinh", "HƯỚNG DẪN": "hd",
             "KẾ HOẠCH": "kh", "THÔNG BÁO": "tb", "CÔNG VĂN": "cv"}
LOAI_NAME = {"QUYẾT ĐỊNH": "Quyết định", "QUY CHẾ": "Quy chế", "QUY ĐỊNH": "Quy định", "HƯỚNG DẪN": "Hướng dẫn",
             "KẾ HOẠCH": "Kế hoạch", "THÔNG BÁO": "Thông báo", "CÔNG VĂN": "Công văn"}
RE_SO = re.compile(r"^Số:\s*(\S+)", re.MULTILINE)
RE_NGAY = re.compile(r"ngày (\d{1,2}) tháng (\d{1,2}) năm (\d{4})")
RE_KEM = re.compile(r"Ban hành kèm theo Quyết định số (\S+?) ngày (\d{1,2})/(\d{1,2})/(\d{4})")
RE_HL = re.compile(r"có hiệu lực(?: thi hành)?(?: kể)? từ ngày (\d{1,2})/(\d{1,2})/(\d{4})")
RE_HL_KY = re.compile(r"có hiệu lực (?:kể )?từ ngày ký")
PERSONAL = re.compile(r"Ngày sinh|Họ và tên\s*\|", re.IGNORECASE)


NL = chr(10)


def slugify(s: str) -> str:
    s = unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def sniff(data: bytes) -> str:
    if data[:4] == b"%PDF" or b"%PDF" in data[:1024]:
        return "pdf"
    if data[:2] == b"PK":
        return "docx"
    if data[:8] == bytes.fromhex("D0CF11E0A1B11AE1"):
        return "doc"
    return "other"


def iso(d, m, y) -> str:
    return date(int(y), int(m), int(d)).isoformat()


def meta_from_text(text: str) -> dict:
    lines = text.splitlines()
    loai = next((l for l in lines[:12] if l in LOAI_CODE), "")
    idx = lines.index(loai) if loai else 0
    trich_yeu = lines[idx + 1] if loai and idx + 1 < len(lines) else ""
    head = "\n".join(lines[:idx + 1])
    so = (m.group(1) if (m := RE_SO.search(head)) else None)
    m = RE_NGAY.search(head)
    ngay = iso(*m.groups()) if m else None
    kem = RE_KEM.search(text[:1200])
    kem_so = kem.group(1) if kem else None
    if not ngay and kem:
        ngay = iso(kem.group(2), kem.group(3), kem.group(4))
    hl_m = RE_HL.search(text)
    hl = iso(hl_m.group(3), hl_m.group(2), hl_m.group(1)) if hl_m else None
    if not hl and RE_HL_KY.search(text):
        hl = ngay
    return {"loai_key": loai, "trich_yeu": trich_yeu, "so_ky_hieu": so, "ngay_ban_hanh": ngay,
            "kem_theo_so": kem_so, "hieu_luc_tu": hl, "agency": lines[0] if lines else ""}


def load_specs(paths: list[Path]) -> list[dict]:
    docs = []
    for p in paths:
        docs.extend(json.loads(p.read_text(encoding="utf-8")))
    return docs


def rescue(client, spec, raw_path: Path, kind: str, check, manifest: dict, done: dict, out: Path):
    """Thử lấy số/ngày còn thiếu: trong chính tệp, rồi từ đặc tả (listing_page / cited_by). Trả (Supplement|None, lý do)."""
    need = set(check.formal_missing)
    if kind == "pdf":
        info = pdf_meta.read_embedded(raw_path)
        if info.found:
            return supplement.Supplement(info.so if "so" in need else None, info.ngay if "ngay" in need else None,
                                         info.nguon or "file", info.trich or ""), ""
    block = spec.get("so_ngay")
    if not block:
        return None, "không tìm thấy số/ngày trong tệp (annotation, AcroForm, chữ ký) và đặc tả không có nguồn bổ sung"

    def fetch_text(url: str) -> str:
        data, _ = http_cache.fetch(client, url)
        return supplement.page_text(data)

    def doc_text(key: str) -> str | None:
        rec = manifest.get(key) or done.get(key)
        return supplement.read_text_file(Path(rec["txt_path"])) if rec else None

    if block["nguon"].startswith("listing_page:"):
        html, _ = http_cache.fetch(client, block["nguon"].split(":", 1)[1])
        if spec["file_url"] not in html.decode("utf-8", "replace"):
            return None, "trang danh sách không liên kết tới đúng tệp đang xét (file_url)"
    try:
        sup = supplement.verify(block, fetch_text=fetch_text, doc_text=doc_text, issuer_hosts=spec.get("issuer_hosts"))
    except ValueError as exc:
        return None, f"nguồn bổ sung số/ngày không hợp lệ: {exc}"
    if "so" in need and not sup.so or "ngay" in need and not sup.ngay:
        return None, "nguồn bổ sung không đủ cả số và ngày còn thiếu"
    sup.so = sup.so if "so" in need else None
    sup.ngay = sup.ngay if "ngay" in need else None
    return sup, ""


def reject(rej: list[dict], spec: dict, reason: str, **extra) -> None:
    rej.append({"url": spec["file_url"], "doc_key": spec["doc_key"], "group_id": spec["group_id"],
                "source_page": spec.get("source_page"), "reason": reason, **extra})


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--spec", type=Path, nargs="+", default=sorted(Path("scripts/corpus/specs").glob("*.json")))
    ap.add_argument("--out", type=Path, default=Path("data"))
    ap.add_argument("--resume", action="store_true", help="bỏ qua văn bản đã có trong danh mục")
    args = ap.parse_args(argv)
    out: Path = args.out
    manifest_path, rejected_path = out / "corpus_manifest.jsonl", out / "corpus_rejected.jsonl"
    done: dict[str, dict] = {}
    if manifest_path.exists():
        for line in manifest_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                done[r["doc_key"]] = r
    manifest: dict[str, dict] = {}
    rejected: list[dict] = []
    seen_sha: dict[str, str] = {}
    seen_so: dict[tuple, str] = {}
    used_txt: set[str] = set()
    client = http_cache.make_client()
    today = date.today().isoformat()
    for spec in load_specs(args.spec):
        base = spec["doc_key"]
        if args.resume and any(k == base or k.startswith(base + "+") for k in done):
            for k, v in done.items():
                if k == base or k.startswith(base + "+"):
                    manifest[k] = v
            continue
        try:
            data, _ = http_cache.fetch(client, spec["file_url"])
        except Exception as exc:  # noqa: BLE001
            reject(rejected, spec, f"không tải được: {type(exc).__name__}")
            continue
        kind = sniff(data)
        if kind != "pdf" and kind != "docx":
            reject(rejected, spec, {"doc": "tệp .doc cũ"}.get(kind, "định dạng không nhận (không phải PDF/DOCX)"))
            continue
        sha = hashlib.sha256(data).hexdigest()
        if sha in seen_sha:
            reject(rejected, spec, f"trùng sha256 với {seen_sha[sha]}")
            continue
        raw_dir = out / "corpus_raw" / spec["group_id"]
        raw_dir.mkdir(parents=True, exist_ok=True)
        raw_path = raw_dir / f"{spec['seq']:02d}_{slugify(spec['slug'])[:60]}_{slugify(base)}.{kind}"
        raw_path.write_bytes(data)
        check = ctl.check_file(raw_path)
        so_override = ngay_override = None
        nguon = trich = None
        rescuable = {ctl.REASON_NO_SO, ctl.REASON_NO_DATE}
        if not check.ok and check.reasons and set(check.reasons) <= rescuable:
            sup, why = rescue(client, spec, raw_path, kind, check, manifest, done, out)
            if sup is None:
                check.reasons.append(why)
            else:
                so_override, ngay_override = sup.so, sup.ngay
                nguon, trich = sup.nguon, sup.trich
                check.ok = True
        if not check.ok:
            raw_path.unlink()
            if not any(raw_dir.iterdir()):
                raw_dir.rmdir()
            reject(rejected, spec, "; ".join(check.reasons), sha256=sha)
            continue
        parts = convert.convert_parts(raw_path, so_override, ngay_override)
        seen_sha[sha] = base
        for part, (text, appendix) in enumerate(parts):
            meta = meta_from_text(text)
            key = base if part == 0 else f"{base}+{part}"
            if PERSONAL.search(text) and len(PERSONAL.findall(text)) >= 3:
                reject(rejected, spec, "dữ liệu cá nhân (họ tên kèm ngày sinh)", sha256=sha)
                continue
            so = meta["so_ky_hieu"]
            co_quan = spec.get("co_quan") or meta["agency"]
            if so and (so, co_quan) in seen_so:
                reject(rejected, spec, f"trùng số ký hiệu và cơ quan với {seen_so[(so, co_quan)]}", sha256=sha)
                continue
            if so:
                seen_so[(so, co_quan)] = key
            code = LOAI_CODE.get(meta["loai_key"], "vb")
            so_short = (so or meta["kem_theo_so"] or "x").split("/")[0].lstrip("0") or "0"
            slug = slugify(spec["slug"] if part == 0 else spec.get("attached_slug", spec["slug"] + "_kem_theo"))
            seq = spec["seq"] + (part * 0.5)
            name = f"{int(seq * 10) // 10:02d}{'b' if part else ''}_{code}_{so_short}_{slug}.txt"
            if f"{spec['group_id']}/{name}" in used_txt:
                name = name.replace(".txt", f"_{slugify(base)}.txt")
            used_txt.add(f"{spec['group_id']}/{name}")
            txt_path = out / "corpus" / spec["group_id"] / name
            txt_path.parent.mkdir(parents=True, exist_ok=True)
            txt_path.write_text(text, encoding="utf-8", newline=NL)
            app_path = None
            if appendix:
                app_path = txt_path.parent / "appendix" / name
                app_path.parent.mkdir(parents=True, exist_ok=True)
                app_path.write_text(appendix, encoding="utf-8", newline=NL)
            elif (txt_path.parent / "appendix" / name).exists():
                (txt_path.parent / "appendix" / name).unlink()
            lines = text.splitlines()
            file_trich = " | ".join(l for l in lines[:8] if l.startswith(("Số:", "(Ban hành")) or RE_NGAY.search(l))
            manifest[key] = {
                "doc_key": key, "group_id": spec["group_id"], "so_ky_hieu": so,
                "loai": LOAI_NAME.get(meta["loai_key"], spec.get("loai", "")),
                "trich_yeu": meta["trich_yeu"], "co_quan": co_quan, "ngay_ban_hanh": meta["ngay_ban_hanh"],
                "hieu_luc_tu": spec.get("hieu_luc_tu") or meta["hieu_luc_tu"],
                "het_hieu_luc_tu": spec.get("het_hieu_luc_tu"),
                "tinh_trang_theo_nguon": spec.get("tinh_trang_theo_nguon", "không ghi"),
                "kem_theo_so": meta["kem_theo_so"],
                "source_page": spec.get("source_page"), "file_url": spec["file_url"], "accessed_at": today,
                "file_type": kind, "sha256": sha,
                "raw_path": raw_path.as_posix(), "txt_path": txt_path.as_posix(),
                "so_ngay_nguon": (nguon if part == 0 and nguon else "file"),
                "so_ngay_trich": (trich if part == 0 and trich else file_trich),
                "has_appendix": bool(appendix), "appendix_path": app_path.as_posix() if app_path else None,
                "missing_pages": check.missing_pages,
                "text_check": {"chars_per_page": round(check.chars_per_page), "ok": True},
            }
    manifest_path.write_text("".join(json.dumps(v, ensure_ascii=False) + "\n" for v in manifest.values()),
                             encoding="utf-8", newline="\n")
    rejected_path.write_text("".join(json.dumps(v, ensure_ascii=False) + "\n" for v in rejected),
                             encoding="utf-8", newline="\n")
    print(f"nhận {len(manifest)}, từ chối {len(rejected)}")
    for r in rejected:
        print(" -", r["doc_key"], "|", r["reason"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
