"""Opt-in local event log for the Elcaro Guard CLI.

Recording happens ONLY when the caller passes --record — there is no
automatic or ambient logging. Events land in
``$XDG_STATE_HOME/elcaro/guard.jsonl`` (fallback
``~/.local/state/elcaro/guard.jsonl``), created on first recorded event:
private directory 0700, regular file 0600, symlinks refused. An existing
directory or file with unsafe type, ownership, or permissions is a
HistoryError — never silently reported as healthy.

Each record is a small allowlist of typed fields — source (a ContentType
value), action, scan_coverage, risk_score, timestamp. No filenames, URLs,
hashes, ids, or content ever enter the log, and the same allowlist is
applied on read so corrupt or injected rows cannot replay extra fields.
"""

from __future__ import annotations

import json
import os
import stat
import time
from collections import Counter, deque
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from core.schemas import ContentType

_FIELDS = ("timestamp", "source", "action", "scan_coverage", "risk_score")
_ACTIONS = {"allow", "review", "quarantine"}
_COVERAGE = {"scan_complete", "review_required", "not_scanned", "scan_error"}
_OPEN_FLAGS = os.O_NOFOLLOW | os.O_NONBLOCK


class HistoryError(Exception):
    """Recording/reading failed — surfaced to the caller, never swallowed."""


def history_path() -> Path:
    xdg = os.environ.get("XDG_STATE_HOME")
    base = Path(xdg) if xdg else Path.home() / ".local" / "state"
    return base / "elcaro" / "guard.jsonl"


def _check_dir(path: Path, *, create: bool) -> None:
    """Ensure the private state directory exists and is safe."""
    if path.is_symlink():
        raise HistoryError("unsafe history directory")
    if not path.exists():
        if not create:
            return
        try:
            path.mkdir(mode=0o700, parents=True, exist_ok=True)
        except OSError as e:
            raise HistoryError("cannot create history directory") from e
    try:
        st = path.stat()
    except OSError as e:
        raise HistoryError("unsafe history directory") from e
    if (
        not stat.S_ISDIR(st.st_mode)
        or stat.S_IMODE(st.st_mode) & 0o077
        or st.st_uid != os.geteuid()
    ):
        raise HistoryError("unsafe history directory")


def _check_file_stat(st: os.stat_result) -> None:
    if (
        not stat.S_ISREG(st.st_mode)
        or stat.S_IMODE(st.st_mode) & 0o077
        or st.st_uid != os.geteuid()
    ):
        raise HistoryError("unsafe history file")


def _clean_event(event: Any) -> dict[str, Any]:
    """Allowlist + type-check a record on the way in AND on the way out."""
    if not isinstance(event, dict):
        raise HistoryError("malformed event")
    ts = event.get("timestamp")
    if type(ts) is not int:
        raise HistoryError("malformed event")
    source = event.get("source")
    if not isinstance(source, str) or source not in {t.value for t in ContentType}:
        raise HistoryError("malformed event")
    action = event.get("action")
    if not isinstance(action, str) or action not in _ACTIONS:
        raise HistoryError("malformed event")
    coverage = event.get("scan_coverage")
    if not isinstance(coverage, str) or coverage not in _COVERAGE:
        raise HistoryError("malformed event")
    score = event.get("risk_score")
    if score is not None and (type(score) not in (float, int) or not 0 <= score <= 1):
        raise HistoryError("malformed event")
    return {k: event.get(k) for k in _FIELDS}


def record(source: ContentType, result: dict[str, Any]) -> None:
    """Append one event. Raises HistoryError on any unsafe condition —
    callers must report the failure, never silently permit a held item."""
    path = history_path()
    _check_dir(path.parent, create=True)
    event = _clean_event(
        {
            "timestamp": int(time.time()),
            "source": source.value,
            "action": result["action"],
            "scan_coverage": result["scan_coverage"],
            "risk_score": result.get("risk_score"),
        }
    )
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND | _OPEN_FLAGS, 0o600)
    except OSError as e:
        raise HistoryError("cannot open history file") from e
    try:
        with os.fdopen(fd, "ab") as f:
            _check_file_stat(os.fstat(f.fileno()))
            f.write(json.dumps(event, separators=(",", ":")).encode() + b"\n")
    except OSError as e:
        raise HistoryError("cannot write history file") from e


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite constant {value!r}")


def iter_events() -> Iterator[dict[str, Any]]:
    """Yield validated events oldest→newest. Missing file = empty; an
    existing but unsafe file is an explicit failure, not a silent zero."""
    path = history_path()
    _check_dir(path.parent, create=False)
    try:
        fd = os.open(path, os.O_RDONLY | _OPEN_FLAGS)
    except FileNotFoundError:
        return
    except OSError as e:
        raise HistoryError("cannot open history file") from e
    with os.fdopen(fd, "rb") as f:
        _check_file_stat(os.fstat(f.fileno()))
        for raw in f:
            line = raw.strip()
            if not line:
                continue
            try:
                text = line.decode("utf-8", errors="strict")
                row = json.loads(text, parse_constant=_reject_constant)
                yield _clean_event(row)
            except (UnicodeDecodeError, ValueError, RecursionError, HistoryError):
                continue  # malformed rows are skipped, never replayed


def read_events(limit: int = 20) -> list[dict[str, Any]]:
    """Return the last ``limit`` recorded events, newest first."""
    return list(reversed(deque(iter_events(), maxlen=limit)))


def counts_by_action() -> dict[str, int]:
    """Counts by action over every recorded event."""
    return dict(Counter(event["action"] for event in iter_events()))
