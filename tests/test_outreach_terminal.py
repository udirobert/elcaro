from dataclasses import replace
from io import StringIO

import pytest

from examples.outreach_approval import FakeReplyWriter, LocalApprovalGate
from examples.outreach_terminal import DEMO_REPLY, DEMO_SOURCE, confirm_reply


class Tty(StringIO):
    def isatty(self) -> bool:
        return True


def run(input_stream, *, output_stream=None, action=DEMO_REPLY, source_hash=None):
    output = Tty() if output_stream is None else output_stream
    gate = LocalApprovalGate()
    writer = FakeReplyWriter(consume=gate.consume)
    status = confirm_reply(
        action,
        source_permalink=DEMO_SOURCE,
        reviewed_source_sha256=DEMO_REPLY.source_sha256 if source_hash is None else source_hash,
        gate=gate,
        writer=writer,
        input_stream=input_stream,
        output_stream=output,
    )
    return status, writer.writes, output.getvalue()


def test_exact_preview_escapes_terminal_controls_and_approves_once():
    action = replace(DEMO_REPLY, message="Hi\x1b[2J\u202e\r\n!")
    status, writes, out = run(Tty("a\n"), action=action)
    assert status == 0 and writes == [action]
    assert "Hi\\u001b[2J\\u202e\\r\\n!" in out and "\x1b" not in out and "\u202e" not in out
    assert DEMO_REPLY.account_id in out and DEMO_REPLY.destination_id in out and DEMO_SOURCE in out


def test_edit_requires_fresh_preview_and_confirmation():
    status, writes, out = run(Tty("e\nEdited reply.\na\n"))
    assert status == 0 and writes == [replace(DEMO_REPLY, message="Edited reply.")]
    assert out.count("[a] Approve once") == 2
    assert out.index("Edited reply.") > out.index(DEMO_REPLY.message)
    assert run(Tty("e\nEdited reply.\n"))[:2] == (1, [])


@pytest.mark.parametrize("choice", ["", "\n", "c\n", "yes\n", "a"])
def test_cancel_eof_and_invalid_input_never_write(choice):
    assert run(Tty(choice))[:2] == (1, [])


def test_rejects_piped_confirmation_and_mismatched_source():
    assert run(StringIO("a\n"))[:2] == (2, [])
    assert run(Tty("a\n"), output_stream=StringIO())[:2] == (2, [])
    assert run(Tty("a\n"), source_hash="b" * 64)[:2] == (2, [])
