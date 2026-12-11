import json
import sqlite3
import subprocess
import sys
from time import time

from examples.outreach_signed import _NAMESPACE, _canonical, _proposal


def test_signed_approval_is_exact_pinned_and_durable(tmp_path):
    key = tmp_path / "operator"
    subprocess.run(
        ["/usr/bin/ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)],
        check=True,
        capture_output=True,
    )
    trusted = tmp_path / "trusted"
    trusted.write_text("elcaro-operator " + key.with_suffix(".pub").read_text())
    envelope = tmp_path / "approval.json"
    journal = tmp_path / "journal.sqlite"

    def sign(proposal):
        return subprocess.run(
            ["/usr/bin/ssh-keygen", "-Y", "sign", "-n", _NAMESPACE, "-f", str(key)],
            input=_canonical(proposal),
            capture_output=True,
            check=True,
        ).stdout.decode("ascii")

    def apply(proposal, signature, signers=trusted):
        envelope.write_text(json.dumps({"proposal": proposal, "signature": signature}))
        return subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "examples.outreach_signed",
                "apply",
                "--approval",
                str(envelope),
                "--allowed-signers",
                str(signers),
                "--journal",
                str(journal),
            ],
            capture_output=True,
            text=True,
        )

    proposal = _proposal(issued_at=int(time()), nonce="a" * 64)
    sig = sign(proposal)
    changed = {**proposal, "action": {**proposal["action"], "message": "Changed after review."}}
    assert apply(changed, sig).returncode == 2
    altered_nonce = {**proposal, "nonce": "b" * 64}
    assert apply(altered_nonce, sig).returncode == 2
    other = tmp_path / "other"
    other.write_text("different-operator " + key.with_suffix(".pub").read_text())
    assert apply(proposal, sig, other).returncode == 2
    expired = _proposal(issued_at=int(time()) - 180, nonce="c" * 64)
    assert apply(expired, sign(expired)).returncode == 2
    assert not journal.exists()
    assert apply(proposal, sig).returncode == 0
    assert apply(proposal, sig).returncode == 2
    with sqlite3.connect(journal) as db:
        assert db.execute("SELECT nonce FROM fake_replies").fetchall() == [("a" * 64,)]


def test_sign_refuses_piped_approval(tmp_path):
    output = tmp_path / "approval.json"
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "examples.outreach_signed",
            "sign",
            "--key",
            str(tmp_path / "unused"),
            "--output",
            str(output),
        ],
        input="approve once\n",
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2 and not output.exists()
