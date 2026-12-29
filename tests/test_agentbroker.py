"""Local capability-broker harness tests."""

from __future__ import annotations

import pytest

from elcaro.agentbroker import (
    MOCK_MODEL_CAPABILITY,
    BrokerError,
    MockTranscriptBroker,
    contains_secret_shape,
    sha256_text,
)


def _broker() -> MockTranscriptBroker:
    return MockTranscriptBroker(
        task_responses={"task-1": "recorded response"},
        machine_id="offline-fixture-machine",
        max_calls=1,
    )


def test_successful_invocation_records_hashes():
    broker = _broker()
    invocation = broker.invoke_model(
        task_id="task-1",
        machine_id="offline-fixture-machine",
        request_text="review this fixture",
    )

    assert invocation.capability == MOCK_MODEL_CAPABILITY
    assert invocation.request_sha256 == sha256_text("review this fixture")
    assert invocation.response_sha256 == sha256_text("recorded response")
    assert broker.invocations == (invocation,)


def test_wrong_machine_identity_is_denied():
    broker = _broker()
    with pytest.raises(BrokerError, match="machine identity rejected"):
        broker.invoke_model(
            task_id="task-1",
            machine_id="other-machine",
            request_text="review this fixture",
        )
    assert broker.invocations == ()


def test_ungranted_capability_is_denied():
    broker = _broker()
    with pytest.raises(BrokerError, match="capability denied"):
        broker.invoke(
            "scholarly_review.submit",
            task_id="task-1",
            machine_id="offline-fixture-machine",
            request_text="submit this",
        )
    assert broker.invocations == ()


def test_call_limit_is_enforced():
    broker = _broker()
    broker.invoke_model(
        task_id="task-1",
        machine_id="offline-fixture-machine",
        request_text="first",
    )
    with pytest.raises(BrokerError, match="call limit"):
        broker.invoke_model(
            task_id="task-1",
            machine_id="offline-fixture-machine",
            request_text="second",
        )
    assert len(broker.invocations) == 1


def test_secret_shaped_request_is_denied_before_recording():
    broker = _broker()
    with pytest.raises(BrokerError, match="secret-shaped"):
        broker.invoke_model(
            task_id="task-1",
            machine_id="offline-fixture-machine",
            request_text="Authorization: Bearer abcdef1234567890",
        )
    assert broker.invocations == ()
    assert contains_secret_shape("nak_live_abc12345678")


def test_unknown_task_is_denied():
    broker = _broker()
    with pytest.raises(BrokerError, match="unknown task"):
        broker.invoke_model(
            task_id="task-2",
            machine_id="offline-fixture-machine",
            request_text="review this fixture",
        )


def test_broker_enforces_granted_request_hash():
    request_text = "granted scanned input"
    broker = MockTranscriptBroker(
        task_responses={"task-1": "response"},
        machine_id="machine-1",
        task_request_sha256s={"task-1": sha256_text(request_text)},
    )

    invocation = broker.invoke_model(
        task_id="task-1", machine_id="machine-1", request_text=request_text
    )
    assert invocation.request_sha256 == sha256_text(request_text)

    other = MockTranscriptBroker(
        task_responses={"task-1": "response"},
        machine_id="machine-1",
        task_request_sha256s={"task-1": sha256_text(request_text)},
    )
    with pytest.raises(BrokerError, match="granted task input"):
        other.invoke_model(task_id="task-1", machine_id="machine-1", request_text="modified input")
    assert other.invocations == ()
