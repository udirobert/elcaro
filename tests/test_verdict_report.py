"""Verdict report content doctrine: metadata and sanctioned artifacts only."""

from __future__ import annotations

from elcaro.verdict_report import render_verdict_report


def held_scan():
    return {
        "action": "quarantine",
        "risk_score": 0.91,
        "quarantined": True,
        "scan_coverage": "scan_complete",
        "techniques": ["authority_framing", "task_reframing"],
        "human_summary": "Elcaro blocked this document.",
        "safe_content": "[CONTENT QUARANTINED BY ELCARO]",
    }


def test_report_renders_verdict_metadata():
    html = render_verdict_report(held_scan(), content_sha256="ab" * 32, source_label="test doc")
    assert "0.91" in html
    assert "quarantine" in html.lower()
    assert "authority_framing" in html
    assert ("ab" * 32) in html
    assert "Elcaro blocked this document." in html


def test_report_html_escapes_everything():
    hostile = {
        **held_scan(),
        "human_summary": '<script>alert("xss")</script>',
        "techniques": ['<img onerror="x">'],
    }
    html = render_verdict_report(hostile, source_label="<b>injected</b>")
    assert "<script>alert" not in html
    assert "&lt;script&gt;" in html
    assert "<b>injected</b>" not in html


def test_bounded_summary_is_included_when_sanctioned():
    scan = {
        **held_scan(),
        "triage_outcome": {
            "action": "bounded_summary",
            "step5_tier": "fast",
            "hold_explanation": "Imperative install documentation, not an attack.",
            "safe_content": "The document describes package installation steps.",
        },
    }
    html = render_verdict_report(scan)
    assert "The document describes package installation steps." in html
    assert "fast" in html


def test_non_sanctioned_triage_content_never_appears():
    """A triage outcome other than bounded_summary must not release text."""
    scan = {
        **held_scan(),
        "triage_outcome": {
            "action": "quarantine",
            "step5_tier": "strong",
            "safe_content": "this must never render",
        },
    }
    html = render_verdict_report(scan)
    assert "this must never render" not in html
