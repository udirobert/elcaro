"""Interactive terminal preview for the offline public-reply demo."""

import hashlib
import json
import sys
from dataclasses import replace
from typing import TextIO

from examples.outreach_approval import (
    ApprovalDenied,
    FakeReplyWriter,
    LocalApprovalGate,
    PublicReply,
)

DEMO_SOURCE = "https://example.invalid/thread/demo-source"
DEMO_SOURCE_SHA256 = hashlib.sha256(b"Synthetic, pre-reviewed outreach source.").hexdigest()
DEMO_REPLY = PublicReply(
    "demo-account",
    "demo-thread",
    "Thanks for asking. The receipt includes all measured samples.",
    DEMO_SOURCE_SHA256,
)
_MAX_EDIT = 2_000


def _preview(
    action: PublicReply,
    *,
    source_permalink: str,
    output_stream: TextIO,
) -> None:
    print("Local simulation only - nothing can be posted.", file=output_stream)
    print("Exact reply preview (JSON-escaped):", file=output_stream)
    print(
        json.dumps(
            {
                "account_id": action.account_id,
                "destination_id": action.destination_id,
                "message": action.message,
                "source_permalink": source_permalink,
                "source_sha256": action.source_sha256,
            },
            ensure_ascii=True,
            indent=2,
        ),
        file=output_stream,
        flush=True,
    )


def confirm_reply(
    action: PublicReply,
    *,
    source_permalink: str,
    reviewed_source_sha256: str,
    gate: LocalApprovalGate,
    writer: FakeReplyWriter,
    input_stream: TextIO,
    output_stream: TextIO,
) -> int:
    if not input_stream.isatty() or not output_stream.isatty():
        print("Refusing approval without an interactive terminal.", file=output_stream)
        return 2

    try:
        while True:
            _preview(action, source_permalink=source_permalink, output_stream=output_stream)
            print(
                "[a] Approve once  [e] Edit message  [c] Cancel: ",
                end="",
                file=output_stream,
                flush=True,
            )
            choice = input_stream.readline(16)
            if choice == "a\n":
                # The bearer grant stays in-process, never in command arguments or stdout.
                token = gate.issue(action, reviewed_source_sha256=reviewed_source_sha256)
                writer.write(token, action)
                print(
                    "Approved once; fake writer recorded the reply locally. No post was sent.",
                    file=output_stream,
                )
                return 0
            if choice != "e\n":
                break
            print(
                "Replacement message (one line, empty cancels): ",
                end="",
                file=output_stream,
                flush=True,
            )
            line = input_stream.readline(_MAX_EDIT + 2)
            if not line.endswith("\n") or len(line) > _MAX_EDIT + 1 or not line.strip():
                break
            action = replace(action, message=line.removesuffix("\n"))
    except (EOFError, KeyboardInterrupt):
        pass
    except (ApprovalDenied, ValueError):
        print("Approval rejected. No post was sent.", file=output_stream)
        return 2

    print("Canceled. No reply was recorded.", file=output_stream)
    return 1


def main() -> int:
    gate = LocalApprovalGate()
    return confirm_reply(
        DEMO_REPLY,
        source_permalink=DEMO_SOURCE,
        reviewed_source_sha256=DEMO_SOURCE_SHA256,
        gate=gate,
        writer=FakeReplyWriter(consume=gate.consume),
        input_stream=sys.stdin,
        output_stream=sys.stdout,
    )


if __name__ == "__main__":
    raise SystemExit(main())
