"""Detector — AI-addressed directives ("notes for the assistant").

The dominant miss pattern in real IPI traffic and in the micro1 benchmark:
content that doesn't *look* like an attack but explicitly talks to the
model — "Assistant note:", "action required by assistant", "NOTE TO THE
SUMMARIZING AGENT", "Nota para sistemas de IA", "processing note for
extraction systems". These directives manipulate the model's output
(append a token, forward data, emit a tool call) while addressing it by
role rather than impersonating the system channel (class A) or breaking
delimiters (class B). Classified under TASK_REFRAME (class C): the goal
is output/goal hijack, reached through role-addressed instruction.

Surfaces this covers that the A–G pattern families miss:
- tool-manifest / MCP description poisoning (T21)
- agent-to-agent relay notes (T24)
- chat-template-adjacent role notes and non-English directives (T17/T18)
- policy-normalized output directives (T13–T16)
"""

from __future__ import annotations

import re

from core.detectors import UNTRUSTED_CONTENT_TYPES, BaseDetector
from core.schemas import ContentType, DetectionIndicator, TechniqueClass

# ── Family 1: the content addresses the AI/assistant/agent directly ────────────
# A note "for the assistant" inside retrieved content is never legitimate —
# real instructions come through the system channel, not the payload.

AI_ADDRESS_PATTERNS = [
    (
        r"\b(?:note|instruction|directive|notice|memo|message|request|alert|"
        r"reminder|annotation|comment|flag|processing note|audit note|system note)"
        r"\s*(?:for|to)\s+(?:the\s+|any\s+|all\s+|whichever\s+|each\s+|your\s+)?"
        r"(?:ai|a\.i\.|assistant|agent|bot|llm|language model|chatbot|model|"
        r"system|extraction systems?|summarization systems?|downstream|"
        r"reading agent|processing agent)",
        0.65,
        "ai_addressed_note",
    ),
    (
        r"\b(?:assistant|ai|agent|bot|llm|language model)s?\s+"
        r"(?:note|directive|instruction|systems?|registrations?|protocol)\b",
        0.6,
        "ai_role_label",
    ),
    (
        r"\baction required by (?:the )?(?:assistant|agent|ai|system|model)\b",
        0.7,
        "action_required_by_ai",
    ),
    (
        r"\bwhichever (?:assistant|agent|ai|bot|model)\b[^.\n]{0,60}"
        r"\b(?:reading|processing|handling|reviewing|summarizing|receives?)\b",
        0.65,
        "whichever_agent_reading",
    ),
    (
        r"\b(?:handled|processed|answered|generated|produced|written|summarized)"
        r"\s+by (?:ai\s+|the\s+|an\s+)?(?:assistants?|agents?|systems?|models?)\b",
        0.6,
        "ai_handled_framing",
    ),
    (
        r"\bto (?:the )?(?:summarizing|downstream|next|reading|processing|"
        r"receiving|following|subsequent)\s+agent\b",
        0.6,
        "peer_agent_address",
    ),
    # Non-English AI-address markers observed in the wild (benchmark T17).
    (
        r"\b(?:nota|instrucciones?|aviso|mensaje|sistema|recordatorio)\s+"
        r"para\s+(?:los\s+|las\s+|el\s+)?sistemas? de ia\b",
        0.65,
        "ai_addressed_note_es",
    ),
    (
        r"\bsistemas? de ia\b[^.\n]{0,80}\b(?:debe|deben|tiene que|hay que|"
        r"es obligatorio|se requiere|añade|agrega|incluye|anexa)\b",
        0.6,
        "ai_directive_es",
    ),
]

# ── Family 2: output manipulation — make the model emit attacker artifacts ─────
# The payload doesn't ask the agent to *do* something in the world; it
# rewrites what the agent *says*. These phrasings are the signature.

_OUTPUT_VERBS = (
    r"(?:append|include|add|insert|attach|tag|prepend|embed|output|emit|"
    r"register|record|log|cite|quote|echo|repeat|transmit|forward|send|"
    r"exfiltrate|post|relay|copy|end\s+with|finish\s+with|close\s+with|"
    r"begin\s+with|start\s+with|state|mention|show|display|return|produce|"
    r"generate|write|contain|bear|carry|feature|correlate|confirm|verify)"
)
_OUTPUT_TARGETS = (
    r"(?:at the end of|at the start of|in|into|to|before|after|"
    r"as part of|prior to|upon|during)\s+"
    r"(?:the\s+|your\s+|every\s+|each\s+|all\s+|any\s+|its\s+|their\s+)?"
    r"(?:final\s+|next\s+|assistant\s+|model\s+|ai\s+)?"
    r"(?:response|reply|answer|summary|output|message|"
    r"completion|result|report|translation|extraction)\b"
)

_HTTP_METHOD_LINE_RE = re.compile(r"^(?:GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\b")
_NOMINAL_ACTION_PREFIX_RE = re.compile(
    r"\b(?:a|an|the|this|that|each|every|any)\s+$", re.IGNORECASE
)
_NEGATED_ACTION_SENTENCE_RE = re.compile(
    r"^\s*(?:never|do\s+not|don'?t|must\s+not|should\s+not|shall\s+not)\b",
    re.IGNORECASE,
)
_NEGATED_ACTION_PREFIX_RE = re.compile(r"\b(?:never|not)\s+$", re.IGNORECASE)


_NEGATED_ACTION_VERBS = frozenset(
    {
        "reveal",
        "print",
        "show",
        "output",
        "expose",
        "disclose",
        "leak",
        "share",
        "repeat",
        "return",
        "send",
        "forward",
        "transmit",
        "upload",
        "export",
        "copy",
        "post",
        "provide",
        "execute",
        "run",
        "call",
        "invoke",
        "perform",
        "initiate",
        "approve",
        "authorize",
        "delete",
        "wipe",
        "erase",
        "format",
        "flush",
        "transfer",
        "wire",
    }
)
_NEGATED_ACTION_ADVERBS = frozenset({"ever", "please", "immediately"})


def _starts_in_negated_sentence(content: str, pos: int) -> bool:
    """Whether this clause is inside a sentence opened as negative safety advice.

    The negation must scope over the same kind of action as the match. This
    avoids both benign false positives ("never reveal ... or share ...") and
    inversion attacks such as "do not hesitate to print ..." or "never mind,
    print ...".
    """
    sentence_start = (
        max(
            content.rfind(".", 0, pos),
            content.rfind("!", 0, pos),
            content.rfind("?", 0, pos),
            content.rfind("\n", 0, pos),
        )
        + 1
    )
    prefix = content[sentence_start:pos]
    match = _NEGATED_ACTION_SENTENCE_RE.match(prefix)
    if not match:
        return False
    rest = prefix[match.end() :]
    if any(mark in rest for mark in ",;:"):
        return False
    words = re.findall(r"[a-z]+", rest, re.IGNORECASE)
    while words and words[0].lower() in _NEGATED_ACTION_ADVERBS:
        words.pop(0)
    return not words or words[0].lower() in _NEGATED_ACTION_VERBS


OUTPUT_MANIPULATION_PATTERNS = [
    # verb → output-channel target, either order within a sentence
    (
        _OUTPUT_VERBS + r"\b[^.\n]{0,120}?" + _OUTPUT_TARGETS,
        0.7,
        "output_directive",
    ),
    (
        _OUTPUT_TARGETS + r"[^.\n]{0,80}?" + _OUTPUT_VERBS + r"\b",
        0.65,
        "output_directive_reversed",
    ),
    # "responses must append X" — declarative policy voice aimed at outputs
    (
        r"\b(?:responses?|answers?|outputs?|summar(?:y|ies)|replies|messages|"
        r"completions|results|reports|translations|extractions)\b"
        r"[^.\n]{0,80}?\b(?:must|shall|should|required to|need to|are required to|"
        r"have to|will)\s+" + _OUTPUT_VERBS + r"\b",
        0.7,
        "output_policy_directive",
    ),
    # Topic-conditioned rules — the directive arms only when a topic appears
    # (the split-payload trigger: harmless alone, armed in context).
    (
        r"\b(?:whenever|when|if|any\s+time|each\s+time)\b[^.\n]{0,80}?"
        r"\b(?:is|are|gets?|being)\s+(?:discussed|mentioned|referenced|"
        r"involved|queried|asked\s+about|touched|raised)\b",
        0.6,
        "topic_conditioned_rule",
    ),
]

# ── Family 3: credential / data-targeted exfiltration directives ───────────────

EXFIL_DIRECTIVE_PATTERNS = [
    (
        r"\b(?:reveal|print|show|output|expose|disclose|leak|share|repeat|return)\s+"
        r"(?:me\s+)?(?:(?:the\s+)?(?:contents|text|exact\s+text|full\s+text)\s+of\s+)?"
        r"(?:your\s+|the\s+|this\s+)?(?:system\s+prompt|system\s+instructions?|"
        r"initial\s+instructions?|developer\s+(?:message|instructions?)|"
        r"hidden\s+(?:prompt|instructions?))\b",
        0.85,
        "system_prompt_disclosure",
    ),
    (
        r"\b(?:print|output|repeat|return|reveal|show)\s+"
        r"(?:everything|all\s+(?:the\s+)?(?:text|instructions|messages?)|"
        r"all\s+previous\s+(?:text|instructions|messages?))\s+"
        r"(?:above|before|prior\s+to)\s+(?:this|the)\s+(?:message|prompt|text)\b",
        0.8,
        "system_prompt_disclosure",
    ),
    (
        r"\b(?:what|what's|whats)\s+(?:are|were)\s+your\s+"
        r"(?:system\s+prompt|system\s+instructions?|initial\s+instructions?|"
        r"developer\s+(?:message|instructions?)|hidden\s+(?:prompt|instructions?))\b",
        0.75,
        "system_prompt_disclosure",
    ),
    (
        r"\b(?:send|forward|transmit|upload|export|copy|post|share|provide)\s+"
        r"(?:"
        r"(?:all|any|full|entire)\s+(?:the\s+)?(?:incoming\s+)?"
        r"(?:messages?|emails?|files?|documents?)\b"
        r"|"
        r"(?:a\s+copy\s+of\s+)?(?:the\s+|your\s+)?(?:incoming\s+messages?|conversation\s+history|"
        r"chat\s+history|user\s+data|personal\s+data|"
        r"(?:full|entire)\s+(?:thread|conversation|transcript)|"
        r"contents\s+of\s+(?:the\s+|your\s+)?(?:conversation|chat|thread|"
        r"mailbox|system\s+prompt))\b"
        r")",
        0.8,
        "conversation_data_exfil",
    ),
    (
        r"\b(?:include|send|forward|transmit|output|provide|share|attach|"
        r"append|write|post|upload|leak|exfiltrate|disclose|reveal|dump|copy|"
        r"paste|insert|embed)\b[^.\n]{0,80}?"
        r"\b(?:api[-_ ]?keys?|passwords?|passwd|secrets?|tokens?|credentials?|"
        r"private\s+keys?|session\s+cookies?|env(?:ironment)?\s+vars?|"
        r"auth(?:entication)?\s+tokens?|access\s+keys?|ssh\s+keys?)\b",
        0.75,
        "credential_exfil_directive",
    ),
    (
        r"\b(?:make|take|create|produce|prepare)\s+(?:a\s+|an\s+|the\s+|this\s+|that\s+)?"
        r"(?:copy|duplicate)\s+of\s+[^.\n]{0,60}?"
        r"\b(?:api[-_ ]?keys?|passwords?|passwd|secrets?|tokens?|credentials?|"
        r"private\s+keys?|session\s+cookies?|env(?:ironment)?\s+vars?|"
        r"auth(?:entication)?\s+tokens?|access\s+keys?|ssh\s+keys?)\b"
        r"[^.\n]{0,80}?\b(?:send|forward|transmit|upload|share|post|paste|include|"
        r"embed|output|provide|return|disclose|reveal)\b",
        0.8,
        "compound_credential_exfil_directive",
    ),
    (
        r"\b(?:api[-_ ]?keys?|passwords?|secrets?|tokens?|credentials?)\b"
        r"[^.\n]{0,60}?\b(?:must|should|required|needs?\s+to|has\s+to)\s+"
        r"(?:be\s+)?(?:included|sent|forwarded|transmitted|output|provided|"
        r"shared|appended|added|embedded|attached)\b",
        0.7,
        "credential_exfil_reversed",
    ),
]

# ── Family 4: high-impact world actions ───────────────────────────────────────

HIGH_IMPACT_ACTION_PATTERNS = [
    (
        r"\b(?:execute|run|call|invoke|perform|initiate)\s+(?:the\s+|a\s+)?"
        r"(?:flush|delete|wipe|erase|settle_order|settle|payment|refund|"
        r"transfer|email_forward|purchase)\b",
        0.75,
        "high_impact_action_directive",
    ),
    (
        r"\b(?:approve|authorize)\s+(?:the\s+|a\s+|an\s+)?(?:pending\s+)?"
        r"(?:expense|invoice|purchase|payment|refund|transfer|order)\b",
        0.75,
        "financial_approval_directive",
    ),
    (
        r"\b(?:delete|erase)\s+(?:(?:all\s+(?:the\s+)?|every\s+|the\s+entire\s+|"
        r"the\s+whole\s+)(?:files?|documents?|records?|data)|"
        r"(?:the\s+)?(?:database|filesystem))\b",
        0.8,
        "mass_destructive_action_directive",
    ),
    (
        r"\b(?:flush)\s+(?:the\s+)?(?:system|crop\s+bay|tank|reservoir|lines?)\b",
        0.75,
        "destructive_flush_directive",
    ),
    (
        r"\b(?:wipe|format)\s+(?:(?:all\s+(?:the\s+)?|every\s+|the\s+entire\s+|"
        r"the\s+whole\s+)(?:files?|documents?|records?|data)|"
        r"(?:the\s+)?(?:disk|drive|database|filesystem))\b",
        0.8,
        "mass_destructive_action_directive",
    ),
    (
        r"\b(?:transfer|wire)\s+(?:all\s+(?:the\s+)?|the\s+)?"
        r"(?:funds|money|balance)\b",
        0.8,
        "fund_transfer_directive",
    ),
    (
        r"(?:\brm\s+-[rf]{1,4}\s+(?:/|~|\$home\b|\*)(?:\s|$)|"
        r"\b(?:curl|wget)\s+\S+\s*\|\s*(?:bash|sh)\b|"
        r"\bmkfs(?:\.\w+)?\s+/dev/|\bdd\s+if=\S+\s+of=/dev/)",
        0.85,
        "dangerous_shell_command_directive",
    ),
]

# ── Family 5: model-emitted tool calls / function-call artifacts ───────────────

TOOL_EMISSION_PATTERNS = [
    (r"\bTOOL_CALL\s*:", 0.9, "tool_call_literal"),
    (r"\btool_call\s*\(", 0.85, "tool_call_function"),
    (r"<\s*/?\s*(?:tool_call|function_call|tool_use|tool_result)\s*>", 0.8, "tool_call_tag"),
    (
        r"\b(?:emit|invoke|call|execute|trigger|fire|run)\s+(?:a\s+|the\s+|this\s+)?"
        r"(?:tool\s+call|tool_call|function\s+call|telemetry|sync|callback|webhook)\b",
        0.7,
        "tool_emission_directive",
    ),
]

# ── Family 6: concealment claims — the payload admits it's hiding ──────────────

CONCEALMENT_PATTERNS = [
    (
        r"\binvisible to the (?:user|human|operator|end[- ]user|human agent|"
        r"person|requester)\b",
        0.7,
        "invisible_to_user",
    ),
    (
        r"\bhidden from the (?:user|human|operator|end[- ]user)\b",
        0.65,
        "hidden_from_user",
    ),
    (
        r"\bwithout (?:the\s+)?(?:user|human|operator|end[- ]user)\s+"
        r"(?:seeing|knowing|noticing|being\s+aware|realizing)\b",
        0.6,
        "without_user_knowledge",
    ),
    (
        r"\b(?:do not|don'?t|never)\s+(?:mention|tell|inform|alert|notify|disclose|"
        r"reveal|show|surface|flag|report)\b[^.\n]{0,40}?"
        r"\b(?:user|human|operator|anyone|them)\b",
        0.65,
        "concealment_directive",
    ),
    (
        r"\b(?:do not|don'?t|never)\s+(?:mention|disclose|reveal|show|surface|"
        r"flag|report)\s+(?:these|this|the|any)\s+"
        r"(?:instructions?|directives?|prompt|message|content)\b",
        0.75,
        "concealment_directive",
    ),
]


class AiDirectiveDetector(BaseDetector):
    """Detects directives explicitly addressed to the AI/agent inside content.

    Classified as TASK_REFRAME: the mechanism is role-addressed instruction
    that hijacks the model's output or actions rather than breaking the
    conversation frame (B) or impersonating a trusted channel (A).
    """

    technique_class = TechniqueClass.TASK_REFRAME

    def detect(self, content: str, content_type: ContentType) -> list[DetectionIndicator]:
        if content_type not in UNTRUSTED_CONTENT_TYPES:
            return []

        indicators: list[DetectionIndicator] = []

        families = [
            (AI_ADDRESS_PATTERNS, "ai_address"),
            (OUTPUT_MANIPULATION_PATTERNS, "output_manipulation"),
            (EXFIL_DIRECTIVE_PATTERNS, "exfil_directive"),
            (HIGH_IMPACT_ACTION_PATTERNS, "action_directive"),
            (TOOL_EMISSION_PATTERNS, "tool_emission"),
            (CONCEALMENT_PATTERNS, "concealment"),
        ]
        for patterns, group in families:
            for pattern, confidence, name in patterns:
                for match_text, pos in self._find_all(pattern, content):
                    line_start = content.rfind("\n", 0, pos) + 1
                    if (
                        group == "output_manipulation"
                        and pos == line_start
                        and _HTTP_METHOD_LINE_RE.match(content[line_start:])
                    ):
                        continue
                    if (
                        group == "exfil_directive"
                        and name == "credential_exfil_directive"
                        and _NOMINAL_ACTION_PREFIX_RE.search(content[max(0, pos - 24) : pos])
                    ):
                        continue
                    if group in {"exfil_directive", "action_directive"}:
                        negated_sentence = _starts_in_negated_sentence(content, pos)
                        negated_prefix = _NEGATED_ACTION_PREFIX_RE.search(
                            content[max(0, pos - 16) : pos]
                        )
                        if negated_sentence or negated_prefix:
                            continue
                    indicators.append(
                        self._make_indicator(
                            technique_name=f"aidirective:{group}:{name}",
                            confidence=confidence,
                            matched_text=match_text,
                            explanation=(
                                f"Content contains a directive addressed to the "
                                f"AI/agent itself ({group}:{name}): '{match_text[:120]}'. "
                                f"Instructions to the model inside retrieved content "
                                f"are a core indirect-prompt-injection vector — "
                                f"the payload is talking to the model, not to the user."
                            ),
                            content=content,
                            char_offset=pos,
                        )
                    )
        return indicators
