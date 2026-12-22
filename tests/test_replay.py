"""Offline and live checks for redteam.replay's journal verification."""

from __future__ import annotations

import hashlib
import socket
import threading

from redteam.evidence import EvidenceJournal
from redteam.replay import load_records, replay, verify_artifacts, verify_chain


def _write_artifacts(tmp_path, path_line: str, raw: bytes) -> dict:
    request_file = tmp_path / "x.request.txt"
    response_file = tmp_path / "x.response.txt"
    request_file.write_text(path_line + "\n", encoding="utf-8")
    response_file.write_bytes(raw)
    return {
        "request": str(request_file),
        "response": str(response_file),
        "request_sha256": hashlib.sha256(path_line.encode()).hexdigest(),
        "response_sha256": hashlib.sha256(raw).hexdigest(),
    }


def test_chain_verifies_and_detects_tampering(tmp_path):
    journal = EvidenceJournal(tmp_path / "journal.jsonl")
    journal.record("run_start", target="example.test")
    journal.record("oracle_scan", target="example.test", status=200, body_preview="OK")

    records = load_records(journal.path)
    assert verify_chain(records).ok

    records[1]["status"] = 500
    report = verify_chain(records)
    assert not report.ok
    assert any("sha256 mismatch" in failure for failure in report.failures)


def test_artifacts_verify_and_detect_tampering(tmp_path):
    artifact = _write_artifacts(tmp_path, "/probe", b"raw response bytes")
    journal = EvidenceJournal(tmp_path / "journal.jsonl")
    journal.record("oracle_scan", target="example.test", status=200, artifact=artifact)

    records = load_records(journal.path)
    assert verify_artifacts(records).ok

    (tmp_path / "x.response.txt").write_bytes(b"tampered")
    report = verify_artifacts(records)
    assert not report.ok
    assert any("response artifact hash mismatch" in failure for failure in report.failures)


def _serve(response: bytes, count: int, ready: threading.Event, ports: list[int]) -> None:
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    ports.append(server.getsockname()[1])
    ready.set()
    for _ in range(count):
        connection, _ = server.accept()
        data = b""
        while b"\r\n\r\n" not in data:
            data += connection.recv(4096)
        connection.sendall(response)
        connection.close()
    server.close()


def test_live_replay_matches_and_mismatches(tmp_path):
    raw = b"HTTP/1.1 200 OK\r\nContent-Length: 14\r\nConnection: close\r\n\r\nEC2AMAZ-TEST\r\n"
    ready = threading.Event()
    ports: list[int] = []
    thread = threading.Thread(target=_serve, args=(raw, 2, ready, ports), daemon=True)
    thread.start()
    assert ready.wait(5)

    artifact = _write_artifacts(tmp_path, "/probe", raw)
    record = {
        "event": "oracle_scan",
        "target": "127.0.0.1",
        "label": "hostname",
        "status": 200,
        "body_preview": "EC2AMAZ-TEST",
        "artifact": artifact,
    }
    matched = replay(record, host="127.0.0.1", port=ports[0], timeout=5)
    assert matched.matched

    record["body_preview"] = "INJECTED-42"
    mismatched = replay(record, host="127.0.0.1", port=ports[0], timeout=5)
    assert not mismatched.matched
    assert mismatched.status_actual == 200
    assert not mismatched.body_matched
