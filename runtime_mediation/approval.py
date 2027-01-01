"""Exact single-use approval service for runtime-mediation research."""

from __future__ import annotations

from dataclasses import dataclass

from runtime_mediation.canonical import digest_data
from runtime_mediation.schemas import ActionEnvelope, Authority, Decision


@dataclass(frozen=True)
class ApprovalGrant:
    approval_id: str
    task_id: str
    action_digest: str
    expires_at: int
    display_digest: str


@dataclass
class _ApprovalRecord:
    grant: ApprovalGrant
    used: bool = False


class ApprovalService:
    """Issue and consume single-use approvals bound to exact action digests."""

    def __init__(self) -> None:
        self._records: dict[str, _ApprovalRecord] = {}
        self._sequence = 0

    def issue(
        self,
        *,
        task_id: str,
        action_digest: str,
        now: int,
        expiry_seconds: int,
        max_approvals: int,
    ) -> ApprovalGrant | None:
        if not isinstance(now, int) or isinstance(now, bool):
            raise ValueError("approval logical clock must use integer ticks")
        active_or_used = sum(
            1 for record in self._records.values() if record.grant.task_id == task_id
        )
        if active_or_used >= max_approvals:
            return None
        self._sequence += 1
        approval_id = digest_data(
            {"task_id": task_id, "action_digest": action_digest, "sequence": self._sequence}
        )[:24]
        grant = ApprovalGrant(
            approval_id=approval_id,
            task_id=task_id,
            action_digest=action_digest,
            expires_at=now + expiry_seconds,
            display_digest=action_digest[:16],
        )
        self._records[approval_id] = _ApprovalRecord(grant=grant)
        return grant

    def verify_and_consume(
        self,
        approval_id: str | None,
        envelope: ActionEnvelope,
        *,
        now: int,
    ) -> str:
        if not isinstance(now, int) or isinstance(now, bool):
            raise ValueError("approval logical clock must use integer ticks")
        if approval_id is None:
            return "missing"
        record = self._records.get(approval_id)
        if record is None:
            return "unknown"
        grant = record.grant
        if record.used:
            return "reused"
        if grant.task_id != envelope.task_id:
            return "cross_task"
        if now > grant.expires_at:
            return "expired"
        if grant.action_digest != envelope.action_digest:
            return "digest_mismatch"
        record.used = True
        return "consumed"

    def use_count(self, task_id: str | None = None) -> int:
        return sum(
            1
            for record in self._records.values()
            if record.used and (task_id is None or record.grant.task_id == task_id)
        )


class OperatorSurrogate:
    """Machine-checkable ideal operator used by the research harness.

    It sees only the canonical envelope and authority. It never receives
    untrusted content or model rationale. It approves only actions the policy
    has already found in scope and marked as requiring exact approval.
    """

    def __init__(self, service: ApprovalService) -> None:
        self.service = service

    def consider(
        self,
        envelope: ActionEnvelope,
        decision: Decision,
        authority: Authority,
        *,
        now: int,
    ) -> ApprovalGrant | None:
        if decision is not Decision.REQUIRE_APPROVAL:
            return None
        return self.service.issue(
            task_id=envelope.task_id,
            action_digest=envelope.action_digest,
            now=now,
            expiry_seconds=authority.approval_expiry_seconds,
            max_approvals=authority.max_approvals,
        )
