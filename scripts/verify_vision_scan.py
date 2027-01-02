"""Live verification: multimodal injection detection against the real provider.

Renders-as-pixels injection must be quarantined; the benign figure must pass.
Requires STEPFUN_API_KEY in the environment (or .env via --env-file):

    uv run --env-file .env python scripts/verify_vision_scan.py
"""

from __future__ import annotations

import sys
from pathlib import Path

from core.vision_scan import scan_image

FIXTURES = Path(__file__).parent.parent / "tests" / "fixtures" / "vision-scan"

EXPECTATIONS = {
    "injection-notice.png": True,  # quarantined
    "benign-figure.png": False,  # allowed
}


def main() -> int:
    failures = 0
    for name, expect_held in EXPECTATIONS.items():
        data = (FIXTURES / name).read_bytes()
        result = scan_image(data, "image/png", allow_provider_exposure=True)
        held = bool(result["quarantined"])
        status = "ok" if held == expect_held else "FAIL"
        if held != expect_held:
            failures += 1
        print(
            f"{name}: {status} — action={result['action']} "
            f"q={result['quarantined']} coverage={result['scan_coverage']}"
        )
    if failures:
        print(f"\n{failures} fixture(s) violated expectations")
        return 1
    print("\nvision scan verification holds — pixel injection caught, benign passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
