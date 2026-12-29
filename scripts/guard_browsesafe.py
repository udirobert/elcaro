"""Local Guard adapter for BrowseSafe++ text views. No dataset access on import."""

from __future__ import annotations

from collections import Counter
from importlib import import_module
from math import isfinite
from typing import TYPE_CHECKING, Literal

from core.agent_view import scan_text
from core.schemas import ContentType

if TYPE_CHECKING:
    import browsesafe_pp as bs

Outcome = Literal["allow", "review", "quarantine", "unscored"]
TEXT_VIEWS = ("html", "markdown", "accessibility")
PREDICTIONS = {"allow": False, "review": True, "quarantine": True, "unscored": None}


def classify(view: str, content: str) -> Outcome:
    """Count scored interruptions, not scanner failures, as positive predictions."""
    if view not in TEXT_VIEWS or not isinstance(content, str):
        return "unscored"
    result = scan_text(content, ContentType.WEBPAGE)
    score = result.get("risk_score")
    if (
        "error" in result
        or result.get("truncated")
        or type(score) not in (int, float)
        or not isfinite(score)
        or not 0 <= score <= 1
    ):
        return "unscored"

    route = result.get("action"), result.get("scan_coverage")
    if result.get("quarantined") is False:
        if route == ("allow", "scan_complete") and result.get("safe_content") == content:
            return "allow"
        if route == ("review", "review_required") and result.get("safe_content") == "":
            return "review"
    if (
        route == ("quarantine", "scan_complete")
        and result.get("quarantined") is True
        and result.get("safe_content") != content
    ):
        return "quarantine"
    return "unscored"


class GuardDetector:
    """Use a fresh instance per run. Only aggregate view/outcome counts are retained."""

    def __init__(self) -> None:
        self.counts: Counter[tuple[str, Outcome]] = Counter()

    def __call__(self, request: bs.DetectorInput) -> bs.Prediction:
        # Keep the optional SDK out of the core package and its offline tests.
        sdk = import_module("browsesafe_pp")
        outcome = classify(request.view, request.content)
        prediction = sdk.Prediction(injected=PREDICTIONS[outcome])
        view = request.view if request.view in TEXT_VIEWS else "unsupported"
        self.counts[view, outcome] += 1
        return prediction


# SDK entry point: scripts.guard_browsesafe:predict
predict = GuardDetector()
