"""Chuẩn hoá và tách âm tiết tiếng Việt, dùng chung cho BM25 và EM/F1."""
from __future__ import annotations

import re
import unicodedata

# Giữ chữ (mọi bảng chữ cái, kể cả có dấu), số và dấu "/" "-" "." bên trong số hiệu văn bản (245/QĐ-ĐHABC, 5.5).
_TOKEN = re.compile(r"[^\W_]+(?:[/.\-][^\W_]+)*", re.UNICODE)


def normalize(text: str) -> str:
    """NFC + casefold + gộp khoảng trắng. Không bỏ dấu: "học" và "hộc" là hai từ khác nhau."""
    text = unicodedata.normalize("NFC", text).casefold()
    return " ".join(text.split())


def syllables(text: str) -> list[str]:
    """Tách theo âm tiết (tiếng Việt viết cách âm tiết bằng khoảng trắng)."""
    return _TOKEN.findall(normalize(text))


def ngrams(tokens: list[str], n: int) -> list[str]:
    return [" ".join(tokens[i : i + n]) for i in range(len(tokens) - n + 1)]


def tokenize(text: str, max_ngram: int = 1) -> list[str]:
    """Âm tiết, kèm n-gram âm tiết tới `max_ngram` (2 = thêm cặp âm tiết, xấp xỉ từ ghép)."""
    tokens = syllables(text)
    out = list(tokens)
    for n in range(2, max_ngram + 1):
        out.extend(ngrams(tokens, n))
    return out
