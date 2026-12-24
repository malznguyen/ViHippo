"""Suy ra trường của một văn bản từ phần đầu văn bản. Không cần manifest nên dùng được cho cả tệp tải lên."""
from __future__ import annotations

import re
import unicodedata

UNKNOWN = "Chưa rõ trường"
STATE = "Cơ quan nhà nước"

HEAD_LINES = 12
_DASH = str.maketrans({"–": "-", "—": "-", "−": "-"})
# Các trường thành viên theo quy định chung của đại học mẹ nên gộp vào đại học mẹ.
_KNOWN = (
    ("Đại học Huế", r"(?:ĐẠI HỌC|ĐH) HUẾ"),
    ("Đại học Quốc gia Hà Nội", r"(?:ĐẠI HỌC QUỐC GIA|ĐHQG) HÀ NỘI|ĐHQGHN"),
    ("Đại học Quốc gia TP.HCM", r"(?:ĐẠI HỌC QUỐC GIA|ĐHQG) (?:THÀNH PHỐ|TP\.?) ?(?:H ?Ồ CHÍ MINH|HCM)|ĐHQG-?HCM"),
    ("Đại học Đà Nẵng", r"(?:ĐẠI HỌC|ĐH) ĐÀ NẴNG"),
    ("Đại học Thái Nguyên", r"(?:ĐẠI HỌC|ĐH) THÁI NGUYÊN"),
    ("Đại học Bách khoa Hà Nội", r"(?:ĐẠI HỌC|ĐH) BÁCH KHOA HÀ NỘI"),
    ("Đại học Sư phạm Hà Nội 2", r"(?:ĐẠI HỌC SƯ PHẠM|ĐHSP) HÀ NỘI 2"),
    ("Đại học Công nghiệp TP.HCM", r"(?:ĐẠI HỌC|ĐH) CÔNG NGHIỆP (?:THÀNH PHỐ|TP\.?) ?(?:H ?Ồ CHÍ MINH|HCM)"),
    ("Đại học Công nghiệp Hà Nội", r"(?:ĐẠI HỌC|ĐH) CÔNG NGHIỆP HÀ NỘI"),
    ("Đại học Văn Hiến", r"(?:ĐẠI HỌC|ĐH) VĂN HIẾN"),
    ("Đại học Nha Trang", r"(?:ĐẠI HỌC|ĐH) NHA TRANG"),
    ("Đại học Cần Thơ", r"(?:ĐẠI HỌC|ĐH) CẦN THƠ"),
)
KNOWN = tuple((name, re.compile(rf"(?<!\w)(?:{pattern})(?!\w)")) for name, pattern in _KNOWN)
RE_STATE = re.compile(r"^(?:THỦ TƯỚNG CHÍNH PHỦ|CHÍNH PHỦ|QUỐC HỘI|ỦY BAN THƯỜNG VỤ QUỐC HỘI|BỘ [^\W\d_].*)$")
RE_MOTTO = re.compile(r"\s*(?:CỘNG H[ÒO]A|CỘNG HOÀ|Đ ?ỘC LẬP).*$")
RE_GENERIC = re.compile(r"^(?:TRƯỜNG )?(ĐẠI HỌC|ĐH|HỌC VIỆN|TRƯỜNG CAO ĐẲNG|CAO ĐẲNG) (\S.*)$")
# Trường thành viên ở Huế có khi chỉ ghi tên trường, không ghi đại học mẹ.
RE_HUE_MEMBER = re.compile(r"^TRƯỜNG ĐẠI HỌC (?:KHOA HỌC|KINH TẾ|NÔNG LÂM|SƯ PHẠM|Y ?- ?DƯỢC|LUẬT|NGOẠI NGỮ|NGHỆ THUẬT)$")
RE_HUE_PLACE = re.compile(r"^(?:THỪA THIÊN )?HUẾ, NGÀY")
PARENTS = {"Đại học Huế", "Đại học Quốc gia Hà Nội", "Đại học Quốc gia TP.HCM", "Đại học Đà Nẵng", "Đại học Thái Nguyên"}
RE_MEMBER = re.compile(r"^TRƯỜNG ĐẠI HỌC \S.*$")
RE_KIND = re.compile(r"^(?:QUYẾT ĐỊNH|QUY CHẾ|QUY ĐỊNH|THÔNG BÁO|HƯỚNG DẪN|KẾ HOẠCH|NGHỊ QUYẾT|THÔNG TƯ|NGHỊ ĐỊNH|LUẬT)\b")
RE_ISSUED_BY = re.compile(r"(?:CỦA|HIỆU TRƯỞNG|GIÁM ĐỐC) .*")


def _lines(raw: str) -> list[str]:
    text = unicodedata.normalize("NFC", raw or "").translate(_DASH).upper()
    found = (re.sub(r"\s+", " ", line).strip(" |*_") for line in text.splitlines())
    return [line for line in found if line][:HEAD_LINES]


def _known(text: str) -> str | None:
    hits = [(match.start(), name) for name, pattern in KNOWN if (match := pattern.search(text))]
    return min(hits)[1] if hits else None


def _title(name: str) -> str:
    return " ".join(word if any(ch.isdigit() or ch == "." for ch in word) else word.capitalize() for word in name.split())


def _head(lines: list[str]) -> list[str]:
    head = []
    for line in lines:
        if RE_KIND.match(line):
            break
        head.append(RE_MOTTO.sub("", line).strip())
    return head


def member_of(raw: str) -> str | None:
    """Trường thành viên ban hành văn bản, khi văn bản thuộc một đại học nhiều trường."""
    if school_of(raw) not in PARENTS:
        return None
    line = next((line for line in _head(_lines(raw)) if RE_MEMBER.match(line) and not _known(line)), None)
    if line is None:
        return None
    # Ưu tiên cách viết hoa có sẵn trong thân văn bản.
    text = unicodedata.normalize("NFC", raw).translate(_DASH)
    pattern = r"\s+".join(re.escape(word) for word in line.split())
    for match in re.finditer(pattern, text, re.IGNORECASE):
        if not match[0].isupper():
            return re.sub(r"\s+", " ", match[0][0].upper() + match[0][1:])
    return "Trường Đại học " + _title(line.removeprefix("TRƯỜNG ĐẠI HỌC "))


def school_of(raw: str) -> str:
    """Tên trường ban hành, `STATE` cho cơ quan nhà nước, `UNKNOWN` khi phần đầu không nói rõ."""
    lines = _lines(raw)
    head = _head(lines)
    for line in head:
        if name := _known(line):
            return name
    # Tên trường có khi bị ngắt thành hai dòng.
    if name := _known(" ".join(head)):
        return name
    if any(RE_HUE_PLACE.match(line) for line in head) and any(RE_HUE_MEMBER.match(line) for line in head):
        return "Đại học Huế"
    for line in head:
        if match := RE_GENERIC.match(line):
            kind = {"ĐH": "Đại học"}.get(match[1], match[1].capitalize())
            return f"{kind} {_title(match[2])}"
    if any(RE_STATE.match(line) for line in head):
        return STATE
    # Quy chế kèm theo thường chỉ nêu trường ở dòng "Ban hành kèm theo…" hoặc trong tên văn bản.
    for line in lines:
        if (match := RE_ISSUED_BY.search(line)) and (name := _known(match[0])):
            return name
    return _known(" ".join(lines)) or UNKNOWN
