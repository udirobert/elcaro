"""Scan content, render a verdict report, publish it to StepFun Page hosting.

The full evidence pipeline in one command: production scan → self-contained
HTML report (verdict metadata only — held content never appears) → public
URL on StepFun's own hosting infrastructure.

    uv run --env-file .env python scripts/publish_verdict_report.py --file specimen.txt
    uv run --env-file .env python scripts/publish_verdict_report.py --text "..." --triage
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from elcaro.steppage import publish_report_directory  # noqa: E402
from elcaro.verdict_report import render_verdict_report  # noqa: E402

SCAN_URL = "https://api.elcaro.trustfall.xyz/scan"


def scan(content: str, triage: bool, scan_url: str = SCAN_URL) -> dict:
    body = json.dumps(
        {"content": content, "content_type": "document", "triage_enabled": triage}
    ).encode()
    req = urllib.request.Request(  # noqa: S310 - fixed https endpoint
        scan_url, data=body, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=120) as response:  # noqa: S310
        return json.load(response)


def main() -> int:
    parser = argparse.ArgumentParser()
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--file")
    source.add_argument("--text")
    parser.add_argument("--triage", action="store_true", help="enable Step model triage")
    parser.add_argument("--name", default="elcaro-verdict-report")
    parser.add_argument("--label", default="pasted content")
    args = parser.parse_args()

    content = Path(args.file).read_text() if args.file else args.text
    verdict = scan(content, args.triage)
    print(
        f"scan: risk={verdict.get('risk_score')} action={verdict.get('action')} "
        f"triage={(verdict.get('triage_outcome') or {}).get('action')}"
    )

    sha = hashlib.sha256(content.encode()).hexdigest()
    html = render_verdict_report(verdict, content_sha256=sha, source_label=args.label)
    out = Path(tempfile.mkdtemp(prefix="elcaro-report-"))
    (out / "index.html").write_text(html)

    result = publish_report_directory(out, args.name)
    text = (result.get("content") or [{}])[0].get("text", "{}")
    try:
        deployed = json.loads(text)
    except json.JSONDecodeError:
        print("deploy response not json:", text[:200])
        return 1
    print(f"LIVE: {deployed.get('liveUrl')}")
    print(f"preview: {deployed.get('previewUrl')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
