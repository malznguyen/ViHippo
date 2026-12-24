"""Tiến trình con đọc PDF/DOCX. Hết 60 giây thì tiến trình cha hủy."""
from __future__ import annotations

import json
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    src = Path(args[0])
    dest = Path(args[1])
    try:
        from scripts.corpus.convert import convert_parts

        if src.suffix.lower() == ".pdf" and not _pdf_has_text(src):
            payload = {"ok": False, "code": "no_text"}
        else:
            parts = convert_parts(src)
            payload = {
                "ok": True,
                "parts": [{"text": text or "", "appendix": appendix} for text, appendix in parts],
            }
    except Exception as exc:  # noqa: BLE001 — chỉ trả mã, không đưa thông điệp thư viện ra ngoài
        payload = {"ok": False, "code": "convert_failed", "kind": type(exc).__name__}
    dest.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return 0 if payload.get("ok") else 1


def _pdf_has_text(path: Path) -> bool:
    import pdfplumber

    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            if (page.extract_text() or "").strip():
                return True
    return False


if __name__ == "__main__":
    raise SystemExit(main())
