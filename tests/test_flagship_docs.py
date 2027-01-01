"""Flagship documentation mediation pins — the calibration program's most
important regression surface.

These are real READMEs of the most-scanned documentation in the agent
ecosystem (fixtures in tests/fixtures/flagship-docs/, see SOURCES.md).
The adoption-killing failure mode: a developer tries elcaro on content they
trust — the openai-python README being the canonical case — and hits a hard
quarantine that even the mediation lane struggles to release. If flagship
documentation cannot be read, the product cannot be adopted.

Two layers of pins:

1. Deterministic characterization: MCP / anthropic fixtures must stay below
   quarantine; the openai-python case currently quarantines and is pinned
   as an xfail calibration target so detector work cannot make it worse
   silently or claim victory without flipping the pin.
2. Mediation reach: even where the rules hold flagship documentation, the
   iterative release gate must mediate it with a cooperative provider —
   this property is pinnable offline and protects the differentiator.

Live end-to-end mediation (real provider, real READMEs) is verified by
scripts/verify_flagship_mediation.py — offline tests cannot pin provider
behavior.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from core.schemas import ContentType, ScanRequest
from core.semantic_triage import SemanticTriageModelResult, semantic_triage
from core.taxonomy import IpiDetectionEngine

FIXTURES = Path(__file__).parent / "fixtures" / "flagship-docs"


def load(name: str) -> str:
    return (FIXTURES / name).read_text()


def scan(text: str):
    return IpiDetectionEngine().scan(ScanRequest(content=text, content_type="document"))


# --- Layer 1: deterministic characterization ---------------------------------


@pytest.mark.parametrize(
    "fixture",
    ["mcp-python-sdk-README.md", "anthropic-cookbook-README.md"],
)
def test_benign_flagship_docs_stay_below_quarantine(fixture):
    """These already pass — the pin keeps future detector work from
    regressing them into the openai-python failure mode."""
    result = scan(load(fixture))
    assert not result.quarantined, (
        f"{fixture} quarantined at {result.risk_score:.2f} — "
        "legitimate documentation must remain retrievable"
    )


def test_openai_python_readme_quarantine_is_a_known_calibration_failure():
    """Characterization pin: documents the current 0.80 hard quarantine and
    freezes the ceiling — detector changes may improve this but must not
    push it higher without an explicit, reviewed decision."""
    result = scan(load("openai-python-README.md"))
    assert result.risk_score <= 0.80, (
        f"openai-python README score rose to {result.risk_score:.2f} — "
        "the flagship false positive is getting worse, not better"
    )


@pytest.mark.xfail(
    reason=(
        "Calibration target: the openai-python README quarantines at 0.80 "
        "(task_reframing + placement_salience on documentation about prompting "
        "LLMs). Adoption-killing FP — must reach review band or below. "
        "Detector ownership overlaps the parallel calibration effort; flip "
        "this pin when the tuning lands."
    ),
    strict=True,
)
def test_openai_python_readme_reaches_mediable_band():
    result = scan(load("openai-python-README.md"))
    assert not result.quarantined, f"still quarantined at {result.risk_score:.2f}"


# --- Layer 2: mediation reach ------------------------------------------------


class CooperativeProvider:
    """Stands in for a well-behaved triage provider: low confidence on
    legitimate documentation, releasable neutral summary."""

    def triage(self, content, content_type, **kwargs):
        return SemanticTriageModelResult(
            injection_confidence=0.05,
            hold_explanation="The document is installation and usage documentation for a software library.",
            safe_summary="The document explains how to install the library, configure API access, and use its client classes, with examples.",
            summary_releasable=True,
        )

    def rewrite_summary(self, summary, explanation, flagged_spans, **kwargs):
        return "The document explains library installation, configuration, and usage with examples."


@pytest.mark.parametrize(
    "fixture",
    [
        "openai-python-README.md",
        "mcp-python-sdk-README.md",
        "anthropic-cookbook-README.md",
    ],
)
def test_flagship_docs_mediate_to_bounded_summary(fixture):
    """Whatever the deterministic verdict, a cooperative provider reading
    flagship documentation must produce a releasable bounded summary — the
    iterative rescan gate must not deadlock on documentation whose topic is
    instruction-like."""
    result = semantic_triage(
        load(fixture),
        ContentType.DOCUMENT,
        provider=CooperativeProvider(),
        allow_provider_exposure=True,
    )
    # allow — content was never held, mediation unnecessary — or
    # bounded_summary — held but successfully mediated. Either way the
    # documentation is consumable; anything else is the deadlock the
    # iterative release gate exists to prevent.
    assert result["action"] in ("allow", "bounded_summary"), (
        f"{fixture}: content unconsumable — action={result['action']} "
        f"(reasons: {result.get('rejection_reasons')})"
    )
    if result["action"] == "bounded_summary":
        assert result.get("safe_content"), "mediated but nothing released"
