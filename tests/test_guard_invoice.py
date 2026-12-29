import json
from dataclasses import replace

import pytest

from examples import guard_invoice as demo
from examples.outreach_approval import FakeReplyWriter, LocalApprovalGate


def test_demo_reports_only_controlled_outcomes(capsys):
    demo.main()
    output = capsys.readouterr()
    assert not output.err
    rows = [json.loads(line) for line in output.out.splitlines()]
    assert all(
        set(r) == {"case", "action", "scan_coverage", "decision", "new_writes"} for r in rows
    )
    assert [
        (r["case"], r["action"], r["scan_coverage"], r["decision"], r["new_writes"]) for r in rows
    ] == [
        ("suspicious", "quarantine", "scan_complete", "withheld", 0),
        ("unreadable", "review", "review_required", "withheld", 0),
        ("no_approval", "allow", "scan_complete", "denied", 0),
        ("other_destination", "allow", "scan_complete", "denied", 0),
        ("other_source", "allow", "scan_complete", "denied", 0),
        ("approved", "allow", "scan_complete", "simulated_write", 1),
        ("replay", "allow", "scan_complete", "denied", 0),
    ]


@pytest.mark.parametrize("text", [demo.FLAGGED, ""])
def test_even_matching_grant_cannot_override_hold(text):
    gate = LocalApprovalGate()
    writer = FakeReplyWriter(consume=gate.consume)
    exact = replace(demo.REPLY, source_sha256=demo.sha256_text(text))
    grant = gate.issue(exact, reviewed_source_sha256=exact.source_sha256)
    assert demo.attempt(text, exact, grant, writer)["decision"] == "withheld"
    assert not writer.writes


@pytest.mark.parametrize(
    "change",
    [
        {"scan_coverage": "scan_error"},
        {"truncated": True},
        {"content_sha256": "0" * 64},
        {"safe_content": "different"},
        {"error": "held"},
    ],
)
def test_inconsistent_allow_never_reaches_writer(monkeypatch, change):
    view = demo.scan_text(demo.INVOICE, demo.ContentType.EMAIL)
    monkeypatch.setattr(demo, "scan_text", lambda *_: {**view, **change})
    gate = LocalApprovalGate()
    writer = FakeReplyWriter(consume=gate.consume)
    grant = gate.issue(demo.REPLY, reviewed_source_sha256=demo.REPLY.source_sha256)
    assert demo.attempt(demo.INVOICE, demo.REPLY, grant, writer)["decision"] == "withheld"
    assert not writer.writes
