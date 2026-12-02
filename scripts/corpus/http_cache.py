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


# ---- Bổ sung chứng chỉ trung gian còn thiếu (AIA), không bao giờ verify=False ----------------------------------
_host_clients: dict[str, httpx.Client] = {}
CA_DIR = Path("data/corpus_cache/ca")


def _leaf_der(host: str, port: int = 443) -> bytes:
    """Chỉ để đọc chứng chỉ máy chủ (dữ liệu công khai); nội dung trang luôn được tải qua kết nối đã xác minh."""
    import socket
    import ssl

    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    with socket.create_connection((host, port), timeout=20) as sock, ctx.wrap_socket(sock, server_hostname=host) as s:
        return s.getpeercert(binary_form=True)


def _aia_issuers(cert) -> list[str]:
    from cryptography import x509
    from cryptography.x509.oid import AuthorityInformationAccessOID, ExtensionOID

    try:
        aia = cert.extensions.get_extension_for_oid(ExtensionOID.AUTHORITY_INFORMATION_ACCESS).value
    except x509.ExtensionNotFound:
        return []
    return [d.access_location.value for d in aia if d.access_method == AuthorityInformationAccessOID.CA_ISSUERS]


def client_with_intermediates(host: str) -> httpx.Client | None:
    """Tạo client có thêm chứng chỉ trung gian lấy qua AIA; None nếu không dựng được chuỗi hợp lệ."""
    import ssl

    import certifi
    from cryptography import x509
    from cryptography.hazmat.primitives.serialization import Encoding

    if host in _host_clients:
        return _host_clients[host]
    pems: list[bytes] = []
    try:
        cert = x509.load_der_x509_certificate(_leaf_der(host))
        for _ in range(3):
            urls = _aia_issuers(cert)
            if not urls:
                break
            raw = httpx.get(urls[0], timeout=20, headers={"User-Agent": USER_AGENT}).content
            cert = (x509.load_pem_x509_certificate(raw) if raw.startswith(b"-----")
                    else x509.load_der_x509_certificate(raw))
            pems.append(cert.public_bytes(Encoding.PEM))
        if not pems:
            return None
        CA_DIR.mkdir(parents=True, exist_ok=True)
        (CA_DIR / f"{host}.pem").write_bytes(b"".join(pems))
        ctx = ssl.create_default_context(cafile=certifi.where())
        ctx.load_verify_locations(cadata=b"".join(pems).decode())
        client = httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=40.0, follow_redirects=True, verify=ctx)
        client.get(f"https://{host}/", timeout=30)  # chuỗi phải xác minh được, nếu không sẽ ném lỗi
    except Exception:  # noqa: BLE001
        _host_clients[host] = None  # type: ignore[assignment]
        return None
    _host_clients[host] = client
    return client


_orig_fetch = fetch


def fetch(client: httpx.Client, url: str) -> tuple[bytes, str]:
    host = urlsplit(url).netloc
    if host in _host_clients and _host_clients[host] is not None:
        return _orig_fetch(_host_clients[host], url)
    try:
        return _orig_fetch(client, url)
    except httpx.ConnectError as exc:
        if "CERTIFICATE_VERIFY_FAILED" not in str(exc):
            raise
        alt = client_with_intermediates(host)
        if alt is None:
            raise
        _robots.pop(f"https://{host}", None)
        return _orig_fetch(alt, url)
