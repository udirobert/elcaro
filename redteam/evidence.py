"""Hash-linked JSONL evidence journal — writer and canonical hash.

The format: each record is a JSON object with ``ts``, ``event``,
``prev_sha256`` and event fields, hashed over its sorted-key compact JSON
(without the ``sha256`` field itself) and chained to the previous record.
``redteam.replay`` verifies the same contract, so keep both sides on
``record_sha256``.
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

GENESIS = "0" * 64


def record_sha256(payload: dict) -> str:
    canonical = json.dumps(
        {k: v for k, v in payload.items() if k != "sha256"},
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
    return hashlib.sha256(canonical).hexdigest()


class EvidenceJournal:
    """Hash-linked JSONL record of every oracle interaction."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._last = GENESIS

    def record(self, event: str, **fields) -> None:
        payload = {
            "ts": datetime.now(UTC).isoformat(timespec="milliseconds"),
            "event": event,
            "prev_sha256": self._last,
            **fields,
        }
        payload["sha256"] = record_sha256(payload)
        self._last = payload["sha256"]
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, sort_keys=True) + "\n")
