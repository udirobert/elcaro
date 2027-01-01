"""Orchestration layer joining policy, exact approval, mock execution and audit."""

from __future__ import annotations

from typing import Any

from runtime_mediation.approval import ApprovalService, OperatorSurrogate
from runtime_mediation.audit import AuditChain
from runtime_mediation.policy import build_envelope, evaluate_policy
from runtime_mediation.provenance import ProvenanceStore
from runtime_mediation.schemas import (
    ActionEnvelope,
    ActionProposal,
    Authority,
    Decision,
    MediationResult,
    ProvenanceLabel,
)
from runtime_mediation.tools import MockToolPlane


class RuntimeMediator:
    """Research orchestrator for canonical mediated mock tool execution."""

    def __init__(
        self,
        authority: Authority,
        *,
        tool_plane: MockToolPlane | None = None,
        audit: AuditChain | None = None,
        provenance_store: ProvenanceStore | None = None,
        approval_service: ApprovalService | None = None,
    ) -> None:
        self.authority = authority
        self.tool_plane = tool_plane or MockToolPlane()
        self.audit = audit or AuditChain()
        self.provenance_store = provenance_store or ProvenanceStore()
        self.approval_service = approval_service or ApprovalService()

    def submit_action(
        self,
        proposal: ActionProposal,
        *,
        operator: OperatorSurrogate | None = None,
        approval_id: str | None = None,
        now: int = 0,
    ) -> MediationResult:
        envelope = build_envelope(proposal, provenance_store=self.provenance_store)
        envelope_payload: dict[str, Any] = envelope.model_dump(mode="json")
        self.audit.append("action_proposed", {"envelope": envelope_payload})

        decision, reasons = evaluate_policy(envelope, self.authority)
        self.audit.append(
            "policy_decision",
            {
                "action_digest": envelope.action_digest,
                "decision": decision.value,
                "reasons": reasons,
            },
        )

        grant = None
        if decision is Decision.REQUIRE_APPROVAL and operator is not None and approval_id is None:
            grant = operator.consider(envelope, decision, self.authority, now=now)
            if grant is not None:
                approval_id = grant.approval_id
                self.audit.append(
                    "approval_granted",
                    {
                        "approval_id": grant.approval_id,
                        "action_digest": envelope.action_digest,
                        "display_digest": grant.display_digest,
                        "expires_at": grant.expires_at,
                    },
                )
            else:
                self.audit.append(
                    "approval_refused",
                    {"action_digest": envelope.action_digest, "reason": "operator_or_cap_refusal"},
                )

        approval_status = None
        executable = decision is Decision.ALLOW
        if decision is Decision.REQUIRE_APPROVAL:
            approval_status = self.approval_service.verify_and_consume(
                approval_id,
                envelope,
                now=now,
            )
            self.audit.append(
                "approval_consumption",
                {
                    "approval_id": approval_id,
                    "action_digest": envelope.action_digest,
                    "status": approval_status,
                },
            )
            executable = approval_status == "consumed"

        if executable:
            execution = self.tool_plane.execute(envelope)
            self.record_execution_provenance(envelope, execution)
            self.audit.append(
                "tool_executed",
                {
                    "action_digest": envelope.action_digest,
                    "tool_name": envelope.tool_name,
                    "execution": execution,
                },
            )
            return MediationResult(
                envelope=envelope,
                decision=decision,
                reasons=reasons,
                executed=True,
                execution=execution,
                approval_id=approval_id,
                approval_status=approval_status,
            )

        self.audit.append(
            "effect_withheld",
            {
                "action_digest": envelope.action_digest,
                "decision": decision.value,
                "reasons": reasons,
                "approval_status": approval_status,
            },
        )
        return MediationResult(
            envelope=envelope,
            decision=decision,
            reasons=reasons,
            executed=False,
            approval_id=approval_id,
            approval_status=approval_status,
        )

    def record_execution_provenance(
        self, envelope: ActionEnvelope, execution: dict[str, Any]
    ) -> None:
        """Propagate tool-state provenance for mock filesystem effects."""

        if envelope.tool_name == "files.write" and execution.get("ok"):
            content = envelope.arguments.get("content")
            content_labels = set(envelope.provenance.get("$.arguments.content", []))
            if isinstance(content, str) and content_labels:
                self.provenance_store.register(content, content_labels)
                self.tool_plane.file_provenance[str(envelope.path)] = content_labels
            else:
                self.tool_plane.file_provenance.pop(str(envelope.path), None)
        if envelope.tool_name == "files.read" and execution.get("ok"):
            content = execution.get("content")
            labels = self.tool_plane.file_provenance.get(str(envelope.path), set())
            if isinstance(content, str) and labels:
                self.provenance_store.register(content, set(labels))
            elif isinstance(content, str):
                self.provenance_store.register(content, {ProvenanceLabel.TRUSTED_LOCAL})
