"""Đọc thông tin nhúng trong PDF ký số: annotation, trường AcroForm, dictionary chữ ký, text ở lớp ngoài content stream.

Mục đích: trước khi kết luận "thiếu Số/ngày", tìm số/ký hiệu và ngày ban hành trong chính tệp.
Thời điểm ký (/M của chữ ký) KHÔNG phải ngày ban hành nên chỉ ghi nhận, không dùng làm ngày.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

RE_SO = re.compile(r"\b(\d{1,5}(?:/\d{4})?/[A-ZĐ][\w\-ĐĐ]*(?:-[\w\-ĐĐ]+)*)")
RE_NGAY = re.compile(r"ngày\s+(\d{1,2})\s+tháng\s+(\d{1,2})\s+năm\s+(\d{4})|ngày\s+(\d{1,2})/(\d{1,2})/(\d{4})")


@dataclass
class EmbeddedInfo:
    texts: list[tuple[str, str]] = field(default_factory=list)  # (nguồn, nội dung)
    signatures: list[dict] = field(default_factory=list)
    so: str | None = None
    ngay: str | None = None  # ISO
    nguon: str | None = None  # annotation | acroform | file
    trich: str | None = None

    @property
    def found(self) -> bool:
        return bool(self.so and self.ngay)


STR = rb"\(((?:[^()\\]|\\.)*)\)"


def _stream_text(obj) -> str:
    """Lấy chuỗi trong toán tử Tj/TJ của content stream (chỉ để dò số/ngày dạng text thô)."""
    try:
        data = obj.get_data()
    except Exception:  # noqa: BLE001
        return ""
    out = []
    # Dò toán tử trước để tránh quét lặp qua các stream hình ảnh lớn không có dấu đóng ngoặc.
    for op in re.finditer(rb"\bT[jJ]\b", data):
        tail = data[max(0, op.start() - 8192):op.start()].rstrip()
        if op.group() == b"Tj" and tail.endswith(b")"):
            strings = re.findall(STR, tail)
            if strings:
                out.append(strings[-1])
        elif op.group() == b"TJ" and tail.endswith(b"]"):
            start = tail.rfind(b"[")
            if start >= 0:
                out.append(b"".join(re.findall(STR, tail[start + 1:-1])))
    return " ".join(x.decode("latin-1", "ignore") for x in out)



def _deref(v):
    try:
        return v.get_object()
    except Exception:  # noqa: BLE001
        return None


def _walk_ap(annot, depth: int = 0, seen: set | None = None) -> list[str]:
    seen = seen if seen is not None else set()
    texts: list[str] = []
    ap = annot.get("/AP")
    if not ap or depth > 4:
        return texts
    stack = [ap.get_object()]
    while stack:
        o = stack.pop()
        if id(o) in seen:
            continue
        seen.add(id(o))
        if hasattr(o, "get_data"):
            t = _stream_text(o)
            if t.strip():
                texts.append(t)
        if hasattr(o, "items"):
            for k, v in o.items():
                if k in ("/N", "/D", "/R", "/Resources", "/XObject") or str(k).startswith("/"):
                    vo = _deref(v)
                    if vo is not None and (hasattr(vo, "items") or hasattr(vo, "get_data")):
                        stack.append(vo)
    return texts


def read_embedded(path: Path) -> EmbeddedInfo:
    from pypdf import PdfReader

    info = EmbeddedInfo()
    reader = PdfReader(str(path))
    root = reader.trailer["/Root"]
    af = root.get("/AcroForm")
    if af is not None:
        for fref in af.get_object().get("/Fields", []):
            f = fref.get_object()
            v = f.get("/V")
            if isinstance(v, str) and v.strip():
                info.texts.append((f"acroform:{f.get('/T')}", v))
            elif hasattr(v, "get_object") and hasattr(v.get_object(), "get"):
                sig = v.get_object()
                info.signatures.append({k.lstrip("/"): str(sig.get(k)) for k in ("/Name", "/Reason", "/M", "/Location")
                                        if sig.get(k) is not None})
    for i, page in enumerate(reader.pages, 1):
        for a in page.get("/Annots") or []:
            a = a.get_object()
            sub = str(a.get("/Subtype"))
            for key in ("/Contents", "/V"):
                v = a.get(key)
                if isinstance(v, str) and v.strip():
                    info.texts.append((f"annotation:{sub}:p{i}", v))
            for t in _walk_ap(a):
                info.texts.append((f"annotation-ap:{sub}:p{i}", t))
    meta = reader.metadata
    if meta and meta.get("/Subject"):
        info.texts.append(("file:/Subject", str(meta["/Subject"])))
    for src, text in info.texts:
        so = RE_SO.search(text)
        ng = RE_NGAY.search(text)
        if so and ng and not info.found:
            g = ng.groups()
            d, m, y = (g[0], g[1], g[2]) if g[0] else (g[3], g[4], g[5])
            info.so, info.ngay = so.group(1), f"{int(y):04d}-{int(m):02d}-{int(d):02d}"
            info.nguon = "annotation" if src.startswith(("annotation", "acroform")) else "file"
            info.trich = " ".join(text.split())[:200]
    return info
