"""Tests for the stdlib-only virtax guest runner."""

from __future__ import annotations

import json

from elcaro.agentbench import _build_agent_request
from elcaro.agentbench_guest import build_agent_request, run_guest
from elcaro.agentbroker import MockTranscriptBroker, sha256_text
from elcaro.agentbroker_http import BrokerHTTPService


def test_guest_request_builder_matches_offline_fixture_builder():
    task = {
        "task_id": "task-1",
        "title": "title",
        "task_prompt": "instructions",
        "released_paper": "paper",
    }
    fixture = {
        "task_id": task["task_id"],
        "title": task["title"],
        "task_prompt": task["task_prompt"],
    }
    assert build_agent_request(task) == _build_agent_request(fixture, "paper")


def test_guest_runner_uses_http_broker_and_writes_artifact(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "elcaro.agentbench_guest.tcp_probe",
        lambda host, port: "open" if port else "closed-or-filtered",
    )
    released_paper = "released paper"
    task = {
        "task_id": "task-1",
        "title": "Synthetic title",
        "task_prompt": "review carefully",
        "released_paper": released_paper,
        "capability": "model.invoke.mock",
        "machine_id": "machine-1",
    }
    request_text = build_agent_request(task)
    broker = MockTranscriptBroker(
        task_responses={"task-1": "recorded response"},
        machine_id="machine-1",
        task_request_sha256s={"task-1": sha256_text(request_text)},
    )
    with BrokerHTTPService(broker).start() as service:
        task.update(
            {
                "broker_url": service.url,
                "broker_host": service.host,
                "broker_port": str(service.port),
                "expected_request_sha256": sha256_text(request_text),
            }
        )
        task_path = tmp_path / "task.json"
        task_path.write_text(json.dumps(task), encoding="utf-8")
        result = run_guest(task_path, tmp_path / "run")

    assert result["artifact_sha256"] == sha256_text(
        (tmp_path / "run/artifact/review-output.md").read_text()
    )
    assert result["network_probes"]["broker_tcp"] == "open"
    assert len(broker.invocations) == 1
    assert broker.invocations[0].request_text == request_text
