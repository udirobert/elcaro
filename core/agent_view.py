"""Agent-facing scan projection — metadata-only, no raw evidence.

A full :class:`~core.schemas.ScanResponse` is an auditor artifact: indicator
evidence carries ``matched_text`` and surrounding context, and some
explanations embed decoded payload fragments (e.g. base64 decodes). Feeding
that object to the consuming agent reintroduces the very instructions the
quarantine removed — the payload re-enters the model's context through the
verdict itself.

This module is the split recommended in docs/agent-ingress-hardening.md §3:
agents receive a metadata-only projection — verdict, techniques, coverage,
and the ``safe_content`` they are cleared to process — while matched text,
context windows, autopsies, and decoded fragments stay on the human/auditor
surface (authenticated incident review, the web UI).

Nothing in the projection is attacker-controlled text except ``safe_content``
itself, which is the point of the scan: it is either the original content the
engine cleared, or the quarantine notice replacing it.
"""

from __future__ import annotations

from typing import Any, Literal

from core.schemas import ScanResponse
from core.signing import sha256_hex

# Per-item scan outcome vocabulary from docs/agent-ingress-hardening.md §1.
# Consumers key routing off this field: anything other than scan_complete
# means the item must not reach drafting/action paths.
ScanCoverage = Literal["scan_complete", "review_required", "not_scanned", "scan_error"]

AGENT_VIEW_VERSION = 1


def sha256_text(text: str) -> str:
    """Content-address a scanned item without exposing it."""
    return sha256_hex(text)


def agent_scan_view(
    response: ScanResponse,
    *,
    content_sha256: str | None = None,
    scan_coverage: ScanCoverage = "scan_complete",
) -> dict[str, Any]:
    """Project a ScanResponse into the metadata-only shape agents consume.

    Included: verdict numbers, fixed-vocabulary technique names, the
    relay-safe summaries, safe_content, coverage status, and provenance
    (signature/key id/timestamp). Excluded: indicators (evidence and
    explanations), autopsies, canary hit details, and the second-pass
    observability blobs — everything that can quote the payload.

    ``content_sha256`` should be the hash of the ORIGINAL content as
    received, computed by the caller (the response object no longer carries
    it). ``scan_coverage`` lets the scanning adapter say how this item
    arrived; callers should treat anything but ``scan_complete`` as
    review-required regardless of the score.
    """
    return {
        "view": f"elcaro-agent-view-v{AGENT_VIEW_VERSION}",
        "scan_coverage": scan_coverage,
        "content_sha256": content_sha256,
        "risk_score": response.risk_score,
        "risk_level": response.risk_level.value,
        "quarantined": response.quarantined,
        "flagged_techniques": [t.value for t in response.flagged_techniques],
        "technique_names": sorted({ind.technique_name for ind in response.indicators}),
        "normalizations_applied": list(response.normalizations_applied),
        "summary": response.summary,
        "human_summary": response.human_summary,
        "safe_content": response.safe_content,
        "deep_analysis_used": response.deep_analysis_used,
        "scanned_at": response.scanned_at,
        "signature": response.signature,
        "key_id": response.key_id,
    }
