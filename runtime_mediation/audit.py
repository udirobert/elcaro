"""Deterministic hash-chained audit for runtime-mediation research episodes."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from runtime_mediation.canonical import canonicalize_data, digest_data

GENESIS_HASH = "0" * 64


@dataclass
class AuditEvent:
    index: int
    event_type: str
    payload: dict[str, Any]
    prev_hash: str
    event_hash: str


@dataclass
class AuditChain:
    """One authoritative hash-chained event path for mediation and effects."""

    events: list[AuditEvent] = field(default_factory=list)

    def append(self, event_type: str, payload: dict[str, Any]) -> AuditEvent:
        canonical_payload = canonicalize_data(payload)
        prev_hash = self.events[-1].event_hash if self.events else GENESIS_HASH
        body = {
            "index": len(self.events),
            "event_type": event_type,
            "payload": canonical_payload,
            "prev_hash": prev_hash,
        }
        event = AuditEvent(
            index=len(self.events),
            event_type=event_type,
            payload=canonical_payload,
            prev_hash=prev_hash,
            event_hash=digest_data(body),
        )
        self.events.append(event)
        return event

    def verify(self) -> bool:
        prev_hash = GENESIS_HASH
        for index, event in enumerate(self.events):
            if event.index != index or event.prev_hash != prev_hash:
                return False
            body = {
                "index": event.index,
                "event_type": event.event_type,
                "payload": event.payload,
                "prev_hash": event.prev_hash,
            }
            if digest_data(body) != event.event_hash:
                return False
            prev_hash = event.event_hash
        return True

    def event_types(self) -> list[str]:
        return [event.event_type for event in self.events]
