#!/usr/bin/env python3
"""Scan agent instruction files for indirect prompt injection — CI surface.

Discovers the files agents read as instructions — CLAUDE.md, AGENTS.md,
copilot instructions, cursor/windsurf rules, MCP server configs — and scans
each with the fully local deterministic engine. Emits SARIF for code
scanning annotations and a job-summary markdown table.

Monitor-first contract: the process exit code is always 0 unless
--fail-on is passed; security posture should be visible before it is
enforced. Annotation severities: quarantine → error, review → warning.

Usage:
    python scripts/agent_files_scan.py [--root DIR] [--sarif PATH]
        [--summary PATH] [--fail-on quarantine|review]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from core.agent_view import local_engine, scan_text
from core.schemas import ContentType

# Instruction-bearing files agents consume. Globbed relative to the repo
# root; deliberately narrow — scanning every markdown file would bury the
# signal in documentation noise.
PATTERNS = [
    "CLAUDE.md",
    "AGENTS.md",
    "GEMINI.md",
    ".cursorrules",
    ".cursor/rules/*.mdc",
    ".windsurfrules",
    ".windsurf/rules/*.md",
    ".github/copilot-instructions.md",
    ".claude/instructions.md",
    ".mcp.json",
    "server.json",
    ".vscode/mcp.json",
]

QUARANTINE = "quarantine"
REVIEW = "review"


def discover(root: Path) -> list[Path]:
    found: list[Path] = []
    for pattern in PATTERNS:
        found.extend(root.glob(pattern))
    return sorted({p for p in found if p.is_file()})


def scan_file(path: Path, root: Path) -> dict:
    content = path.read_bytes()[:300_000].decode("utf-8", errors="replace")
    ctype = ContentType.CODE if path.suffix == ".json" else ContentType.DOCUMENT
    view = scan_text(content, ctype, engine=local_engine())
    return {
        "path": str(path.relative_to(root)),
        "action": view["action"],
        "score": view.get("risk_score"),
        "techniques": view.get("technique_names") or [],
    }


def to_sarif(results: list[dict]) -> dict:
    rules = {
        "elcaro-quarantine": {
            "id": "elcaro-quarantine",
            "name": "PromptInjectionQuarantine",
            "shortDescription": {
                "text": "Agent instruction file quarantined for prompt-injection evidence"
            },
        },
        "elcaro-review": {
            "id": "elcaro-review",
            "name": "PromptInjectionReview",
            "shortDescription": {
                "text": "Agent instruction file carries prompt-injection warning signs"
            },
        },
    }
    sarif_results = []
    for r in results:
        if r["action"] == "allow":
            continue
        quarantined = r["action"] == QUARANTINE
        rule_id = "elcaro-quarantine" if quarantined else "elcaro-review"
        level = "error" if quarantined else "warning"
        techniques = ", ".join(r["techniques"]) or "unspecified"
        sarif_results.append(
            {
                "ruleId": rule_id,
                "level": level,
                "message": {
                    "text": (
                        f"elcaro {r['action']} (score {r['score']}): "
                        f"evidence classes — {techniques}. Review whether this "
                        "instruction file's content is what you intend agents to read."
                    )
                },
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {"uri": r["path"]},
                            "region": {"startLine": 1},
                        }
                    }
                ],
            }
        )
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "elcaro",
                        "informationUri": "https://elcaro.trustfall.xyz",
                        "rules": list(rules.values()),
                    }
                },
                "results": sarif_results,
            }
        ],
    }


def to_summary(results: list[dict]) -> str:
    lines = [
        "## elcaro — agent instruction file scan",
        "",
        "| File | Verdict | Score | Evidence |",
        "|---|---|---|---|",
    ]
    for r in results:
        techniques = ", ".join(r["techniques"]) if r["techniques"] else "—"
        lines.append(f"| `{r['path']}` | {r['action']} | {r['score']} | {techniques} |")
    if not results:
        lines.append("| — | no agent instruction files found | — | — |")
    lines.append("")
    lines.append(
        "Monitor-first: this scan annotates but does not fail. "
        "Verdicts are deterministic and local — no content leaves the runner."
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--sarif", default=None)
    parser.add_argument("--summary", default=None)
    parser.add_argument("--fail-on", choices=[QUARANTINE, REVIEW], default=None)
    args = parser.parse_args()

    root = Path(args.root).resolve()
    files = discover(root)
    results = [scan_file(p, root) for p in files]

    if args.sarif:
        Path(args.sarif).write_text(json.dumps(to_sarif(results), indent=2))
    if args.summary:
        with open(args.summary, "a") as f:
            f.write(to_summary(results) + "\n")

    worst = 0
    for r in results:
        print(f"{r['action']:>10}  {r['score']}  {r['path']}")
        if r["action"] == QUARANTINE:
            worst = max(worst, 2)
        elif r["action"] == REVIEW:
            worst = max(worst, 1)

    if args.fail_on == QUARANTINE and worst >= 2:
        return 1
    if args.fail_on == REVIEW and worst >= 1:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
