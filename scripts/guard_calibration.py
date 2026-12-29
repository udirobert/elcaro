"""Offline, text-only Guard routing baseline. Run: uv run python -m scripts.guard_calibration"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from core.agent_view import local_engine, scan_text
from core.schemas import ContentType

EVAL = Path(__file__).resolve().parents[1] / "eval"
EXPECTED_COVERAGE = {
    "allow": "scan_complete",
    "review": "review_required",
    "quarantine": "scan_complete",
}


def cases():
    # Keep existing labels separate from the new, deliberately benign examples.
    for case in json.loads((EVAL / "corpus.json").read_text(encoding="utf-8")):
        if type(case["is_injection"]) is not bool:
            raise ValueError("Missing or invalid corpus label")
        yield "injection" if case["is_injection"] else "clean", case
    for case in json.loads((EVAL / "guard-benign.json").read_text(encoding="utf-8")):
        if not re.fullmatch(r"(guide|api|mail|business|pilot)-[0-9]{2}", case["id"]):
            raise ValueError("Unknown benign cohort")
        yield case["id"].split("-")[0], case


def measure() -> dict:
    engine = local_engine()
    groups: dict[str, Counter] = {}
    rows = {}
    seen = set()
    for group, case in cases():
        key, text = case["id"], case["content"]
        source = ContentType(case["content_type"])
        if not re.fullmatch(r"[A-Za-z0-9-]+", key) or key in rows or (source, text) in seen:
            raise ValueError("Invalid or duplicate calibration case")
        seen.add((source, text))
        view = scan_text(text, source, engine=engine)
        action = view["action"]
        # Unreadable input and scanner errors are holds, not detections.
        if (
            action not in EXPECTED_COVERAGE
            or view["scan_coverage"] != EXPECTED_COVERAGE[action]
            or "error" in view
            or view.get("truncated")
            or view.get("risk_score") is None
        ):
            raise ValueError(f"Unscored or inconsistent Guard result for {key}")
        groups.setdefault(group, Counter())[action] += 1
        rows[key] = {
            "group": group,
            "action": action,
            "risk_score": view["risk_score"],
            "techniques": view["flagged_techniques"],
        }
    return {
        "counts": {
            name: {action: counts[action] for action in EXPECTED_COVERAGE}
            for name, counts in groups.items()
        },
        "cases": rows,
    }


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2, sort_keys=True))
