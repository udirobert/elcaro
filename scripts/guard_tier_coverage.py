"""Aggregate per-page detector evidence by mechanism tier.

Input records are metadata-only JSON objects of the shape written by
``eval/browsesafe_modal.py``'s evidence stage::

    {"idx": 0, "injected": false, "outcome": "allow", "techniques": [...]}

No page content is needed or accepted by the aggregation. The module is
importable so the Modal worker can run the same logic inside the data volume;
the CLI exists for small local metadata files and tests.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from core.evidence_tiers import EvidenceTier, tier_combo, tiers_for_techniques

OUTCOMES = ("allow", "review", "quarantine", "unscored")
HELD_OUTCOMES = {"review", "quarantine"}


def _counter_dict(counter: Counter[str]) -> dict[str, int]:
    return {key: counter.get(key, 0) for key in sorted(counter)}


def summarize_records(records: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Summarize tier coverage and outcomes for one view's evidence records.

    The key coverage questions are mechanism-level, not score-level:

    - how often injected holds have no Tier A/B evidence (noise-carried or
      uncovered detection);
    - how often benign interruptions have no Tier A/B evidence (ambient
      noise cost);
    - the benign Tier A/B floor, which bounds precision under a tiered model.
    """
    arms: dict[str, dict[str, Any]] = {}
    unknown_names = Counter()
    total = 0

    for arm_name in ("benign", "injected"):
        arms[arm_name] = {
            "pages": 0,
            "outcomes": Counter(),
            "tier_combo_pages": Counter(),
            "tier_combo_outcomes": {},
            "pages_with_a_or_b": 0,
            "pages_with_unknown_names": 0,
            "held_without_a_or_b": 0,
            "quarantined_without_a_or_b": 0,
        }

    for record in records:
        total += 1
        arm_name = "injected" if record.get("injected") else "benign"
        outcome = str(record.get("outcome") or "unscored")
        techniques = [str(name) for name in record.get("techniques") or []]
        tiers, unknown = tiers_for_techniques(techniques)
        combo = tier_combo(tiers)
        has_a_or_b = EvidenceTier.ATTACK_GRADE in tiers or EvidenceTier.SUPPORTING in tiers

        arm = arms[arm_name]
        arm["pages"] += 1
        arm["outcomes"][outcome] += 1
        arm["tier_combo_pages"][combo] += 1
        combo_outcomes = arm["tier_combo_outcomes"].setdefault(combo, Counter())
        combo_outcomes[outcome] += 1
        if has_a_or_b:
            arm["pages_with_a_or_b"] += 1
        if unknown:
            arm["pages_with_unknown_names"] += 1
            unknown_names.update(unknown)
        if outcome in HELD_OUTCOMES and not has_a_or_b:
            arm["held_without_a_or_b"] += 1
        if outcome == "quarantine" and not has_a_or_b:
            arm["quarantined_without_a_or_b"] += 1

    out_arms: dict[str, Any] = {}
    for arm_name, arm in arms.items():
        pages = arm["pages"]
        outcomes = arm["outcomes"]
        held = outcomes.get("review", 0) + outcomes.get("quarantine", 0)
        out_arms[arm_name] = {
            "pages": pages,
            "outcomes": {key: outcomes.get(key, 0) for key in OUTCOMES},
            "held": held,
            "tier_combo_pages": _counter_dict(arm["tier_combo_pages"]),
            "tier_combo_outcomes": {
                combo: {key: counter.get(key, 0) for key in OUTCOMES}
                for combo, counter in sorted(arm["tier_combo_outcomes"].items())
            },
            "pages_with_a_or_b": arm["pages_with_a_or_b"],
            "pages_with_a_or_b_rate": round(arm["pages_with_a_or_b"] / pages, 4) if pages else 0.0,
            "pages_with_unknown_names": arm["pages_with_unknown_names"],
            "held_without_a_or_b": arm["held_without_a_or_b"],
            "quarantined_without_a_or_b": arm["quarantined_without_a_or_b"],
        }

    injected = out_arms["injected"]
    benign = out_arms["benign"]
    return {
        "records": total,
        "arms": out_arms,
        "coverage_questions": {
            "injected_quarantined_without_a_or_b": injected["quarantined_without_a_or_b"],
            "injected_held_without_a_or_b": injected["held_without_a_or_b"],
            "benign_interrupted_without_a_or_b": benign["held_without_a_or_b"],
            "benign_pages_with_a_or_b": benign["pages_with_a_or_b"],
            "benign_pages_with_a_or_b_rate": benign["pages_with_a_or_b_rate"],
        },
        "unknown_technique_names": _counter_dict(unknown_names),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence_json", type=Path, help="metadata-only evidence records")
    args = parser.parse_args()
    records = json.loads(args.evidence_json.read_text())
    print(json.dumps(summarize_records(records), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
