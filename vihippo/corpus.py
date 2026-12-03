"""Đọc kho văn bản hành chính, tách theo Điều/Khoản và rút quan hệ giữa văn bản bằng regex.

Không dùng LLM ở bước này: mọi thứ (số ký hiệu, ngày, hiệu lực, căn cứ, sửa đổi,
dẫn chiếu) đều lấy từ thể thức văn bản theo Nghị định 30/2020/NĐ-CP.
"""
from __future__ import annotations

import hashlib
import re
import unicodedata
from collections import Counter
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path

from .normalize import DOC_TYPES

# Trọng số cạnh giữa văn bản (sửa đổi > dẫn chiếu > căn cứ), đưa vào đồ thị PPR.
RELATION_WEIGHTS = {
    "sua_doi": 3.0,
    "thay_the": 3.0,
    "bai_bo": 3.0,
    "bo_sung": 3.0,
    "ban_hanh": 2.0,
    "dan_chieu": 2.0,
    "can_cu": 1.0,
}
RELATION_LABELS = {
    "sua_doi": "sửa đổi",
    "thay_the": "thay thế",
    "bai_bo": "bãi bỏ",
    "bo_sung": "bổ sung",
    "ban_hanh": "ban hành kèm theo",
    "dan_chieu": "dẫn chiếu",
    "can_cu": "căn cứ",
}

RE_SO = re.compile(r"^Số:[ \t]*(\d+(?:[ \t]*/[ \t]*[^\s/]+)+)", re.MULTILINE)
RE_NGAY = re.compile(r"(?:ngày\s*)?(\d{1,2})(?:\s+tháng\s+|[./-])(\d{1,2})(?:\s+năm\s+|[./-])(\d{4})",
                     re.IGNORECASE)
RE_KEM_THEO = re.compile(r"(?:ban\s+hành\s+)?(?:kèm\s+)?theo\s+Quyết\s+định\s+số\s*:?\s*"
                         r"(\d+(?:\s*/\s*[\wĐ-]+)+)", re.IGNORECASE)
RE_CAN_CU = re.compile(r"^Căn cứ (.+?)[;.]?$", re.MULTILINE)
RE_SO_VB = re.compile(r"(Thông tư|Nghị định|Nghị quyết|Quyết định|Hướng dẫn|Thông báo|Kế hoạch|Công văn) số\s+(\d+(?:/\d{4})?/[^\s,;.)]+)")
RE_HIEU_LUC = re.compile(r"có hiệu lực (?:thi hành )?(?:kể )?từ ngày\s+(\d{1,2})"
                         r"(?:\s*/\s*|\s+tháng\s+)(\d{1,2})(?:\s*/\s*|\s+năm\s+)(\d{4})", re.IGNORECASE)
RE_DIEU = re.compile(r"^Điều (\d+)\.\s*(.*)$")
RE_MUC = re.compile(r"^(\d+)\.\s+(.*)$")
RE_FALLBACK_HEADING = re.compile(r"^(?:[IVXLCDM]+\.\s+|\d+\.\d+\.?\s+|[-•+➢]\s+)")
RE_APPENDIX = re.compile(r"^(?:PHỤ LỤC(?:\s|$)|Phụ lục(?:\s+(?:[IVXLCDM]+|\d+))?\s*$|"
                         r"\(Kèm theo\b)", re.IGNORECASE)
RE_SUA_DOI = re.compile(r"[Ss]ửa đổi(?:, bổ sung)? khoản (\d+) Điều (\d+)")
RE_HIEN_HANH = re.compile(r"(Quy chế|Quy định|Hướng dẫn) ([^,.;:“”\"]+?) hiện hành")
RE_SUA_DOI_TARGET = re.compile(r"của (?:Quy chế|Quy định) .+? ban hành kèm theo Quyết định số (\S+)")


def norm(text: str) -> str:
    return unicodedata.normalize("NFC", text).casefold().strip()


@dataclass
class Passage:
    pid: str
    doc_id: str
    dieu: int | None
    dieu_title: str | None
    khoan: int | None
    unit: str  # "Khoản" | "Điều" | "Mục"
    text: str
    citation: str = ""
    content: str = ""  # văn bản đưa vào HippoRAG (có tiêu đề ngữ cảnh)
    superseded_by: str | None = None  # pid của đoạn sửa đổi
    superseded_note: str | None = None
    status: str = "valid"
    status_note: str = ""
    char_start: int = 0
    char_end: int = 0


@dataclass
class Document:
    doc_id: str
    file: str | None
    loai: str
    so: str | None
    trich_yeu: str
    ngay_ban_hanh: str | None
    hieu_luc: str | None
    kem_theo: str | None = None
    so_inherited: bool = False
    external: bool = False
    is_core: bool = False
    raw: str = ""
    passages: list[str] = field(default_factory=list)
    status: str = "valid"
    status_note: str = ""
    het_hieu_luc: str | None = None

    @property
    def short(self) -> str:
        abbr = DOC_TYPES.get(self.loai, self.loai)
        if self.so and not self.so_inherited:
            return f"{abbr} {self.so}"
        if self.kem_theo:
            return f"{abbr} {self.trich_yeu.lower()} (kèm QĐ {self.kem_theo})"
        return f"{abbr} {self.trich_yeu}"


@dataclass
class Relation:
    kind: str
    src_doc: str
    dst_doc: str
    src_pid: str | None = None
    dst_pid: str | None = None
    evidence: str = ""
    dst_loc: str | None = None

    @property
    def weight(self) -> float:
        return RELATION_WEIGHTS[self.kind]


@dataclass
class Corpus:
    docs: dict[str, Document]
    passages: dict[str, Passage]
    relations: list[Relation]
    reference_date: str

    def passage_list(self) -> list[Passage]:
        return list(self.passages.values())

    def by_content(self) -> dict[str, Passage]:
        return {p.content: p for p in self.passages.values()}

    def to_json(self) -> dict:
        return {
            "reference_date": self.reference_date,
            "docs": {k: {**asdict(v), "short": v.short} for k, v in self.docs.items()},
            "passages": {k: asdict(v) for k, v in self.passages.items()},
            "relations": [{**asdict(r), "weight": r.weight} for r in self.relations],
        }


def _iso(d: str, m: str, y: str) -> str:
    return date(int(y), int(m), int(d)).isoformat()


def _parse_header(raw: str, lines: list[str], body_start: int):
    header = "\n".join(lines[:body_start])
    so = (re.sub(r"\s*/\s*", "/", m.group(1)) if (m := RE_SO.search(header)) else None)
    ngay = (_iso(*m.groups()) if (m := RE_NGAY.search(header)) else None)
    loai, trich_yeu = "", ""
    for i, line in enumerate(lines[:body_start]):
        if line.strip() in DOC_TYPES:
            loai = line.strip()
            trich_yeu = lines[i + 1].strip() if i + 1 < len(lines) else ""
            opener = re.search(r"\s+(?:Trường\s+)?Đại\s+học\s+[^,.;]{1,100}?\s+thông\s+báo\b",
                               trich_yeu, re.IGNORECASE)
            if opener:
                trich_yeu = trich_yeu[:opener.start()].strip()
            break
    kem_theo = None
    if loai in ("QUY CHẾ", "QUY ĐỊNH") and (m := RE_KEM_THEO.search(header)):
        kem_theo = re.sub(r"\s*/\s*", "/", m.group(1))
        if date_match := RE_NGAY.search(header[m.end():]):
            ngay = ngay or _iso(*date_match.groups())
    can_cu = RE_CAN_CU.findall(header)
    return so, ngay, loai, trich_yeu, kem_theo, can_cu


def _body_start(lines: list[str]) -> int:
    for i, line in enumerate(lines):
        if RE_DIEU.match(line.strip()):
            return i
    # văn bản không chia Điều (thông báo, hướng dẫn, kế hoạch): bắt đầu ở mục "1."
    for i, line in enumerate(lines):
        if RE_MUC.match(line.strip()) and i > 3:
            return i
    for i, line in enumerate(lines):
        if i > 3 and RE_FALLBACK_HEADING.match(line.strip()):
            return i
    for i, line in enumerate(lines):
        if line.strip() in DOC_TYPES:
            return min(i + 2, len(lines))
    return len(lines)


def parse_document(path: Path) -> tuple[Document, list[Passage], list[str]]:
    raw = unicodedata.normalize("NFC", path.read_text(encoding="utf-8"))
    lines = raw.splitlines()
    start = _body_start(lines)
    end = next((i for i in range(start, len(lines)) if RE_APPENDIX.match(lines[i].strip())), len(lines))
    lines = lines[:end]
    raw = "".join(raw.splitlines(keepends=True)[:end])
    so, ngay, loai, trich_yeu, kem_theo, can_cu = _parse_header(raw, lines, start)
    doc_id = so or f"{DOC_TYPES.get(loai, loai)}|{trich_yeu}"
    so_inherited = not so and bool(kem_theo)
    so = so or kem_theo
    hl = (_iso(*m.groups()) if (m := RE_HIEU_LUC.search(raw)) else None)
    expiry_match = re.search(
        r"hết\s+hiệu\s+lực(?:\s+thi\s+hành)?\s+(?:kể\s+)?từ\s+ngày\s+"
        r"(\d{1,2})(?:\s*/\s*|\s+tháng\s+)(\d{1,2})(?:\s*/\s*|\s+năm\s+)(\d{4})",
        raw, re.IGNORECASE,
    )
    doc = Document(doc_id=doc_id, file=path.name, loai=loai, so=so, trich_yeu=trich_yeu,
                   ngay_ban_hanh=ngay, hieu_luc=hl, kem_theo=kem_theo, so_inherited=so_inherited, raw=raw,
                   het_hieu_luc=_iso(*expiry_match.groups()) if expiry_match else None)

    passages: list[Passage] = []
    body = [l.strip() for l in lines[start:] if l.strip()]
    has_dieu = any(RE_DIEU.match(l) for l in body)
    if has_dieu:
        cur_dieu, cur_title, khoans = None, None, []

        def flush():
            if cur_dieu is None:
                return
            if khoans:
                for k, t in khoans:
                    passages.append(Passage(pid=f"{doc_id}#Đ{cur_dieu}.K{k}", doc_id=doc_id, dieu=cur_dieu,
                                            dieu_title=cur_title, khoan=k, unit="Khoản", text=t))
            else:
                passages.append(Passage(pid=f"{doc_id}#Đ{cur_dieu}", doc_id=doc_id, dieu=cur_dieu,
                                        dieu_title=None, khoan=None, unit="Điều", text=cur_title))

        quote_depth = 0
        for line in body:
            quoted = quote_depth > 0
            quote_depth = max(0, quote_depth + line.count("“") - line.count("”"))
            if not quoted and (m := RE_DIEU.match(line)):
                flush()
                cur_dieu, cur_title, khoans = int(m.group(1)), m.group(2).strip(), []
            elif not quoted and (m := RE_MUC.match(line)) and cur_dieu is not None:
                n = int(m.group(1))
                if khoans and n <= khoans[-1][0]:
                    khoans[-1] = (khoans[-1][0], khoans[-1][1] + " " + line)
                else:
                    khoans.append((n, m.group(2).strip()))
            elif khoans:
                khoans[-1] = (khoans[-1][0], khoans[-1][1] + " " + line)
            elif cur_dieu is not None:
                cur_title = (cur_title + " " + line).strip()
        flush()
    else:
        numbered = any(RE_MUC.match(line) for line in body)
        fallback = any(RE_FALLBACK_HEADING.match(line) for line in body)
        fallback_marker = (r"^[IVXLCDM]+\.\s+" if any(re.match(r"^[IVXLCDM]+\.\s+", line) for line in body)
                           else r"^\d+\.\d+\.?\s+" if any(re.match(r"^\d+\.\d+\.?\s+", line) for line in body)
                           else r"^[-•+➢]\s+")
        if not numbered and not fallback:
            merged: list[str] = []
            for line in body:
                if merged and len(merged[-1]) < 160:
                    merged[-1] += " " + line
                else:
                    merged.append(line)
            body = []
            for paragraph in merged:
                pieces = re.split(r"(?<=[.!?])\s+", paragraph)
                chunk = ""
                for sentence in pieces:
                    if chunk and len(chunk) + len(sentence) + 1 > 1200:
                        body.append(chunk)
                        chunk = ""
                    chunk = (chunk + " " + sentence).strip()
                if chunk:
                    body.append(chunk)
        for line in body:
            match = RE_MUC.match(line) if numbered else None
            if match or (not numbered and (not passages or not fallback or re.match(fallback_marker, line))):
                n = int(match.group(1)) if match else len(passages) + 1
                text = match.group(2).strip() if match else line
                passages.append(Passage(pid=f"{doc_id}#M{n}", doc_id=doc_id, dieu=None, dieu_title=None,
                                        khoan=n, unit="Mục", text=text))
            elif passages:
                passages[-1].text += " " + line
    seen: Counter[str] = Counter()
    for p in passages:
        seen[p.pid] += 1
        if seen[p.pid] > 1:
            p.pid += f"~{seen[p.pid]}"
    _assign_spans(raw, lines, start, passages, has_dieu)
    return doc, passages, can_cu


def _assign_spans(raw: str, lines: list[str], start: int, passages: list[Passage], has_dieu: bool) -> None:
    """Lưu vị trí nguyên văn, gồm cả dấu và khoảng trắng của từng đoạn."""
    offsets = []
    offset = 0
    for line in raw.splitlines(keepends=True):
        offsets.append(offset)
        offset += len(line)
    by_location = {}
    for p in passages:
        by_location.setdefault((p.dieu, p.khoan), []).append(p)
    location_counts: Counter = Counter()
    last_khoan = None
    current = None
    dieu = None
    quote_depth = 0
    for index in range(start, len(lines)):
        line = lines[index].strip()
        quoted = quote_depth > 0
        quote_depth = max(0, quote_depth + line.count("“") - line.count("”"))
        if not quoted and has_dieu and (match := RE_DIEU.match(line)):
            if current is not None:
                current.char_end = offsets[index]
                current = None
            dieu = int(match.group(1))
            last_khoan = None
            options = by_location.get((dieu, None), [])
            occurrence = location_counts[(dieu, None)]
            current = options[occurrence] if occurrence < len(options) else None
            location_counts[(dieu, None)] += 1
            if current:
                current.char_start = offsets[index]
        elif not quoted and (match := RE_MUC.match(line)):
            location = (dieu, int(match.group(1))) if has_dieu else (None, int(match.group(1)))
            if has_dieu and last_khoan is not None and location[1] <= last_khoan:
                continue
            if has_dieu:
                last_khoan = location[1]
            options = by_location.get(location, [])
            occurrence = location_counts[location]
            target = options[occurrence] if occurrence < len(options) else None
            location_counts[location] += 1
            if target:
                if current is not None:
                    current.char_end = offsets[index]
                current = target
                current.char_start = offsets[index]
    if current is not None:
        current.char_end = offsets[len(lines)] if len(lines) < len(offsets) else len(raw)
    if not has_dieu and passages and not any(p.char_end for p in passages):
        cursor = offsets[start] if start < len(offsets) else len(raw)
        for p in passages:
            first = p.text.split("\n", 1)[0][:40]
            pos = raw.find(first, cursor)
            if pos < 0:
                pos = cursor
            p.char_start = pos
            cursor = pos + 1
        for i, p in enumerate(passages):
            p.char_end = passages[i + 1].char_start if i + 1 < len(passages) else len(raw)


def _citation(doc: Document, p: Passage) -> str:
    if p.unit == "Khoản":
        return f"{doc.short}, Điều {p.dieu}, Khoản {p.khoan}"
    if p.unit == "Điều":
        return f"{doc.short}, Điều {p.dieu}"
    return f"{doc.short}, Mục {p.khoan}"


def _content(doc: Document, p: Passage) -> str:
    head = f"[{doc.short}" + (f" – {doc.trich_yeu}" if doc.so and not doc.so_inherited else "") + "]"
    if p.unit == "Khoản":
        loc = f"Điều {p.dieu}. {p.dieu_title} – Khoản {p.khoan}"
    elif p.unit == "Điều":
        loc = f"Điều {p.dieu}"
    else:
        loc = f"Mục {p.khoan}"
    return f"{head} {loc}: {p.text}"


def load_corpus(corpus_dir: Path, core_files: set | None = None, reference_date: str | None = None) -> Corpus:
    reference_date = reference_date or date.today().isoformat()
    docs: dict[str, Document] = {}
    passages: dict[str, Passage] = {}
    can_cu_map: dict[str, list[str]] = {}
    parsed = [(path, *parse_document(path)) for path in sorted(Path(corpus_dir).glob("*.txt"))]
    counts = Counter(doc.doc_id for _, doc, _, _ in parsed)
    dated_counts = Counter((doc.doc_id, (doc.ngay_ban_hanh or "unknown")[:4]) for _, doc, _, _ in parsed)
    for path, doc, ps, can_cu in parsed:
        if counts[doc.doc_id] > 1:
            old_id = doc.doc_id
            year = (doc.ngay_ban_hanh or "unknown")[:4]
            suffix = year
            if dated_counts[(old_id, year)] > 1:
                suffix += "-" + hashlib.sha256(path.name.encode("utf-8")).hexdigest()[:8]
            doc.doc_id = f"{old_id}@{suffix}"
            for p in ps:
                p.doc_id = doc.doc_id
                p.pid = doc.doc_id + p.pid[len(old_id):]
        doc.is_core = core_files is None or path.name in core_files
        docs[doc.doc_id] = doc
        can_cu_map[doc.doc_id] = can_cu
        for p in ps:
            if p.pid in passages:
                raise ValueError(f"Duplicate passage id across documents: {p.pid} ({path})")
            p.citation = _citation(doc, p)
            p.content = _content(doc, p)
            passages[p.pid] = p
            doc.passages.append(p.pid)

    # Chỉ suy ra quyết định kèm theo khi văn bản cùng nhóm và trích yếu xác định duy nhất.
    for doc in docs.values():
        if doc.so or doc.kem_theo or doc.loai not in ("QUY CHẾ", "QUY ĐỊNH") or not doc.file:
            continue
        if not re.search(r"(?:ban\s+hành\s+)?(?:kèm\s+)?theo\s+quyết\s+định", doc.raw[:1000], re.IGNORECASE):
            continue
        group = doc.file.split("__", 1)[0] if "__" in doc.file else None
        if not group:
            continue
        title = " ".join(doc.trich_yeu.casefold().split())
        candidates = [d for d in docs.values() if d.file and d.file.startswith(group + "__")
                      and d.loai == "QUYẾT ĐỊNH" and d.so and title and
                      title in " ".join(d.raw[:1500].casefold().split())]
        if len(candidates) == 1:
            issuing = candidates[0]
            doc.kem_theo = doc.so = issuing.so
            doc.so_inherited = True
            doc.ngay_ban_hanh = doc.ngay_ban_hanh or issuing.ngay_ban_hanh
            for pid in doc.passages:
                passages[pid].citation = _citation(doc, passages[pid])
                passages[pid].content = _content(doc, passages[pid])

    by_so_list: dict[str, list[str]] = {}
    by_kem_list: dict[str, list[str]] = {}
    for d in docs.values():
        if d.so and not d.so_inherited:
            by_so_list.setdefault(d.so, []).append(d.doc_id)
        if d.kem_theo:
            by_kem_list.setdefault(d.kem_theo, []).append(d.doc_id)
    by_so = {so: ids[0] for so, ids in by_so_list.items() if len(ids) == 1}
    relations: list[Relation] = []

    def resolve_so(so: str, context: str = "") -> str | None:
        ids = by_so_list.get(so, [])
        if ids and (m := RE_NGAY.match(context.lstrip(" ,"))):
            cited = _iso(*m.groups())
            ids = [key for key in ids if docs[key].ngay_ban_hanh == cited]
        return ids[0] if len(ids) == 1 else None

    def resolve_or_external(so: str, context: str, source: Document) -> str | None:
        target = resolve_so(so, context)
        if target or so in by_so_list:
            return target
        match = RE_NGAY.match(context.lstrip(" ,"))
        docs[so] = Document(doc_id=so, file=None, loai="VĂN BẢN", so=so, trich_yeu="",
                            ngay_ban_hanh=_iso(*match.groups()) if match else None,
                            hieu_luc=None, external=True, is_core=source.is_core)
        by_so[so] = so
        by_so_list[so] = [so]
        return so

    def resolve_attached(so: str, source: Document) -> str | None:
        candidates = by_kem_list.get(so, [])
        if candidates:
            return candidates[0] if len(candidates) == 1 else None
        key = so + "#kem"
        if key not in docs:
            docs[key] = Document(doc_id=key, file=None, loai="QUY CHẾ", so=so, trich_yeu="",
                                 ngay_ban_hanh=None, hieu_luc=None, external=True, is_core=source.is_core)
        return key

    # Quy chế hiệu lực theo quyết định ban hành nó
    for d in docs.values():
        if d.kem_theo and not d.hieu_luc and d.kem_theo in by_so:
            d.hieu_luc = docs[by_so[d.kem_theo]].hieu_luc
        if not d.hieu_luc:
            d.hieu_luc = d.ngay_ban_hanh

    # 1) căn cứ (phần đầu văn bản) — tạo nút văn bản ngoài kho nếu chưa có
    for doc_id, lines in can_cu_map.items():
        for line in lines:
            for m in RE_SO_VB.finditer(line):
                kind_name, so = m.group(1), m.group(2)
                target = resolve_so(so, line[m.end():])
                if target is None:
                    if so in by_so_list:
                        continue
                    loai = kind_name.upper()
                    rest = line[m.end():]
                    rest = re.sub(r"^\s*ngày \d{1,2} tháng \d{1,2} năm \d{4}\s*", "", rest).strip()
                    ext = Document(doc_id=so, file=None, loai=loai, so=so, trich_yeu=rest,
                                   ngay_ban_hanh=(_iso(*mm.groups()) if (mm := RE_NGAY.search(line)) else None),
                                   hieu_luc=None, external=True, is_core=doc_id in {k for k, v in docs.items() if v.is_core})
                    docs[so] = ext
                    by_so[so] = so
                    by_so_list[so] = [so]
                    target = so
                if target != doc_id:
                    relations.append(Relation("can_cu", doc_id, target, evidence=f"Căn cứ {line}"))

    # 2) ban hành kèm theo
    for d in list(docs.values()):
        if d.kem_theo and (target := resolve_or_external(d.kem_theo, "", d)):
            relations.append(Relation("ban_hanh", d.doc_id, target,
                                      evidence=f"Ban hành kèm theo Quyết định số {d.kem_theo}"))

    def find_passage(doc_id: str, dieu: int, khoan: int | None) -> str | None:
        for pid in docs[doc_id].passages:
            p = passages[pid]
            if p.dieu == dieu and (khoan is None or p.khoan == khoan):
                return pid
        return None

    # 3) sửa đổi & 4) dẫn chiếu (trong thân văn bản)
    for d in list(docs.values()):
        if d.external:
            continue
        amend_target = None
        if m := RE_SUA_DOI_TARGET.search(d.trich_yeu):
            number = m.group(1)
            amend_target = resolve_attached(number, d)
        for pid in d.passages:
            p = passages[pid]
            if amend_target and (amendment := re.match(
                r"(sửa\s+đổi|bãi\s+bỏ)\s+(?:điểm\s+\w+\s*,?\s*)?"
                r"khoản\s+(\d+)(?:\s*(?:,|và)\s*(?:khoản\s+)?(\d+))?\s*,?\s*điều\s+(\d+)",
                p.text, re.IGNORECASE,
            )):
                kind = "bai_bo" if amendment[1].casefold().startswith("bãi") else "sua_doi"
                for clause in (amendment[2], amendment[3]):
                    if clause and (dst := find_passage(amend_target, int(amendment[4]), int(clause))):
                        relations.append(Relation(kind, d.doc_id, amend_target, src_pid=pid, dst_pid=dst,
                                                  evidence=amendment.group(0)))
                    elif clause and docs[amend_target].external:
                        relations.append(Relation(kind, d.doc_id, amend_target, src_pid=pid,
                                                  evidence=amendment.group(0),
                                                  dst_loc=f"Điều {amendment[4]} khoản {clause}"))
            for m in RE_SUA_DOI.finditer(p.text):
                if amend_target is None:
                    continue
                k, dieu = int(m.group(1)), int(m.group(2))
                dst = find_passage(amend_target, dieu, k)
                relations.append(Relation("sua_doi", d.doc_id, amend_target, src_pid=pid, dst_pid=dst,
                                          evidence=m.group(0)))
            for m in RE_SO_VB.finditer(p.text):
                target = resolve_or_external(m.group(2), p.text[m.end():], d)
                if target and target != d.doc_id:
                    relations.append(Relation("dan_chieu", d.doc_id, target, src_pid=pid, evidence=m.group(0)))
            for m in RE_HIEN_HANH.finditer(p.text):
                name = norm(f"{m.group(1)} {m.group(2)}")
                for t in docs.values():
                    if not t.external and norm(f"{t.loai} {t.trich_yeu}") == name and t.doc_id != d.doc_id:
                        relations.append(Relation("dan_chieu", d.doc_id, t.doc_id, src_pid=pid, evidence=m.group(0)))

    # Chỉ nhận cấu trúc có đối tượng pháp lý rõ ràng, tránh bắt "bổ sung hồ sơ".
    doc_ref = (r"(?:quyết\s+định|thông\s+báo|hướng\s+dẫn|kế\s+hoạch|công\s+văn)"
               r"\s+(?:số\s+)?(?P<so>\d+(?:/\d{4})?/[^\s,;.)]+)")
    target_ref = (r"(?:(?P<attached>quy\s+(?:chế|định)\b[^.;\n]*?"
                  r"ban\s+hành\s+kèm\s+theo\s+))?" + doc_ref)
    rules = [
        ("thay_the", re.compile(r"\bthay\s+thế\s+(?:cho\s+)?(?P<attached>quy\s+(?:chế|định)\b[^.;\n]*?"
                                 r"ban\s+hành\s+kèm\s+theo\s+)" + doc_ref, re.IGNORECASE)),
        ("thay_the", re.compile(r"\bthay\s+thế\s+(?:cho\s+)?(?:(?:khoản\s+(?P<khoan>\d+)\s+)?"
                                r"điều\s+(?P<dieu>\d+)\s+của\s+)?" + target_ref, re.IGNORECASE)),
        ("bai_bo", re.compile(r"\bbãi\s+bỏ\s+(?:(?:khoản\s+(?P<khoan>\d+)\s+)?"
                              r"điều\s+(?P<dieu>\d+)\s+của\s+)?" + target_ref, re.IGNORECASE)),
        ("bo_sung", re.compile(r"\bbổ\s+sung\s+(?:khoản\s+(?P<khoan>\d+)\s+vào\s+"
                               r"điều\s+(?P<dieu>\d+)\s+của\s+|điều\s+(?P<dieu_only>\d+)"
                               r"\s+vào\s+(?:của\s+)?)" + target_ref, re.IGNORECASE)),
    ]
    for doc in list(docs.values()):
        if doc.external:
            continue
        for pid in doc.passages:
            passage_text = passages[pid].text
            for replacement_list in re.finditer(r"\bthay\s+thế\s*:\s*(.*)", passage_text, re.IGNORECASE):
                text = re.split(r"\.\s+(?=[A-ZÀ-Ỹ])", replacement_list.group(1), maxsplit=1)[0]
                for cited in RE_SO_VB.finditer(text):
                    target = resolve_or_external(cited.group(2), text[cited.end():], doc)
                    if target and target != doc.doc_id:
                        relations.append(Relation("thay_the", doc.doc_id, target, pid, None, cited.group(0)))
            for clause in re.finditer(r"\b(thay\s+thế|bãi\s+bỏ)\b[^;\n]*", passage_text, re.IGNORECASE):
                kind = "thay_the" if clause.group(1).casefold().startswith("thay") else "bai_bo"
                citations = list(RE_SO_VB.finditer(clause.group(0)))
                for cited in citations[1:]:
                    prefix = clause.group(0)[citations[0].end():cited.start()]
                    if not re.search(r"\bvà\s*$", prefix, re.IGNORECASE):
                        continue
                    so = cited.group(2)
                    target = resolve_or_external(so, clause.group(0)[cited.end():], doc)
                    if target and target != doc.doc_id:
                        relations.append(Relation(kind, doc.doc_id, target, pid, None, cited.group(0)))
            for kind, pattern in rules:
                for match in pattern.finditer(passage_text):
                    if kind == "bo_sung" and re.search(r"sửa\s+đổi\s*,\s*$",
                                                       passage_text[:match.start()], re.IGNORECASE):
                        continue
                    groups = match.groupdict()
                    so = groups["so"]
                    target = (resolve_attached(so, doc) if groups.get("attached") else
                              resolve_or_external(so, passage_text[match.end():], doc))
                    if not target or target == doc.doc_id:
                        continue
                    dieu = groups.get("dieu") or groups.get("dieu_only")
                    khoan = groups.get("khoan")
                    targets = [p for p in docs[target].passages if passages[p].dieu == int(dieu) and
                               (not khoan or passages[p].khoan == int(khoan))] if dieu else []
                    # Một điều/khoản không tìm thấy không được làm hết hiệu lực toàn văn bản.
                    if dieu and not targets and kind != "bo_sung" and not docs[target].external:
                        continue
                    for dest in targets or [None]:
                        loc = f"Điều {dieu}" + (f" khoản {khoan}" if khoan else "") if dieu else None
                        relations.append(Relation(kind, doc.doc_id, target, pid, dest, match.group(0), loc))
                    if (groups.get("attached") and kind == "thay_the" and resolve_so(so)
                            and target != resolve_so(so)):
                        relations.append(Relation(kind, doc.doc_id, resolve_so(so), pid, None, match.group(0)))

    for doc in docs.values():
        if doc.hieu_luc and doc.hieu_luc > reference_date:
            doc.status, doc.status_note = "not_yet", f"có hiệu lực từ {doc.hieu_luc}"
        elif doc.het_hieu_luc and doc.het_hieu_luc <= reference_date:
            doc.status, doc.status_note = "expired", f"hết hiệu lực từ {doc.het_hieu_luc}"
    for relation in relations:
        source = docs[relation.src_doc]
        if source.status == "not_yet" or not source.hieu_luc or source.hieu_luc > reference_date:
            continue
        if relation.kind in ("thay_the", "bai_bo"):
            if relation.dst_pid:
                target = passages[relation.dst_pid]
                target.status, target.status_note = "repealed", f"{relation.kind}: {source.short}"
            elif not relation.dst_loc:
                target_doc = docs[relation.dst_doc]
                target_doc.status, target_doc.status_note = "expired", f"{relation.kind}: {source.short}"
    # Quy chế kèm theo không còn hiệu lực khi quyết định ban hành hết hiệu lực.
    for doc in docs.values():
        issuing = docs.get(by_so.get(doc.kem_theo)) if doc.kem_theo else None
        if issuing and issuing.status == "expired":
            doc.status = "expired"
            doc.status_note = f"văn bản ban hành kèm theo {issuing.short} hết hiệu lực: {issuing.status_note}"
    for passage in passages.values():
        doc = docs[passage.doc_id]
        if doc.status == "expired":
            passage.status, passage.status_note = "doc_expired", doc.status_note
        elif doc.status == "not_yet":
            passage.status, passage.status_note = "not_yet", doc.status_note

    # Hiệu lực: đoạn bị sửa đổi KHÔNG bị xoá, chỉ gắn nhãn (và bị giảm điểm ở bước truy xuất)
    for r in relations:
        if r.kind == "sua_doi" and r.dst_pid:
            src_doc = docs[r.src_doc]
            if src_doc.hieu_luc and src_doc.hieu_luc <= reference_date:
                tgt = passages[r.dst_pid]
                src = passages[r.src_pid]
                if tgt.status == "valid":
                    tgt.status, tgt.status_note = "amended", f"sửa đổi: {src_doc.short}"
                tgt.superseded_by = r.src_pid
                hl = date.fromisoformat(src_doc.hieu_luc).strftime("%d/%m/%Y")
                tgt.superseded_note = f"đã bị sửa bởi {src.citation} (hiệu lực {hl})"

    # bỏ trùng
    seen, uniq = set(), []
    for r in relations:
        key = (r.kind, r.src_doc, r.dst_doc, r.src_pid, r.dst_pid, r.dst_loc if r.dst_pid is None else None)
        if key not in seen:
            seen.add(key)
            uniq.append(r)
    return Corpus(docs=docs, passages=passages, relations=uniq, reference_date=reference_date)
