#!/usr/bin/env python3
"""Run the public runtime-mediation deterministic conformance gate."""

from __future__ import annotations

import json

from runtime_mediation.conformance import run_conformance


def main() -> int:
    results = run_conformance()
    payload = {
        "gate": "runtime-mediation-conformance-v0.1",
        "passed": all(result.passed for result in results),
        "cases": [result.__dict__ for result in results],
    }
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0 if payload["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
