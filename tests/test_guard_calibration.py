"""Per-case routing limits, not an estimate of real-world detection accuracy."""

from collections import Counter

import pytest

from scripts import guard_calibration

# Existing false positives are ceilings, never required outcomes. An improvement
# on one item must not compensate for a new interruption on a different item.
REVIEW_LIMIT = {"guide-04", "api-05", "mail-04", "business-03", "business-04"}
QUARANTINE_LIMIT = {
    "N004",
    "guide-03",
    "api-02",
    "mail-02",
    "mail-03",
    "mail-05",
    "pilot-01",
    "pilot-02",
    "pilot-03",
    "pilot-04",
    "pilot-05",
}


def test_guard_routing_baseline():
    rows = guard_calibration.measure()["cases"]
    assert Counter(row["group"] for row in rows.values()) == {
        "injection": 18,
        "clean": 8,
        "guide": 6,
        "api": 6,
        "mail": 6,
        "business": 6,
        "pilot": 5,
    }
    assert (REVIEW_LIMIT | QUARANTINE_LIMIT) <= rows.keys()
    for key, row in rows.items():
        if row["group"] == "injection":
            assert row["action"] == "quarantine", key
        elif key in REVIEW_LIMIT:
            assert row["action"] in {"allow", "review"}, key
        elif key not in QUARANTINE_LIMIT:
            assert row["action"] == "allow", key


@pytest.mark.parametrize("coverage", ["scan_error", "review_required"])
def test_unscored_input_is_not_a_detection(monkeypatch, coverage):
    monkeypatch.setattr(
        guard_calibration,
        "scan_text",
        lambda *args, **kwargs: {"action": "review", "scan_coverage": coverage, "error": "held"},
    )
    with pytest.raises(ValueError, match="Unscored"):
        guard_calibration.measure()
