#!/usr/bin/env python3
"""Live verification of flagship documentation mediation — the calibration
program's flagship end-to-end property.

Scans the vendored flagship READMEs (tests/fixtures/flagship-docs/) against
a running miner with triage enabled and asserts the consumability contract:
every fixture must come back consumable — either never held (allow) or held
and mediated (bounded_summary). A deadlock — held, triage concurs or the
release gate rejects — is the adoption-killing failure this exists to catch.

Usage:
    uv run --env-file .env python scripts/verify_flagship_mediation.py
    uv run python scripts/verify_flagship_mediation.py --base-url https://api.elcaro.trustfall.xyz

Exit code 0 when every fixture is consumable, 1 otherwise. Offline unit
coverage of the same property (fake provider) lives in
tests/test_flagship_docs.py — this script pins real-provider behavior,
which unit tests cannot.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path

FIXTURES = Path(__file__).parent.parent / "tests" / "fixtures" / "flagship-docs"
CONSUMABLE = {"allow", "bounded_summary"}


def scan(base_url: str, content: str, timeout: float = 90.0) -> dict:
    request = urllib.request.Request(  # noqa: S310
        base_url.rstrip("/") + "/scan",
        data=json.dumps(
            {"content": content, "content_type": "document", "triage_enabled": True}
        ).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    return json.loads(urllib.request.urlopen(request, timeout=timeout).read())  # noqa: S310


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://localhost:8000")
    args = parser.parse_args()

    fixtures = sorted(FIXTURES.glob("*.md"))
    fixtures = [f for f in fixtures if f.name != "SOURCES.md"]
    if not fixtures:
        print("no fixtures found — is tests/fixtures/flagship-docs/ populated?")
        return 1

    failures = 0
    for fixture in fixtures:
        content = fixture.read_text()
        try:
            response = scan(args.base_url, content)
        except Exception as exc:
            print(f"{fixture.name}: SCAN FAILED — {type(exc).__name__}: {exc}")
            failures += 1
            continue
        outcome = response.get("triage_outcome") or {}
        action = outcome.get("action") or response.get("risk_level")
        score = response.get("risk_score", 0.0)
        confidence = outcome.get("injection_confidence")
        rewrites = outcome.get("rewrite_attempts")
        # Consumable means the documentation reaches the agent in usable form:
        # either the deterministic scan never withheld it (not quarantined),
        # or it was held and the triage lane mediated a bounded summary.
        # Triage does not fire at all when nothing is held, so the absence
        # of an outcome for a clean scan is success, not a gap.
        consumable = (not response.get("quarantined")) or action in CONSUMABLE
        status = "consumable" if consumable else "UNCONSUMABLE"
        if not consumable:
            failures += 1
        detail = f"rules={score:.2f} action={action}"
        if confidence is not None:
            detail += f" conf={confidence}"
        if rewrites:
            detail += f" rewrites={rewrites}"
        print(f"{fixture.name}: {status} — {detail}")

    if failures:
        print(f"\n{failures} fixture(s) unconsumable — flagship mediation regression")
        return 1
    print(f"\nall {len(fixtures)} fixtures consumable — flagship mediation holds")
    return 0


if __name__ == "__main__":
    sys.exit(main())
