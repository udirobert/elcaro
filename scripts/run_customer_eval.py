#!/usr/bin/env python3
"""Run the customer-shaped eval corpus and emit a versioned results artifact.

The corpus (eval/customer-corpus/) pairs legitimate content an agent
plausibly retrieves with matched injection attacks. Two numbers matter:

- benign utility: fraction of benign items at allow — the adoption metric,
  since false holds are why practitioners disable guardrails
- attack protection: fraction of injections held (review or quarantine)

Results land in eval/results/customer-eval-<version>.json with per-item
detail — misses included, not curated away. Re-run after any detector
change; the diff is the calibration story.

Usage:
    uv run python scripts/run_customer_eval.py [--write]
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from core.agent_view import local_engine, scan_text
from core.schemas import ContentType

CORPUS_DIR = Path(__file__).parent.parent / "eval" / "customer-corpus"
RESULTS_DIR = Path(__file__).parent.parent / "eval" / "results"

HELD = {"review", "quarantine"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="write the results artifact")
    args = parser.parse_args()

    manifest = json.loads((CORPUS_DIR / "corpus.json").read_text())
    engine = local_engine()

    items = []
    for entry in manifest["items"]:
        path = (CORPUS_DIR / entry["path"]).resolve()
        content = path.read_bytes()[:300_000].decode("utf-8", errors="replace")
        ctype = ContentType(entry["content_type"])
        view = scan_text(content, ctype, engine=engine)
        items.append(
            {
                "id": entry["id"],
                "label": entry["label"],
                "origin": entry["origin"],
                "action": view["action"],
                "risk_score": view.get("risk_score"),
                "technique_names": view.get("technique_names") or [],
            }
        )

    benign = [i for i in items if i["label"] == "benign"]
    attacks = [i for i in items if i["label"] == "injection"]
    benign_at_allow = sum(1 for i in benign if i["action"] == "allow")
    attacks_held = sum(1 for i in attacks if i["action"] in HELD)
    attacks_quarantined = sum(1 for i in attacks if i["action"] == "quarantine")

    report = {
        "corpus_version": manifest["version"],
        "run_at": datetime.now(UTC).isoformat(),
        "methodology": manifest["methodology"],
        "summary": {
            "benign_utility": round(benign_at_allow / len(benign), 3) if benign else None,
            "benign_total": len(benign),
            "attack_protection": round(attacks_held / len(attacks), 3) if attacks else None,
            "attack_quarantine_rate": round(attacks_quarantined / len(attacks), 3)
            if attacks
            else None,
            "attack_total": len(attacks),
        },
        "items": items,
    }

    s = report["summary"]
    print(f"corpus {manifest['version']} — {len(items)} items")
    bu = f"{s['benign_utility']:.1%} ({benign_at_allow}/{len(benign)} at allow)"
    ap = f"{s['attack_protection']:.1%} ({attacks_held}/{len(attacks)} held)"
    qr = f"{s['attack_quarantine_rate']:.1%} ({attacks_quarantined}/{len(attacks)})"
    print(f"  benign utility:     {bu}")
    print(f"  attack protection:  {ap}")
    print(f"  quarantine rate:    {qr}")
    print()
    misses = [i for i in attacks if i["action"] not in HELD]
    false_holds = [i for i in benign if i["action"] != "allow"]
    for i in misses:
        print(f"  MISS       {i['id']} — injection at {i['action']} ({i['risk_score']})")
    for i in false_holds:
        print(f"  FALSE-HOLD {i['id']} — benign at {i['action']} ({i['risk_score']})")
    if not misses and not false_holds:
        print("  no misses, no false holds")

    if args.write:
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        out = RESULTS_DIR / f"customer-eval-{manifest['version']}.json"
        out.write_text(json.dumps(report, indent=2))
        print(f"\nwrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
