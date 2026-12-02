"""Gom các văn bản đã nhận (group_id "pool") thành nhóm xoay quanh một văn bản lõi, rồi chuyển tệp vào nhóm.

Lõi = quy chế/quy định ban hành kèm theo một quyết định. Một "họ" gồm quyết định ban hành + văn bản kèm theo.
Quyết định sửa đổi/bổ sung/bãi bỏ/thay thế một họ gia nhập họ đó; họ bị thay thế được gộp với họ thay thế.
Văn bản khác (thông báo, kế hoạch, hướng dẫn, công văn, quyết định) vào họ mà nó viện dẫn nhiều nhất.
Nhóm dưới --min-size văn bản bị loại khỏi kho (ghi vào corpus_rejected.jsonl).

Dùng regex riêng của script này (không dùng vihippo) vì đây chỉ là bước gom nhóm; đồ thị tham chiếu lập riêng.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

RE_NUM = re.compile(r"(?:số|Số)\s+(\d{1,5}(?:/\d{4})?/[A-ZĐ][\w\-ĐÂ]*)")
RE_AMEND = re.compile(r"(?:sửa đổi|bổ sung|bãi bỏ|thay thế|điều chỉnh)[^.;:]{0,200}?(?:Quyết định|Quy chế|Quy định)[^.;:]{0,120}?"
                      r"số\s+(\d{1,5}(?:/\d{4})?/[A-ZĐ][\w\-ĐÂ]*)", re.IGNORECASE)
RE_REPLACE = re.compile(r"(?:thay thế|bãi bỏ)(?: cho)?\s+(?:Quyết định|Quy chế|Quy định)[^.;:]{0,80}?"
                        r"số\s+(\d{1,5}(?:/\d{4})?/[A-ZĐ][\w\-ĐÂ]*)", re.IGNORECASE)


def slugify(s: str) -> str:
    s = unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def norm_text(t: str) -> str:
    return re.sub(r"(/[A-ZĐ]+)-\s+(?=[A-ZĐ])", r"\1-", t)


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


def cluster(manifest: dict[str, dict], texts: dict[str, str]) -> dict[str, str]:
    """Trả {doc_key: family_root}. Chỉ doc_key có họ mới có mặt."""
    by_so = {r["so_ky_hieu"]: k for k, r in manifest.items() if r["so_ky_hieu"]}
    attached_of = {r["kem_theo_so"]: k for k, r in manifest.items() if r["kem_theo_so"]}
    dsu = DSU()
    family_of_so: dict[str, str] = {}
    for so in set(by_so) | set(attached_of):
        fam = f"F:{so}"
        family_of_so[so] = fam
        for k in (by_so.get(so), attached_of.get(so)):
            if k:
                dsu.union(k, fam)
    # sửa đổi / thay thế: quyết định nhập họ của văn bản bị tác động
    for k, t in texts.items():
        head = norm_text(t)
        for m in RE_AMEND.finditer(head):
            so = m.group(1)
            if so in family_of_so and by_so.get(so) != k:
                dsu.union(k, family_of_so[so])
        for m in RE_REPLACE.finditer(head):
            so = m.group(1)
            if so in family_of_so:
                dsu.union(k, family_of_so[so])
    size = Counter(dsu.find(k) for k in manifest)
    cores = {dsu.find(k) for k, r in manifest.items() if r["kem_theo_so"] or size[dsu.find(k)] >= 2}
    root_of: dict[str, str] = {}
    for k in manifest:
        r = dsu.find(k)
        if r in cores:
            root_of[k] = r
    # văn bản còn lại: họ được viện dẫn nhiều nhất
    for k, t in texts.items():
        if k in root_of:
            continue
        cnt: Counter[str] = Counter()
        for so in RE_NUM.findall(norm_text(t)):
            fam = family_of_so.get(so)
            if fam and dsu.find(fam) in cores and fam != f"F:{manifest[k]['so_ky_hieu']}":
                cnt[dsu.find(fam)] += 1
        if cnt:
            root_of[k] = cnt.most_common(1)[0][0]
    return root_of


def group_name(members: list[str], manifest: dict[str, dict]) -> str:
    core = next((k for k in members if manifest[k]["kem_theo_so"]), members[0])
    r = manifest[core]
    co_quan = slugify(r["co_quan"].replace("Trường Đại học", "dh").replace("Đại học", "dh"))[:18]
    ty = " ".join(re.sub(r"\(.*?\)", "", r["trich_yeu"]).split()[:7])
    nam = (r["ngay_ban_hanh"] or "")[:4]
    return f"{co_quan}-{slugify(ty)[:34].strip('-')}-{nam}".strip("-")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", type=Path, default=Path("data"))
    ap.add_argument("--min-size", type=int, default=3)
    ap.add_argument("--pool", default="pool")
    a = ap.parse_args(argv)
    mpath, rpath = a.data / "corpus_manifest.jsonl", a.data / "corpus_rejected.jsonl"
    manifest = {r["doc_key"]: r for r in map(json.loads, mpath.read_text(encoding="utf-8").splitlines()) if r}
    texts = {k: Path(r["txt_path"]).read_text(encoding="utf-8") for k, r in manifest.items()}
    root_of = cluster(manifest, texts)
    members: dict[str, list[str]] = defaultdict(list)
    for k, root in root_of.items():
        members[root].append(k)
    rejected = [json.loads(l) for l in rpath.read_text(encoding="utf-8").splitlines() if l.strip()] \
        if rpath.exists() else []
    moved, dropped = 0, 0
    used_names: set[str] = {r["group_id"] for r in manifest.values() if r["group_id"] != a.pool}
    new_group: dict[str, str] = {}
    for root, keys in members.items():
        keys.sort(key=lambda k: (manifest[k]["ngay_ban_hanh"] or "", k))
        existing = {manifest[k]["group_id"] for k in keys if manifest[k]["group_id"] != a.pool}
        if existing:
            name = min(existing)
        else:
            name = base = group_name(keys, manifest)
            i = 2
            while name in used_names:
                name = f"{base}-{i}"
                i += 1
            used_names.add(name)
        if len(keys) >= a.min_size or existing:
            for k in keys:
                new_group[k] = name
    for k, r in list(manifest.items()):
        if r["group_id"] != a.pool:
            continue
        g = new_group.get(k)
        if g is None:
            for p in (r["txt_path"], r.get("appendix_path"), r["raw_path"]):
                if p and Path(p).exists():
                    Path(p).unlink()
            rejected.append({"url": r["file_url"], "doc_key": k, "group_id": None, "source_page": r["source_page"],
                             "reason": f"không thuộc nhóm có quan hệ ≥ {a.min_size} văn bản (cô lập)",
                             "sha256": r["sha256"]})
            del manifest[k]
            dropped += 1
            continue
        for fld in ("txt_path", "appendix_path", "raw_path"):
            p = r.get(fld)
            if not p:
                continue
            src = Path(p)
            parts = list(src.parts)
            i = parts.index(a.pool)
            parts[i] = g
            dst = Path(*parts)
            dst.parent.mkdir(parents=True, exist_ok=True)
            if src.exists():
                shutil.move(str(src), str(dst))
            r[fld] = dst.as_posix()
        r["group_id"] = g
        moved += 1
    mpath.write_text("".join(json.dumps(v, ensure_ascii=False) + "\n" for v in manifest.values()),
                     encoding="utf-8", newline="\n")
    rpath.write_text("".join(json.dumps(v, ensure_ascii=False) + "\n" for v in rejected),
                     encoding="utf-8", newline="\n")
    for d in (a.data / "corpus", a.data / "corpus_raw"):
        pool = d / a.pool
        if pool.exists():
            shutil.rmtree(pool, ignore_errors=True)
    sizes = Counter(r["group_id"] for r in manifest.values())
    print(f"chuyển {moved} văn bản vào nhóm, loại {dropped} văn bản cô lập; {len(sizes)} nhóm")
    return 0


if __name__ == "__main__":
    sys.exit(main())
