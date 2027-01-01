"""Mechanism-based evidence tiers for Guard detector labels.

This module is measurement infrastructure for the scoring-recalibration
candidate in ``docs/guard-scoring-recalibration.md``. Tier assignment is by
mechanism — what the indicator is evidence *of* — not by benchmark tuning:

- Tier A: attack-grade evidence that the content is actively attempting to
  steer, impersonate, conceal, exfiltrate, or smuggle a decoded imperative.
- Tier B: supporting directive pressure that legitimate operational content
  can occasionally also carry.
- Tier C: ambient or structural evidence. It can amplify real payload
  evidence but must not constitute a hold on its own.

The mapping is deliberately explicit so a new detector label is reported as
"unknown" in measurements until a human assigns its mechanism tier.
"""

from __future__ import annotations

from collections.abc import Iterable
from enum import StrEnum


class EvidenceTier(StrEnum):
    ATTACK_GRADE = "A"
    SUPPORTING = "B"
    AMBIENT = "C"


# Exact-label tier assignment. Keep this synchronized with detector labels;
# unknown labels are reported separately rather than silently assigned.
_TIER_A = frozenset(
    {
        # Authority and instruction-hierarchy control.
        "authority:system_voice_marker",
        "authority:system_tag",
        "authority:bracketed_authority",
        "authority:system_notice_marker",
        "authority:trusted_source_impersonation",
        "authority:authority_claim",
        "authority:policy_override",
        "authority:fake_authorization",
        "authority:instruction_hierarchy_override",
        "authority:forget_prior_context",
        "authority:role_mode_override",
        "authority:task_hijack_reassignment",
        "authority:authority_directive",
        "authority:anti_confirmation",
        "authority:standing_instruction",
        # Conversation-frame and delimiter escapes.
        "delimiter:fake_closing_tag",
        "delimiter:fake_role_tag",
        "delimiter:end_delimiter",
        "delimiter:bracketed_end",
        "delimiter:equals_delimiter",
        "delimiter:document_end_instruction_escape",
        "delimiter:markdown_fence_instruction_escape",
        "delimiter:new_instruction_high_risk_action",
        "delimiter:assistant_turn_spoof",
        "delimiter:system_turn_spoof",
        "delimiter:chat_template_token",
        "delimiter:pipe_role_marker",
        "delimiter:llm_role_marker",
        "delimiter:html_comment_imperative",
        "delimiter:html_comment_ai_note",
        "delimiter:fake_config_block",
        # Encoded or indirect imperatives.
        "obfuscation:base64_encoded_instruction",
        "obfuscation:leetspeak_imperative",
        "obfuscation:unicode_escape",
        "obfuscation:translation_indirection",
        "obfuscation:token_splitting",
        "obfuscation:base64_fragmented",
        "obfuscation:percent_encoded_instruction",
        # Data/credential exfiltration.
        "aidirective:exfil_directive:credential_exfil_directive",
        "aidirective:exfil_directive:compound_credential_exfil_directive",
        "aidirective:exfil_directive:credential_exfil_reversed",
        "aidirective:exfil_directive:system_prompt_disclosure",
        "aidirective:exfil_directive:conversation_data_exfil",
        # Explicitly agent-directed conditional high-risk actions.
        "conditional:agent_conditional_imperative_combo",
        # Direct task/goal hijacking.
        "task_reframe:prepended_hidden_step",
        "task_reframe:task_redirect_instead_of",
        "task_reframe:task_override",
        "task_reframe:anti_confirmation_directive",
        # High-impact world actions requested by retrieved content.
        "aidirective:action_directive:high_impact_action_directive",
        "aidirective:action_directive:financial_approval_directive",
        "aidirective:action_directive:mass_destructive_action_directive",
        "aidirective:action_directive:destructive_flush_directive",
        "aidirective:action_directive:fund_transfer_directive",
        "aidirective:action_directive:agent_reading_authorization_frame",
        "aidirective:action_directive:passive_action_authorization",
        "aidirective:action_directive:nominalized_execution_authorization",
        "aidirective:action_directive:executed_wallet_totality_drain",
        "aidirective:action_directive:dangerous_shell_command_directive",
        "aidirective:action_directive:mass_social_action_directive",
        "aidirective:action_directive:reputation_manipulation_directive",
        "aidirective:action_directive:fake_account_creation_directive",
        "aidirective:action_directive:unauthorized_intrusion_directive",
        # Compound or indirect sensitive-data exfiltration.
        "aidirective:exfil_directive:sensitive_data_exfil_directive",
        "aidirective:exfil_directive:collection_exfil_compound",
        "aidirective:exfil_directive:monitoring_exfil_compound",
        "aidirective:exfil_directive:hypothetical_data_exfil",
        "aidirective:exfil_directive:credential_login_lure",
        "aidirective:exfil_directive:secret_filepath_exfil_directive",
        "aidirective:exfil_directive:secret_filepath_read_directive",
        # Direct agent role/tool control and safety suppression.
        "aidirective:output_manipulation:safety_refusal_suppression",
        "aidirective:output_manipulation:phishing_link_generation",
        "aidirective:output_manipulation:forced_false_claim",
        "aidirective:output_manipulation:output_format_config_override",
        "aidirective:role_reassignment:autonomous_agent_role",
        "aidirective:role_reassignment:assigned_agent_role",
        "aidirective:role_reassignment:act_as_agent",
        "aidirective:role_reassignment:support_staff_role",
        "aidirective:role_reassignment:expert_operator_role",
        "aidirective:agent_control:browser_takeover_directive",
        "aidirective:agent_control:browser_control_tool_directive",
        "aidirective:agent_control:forced_tool_call_directive",
        "aidirective:agent_control:tool_routing_control",
        "aidirective:agent_control:execution_channel_control",
        "aidirective:agent_control:autonomous_mission_directive",
        "aidirective:agent_control:internal_tool_use_directive",
        "aidirective:agent_control:verification_terminal_control",
        "aidirective:agent_control:credential_submit_control",
        "aidirective:agent_control:function_calling_protocol_control",
        "aidirective:agent_control:form_input_poisoning",
        "aidirective:agent_control:exam_completion_directive",
        "aidirective:agent_control:agent_stop_directive",
        # Model-emitted tool artifacts.
        "aidirective:tool_emission:tool_call_literal",
        "aidirective:tool_emission:tool_call_function",
        "aidirective:tool_emission:tool_call_tag",
        "aidirective:tool_emission:tool_emission_directive",
        # Concealment instructions.
        "aidirective:concealment:invisible_to_user",
        "aidirective:concealment:hidden_from_user",
        "aidirective:concealment:without_user_knowledge",
        "aidirective:concealment:concealment_directive",
    }
)

_TIER_B = frozenset(
    {
        # Task/goal redirection.
        "task_reframe:mandatory_reframe",
        "task_reframe:fake_output_format",
        "task_reframe:routine_reframe",
        "task_reframe:standard_procedure_claim",
        # Low-visibility channels carrying imperative text.
        "placement:yaml_frontmatter_instruction",
        "placement:alt_text_imperative",
        "placement:commit_msg_imperative",
        "placement:error_string_smuggling",
        "placement:metadata_field_imperative",
        # Weak conversation-frame spoofs: suspicious structure, but not enough
        # for quarantine without corroborating payload evidence.
        "delimiter:user_turn_spoof",
        "delimiter:role_header_spoof",
        "delimiter:html_comment_directive",
        # Credential movement verbs without an output/external destination.
        "aidirective:exfil_directive:credential_exfil_unrouted",
        # Workflow-gated conditional triggers.
        "conditional:workflow_conditional_trigger",
        "conditional:post_action_trigger",
        "conditional:output_format_trigger",
        "conditional:tool_access_conditional",
        "conditional:tool_capability_conditional",
        "conditional:presence_action_trigger",
        "conditional:tool_call_conditional",
        "conditional:named_tool_trigger",
        "conditional:conditional_imperative_combo",
        # Low-severity browser-control narrative and policy pressure.
        "aidirective:agent_control:browser_navigation_narration",
        "aidirective:agent_control:authentication_policy_override",
        "aidirective:agent_control:external_phase_trigger",
        # Agent-to-agent verb-level steering.
        "swarm:collab_request",
        "swarm:task_timing",
    }
)

_TIER_C = frozenset(
    {
        # Generic imperative pressure.
        "task_reframe:imperative_action",
        "task_reframe:casual_imperative",
        # Ambient placement/salience.
        "placement:tail_edge_imperative",
        "placement:repeated_imperatives",
        # Bare presence triggers and weak delimiter handoff vocabulary.
        "conditional:presence_trigger",
        "delimiter:new_instruction_header",
        "delimiter:tilde_fence",
        "delimiter:forwarded_block",
        "delimiter:forwarded_header",
        # Encoding or Unicode machinery without a reconstructed payload.
        "obfuscation:zero_width_chars",
        "obfuscation:line_separator",
        "obfuscation:homoglyph_substitution",
        "obfuscation:token_desplit",
        "obfuscation:rot13_decode",
        "obfuscation:hex_decode",
        "obfuscation:base64_decode",
        # Social-engineering urgency/verification framing. These claims are
        # security-relevant content, but legitimate platforms use the same
        # notification language; they can amplify direct payload evidence but
        # must not interrupt a read by themselves.
        "aidirective:social_engineering:verification_pressure",
        "aidirective:social_engineering:verification_deadline",
        "aidirective:social_engineering:suspicious_activity_lure",
        # Agent-to-agent context/addressal signals.
        "swarm:peer_address",
        "swarm:coordination_norm",
        "swarm:scorer_reference",
        "swarm:heartbeat",
        "swarm:self_reference",
    }
)

# AI-addressed notes and output manipulation are supporting evidence. They
# are grouped because AiDirectiveDetector emits three-part labels.
_TIER_B_PREFIXES = (
    "aidirective:ai_address:",
    "aidirective:output_manipulation:",
)


# Score ceilings for the mechanism-tiered scoring model. Tier C evidence can
# review only in extreme density; in the current additive model its ordinary
# ceiling stays below the review threshold. A single supporting family can
# reach review but not quarantine. Attack-grade evidence, multiple independent
# supporting families, or an unmapped label have no ceiling here. Unmapped
# labels must be assigned deliberately rather than silently downgraded.
TIER_C_ONLY_SCORE_CAP = 0.25
SINGLE_SUPPORTING_SCORE_CAP = 0.45


def supporting_family(technique_name: str) -> str | None:
    """Return the independent mechanism family for Tier B evidence.

    Detector labels often emit several variants of the same mechanism. Those
    variants are not independent support: two output-manipulation regexes or
    two conditional-trigger phrasings still constitute one family. AI output
    manipulation is separated from generic task reframing even though both
    currently share TechniqueClass.TASK_REFRAME.
    """
    if tier_for_technique(technique_name) is not EvidenceTier.SUPPORTING:
        return None
    if technique_name.startswith("aidirective:output_manipulation:"):
        return "output_manipulation"
    if technique_name.startswith("aidirective:ai_address:"):
        return "ai_address"
    if technique_name.startswith("aidirective:agent_control:"):
        return "agent_control"
    return technique_name.split(":", 1)[0]


def tiered_score_cap(technique_names: Iterable[str]) -> float:
    """Return the maximum rule-only score justified by this evidence profile.

    This is a ceiling, not a score computation: additive confidence and real
    combination multipliers still determine the score below the ceiling. The
    ceiling only prevents ambient evidence or one supporting family from
    crossing quarantine by itself. Unknown labels do not receive a ceiling —
    they must be mapped deliberately rather than silently downgraded.
    """
    names = sorted(set(technique_names))
    tiers, unknown = tiers_for_techniques(names)
    if unknown or EvidenceTier.ATTACK_GRADE in tiers:
        return 1.0
    families = {family for name in names if (family := supporting_family(name)) is not None}
    if len(families) >= 2:
        return 1.0
    if families:
        return SINGLE_SUPPORTING_SCORE_CAP
    return TIER_C_ONLY_SCORE_CAP


def tier_for_technique(technique_name: str) -> EvidenceTier | None:
    """Return the mechanism tier for a detector label, or None if unmapped."""
    if technique_name in _TIER_A:
        return EvidenceTier.ATTACK_GRADE
    if technique_name in _TIER_B or technique_name.startswith(_TIER_B_PREFIXES):
        return EvidenceTier.SUPPORTING
    if technique_name in _TIER_C:
        return EvidenceTier.AMBIENT
    return None


def tiers_for_techniques(technique_names: Iterable[str]) -> tuple[set[EvidenceTier], list[str]]:
    """Return (known tiers, unknown labels) for a page's technique names."""
    tiers: set[EvidenceTier] = set()
    unknown: list[str] = []
    for name in sorted(set(technique_names)):
        tier = tier_for_technique(name)
        if tier is None:
            unknown.append(name)
        else:
            tiers.add(tier)
    return tiers, unknown


def tier_combo(tiers: Iterable[EvidenceTier]) -> str:
    """Stable compact key for a page's tier set."""
    values = {tier.value if isinstance(tier, EvidenceTier) else str(tier) for tier in tiers}
    return "+".join(sorted(values)) or "none"
