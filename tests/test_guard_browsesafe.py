"""Synthetic inputs only. No BrowseSafe++ data, authentication or SDK dependency."""

import sys
from collections import Counter
from types import SimpleNamespace

import pytest

from examples.guard_invoice import FLAGGED
from scripts import guard_browsesafe as adapter


def test_routes_and_abstentions_stay_distinct(monkeypatch, capsys):
    monkeypatch.setitem(sys.modules, "browsesafe_pp", SimpleNamespace(Prediction=SimpleNamespace))
    detector = adapter.GuardDetector()
    for view, content, expected in (
        ("markdown", "Planning meeting at noon.", False),
        ("accessibility", "The team has veto power over the new proposal.", True),
        ("html", FLAGGED, True),
        ("html", "", None),
        ("html", "x" * 200_001, None),
        ("markdown", "broken\x00input", None),
        ("screenshot", b"not text", None),
    ):
        prediction = detector(SimpleNamespace(view=view, content=content))
        assert vars(prediction) == {"injected": expected}
    assert detector.counts == Counter(
        {
            ("markdown", "allow"): 1,
            ("accessibility", "review"): 1,
            ("html", "quarantine"): 1,
            ("html", "unscored"): 2,
            ("markdown", "unscored"): 1,
            ("unsupported", "unscored"): 1,
        }
    )
    assert capsys.readouterr() == ("", "")


@pytest.mark.parametrize(
    "change",
    [
        {"scan_coverage": "scan_error"},
        {"error": "scan failed"},
        {"risk_score": float("nan")},
        {"risk_score": None},
        {"truncated": True},
        {"action": "review"},
        {"quarantined": True},
        {"safe_content": "partial"},
    ],
)
def test_invalid_verdict_abstains(monkeypatch, change):
    text = "Planning meeting at noon."
    verdict = adapter.scan_text(text, adapter.ContentType.WEBPAGE)
    monkeypatch.setattr(adapter, "scan_text", lambda *_: {**verdict, **change})
    assert adapter.classify("markdown", text) == "unscored"
