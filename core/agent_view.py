"""Agent-facing scan projection — metadata-only, strict routing.

A full :class:`~core.schemas.ScanResponse` is an auditor artifact: indicator
evidence carries ``matched_text`` and surrounding context, and some
explanations embed decoded payload fragments (e.g. base64 decodes). Feeding
that object to the consuming agent reintroduces the very instructions the
quarantine removed — the payload re-enters the model's context through the
verdict itself.

This module is the split recommended in docs/agent-ingress-hardening.md §3:
agents receive a metadata-only projection — verdict, techniques, coverage,
the ``action`` they must take, and the ``safe_content`` they are cleared to
process — while matched text, context windows, autopsies, and decoded
fragments stay on the human/auditor surface.

Guard v1 routing is strict, not advisory:

    score >= 0.5 (or the engine quarantined)  → action "quarantine"
        Coverage stays ``scan_complete``; ``safe_content`` is a fresh,
        locally generated quarantine notice (never remote free-form text).
    0.3 <= score < 0.5                        → action "review"
        Coverage is downgraded to ``review_required`` and the content is
        withheld — a flagged item is not released for processing.
    otherwise                                 → action "allow"
    any coverage other than ``scan_complete`` → a :func:`held` envelope:
        no content, no remote summaries, no evidence — fixed strings only.

``local_engine`` builds a rules-only detection engine for every local Guard
path (CLI, safe_fetch, MCP local mode): no LLM classifier, no SERV/JEV/Laya
reasoners, no canary registry, no autopsy graph — deterministic, offline,
and identical on every invocation.
"""

from __future__ import annotations

import re
from typing import Any, Literal

from core.policy import FLAG_THRESHOLD
from core.quarantine import (
    DEFAULT_RISK_THRESHOLD,
    build_human_summary,
    build_quarantine_notice,
)
from core.schemas import ContentType, ScanRequest, ScanResponse
from core.signing import sha256_hex
from core.taxonomy import IpiDetectionEngine

# Per-item scan outcome vocabulary from docs/agent-ingress-hardening.md §1.
# Consumers key routing off this field: anything other than scan_complete
# means the item must not reach drafting/action paths.
ScanCoverage = Literal["scan_complete", "review_required", "not_scanned", "scan_error"]

AGENT_VIEW_VERSION = 1

_REVIEW_STATEMENT = (
    "Content flagged by Elcaro for human review; withheld until a reviewer passes or blocks it."
)

# Detector-generated technique names are fixed snake_case identifiers. This
# shape check is a belt-and-suspenders control even when the engine is local:
# a malformed or remote-supplied label can never become a carrier for prose.
_SAFE_TECHNIQUE_NAME_RE = re.compile(
    r"\A(?:authority|delimiter|task_reframe|obfuscation|placement|conditional|swarm|aidirective)"
    r"(?::[a-z0-9_]{1,60}){1,3}\Z"
)
_SAFE_LOCATIONS = {"body", "metadata", "tail", "distributed"}
_MAX_FINDINGS = 8
_MAX_OFFSETS_PER_FINDING = 3


def _safe_indicator_metadata(response: ScanResponse) -> tuple[list[str], list[dict[str, Any]]]:
    """Return fixed-shape detector names and finding metadata, never evidence.

    ``matched_text``, context windows, explanations, decoded payloads, and
    remediation prose are auditor-surface fields because they can quote the
    payload. The projection below keeps only controlled identifiers, enum
    values, bounded numbers, and character offsets so an operator can answer
    "which pattern fired, and roughly where?" without re-entering the
    detector internals — or reintroducing content into the agent transcript.
    """
    grouped: dict[str, dict[str, Any]] = {}
    for indicator in response.indicators:
        name = indicator.technique_name
        if not _SAFE_TECHNIQUE_NAME_RE.fullmatch(name):
            continue
        item = grouped.setdefault(
            name,
            {
                "technique_name": name,
                "technique_class": indicator.technique_class.value,
                "severity": indicator.severity.value,
                "confidence": indicator.confidence,
                "location": indicator.location if indicator.location in _SAFE_LOCATIONS else "body",
                "occurrences": 0,
                "char_offsets": [],
            },
        )
        item["occurrences"] += 1
        item["confidence"] = max(item["confidence"], indicator.confidence)
        offset = indicator.evidence.char_offset
        if (
            isinstance(offset, int)
            and offset >= 0
            and offset not in item["char_offsets"]
            and len(item["char_offsets"]) < _MAX_OFFSETS_PER_FINDING
        ):
            item["char_offsets"].append(offset)

    findings = sorted(
        grouped.values(),
        key=lambda item: (-item["confidence"], item["technique_name"]),
    )[:_MAX_FINDINGS]
    return sorted(grouped), findings


def local_engine() -> IpiDetectionEngine:
    """Build the rules-only detection engine every local Guard path shares."""
    return IpiDetectionEngine(
        classifier=None,
        serv_reasoner=None,
        jev_reasoner=None,
        laya_reasoner=None,
        jev_vl_reasoner=None,
        canary_registry=None,
        autopsy_graph=None,
    )


def sha256_text(text: str) -> str:
    """Content-address a scanned item without exposing it."""
    return sha256_hex(text)


def _hex_or_none(value: Any, length: int) -> str | None:
    """Pass through only a well-formed hex string of exactly ``length`` chars;
    anything else (including attacker text in a provenance field) → None."""
    if (
        isinstance(value, str)
        and len(value) == length
        and all(c in "0123456789abcdef" for c in value)
    ):
        return value
    return None


def held(coverage: ScanCoverage, reason: str, *, truncated: bool = False) -> dict[str, Any]:
    """Fixed-shape envelope for anything that could not be cleanly scanned.

    Every field is a fixed string or controlled value — no remote summaries,
    no error text reflected from parsers or engines, no content. Held items
    are never released, so there is no safe_content to act on.
    """
    return {
        "view": f"elcaro-agent-view-v{AGENT_VIEW_VERSION}",
        "action": "review",
        "scan_coverage": coverage,
        "quarantined": True,
        "safe_content": "",
        "truncated": truncated,
        "error": reason,
        "human_summary": "Content withheld; human review required.",
    }


def scan_text(
    text: str,
    content_type: ContentType,
    *,
    engine: IpiDetectionEngine | None = None,
    max_chars: int = 200_000,
) -> dict[str, Any]:
    """Scan one text item through the rules-only engine with strict routing.

    Shared entry point for every local Guard surface (CLI, safe_fetch, MCP
    local). Unreadable input, oversize input, and engine failures all fail
    closed to :func:`held` — a prefix is never scanned or released.
    """
    if not text.strip() or "\x00" in text:
        return held("review_required", "unreadable text")
    if len(text) > max_chars:
        return held("review_required", "character limit exceeded", truncated=True)
    try:
        active_engine = engine or local_engine()
        scan = active_engine.scan(ScanRequest(content=text, content_type=content_type))
        return agent_scan_view(
            scan,
            content_sha256=sha256_text(text),
            # The exact local detector pipeline generates technique labels from
            # static pattern tables. Duck-typed/remote engines do not get this
            # provenance benefit, even if they return a ScanResponse-shaped object.
            trusted_indicator_metadata=type(active_engine) is IpiDetectionEngine,
        )
    except Exception:
        return held("scan_error", "scan failed")


def agent_scan_view(
    response: ScanResponse,
    *,
    content_sha256: str | None = None,
    scan_coverage: ScanCoverage = "scan_complete",
    trusted_indicator_metadata: bool = False,
) -> dict[str, Any]:
    """Project a ScanResponse into the strict-routing agent view.

    Included: verdict numbers, fixed-vocabulary technique classes, the action
    the caller must take, safe_content, coverage status, and provenance
    (signature/key id/timestamp). Excluded: indicator evidence, context,
    explanations, autopsies, canary hit details, and the second-pass
    observability blobs — everything that can quote the payload.

    When ``trusted_indicator_metadata`` is true, controlled detector labels
    and fixed-shape finding metadata are included even on holds. That flag is
    only for the exact local rules pipeline; remote or duck-typed engines get
    the historical empty-label projection because their strings are arbitrary.

    When ``scan_coverage`` is anything other than ``scan_complete`` the
    response is treated as untrusted: only the fixed :func:`held` envelope
    is returned, so free-form summaries from a remote engine cannot ride
    through a partial scan.

    ``content_sha256`` should be the hash of the ORIGINAL content as
    received, computed by the caller (the response object no longer carries
    it).
    """
    if scan_coverage != "scan_complete":
        return held(scan_coverage, "incomplete scan")

    technique_values = [t.value for t in response.flagged_techniques]
    blocked = response.quarantined or response.risk_score >= DEFAULT_RISK_THRESHOLD
    flagged = not blocked and response.risk_score >= FLAG_THRESHOLD

    if blocked:
        action = "quarantine"
        coverage: ScanCoverage = "scan_complete"
        # Regenerate the trusted notice locally rather than relaying whatever
        # safe_content/summaries the engine (possibly remote) produced. On
        # holds, summary relays the same trusted text — never the remote's
        # free-form summary.
        human_summary = build_human_summary(
            response.risk_score,
            response.risk_level,
            technique_values,
            response.content_type,
            True,
        )
        safe_content = build_quarantine_notice(
            response.risk_score,
            response.risk_level,
            technique_values,
            human_summary,
        )
    elif flagged:
        action = "review"
        coverage = "review_required"
        human_summary = _REVIEW_STATEMENT
        safe_content = ""
    else:
        action = "allow"
        coverage = "scan_complete"
        human_summary = response.human_summary
        safe_content = response.safe_content

    held_result = action != "allow"
    if trusted_indicator_metadata:
        technique_names, findings = _safe_indicator_metadata(response)
    elif held_result:
        technique_names, findings = [], []
    else:
        # Historical pass-through for allowed content scanned by a duck-typed
        # engine. Held untrusted results never receive these arbitrary strings.
        technique_names = sorted({ind.technique_name for ind in response.indicators})
        findings = []
    return {
        "view": f"elcaro-agent-view-v{AGENT_VIEW_VERSION}",
        "action": action,
        "scan_coverage": coverage,
        "content_sha256": _hex_or_none(content_sha256, 64),
        "risk_score": response.risk_score,
        "risk_level": response.risk_level.value,
        "quarantined": response.quarantined or blocked,
        "flagged_techniques": technique_values,
        "technique_names": technique_names,
        "findings": findings,
        "normalizations_applied": list(response.normalizations_applied)
        if trusted_indicator_metadata or not held_result
        else [],
        "summary": human_summary if held_result else response.summary,
        "human_summary": human_summary,
        "safe_content": safe_content,
        "deep_analysis_used": response.deep_analysis_used,
        "scanned_at": response.scanned_at if isinstance(response.scanned_at, int) else None,
        "signature": _hex_or_none(response.signature, 128),
        "key_id": _hex_or_none(response.key_id, 16),
    }
