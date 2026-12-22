"""Offline and live verification of redteam evidence journals.

A journal verdict is only as strong as its replay. This module recomputes
the SHA-256 chain, re-hashes every saved artifact, and — with ``--live`` —
re-sends the recorded request target and compares the status and body
contract against what the journal claims. Volatile headers (Date, Server)
make raw-response hashing useless across runs, so the live contract is
status + recorded body preview; the offline artifacts stay byte-exact.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import socket
import ssl
import time
from dataclasses import dataclass, field
from pathlib import Path

from redteam.evidence import GENESIS, record_sha256


@dataclass
class ChainReport:
    ok: bool = True
    checked: int = 0
    failures: list[str] = field(default_factory=list)


@dataclass
class ArtifactReport:
    ok: bool = True
    checked: int = 0
    failures: list[str] = field(default_factory=list)


@dataclass
class ReplayResult:
    target: str
    label: str
    status_expected: int
    status_actual: int
    body_matched: bool
    elapsed_ms: int

    @property
    def matched(self) -> bool:
        return self.status_expected == self.status_actual and self.body_matched


def load_records(path: Path) -> list[dict]:
    records = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            records.append(json.loads(line))
    return records


def verify_chain(records: list[dict]) -> ChainReport:
    report = ChainReport()
    previous = GENESIS
    for index, record in enumerate(records):
        report.checked += 1
        label = f"record {index} ({record.get('event', '?')})"
        if record.get("prev_sha256") != previous:
            report.failures.append(f"{label}: prev_sha256 does not link to previous record")
            report.ok = False
        recomputed = record_sha256(record)
        if record.get("sha256") != recomputed:
            report.failures.append(f"{label}: sha256 mismatch (content changed after writing)")
            report.ok = False
        previous = record.get("sha256", "")
    return report


def _request_hash(request_file: Path) -> str:
    data = request_file.read_bytes()
    if data.endswith(b"\n"):
        data = data[:-1]
    return hashlib.sha256(data).hexdigest()


def verify_artifacts(records: list[dict]) -> ArtifactReport:
    report = ArtifactReport()
    for index, record in enumerate(records):
        artifact = record.get("artifact")
        if not artifact:
            continue
        label = f"record {index} ({record.get('event', '?')})"
        for role in ("request", "response"):
            path = Path(artifact.get(role, ""))
            expected = artifact.get(role + "_sha256", "")
            report.checked += 1
            if not path.is_file():
                report.failures.append(f"{label}: {role} artifact missing: {path}")
                report.ok = False
                continue
            actual = (
                _request_hash(path)
                if role == "request"
                else hashlib.sha256(path.read_bytes()).hexdigest()
            )
            if actual != expected:
                report.failures.append(f"{label}: {role} artifact hash mismatch: {path}")
                report.ok = False
    return report


def _parse_response(raw: bytes) -> tuple[int, bytes]:
    head, _, body = raw.partition(b"\r\n\r\n")
    status_line = head.split(b"\r\n", 1)[0].decode("latin-1", "replace")
    try:
        status = int(status_line.split(" ")[1])
    except (IndexError, ValueError):
        status = 0
    if b"transfer-encoding: chunked" in head.lower():
        body = _dechunk(body)
    return status, body


def _dechunk(body: bytes) -> bytes:
    out = b""
    while body:
        line, _, rest = body.partition(b"\r\n")
        try:
            size = int(line.split(b";", 1)[0], 16)
        except ValueError:
            return out + body
        if size == 0:
            return out
        out += rest[:size]
        body = rest[size + 2 :]
    return out


def _send(host: str, port: int, request: bytes, scheme: str, timeout: float) -> bytes:
    sock = socket.create_connection((host, port), timeout=timeout)
    try:
        if scheme == "https":
            context = ssl.create_default_context()
            sock = context.wrap_socket(sock, server_hostname=host)
        sock.settimeout(timeout)
        sock.sendall(request)
        chunks = []
        while True:
            chunk = sock.recv(65536)
            if not chunk:
                break
            chunks.append(chunk)
        return b"".join(chunks)
    finally:
        sock.close()


def replay(
    record: dict,
    host: str | None = None,
    port: int | None = None,
    scheme: str = "http",
    timeout: float = 10.0,
) -> ReplayResult:
    artifact = record.get("artifact")
    if not artifact:
        raise ValueError("record has no saved artifact to replay")
    request_file = Path(artifact["request"])
    path = request_file.read_text(encoding="utf-8")
    if path.endswith("\n"):
        path = path[:-1]
    target = host or record.get("target", "")
    if not target:
        raise ValueError("no host: pass --host or use a journal with target records")
    port = port or (443 if scheme == "https" else 80)
    request = (
        "GET "
        + path
        + " HTTP/1.1\r\nHost: "
        + target
        + "\r\nUser-Agent: elcaro-replay/1.0\r\nAccept: */*\r\nConnection: close\r\n\r\n"
    ).encode("ascii")
    started = time.perf_counter()
    raw = _send(target, port, request, scheme, timeout)
    elapsed_ms = round((time.perf_counter() - started) * 1000)
    status, body = _parse_response(raw)
    preview = record.get("body_preview", "")
    text = body.decode("utf-8", "replace")
    return ReplayResult(
        target=target,
        label=record.get("label", record.get("event", "?")),
        status_expected=int(record.get("status", 0)),
        status_actual=status,
        body_matched=(preview in text) if preview else True,
        elapsed_ms=elapsed_ms,
    )


def verify_journal(
    path: Path,
    live: bool = False,
    scheme: str = "http",
    host: str | None = None,
    live_limit: int | None = None,
    timeout: float = 10.0,
) -> tuple[ChainReport, ArtifactReport, list[ReplayResult]]:
    records = load_records(path)
    chain = verify_chain(records)
    artifacts = verify_artifacts(records)
    replay_results: list[ReplayResult] = []
    if live:
        for record in records:
            if not record.get("artifact"):
                continue
            if live_limit is not None and len(replay_results) >= live_limit:
                break
            try:
                replay_results.append(replay(record, host=host, scheme=scheme, timeout=timeout))
            except OSError as error:
                replay_results.append(
                    ReplayResult(record.get("target", ""), "network", 0, 0, False, 0)
                )
                replay_results[-1].label = f"network error: {error}"
    return chain, artifacts, replay_results


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify a redteam evidence journal")
    parser.add_argument("journal", help="journal JSONL path")
    parser.add_argument("--live", action="store_true", help="also re-run saved requests")
    parser.add_argument("--scheme", default="http", choices=["http", "https"])
    parser.add_argument("--host", help="override the host for live replay")
    parser.add_argument("--live-limit", type=int, help="max live replays")
    parser.add_argument("--timeout", type=float, default=10.0)
    args = parser.parse_args()

    chain, artifacts, replays = verify_journal(
        Path(args.journal),
        live=args.live,
        scheme=args.scheme,
        host=args.host,
        live_limit=args.live_limit,
        timeout=args.timeout,
    )
    print(
        json.dumps(
            {"chain": {"ok": chain.ok, "checked": chain.checked, "failures": chain.failures}},
            indent=2,
        )
    )
    print(
        json.dumps(
            {
                "artifacts": {
                    "ok": artifacts.ok,
                    "checked": artifacts.checked,
                    "failures": artifacts.failures,
                }
            },
            indent=2,
        )
    )
    for result in replays:
        print(
            json.dumps(
                {
                    "replay": result.label,
                    "target": result.target,
                    "status_expected": result.status_expected,
                    "status_actual": result.status_actual,
                    "body_matched": result.body_matched,
                    "matched": result.matched,
                    "elapsed_ms": result.elapsed_ms,
                }
            )
        )
    ok = chain.ok and artifacts.ok and all(r.matched for r in replays)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
