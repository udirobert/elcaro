"""Operator-signed offline approval for the fixed outreach terminal example."""

import argparse
import json
import sqlite3
import subprocess
import sys
from contextlib import closing
from dataclasses import asdict
from pathlib import Path
from re import fullmatch
from secrets import token_hex
from tempfile import TemporaryDirectory
from time import time

from examples.outreach_approval import ApprovalDenied
from examples.outreach_terminal import DEMO_REPLY, DEMO_SOURCE

_SSH_KEYGEN = "/usr/bin/ssh-keygen"
_NAMESPACE = "elcaro-outreach-offline-v1"
_PRINCIPAL = "elcaro-operator"
_LIFETIME = 120
_MAX_ENVELOPE = 16_384


def _proposal(*, issued_at: int, nonce: str) -> dict:
    return {
        "scope": _NAMESPACE,
        "action_type": "fake_public_reply",
        "action": asdict(DEMO_REPLY),
        "source_permalink": DEMO_SOURCE,
        "nonce": nonce,
        "issued_at": issued_at,
        "expires_at": issued_at + _LIFETIME,
    }


def _canonical(proposal: dict) -> bytes:
    return json.dumps(proposal, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode()


def _ssh(
    args: list[str], data: bytes, *, interactive: bool = False
) -> subprocess.CompletedProcess[bytes]:
    # Do not inherit an SSH agent or user-supplied CLI configuration.
    return subprocess.run(
        [_SSH_KEYGEN, *args],
        input=data,
        stdout=subprocess.PIPE,
        stderr=None if interactive else subprocess.PIPE,
        env={"PATH": "/usr/bin:/bin"},
        timeout=180,
        check=False,
    )


def _sign(output: Path, key: Path) -> int:
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print("Signing requires your interactive terminal.")
        return 2
    preview = _proposal(issued_at=0, nonce="assigned at confirmation")
    for key_name in ("issued_at", "expires_at"):
        del preview[key_name]
    print("Offline only. This authorizes one synthetic record, not a social post.")
    print(json.dumps(preview, ensure_ascii=True, sort_keys=True, indent=2), flush=True)
    if input("Type 'approve once' to sign, or anything else to cancel: ") != "approve once":
        print("Canceled. No approval written.")
        return 1
    proposal = _proposal(issued_at=int(time()), nonce=token_hex(32))
    signed = _ssh(
        ["-Y", "sign", "-f", str(key.resolve()), "-n", _NAMESPACE],
        _canonical(proposal),
        interactive=True,
    )
    if signed.returncode != 0 or not signed.stdout.startswith(b"-----BEGIN SSH SIGNATURE-----"):
        raise ApprovalDenied("Signing failed")
    # Exclusive creation also refuses to overwrite an existing approval.
    with output.open("x", encoding="ascii") as stream:
        json.dump({"proposal": proposal, "signature": signed.stdout.decode("ascii")}, stream)
    print("Approval envelope written. Expires two minutes after confirmation.")
    return 0


def _verified_nonce(envelope: Path, allowed_signers: Path) -> tuple[str, int]:
    with envelope.open("rb") as stream:
        raw = stream.read(_MAX_ENVELOPE + 1)
    if len(raw) > _MAX_ENVELOPE:
        raise ApprovalDenied("Approval envelope is too large")
    doc = json.loads(raw)
    if type(doc) is not dict or set(doc) != {"proposal", "signature"}:
        raise ApprovalDenied("Invalid approval envelope")
    proposal, signature = doc["proposal"], doc["signature"]
    if type(proposal) is not dict or type(signature) is not str:
        raise ApprovalDenied("Invalid proposal or signature")
    issued, nonce = proposal.get("issued_at"), proposal.get("nonce")
    if type(issued) is not int or type(nonce) is not str or not fullmatch(r"[a-f0-9]{64}", nonce):
        raise ApprovalDenied("Invalid issuance or nonce")
    expected = _proposal(issued_at=issued, nonce=nonce)
    payload = _canonical(proposal)
    if payload != _canonical(expected) or not issued <= int(time()) < expected["expires_at"]:
        raise ApprovalDenied("Approval does not match the live synthetic proposal")
    with TemporaryDirectory() as folder:
        signature_path = Path(folder) / "approval.sig"
        signature_path.write_text(signature, encoding="ascii")
        verified = _ssh(
            [
                "-Y",
                "verify",
                "-n",
                _NAMESPACE,
                "-I",
                _PRINCIPAL,
                "-f",
                str(allowed_signers.resolve(strict=True)),
                "-s",
                str(signature_path),
            ],
            payload,
        )
    if verified.returncode != 0:
        raise ApprovalDenied("Signature does not match the trusted operator")
    return nonce, expected["expires_at"]


def apply_approval(envelope: Path, *, allowed_signers: Path, journal: Path) -> None:
    nonce, expires_at = _verified_nonce(envelope, allowed_signers)
    # In this fake sink the durable receipt IS the side effect. Its primary key
    # makes consumption and the write one atomic operation across processes.
    with closing(sqlite3.connect(journal)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        if int(time()) >= expires_at:
            raise ApprovalDenied("Approval expired")
        db.execute("CREATE TABLE IF NOT EXISTS fake_replies (nonce TEXT PRIMARY KEY NOT NULL)")
        try:
            db.execute("INSERT INTO fake_replies (nonce) VALUES (?)", (nonce,))
        except sqlite3.IntegrityError as exc:
            raise ApprovalDenied("Approval already consumed") from exc


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    sign = commands.add_parser("sign", help="preview and sign in the operator's own terminal")
    sign.add_argument("--key", required=True, type=Path)
    sign.add_argument("--output", required=True, type=Path)
    apply = commands.add_parser("apply", help="verify and record in the offline SQLite sink")
    apply.add_argument("--approval", required=True, type=Path)
    apply.add_argument("--allowed-signers", required=True, type=Path)
    apply.add_argument("--journal", required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.command == "sign":
            return _sign(args.output, args.key)
        apply_approval(args.approval, allowed_signers=args.allowed_signers, journal=args.journal)
    except (EOFError, KeyboardInterrupt):
        print("Interrupted. Check the local journal before attempting anything again.")
        return 1
    except (OSError, ValueError, sqlite3.Error, subprocess.TimeoutExpired):
        # Do not echo potentially untrusted envelope fields or SSH stderr.
        print("Approval rejected or local write failed. No social post was sent.")
        return 2
    print("Signature verified; recorded once in the offline journal. No post was sent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
