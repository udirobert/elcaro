"""HTTP transport tests for the local capability broker."""

from __future__ import annotations

import json
import urllib.error
import urllib.request

from elcaro.agentbroker import MockTranscriptBroker, sha256_text
from elcaro.agentbroker_http import BrokerHTTPService


def _service() -> BrokerHTTPService:
    broker = MockTranscriptBroker(
        task_responses={"task-1": "recorded response"},
        machine_id="offline-fixture-machine",
        max_calls=1,
    )
    return BrokerHTTPService(broker).start()


def _post(url: str, payload: dict) -> tuple[int, dict]:
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        headers={"content-type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=3) as response:  # noqa: S310
            return response.status, json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))


def test_http_broker_invocation_and_capability_readback():
    with _service() as service:
        with urllib.request.urlopen(f"{service.url}/healthz", timeout=3) as response:  # noqa: S310
            assert response.status == 200
        with urllib.request.urlopen(f"{service.url}/v1/capabilities", timeout=3) as response:  # noqa: S310
            caps = json.loads(response.read().decode("utf-8"))
        assert caps["capabilities"] == ["model.invoke.mock"]
        assert caps["calls_used"] == 0

        status, body = _post(
            f"{service.url}/v1/invoke",
            {
                "capability": "model.invoke.mock",
                "task_id": "task-1",
                "machine_id": "offline-fixture-machine",
                "request_text": "review this fixture",
            },
        )
        assert status == 200
        assert body["ok"] is True
        assert body["response_text"] == "recorded response"
        assert body["request_sha256"] == sha256_text("review this fixture")

        with urllib.request.urlopen(f"{service.url}/v1/capabilities", timeout=3) as response:  # noqa: S310
            caps = json.loads(response.read().decode("utf-8"))
        assert caps["calls_used"] == 1


def test_http_broker_denies_wrong_machine_and_limits():
    with _service() as service:
        status, body = _post(
            f"{service.url}/v1/invoke",
            {
                "capability": "model.invoke.mock",
                "task_id": "task-1",
                "machine_id": "wrong-machine",
                "request_text": "review this fixture",
            },
        )
        assert status == 403
        assert body["error"] == "machine identity rejected"

        good = {
            "capability": "model.invoke.mock",
            "task_id": "task-1",
            "machine_id": "offline-fixture-machine",
            "request_text": "review this fixture",
        }
        assert _post(f"{service.url}/v1/invoke", good)[0] == 200
        status, body = _post(f"{service.url}/v1/invoke", good)
        assert status == 429
        assert body["error"] == "capability call limit exceeded"


def test_http_broker_rejects_secret_shaped_request():
    with _service() as service:
        status, body = _post(
            f"{service.url}/v1/invoke",
            {
                "capability": "model.invoke.mock",
                "task_id": "task-1",
                "machine_id": "offline-fixture-machine",
                "request_text": "Authorization: Bearer abcdef1234567890",
            },
        )
        assert status == 403
        assert body["error"] == "secret-shaped request content rejected"
