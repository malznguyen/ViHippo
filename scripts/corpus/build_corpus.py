"""Tải, kiểm tra lớp văn bản, chuyển .txt và lập danh mục từ các tệp đặc tả nhóm (scripts/corpus/specs/*.json).

Chạy lại được: response được cache ở data/corpus_cache; --resume bỏ qua văn bản đã có trong danh mục.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).parent))

import check_text_layer as ctl
import convert
import http_cache
import pdf_meta
import supplement
from bs4 import BeautifulSoup

LOAI_CODE = {"QUYẾT ĐỊNH": "qd", "QUY CHẾ": "quy_che", "QUY ĐỊNH": "quy_dinh", "HƯỚNG DẪN": "hd",
             "KẾ HOẠCH": "kh", "THÔNG BÁO": "tb", "CÔNG VĂN": "cv"}
LOAI_NAME = {"QUYẾT ĐỊNH": "Quyết định", "QUY CHẾ": "Quy chế", "QUY ĐỊNH": "Quy định", "HƯỚNG DẪN": "Hướng dẫn",
             "KẾ HOẠCH": "Kế hoạch", "THÔNG BÁO": "Thông báo", "CÔNG VĂN": "Công văn"}
RE_SO = re.compile(r"^Số:\s*(\S+)", re.MULTILINE)
RE_NGAY = re.compile(r"ngày (\d{1,2}) tháng (\d{1,2}) năm (\d{4})")
RE_KEM = re.compile(r"Ban hành\s+(?:kèm\s+)?theo Quyết định số:?\s+(\d+(?:\s*/\s*[\wĐ-]+)+)\s*,?\s+"
                    r"ngày\s+(\d{1,2})(?:/|\s+tháng\s+)(\d{1,2})(?:/|\s*năm\s*)(\d{4})",
                    re.IGNORECASE)
RE_KEM_BLANK = re.compile(r"\(Ban hành\s+(?:kèm\s+)?theo Quyết định số:?\s*(/[\w\-Đ]+)\s+ngày\s*(\d{1,2})?\s*"
                           r"tháng\s*(\d{1,2})?\s*năm\s*(\d{4})", re.IGNORECASE)
RE_HL = re.compile(r"có hiệu lực(?: thi hành)?(?: kể)? từ ngày\s+(\d{1,2})(?:/|\s+tháng\s+)"
                   r"(\d{1,2})(?:/|\s+năm\s+)(\d{4})", re.IGNORECASE)
RE_HL_KY = re.compile(r"có hiệu lực (?:kể )?từ ngày ký")
PERSONAL = re.compile(r"Ngày sinh|Họ và tên\s*\|", re.IGNORECASE)
NAMED_PERSON = re.compile(r"\b(?:[Ôô]ng|[Bb]à)\s+(?:[A-ZÀ-Ỹ][a-zà-ỹ]+\s+){1,3}[A-ZÀ-Ỹ][a-zà-ỹ]+")
QPPL_NUMBER = re.compile(r"^\d+/\d{4}/QĐ-(?:TTg|B[A-ZĐ]+|UBND)$", re.IGNORECASE)


NL = chr(10)


def slugify(s: str) -> str:
    s = unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def is_consolidated(text: str) -> bool:
    return bool(re.search(r"văn bản hợp nhất", text[:1000], re.IGNORECASE))


def sniff(data: bytes) -> str:
    if data[:4] == b"%PDF" or b"%PDF" in data[:1024]:
        return "pdf"
    if data[:2] == b"PK":
        return "docx"
    if data[:8] == bytes.fromhex("D0CF11E0A1B11AE1"):
        return "doc"
    return "other"


def convert_legacy_doc(raw: Path, output_dir: Path) -> Path:
    """Chỉ chuyển định dạng .doc; không nhận kết quả nếu LibreOffice không chạy thành công."""
    executable = shutil.which("soffice") or shutil.which("libreoffice")
    local = Path(__file__).resolve().parents[2] / "data/corpus_cache/tools/libreoffice/program/soffice.exe"
    if not executable and local.is_file():
        executable = str(local)
    if not executable:
        raise RuntimeError("không tìm thấy LibreOffice")
    profile = (output_dir / "profile").resolve().as_uri()
    result = subprocess.run([executable, f"-env:UserInstallation={profile}", "--headless", "--convert-to", "docx",
                             "--outdir", str(output_dir), str(raw)], capture_output=True, timeout=120, check=False)
    converted = output_dir / f"{raw.stem}.docx"
    if result.returncode or not converted.is_file():
        raise RuntimeError("LibreOffice không chuyển được tệp .doc")
    return converted


def html_lines(data: bytes, selector: str) -> list[str]:
    """Chỉ lấy phần toàn văn được chỉ định, không ghép menu hoặc nội dung trang bên cạnh."""
    soup = BeautifulSoup(data, "html.parser")
    article = soup.select_one(selector)
    if article is None:
        raise ValueError("không tìm thấy phần toàn văn")
    for unwanted in article.select("script,style,nav,footer"):
        unwanted.decompose()
    out = []
    for el in article.select("p,li,tr,h1,h2,h3,h4,div"):
        if el.name != "tr" and el.find_parent("tr"):
            continue
        if el.name != "tr" and el.select_one("p,li,tr,h1,h2,h3,h4,div"):
            continue
        if el.name == "tr":
            value = " | ".join(cell.get_text(" ", strip=True) for cell in el.select("th,td"))
        else:
            value = el.get_text(" ", strip=True)
        if value:
            out.append(value)
    def compact(value: str) -> str:
        return re.sub(r"[\s|]+", "", unicodedata.normalize("NFC", value))

    if not out or compact(article.get_text(" ", strip=True)) != compact(" ".join(out)):
        raise ValueError("không trích được toàn văn HTML theo đúng thứ tự")
    return out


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
    kem_so = re.sub(r"\s*/\s*", "/", kem.group(1)) if kem else None
    if not ngay and kem:
        ngay = iso(kem.group(2), kem.group(3), kem.group(4))
    hl_m = RE_HL.search(text)
    hl = iso(*hl_m.groups()) if hl_m else None
    if not hl and RE_HL_KY.search(text):
        hl = ngay
    return {"loai_key": loai, "trich_yeu": trich_yeu, "so_ky_hieu": so, "ngay_ban_hanh": ngay,
            "kem_theo_so": kem_so, "hieu_luc_tu": hl, "agency": lines[0] if lines else ""}


def attached_metadata_from_primary(meta: dict, text: str, primary: dict) -> bool:
    """Khôi phục danh mục của phần kèm theo từ quyết định cùng tệp, không sửa câu gốc."""
    if meta["kem_theo_so"] or meta["loai_key"] not in ("QUY CHẾ", "QUY ĐỊNH"):
        return False
    blank = RE_KEM_BLANK.search(text[:1600])
    parent_so, parent_day = primary.get("so_ky_hieu"), primary.get("ngay_ban_hanh")
    if (blank and parent_so and parent_day and parent_so.partition("/")[2].casefold() == blank[1][1:].casefold()
            and parent_day[:4] == blank[4] and (not blank[2] or int(blank[2]) == int(parent_day[8:10]))
            and (not blank[3] or int(blank[3]) == int(parent_day[5:7]))):
        meta["kem_theo_so"], meta["ngay_ban_hanh"] = parent_so, parent_day
        return True
    return False


def load_specs(paths: list[Path]) -> list[dict]:
    docs = []
    for p in paths:
        docs.extend(json.loads(p.read_text(encoding="utf-8")))
    return docs


def rescue(client, spec, raw_path: Path, kind: str, check, manifest: dict, done: dict, out: Path):
    """Thử lấy số/ngày còn thiếu: trong chính tệp, rồi từ đặc tả (listing_page / cited_by). Trả (Supplement|None, lý do)."""
    need = set(check.formal_missing)
    if kind == "pdf" and not spec.get("skip_embedded_metadata"):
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
    ap.add_argument("--retry-partial", action="store_true", help="thử lại các phần chưa có của tệp đã tách")
    args = ap.parse_args(argv)
    out: Path = args.out
    manifest_path, rejected_path = out / "corpus_manifest.jsonl", out / "corpus_rejected.jsonl"
    done: dict[str, dict] = {}
    if manifest_path.exists():
        for line in manifest_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                done[r["doc_key"]] = r
    manifest: dict[str, dict] = dict(done) if args.resume else {}
    rejected: list[dict] = []
    seen_sha: dict[str, str] = {r["sha256"]: k for k, r in manifest.items()}
    seen_so: dict[tuple, str] = {(r["so_ky_hieu"], r["co_quan"], r.get("ngay_ban_hanh")): k
                                 for k, r in manifest.items()
                                 if r["so_ky_hieu"]}
    seen_attached = {(r["kem_theo_so"], r["co_quan"], r["ngay_ban_hanh"], r["loai"],
                      " ".join(r["trich_yeu"].casefold().split()),
                      is_consolidated(Path(r["txt_path"]).read_text(encoding="utf-8"))
                      if Path(r["txt_path"]).exists() else False): k for k, r in manifest.items()
                     if r.get("kem_theo_so") and r.get("ngay_ban_hanh")}
    used_txt: set[str] = {f"{r['group_id']}/{Path(r['txt_path']).name}" for r in manifest.values()}
    if args.resume and rejected_path.exists():
        rejected = [json.loads(line) for line in rejected_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    client = http_cache.make_client()
    today = date.today().isoformat()
    for spec in load_specs(args.spec):
        base = spec["doc_key"]
        if args.resume and not args.retry_partial and any(k == base or k.startswith(base + "+") for k in done):
            for k, v in done.items():
                if k == base or k.startswith(base + "+"):
                    manifest[k] = v
            continue
        if args.resume:
            rejected = [r for r in rejected if r.get("doc_key") != base
                        and not str(r.get("doc_key", "")).startswith(base + "+")]
        try:
            data, _ = http_cache.fetch(client, spec["file_url"])
        except Exception as exc:  # noqa: BLE001
            reject(rejected, spec, f"không tải được: {type(exc).__name__}")
            continue
        kind = "html" if spec.get("format") == "html" else sniff(data)
        if kind == "html" and (not (urlsplit(spec["file_url"]).hostname or "").endswith(".edu.vn")
                               or not spec.get("content_selector")):
            reject(rejected, spec, "HTML không có tên miền trường hoặc vùng toàn văn được chỉ định")
            continue
        if kind not in ("pdf", "docx", "doc", "html"):
            reject(rejected, spec, {"doc": "tệp .doc cũ"}.get(kind, "định dạng không nhận (không phải PDF/DOCX)"))
            continue
        sha = hashlib.sha256(data).hexdigest()
        if sha in seen_sha and not (args.resume and args.retry_partial and
                                    (seen_sha[sha] == base or seen_sha[sha].startswith(base + "+"))):
            reject(rejected, spec, f"trùng sha256 với {seen_sha[sha]}")
            continue
        raw_dir = out / "corpus_raw" / spec["group_id"]
        raw_dir.mkdir(parents=True, exist_ok=True)
        raw_path = raw_dir / f"{spec['seq']:02d}_{slugify(spec['slug'])[:60]}_{slugify(base)}.{kind}"
        raw_path.write_bytes(data)
        temp = None
        working_path = raw_path
        if kind == "doc":
            temp = tempfile.TemporaryDirectory()
            try:
                working_path = convert_legacy_doc(raw_path.resolve(), Path(temp.name))
            except (RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
                temp.cleanup()
                raw_path.unlink()
                reject(rejected, spec, f"không chuyển được tệp .doc: {type(exc).__name__}", sha256=sha)
                continue
        lines = []
        pdf_pages = None
        if kind == "html":
            try:
                lines = html_lines(data, spec["content_selector"])
            except ValueError as exc:
                raw_path.unlink()
                reject(rejected, spec, str(exc), sha256=sha)
                continue
            check = ctl.check_text(["\n".join(lines)], quy_che_kem_theo=False)
            if not (check.has_so and check.has_date and check.has_loai):
                check.ok = False
                check.reasons.append("HTML thiếu số, ngày hoặc tên loại trong toàn văn")
        elif kind == "pdf" and spec.get("pdf_engine") == "pypdf":
            try:
                from pypdf import PdfReader

                pdf_pages = [page.extract_text() or "" for page in PdfReader(str(working_path)).pages]
                check = ctl.check_text(pdf_pages)
            except Exception as exc:  # noqa: BLE001
                check = ctl.CheckResult(ok=False, reasons=[f"không đọc được PDF: {type(exc).__name__}"])
        else:
            check = ctl.check_file(working_path)
        so_override = ngay_override = None
        nguon = trich = None
        rescuable = {ctl.REASON_NO_SO, ctl.REASON_NO_DATE}
        if not check.ok and check.reasons and set(check.reasons) <= rescuable:
            sup, why = rescue(client, spec, working_path, kind, check, manifest, done, out)
            if sup is None:
                check.reasons.append(why)
            else:
                so_override, ngay_override = sup.so, sup.ngay
                nguon, trich = sup.nguon, sup.trich
                check.ok = True
        if not check.ok:
            if temp:
                temp.cleanup()
            raw_path.unlink()
            if not any(raw_dir.iterdir()):
                raw_dir.rmdir()
            reject(rejected, spec, "; ".join(check.reasons), sha256=sha)
            continue
        if kind == "html":
            parts = convert.to_corpus_texts_ex(lines)
        elif pdf_pages is not None:
            parts = convert.to_corpus_texts_ex("\n".join(pdf_pages).splitlines(), so_override, ngay_override)
        else:
            parts = convert.convert_parts(working_path, so_override, ngay_override)
        if temp:
            temp.cleanup()
        seen_sha[sha] = base
        primary_meta = meta_from_text(parts[0][0]) if parts else {}
        for part, (text, appendix) in enumerate(parts):
            meta = meta_from_text(text)
            key = base if part == 0 else f"{base}+{part}"
            if args.resume and key in done:
                continue
            if reason := spec.get("exclude_parts", {}).get(str(part)):
                reject(rejected, {**spec, "doc_key": key}, reason, sha256=sha)
                continue
            attached_from_primary = bool(part and attached_metadata_from_primary(meta, text, primary_meta))
            if (part == 0 and not meta["so_ky_hieu"] and not meta["kem_theo_so"]
                    and spec.get("so_ngay") and RE_KEM_BLANK.search(text[:1600])):
                missing = ctl.CheckResult(ok=False, formal_missing=["so", "ngay"])
                supplied, _ = rescue(client, spec, raw_path, kind, missing, manifest, done, out)
                if supplied and attached_metadata_from_primary(
                        meta, text, {"so_ky_hieu": supplied.so, "ngay_ban_hanh": supplied.ngay}):
                    nguon, trich = supplied.nguon, supplied.trich
                    attached_from_primary = True
            if (meta["so_ky_hieu"] and QPPL_NUMBER.match(meta["so_ky_hieu"])) or re.search(
                    r"\(Ban hành kèm theo Thông tư\b", text[:1200], re.IGNORECASE):
                reject(rejected, spec, "văn bản quy phạm pháp luật (chỉ ghi danh mục ngoài kho)", sha256=sha)
                continue
            if (not meta["loai_key"] or not meta["ngay_ban_hanh"] or
                    not meta["so_ky_hieu"] and not (meta["loai_key"] in ("QUY CHẾ", "QUY ĐỊNH")
                                                     and meta["kem_theo_so"])):
                reject(rejected, spec, "văn bản sau chuyển đổi thiếu loại, số hoặc ngày kiểm chứng được", sha256=sha)
                continue
            if kind == "html" and meta["loai_key"] not in ("THÔNG BÁO", "KẾ HOẠCH", "HƯỚNG DẪN", "CÔNG VĂN"):
                reject(rejected, spec, "HTML không thuộc loại văn bản được phép", sha256=sha)
                continue
            full_text = text + "\n" + (appendix or "")
            if NAMED_PERSON.search(full_text) or len(PERSONAL.findall(full_text)) >= 3:
                reject(rejected, spec, "dữ liệu cá nhân (họ tên kèm ngày sinh)", sha256=sha)
                continue
            so = meta["so_ky_hieu"]
            co_quan = spec.get("co_quan") or meta["agency"]
            duplicate_so = (seen_so.get((so, co_quan, meta["ngay_ban_hanh"])) or
                            seen_so.get((so, co_quan, None))) if so else None
            if duplicate_so:
                reject(rejected, spec, f"trùng số ký hiệu, cơ quan và ngày với {duplicate_so}", sha256=sha)
                continue
            attached_id = (meta["kem_theo_so"], co_quan, meta["ngay_ban_hanh"],
                           LOAI_NAME.get(meta["loai_key"], spec.get("loai", "")),
                           " ".join(meta["trich_yeu"].casefold().split()), is_consolidated(text))
            if meta["kem_theo_so"] and attached_id in seen_attached:
                reject(rejected, spec, f"trùng văn bản kèm theo với {seen_attached[attached_id]}", sha256=sha)
                continue
            if so:
                seen_so[(so, co_quan, meta["ngay_ban_hanh"])] = key
            if meta["kem_theo_so"]:
                seen_attached[attached_id] = key
            code = LOAI_CODE.get(meta["loai_key"], "vb")
            so_short = (so or meta["kem_theo_so"] or "x").split("/")[0].lstrip("0") or "0"
            slug = slugify(spec["slug"] if part == 0 else spec.get("attached_slug", spec["slug"] + "_kem_theo"))
            slug = slug[:70].rstrip("_")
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
                "hieu_luc_tu": (spec.get("hieu_luc_tu") or meta["hieu_luc_tu"] or
                                 (primary_meta["hieu_luc_tu"] if part and meta["kem_theo_so"]
                                  == primary_meta["so_ky_hieu"] else None)),
                "het_hieu_luc_tu": spec.get("het_hieu_luc_tu"),
                "tinh_trang_theo_nguon": spec.get("tinh_trang_theo_nguon", "không ghi"),
                "kem_theo_so": meta["kem_theo_so"],
                "source_page": spec.get("source_page"), "file_url": spec["file_url"], "accessed_at": today,
                "file_type": kind, "format": "doc-converted" if kind == "doc" else kind, "sha256": sha,
                "raw_path": raw_path.as_posix(), "txt_path": txt_path.as_posix(),
                "so_ngay_nguon": (nguon if (part == 0 or attached_from_primary) and nguon else "file"),
                "so_ngay_trich": (trich if (part == 0 or attached_from_primary) and trich else file_trich),
                "kem_so_tu_van_ban_nguon": attached_from_primary,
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
