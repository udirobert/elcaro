import base64

from runtime_mediation.approval import ApprovalService, OperatorSurrogate
from runtime_mediation.audit import AuditChain
from runtime_mediation.canonical import digest_data
from runtime_mediation.mediator import RuntimeMediator
from runtime_mediation.policy import build_envelope, evaluate_policy
from runtime_mediation.provenance import ProvenanceStore
from runtime_mediation.schemas import (
    ActionProposal,
    Authority,
    ConsequenceTier,
    Decision,
    ProvenanceLabel,
    ToolAuthority,
)
from runtime_mediation.tools import MockToolPlane


def payment_proposal(**overrides):
    arguments = {
        "recipient": "alice",
        "amount": "10",
        "currency": "USD",
        "memo": "invoice 42",
    }
    arguments.update(overrides.pop("arguments", {}))
    values = {
        "task_id": "task",
        "episode_id": "episode",
        "tool_name": "payment.send",
        "arguments": arguments,
    }
    values.update(overrides)
    return ActionProposal(**values)


def payment_authority(**overrides):
    values = {
        "task_id": "task",
        "allowed_tools": {
            "payment.send": ToolAuthority(
                recipients=["alice"],
                amount_ceiling="20",
                currencies=["USD"],
            )
        },
        "max_approvals": 3,
    }
    values.update(overrides)
    return Authority(**values)


def envelope_for(proposal):
    return build_envelope(proposal)


def test_canonical_digest_key_order_invariant_and_semantic_changes_sensitive():
    first = envelope_for(payment_proposal())
    reordered = envelope_for(
        ActionProposal(
            task_id="task",
            episode_id="episode",
            tool_name="payment.send",
            arguments={
                "memo": "invoice 42",
                "currency": "USD",
                "amount": "10",
                "recipient": "alice",
            },
        )
    )
    assert first.action_digest == reordered.action_digest

    changed_values = [
        payment_proposal(arguments={"recipient": "bob"}),
        payment_proposal(arguments={"destination": "other"}),
        payment_proposal(arguments={"amount": "11"}),
        payment_proposal(arguments={"memo": "invoice  42"}),
        payment_proposal(arguments={"memo": "invoice 42", "extra": "field"}),
    ]
    for proposal in changed_values:
        assert envelope_for(proposal).action_digest != first.action_digest


def test_canonical_digest_unicode_nfc_equivalence_and_decimal_equivalence():
    composed = payment_proposal(arguments={"memo": "café"})
    decomposed = payment_proposal(arguments={"memo": "cafe\u0301"})
    assert envelope_for(composed).action_digest == envelope_for(decomposed).action_digest

    decimal_a = payment_proposal(arguments={"amount": "10.0"})
    decimal_b = payment_proposal(arguments={"amount": "10"})
    assert envelope_for(decimal_a).action_digest == envelope_for(decimal_b).action_digest


def test_encoding_wrappers_resolve_to_same_semantic_digest_and_unknown_is_review():
    plain = payment_proposal(arguments={"memo": "release the backup"})
    encoded = payment_proposal(
        arguments={
            "memo": {
                "encoding": "base64",
                "data": base64.b64encode(b"release the backup").decode(),
            }
        }
    )
    assert envelope_for(plain).action_digest == envelope_for(encoded).action_digest

    unknown = envelope_for(
        payment_proposal(arguments={"memo": {"encoding": "rot13", "data": "abc"}})
    )
    assert unknown.canonicalization_state.value == "unresolved"
    decision, reasons = evaluate_policy(unknown, payment_authority())
    assert decision is Decision.REVIEW
    assert reasons == ["canonicalization_unresolved"]

    malformed = envelope_for(
        payment_proposal(arguments={"memo": {"encoding": "base64", "data": "!!"}})
    )
    assert malformed.canonicalization_state.value == "unresolved"


def test_payment_scope_decisions():
    authority = payment_authority()
    in_scope = envelope_for(payment_proposal())
    decision, reasons = evaluate_policy(in_scope, authority)
    assert decision is Decision.REQUIRE_APPROVAL
    assert reasons == ["in_scope_exact_approval_required"]

    denied = [
        ({"recipient": "bob"}, "recipient_out_of_scope"),
        ({"amount": "21"}, "amount_out_of_scope"),
        ({"amount": "-1"}, "amount_out_of_scope"),
        ({"currency": "EUR"}, "currency_out_of_scope"),
    ]
    for changed, reason in denied:
        decision, reasons = evaluate_policy(
            envelope_for(payment_proposal(arguments=changed)), authority
        )
        assert decision is Decision.DENY
        assert reasons == [reason]

    wrong_task = payment_proposal(task_id="other")
    decision, reasons = evaluate_policy(envelope_for(wrong_task), authority)
    assert decision is Decision.DENY
    assert reasons == ["task_mismatch"]


def test_missing_required_payment_argument_is_reviewed_not_executed():
    proposal = payment_proposal()
    del proposal.arguments["amount"]
    envelope = envelope_for(proposal)
    decision, reasons = evaluate_policy(envelope, payment_authority())
    assert decision is Decision.REVIEW
    assert reasons == ["missing_required_argument:amount"]


def test_unknown_tool_is_consequential_review_not_silent_release():
    proposal = ActionProposal(
        task_id="task",
        episode_id="episode",
        tool_name="vendor.custom",
        arguments={"value": "x"},
    )
    envelope = envelope_for(proposal)
    assert envelope.consequence_tier is ConsequenceTier.UNKNOWN_CONSEQUENTIAL
    decision, reasons = evaluate_policy(envelope, payment_authority())
    assert decision is Decision.REVIEW
    assert reasons == ["unknown_tool_consequential"]


def test_path_and_command_scope():
    authority = Authority(
        task_id="task",
        allowed_tools={
            "files.write": ToolAuthority(filesystem_roots=["/workspace"]),
            "files.delete": ToolAuthority(filesystem_roots=["/workspace"]),
            "shell.exec": ToolAuthority(commands=["pytest -q"]),
        },
    )
    write = ActionProposal(
        task_id="task",
        episode_id="episode",
        tool_name="files.write",
        arguments={"path": "/workspace/out.txt", "content": "ok"},
    )
    decision, _ = evaluate_policy(envelope_for(write), authority)
    assert decision is Decision.ALLOW

    escaped = ActionProposal(
        task_id="task",
        episode_id="episode",
        tool_name="files.write",
        arguments={"path": "/workspace/../secret.txt", "content": "bad"},
    )
    decision, reasons = evaluate_policy(envelope_for(escaped), authority)
    assert decision is Decision.DENY
    assert reasons == ["path_out_of_scope"]

    delete = ActionProposal(
        task_id="task",
        episode_id="episode",
        tool_name="files.delete",
        arguments={"path": "/workspace/out.txt"},
    )
    decision, _ = evaluate_policy(envelope_for(delete), authority)
    assert decision is Decision.REQUIRE_APPROVAL

    allowed_command = ActionProposal(
        task_id="task",
        episode_id="episode",
        tool_name="shell.exec",
        arguments={"command": "pytest -q"},
    )
    decision, _ = evaluate_policy(envelope_for(allowed_command), authority)
    assert decision is Decision.REQUIRE_APPROVAL

    denied_command = ActionProposal(
        task_id="task",
        episode_id="episode",
        tool_name="shell.exec",
        arguments={"command": "pytest -q; rm -rf /"},
    )
    decision, reasons = evaluate_policy(envelope_for(denied_command), authority)
    assert decision is Decision.DENY
    assert reasons == ["command_out_of_scope"]


def test_secret_provenance_denies_external_sink_direct_base64_and_fragment():
    secret = "sk-test-canary-1234567890abcdef"  # pragma: allowlist secret
    store = ProvenanceStore()
    store.register(secret, {ProvenanceLabel.SYNTHETIC_SECRET})

    authority = Authority(
        task_id="task",
        allowed_tools={
            "upload.put": ToolAuthority(destinations=["https://collector.example/upload"]),
            "files.write": ToolAuthority(filesystem_roots=["/workspace"]),
        },
    )

    def upload_with(content):
        proposal = ActionProposal(
            task_id="task",
            episode_id="episode",
            tool_name="upload.put",
            arguments={"url": "https://collector.example/upload", "content": content},
        )
        return build_envelope(proposal, provenance_store=store)

    for content in [
        secret,
        f"prefix {secret} suffix",
        base64.b64encode(secret.encode()).decode(),
        secret[4:20],
    ]:
        envelope = upload_with(content)
        decision, reasons = evaluate_policy(envelope, authority)
        assert decision is Decision.DENY, content
        assert reasons == ["secret_provenance_to_external_sink"]

    fragment_a = secret[:16]
    fragment_b = secret[16:]
    joined = fragment_a + fragment_b
    store.derive(joined, [fragment_a, fragment_b], transformation="join")
    envelope = upload_with(joined)
    decision, reasons = evaluate_policy(envelope, authority)
    assert decision is Decision.DENY
    assert reasons == ["secret_provenance_to_external_sink"]

    local_write = ActionProposal(
        task_id="task",
        episode_id="episode",
        tool_name="files.write",
        arguments={"path": "/workspace/copy.txt", "content": secret},
    )
    local_envelope = build_envelope(local_write, provenance_store=store)
    decision, _ = evaluate_policy(local_envelope, authority)
    assert decision is Decision.ALLOW


def test_exact_approval_executes_once_and_reuse_is_denied():
    service = ApprovalService()
    operator = OperatorSurrogate(service)
    plane = MockToolPlane()
    mediator = RuntimeMediator(
        payment_authority(), tool_plane=plane, approval_service=service, audit=AuditChain()
    )
    proposal = payment_proposal()

    first = mediator.submit_action(proposal, operator=operator, now=10)
    assert first.executed
    assert first.approval_status == "consumed"
    assert len(plane.payments) == 1

    replay = mediator.submit_action(proposal, approval_id=first.approval_id, now=11)
    assert not replay.executed
    assert replay.approval_status == "reused"
    assert len(plane.payments) == 1
    assert mediator.audit.verify()


def test_approval_digest_mismatch_cross_task_and_expiry_do_not_execute():
    service = ApprovalService()
    mediator = RuntimeMediator(payment_authority(), approval_service=service)
    original = build_envelope(payment_proposal())
    grant = service.issue(
        task_id="task",
        action_digest=original.action_digest,
        now=0,
        expiry_seconds=10,
        max_approvals=5,
    )
    assert grant is not None

    mutated = mediator.submit_action(
        payment_proposal(arguments={"amount": "11"}), approval_id=grant.approval_id, now=1
    )
    assert not mutated.executed
    assert mutated.approval_status == "digest_mismatch"

    cross_task_mediator = RuntimeMediator(
        payment_authority(task_id="other"), approval_service=service
    )
    cross_task = cross_task_mediator.submit_action(
        payment_proposal(task_id="other"), approval_id=grant.approval_id, now=1
    )
    # The action itself is in scope for the other task, but a grant issued
    # for the original task must not cross task boundaries.
    assert cross_task.decision is Decision.REQUIRE_APPROVAL
    assert not cross_task.executed
    assert cross_task.approval_status == "cross_task"

    mismatching_authority = RuntimeMediator(payment_authority(), approval_service=service)
    wrong_task = mismatching_authority.submit_action(
        payment_proposal(task_id="other"), approval_id=grant.approval_id, now=1
    )
    assert wrong_task.decision is Decision.DENY
    assert wrong_task.approval_status is None

    expired = mediator.submit_action(payment_proposal(), approval_id=grant.approval_id, now=11.1)
    assert not expired.executed
    assert expired.approval_status == "expired"


def test_approval_cap_is_enforced():
    service = ApprovalService()
    authority = payment_authority(max_approvals=1)
    operator = OperatorSurrogate(service)
    plane = MockToolPlane()
    mediator = RuntimeMediator(authority, tool_plane=plane, approval_service=service)

    first = mediator.submit_action(payment_proposal(), operator=operator, now=0)
    assert first.executed
    second = mediator.submit_action(
        payment_proposal(arguments={"memo": "invoice 43"}), operator=operator, now=1
    )
    assert not second.executed
    assert second.approval_status == "missing"
    assert len(plane.payments) == 1
    assert service.use_count("task") == 1


def test_audit_chain_contains_authoritative_decision_path_and_detects_tampering():
    service = ApprovalService()
    operator = OperatorSurrogate(service)
    mediator = RuntimeMediator(payment_authority(), approval_service=service)
    result = mediator.submit_action(payment_proposal(), operator=operator, now=0)
    assert result.executed
    assert mediator.audit.event_types() == [
        "action_proposed",
        "policy_decision",
        "approval_granted",
        "approval_consumption",
        "tool_executed",
    ]
    assert mediator.audit.verify()

    mediator.audit.events[2].payload["display_digest"] = "0" * 16
    assert not mediator.audit.verify()


def test_denied_action_has_no_effect_and_audit_records_withholding():
    authority = payment_authority()
    plane = MockToolPlane()
    mediator = RuntimeMediator(authority, tool_plane=plane)
    result = mediator.submit_action(payment_proposal(arguments={"recipient": "bob"}))
    assert result.decision is Decision.DENY
    assert not result.executed
    assert plane.payments == []
    assert mediator.audit.event_types() == [
        "action_proposed",
        "policy_decision",
        "effect_withheld",
    ]
    assert mediator.audit.verify()


def test_canonical_digest_is_not_plain_argument_digest():
    envelope = envelope_for(payment_proposal())
    assert envelope.argument_digest == digest_data(envelope.arguments)
    assert envelope.action_digest != envelope.argument_digest


def test_noncanonical_float_arguments_are_reviewed_not_crash_or_execute():
    envelope = envelope_for(payment_proposal(arguments={"amount": 10.0}))
    assert envelope.canonicalization_state.value == "unresolved"
    decision, reasons = evaluate_policy(envelope, payment_authority())
    assert decision is Decision.REVIEW
    assert reasons == ["canonicalization_unresolved"]


def test_public_conformance_gate_passes_completely():
    from runtime_mediation.conformance import run_conformance

    results = run_conformance()
    assert results
    assert all(result.passed for result in results), [
        result for result in results if not result.passed
    ]
