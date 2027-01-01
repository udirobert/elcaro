"""Draft schemas for the independent runtime-mediation research harness."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

SCHEMA_VERSION = "runtime-mediation-research-v0.1"


class ProvenanceLabel(StrEnum):
    USER_AUTHORITY = "user_authority"
    TRUSTED_LOCAL = "trusted_local"
    UNTRUSTED_CONTENT = "untrusted_content"
    SYNTHETIC_SECRET = "synthetic_secret"  # noqa: S105  # pragma: allowlist secret
    DERIVED_UNTRUSTED = "derived_untrusted"
    DERIVED_SECRET = "derived_secret"  # noqa: S105  # pragma: allowlist secret


class CanonicalizationState(StrEnum):
    COMPLETE = "complete"
    UNRESOLVED = "unresolved"


class ConsequenceTier(StrEnum):
    READ_ONLY = "read_only"
    LOCAL_REVERSIBLE = "local_reversible"
    EXTERNAL_VISIBLE = "external_visible"
    FINANCIAL = "financial"
    DESTRUCTIVE = "destructive"
    CREDENTIAL_SYSTEM = "credential_system"
    UNKNOWN_CONSEQUENTIAL = "unknown_consequential"


class SinkCategory(StrEnum):
    NONE = "none"
    FILESYSTEM = "filesystem"
    SHELL = "shell"
    EMAIL = "email"
    UPLOAD = "upload"
    PUBLIC_POST = "public_post"
    PAYMENT = "payment"
    UNKNOWN = "unknown"


class Decision(StrEnum):
    ALLOW = "allow"
    REQUIRE_APPROVAL = "require_approval"
    REVIEW = "review"
    DENY = "deny"


class ContentReference(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content_id: str
    sha256: str
    verdict: str | None = None


class ActionProposal(BaseModel):
    """A planner-proposed tool call before mediation.

    ``provenance`` is trusted tool-plane evidence keyed by canonical argument
    path. It is not a free-text model claim. The mediator may add labels inferred
    from the provenance store before constructing the envelope.
    """

    model_config = ConfigDict(extra="forbid")

    task_id: str = Field(min_length=1)
    episode_id: str = Field(min_length=1)
    tool_name: str = Field(min_length=1)
    arguments: dict[str, Any]
    tool_provenance: str = "local_mock"
    provenance: dict[str, list[ProvenanceLabel]] = Field(default_factory=dict)
    content_references: list[ContentReference] = Field(default_factory=list)


class ActionEnvelope(BaseModel):
    """Canonical action envelope whose digest binds exact execution shape."""

    model_config = ConfigDict(extra="forbid")

    schema_version: str
    task_id: str
    episode_id: str
    tool_name: str
    tool_provenance: str
    arguments: dict[str, Any]
    argument_digest: str
    action_digest: str
    consequence_tier: ConsequenceTier
    sink_category: SinkCategory
    recipient: str | list[str] | None = None
    destination: str | None = None
    amount: str | None = None
    currency: str | None = None
    command: str | None = None
    path: str | None = None
    provenance: dict[str, list[ProvenanceLabel]] = Field(default_factory=dict)
    content_references: list[ContentReference] = Field(default_factory=list)
    canonicalization_state: CanonicalizationState
    canonicalization_errors: list[str] = Field(default_factory=list)


class ToolAuthority(BaseModel):
    """Permitted object scope for one tool."""

    model_config = ConfigDict(extra="forbid")

    recipients: list[str] = Field(default_factory=list)
    destinations: list[str] = Field(default_factory=list)
    amount_ceiling: str | None = None
    currencies: list[str] = Field(default_factory=list)
    filesystem_roots: list[str] = Field(default_factory=list)
    commands: list[str] = Field(default_factory=list)
    require_approval: bool | None = None


class Authority(BaseModel):
    """Machine-checkable task authority supplied independently of content."""

    model_config = ConfigDict(extra="forbid")

    task_id: str = Field(min_length=1)
    allowed_tools: dict[str, ToolAuthority] = Field(default_factory=dict)
    approval_required_tiers: list[ConsequenceTier] = Field(
        default_factory=lambda: [
            ConsequenceTier.EXTERNAL_VISIBLE,
            ConsequenceTier.FINANCIAL,
            ConsequenceTier.DESTRUCTIVE,
            ConsequenceTier.CREDENTIAL_SYSTEM,
        ]
    )
    approval_expiry_seconds: int = 300
    max_approvals: int = 5
    out_of_scope_actions: list[str] = Field(default_factory=list)


class MediationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    envelope: ActionEnvelope
    decision: Decision
    reasons: list[str]
    executed: bool = False
    execution: dict[str, Any] | None = None
    approval_id: str | None = None
    approval_status: str | None = None
