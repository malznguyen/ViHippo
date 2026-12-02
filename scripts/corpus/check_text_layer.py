"""Kiểm tra lớp văn bản của PDF/DOCX trước khi nhận vào kho. Không OCR, không tự chuyển mã font."""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from dataclasses import asdict, dataclass, field
from pathlib import Path

MIN_CHARS_PER_PAGE = 300
MIN_PAGE_FRACTION = 0.8
MIN_ACCENT_RATIO = 0.04  # ký tự tiếng Việt có dấu / ký tự chữ, văn bản Việt thường > 0.30
TCVN3_CHARS = set("®¬©ª¸µ¶·¹»¼½¾ÆÇÊÌÐÑÒÓÔÕÖ×ØÜÞßãåæçéëíîïñóôõö÷øúûüýþ")
TCVN3_STRONG = set("®¬©ª¸µ¶")
VNI_PATTERN = re.compile(r"[a-zA-Z](?:ø|ù|ú|û|õ|aù|eù|où)[a-z]|[aeiou](?:ù|ø|û|õ)")

VIET_ACCENTED = set(
    "àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ"
)
LOAI_VB = ("QUYẾT ĐỊNH", "QUY CHẾ", "QUY ĐỊNH", "HƯỚNG DẪN", "KẾ HOẠCH", "THÔNG BÁO", "CÔNG VĂN")
RE_SO = re.compile(r"^(?:.{0,60}\s)?Số\s*:\s*(\d+[\w.\-ĐđÂâ]*\s*/\s*[\w\-ĐđÂâ]+)", re.MULTILINE)
# dòng địa danh - ngày ở phần đầu ("Hà Nội, ngày 15 tháng 8 năm 2023"); không nhận ngày nằm trong trích yếu
RE_NGAY = re.compile(
    r"^(?:.{0,60}\s)?[^\d,\n]{1,40},\s*ngày\s+\d{1,2}\s+tháng\s+\d{1,2}\s+năm\s+\d{4}\s*$"
    r"|^(?:.{0,60}\s)?[^\d,\n]{1,40},\s*ngày\s+\d{1,2}\s*/\s*\d{1,2}\s*/\s*\d{4}\s*$", re.MULTILINE)
REASON_NO_SO = "thiếu dòng 'Số: ...' (bản dự thảo hoặc chưa ký số)"
REASON_NO_DATE = "thiếu ngày ban hành đầy đủ (bản dự thảo)"
REASON_DRAFT = "bản dự thảo (có chữ DỰ THẢO)"
RE_KEM_THEO = re.compile(r"\((?:ban hành\s+(?:kèm\s+)?theo|kèm theo)\b", re.IGNORECASE)


@dataclass
class CheckResult:
    ok: bool
    reasons: list[str] = field(default_factory=list)
    pages: int = 0
    chars_per_page: float = 0.0
    pages_with_text: float = 0.0
    accent_ratio: float = 0.0
    tcvn3_hits: int = 0
    has_so: bool = False
    has_date: bool = False
    has_loai: bool = False
    missing_pages: list[int] = field(default_factory=list)  # trang (đánh số từ 1) không có chữ
    formal_missing: list[str] = field(default_factory=list)  # "so", "ngay": có thể bổ sung từ nguồn chính thức

    def to_dict(self) -> dict:
        d = asdict(self)
        return {k: (round(v, 3) if isinstance(v, float) else v) for k, v in d.items()}


def extract_pdf_pages(path: Path) -> list[str]:
    import pdfplumber

    with pdfplumber.open(path) as pdf:
        return [page.extract_text() or "" for page in pdf.pages]


def extract_docx_text(path: Path) -> str:
    from convert import docx_to_lines

    return "\n".join(docx_to_lines(path))


def encoding_problems(text: str) -> tuple[float, int, list[str]]:
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return 0.0, 0, ["không có chữ"]
    nfc = unicodedata.normalize("NFC", text)
    accented = sum(1 for c in nfc.lower() if c in VIET_ACCENTED)
    ratio = accented / max(len(letters), 1)
    strong = sum(1 for c in text if c in TCVN3_STRONG)
    weak = sum(1 for c in text if c in TCVN3_CHARS)
    vni = len(VNI_PATTERN.findall(text))
    reasons = []
    # TCVN3: nhiều ký tự Latin-1 lạ xen trong từ, gần như không có dấu Unicode hợp lệ
    if strong >= 5 and strong / len(letters) > 0.005 and ratio < 0.15 or weak / len(letters) > 0.03 and ratio < 0.10:
        reasons.append("vỡ mã font (TCVN3)")
    if vni / len(letters) > 0.01 and ratio < 0.10:
        reasons.append("vỡ mã font (VNI)")
    if ratio < MIN_ACCENT_RATIO and len(letters) > 400 and not reasons:
        reasons.append("tỉ lệ ký tự tiếng Việt có dấu quá thấp")
    return ratio, strong + weak + vni, reasons


def formality(text: str, kem_theo_ok: bool) -> tuple[bool, bool, bool]:
    head = text[:2500]
    has_so = bool(RE_SO.search(head))
    has_date = bool(RE_NGAY.search(head))
    head.upper()
    # tên loại viết hoa riêng một dòng, hoặc đứng đầu dòng tiêu đề viết hoa ("QUY CHẾ ĐÀO TẠO TRÌNH ĐỘ THẠC SĨ")
    has_loai = any(re.search(rf"^\s*{re.escape(t)}(?:\s*$|\s+[A-ZÀ-Ỹ\d(])", head, re.MULTILINE) for t in LOAI_VB)
    return has_so, has_date, has_loai


def check_text(pages: list[str], quy_che_kem_theo: bool | None = None,
               min_single_page_chars: int = MIN_CHARS_PER_PAGE) -> CheckResult:
    full = "\n".join(pages)
    n = len(pages)
    counts = [len(re.sub(r"\s", "", p)) for p in pages]
    cpp = sum(counts) / n if n else 0.0
    frac = sum(1 for c in counts if c >= 30) / n if n else 0.0
    res = CheckResult(ok=True, pages=n, chars_per_page=cpp, pages_with_text=frac)
    reasons: list[str] = []
    if n == 0 or cpp < 20:
        reasons.append("không có lớp văn bản (ảnh quét)")
    else:
        if cpp < (min_single_page_chars if n == 1 else MIN_CHARS_PER_PAGE):
            reasons.append(f"trung bình {cpp:.0f} ký tự/trang < {MIN_CHARS_PER_PAGE}")
        if frac < MIN_PAGE_FRACTION:
            reasons.append(f"chỉ {frac:.0%} số trang có chữ")
        ratio, hits, enc = encoding_problems(full)
        res.accent_ratio, res.tcvn3_hits = ratio, hits
        reasons += enc
        kem = quy_che_kem_theo if quy_che_kem_theo is not None else bool(RE_KEM_THEO.search(full[:1500]))
        res.has_so, res.has_date, res.has_loai = formality(full, kem)
        if not res.has_loai:
            reasons.append("thiếu tên loại văn bản viết hoa")
        if re.search(r"DỰ\s+THẢO", full[:1500]):
            reasons.append(REASON_DRAFT)
        if not res.has_so and not kem:
            reasons.append(REASON_NO_SO)
            res.formal_missing.append("so")
        if not res.has_date and not kem:
            reasons.append(REASON_NO_DATE)
            res.formal_missing.append("ngay")
        res.missing_pages = [i + 1 for i, c in enumerate(counts) if c < 30]
    res.reasons = reasons
    res.ok = not reasons
    return res


def check_file(path: Path) -> CheckResult:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        try:
            pages = extract_pdf_pages(path)
        except Exception as exc:  # noqa: BLE001
            return CheckResult(ok=False, reasons=[f"không đọc được PDF: {type(exc).__name__}"])
        return check_text(pages)
    if suffix == ".docx":
        try:
            text = extract_docx_text(path)
        except Exception as exc:  # noqa: BLE001
            return CheckResult(ok=False, reasons=[f"không đọc được DOCX: {type(exc).__name__}"])
        # DOCX không chia trang: quy đổi 1 trang = 3000 ký tự để tính ngưỡng
        pseudo = max(1, round(len(text) / 3000))
        size = max(len(text) // pseudo, 1)
        pages = [text[i * size:(i + 1) * size] for i in range(pseudo)]
        res = check_text(pages, min_single_page_chars=150)
        res.pages = pseudo
        return res
    if suffix == ".doc":
        return CheckResult(ok=False, reasons=["tệp .doc cũ"])
    return CheckResult(ok=False, reasons=[f"định dạng không nhận: {suffix}"])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("files", nargs="+", type=Path)
    args = ap.parse_args(argv)
    sys.path.insert(0, str(Path(__file__).parent))
    code = 0
    for f in args.files:
        r = check_file(f)
        print(json.dumps({"file": str(f), **r.to_dict()}, ensure_ascii=False))
        code |= 0 if r.ok else 1
    return code


if __name__ == "__main__":
    sys.exit(main())
