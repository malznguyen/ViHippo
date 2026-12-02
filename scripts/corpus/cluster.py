"""Gom các văn bản đã nhận thành nhóm liên thông và chọn văn bản nhiễu (distractor).

Quy tắc (đã được học viên duyệt):
  - Hai văn bản liên thông nếu một văn bản viện dẫn văn bản kia (số ký hiệu) bằng BẤT KỲ quan hệ trong phạm vi:
    ban hành kèm theo, sửa đổi, bổ sung, thay thế, bãi bỏ, căn cứ, dẫn chiếu. Chỉ tính văn bản có trong kho.
  - Nhóm hợp lệ = thành phần liên thông có ≥ --min-size văn bản (mặc định 3). Văn bản trong nhóm có role "member".
  - Văn bản còn lại (đơn lẻ hoặc thành phần nhỏ) đã đạt kiểm tra có thể làm văn bản nhiễu, role "distractor", tối đa
    --max-distractor-ratio của toàn kho (mặc định 40%); ưu tiên loại văn bản hiếm, rồi văn bản mới. Phần dư bị loại.
Dùng regex riêng của script này (không dùng vihippo); đồ thị tham chiếu được lập riêng bằng refgraph_extract.py.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

RE_NUM = re.compile(r"(?:số|Số)\s+(\d{1,5}(?:/[A-ZĐ0-9][\w\-ĐÂ]*)+)")
RE_CITED_DATE = re.compile(r"^\s*,?\s*ngày\s+(\d{1,2})(?:\s+tháng\s+(\d{1,2})\s+năm\s+|/(\d{1,2})/)(\d{4})",
                           re.IGNORECASE)
DISTRACTOR_GROUP = "distractor"
PROTECTED_GROUPS = {"chinhphu-quy-hoach-vung-2026"}


def slugify(s: str) -> str:
    s = unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def norm_text(t: str) -> str:
    t = re.sub(r"(?<=\d)/\s+(?=[A-ZĐ])", "/", t)
    return re.sub(r"(/[A-ZĐ][\wĐ]*)\s*-\s*(?=[A-ZĐ])", r"\1-", t)


class DSU:
    def __init__(self) -> None:
        self.p: dict[str, str] = {}

    def find(self, x: str) -> str:
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a: str, b: str) -> None:
        self.p[self.find(a)] = self.find(b)


def components(manifest: dict[str, dict], texts: dict[str, str]) -> dict[str, list[str]]:
    """Thành phần liên thông giữa các văn bản trong kho. Trả {gốc: [doc_key]}."""
    by_so: dict[str, list[str]] = defaultdict(list)
    for k, r in manifest.items():
        if r["so_ky_hieu"]:
            by_so[r["so_ky_hieu"]].append(k)
        if r["kem_theo_so"]:
            by_so[r["kem_theo_so"]].append(k)  # quy chế/quy định kèm theo gắn với số quyết định ban hành
    dsu = DSU()
    for k in manifest:
        dsu.find(k)
    for k, r in manifest.items():
        if not r.get("kem_theo_so"):
            continue
        for other in by_so.get(r["kem_theo_so"], ()):
            target = manifest[other]
            if (target.get("so_ky_hieu") == r["kem_theo_so"] and target.get("co_quan") == r.get("co_quan")
                    and r.get("ngay_ban_hanh") and target.get("ngay_ban_hanh") == r["ngay_ban_hanh"]):
                dsu.union(k, other)
    for k, t in texts.items():
        own = manifest[k]["so_ky_hieu"]
        normalized = norm_text(t)
        for match in RE_NUM.finditer(normalized):
            so = match.group(1)
            if so == own:
                continue
            options = [other for other in by_so.get(so, ()) if other != k]
            cited = RE_CITED_DATE.match(normalized[match.end():])
            cited_date = None
            if cited:
                try:
                    cited_date = date(int(cited[4]), int(cited[2] or cited[3]), int(cited[1])).isoformat()
                except ValueError:
                    continue
            else:
                dates = set()
                for mention in RE_NUM.finditer(normalized):
                    if mention.group(1) != so:
                        continue
                    observed = RE_CITED_DATE.match(normalized[mention.end():])
                    if observed:
                        try:
                            dates.add(date(int(observed[4]), int(observed[2] or observed[3]),
                                           int(observed[1])).isoformat())
                        except ValueError:
                            continue
                if len(dates) > 1:
                    continue
                cited_date = next(iter(dates), None)
            if cited_date:
                options = [other for other in options if manifest[other]["ngay_ban_hanh"] == cited_date]
                if len({manifest[other]["co_quan"] for other in options}) > 1:
                    continue
            else:
                identities = {(manifest[other]["co_quan"], manifest[other]["ngay_ban_hanh"]) for other in options}
                if len(identities) > 1:
                    continue
            for other in options:
                if other != k:
                    src_date, dst_date = manifest[k]["ngay_ban_hanh"], manifest[other]["ngay_ban_hanh"]
                    if src_date and dst_date and src_date < dst_date:
                        continue
                    dsu.union(k, other)
    out: dict[str, list[str]] = defaultdict(list)
    for k in manifest:
        out[dsu.find(k)].append(k)
    return out


def group_name(members: list[str], manifest: dict[str, dict]) -> str:
    core = next((k for k in members if manifest[k]["kem_theo_so"]), members[0])
    r = manifest[core]
    co_quan = slugify(r["co_quan"].replace("Trường Đại học", "dh").replace("Đại học", "dh"))[:18]
    ty = " ".join(re.sub(r"\(.*?\)", "", r["trich_yeu"]).split()[:7])
    nam = (r["ngay_ban_hanh"] or "")[:4]
    return f"{co_quan}-{slugify(ty)[:34].strip('-')}-{nam}".strip("-")


def date_num(r: dict) -> int:
    return int((r["ngay_ban_hanh"] or "0").replace("-", ""))


def choose_distractors(cands: list[str], manifest: dict[str, dict], limit: int) -> list[str]:
    """Ưu tiên loại văn bản chưa có nhiều trong kho, rồi văn bản mới hơn."""
    seen: Counter[str] = Counter(r["loai"] for r in manifest.values() if r.get("role") == "member")
    chosen: list[str] = []
    pool = list(cands)
    while pool and len(chosen) < limit:
        pool.sort(key=lambda k: (seen[manifest[k]["loai"]], -date_num(manifest[k])))
        k = pool.pop(0)
        chosen.append(k)
        seen[manifest[k]["loai"]] += 1
    return chosen


def move_files(r: dict, old: str, new: str) -> None:
    for fld in ("txt_path", "appendix_path", "raw_path"):
        p = r.get(fld)
        if not p:
            continue
        src = Path(p)
        parts = list(src.parts)
        i = parts.index(old)
        parts[i] = new
        dst = Path(*parts)
        if fld in ("txt_path", "appendix_path"):
            flat = Path("data/corpus_flat") / f"{new}__{src.name}"
            group_dir = dst.parent.parent if fld == "appendix_path" else dst.parent
            longest = group_dir / "appendix" / src.name
            if max(len(str(longest.resolve())), len(str(flat.resolve()))) > 230:
                suffix = hashlib.sha256(r["doc_key"].encode()).hexdigest()[:10]
                prefix = max(len(str((group_dir / "appendix").resolve())) + 1,
                             len(str(Path("data/corpus_flat").resolve())) + len(new) + 3)
                stem_size = max(1, min(60, 230 - prefix - len(suffix) - len(src.suffix) - 1))
                dst = dst.with_name(f"{src.stem[:stem_size]}_{suffix}{src.suffix}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.exists() and src != dst:
            # Một tệp gốc có thể sinh cả quyết định lẫn quy chế; giữ bản gốc
            # cho các bản ghi khác khi hai văn bản chuyển sang nhóm khác nhau.
            if fld == "raw_path":
                shutil.copy2(src, dst)
            else:
                shutil.move(str(src), str(dst))
        r[fld] = dst.as_posix()


def drop_files(r: dict) -> None:
    for p in (r["txt_path"], r.get("appendix_path")):
        if p and Path(p).exists():
            Path(p).unlink()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", type=Path, default=Path("data"))
    ap.add_argument("--min-size", type=int, default=3)
    ap.add_argument("--max-distractor-ratio", type=float, default=0.40)
    ap.add_argument("--pool", default="pool")
    ap.add_argument("--include-formats", default="docx,pdf,html,doc-converted")
    a = ap.parse_args(argv)
    if not 0 <= a.max_distractor_ratio <= 0.4:
        ap.error("--max-distractor-ratio phải nằm trong khoảng từ 0 đến 0.4")
    mpath, rpath = a.data / "corpus_manifest.jsonl", a.data / "corpus_rejected.jsonl"
    all_manifest = {r["doc_key"]: r for r in map(json.loads, mpath.read_text(encoding="utf-8").splitlines()) if r}
    formats = {x.strip() for x in a.include_formats.split(",")}
    if not formats or not formats <= {"docx", "pdf", "html", "doc-converted"}:
        ap.error("--include-formats chỉ nhận docx,pdf,html,doc-converted")
    manifest = {k: r for k, r in all_manifest.items() if r.get("format", r.get("file_type")) in formats}
    excluded = {k: r for k, r in all_manifest.items() if k not in manifest}
    texts = {k: Path(r["txt_path"]).read_text(encoding="utf-8") for k, r in manifest.items()}
    rejected = ([json.loads(line) for line in rpath.read_text(encoding="utf-8").splitlines() if line.strip()]
                if rpath.exists() else [])
    comps = components(manifest, texts)
    used = {r["group_id"] for r in manifest.values() if r["group_id"] not in (a.pool, DISTRACTOR_GROUP)}
    assigned: set[str] = set()
    cands: list[str] = []
    for keys in comps.values():
        keys.sort(key=lambda k: (manifest[k]["ngay_ban_hanh"] or "", k))
        existing = sorted({manifest[k]["group_id"] for k in keys} - {a.pool, DISTRACTOR_GROUP})
        if len(keys) >= a.min_size:
            available = [name for name in existing if name not in assigned]
            name = available[0] if available else group_name(keys, manifest)
            if not available:
                base, i = name, 2
                while name in used:
                    name, i = f"{base}-{i}", i + 1
                used.add(name)
            assigned.add(name)
            for k in keys:
                r = manifest[k]
                r["role"] = "member"
                if r["group_id"] != name:
                    move_files(r, r["group_id"], name)
                    r["group_id"] = name
        else:
            for k in keys:
                manifest[k]["role"] = "distractor"
                if manifest[k]["group_id"] not in PROTECTED_GROUPS:
                    cands.append(k)
    members = sum(1 for r in manifest.values() if r["role"] == "member")
    kept = sum(1 for k, r in manifest.items() if r["role"] == "distractor" and k not in cands)
    limit = max(int(members * a.max_distractor_ratio / (1 - a.max_distractor_ratio)) - kept, 0)
    chosen = set(choose_distractors(cands, manifest, limit))
    dropped = 0
    for k in cands:
        r = manifest[k]
        if k in chosen:
            if r["group_id"] != DISTRACTOR_GROUP:
                move_files(r, r["group_id"], DISTRACTOR_GROUP)
                r["group_id"] = DISTRACTOR_GROUP
        else:
            drop_files(r)
            rejected.append({"url": r["file_url"], "doc_key": k, "group_id": None, "source_page": r["source_page"],
                             "reason": f"cô lập: không thuộc nhóm ≥ {a.min_size} văn bản và vượt hạn mức văn bản nhiễu",
                             "sha256": r["sha256"]})
            del manifest[k]
            dropped += 1
    mpath.write_text("".join(json.dumps(v, ensure_ascii=False) + "\n" for v in (*excluded.values(), *manifest.values())),
                     encoding="utf-8", newline="\n")
    rpath.write_text("".join(json.dumps(v, ensure_ascii=False) + "\n" for v in rejected), encoding="utf-8", newline="\n")
    if not any(r["group_id"] == a.pool for r in excluded.values()):
        for d in (a.data / "corpus", a.data / "corpus_raw"):
            shutil.rmtree(d / a.pool, ignore_errors=True)
    sizes = Counter(r["group_id"] for r in manifest.values() if r["role"] == "member")
    print(f"{len(manifest)} văn bản: {members} thành viên nhóm ({len(sizes)} nhóm), "
          f"{len(manifest) - members} nhiễu; loại {dropped} văn bản cô lập vượt hạn mức")
    return 0


if __name__ == "__main__":
    sys.exit(main())

