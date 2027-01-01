"""robots.txt enforcement for the public scan-url surface.

A hosted fetch endpoint is a crawling service whether it wants to be or
not — the honest posture is to respect robots.txt like any well-behaved
crawler. The robots file itself is fetched through the same SSRF-guarded
machinery as the target page. Results cache in-process by origin for a
bounded time; the miner is stateless across restarts, which bounds the
cache naturally.

Fail-open vs fail-closed: if robots.txt cannot be fetched (timeout, 404,
unparseable), the fetch proceeds — the crawler convention is that absent
robots means no restrictions. If the fetch itself is impossible, the scan
never happens either, so there is no bypass path.
"""

from __future__ import annotations

import time
import urllib.robotparser
from urllib.parse import urlparse

# Matches the token the retrieval path actually sends
# (elcaro/safe_fetch.py _UA) — robots rules are keyed on the agent that
# fetches, so the check must speak as the same agent.
USER_AGENT = "elcaro-safe-fetch"
_CACHE_TTL_S = 3600.0
# origin -> (expires_at, robotparser instance or None for unrestricted)
_cache: dict[str, tuple[float, urllib.robotparser.RobotFileParser | None]] = {}


def robots_allows(url: str, fetch_text) -> bool:
    """Return whether USER_AGENT may fetch url per the origin's robots.txt.

    ``fetch_text`` is the SSRF-guarded retrieval callable (usually
    elcaro.safe_fetch._fetch_text) — injected so tests can supply fixture
    content and so this module never builds its own network path.
    """
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        return False
    origin = f"{parsed.scheme}://{parsed.netloc}"

    now = time.monotonic()
    cached = _cache.get(origin)
    if cached and cached[0] > now:
        parser = cached[1]
    else:
        parser = _load(origin, fetch_text)
        _cache[origin] = (now + _CACHE_TTL_S, parser)

    if parser is None:
        return True  # no robots.txt — convention says unrestricted
    return parser.can_fetch(USER_AGENT, url)


def _load(origin: str, fetch_text) -> urllib.robotparser.RobotFileParser | None:
    robots_url = f"{origin}/robots.txt"
    try:
        fetched = fetch_text(robots_url)
    except Exception:
        return None
    # FetchedText carries .text; error envelopes are dicts — treat as absent
    # (unreachable origin — the scan fetch will fail the same way, so there
    # is no bypass path).
    if isinstance(fetched, dict):
        return None
    body = getattr(fetched, "text", "")
    status = getattr(fetched, "status", 200)
    if status in (401, 403) or status >= 500:
        # Crawler convention: auth-required or server-error robots means the
        # origin's wishes are unknown — stay out rather than assume consent.
        return _DenyAll()
    if status >= 400 or not body.strip():
        return None  # 404/410 — no robots file, no restrictions
    parser = urllib.robotparser.RobotFileParser()
    parser.parse(body.splitlines())
    return parser


class _DenyAll:
    def can_fetch(self, agent: str, url: str) -> bool:  # noqa: ARG002
        return False


def _clear_cache() -> None:
    """Test hook — the cache is process-global by design."""
    _cache.clear()
