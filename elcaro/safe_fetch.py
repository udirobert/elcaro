"""safe_fetch — retrieve a URL and scan it BEFORE the text enters agent context.

The enforcement shape missing from scan-after-the-fact integrations: the
fetch, extraction, and scan all happen inside this module, and the only
content that comes out is the engine's ``safe_content`` plus a metadata-only
verdict (core/agent_view.py). Raw HTML never appears in the output, so a
caller that wires its web retrieval through here cannot leak unscanned
markup into the model's transcript.

    from elcaro.safe_fetch import safe_fetch

    result = safe_fetch("https://example.com/page")
    if result["action"] == "allow":
        text = result["safe_content"]      # cleared extracted text
    else:
        route_to_review(result)            # nothing actionable reached the agent

Failure posture is fail-closed: fetch errors, scan errors, oversize pages,
encoded bodies, partial responses, and non-text responses all return a
held() envelope with NO content — never a best-effort passthrough and never
a scanned prefix.

CLI:  python -m elcaro.safe_fetch <url>   (or: elcaro fetch <url>)

SSRF posture: http(s) only, any userinfo rejected, every redirect hop
re-validated. The destination host is pinned to a resolved IP that was
validated before the request — each hop resolves DNS exactly once and
connects to the validated address. The original hostname still drives TLS
(SNI + verification, HTTPS only) and the Host header. All resolved
addresses must be globally routable unicast — private, loopback,
link-local, multicast, reserved, unspecified, and IPv4-mapped forms are
refused.
"""

from __future__ import annotations

import ipaddress
import json
import re
import socket
import sys
from dataclasses import dataclass
from html.parser import HTMLParser
from typing import Any

import httpx

from core import ContentType, IpiDetectionEngine
from core.agent_view import held, scan_text
from core.semantic_triage import semantic_triage

MAX_BYTES = 2_000_000
MAX_CHARS = 200_000
MAX_REDIRECTS = 3
TIMEOUT_S = 15.0

_UA = "elcaro-safe-fetch/1.0 (+https://elcaro.trustfall.xyz)"

_TEXT_TYPES = {"application/json", "application/xml", "application/xhtml+xml"}


class FetchError(Exception):
    """A fetch/validation failure — becomes a held() review_required result.

    The message is a fixed reason string; attacker-controlled data (hosts,
    locations, content types, exception text) is never embedded.
    """


# ── SSRF guard ────────────────────────────────────────────────────────────────


def _is_public_ip(ip: str) -> bool:
    """Globally routable unicast only. IPv4-mapped IPv6 forms
    (::ffff:8.8.8.8) are refused outright — never mapped and compared."""
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return False
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
        return False
    return addr.is_global and not (addr.is_multicast or addr.is_reserved or addr.is_unspecified)


def _bad_url_chars(url: str) -> bool:
    return any(ord(c) < 0x20 or c in " \\" for c in url)


def _parse_url(url: str) -> httpx.URL:
    """Canonical-parse a raw URL into an httpx.URL, rejecting everything the
    pinned-request path cannot safely carry."""
    if _bad_url_chars(url):
        raise FetchError("invalid URL")
    try:
        parsed = httpx.URL(url)
    except httpx.InvalidURL:
        raise FetchError("invalid URL") from None
    if parsed.scheme not in ("http", "https") or not parsed.host:
        raise FetchError("invalid URL")
    # No userinfo of any kind — including an empty `user@` / `@host` form.
    authority = url.split("://", 1)[1].split("/", 1)[0].split("?", 1)[0]
    if "@" in authority or "%" in parsed.host:  # '%' in host → IPv6 zone id
        raise FetchError("invalid URL")
    try:
        _ = parsed.port  # malformed ports raise here
    except httpx.InvalidURL:
        raise FetchError("invalid URL") from None
    return parsed


def _resolve_ip(host: str) -> str:
    """Resolve host once and return a validated public IP to pin the request
    to. Every resolved address must be public; a single private result
    refuses the whole lookup."""
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass  # a hostname — resolve it
    else:
        if _is_public_ip(host):
            return host
        raise FetchError("non-public address")
    try:
        infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
    except (socket.gaierror, UnicodeError):
        raise FetchError("unresolvable host") from None
    addrs = [i[4][0] for i in infos]
    if not addrs or not all(_is_public_ip(a) for a in addrs):
        raise FetchError("non-public address")
    return addrs[0]


def validate_url(url: str, *, allow_private: bool = False) -> str:
    """Reject anything but a plain public http(s) URL. Returns the clean URL."""
    parsed = _parse_url(url)
    if allow_private:
        return url
    _resolve_ip(parsed.host)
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
    anything else — binary, non-UTF-8, or unexpected content is not readable
    text and is never passed through on a best-effort basis."""
    ctype = content_type.split(";")[0].strip().lower()
    if (
        ctype in ("text/html", "application/xhtml+xml")
        or ctype.startswith("text/")
        or ctype in _TEXT_TYPES
    ):
        try:
            decoded = body.decode("utf-8", errors="strict")
        except UnicodeDecodeError:
            raise FetchError("unreadable content") from None
        if ctype in ("text/html", "application/xhtml+xml"):
            parser = _TextExtractor()
            try:
                parser.feed(decoded)
                parser.close()
            except Exception:
                raise FetchError("unreadable content") from None
            return parser.text(), "html"
        return decoded, "text"
    raise FetchError("unreadable content")


@dataclass
class FetchedText:
    """Internal result of the fetch+extract stage: raw readable text plus
    metadata. Never returned to callers of the public boundary functions."""

    text: str
    kind: str
    status: int


# ── The retrieval boundary ────────────────────────────────────────────────────


def _fetch_hop(
    client: httpx.Client, logical: httpx.URL, allow_private: bool, max_bytes: int
) -> dict[str, Any]:
    """One validated, IP-pinned request. Returns a small dict of response
    facts or raises FetchError; never reflects URLs or headers back."""
    if allow_private:
        destination = logical
        headers: dict[str, str] = {}
        extensions: dict[str, str] = {}
    else:
        pinned_ip = _resolve_ip(logical.host)
        destination = logical.copy_with(host=pinned_ip)
        headers = {
            "Host": logical.netloc.decode("ascii"),
            "Connection": "close",
            "Accept-Encoding": "identity",
            "User-Agent": _UA,
        }
        extensions = {"sni_hostname": logical.raw_host.decode("ascii")}
    try:
        with client.stream(
            "GET",
            destination,
            follow_redirects=False,
            headers=headers,
            extensions=extensions,
        ) as resp:
            status = resp.status_code
            is_redirect = resp.is_redirect
            location = resp.headers.get("location")
            content_type = resp.headers.get("content-type", "")
            encoded = bool(
                resp.headers.get("content-encoding", "").strip().lower() not in ("", "identity")
            )
            partial = bool(resp.headers.get("content-range")) or status == 206
            body = b""
            oversize = False
            if status == 200 and not is_redirect and not encoded:
                # Bounded read: check the cap BEFORE each append so the body
                # never exists in memory past max_bytes, and a prefix is
                # never kept for scanning.
                chunks: list[bytes] = []
                total = 0
                for chunk in resp.iter_bytes(65536):
                    if total + len(chunk) > max_bytes:
                        oversize = True
                        break
                    chunks.append(chunk)
                    total += len(chunk)
                body = b"".join(chunks)
    except FetchError:
        raise
    except Exception:
        raise FetchError("fetch failed") from None
    return {
        "status": status,
        "is_redirect": is_redirect,
        "location": location,
        "content_type": content_type,
        "encoded": encoded,
        "partial": partial,
        "body": body,
        "oversize": oversize,
    }


def _fetch_text(
    url: str,
    *,
    client: httpx.Client | None = None,
    allow_private: bool = False,
    max_bytes: int = MAX_BYTES,
) -> FetchedText | dict[str, Any]:
    """Fetch and extract readable text, or return a held() error envelope.

    Shared retrieval core for safe_fetch and triage_fetch. On success returns
    FetchedText (raw extracted text — internal use only); on any failure
    returns the same fail-closed held() dict safe_fetch has always produced.
    """
    owns_client = client is None
    try:
        if allow_private and client is None:
            return held("review_required", "invalid configuration")
        client = client or httpx.Client(
            timeout=TIMEOUT_S,
            trust_env=False,
            follow_redirects=False,
            limits=httpx.Limits(max_keepalive_connections=0),
        )
        logical = _parse_url(url)
        hop: dict[str, Any] = {}
        for _ in range(MAX_REDIRECTS + 1):
            try:
                hop = _fetch_hop(client, logical, allow_private, max_bytes)
            except FetchError as e:
                reason = str(e)
                return held(
                    "scan_error" if reason == "fetch failed" else "review_required",
                    reason,
                )
            finally:
                if owns_client:
                    client.cookies.clear()
            if hop["is_redirect"]:
                location = hop["location"]
                # Reject empty/malformed locations and any userinfo (incl.
                # `@host`) in the raw redirect before normalization.
                if (
                    not location
                    or _bad_url_chars(location)
                    or re.match(r"^(?:https?:)?//[^/?#]*@", location, re.I)
                ):
                    return held("scan_error", "malformed redirect")
                try:
                    joined = logical.join(location)
                except Exception:
                    return held("scan_error", "malformed redirect")
                try:
                    logical = _parse_url(str(joined))
                except FetchError:
                    return held("scan_error", "malformed redirect")
                continue
            break
        else:
            return held("scan_error", "too many redirects")

        if hop["partial"]:
            return held("review_required", "partial content refused")
        if hop["status"] != 200:
            return held("review_required", "unexpected status")
        if hop["encoded"]:
            return held("review_required", "encoded content refused")
        if hop["oversize"]:
            return held("review_required", "response too large", truncated=True)
        try:
            text, kind = extract_text(hop["body"], hop["content_type"])
        except FetchError as e:
            return held("review_required", str(e))
        if not text.strip():
            return held("review_required", "no readable text")
        return FetchedText(text=text, kind=kind, status=hop["status"])
    except FetchError as e:
        return held("review_required", str(e))
    except Exception:
        return held("scan_error", "fetch failed")
    finally:
        if owns_client and client is not None:
            client.close()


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
    agent view. The raw response body never leaves this function, and no
    URL, host, header, or exception text is reflected into the result.

    allow_private skips the SSRF guard for tests that inject a fixture
    transport — it requires an explicit client and is not reachable from
    the CLI or the MCP tool.
    """
    extracted = _fetch_text(
        url,
        client=client,
        allow_private=allow_private,
        max_bytes=max_bytes,
    )
    if isinstance(extracted, dict):
        return extracted
    view = scan_text(extracted.text, ContentType.WEBPAGE, engine=engine, max_chars=max_chars)
    # Safe extraction metadata only — the fetched URL, redirect target,
    # and response headers are never reported back.
    view.setdefault("truncated", False)
    view.update(
        {
            "http_status": extracted.status,
            "extraction": extracted.kind,
            "chars": len(extracted.text),
        }
    )
    return view


def triage_fetch(
    url: str,
    *,
    provider=None,
    client: httpx.Client | None = None,
    allow_private: bool = False,
    max_bytes: int = MAX_BYTES,
    max_summary_chars: int = 700,
    allow_provider_exposure: bool = False,
) -> dict[str, Any]:
    """Fetch url and run isolated semantic triage inside the retrieval
    boundary. Raw page text never enters the caller's context. When a
    provider is configured and allow_provider_exposure is true,
    semantic_triage sends only a bounded, redacted copy upstream; this
    function returns only the triage verdict (bounded summary, review, or
    quarantine). Without that explicit permission the deterministic hold
    stands and no provider input is prepared. Fetch failures degrade to the
    same fail-closed held() envelope as safe_fetch."""
    extracted = _fetch_text(
        url,
        client=client,
        allow_private=allow_private,
        max_bytes=max_bytes,
    )
    if isinstance(extracted, dict):
        return extracted
    result = semantic_triage(
        extracted.text,
        ContentType.WEBPAGE,
        max_summary_chars=max_summary_chars,
        provider=provider,
        allow_provider_exposure=allow_provider_exposure,
    )
    result.update(
        {
            "http_status": extracted.status,
            "extraction": extracted.kind,
            "chars": len(extracted.text),
        }
    )
    return result


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: python -m elcaro.safe_fetch <url>", file=sys.stderr)
        return 2
    result = safe_fetch(argv[1])
    print(json.dumps(result, indent=2))
    return 0 if result.get("action") == "allow" else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
