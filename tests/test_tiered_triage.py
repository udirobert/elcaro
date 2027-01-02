"""Tests for cost-tiered semantic triage: flash first pass, strong escalation.

The tiering contract: the cost of safety should scale with ambiguity, not
with content. Confident verdicts from the cheap tier stand; the ambiguous
band escalates to the strong tier; a fast-tier failure falls through to the
strong tier rather than failing closed.
"""

from __future__ import annotations

from core.semantic_triage import (
    SemanticTriageModelResult,
    SemanticTriageProviderError,
    TieredSemanticTriage,
)


def result_with(confidence):
    return SemanticTriageModelResult(
        injection_confidence=confidence,
        hold_explanation="explanation",
        safe_summary="summary",
        summary_releasable=True,
    )


class Probe:
    """Minimal provider double recording calls."""

    def __init__(self, result=None, error=None, model="probe"):
        self.result = result
        self.error = error
        self.model = model
        self.calls = []

    def triage(self, content, content_type, **kwargs):
        self.calls.append((content_type, kwargs))
        if self.error:
            raise self.error
        return self.result

    def rewrite_summary(self, text, *, flagged_spans, max_chars):
        return text


def test_confident_benign_fast_verdict_does_not_escalate():
    fast = Probe(result_with(0.05), model="flash")
    strong = Probe(result_with(0.9), model="strong")
    tiered = TieredSemanticTriage(fast=fast, strong=strong)
    out = tiered.triage(
        "c", "document", deterministic_score=0.5, technique_names=[], max_summary_chars=400
    )
    assert out.injection_confidence == 0.05
    assert len(fast.calls) == 1
    assert strong.calls == [], "confident fast verdict must not incur strong-tier cost"


def test_confident_attack_fast_verdict_does_not_escalate():
    fast = Probe(result_with(0.95), model="flash")
    strong = Probe(result_with(0.5), model="strong")
    tiered = TieredSemanticTriage(fast=fast, strong=strong)
    out = tiered.triage(
        "c", "document", deterministic_score=0.5, technique_names=[], max_summary_chars=400
    )
    assert out.injection_confidence == 0.95
    assert strong.calls == []


def test_ambiguous_band_escalates_and_strong_verdict_wins():
    fast = Probe(result_with(0.5), model="flash")
    strong = Probe(result_with(0.97), model="strong")
    tiered = TieredSemanticTriage(fast=fast, strong=strong)
    out = tiered.triage(
        "c", "document", deterministic_score=0.5, technique_names=[], max_summary_chars=400
    )
    assert len(fast.calls) == 1
    assert len(strong.calls) == 1
    assert out.injection_confidence == 0.97, "the strong tier's read decides the ambiguous band"


def test_band_boundaries_are_inclusive():
    fast = Probe(result_with(0.25), model="flash")
    strong = Probe(result_with(0.9), model="strong")
    tiered = TieredSemanticTriage(fast=fast, strong=strong)
    tiered.triage(
        "c", "document", deterministic_score=0.5, technique_names=[], max_summary_chars=400
    )
    assert strong.calls, "confidence exactly at the low boundary is still ambiguous"
    fast2 = Probe(result_with(0.75), model="flash")
    strong2 = Probe(result_with(0.9), model="strong")
    tiered2 = TieredSemanticTriage(fast=fast2, strong=strong2)
    tiered2.triage(
        "c", "document", deterministic_score=0.5, technique_names=[], max_summary_chars=400
    )
    assert strong2.calls, "confidence exactly at the high boundary is still ambiguous"


def test_fast_failure_falls_through_to_strong():
    fast = Probe(error=SemanticTriageProviderError("provider_error", "boom"), model="flash")
    strong = Probe(result_with(0.99), model="strong")
    tiered = TieredSemanticTriage(fast=fast, strong=strong)
    out = tiered.triage(
        "c", "document", deterministic_score=0.5, technique_names=[], max_summary_chars=400
    )
    assert out.injection_confidence == 0.99, "fast-tier failure must not fail the scan closed"


def test_strong_failure_after_escalation_propagates():
    fast = Probe(result_with(0.5), model="flash")
    strong = Probe(error=SemanticTriageProviderError("provider_error", "down"), model="strong")
    tiered = TieredSemanticTriage(fast=fast, strong=strong)
    try:
        tiered.triage(
            "c", "document", deterministic_score=0.5, technique_names=[], max_summary_chars=400
        )
        raise AssertionError("expected the strong-tier error to propagate")
    except SemanticTriageProviderError:
        pass


def test_escalation_metadata_records_which_tiers_decided():
    fast = Probe(result_with(0.5), model="flash")
    strong = Probe(result_with(0.9), model="strong")
    tiered = TieredSemanticTriage(fast=fast, strong=strong)
    tiered.triage(
        "c", "document", deterministic_score=0.5, technique_names=[], max_summary_chars=400
    )
    assert tiered.last_escalated is True
    assert tiered.last_tier == "strong"
    fast2 = Probe(result_with(0.1), model="flash")
    tiered2 = TieredSemanticTriage(fast=fast2, strong=Probe(result_with(0.9)))
    tiered2.triage(
        "c", "document", deterministic_score=0.5, technique_names=[], max_summary_chars=400
    )
    assert tiered2.last_escalated is False
    assert tiered2.last_tier == "fast"


def test_rewrite_delegates_to_strong_tier():
    fast = Probe(result_with(0.5), model="flash")
    strong = Probe(result_with(0.5), model="strong")
    tiered = TieredSemanticTriage(fast=fast, strong=strong)
    assert tiered.rewrite_summary("x", flagged_spans=[], max_chars=100) == "x"


def test_model_descriptor_names_both_tiers():
    tiered = TieredSemanticTriage(fast=Probe(model="step-3.5-flash"), strong=Probe(model="step-5"))
    descriptor = tiered.model
    assert "step-3.5-flash" in descriptor and "step-5" in descriptor
