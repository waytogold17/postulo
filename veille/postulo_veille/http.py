"""Minimal HTTPS client for the fixed, official endpoints used by the sources."""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request

ALLOWED_HOSTS = {
    "api.apprentissage.beta.gouv.fr",
    "api.francetravail.io",
    "entreprise.francetravail.fr",
}
MAX_BYTES = 5 * 1024 * 1024
TIMEOUT = 30
UA = "Postulo-veille/0.3.1 (+https://github.com/waytogold17/postulo)"


class HttpError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # never follow redirects to other hosts
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def request(method: str, url: str, *, headers: dict | None = None, data: dict | None = None) -> tuple[int, object]:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
        raise ValueError(f"host not allowed: {parsed.hostname}")
    body = urllib.parse.urlencode(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, method=method)
    req.add_header("User-Agent", UA)
    req.add_header("Accept", "application/json")
    if body is not None:
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with _opener.open(req, timeout=TIMEOUT) as res:
            raw = res.read(MAX_BYTES + 1)
            status = res.status
    except urllib.error.HTTPError as e:
        raise HttpError(e.code, e.read(300).decode("utf-8", "replace")) from None
    if len(raw) > MAX_BYTES:
        raise HttpError(0, "response too large")
    if status == 204 or not raw:
        return status, {}
    return status, json.loads(raw.decode("utf-8"))
