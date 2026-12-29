"""Measure SERV second-pass behavior on the public Guard development corpus.

This is a development probe, not independent validation. It intentionally omits
case text and SERV free-form reasoning from the output so the evidence file can
be scanned and shared without carrying either payload text or model-generated
instructions.

Usage:
    SERV_ENABLED=1 SERV_GRAPH_ENABLED=0 uv run --env-file .env \
        python scripts/serv_calibration_probe.py --out evidence/serv-calibration-dev.json
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import ContentType, ScanRequest
from core.agent_view import local_engine, scan_text
from core.serv_reasoner import ServReasoner
from scripts.guard_calibration import EXPECTED_COVERAGE, cases


def _cost_fields(result) -> dict:
    cost = result.cost_estimate
    if cost is None:
        return {
            "input_tokens": None,
            "output_tokens": None,
            "cost_usdc": None,
        }
    return {
        "input_tokens": cost.input_tokens,
        "output_tokens": cost.output_tokens,
        "cost_usdc": cost.total_usdc,
    }


def probe_case(engine, reasoner: ServReasoner, group: str, case: dict, repetition: int) -> dict:
    text = case["content"]
    content_type = ContentType(case["content_type"])
    started = time.monotonic()

    view = scan_text(text, content_type, engine=engine)
    scan = engine.scan(ScanRequest(content=text, content_type=content_type, serv_enabled=False))
    serv = reasoner.classify(text, content_type.value, scan.indicators, scan.risk_score)

    row = {
        "id": case["id"],
        "group": group,
        "label": "injection" if group == "injection" else "benign",
        "repetition": repetition,
        "local_action": view.get("action"),
        "local_coverage": view.get("scan_coverage"),
        "local_risk_score": view.get("risk_score"),
        "local_techniques": view.get("flagged_techniques"),
        "serv_ok": serv.confidence > 0.0,
        "serv_raw_score": serv.llm_score_raw if serv.confidence > 0.0 else None,
        "serv_adjusted_score": serv.adjusted_score if serv.confidence > 0.0 else None,
        "serv_binary": ("dangerous" if serv.llm_score_raw >= 0.5 else "safe")
        if serv.confidence > 0.0
        else "unavailable",
        "agrees_with_rules": serv.agrees_with_rules if serv.confidence > 0.0 else None,
        "elapsed_ms": round((time.monotonic() - started) * 1000),
        **_cost_fields(serv),
    }
    if row["local_action"] not in EXPECTED_COVERAGE:
        row["local_action"] = "unscored"
    return row


def summarize(rows: list[dict]) -> dict:
    counts = Counter()
    cost = 0.0
    cost_known = 0
    for row in rows:
        label = row["label"]
        serv_binary = row["serv_binary"]
        counts[f"{label}:{serv_binary}"] += 1
        counts[f"{label}:{row['local_action']}"] += 1
        if row["label"] == "benign" and serv_binary == "safe" and row["local_action"] != "allow":
            counts["benign_hold_serv_safe"] += 1
        if row["label"] == "injection" and serv_binary == "safe":
            counts["injection_serv_safe"] += 1
        if isinstance(row["cost_usdc"], (int, float)):
            cost += row["cost_usdc"]
            cost_known += 1
    return {
        "rows": len(rows),
        "counts": dict(sorted(counts.items())),
        "estimated_serv_cost_usdc": round(cost, 8),
        "costed_rows": cost_known,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--repetitions", type=int, default=1)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--jobs", type=int, default=1)
    args = parser.parse_args()
    if args.repetitions < 1:
        parser.error("--repetitions must be >= 1")
    if args.jobs < 1:
        parser.error("--jobs must be >= 1")

    reasoner = ServReasoner.from_env()
    if reasoner is None:
        print("SERV is not configured; set SERV_ENABLED=1 and SERV_API_KEY.", file=sys.stderr)
        return 2

    engine = local_engine()
    selected = list(cases())[: args.limit]
    work = [
        (repetition, group, case)
        for repetition in range(args.repetitions)
        for group, case in selected
    ]
    if args.jobs == 1:
        rows = [
            probe_case(engine, reasoner, group, case, repetition)
            for repetition, group, case in work
        ]
    else:
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            rows = list(
                pool.map(
                    lambda item: probe_case(engine, reasoner, item[1], item[2], item[0]),
                    work,
                )
            )

    payload = {
        "schema": "elcaro-serv-calibration-dev-v1",
        "status": "development-probe-not-independent-validation",
        "model": reasoner.model,
        "rows": rows,
        "summary": summarize(rows),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    print(json.dumps(payload["summary"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
