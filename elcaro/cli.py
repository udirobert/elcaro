"""Elcaro Guard CLI — the local, opt-in prompt-injection boundary.

    elcaro scan [FILE|-] [--type TYPE] [--eml] [--include-content] [--record]
    elcaro fetch URL [--record]
    elcaro gmail --client FILE [--include-content] [--record]
    elcaro dashboard [--open]
    elcaro status
    elcaro history [--limit N]

`scan` is fully local; `gmail` and `fetch` are the only commands that
touch the network (Google's OAuth/Gmail endpoints and the requested URL
respectively). `dashboard` always writes a fresh static snapshot.
Everything here is local and explicit: the rules-only engine
(core.agent_view.local_engine) does all scanning, nothing is sent to a
hosted scanner, and nothing is written unless --record is passed. Output is
JSON on stdout — safe_content only when asked for (--include-content on
scan; included by default on fetch) and, for held or quarantined items,
only the trusted quarantine notice ever appears.

Exit codes: 0 allow / status / history, 1 held (review/quarantine), 2 usage,
3 scan_error.
"""

from __future__ import annotations

import argparse
import email
import email.policy
import json
import sys
from email.parser import BytesParser
from typing import Any, BinaryIO

from core.agent_view import held, scan_text
from core.schemas import ContentType
from elcaro import dashboard as guard_dashboard
from elcaro import gmail as guard_gmail
from elcaro import history as guard_history
from elcaro.safe_fetch import MAX_BYTES, extract_text, safe_fetch

_SCAN_TYPES = [
    "document",
    "email",
    "webpage",
    "search_result",
    "code",
    "chat_message",
    "agent_output",
]

_TEXT_PART_TYPES = ("text/plain", "text/html")
_TRANSFER_ENCODINGS = ("7bit", "8bit", "base64", "quoted-printable")


class InputError(Exception):
    """Input could not be read or decoded — fixed reason strings only."""

    def __init__(self, reason: str, *, truncated: bool = False) -> None:
        super().__init__(reason)
        self.truncated = truncated


def _read_bounded(stream: BinaryIO) -> bytes:
    raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise InputError("input too large", truncated=True)
    return raw


def _read_input(arg: str | None) -> bytes:
    if arg in (None, "-"):
        return _read_bounded(sys.stdin.buffer)
    try:
        with open(arg, "rb") as f:
            return _read_bounded(f)
    except InputError:
        raise
    except OSError:
        raise InputError("unreadable input") from None


def _decode(raw: bytes) -> str:
    try:
        return raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        raise InputError("unreadable input") from None


def _header(msg: email.message.EmailMessage, name: str) -> str:
    """One decoded header value; duplicates or defects hold the item."""
    values = msg.get_all(name, [])
    if len(values) > 1 or any(getattr(v, "defects", ()) for v in values):
        raise InputError("unreadable input")
    if not values:
        return ""
    try:
        return str(values[0])
    except Exception:
        raise InputError("unreadable input") from None


def _eml_text(raw: bytes) -> str:
    """Reduce one exported message to scannable text: decoded Subject and
    From plus every supported decoded body part. Anything else — filenames,
    attachments, nested messages, unsupported MIME parts or transfer
    encodings, decoding defects, empty bodies — holds the whole item."""
    try:
        msg = BytesParser(policy=email.policy.default).parsebytes(raw)
    except Exception:
        raise InputError("unreadable input") from None
    if msg.defects:
        raise InputError("unreadable input")

    subject = _header(msg, "subject")
    sender = _header(msg, "from")

    bodies: list[str] = []
    for part in msg.walk():
        if part.defects:
            raise InputError("unreadable input")
        if (
            part.get_filename() is not None
            or part.get_content_disposition() not in (None, "inline")
            or part.get_content_maintype() == "message"
        ):
            raise InputError("unsupported content")
        if part.is_multipart():
            if part.get_content_type() != "multipart/alternative":
                raise InputError("unsupported content")
            continue
        kind = part.get_content_type()
        if kind not in _TEXT_PART_TYPES:
            raise InputError("unsupported content")
        encoding = str(part.get("Content-Transfer-Encoding", "7bit")).strip().lower()
        if encoding not in _TRANSFER_ENCODINGS:
            raise InputError("unsupported content")
        try:
            payload = part.get_content(errors="strict")
        except Exception:
            raise InputError("unreadable input") from None
        if part.defects or not isinstance(payload, str):
            raise InputError("unreadable input")
        if kind == "text/html":
            try:
                payload, _ = extract_text(payload.encode("utf-8"), "text/html")
            except Exception:
                raise InputError("unreadable input") from None
        if not payload.strip():
            raise InputError("no readable text")
        bodies.append(payload)

    if not bodies:
        raise InputError("no readable text")
    return f"Subject: {subject}\nFrom: {sender}\n\n" + "\n\n".join(bodies)


def _emit(result: dict[str, Any], *, include_content: bool) -> None:
    out = dict(result)
    if not include_content:
        out.pop("safe_content", None)
    print(json.dumps(out, indent=2, sort_keys=True))


def _exit_for(result: dict[str, Any]) -> int:
    if result.get("scan_coverage") == "scan_error":
        return 3
    return 0 if result.get("action") == "allow" else 1


def _record(record_flag: bool, source: ContentType, result: dict[str, Any]) -> None:
    if not record_flag:
        return
    try:
        guard_history.record(source, result)
    except guard_history.HistoryError as e:
        print(f"elcaro: recording failed: {e}", file=sys.stderr)


def _cmd_scan(args: argparse.Namespace) -> int:
    content_type = ContentType.EMAIL if args.eml else ContentType(args.type)
    try:
        raw = _read_input(args.file)
        text = _eml_text(raw) if args.eml else _decode(raw)
    except InputError as e:
        result = held("review_required", str(e), truncated=e.truncated)
        _record(args.record, content_type, result)
        _emit(result, include_content=args.include_content)
        return 1
    result = scan_text(text, content_type)
    _record(args.record, content_type, result)
    _emit(result, include_content=args.include_content)
    return _exit_for(result)


def _cmd_fetch(args: argparse.Namespace) -> int:
    result = safe_fetch(args.url)
    _record(args.record, ContentType.WEBPAGE, result)
    _emit(result, include_content=True)
    return _exit_for(result)


def _cmd_gmail(args: argparse.Namespace) -> int:
    """Interactive, read-only: first listed INBOX message through the
    same .eml strictness + scan pipeline. No tokens/credentials persist."""
    source = ContentType.EMAIL
    try:
        text = _eml_text(guard_gmail.fetch_latest(args.client))
    except (guard_gmail.GmailError, InputError) as e:
        result = held("review_required", str(e), truncated=getattr(e, "truncated", False))
    else:
        result = scan_text(text, source)
    _record(args.record, source, result)
    _emit(result, include_content=args.include_content)
    return _exit_for(result)


def _cmd_dashboard(args: argparse.Namespace) -> int:
    """Write a fresh static HTML snapshot of the opt-in history; prints
    the generated file's path as JSON. No server, no live view."""
    try:
        path = guard_dashboard.write_snapshot(open_page=args.open)
    except guard_history.HistoryError as e:
        print(f"elcaro: dashboard failed: {e}", file=sys.stderr)
        _emit(held("scan_error", "dashboard failed"), include_content=False)
        return 3
    print(json.dumps({"dashboard": str(path)}))
    return 0


def _cmd_status(_args: argparse.Namespace) -> int:
    try:
        counts = guard_history.counts_by_action()
    except guard_history.HistoryError as e:
        print(f"elcaro: history unavailable: {e}", file=sys.stderr)
        _emit(held("scan_error", "history unavailable"), include_content=False)
        return 3
    print(
        json.dumps(
            {
                "engine": "local-rules",
                "policy": "strict",
                "scope": "explicit-invocations-only",
                "history": "opt-in",
                "counts": counts,
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


def _limit(value: str) -> int:
    try:
        n = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("limit must be an integer") from None
    if not 1 <= n <= 100:
        raise argparse.ArgumentTypeError("limit must be between 1 and 100")
    return n


def _cmd_history(args: argparse.Namespace) -> int:
    try:
        events = guard_history.read_events(args.limit)
    except guard_history.HistoryError as e:
        print(f"elcaro: history unavailable: {e}", file=sys.stderr)
        _emit(held("scan_error", "history unavailable"), include_content=False)
        return 3
    print(json.dumps(events, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="elcaro",
        description="Elcaro Guard — local prompt-injection scanning for retrieved content.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    scan = sub.add_parser("scan", help="Scan text from a file or stdin (default).")
    scan.add_argument("file", nargs="?", default="-", help="Input file, or '-' for stdin.")
    type_group = scan.add_mutually_exclusive_group()
    type_group.add_argument("--type", choices=_SCAN_TYPES, default="document")
    type_group.add_argument(
        "--eml",
        action="store_true",
        help="Parse the input as one exported .eml message (type: email).",
    )
    scan.add_argument(
        "--include-content",
        action="store_true",
        help="Include safe_content in the output (withheld for held items).",
    )
    scan.add_argument(
        "--record",
        action="store_true",
        help="Append this event to the opt-in local history log.",
    )
    scan.set_defaults(func=_cmd_scan)

    fetch = sub.add_parser("fetch", help="Fetch a public URL through the scan boundary.")
    fetch.add_argument("url", help="Public http(s) URL to retrieve and scan.")
    fetch.add_argument(
        "--record",
        action="store_true",
        help="Append this event to the opt-in local history log.",
    )
    fetch.set_defaults(func=_cmd_fetch)

    gmail = sub.add_parser(
        "gmail",
        help="Scan the first listed INBOX message via read-only Gmail "
        "sign-in (interactive; requires the 'gmail' extra).",
    )
    gmail.add_argument(
        "--client",
        required=True,
        help="Path to your Google Desktop OAuth client JSON (read only).",
    )
    gmail.add_argument(
        "--include-content",
        action="store_true",
        help="Include safe_content in the output (withheld for held items).",
    )
    gmail.add_argument(
        "--record",
        action="store_true",
        help="Append this event to the opt-in local history log.",
    )
    gmail.set_defaults(func=_cmd_gmail)

    dash = sub.add_parser(
        "dashboard",
        help="Write a static, offline HTML snapshot of opt-in history.",
    )
    dash.add_argument(
        "--open",
        action="store_true",
        help="Open the snapshot in the system browser after writing it.",
    )
    dash.set_defaults(func=_cmd_dashboard)

    status = sub.add_parser("status", help="Show engine and recorded-event status.")
    status.set_defaults(func=_cmd_status)

    hist = sub.add_parser("history", help="Show recent recorded events (opt-in only).")
    hist.add_argument("--limit", type=_limit, default=20, help="1..100 (default 20).")
    hist.set_defaults(func=_cmd_history)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except KeyboardInterrupt:
        return 2
    except Exception:  # never leak a traceback or exception text
        _emit(held("scan_error", "internal error"), include_content=False)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
