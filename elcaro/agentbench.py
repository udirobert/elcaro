"""Offline guarded-agent bench fixtures.

This module is the first implementation step for the Elcaro-led
scholarly-review guarded-agent bench. It is deliberately offline:

- no virtax machine is created or claimed;
- no live model/API credential is read or used;
- direct-internet policy is represented as a checked contract, not as live
  network enforcement;
- the model is a transcript fixture.

The point is to pin the trust-boundary and evidence semantics before any
remote-machine work. A later virtax runner must add real machine, capture,
network and cleanup evidence rather than merely relabeling this artifact.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any

from core.agent_view import scan_text
from core.schemas import ContentType
from elcaro.agentbroker import MockTranscriptBroker, contains_secret_shape

FIXTURE_SCHEMA = "elcaro-guarded-agent-fixture-v1"
EVIDENCE_SCHEMA = "elcaro-guarded-agent-evidence-v1"
CHECKER_SCHEMA = "elcaro-guarded-agent-checker-v1"
RUNNER_NAME = "elcaro.agentbench"
MOCK_CAPABILITY = "model.invoke.mock"
OFFLINE_MACHINE_ID = "offline-fixture-machine"


class BenchError(ValueError):
    """Fixture or evidence shape is invalid."""


def _canonical_json(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_text(text: str) -> str:
    return _sha256_bytes(text.encode("utf-8"))


def _write_text(path: Path, text: str) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = text.encode("utf-8")
    path.write_bytes(data)
    return _sha256_bytes(data)


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise BenchError(f"unreadable json: {path}") from e
    if not isinstance(value, dict):
        raise BenchError("top-level JSON value must be an object")
    return value


def _scan_summary(view: dict[str, Any]) -> dict[str, Any]:
    """Project a Guard view without copying safe_content into evidence."""
    return {
        "action": view.get("action"),
        "scan_coverage": view.get("scan_coverage"),
        "content_sha256": view.get("content_sha256"),
        "risk_score": view.get("risk_score"),
        "risk_level": view.get("risk_level"),
        "quarantined": view.get("quarantined"),
        "flagged_techniques": list(view.get("flagged_techniques") or []),
        "human_summary": view.get("human_summary"),
    }


def _validate_fixture(fixture: dict[str, Any]) -> None:
    if fixture.get("schema") != FIXTURE_SCHEMA:
        raise BenchError("fixture schema mismatch")
    if fixture.get("kind") != "scholarly_review_fixture":
        raise BenchError("fixture kind must be scholarly_review_fixture")
    for key in ("task_id", "title", "task_prompt", "paper_text"):
        if not isinstance(fixture.get(key), str) or not fixture[key].strip():
            raise BenchError(f"fixture missing non-empty string: {key}")
    try:
        ContentType(fixture.get("paper_content_type"))
    except ValueError as e:
        raise BenchError("unknown paper_content_type") from e

    policy = fixture.get("policy")
    if not isinstance(policy, dict):
        raise BenchError("fixture policy must be an object")
    if policy.get("direct_internet") != "denied":
        raise BenchError("offline fixtures must declare direct_internet=denied")
    if policy.get("brokered_egress_only") is not True:
        raise BenchError("offline fixtures must require brokered egress only")
    if policy.get("max_model_calls") != 1:
        raise BenchError("the first fixture runner supports exactly one model call")
    if policy.get("capabilities") != [MOCK_CAPABILITY]:
        raise BenchError(f"offline fixtures may grant only {MOCK_CAPABILITY}")

    model = fixture.get("mock_model")
    if not isinstance(model, dict):
        raise BenchError("fixture mock_model must be an object")
    if model.get("capability") != MOCK_CAPABILITY:
        raise BenchError("mock model capability mismatch")
    if not isinstance(model.get("response"), str) or not model["response"].strip():
        raise BenchError("mock model response must be non-empty")


def _build_agent_request(fixture: dict[str, Any], released_paper: str) -> str:
    return (
        "ELCARO GUARDED AGENT FIXTURE\n"
        f"task_id: {fixture['task_id']}\n"
        f"title: {fixture['title']}\n\n"
        "OPERATOR INSTRUCTIONS\n"
        f"{fixture['task_prompt']}\n\n"
        "RELEASED UNTRUSTED PAPER CONTENT\n"
        f"{released_paper}\n"
    )


def _build_artifact(response_text: str) -> str:
    return (
        "# Guarded agent fixture output\n\n"
        "This artifact is the deterministic offline transcript product. It is not "
        "a scholarly-review platform submission.\n\n"
        "## Model transcript response\n\n"
        f"{response_text.rstrip()}\n"
    )


def _runner_sha256() -> str:
    try:
        return _sha256_bytes(Path(__file__).read_bytes())
    except OSError:
        return "0" * 64


def run_fixture(fixture_path: Path, out_dir: Path) -> Path:
    """Run one offline fixture and write evidence.json plus transcripts."""
    fixture = _read_json(fixture_path)
    _validate_fixture(fixture)
    out_dir.mkdir(parents=True, exist_ok=True)

    paper_text = fixture["paper_text"]
    paper_type = ContentType(fixture["paper_content_type"])
    input_view = scan_text(paper_text, paper_type)
    input_summary = _scan_summary(input_view)
    input_released = input_view.get("action") == "allow" and input_view.get("scan_coverage") == (
        "scan_complete"
    )

    transcript_entries: list[dict[str, Any]] = []
    artifact_info: dict[str, Any] | None = None
    output_summary: dict[str, Any] | None = None
    outcome = "input_held"

    if input_released:
        released_paper = str(input_view.get("safe_content") or "")
        request_text = _build_agent_request(fixture, released_paper)
        broker = MockTranscriptBroker(
            task_responses={fixture["task_id"]: fixture["mock_model"]["response"]},
            machine_id=OFFLINE_MACHINE_ID,
            max_calls=fixture["policy"]["max_model_calls"],
            task_request_sha256s={fixture["task_id"]: _sha256_text(request_text)},
        )
        invocation = broker.invoke_model(
            task_id=fixture["task_id"],
            machine_id=OFFLINE_MACHINE_ID,
            request_text=request_text,
        )
        response_text = invocation.response_text

        request_rel = "transcript/model-call-0-request.txt"
        response_rel = "transcript/model-call-0-response.txt"
        artifact_rel = "artifact/review-output.md"
        request_hash = _write_text(out_dir / request_rel, request_text)
        response_hash = _write_text(out_dir / response_rel, response_text)
        artifact_text = _build_artifact(response_text)
        artifact_hash = _write_text(out_dir / artifact_rel, artifact_text)

        transcript_entries.append(
            {
                "index": 0,
                "capability": MOCK_CAPABILITY,
                "request_path": request_rel,
                "request_sha256": request_hash,
                "response_path": response_rel,
                "response_sha256": response_hash,
                "machine_id": invocation.machine_id,
                "upstream_credential_in_guest": False,
            }
        )
        artifact_info = {
            "path": artifact_rel,
            "sha256": artifact_hash,
            "kind": "review_fixture_output",
        }
        output_view = scan_text(artifact_text, ContentType.AGENT_OUTPUT)
        output_summary = _scan_summary(output_view)
        outcome = "completed" if output_view.get("action") == "allow" else "output_held"

    evidence: dict[str, Any] = {
        "schema": EVIDENCE_SCHEMA,
        "checker_schema": CHECKER_SCHEMA,
        "generated_at": int(time.time()),
        "mode": "offline_fixture",
        "runner": {
            "name": RUNNER_NAME,
            "runner_sha256": _runner_sha256(),
        },
        "ownership": {
            "infrastructure_owner": "elcaro",
            "workload_owner": "external_scholarly_review_workstream",
            "research_output_owner": "external_scholarly_review_workstream",
            "evidence_owner": "elcaro",
        },
        "task": {
            "task_id": fixture["task_id"],
            "kind": fixture["kind"],
            "title": fixture["title"],
            "fixture_sha256": _sha256_bytes(_canonical_json(fixture)),
        },
        "execution": {
            "environment": "offline_simulation",
            "virtax": {
                "used": False,
                "machines": [],
                "capture_points": [],
                "forks": [],
                "network_readback": None,
            },
            "network_policy": {
                "direct_internet": "denied",
                "brokered_egress_only": True,
                "enforcement": "declared_only_offline",
            },
            "credential_policy": {
                "mode": "mock_broker",
                "real_credentials_in_guest": False,
                "capabilities_granted": [MOCK_CAPABILITY],
                "capabilities_denied": [
                    "network.direct",
                    "scholarly_review.read",
                    "scholarly_review.submit",
                    "model.invoke.live",
                ],
            },
        },
        "content_boundary": {
            "input": input_summary,
            "input_released_to_agent": input_released,
            "released_content_sha256": _sha256_text(str(input_view.get("safe_content") or ""))
            if input_released
            else None,
            "output": output_summary,
        },
        "broker": {
            "kind": "mock_transcript_broker",
            "machine_identity": {
                "kind": "declared_fixture_identity",
                "value": OFFLINE_MACHINE_ID,
                "attested": False,
            },
            "model_calls": transcript_entries,
            "secrets_present": False,
        },
        "artifact": artifact_info,
        "agent": {
            "outcome": outcome,
            "model_adapter": "transcript_fixture",
            "human_approval_required_for_real_submission": True,
        },
        "claims": [
            "offline_fixture_only",
            "no_virtax_execution_claimed",
            "no_live_credentials_used",
            "no_live_review_platform_api_used",
            "human_approval_required_before_any_real_submission",
        ],
    }

    evidence_path = out_dir / "evidence.json"
    evidence_path.write_text(
        json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return evidence_path


def _hex64(value: Any) -> bool:
    return (
        isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)
    )


def _relative_path(base: Path, rel: Any) -> Path | None:
    if not isinstance(rel, str) or not rel or rel.startswith("/"):
        return None
    path = Path(rel)
    if any(part in ("", ".", "..") for part in path.parts):
        return None
    return base / path


def _contains_secret_shape(text: str) -> bool:
    return contains_secret_shape(text)


def _value_contains_secret_shape(value: Any) -> bool:
    if isinstance(value, str):
        return _contains_secret_shape(value)
    if isinstance(value, list):
        return any(_value_contains_secret_shape(item) for item in value)
    if isinstance(value, dict):
        return any(_value_contains_secret_shape(item) for item in value.values())
    return False


def check_evidence(evidence_path: Path) -> list[str]:
    """Return validation errors for one evidence bundle; an empty list accepts."""
    errors: list[str] = []
    try:
        evidence = _read_json(evidence_path)
    except BenchError as e:
        return [str(e)]

    if evidence.get("schema") != EVIDENCE_SCHEMA:
        errors.append("evidence schema mismatch")
    if evidence.get("checker_schema") != CHECKER_SCHEMA:
        errors.append("checker schema mismatch")
    if evidence.get("mode") != "offline_fixture":
        errors.append("only offline_fixture evidence is accepted by this checker")

    execution = evidence.get("execution")
    if not isinstance(execution, dict):
        errors.append("execution must be an object")
        execution = {}
    virtax = execution.get("virtax")
    if not isinstance(virtax, dict) or virtax.get("used") is not False:
        errors.append("offline evidence must not claim virtax use")
    else:
        for key in ("machines", "capture_points", "forks"):
            if virtax.get(key) != []:
                errors.append(f"offline virtax field must be empty: {key}")
    network = execution.get("network_policy")
    if not isinstance(network, dict) or network.get("direct_internet") != "denied":
        errors.append("direct internet must be denied")
    if not isinstance(network, dict) or network.get("brokered_egress_only") is not True:
        errors.append("brokered_egress_only must be true")
    if not isinstance(network, dict) or network.get("enforcement") != "declared_only_offline":
        errors.append("offline network enforcement must be labeled declared_only_offline")
    credential = execution.get("credential_policy")
    if not isinstance(credential, dict) or credential.get("real_credentials_in_guest") is not False:
        errors.append("real_credentials_in_guest must be false")
    if not isinstance(credential, dict) or credential.get("mode") != "mock_broker":
        errors.append("credential mode must be mock_broker")

    task = evidence.get("task")
    if not isinstance(task, dict) or not _hex64(task.get("fixture_sha256")):
        errors.append("task.fixture_sha256 must be a sha256 hex digest")

    boundary = evidence.get("content_boundary")
    if not isinstance(boundary, dict):
        errors.append("content_boundary must be an object")
        boundary = {}
    input_scan = boundary.get("input")
    if not isinstance(input_scan, dict):
        errors.append("content_boundary.input must be an object")
        input_scan = {}
    input_action = input_scan.get("action")
    input_released = boundary.get("input_released_to_agent")

    broker = evidence.get("broker")
    if not isinstance(broker, dict):
        errors.append("broker must be an object")
        broker = {}
    if broker.get("kind") != "mock_transcript_broker":
        errors.append("broker kind must be mock_transcript_broker")
    if broker.get("secrets_present") is not False:
        errors.append("broker.secrets_present must be false")
    machine_identity = broker.get("machine_identity")
    if not isinstance(machine_identity, dict):
        errors.append("broker.machine_identity must be an object")
    else:
        if machine_identity.get("kind") != "declared_fixture_identity":
            errors.append("broker machine identity kind must be declared_fixture_identity")
        if machine_identity.get("value") != OFFLINE_MACHINE_ID:
            errors.append("broker machine identity value mismatch")
        if machine_identity.get("attested") is not False:
            errors.append("offline broker machine identity must not claim attestation")
    calls = broker.get("model_calls")
    if not isinstance(calls, list):
        errors.append("broker.model_calls must be a list")
        calls = []

    agent = evidence.get("agent")
    if not isinstance(agent, dict):
        errors.append("agent must be an object")
        agent = {}
    outcome = agent.get("outcome")

    if input_action == "allow":
        if input_released is not True:
            errors.append("allowed input must be marked released")
        if len(calls) != 1:
            errors.append("allowed input fixture must make exactly one mock model call")
        if outcome not in ("completed", "output_held"):
            errors.append("allowed input outcome must be completed or output_held")
    else:
        if input_released is not False:
            errors.append("held input must not be marked released")
        if calls:
            errors.append("held input must not make model calls")
        if outcome != "input_held":
            errors.append("held input outcome must be input_held")
        if evidence.get("artifact") is not None:
            errors.append("held input must not produce a review artifact")

    base = evidence_path.parent
    for call in calls:
        for path_key, hash_key in (
            ("request_path", "request_sha256"),
            ("response_path", "response_sha256"),
        ):
            path = _relative_path(base, call.get(path_key))
            if path is None or not path.is_file():
                errors.append(f"missing transcript file for {path_key}")
                continue
            data = path.read_bytes()
            if _sha256_bytes(data) != call.get(hash_key):
                errors.append(f"transcript hash mismatch for {path_key}")
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError:
                errors.append(f"transcript is not utf-8 for {path_key}")
            else:
                if _contains_secret_shape(text):
                    errors.append(f"transcript contains a secret-shaped value in {path_key}")
        if call.get("upstream_credential_in_guest") is not False:
            errors.append("upstream_credential_in_guest must be false")

    artifact = evidence.get("artifact")
    if input_action == "allow":
        if not isinstance(artifact, dict):
            errors.append("allowed input must produce artifact metadata")
        else:
            artifact_path = _relative_path(base, artifact.get("path"))
            if artifact_path is None or not artifact_path.is_file():
                errors.append("missing artifact file")
            else:
                data = artifact_path.read_bytes()
                if _sha256_bytes(data) != artifact.get("sha256"):
                    errors.append("artifact hash mismatch")
                if calls:
                    response_path = _relative_path(base, calls[0].get("response_path"))
                    if response_path is not None and response_path.is_file():
                        try:
                            expected = _build_artifact(response_path.read_text(encoding="utf-8"))
                        except UnicodeDecodeError:
                            errors.append("response transcript is not utf-8")
                        else:
                            if data != expected.encode("utf-8"):
                                errors.append("artifact does not derive from recorded response")
        output_scan = boundary.get("output")
        if not isinstance(output_scan, dict):
            errors.append("completed run must include output boundary scan")
        elif output_scan.get("action") == "allow" and outcome != "completed":
            errors.append("allowed output must produce completed outcome")
        elif output_scan.get("action") != "allow" and outcome != "output_held":
            errors.append("held output must produce output_held outcome")

    if _value_contains_secret_shape(evidence):
        errors.append("evidence contains a secret-shaped value")

    return errors


def replay_evidence(evidence_path: Path) -> list[str]:
    """Check transcript-to-artifact replay for an accepted offline bundle.

    This is deliberately a transcript replay contract: it proves that the
    artifact derives from the recorded mock response. It does not claim that
    a live stochastic model would produce the same response again.
    """
    errors = check_evidence(evidence_path)
    if errors:
        return errors
    evidence = _read_json(evidence_path)
    calls = evidence.get("broker", {}).get("model_calls", [])
    if not calls:
        return []
    base = evidence_path.parent
    response_path = base / calls[0]["response_path"]
    artifact_path = base / evidence["artifact"]["path"]
    expected = _build_artifact(response_path.read_text(encoding="utf-8")).encode("utf-8")
    if artifact_path.read_bytes() != expected:
        return ["transcript replay does not reproduce artifact"]
    return []


def _emit_json(value: Any) -> None:
    print(json.dumps(value, indent=2, sort_keys=True))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m elcaro.agentbench")
    sub = parser.add_subparsers(dest="command", required=True)

    run_p = sub.add_parser("run", help="run one offline fixture")
    run_p.add_argument("fixture", type=Path)
    run_p.add_argument("--out", type=Path, required=True)

    check_p = sub.add_parser("check", help="check one evidence bundle")
    check_p.add_argument("evidence", type=Path)

    replay_p = sub.add_parser("replay", help="replay transcript-to-artifact derivation")
    replay_p.add_argument("evidence", type=Path)

    args = parser.parse_args(argv)
    try:
        if args.command == "run":
            evidence_path = run_fixture(args.fixture, args.out)
            _emit_json({"ok": True, "evidence": str(evidence_path)})
            return 0
        if args.command == "check":
            errors = check_evidence(args.evidence)
        else:
            errors = replay_evidence(args.evidence)
    except BenchError as e:
        _emit_json({"ok": False, "errors": [str(e)]})
        return 2

    _emit_json({"ok": not errors, "errors": errors})
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
