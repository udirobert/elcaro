"""Read-only Gmail retrieval for `elcaro gmail` — one INBOX message.

Scope and posture: interactive operator use only. The OAuth client config
comes from a Desktop-app client file the operator passes explicitly
(--client FILE); endpoints are pinned to Google's OAuth and Gmail API
hosts, the only requested scope is gmail.readonly, PKCE is auto-generated,
and the loopback flow uses an ephemeral in-memory credential — no token is
ever written to disk, nothing is sent or modified in the mailbox, and no
message ids, addresses, snippets, or raw API text leave this module.
Every failure raises GmailError with a fixed reason string.
"""

from __future__ import annotations

import base64
import binascii
import json
import re
from pathlib import Path

import httpx

from elcaro.safe_fetch import MAX_BYTES

SCOPE = "https://www.googleapis.com/auth/gmail.readonly"
MESSAGES = "https://gmail.googleapis.com/gmail/v1/users/me/messages"

_TIMEOUT = 15
_CONFIG_MAX_BYTES = 64 * 1024
_AUTH_URIS = {
    "https://accounts.google.com/o/oauth2/auth",
    "https://accounts.google.com/o/oauth2/v2/auth",
}
_TOKEN_URI = "https://oauth2.googleapis.com/token"  # noqa: S105 - endpoint URL, not a secret
_ID_RE = re.compile(r"[A-Za-z0-9_-]{1,128}")
_B64_RE = re.compile(r"[A-Za-z0-9_-]+={0,2}")


class GmailError(Exception):
    """Gmail access failed — fixed reason strings only."""


def _get_json(client: httpx.Client, url: str, params: dict, max_bytes: int) -> dict:
    """One bounded, pinned GET returning a JSON object; everything else fails."""
    try:
        with client.stream(
            "GET",
            url,
            params=params,
            headers={"Accept-Encoding": "identity", "Connection": "close"},
            follow_redirects=False,
        ) as resp:
            if resp.status_code != 200:
                raise GmailError("gmail request failed")
            encoding = (resp.headers.get("content-encoding") or "identity").lower()
            if encoding != "identity" or "content-range" in resp.headers:
                raise GmailError("gmail request failed")
            chunks: list[bytes] = []
            total = 0
            for chunk in resp.iter_bytes():
                total += len(chunk)
                if total > max_bytes:
                    raise GmailError("gmail response too large")
                chunks.append(chunk)
    except GmailError:
        raise
    except Exception:
        raise GmailError("gmail request failed") from None
    try:
        data = json.loads(b"".join(chunks))
    except Exception:
        raise GmailError("gmail response unreadable") from None
    if not isinstance(data, dict):
        raise GmailError("gmail response unreadable")
    return data


def latest_raw(client: httpx.Client) -> bytes:
    """Fetch the first listed INBOX message as RFC 822 bytes, or hold.
    (The list API documents no ordering guarantee.)"""
    result = _get_json(
        client,
        MESSAGES,
        {"labelIds": "INBOX", "maxResults": 1, "fields": "messages/id"},
        16384,
    )
    messages = result.get("messages")
    if not isinstance(messages, list) or len(messages) != 1:
        raise GmailError("no inbox message")
    message_id = messages[0].get("id") if isinstance(messages[0], dict) else None
    if not isinstance(message_id, str) or not _ID_RE.fullmatch(message_id):
        raise GmailError("gmail response unreadable")

    data = _get_json(
        client,
        f"{MESSAGES}/{message_id}",
        {"format": "raw", "fields": "raw"},
        4 * ((MAX_BYTES + 2) // 3) + 4096,
    )
    raw = data.get("raw")
    if not isinstance(raw, str) or not _B64_RE.fullmatch(raw):
        raise GmailError("gmail response unreadable")
    if "=" in raw and len(raw) % 4:
        raise GmailError("gmail response unreadable")
    try:
        body = base64.b64decode(raw + "=" * (-len(raw) % 4), altchars=b"-_", validate=True)
    except (binascii.Error, ValueError):
        raise GmailError("gmail response unreadable") from None
    if len(body) > MAX_BYTES:
        raise GmailError("message too large")
    return body


def _pinned_client_config(client_file: str) -> dict:
    """Load an operator-supplied Desktop OAuth client file and rebuild it
    with only the fields needed — pinned Google endpoints, nothing else."""
    try:
        with Path(client_file).open("rb") as f:
            raw = f.read(_CONFIG_MAX_BYTES + 1)
    except OSError:
        raise GmailError("unreadable client configuration") from None
    if len(raw) > _CONFIG_MAX_BYTES:
        raise GmailError("invalid client configuration")
    try:
        config = json.loads(raw)
    except Exception:
        raise GmailError("invalid client configuration") from None
    installed = config.get("installed") if isinstance(config, dict) else None
    if not isinstance(installed, dict):
        raise GmailError("invalid client configuration")
    client_id = installed.get("client_id")
    client_secret = installed.get("client_secret")
    auth_uri = installed.get("auth_uri")
    token_uri = installed.get("token_uri")
    if (
        not isinstance(client_id, str)
        or not client_id
        or not isinstance(client_secret, str)
        or not client_secret
        or not isinstance(auth_uri, str)
        or auth_uri not in _AUTH_URIS
        or token_uri != _TOKEN_URI
    ):
        raise GmailError("invalid client configuration")
    return {
        "installed": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": auth_uri,
            "token_uri": _TOKEN_URI,
            "redirect_uris": ["http://127.0.0.1/"],
        }
    }


def _run_flow(config: dict):
    """Interactive loopback sign-in. Localized import: the google-auth-
    oauthlib extra is optional and only needed on this command."""
    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ImportError:
        raise GmailError("gmail support not installed: uv sync --extra gmail") from None
    try:
        flow = InstalledAppFlow.from_client_config(
            config, scopes=[SCOPE], autogenerate_code_verifier=True
        )
        return flow.run_local_server(
            host="127.0.0.1",
            port=0,
            open_browser=True,
            authorization_prompt_message=None,
            timeout_seconds=180,
            access_type="online",
            include_granted_scopes="false",
            redirect_uri_trailing_slash=True,
        )
    except GmailError:
        raise
    except Exception:
        raise GmailError("gmail sign-in failed") from None


def _token_for(client_file: str) -> str:
    """Interactive sign-in returning an in-memory bearer token. The
    actually granted scopes (not the requested ones) must be exactly
    gmail.readonly — anything broader or absent is refused."""
    creds = _run_flow(_pinned_client_config(client_file))
    token = getattr(creds, "token", None)
    granted = getattr(creds, "granted_scopes", None)
    if isinstance(granted, str):
        granted = granted.split()
    if (
        not isinstance(granted, (list, tuple, set))
        or not granted
        or any(scope != SCOPE for scope in granted)
    ):
        raise GmailError("gmail sign-in failed")
    if not isinstance(token, str) or not token:
        raise GmailError("gmail sign-in failed")
    return token


def fetch_latest(client_file: str) -> bytes:
    """Sign in interactively and return the first listed INBOX message bytes.
    No credentials or tokens are persisted anywhere."""
    token = _token_for(client_file)
    try:
        with httpx.Client(
            timeout=_TIMEOUT,
            trust_env=False,
            follow_redirects=False,
            headers={"Authorization": f"Bearer {token}"},
            limits=httpx.Limits(max_keepalive_connections=0),
        ) as client:
            return latest_raw(client)
    except GmailError:
        raise
    except Exception:
        raise GmailError("gmail request failed") from None
