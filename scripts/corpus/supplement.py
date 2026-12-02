"""Bổ sung Số/ngày ban hành cho tệp thiếu, chỉ từ nguồn chính thức có thể kiểm chứng bằng chương trình.

Thứ tự ưu tiên (đã được học viên duyệt):
  0. chính tệp: annotation, trường AcroForm, text lớp ngoài content stream (pdf_meta.read_embedded);
  a. listing_page:<url>  trang danh sách / trang tin của chính cơ quan ban hành, có số và ngày;
  b. cited_by:<doc_key>  văn bản khác đã có trong kho viện dẫn văn bản này kèm đủ số và ngày.
Thời điểm ký số (/M) không phải ngày ban hành nên không dùng.
Không đoán, không lấy từ trang tổng hợp bên thứ ba: nguồn do người lập đặc tả chỉ định, còn ở đây chỉ kiểm tra
rằng số, ngày và câu trích có thật trong nguồn đó.
"""
from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit


@dataclass
class Supplement:
    so: str | None
    ngay: str | None  # ISO
    nguon: str
    trich: str


def squash(s: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s)).strip()


def date_forms(iso: str) -> list[str]:
    y, m, d = iso.split("-")
    di, mi = int(d), int(m)
    slash = [f"{day}/{month}/{y}" for day in {str(di), d} for month in {str(mi), m}]
    return [iso, f"{d}-{m}-{y}", *slash,
            f"ngày {di} tháng {mi} năm {y}", f"ngày {di:02d} tháng {mi:02d} năm {y}"]


def page_text(html: bytes) -> str:
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    for t in soup(["script", "style"]):
        t.decompose()
    return squash(soup.get_text(" ", strip=True))


def verify(spec_so_ngay: dict, *, fetch_text: Callable[[str], str], doc_text: Callable[[str], str | None],
           issuer_hosts: list[str] | None = None) -> Supplement:
    """Kiểm tra khối "so_ngay" trong đặc tả. Ném ValueError nếu bằng chứng không có thật hoặc nguồn không hợp lệ."""
    so, ngay = spec_so_ngay.get("so"), spec_so_ngay.get("ngay")
    nguon, trich = spec_so_ngay["nguon"], spec_so_ngay["trich"]
    if nguon.startswith("listing_page:"):
        url = nguon.split(":", 1)[1]
        if issuer_hosts and urlsplit(url).netloc not in issuer_hosts:
            raise ValueError(f"trang danh sách không thuộc tên miền cơ quan ban hành: {url}")
        text = squash(fetch_text(url))
    elif nguon.startswith("cited_by:"):
        text = doc_text(nguon.split(":", 1)[1])
        if text is None:
            raise ValueError(f"văn bản viện dẫn {nguon} chưa có trong kho")
        text = squash(text)
    else:
        raise ValueError(f"nguồn không hợp lệ: {nguon}")
    if squash(trich) not in text:
        raise ValueError("câu trích làm bằng chứng không có trong nguồn")
    if so and so not in squash(trich) and so not in text:
        raise ValueError(f"số {so} không có trong nguồn")
    if ngay and not any(f in squash(trich) for f in date_forms(ngay)):
        raise ValueError(f"ngày {ngay} không nằm trong câu trích")
    if so and so not in squash(trich):
        raise ValueError(f"số {so} không nằm trong câu trích")
    return Supplement(so, ngay, nguon, squash(trich))


def read_text_file(p: Path) -> str | None:
    return p.read_text(encoding="utf-8") if p.exists() else None
