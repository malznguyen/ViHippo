"""Tải có phép lịch sự: robots.txt, 1 request / 2 giây mỗi tên miền, retry backoff, cache đĩa."""
from __future__ import annotations

import hashlib
import time
import urllib.robotparser
from pathlib import Path
from urllib.parse import urlsplit

import httpx

USER_AGENT = "ViHippo-research-crawler/0.1 (thesis, HaUI)"
MIN_INTERVAL = 2.0
CACHE_DIR = Path("data/corpus_cache")

_last_hit: dict[str, float] = {}
_robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}


class Blocked(Exception):
    pass


def _cache_path(url: str) -> Path:
    return CACHE_DIR / (hashlib.sha256(url.encode()).hexdigest() + ".bin")


def _wait(host: str) -> None:
    gap = time.monotonic() - _last_hit.get(host, 0.0)
    if gap < MIN_INTERVAL:
        time.sleep(MIN_INTERVAL - gap)
    _last_hit[host] = time.monotonic()


def _raw_get(client: httpx.Client, url: str, retries: int = 3) -> httpx.Response:
    host = urlsplit(url).netloc
    for attempt in range(retries):
        _wait(host)
        try:
            resp = client.get(url)
            if resp.status_code in (429, 500, 502, 503, 504):
                raise httpx.HTTPStatusError("retryable", request=resp.request, response=resp)
            return resp
        except (httpx.TransportError, httpx.HTTPStatusError):
            if attempt == retries - 1:
                raise
            time.sleep(2 ** (attempt + 1))
    raise RuntimeError("unreachable")


def allowed(client: httpx.Client, url: str) -> bool:
    parts = urlsplit(url)
    base = f"{parts.scheme}://{parts.netloc}"
    if base not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            resp = _raw_get(client, base + "/robots.txt")
            ctype = resp.headers.get("content-type", "")
            if resp.status_code == 200 and "html" not in ctype.lower():
                rp.parse(resp.text.splitlines())
            else:
                rp.parse([])  # không có robots hợp lệ: cho phép
        except httpx.HTTPError:
            rp.parse([])
        _robots[base] = rp
    return _robots[base].can_fetch(USER_AGENT, url)


def make_client() -> httpx.Client:
    return httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=40.0, follow_redirects=True)


def fetch(client: httpx.Client, url: str) -> tuple[bytes, str]:
    """Trả (nội dung, content-type). Đọc cache nếu có. Ném Blocked nếu robots cấm."""
    path = _cache_path(url)
    meta = path.with_suffix(".ctype")
    if path.exists():
        return path.read_bytes(), (meta.read_text() if meta.exists() else "")
    if not allowed(client, url):
        raise Blocked(f"robots.txt cấm: {url}")
    resp = _raw_get(client, url)
    resp.raise_for_status()
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path.write_bytes(resp.content)
    ctype = resp.headers.get("content-type", "")
    meta.write_text(ctype)
    return resp.content, ctype
