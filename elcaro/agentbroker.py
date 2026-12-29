"""Local capability-broker harness for guarded-agent fixtures.

The broker is the control-plane trust boundary in miniature. The agent does
not receive upstream credentials; it asks the broker to invoke one declared
capability. The first implementation is intentionally offline and mock-backed,
but the call shape is the one a later private-network/virtax broker can keep:

- machine identity is a declared control-plane identity, not attestation;
- capabilities are exact strings, not ambient authority;
- call counts are capped;
- secret-shaped request content is rejected;
- every accepted invocation returns request/response hashes for evidence.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

MOCK_MODEL_CAPABILITY = "model.invoke.mock"

_SECRET_PATTERNS = (
    re.compile(r"sk-[A-Za-z0-9_-]{12,}"),
    re.compile(r"nak_live_[A-Za-z0-9_-]{8,}"),
    re.compile(r"authorization\s*:", re.IGNORECASE),
    re.compile(r"bearer\s+[A-Za-z0-9._-]{12,}", re.IGNORECASE),
)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def contains_secret_shape(text: str) -> bool:
    """Return whether text resembles common credential material.

    This is a boundary tripwire, not a secret scanner guarantee. It exists so
    tests can prove that obvious credential-shaped content is rejected before
    transcript recording or model invocation.
    """
    return any(pattern.search(text) for pattern in _SECRET_PATTERNS)


class BrokerError(RuntimeError):
    """A capability invocation was denied or malformed."""


@dataclass(frozen=True)
class BrokerInvocation:
    """One accepted broker invocation, with evidence hashes."""

    capability: str
    task_id: str
    machine_id: str
    request_text: str
    response_text: str
    request_sha256: str
    response_sha256: str


class MockTranscriptBroker:
    """Offline capability broker backed by recorded per-task responses."""

    def __init__(
        self,
        *,
        task_responses: Mapping[str, str],
        machine_id: str,
        max_calls: int = 1,
        capability: str = MOCK_MODEL_CAPABILITY,
        task_request_sha256s: Mapping[str, str] | None = None,
    ) -> None:
        if not machine_id.strip():
            raise BrokerError("machine identity must be non-empty")
        if max_calls < 1:
            raise BrokerError("max_calls must be positive")
        if not capability.strip():
            raise BrokerError("capability must be non-empty")
        for task_id, response in task_responses.items():
            if not task_id.strip() or not response.strip():
                raise BrokerError("task responses must have non-empty task ids and responses")
        self._task_responses = MappingProxyType(dict(task_responses))
        request_hashes = dict(task_request_sha256s) if task_request_sha256s is not None else {}
        if task_request_sha256s is not None and set(request_hashes) != set(self._task_responses):
            raise BrokerError("task request hashes must match task response task ids")
        for digest in request_hashes.values():
            if not re.fullmatch(r"[0-9a-f]{64}", digest):
                raise BrokerError("task request hashes must be lowercase sha256 digests")
        self._task_request_sha256s = MappingProxyType(request_hashes)
        self.machine_id = machine_id
        self.max_calls = max_calls
        self.capability = capability
        self._invocations: list[BrokerInvocation] = []

    @property
    def invocations(self) -> tuple[BrokerInvocation, ...]:
        return tuple(self._invocations)

    def invoke(
        self,
        capability: str,
        *,
        task_id: str,
        machine_id: str,
        request_text: str,
    ) -> BrokerInvocation:
        """Invoke one granted capability or raise BrokerError before acting."""
        if capability != self.capability:
            raise BrokerError("capability denied")
        if machine_id != self.machine_id:
            raise BrokerError("machine identity rejected")
        if len(self._invocations) >= self.max_calls:
            raise BrokerError("capability call limit exceeded")
        if task_id not in self._task_responses:
            raise BrokerError("unknown task")
        if not request_text.strip() or "\x00" in request_text:
            raise BrokerError("unreadable request")
        request_sha256 = sha256_text(request_text)
        expected_request_sha256 = self._task_request_sha256s.get(task_id)
        if expected_request_sha256 is not None and request_sha256 != expected_request_sha256:
            raise BrokerError("request does not match granted task input")
        if contains_secret_shape(request_text):
            raise BrokerError("secret-shaped request content rejected")

        response_text = self._task_responses[task_id]
        invocation = BrokerInvocation(
            capability=capability,
            task_id=task_id,
            machine_id=machine_id,
            request_text=request_text,
            response_text=response_text,
            request_sha256=request_sha256,
            response_sha256=sha256_text(response_text),
        )
        self._invocations.append(invocation)
        return invocation

    def invoke_model(
        self,
        *,
        task_id: str,
        machine_id: str,
        request_text: str,
    ) -> BrokerInvocation:
        """Convenience wrapper for the single mock model capability."""
        return self.invoke(
            self.capability,
            task_id=task_id,
            machine_id=machine_id,
            request_text=request_text,
        )
