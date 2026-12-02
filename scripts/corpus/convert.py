"""Chuyển PDF/DOCX có lớp văn bản sang .txt theo định dạng của kho demo (xem data/demo/corpus)."""
from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from pathlib import Path

LOAI_VB = ["QUYẾT ĐỊNH", "QUY CHẾ", "QUY ĐỊNH", "HƯỚNG DẪN", "KẾ HOẠCH", "THÔNG BÁO", "CÔNG VĂN"]
RE_QUOC_HIEU = re.compile(r"C[ỘO]NG\s+H[OÒ][AÀ]\s+X[ÃA]\s+H[ỘO]I\s+CH[ỦU]\s+NGH[ĨI]A\s+VI[ỆE]T\s+NAM", re.IGNORECASE)
RE_TIEU_NGU = re.compile(r"Độc\s+lập\s*-\s*Tự\s+do\s*-\s*Hạnh\s+phúc", re.IGNORECASE)
RE_SO_LINE = re.compile(r"^(?:(?P<pre>.*?)\s+)?Số\s*:\s*(?P<so>\S*(?:\s*/\s*[\wĐđÂâ-]+)*)\s*(?P<rest>.*)$")
RE_NGAY_FULL = re.compile(r"(?P<place>[^\d,]*?),?\s*ngày\s+(?P<d>\d{1,2})\s+tháng\s+(?P<m>\d{1,2})\s+năm\s+(?P<y>\d{4})")
RE_NGAY_SLASH = re.compile(r"(?P<place>[^\d,]*?),?\s*ngày\s+(?P<d>\d{1,2})/(?P<m>\d{1,2})/(?P<y>\d{4})")
RE_NEW_ITEM = re.compile(
    r"^(?:Điều\s+\d+\.|Chương\s+[IVXLC\d]+|Mục\s+\d+|\d+\.\s|\d+\.\d+\.?\s|[a-zđ]\)\s|[-•–]\s|"
    r"Căn cứ\b|Theo đề nghị|Xét đề nghị|Xét\s|QUYẾT ĐỊNH\s*:|[IVX]+\.\s|Nơi nhận|Phụ lục\b|PHỤ LỤC\b)"
)
RE_ONLY_NUM = re.compile(r"^\s*(?:-\s*)?\d{1,3}\s*(?:-)?\s*$|^\s*Trang\s+\d+(?:\s*/\s*\d+)?\s*$", re.IGNORECASE)
RE_CHUONG = re.compile(r"^(?:Chương|CHƯƠNG)\s+[IVXLC\d]+\b.*$")
RE_MUC_HEAD = re.compile(r"^Mục\s+\d+\b.*$")


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s)


def docx_to_lines(path: Path) -> list[str]:
    """Đọc DOCX theo thứ tự thân văn bản. Bảng đầu (trước tên loại văn bản) làm phẳng theo ô; bảng khác: hàng = 1 dòng."""
    import docx
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    d = docx.Document(str(path))
    out: list[str] = []
    seen_loai = False
    for child in d.element.body.iterchildren():
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            text = nfc(Paragraph(child, d).text).strip()
            if text:
                out.extend(t.strip() for t in text.split("\n") if t.strip())
                if text.strip().rstrip(":") in LOAI_VB:
                    seen_loai = True
        elif tag == "tbl":
            table = Table(child, d)
            if not seen_loai and len(table.rows) <= 2:
                for row in table.rows:
                    cells_done: set[int] = set()
                    for cell in row.cells:
                        if id(cell._tc) in cells_done:
                            continue
                        cells_done.add(id(cell._tc))
                        out.extend(nfc(t).strip() for t in cell.text.split("\n") if t.strip())
            else:
                for row in table.rows:
                    seen: list[str] = []
                    last = None
                    for cell in row.cells:
                        if cell._tc is last:
                            continue
                        last = cell._tc
                        seen.append(" ".join(nfc(cell.text).split()))
                    if any(seen):
                        out.append(" | ".join(seen))
    return out


def pdf_to_lines(path: Path) -> list[str]:
    import pdfplumber

    out: list[str] = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            out.extend(nfc(l).rstrip() for l in (page.extract_text() or "").splitlines())
    return out


def _clean(lines: list[str]) -> list[str]:
    cleaned = []
    for l in lines:
        l = " ".join(nfc(l).replace("\xa0", " ").replace("\u200b", "").split())
        if not l or RE_ONLY_NUM.match(l):
            continue
        l = RE_QUOC_HIEU.sub("", l)
        l = RE_TIEU_NGU.sub("", l).strip()
        if re.fullmatch(r"[-_–—.\s]{3,}", l):
            continue
        l = re.sub(r"^\(\s*[Kk]èm theo", "(Ban hành kèm theo", l)
        if l:
            cleaned.append(l)
    return _split_loai_lines(cleaned)


RE_LOAI_INLINE = re.compile(r"^(QUYẾT ĐỊNH|QUY CHẾ|QUY ĐỊNH|HƯỚNG DẪN|KẾ HOẠCH|THÔNG BÁO|CÔNG VĂN)\s+(?=[A-ZÀ-Ỹ(]|Về|V/v)(.+)$")


def _split_loai_lines(lines: list[str]) -> list[str]:
    """"QUY CHẾ ĐÀO TẠO ..." (tên loại và tên văn bản cùng một dòng, ở phần đầu) -> hai dòng."""
    out: list[str] = []
    for i, l in enumerate(lines):
        m = RE_LOAI_INLINE.match(l) if i < 30 and not any(x in LOAI_VB for x in lines[:i]) else None
        if m and not re.match(r"^(?:Căn cứ|Điều)", l):
            out += [m.group(1), m.group(2)]
        else:
            out.append(l)
    return out


def _is_upper_title(l: str) -> bool:
    letters = [c for c in l if c.isalpha()]
    return bool(letters) and sum(c.isupper() for c in letters) / len(letters) > 0.85


def _cut_signature(lines: list[str]) -> list[str]:
    for i, l in enumerate(lines):
        if re.match(r"^Nơi nhận\s*:?", l):
            return lines[:i]
    return lines


def _join_wrapped(lines: list[str]) -> list[str]:
    """Nối các dòng bị ngắt do xuống dòng của PDF/DOCX; mục mới (Điều, khoản, điểm, Căn cứ) bắt đầu dòng mới."""
    out: list[str] = []
    for l in lines:
        if out and not RE_NEW_ITEM.match(l) and " | " not in l and " | " not in out[-1]:
            both_upper = _is_upper_title(l) and _is_upper_title(out[-1])
            if both_upper and (out[-1] in LOAI_VB or l in LOAI_VB):
                out.append(l)
            elif not _is_upper_title(l) and not _is_upper_title(out[-1]) or both_upper:
                out[-1] = f"{out[-1]} {l}"
            else:
                out.append(l)
        else:
            out.append(l)
    return out


def _date_iso_to_phrase(d: str, m: str, y: str) -> str:
    return f"ngày {int(d)} tháng {int(m)} năm {y}"


RE_PLACE_PARTIAL = re.compile(r"(?P<place>[^\d,]{2,40}),\s*ngày\b")


def _extract_header(lines: list[str], so_override: str | None = None,
                    ngay_override: str | None = None) -> tuple[list[str], int]:
    """Trả (dòng đầu chuẩn hoá, chỉ số dòng bắt đầu phần sau tên loại + trích yếu).

    so_override / ngay_override (ISO) chỉ được dùng khi tệp thiếu số hoặc ngày đầy đủ; nguồn phải đã được xác minh
    ở bước gọi (xem build_corpus).
    """
    agency: list[str] = []
    so = None
    place_date = None
    place_partial = None
    loai_idx = None
    for i, l in enumerate(lines[:30]):
        if l.rstrip(":") in LOAI_VB and l.rstrip(":") == l:
            loai_idx = i
            break
    if loai_idx is None:
        loai_idx = 0
    for l in lines[:loai_idx]:
        m = RE_SO_LINE.match(l)
        if m and so is None:
            so = re.sub(r"\s*/\s*", "/", m.group("so"))
            if m.group("pre"):
                agency.append(m.group("pre"))
            rest = m.group("rest")
            if rest:
                nm = RE_NGAY_FULL.search(rest) or RE_NGAY_SLASH.search(rest)
                if nm:
                    place_date = f"{nm.group('place').strip(', ')}, {_date_iso_to_phrase(nm['d'], nm['m'], nm['y'])}"
                elif pm := RE_PLACE_PARTIAL.search(rest):
                    place_partial = pm.group("place").strip()
            continue
        nm = RE_NGAY_FULL.search(l) or RE_NGAY_SLASH.search(l)
        if nm and place_date is None:
            place = nm.group("place").strip(", ")
            place_date = f"{place}, {_date_iso_to_phrase(nm['d'], nm['m'], nm['y'])}"
            before = l[:nm.start()].strip()
            if before:
                agency.append(before)
            continue
        if place_date is None and (pm := RE_PLACE_PARTIAL.search(l)):
            place_partial = pm.group("place").strip()
            before = l[:pm.start()].strip()
            if before:
                agency.append(before)
            continue
        agency.append(l)
    if so is not None and not re.match(r"\d", so):
        so = None  # "Số: /QĐ-ĐHH": bản chưa đánh số
    if so is None and so_override:
        so = so_override
    if place_date is None and ngay_override and place_partial:
        y, mo, d = ngay_override.split("-")
        place_date = f"{place_partial}, {_date_iso_to_phrase(d, mo, y)}"
    head = agency[:]
    if so:
        head.append(f"Số: {so}")
    if place_date:
        head.append(place_date)
    return head, loai_idx


def _drop_headings(body: list[str]) -> list[str]:
    """Bỏ dòng "Chương I"/"Mục 1" và dòng tiêu đề viết hoa đi liền sau; đoạn lẫn vào khoản trước sẽ làm sai parser."""
    out: list[str] = []
    skip_title = False
    for l in body:
        if RE_CHUONG.match(l) or RE_MUC_HEAD.match(l):
            skip_title = True
            continue
        if skip_title and _is_upper_title(l) and not l.startswith("QUYẾT ĐỊNH"):
            continue
        skip_title = False
        out.append(l)
    return out


def split_attached(lines: list[str]) -> list[list[str]]:
    """Quyết định kèm quy chế/quy định trong cùng một tệp: tách thành [quyết định, văn bản ban hành kèm theo]."""
    for i, l in enumerate(lines):
        if i > 12 and re.match(r"^\(Ban hành\s+(?:kèm\s+)?theo\b", l, re.IGNORECASE):
            for j in range(i - 1, max(i - 6, 0), -1):
                if lines[j] in LOAI_VB and lines[j] != "QUYẾT ĐỊNH":
                    agency = next((x for x in lines[:3] if x not in LOAI_VB and not x.startswith("BỘ ")), "")
                    return [lines[:j], ([agency] if agency else []) + lines[j:]]
    return [lines]


RE_PHU_LUC = re.compile(r"^(?:PHỤ LỤC|Phụ lục|PHỤ BIỂU|BIỂU MẪU|MẪU SỐ)\b")
_PL_SENTENCE = re.compile(r"\b(của|theo|này|quy định|ban hành|được|để|thì|là)\b")


def _is_appendix_heading(l: str) -> bool:
    if not RE_PHU_LUC.match(l):
        return False
    words = l.split()
    if re.match(r"^(?:Phụ lục|PHỤ LỤC)\s+[IVXLC\d]+\s*\(Ban hành kèm theo\b", l, re.IGNORECASE):
        return True
    if re.match(r"^(?:Phụ lục|PHỤ LỤC)\s+[IVXLC\d]+(?:\s|$)", l) and len(words) <= 18:
        return not _PL_SENTENCE.search(l)
    if l.isupper() and len(words) <= 14:
        return True
    return len(words) <= 8 and not _PL_SENTENCE.search(l)


def _split_appendix(body: list[str]) -> tuple[list[str], list[str]]:
    """Tách phụ lục và biểu mẫu (từ dòng tiêu đề "PHỤ LỤC ..." đầu tiên nằm sau điều khoản cuối) khỏi thân văn bản."""
    first_dieu = next((i for i, l in enumerate(body) if RE_NEW_ITEM.match(l) and l.startswith("Điều")), 0)
    for i in range(first_dieu, len(body)):
        if _is_appendix_heading(body[i]):
            return _trim_signature(body[:i]), body[i:]
        # PDF hay dán tiêu đề phụ lục (ở góc phải trang) vào cuối dòng trước: "... Nguyễn Quang Linh Phụ lục I"
        m = RE_PL_TAIL.search(body[i])
        if m and (i > first_dieu or m.start() > 0):
            prefix = body[i][:m.start()].strip()
            head = body[:i] + ([prefix] if prefix else [])
            return _trim_signature(head), [body[i][m.start():]] + body[i + 1:]
    return body, []


RE_PL_TAIL = re.compile(r"(?<=\s)Phụ lục(?:\s+[IVXLC\d]+)?\s*$")


def _trim_signature(lines: list[str]) -> list[str]:
    """Bỏ khối chữ ký cuối quy chế: dòng chức danh viết hoa ngắn và dòng họ tên đi liền sau."""
    out = list(lines)
    while out and (_is_upper_title(out[-1]) and len(out[-1].split()) <= 4
                   or re.fullmatch(r"(?:[A-ZÀ-Ỹ][a-zà-ỹ]+\s?){2,5}", out[-1])):
        out.pop()
    return out


def to_corpus_texts_ex(raw_lines: list[str], so: str | None = None,
                       ngay: str | None = None) -> list[tuple[str, str | None]]:
    """Trả danh sách (văn bản chính, phụ lục hoặc None). so/ngay (ISO) chỉ áp cho văn bản đầu tiên."""
    parts = split_attached(_clean(raw_lines))
    parts[0] = _cut_signature(parts[0])
    return [to_corpus_text_from_clean(p, so if k == 0 else None, ngay if k == 0 else None)
            for k, p in enumerate(parts)]


def to_corpus_texts(raw_lines: list[str]) -> list[str]:
    return [t for t, _ in to_corpus_texts_ex(raw_lines)]


def to_corpus_text(raw_lines: list[str]) -> str:
    return to_corpus_texts(raw_lines)[0]


def to_corpus_text_from_clean(lines: list[str], so: str | None = None,
                              ngay: str | None = None) -> tuple[str, str | None]:
    head, loai_idx = _extract_header(lines, so, ngay)
    rest = lines[loai_idx:]
    out_lines: list[str] = []
    out_lines.extend(head)
    if not rest:
        return "\n".join(out_lines) + "\n", None
    out_lines.append("")
    loai = rest[0]
    out_lines.append(loai)
    # trích yếu: các dòng liền sau cho tới dòng chủ thể ban hành (viết hoa), "(Ban hành kèm", "Căn cứ", mục 1.
    j = 1
    ty: list[str] = []
    if loai in ("QUY CHẾ", "QUY ĐỊNH"):
        # tên quy chế/quy định có thể chia nhiều dòng (kể cả viết hoa): lấy tới dòng "(Ban hành kèm theo ...)"
        stop = next((k for k in range(1, min(len(rest), 8)) if rest[k].startswith("(Ban hành")), None)
        if stop is not None:
            ty, j = rest[1:stop], stop
    if not ty:
        while j < len(rest) and not rest[j].startswith("(Ban hành") and not RE_NEW_ITEM.match(rest[j]) \
                and not (_is_upper_title(rest[j]) and ty and not rest[j].startswith(("Về", "V/v"))):
            ty.append(rest[j])
            j += 1
    out_lines.append(" ".join(ty))
    body = rest[j:]
    if body and body[0].startswith("(Ban hành"):
        kem = body[0]
        k = 1
        while (not kem.rstrip().endswith(")") and k < len(body)
               and not RE_NEW_ITEM.match(body[k]) and not RE_CHUONG.match(body[k])):
            kem += " " + body[k]
            k += 1
        kem = re.sub(r"ngày\s+(\d{1,2})\s+tháng\s+(\d{1,2})\s+năm\s+(\d{4})",
                     lambda m: f"ngày {int(m[1])}/{int(m[2])}/{m[3]}", kem)
        kem = re.sub(r"ngày\s+(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(\d{4})",
                     lambda m: f"ngày {int(m[1])}/{int(m[2])}/{m[3]}", kem)
        kem = re.sub(r"(\d)\s+/(?=[A-ZĐ])", r"\1/", kem)
        out_lines.append(kem)
        body = body[k:]
    out_lines.append("")
    cleaned_body = _drop_headings(body)
    body = _join_wrapped(cleaned_body)
    body, appendix = _split_appendix(body)
    # nối điểm a), b) vào dòng trước (khoản của nó)
    merged: list[str] = []
    for l in body:
        if re.match(r"^[a-zđ]\)\s", l) and merged:
            merged[-1] = f"{merged[-1]} {l}"
        else:
            merged.append(l)
    out_lines.extend(merged)
    return "\n".join(out_lines).strip() + "\n", ("\n".join(appendix).strip() + "\n") if appendix else None


def convert_file(path: Path) -> str:
    return convert_file_all(path)[0]


def convert_file_all(path: Path) -> list[str]:
    return [t for t, _ in convert_parts(path)]


def convert_parts(path: Path, so: str | None = None, ngay: str | None = None) -> list[tuple[str, str | None]]:
    suffix = path.suffix.lower()
    if suffix == ".docx":
        lines = docx_to_lines(path)
    elif suffix == ".pdf":
        lines = pdf_to_lines(path)
    else:
        raise ValueError(f"không chuyển được định dạng {suffix}")
    return to_corpus_texts_ex(lines, so, ngay)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("src", type=Path)
    ap.add_argument("dst", type=Path)
    args = ap.parse_args(argv)
    args.dst.parent.mkdir(parents=True, exist_ok=True)
    args.dst.write_text(convert_file(args.src), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
