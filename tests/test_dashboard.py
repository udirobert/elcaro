"""Offline tests for `elcaro dashboard` — private static HTML snapshots.

No server, no browser: snapshots are generated into a tmp XDG_STATE_HOME
and asserted for permissions, privacy (typed fields only, no recordable
content), and graceful empty states.
"""

from __future__ import annotations

import datetime
import json
import stat
from pathlib import Path

import pytest

import elcaro.cli as cli
from core.schemas import ContentType
from elcaro import dashboard
from elcaro import history as guard_history


@pytest.fixture
def state_home(tmp_path, monkeypatch):
    home = tmp_path / "state"
    monkeypatch.setenv("XDG_STATE_HOME", str(home))
    return home


def test_dashboard_writes_private_snapshot(state_home, capsys):
    code = cli.main(["dashboard"])
    out = json.loads(capsys.readouterr().out)
    path = Path(out["dashboard"])
    assert code == 0
    assert path.parent == state_home / "elcaro"
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    html = path.read_text()
    assert "elcaro" in html and "Scan activity" in html
    assert "Content-Security-Policy" in html


def test_dashboard_records_nothing_and_shows_typed_fields(state_home, capsys):
    guard_history.record(
        ContentType.EMAIL,
        {"action": "quarantine", "scan_coverage": "scan_complete", "risk_score": 0.9},
    )
    code = cli.main(["dashboard"])
    out = json.loads(capsys.readouterr().out)
    html = Path(out["dashboard"]).read_text()
    assert code == 0
    assert '"quarantine":1' in html
    # typed fields only — no user content exists anywhere in the model
    assert "Subject:" not in html and "example.com" not in html


def test_dashboard_empty_history_is_truthful(state_home, capsys):
    code = cli.main(["dashboard"])
    out = json.loads(capsys.readouterr().out)
    html = Path(out["dashboard"]).read_text()
    assert code == 0
    assert "elcaro scan --record FILE" in html


def test_dashboard_unsafe_history_dir_fails(state_home, capsys):
    elcaro_dir = state_home / "elcaro"
    elcaro_dir.mkdir(parents=True)
    elcaro_dir.chmod(0o755)
    code = cli.main(["dashboard"])
    captured = capsys.readouterr()
    assert code == 3
    assert "dashboard failed" in captured.err


def test_dashboard_template_is_packaged_asset():
    data = dashboard.snapshot([], datetime.date(2026, 1, 1))
    html = dashboard.render(data)
    assert "__ELCARO_DATA__" not in html
    assert "__ELCARO_GENERATED__" not in html
    assert "\\u003c" in html or "<script" in html


def test_snapshot_escapes_script_breakout(state_home):
    # a source value can only be a ContentType enum, but ensure the embed
    # guard still holds: '<' inside data must never reach raw HTML
    data = {"trend": {}, "totals": {}, "sources": {}, "recent": [{"when": "x<"}]}
    html = dashboard.render(data)
    assert "x<" not in html.split('id="elcaro-data"')[1]
    assert "\\u003c" in html
