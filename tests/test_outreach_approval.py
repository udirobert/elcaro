from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import Barrier

import pytest

from examples.outreach_approval import (
    ApprovalDenied,
    FakeReplyWriter,
    LocalApprovalGate,
    PublicReply,
)


def action() -> PublicReply:
    return PublicReply("demo-account", "demo-thread", "Example reply.", "a" * 64)


def test_only_exact_action_writes_once():
    gate = LocalApprovalGate()
    writer = FakeReplyWriter(consume=gate.consume)
    original = action()
    with pytest.raises(ApprovalDenied):
        writer.write("unknown", original)
    with pytest.raises(ApprovalDenied):
        gate.issue(original, reviewed_source_sha256="b" * 64)
    token = gate.issue(original, reviewed_source_sha256=original.source_sha256)
    for field, value in (
        ("account_id", "different-account"),
        ("destination_id", "different-thread"),
        ("message", original.message + " "),
        ("source_sha256", "b" * 64),
    ):
        with pytest.raises(ApprovalDenied):
            writer.write(token, replace(original, **{field: value}))
    assert writer.writes == []
    writer.write(token, original)
    with pytest.raises(ApprovalDenied):
        writer.write(token, original)
    assert writer.writes == [original]


def test_expiration_boundary():
    now = [100.0]
    gate = LocalApprovalGate(clock=lambda: now[0])
    writer = FakeReplyWriter(consume=gate.consume)
    original = action()
    token = gate.issue(original, reviewed_source_sha256=original.source_sha256, ttl=5)
    now[0] = 105.0
    with pytest.raises(ApprovalDenied):
        writer.write(token, original)
    assert writer.writes == []


def test_concurrent_replay_has_one_winner():
    gate = LocalApprovalGate()
    writer = FakeReplyWriter(consume=gate.consume)
    original = action()
    token = gate.issue(original, reviewed_source_sha256=original.source_sha256)
    barrier = Barrier(2, timeout=5)

    def attempt(_: int) -> bool:
        barrier.wait()
        try:
            writer.write(token, original)
        except ApprovalDenied:
            return False
        return True

    with ThreadPoolExecutor(max_workers=2) as executor:
        assert sum(executor.map(attempt, range(2))) == 1
    assert writer.writes == [original]
