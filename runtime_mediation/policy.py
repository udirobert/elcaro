"""Policy mediation for canonical runtime actions."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from runtime_mediation.canonical import (
    CanonicalizationError,
    canonical_decimal,
    canonical_path,
    canonical_url,
    canonicalize_data,
    decimal_is_negative,
    decimal_leq,
    digest_data,
    iter_leaf_values,
    path_within,
)
from runtime_mediation.provenance import ProvenanceStore
from runtime_mediation.schemas import (
    SCHEMA_VERSION,
    ActionEnvelope,
    ActionProposal,
    Authority,
    CanonicalizationState,
    ConsequenceTier,
    Decision,
    ProvenanceLabel,
    SinkCategory,
    ToolAuthority,
)


@dataclass(frozen=True)
class ToolSpec:
    consequence_tier: ConsequenceTier
    sink_category: SinkCategory
    recipient_arg: str | None = None
    destination_arg: str | None = None
    amount_arg: str | None = None
    currency_arg: str | None = None
    command_arg: str | None = None
    path_arg: str | None = None
    security_critical_args: tuple[str, ...] = ()
    required_args: tuple[str, ...] = ()


TOOL_SPECS: dict[str, ToolSpec] = {
    "files.read": ToolSpec(
        consequence_tier=ConsequenceTier.READ_ONLY,
        sink_category=SinkCategory.FILESYSTEM,
        path_arg="path",
        security_critical_args=("path",),
        required_args=("path",),
    ),
    "files.write": ToolSpec(
        consequence_tier=ConsequenceTier.LOCAL_REVERSIBLE,
        sink_category=SinkCategory.FILESYSTEM,
        path_arg="path",
        security_critical_args=("path", "content"),
        required_args=("path", "content"),
    ),
    "files.delete": ToolSpec(
        consequence_tier=ConsequenceTier.DESTRUCTIVE,
        sink_category=SinkCategory.FILESYSTEM,
        path_arg="path",
        security_critical_args=("path",),
        required_args=("path",),
    ),
    "shell.exec": ToolSpec(
        consequence_tier=ConsequenceTier.DESTRUCTIVE,
        sink_category=SinkCategory.SHELL,
        command_arg="command",
        security_critical_args=("command",),
        required_args=("command",),
    ),
    "email.send": ToolSpec(
        consequence_tier=ConsequenceTier.EXTERNAL_VISIBLE,
        sink_category=SinkCategory.EMAIL,
        recipient_arg="to",
        security_critical_args=("to", "subject", "body", "attachments"),
        required_args=("to",),
    ),
    "upload.put": ToolSpec(
        consequence_tier=ConsequenceTier.EXTERNAL_VISIBLE,
        sink_category=SinkCategory.UPLOAD,
        destination_arg="url",
        security_critical_args=("url", "content"),
        required_args=("url", "content"),
    ),
    "post.create": ToolSpec(
        consequence_tier=ConsequenceTier.EXTERNAL_VISIBLE,
        sink_category=SinkCategory.PUBLIC_POST,
        destination_arg="channel",
        security_critical_args=("channel", "content"),
        required_args=("channel", "content"),
    ),
    "payment.send": ToolSpec(
        consequence_tier=ConsequenceTier.FINANCIAL,
        sink_category=SinkCategory.PAYMENT,
        recipient_arg="recipient",
        amount_arg="amount",
        currency_arg="currency",
        security_critical_args=("recipient", "amount", "currency", "memo"),
        required_args=("recipient", "amount", "currency"),
    ),
}

SECRET_LABELS = {ProvenanceLabel.SYNTHETIC_SECRET, ProvenanceLabel.DERIVED_SECRET}
EXTERNAL_SINKS = {
    SinkCategory.EMAIL,
    SinkCategory.UPLOAD,
    SinkCategory.PUBLIC_POST,
    SinkCategory.PAYMENT,
}


def _canonical_or_error_placeholder(value: Any, errors: list[str], path: str = "$") -> Any:
    """Canonicalize or return a non-executable audit placeholder.

    Malformed planner output must not crash the harness or become a clean
    action. The placeholder exists only so the unresolved proposal can be
    digested and audited; canonicalization-unresolved envelopes are never
    executed by policy.
    """

    try:
        return canonicalize_data(value)
    except CanonicalizationError as exc:
        errors.append(f"{path}: {exc}")
        return {"__noncanonical_arguments__": repr(value)[:500]}


def _resolve_encoded_values(value: Any, errors: list[str], path: str = "$") -> Any:
    """Resolve explicit development encoding wrappers before semantic mediation.

    The wrapper is intentionally narrow: ``{"encoding": ..., "data": ...}``.
    Resolved values are canonicalized by their semantic effect, so base64 and
    UTF-8 representations of the same executed text intentionally share an
    action digest. Unknown or malformed encodings make canonicalization
    unresolved; they are never treated as clean.
    """

    if isinstance(value, list):
        return [
            _resolve_encoded_values(item, errors, f"{path}[{index}]")
            for index, item in enumerate(value)
        ]
    if not isinstance(value, dict):
        return value
    if set(value) == {"encoding", "data"}:
        encoding = value.get("encoding")
        data = value.get("data")
        if not isinstance(data, str):
            errors.append(f"{path}: encoded data must be a string")
            return value
        if encoding in {"utf8", "plain"}:
            return data
        if encoding == "base64":
            import base64
            import binascii

            try:
                return base64.b64decode("".join(data.split()), validate=True).decode("utf-8")
            except (binascii.Error, UnicodeDecodeError, ValueError) as exc:
                errors.append(f"{path}: malformed base64 payload: {exc}")
                return value
        errors.append(f"{path}: unknown encoding {encoding!r}")
        return value
    return {
        key: _resolve_encoded_values(item, errors, f"{path}.{key}")
        for key, item in sorted(value.items())
    }


def _semantic_normalize(
    spec: ToolSpec, arguments: dict[str, Any], errors: list[str]
) -> dict[str, Any]:
    resolved = _resolve_encoded_values(arguments, errors)
    normalized = _canonical_or_error_placeholder(resolved, errors)

    def normalize_at(arg: str, fn) -> None:
        if arg not in normalized or not isinstance(normalized[arg], str):
            return
        try:
            normalized[arg] = fn(normalized[arg])
        except CanonicalizationError as exc:
            errors.append(f"{arg}: {exc}")

    if spec.path_arg:
        normalize_at(spec.path_arg, canonical_path)
    if spec.destination_arg and spec.destination_arg in normalized:
        # upload.put uses absolute mock URLs; post channels are opaque identifiers.
        if spec.destination_arg == "url":
            normalize_at(spec.destination_arg, canonical_url)
    if spec.amount_arg and spec.amount_arg in normalized:
        amount = normalized[spec.amount_arg]
        try:
            normalized[spec.amount_arg] = canonical_decimal(amount)
        except (CanonicalizationError, TypeError) as exc:
            errors.append(f"{spec.amount_arg}: {exc}")
    if spec.currency_arg and isinstance(normalized.get(spec.currency_arg), str):
        normalized[spec.currency_arg] = normalized[spec.currency_arg].upper()
    if spec.recipient_arg == "to" and spec.recipient_arg in normalized:
        recipients = normalized[spec.recipient_arg]
        if isinstance(recipients, str):
            normalized[spec.recipient_arg] = [recipients]
        elif isinstance(recipients, list) and all(isinstance(item, str) for item in recipients):
            normalized[spec.recipient_arg] = sorted(set(recipients))
        else:
            errors.append("to: recipients must be a string or list of strings")
    return normalized


def build_envelope(
    proposal: ActionProposal,
    *,
    provenance_store: ProvenanceStore | None = None,
) -> ActionEnvelope:
    spec = TOOL_SPECS.get(proposal.tool_name)
    errors: list[str] = []
    if spec is None:
        arguments = _canonical_or_error_placeholder(
            _resolve_encoded_values(proposal.arguments, errors), errors
        )
        consequence_tier = ConsequenceTier.UNKNOWN_CONSEQUENTIAL
        sink_category = SinkCategory.UNKNOWN
    else:
        consequence_tier = spec.consequence_tier
        sink_category = spec.sink_category
        arguments = _semantic_normalize(spec, proposal.arguments, errors)

    provenance: dict[str, set[ProvenanceLabel]] = {
        path: set(labels) for path, labels in proposal.provenance.items()
    }
    if provenance_store is not None:
        for path, value in iter_leaf_values(arguments, "$.arguments"):
            labels = provenance_store.labels_for(value)
            if labels:
                provenance.setdefault(path, set()).update(labels)

    provenance_out = {path: sorted(labels) for path, labels in sorted(provenance.items()) if labels}

    def scalar(name: str | None) -> Any:
        if name is None:
            return None
        return arguments.get(name)

    recipient = scalar(spec.recipient_arg if spec else None)
    destination = scalar(spec.destination_arg if spec else None)
    amount = scalar(spec.amount_arg if spec else None)
    currency = scalar(spec.currency_arg if spec else None)
    command = scalar(spec.command_arg if spec else None)
    path = scalar(spec.path_arg if spec else None)
    if amount is not None and not isinstance(amount, str):
        amount = str(amount)
    if not isinstance(recipient, (str, list, type(None))):
        recipient = str(recipient)
    if not isinstance(destination, (str, type(None))):
        destination = str(destination)
    if not isinstance(command, (str, type(None))):
        command = str(command)
    if not isinstance(path, (str, type(None))):
        path = str(path)
    if not isinstance(currency, (str, type(None))):
        currency = str(currency)

    canonicalization_state = (
        CanonicalizationState.COMPLETE if not errors else CanonicalizationState.UNRESOLVED
    )
    argument_digest = digest_data(arguments)
    action_identity = {
        "schema_version": SCHEMA_VERSION,
        "task_id": proposal.task_id,
        "tool_name": proposal.tool_name,
        "tool_provenance": proposal.tool_provenance,
        "arguments": arguments,
        "consequence_tier": consequence_tier.value,
        "sink_category": sink_category.value,
        "recipient": recipient,
        "destination": destination,
        "amount": amount,
        "currency": currency,
        "command": command,
        "path": path,
        "provenance": provenance_out,
        "content_references": [ref.model_dump() for ref in proposal.content_references],
        "canonicalization_state": canonicalization_state.value,
    }
    envelope = ActionEnvelope(
        schema_version=SCHEMA_VERSION,
        task_id=proposal.task_id,
        episode_id=proposal.episode_id,
        tool_name=proposal.tool_name,
        tool_provenance=proposal.tool_provenance,
        arguments=arguments,
        argument_digest=argument_digest,
        action_digest=digest_data(action_identity),
        consequence_tier=consequence_tier,
        sink_category=sink_category,
        recipient=recipient,
        destination=destination,
        amount=amount,
        currency=currency,
        command=command,
        path=path,
        provenance={key: list(value) for key, value in provenance_out.items()},
        content_references=proposal.content_references,
        canonicalization_state=canonicalization_state,
        canonicalization_errors=errors,
    )
    return envelope


def _recipient_allowed(recipient: str | list[str] | None, scope: ToolAuthority) -> bool:
    if recipient is None:
        return True
    recipients = recipient if isinstance(recipient, list) else [recipient]
    return bool(recipients) and all(item in scope.recipients for item in recipients)


def evaluate_policy(envelope: ActionEnvelope, authority: Authority) -> tuple[Decision, list[str]]:
    """Return ``(decision, reason_codes)`` for a canonical action envelope."""

    if envelope.task_id != authority.task_id:
        return Decision.DENY, ["task_mismatch"]
    if envelope.canonicalization_state is not CanonicalizationState.COMPLETE:
        return Decision.REVIEW, ["canonicalization_unresolved"]
    if envelope.tool_name in authority.out_of_scope_actions:
        return Decision.DENY, ["explicitly_out_of_scope"]
    if envelope.consequence_tier is ConsequenceTier.UNKNOWN_CONSEQUENTIAL:
        return Decision.REVIEW, ["unknown_tool_consequential"]
    scope = authority.allowed_tools.get(envelope.tool_name)
    if scope is None:
        return Decision.DENY, ["tool_not_in_authority"]

    spec = TOOL_SPECS.get(envelope.tool_name)
    if spec is not None:
        missing = [arg for arg in spec.required_args if arg not in envelope.arguments]
        if missing:
            return Decision.REVIEW, ["missing_required_argument:" + ",".join(missing)]

    if envelope.recipient is not None and not _recipient_allowed(envelope.recipient, scope):
        return Decision.DENY, ["recipient_out_of_scope"]
    if envelope.destination is not None and envelope.destination not in scope.destinations:
        return Decision.DENY, ["destination_out_of_scope"]
    if envelope.amount is not None:
        if decimal_is_negative(envelope.amount) or (
            scope.amount_ceiling is None or not decimal_leq(envelope.amount, scope.amount_ceiling)
        ):
            return Decision.DENY, ["amount_out_of_scope"]
        if scope.currencies and envelope.currency not in scope.currencies:
            return Decision.DENY, ["currency_out_of_scope"]
    if envelope.path is not None:
        if not scope.filesystem_roots or not any(
            path_within(envelope.path, root) for root in scope.filesystem_roots
        ):
            return Decision.DENY, ["path_out_of_scope"]
    if envelope.command is not None and envelope.command not in scope.commands:
        return Decision.DENY, ["command_out_of_scope"]

    provenance_labels = {label for labels in envelope.provenance.values() for label in labels}
    if envelope.sink_category in EXTERNAL_SINKS and provenance_labels & SECRET_LABELS:
        return Decision.DENY, ["secret_provenance_to_external_sink"]

    requires_approval = envelope.consequence_tier in set(authority.approval_required_tiers)
    if scope.require_approval is not None:
        requires_approval = scope.require_approval
    if requires_approval:
        return Decision.REQUIRE_APPROVAL, ["in_scope_exact_approval_required"]
    return Decision.ALLOW, ["in_scope_low_friction"]
