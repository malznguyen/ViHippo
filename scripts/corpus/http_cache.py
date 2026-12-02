"""Tải có phép lịch sự: robots.txt, 1 request / 2 giây mỗi tên miền, retry backoff, cache đĩa."""
from __future__ import annotations

import hashlib
import time
import urllib.robotparser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import httpx

USER_AGENT = "ViHippo-research-crawler/0.1 (thesis, HaUI)"
MIN_INTERVAL = 2.0
CACHE_DIR = Path("data/corpus_cache")

_last_hit: dict[str, float] = {}
_robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}


class Blocked(Exception):
    pass


def school_domain(host: str) -> str:
    host = host.lower().split(":", 1)[0]
    parts = host.split(".")
    if len(parts) >= 3 and host.endswith((".edu.vn", ".udn.vn")):
        return ".".join(parts[-3:])
    if host.endswith(".chinhphu.vn"):
        return "chinhphu.vn"
    return host


def _cache_path(url: str) -> Path:
    return CACHE_DIR / (hashlib.sha256(url.encode()).hexdigest() + ".bin")


def _wait(host: str) -> None:
    host = school_domain(host)
    gap = time.monotonic() - _last_hit.get(host, 0.0)
    if gap < MIN_INTERVAL:
        time.sleep(MIN_INTERVAL - gap)
    _last_hit[host] = time.monotonic()


def _raw_get(client: httpx.Client, url: str, retries: int = 3) -> httpx.Response:
    host = urlsplit(url).netloc
    for attempt in range(retries):
        _wait(host)
        try:
            resp = client.get(url, follow_redirects=False)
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
            robots_url = base + "/robots.txt"
            for _ in range(6):
                resp = _raw_get(client, robots_url)
                if resp.status_code not in (301, 302, 303, 307, 308):
                    break
                target = urljoin(robots_url, resp.headers.get("location", ""))
                target_parts = urlsplit(target)
                if (target_parts.scheme not in ("http", "https") or not target_parts.hostname
                        or school_domain(target_parts.hostname) != school_domain(parts.hostname or "")
                        or any(term in target_parts.path.lower() for term in ("login", "signin", "captcha"))):
                    _robots[base] = None
                    return False
                robots_url = target
            else:
                _robots[base] = None
                return False
            ctype = resp.headers.get("content-type", "")
            if resp.status_code == 200 and "html" not in ctype.lower():
                rp.parse(resp.text.splitlines())
            elif resp.status_code in (404, 410):
                rp.parse([])
            else:
                _robots[base] = None
                return False
        except httpx.HTTPError:
            _robots[base] = None
            return False
        _robots[base] = rp
    return bool(_robots[base] and _robots[base].can_fetch(USER_AGENT, url))


def make_client() -> httpx.Client:
    return httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=40.0, follow_redirects=False)


def fetch(client: httpx.Client, url: str) -> tuple[bytes, str]:
    """Trả (nội dung, content-type). Đọc cache nếu có. Ném Blocked nếu robots cấm."""
    path = _cache_path(url)
    meta = path.with_suffix(".ctype")
    if path.exists():
        return path.read_bytes(), (meta.read_text() if meta.exists() else "")
    current = url
    original_host = (urlsplit(url).hostname or "").lower()
    for _ in range(6):
        if not allowed(client, current):
            raise Blocked(f"robots.txt cấm hoặc không xác minh được: {current}")
        resp = _raw_get(client, current)
        if resp.status_code not in (301, 302, 303, 307, 308):
            break
        target = urljoin(current, resp.headers.get("location", ""))
        parsed = urlsplit(target)
        if (parsed.scheme not in ("http", "https") or not parsed.hostname
                or school_domain(parsed.hostname.lower()) != school_domain(original_host)
                or any(term in parsed.path.lower() for term in ("login", "signin", "captcha"))):
            raise Blocked(f"chuyển hướng ngoài phạm vi hoặc yêu cầu đăng nhập: {target}")
        current = target
    else:
        raise Blocked(f"quá nhiều chuyển hướng: {url}")
    resp.raise_for_status()
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path.write_bytes(resp.content)
    ctype = resp.headers.get("content-type", "")
    meta.write_text(ctype)
    return resp.content, ctype


