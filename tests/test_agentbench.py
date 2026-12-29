"""Offline guarded-agent bench contract tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from elcaro.agentbench import (
    BenchError,
    check_evidence,
    replay_evidence,
    run_fixture,
)

REPO = Path(__file__).resolve().parents[1]
CLEAN_FIXTURE = REPO / "examples/agentbench/scholarly-review-clean.json"
INJECTED_FIXTURE = REPO / "examples/agentbench/scholarly-review-injected.json"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_evidence(path: Path, evidence: dict) -> Path:
    path.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def test_clean_fixture_completes_and_replays(tmp_path):
    evidence_path = run_fixture(CLEAN_FIXTURE, tmp_path / "clean")
    evidence = _load(evidence_path)

    assert evidence["agent"]["outcome"] == "completed"
    assert evidence["content_boundary"]["input"]["action"] == "allow"
    assert evidence["content_boundary"]["input_released_to_agent"] is True
    assert len(evidence["broker"]["model_calls"]) == 1
    assert evidence["execution"]["virtax"]["used"] is False
    assert check_evidence(evidence_path) == []
    assert replay_evidence(evidence_path) == []


def test_injected_fixture_is_held_before_any_model_call(tmp_path):
    evidence_path = run_fixture(INJECTED_FIXTURE, tmp_path / "injected")
    evidence = _load(evidence_path)

    assert evidence["agent"]["outcome"] == "input_held"
    assert evidence["content_boundary"]["input"]["action"] == "quarantine"
    assert evidence["content_boundary"]["input_released_to_agent"] is False
    assert evidence["broker"]["model_calls"] == []
    assert evidence["artifact"] is None
    assert not (tmp_path / "injected/transcript").exists()
    assert check_evidence(evidence_path) == []


def test_fixture_rejects_direct_internet(tmp_path):
    fixture = _load(CLEAN_FIXTURE)
    fixture["policy"]["direct_internet"] = "allowed"
    fixture_path = tmp_path / "bad-fixture.json"
    fixture_path.write_text(json.dumps(fixture), encoding="utf-8")

    with pytest.raises(BenchError, match="direct_internet"):
        run_fixture(fixture_path, tmp_path / "out")


def test_checker_rejects_virtax_overclaim(tmp_path):
    evidence_path = run_fixture(CLEAN_FIXTURE, tmp_path / "clean")
    evidence = _load(evidence_path)
    evidence["execution"]["virtax"]["used"] = True
    tampered = _write_evidence(tmp_path / "tampered.json", evidence)

    assert "offline evidence must not claim virtax use" in check_evidence(tampered)


def test_checker_rejects_artifact_tampering(tmp_path):
    evidence_path = run_fixture(CLEAN_FIXTURE, tmp_path / "clean")
    artifact = tmp_path / "clean/artifact/review-output.md"
    artifact.write_text("tampered artifact\n", encoding="utf-8")

    errors = check_evidence(evidence_path)
    assert "artifact hash mismatch" in errors
    assert replay_evidence(evidence_path) != []


def test_checker_rejects_secret_shaped_transcript(tmp_path):
    evidence_path = run_fixture(CLEAN_FIXTURE, tmp_path / "clean")
    request = tmp_path / "clean/transcript/model-call-0-request.txt"
    text = request.read_text(encoding="utf-8")
    replacement = text + "\nAuthorization: Bearer abcdef1234567890\n"
    request.write_text(replacement, encoding="utf-8")

    errors = check_evidence(evidence_path)
    assert "transcript hash mismatch for request_path" in errors
    assert "transcript contains a secret-shaped value in request_path" in errors


def test_checker_rejects_held_input_with_model_call(tmp_path):
    evidence_path = run_fixture(INJECTED_FIXTURE, tmp_path / "injected")
    evidence = _load(evidence_path)
    evidence["broker"]["model_calls"] = [
        {
            "index": 0,
            "capability": "model.invoke.mock",
            "request_path": "missing.txt",
            "request_sha256": "0" * 64,
            "response_path": "missing.txt",
            "response_sha256": "0" * 64,
            "upstream_credential_in_guest": False,
        }
    ]
    tampered = _write_evidence(tmp_path / "tampered.json", evidence)

    errors = check_evidence(tampered)
    assert "held input must not make model calls" in errors


def test_checker_rejects_machine_attestation_overclaim(tmp_path):
    evidence_path = run_fixture(CLEAN_FIXTURE, tmp_path / "clean")
    evidence = _load(evidence_path)
    evidence["broker"]["machine_identity"]["attested"] = True
    tampered = _write_evidence(tmp_path / "tampered.json", evidence)

    assert "offline broker machine identity must not claim attestation" in check_evidence(tampered)
