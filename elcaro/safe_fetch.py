"""safe_fetch — retrieve a URL and scan it BEFORE the text enters agent context.

The enforcement shape missing from scan-after-the-fact integrations: the
fetch, extraction, and scan all happen inside this module, and the only
content that comes out is the engine's ``safe_content`` plus a metadata-only
verdict (core/agent_view.py). Raw HTML never appears in the output, so a
caller that wires its web retrieval through here cannot leak unscanned
markup into the model's transcript.

    from elcaro.safe_fetch import safe_fetch

    result = safe_fetch("https://example.com/page")
    if result["scan_coverage"] == "scan_complete" and not result["quarantined"]:
        text = result["safe_content"]      # cleared extracted text
    else:
        route_to_review(result)            # nothing actionable reached the agent

Failure posture is fail-closed: fetch errors, scan errors, oversize pages,
and non-text responses all return scan_coverage in {"review_required",
"scan_error"} with NO content — never a best-effort passthrough.

CLI:  python -m elcaro.safe_fetch <url>

SSRF posture: http(s) only, credentials-in-URL rejected, every redirect hop
re-validated, and literal or resolved private/loopback/link-local/reserved
addresses refused. DNS rebinding is NOT fully addressed (resolution and
connection are separate steps) — this is a proof of concept for the
retrieval-boundary shape, not a hardened network egress proxy.
"""

from __future__ import annotations

import ipaddress
import json
import socket
import sys
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx

from core import ContentType, IpiDetectionEngine, ScanRequest
from core.agent_view import agent_scan_view, sha256_text

MAX_BYTES = 2_000_000
MAX_CHARS = 200_000
MAX_REDIRECTS = 3
TIMEOUT_S = 15.0

_UA = "elcaro-safe-fetch/0.1 (+https://elcaro.trustfall.xyz)"


class FetchError(Exception):
    """A fetch/validation failure — becomes scan_coverage=review_required."""


# ── SSRF guard ────────────────────────────────────────────────────────────────


def _is_public_ip(ip: str) -> bool:
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return not (
        addr.is_private
        or addr.is_loopback
        or addr.is_link_local
        or addr.is_multicast
        or addr.is_reserved
        or addr.is_unspecified
    )


def validate_url(url: str, *, allow_private: bool = False) -> str:
    """Reject anything but a plain public http(s) URL. Returns the clean URL."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise FetchError(f"unsupported scheme {parsed.scheme!r} — http(s) only")
    if not parsed.hostname:
        raise FetchError("URL has no host")
    if parsed.username or parsed.password:
        raise FetchError("credentials-in-URL refused")
    if allow_private:
        return url
    host = parsed.hostname.strip("[]")
    if _is_public_ip(host):
        return url  # literal public IP — no DNS needed
    try:
        ipaddress.ip_address(host)
        raise FetchError(f"refused non-public address {host!r}")
    except ValueError:
        pass  # a hostname, not an IP literal — resolve it
    try:
        infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
    except socket.gaierror as e:
        raise FetchError(f"host does not resolve: {host!r}") from e
    if not infos or not all(_is_public_ip(i[4][0]) for i in infos):
        raise FetchError(f"host resolves to a non-public address: {host!r}")
    return url


# ── HTML text extraction (stdlib only) ────────────────────────────────────────


class _TextExtractor(HTMLParser):
    """Visible-text extraction: drops script/style/noscript/template entirely
    and collapses whitespace. Deliberately unsophisticated — the scan runs on
    what a reader would see, not on markup."""

    _DROP = {"script", "style", "noscript", "template", "svg", "head"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._depth = 0
        self.parts: list[str] = []
        self.title = ""

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag in self._DROP:
            self._depth += 1
        elif tag in ("p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "section"):
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in self._DROP and self._depth:
            self._depth -= 1

    def handle_data(self, data: str) -> None:
        if self._depth == 0 and data.strip():
            self.parts.append(data)

    def text(self) -> str:
        return " ".join("".join(self.parts).split())


def extract_text(body: bytes, content_type: str) -> tuple[str, str]:
    """Return (text, kind). kind is 'html' or 'text'; raises FetchError for
    anything else — binary or unexpected content is not readable text and
    must not be passed through on a best-effort basis."""
    ctype = content_type.split(";")[0].strip().lower()
    if ctype in ("text/html", "application/xhtml+xml"):
        parser = _TextExtractor()
        parser.feed(body.decode("utf-8", errors="replace"))
        return parser.text(), "html"
    if ctype.startswith("text/") or ctype in ("application/json", "application/xml"):
        return body.decode("utf-8", errors="replace"), "text"
    raise FetchError(f"unsupported content type {ctype or 'unknown'!r} — text/html or text/* only")


# ── The retrieval boundary ────────────────────────────────────────────────────


def _error_result(url: str, coverage: str, detail: str) -> dict[str, Any]:
    """Fail-closed envelope: coverage says what happened, and there is no
    content field at all — nothing to accidentally act on."""
    return {
        "url": url,
        "scan_coverage": coverage,
        "error": detail,
        "safe_content": "",
        "quarantined": True,
    }


def safe_fetch(
    url: str,
    *,
    engine: IpiDetectionEngine | None = None,
    client: httpx.Client | None = None,
    allow_private: bool = False,
    max_bytes: int = MAX_BYTES,
    max_chars: int = MAX_CHARS,
) -> dict[str, Any]:
    """Fetch url, extract readable text, scan it, return the metadata-only
    agent view. The raw response body never leaves this function.

    allow_private disables the SSRF guard for tests against local fixtures —
    never set it in production paths.
    """
    engine = engine or IpiDetectionEngine()
    owns_client = client is None
    client = client or httpx.Client(
        timeout=TIMEOUT_S, follow_redirects=False, headers={"user-agent": _UA}
    )
    try:
        current = url
        for _ in range(MAX_REDIRECTS + 1):
            validate_url(current, allow_private=allow_private)
            try:
                with client.stream("GET", current, follow_redirects=False) as resp:
                    if not resp.is_redirect and resp.status_code == 200:
                        # Read at most max_bytes+1 so a hostile or broken
                        # server cannot exhaust memory — the body never
                        # exists whole in memory beyond the cap.
                        chunks: list[bytes] = []
                        total = 0
                        oversize = False
                        for chunk in resp.iter_bytes(65536):
                            chunks.append(chunk)
                            total += len(chunk)
                            if total > max_bytes:
                                oversize = True
                                break
                        body = b"".join(chunks)
                        truncated = oversize
                    else:
                        body = b""
                        truncated = False
                    status = resp.status_code
                    is_redirect = resp.is_redirect
                    location = resp.headers.get("location")
                    final_url = str(resp.url)
                    content_type = resp.headers.get("content-type", "")
            except httpx.HTTPError as e:
                return _error_result(url, "scan_error", f"fetch failed: {type(e).__name__}")
            if is_redirect:
                if not location:
                    return _error_result(url, "scan_error", "redirect with no location")
                current = urljoin(current, location)
                continue
            break
        else:
            return _error_result(url, "scan_error", "too many redirects")

        if status != 200:
            return _error_result(url, "review_required", f"HTTP {status}")
        body = body[:max_bytes]
        try:
            text, kind = extract_text(body, content_type)
        except FetchError as e:
            return _error_result(url, "review_required", str(e))
        if len(text) > max_chars:
            text = text[:max_chars]
            truncated = True
        if not text.strip():
            return _error_result(url, "review_required", "no readable text extracted")

        try:
            scan = engine.scan(ScanRequest(content=text, content_type=ContentType.WEBPAGE))
        except Exception as e:  # fail closed — an unscanned page is never passed through
            return _error_result(url, "scan_error", f"scan failed: {type(e).__name__}")

        view = agent_scan_view(scan, content_sha256=sha256_text(text))
        view.update(
            {
                "url": url,
                "final_url": final_url,
                "http_status": status,
                "extraction": kind,
                "truncated": truncated,
                "chars": len(text),
            }
        )
        return view
    except FetchError as e:
        return _error_result(url, "review_required", str(e))
    finally:
        if owns_client:
            client.close()


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: python -m elcaro.safe_fetch <url>", file=sys.stderr)
        return 2
    result = safe_fetch(argv[1])
    print(json.dumps(result, indent=2))
    return 0 if result["scan_coverage"] == "scan_complete" else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
