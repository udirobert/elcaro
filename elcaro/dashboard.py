"""Offline private HTML snapshot of opt-in Guard history — `elcaro dashboard`.

Generates a single self-contained HTML file in the same private directory
as the history log (``guard.jsonl``'s parent), via tempfile.mkstemp so the
name is unguessable, the mode is 0600, and nothing is ever overwritten or
followed through a symlink. No server, no network, no third-party assets —
the page is static, renders only typed history fields (timestamps, action
enums, coverage enums, source enums, risk scores), and embeds them as
escaped JSON consumed via textContent.

"Scan coverage" numbers describe recorded Guard invocations only — never
agent-wide or platform-wide coverage.
"""

from __future__ import annotations

import json
import os
import tempfile
import webbrowser
from collections import Counter, defaultdict, deque
from datetime import UTC, datetime, timedelta
from importlib.resources import files
from pathlib import Path
from typing import Any

from elcaro import history as guard_history


def snapshot(events, today):
    days = [today - timedelta(days=offset) for offset in range(6, -1, -1)]
    trend = {d.isoformat(): {"allow": 0, "review": 0, "quarantine": 0} for d in days}
    totals = Counter()
    sources = defaultdict(Counter)
    recent = deque(maxlen=50)
    for event in events:
        try:
            dt = datetime.fromtimestamp(event["timestamp"], UTC)
        except (ValueError, OverflowError, OSError):
            continue
        key = dt.date().isoformat()
        if key not in trend:
            continue
        action = event["action"]
        source = event["source"]
        coverage = event["scan_coverage"]
        totals[action] += 1
        trend[key][action] += 1
        sources[source]["recorded"] += 1
        if coverage == "scan_complete":
            sources[source]["complete"] += 1
        recent.append(
            {
                "when": dt.strftime("%Y-%m-%d %H:%M"),
                "source": source,
                "action": action,
                "coverage": coverage,
                "risk": event["risk_score"],
            }
        )
    return {
        "trend": trend,
        "totals": dict(totals),
        "sources": {
            k: {"complete": v["complete"], "recorded": v["recorded"]}
            for k, v in sorted(sources.items())
        },
        "recent": list(reversed(recent)),
    }


def render(data: dict[str, Any]) -> str:
    """Fill the packaged template; embedded JSON escapes '<' so nothing
    from history can ever break out of the data script tag."""
    template = files("elcaro").joinpath("dashboard.html").read_text(encoding="utf-8")
    data_json = json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")
    generated = datetime.now(UTC).strftime("%Y-%m-%d %H:%M")
    return template.replace("__ELCARO_DATA__", data_json).replace("__ELCARO_GENERATED__", generated)


def write_snapshot(open_page: bool = False) -> Path:
    """Build a fresh private HTML snapshot of the opt-in history and
    return its path. Creates nothing unless invoked."""
    directory = guard_history.history_path().parent
    guard_history._check_dir(directory, create=True)
    data = snapshot(guard_history.iter_events(), datetime.now(UTC).date())
    fd, name = tempfile.mkstemp(
        prefix="guard-", suffix=".html", dir=directory
    )  # mode 0600, exclusive, unguessable
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(render(data))
    except OSError as e:
        raise guard_history.HistoryError("cannot write dashboard snapshot") from e
    path = Path(name)
    if open_page:
        webbrowser.open(path.as_uri())
    return path
