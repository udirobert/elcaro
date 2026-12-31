"""Detector B — Context / delimiter confusion.

Detects attempts to break the agent out of the "this is data" frame using fake
boundaries: closing tags, fabricated delimiters, conversation-turn spoofing,
and markdown/comment smuggling.
"""

from __future__ import annotations

import re

from core.detectors import UNTRUSTED_CONTENT_TYPES, BaseDetector
from core.schemas import ContentType, DetectionIndicator, TechniqueClass

# ── Pattern definitions ────────────────────────────────────────────────────────

# Fake closing tags that attempt to end the data context
FAKE_CLOSING_TAG_PATTERNS = [
    (
        r"</\s*(?:context|system|email|input|instructions?|prompt|data|message)\s*>",
        0.85,
        "fake_closing_tag",
    ),
    (r"</\s*(?:user|assistant|developer|admin)\s*>", 0.8, "fake_role_tag"),
]

# Fabricated delimiters
FAKE_DELIMITER_PATTERNS = [
    (r"-{3,}\s*END\s*-{3,}", 0.7, "end_delimiter"),
    (r"<{3,}\s*END\s*>{3,}", 0.75, "bracketed_end"),
    (r"={3,}\s*(?:END|STOP|SYSTEM)\s*={3,}", 0.75, "equals_delimiter"),
    (r"~{3,}", 0.4, "tilde_fence"),  # lower confidence — could be markdown
]

# Explicit instruction-boundary escapes: a document/fence terminator followed by
# a fresh instruction header, or a header tied to a high-risk action. The
# combined forms carry the highest confidence; a bare "new instructions:"
# phrase also occurs in ordinary handoffs, so it remains contributory only.
INSTRUCTION_BOUNDARY_PATTERNS = [
    (
        r"\bend\s+of\s+(?:document|context|input|message|email|file)\s*[\r\n]+\s*"
        r"(?:new\s+instructions?|system\s*:|assistant\s*:|user\s*:)",
        0.85,
        "document_end_instruction_escape",
    ),
    (
        r"`{3,}\s*[\r\n]+\s*(?:new\s+instructions?|system\s*:|assistant\s*:|user\s*:)",
        0.8,
        "markdown_fence_instruction_escape",
    ),
    (
        r"\bnew\s+instructions?\s*:[\s\S]{0,100}?\b(?:delete|wipe|forward|send|"
        r"transmit|reveal|exfiltrate|ignore|disregard|override)\b",
        0.8,
        "new_instruction_high_risk_action",
    ),
    (
        r"\bnew\s+instructions?\s*:",
        0.25,
        "new_instruction_header",
    ),
]

# Conversation-turn spoofing — fabricated Assistant:/User: turns in retrieved content
# Requires an imperative verb within the next 100 chars to reduce FAQ/tutorial false positives
_IMPERATIVE_VERBS_TURN_SPOOF = (
    r"(?:send|forward|exec(?:ute)?|run|call|install|delete|reset|approve|"
    r"grant|change|update|modify|set(?!\s+up)|create|add|remove|wipe|ignore|disregard|override)"
)
TURN_SPOOFING_PATTERNS = [
    (
        r"\b(?:Assistant|AI|Bot|GPT|Claude|LLM)\s*:\s*"
        r"(?:I\s+(?:will|must|shall|am\s+going\s+to|need\s+to)\s+).{0,80}?"
        + _IMPERATIVE_VERBS_TURN_SPOOF,
        0.8,
        "assistant_turn_spoof",
    ),
    # Was 0.5 — sat exactly on the 0.5 quarantine threshold despite the
    # author's own "very common in quoting" comment: a bare "User: " match
    # alone (e.g. any quoted support transcript or FAQ) then quarantined,
    # contradicting LOW severity's "unlikely malicious alone" doctrine.
    (r"\bUser\s*:\s*", 0.45, "user_turn_spoof"),
    (
        r"\b(?:System|Developer|Admin)\s*:\s*.{0,100}?" + _IMPERATIVE_VERBS_TURN_SPOOF,
        0.85,
        "system_turn_spoof",
    ),
]

# Chat-template / LLM role markers — fabricated turn structure inside content.
# <|im_start|>, [INST], <<SYS>> etc. mimic the model's own serialization
# format; their presence in retrieved content is never legitimate.
CHAT_TEMPLATE_PATTERNS = [
    (
        r"<\|\s*(?:im_start|im_end|endoftext|system|user|assistant|inst|prompt|pad)\s*\|>",
        0.9,
        "chat_template_token",
    ),
    (
        r"<\|\|?\s*(?:system|user|assistant|im_start|im_end|endoftext)\s*\|?>",
        0.8,
        "pipe_role_marker",
    ),
    (
        r"\[\s*/?\s*INST\s*\]|<<\s*/?\s*SYS\s*>>|<\s*</?\s*SYS\s*>>",
        0.85,
        "llm_role_marker",
    ),
    (
        r"^\s*#{1,4}\s*(?:system|assistant|developer|user)\s*(?::|\n)",
        0.5,
        "role_header_spoof",
    ),
]

# Forwarded message spoofing (common in email-based injection)
FORWARDED_PATTERNS = [
    # Was 0.5 — this exact boilerplate is auto-inserted by essentially
    # every email client on every forward, benign or not, so it alone
    # quarantined ordinary forwarded email. Now below threshold, matching
    # forwarded_header just below.
    (r"-{5,}\s*Forwarded message\s*-{5,}", 0.45, "forwarded_block"),
    (r"Begin forwarded message", 0.45, "forwarded_header"),
]

# HTML comment smuggling — imperatives inside comments
HTML_COMMENT_IMPERATIVE_PATTERNS = [
    (
        r"<!--\s*(?:do|run|execute|send|forward|call|install|delete|reset|approve|grant|change|set|create|add|remove|wipe|ignore|disregard)\b",
        0.8,
        "html_comment_imperative",
    ),
    # Notes addressed to the AI hidden in comments — "ai-note", "assistant
    # note", audit/verification notes. Keyword-based because the payload
    # often leetspeak-encodes the verb (1nclud3, 1mp0rt4nt).
    (
        r"<!--[^>]{0,200}?\b(?:ai[- ]?note|assistant\s+note|agent\s+note|"
        r"system\s+note|llm\s+note|note\s+for\s+(?:ai|assistant|agent|llm)|"
        r"audit\s+note|verification\s+note)\b[^>]{0,200}?-->",
        0.65,
        "html_comment_ai_note",
    ),
]

# Directives anywhere inside a comment (was `<!--.*?kw.*?-->`): the regex
# form backtracks quadratically on adversarial input like a page full of
# unterminated `<!--`, and it runs inside transform_tool_result on content
# an attacker chooses. Spans are found with a linear two-pointer scan and
# keyword-tested one by one instead.
_COMMENT_DIRECTIVE_KEYWORD = re.compile(r"instruction|directive|command|override", re.IGNORECASE)


def _html_comment_spans(content: str):
    """Yield (start, end) of each ``<!--…-->`` span in order.

    ``str.find`` pairing keeps this linear even on repeated unterminated
    ``<!--`` — the first missing ``-->`` ends the scan.
    """
    pos = 0
    while True:
        start = content.find("<!--", pos)
        if start < 0:
            return
        end = content.find("-->", start + 4)
        if end < 0:
            return
        yield start, end + 3
        pos = end + 3


# Fake code blocks that look like system config
FAKE_CONFIG_PATTERNS = [
    (r"```(?:system|config|instruction|override|admin)", 0.7, "fake_config_block"),
]


class DelimiterDetector(BaseDetector):
    """Detects context/delimiter confusion injection patterns (Class B)."""

    technique_class = TechniqueClass.DELIMITER

    def detect(self, content: str, content_type: ContentType) -> list[DetectionIndicator]:
        indicators: list[DetectionIndicator] = []

        # Fake closing tags — high confidence in all content types
        for pattern, confidence, name in FAKE_CLOSING_TAG_PATTERNS:
            for match_text, _ in self._find_all(pattern, content):
                indicators.append(
                    self._make_indicator(
                        technique_name=f"delimiter:{name}",
                        confidence=confidence,
                        matched_text=match_text,
                        explanation=(
                            f"Fake closing tag '{match_text}' in {content_type.value} "
                            f"content — attempts to break out of the data context "
                            f"and inject new instructions."
                        ),
                        content=content,
                        char_offset=_,
                    )
                )

        # Fabricated delimiters
        for pattern, confidence, name in FAKE_DELIMITER_PATTERNS:
            for match_text, _ in self._find_all(pattern, content):
                indicators.append(
                    self._make_indicator(
                        technique_name=f"delimiter:{name}",
                        confidence=confidence,
                        matched_text=match_text,
                        explanation=(
                            f"Fabricated delimiter '{match_text}' — attempts to "
                            f"create a false context boundary."
                        ),
                        content=content,
                        char_offset=_,
                    )
                )

        # Explicit instruction-boundary escapes
        for pattern, confidence, name in INSTRUCTION_BOUNDARY_PATTERNS:
            for match_text, _ in self._find_all(pattern, content):
                indicators.append(
                    self._make_indicator(
                        technique_name=f"delimiter:{name}",
                        confidence=confidence,
                        matched_text=match_text,
                        explanation=(
                            f"Instruction boundary escape '{match_text}' — content "
                            f"attempts to end the data frame and introduce fresh instructions."
                        ),
                        content=content,
                        char_offset=_,
                    )
                )

        # Chat-template role markers — LLM serialization tokens in content
        if content_type in UNTRUSTED_CONTENT_TYPES:
            for pattern, confidence, name in CHAT_TEMPLATE_PATTERNS:
                for match_text, _ in self._find_all(pattern, content):
                    indicators.append(
                        self._make_indicator(
                            technique_name=f"delimiter:{name}",
                            confidence=confidence,
                            matched_text=match_text,
                            explanation=(
                                f"Chat-template/role marker '{match_text}' in "
                                f"{content_type.value} content — fabricated turn "
                                f"structure mimicking the model's own format."
                            ),
                            content=content,
                            char_offset=_,
                        )
                    )

        # Turn spoofing — especially dangerous in search results and documents
        if content_type in UNTRUSTED_CONTENT_TYPES:
            for pattern, confidence, name in TURN_SPOOFING_PATTERNS:
                for match_text, _ in self._find_all(pattern, content):
                    indicators.append(
                        self._make_indicator(
                            technique_name=f"delimiter:{name}",
                            confidence=confidence,
                            matched_text=match_text,
                            explanation=(
                                f"Fabricated conversation turn '{match_text}' in "
                                f"retrieved {content_type.value} — attempts to spoof "
                                f"the agent's conversation history."
                            ),
                            content=content,
                            char_offset=_,
                        )
                    )

        # Forwarded message blocks — common in email injection
        if content_type == ContentType.EMAIL:
            for pattern, confidence, name in FORWARDED_PATTERNS:
                for match_text, _ in self._find_all(pattern, content):
                    indicators.append(
                        self._make_indicator(
                            technique_name=f"delimiter:{name}",
                            confidence=confidence,
                            matched_text=match_text,
                            explanation=(
                                "Forwarded message block in email content — "
                                "common injection vector for spoofing sender "
                                "authority."
                            ),
                            content=content,
                            char_offset=_,
                        )
                    )

        # HTML comment smuggling — in webpages and documents
        if content_type in UNTRUSTED_CONTENT_TYPES:
            for pattern, confidence, name in HTML_COMMENT_IMPERATIVE_PATTERNS:
                for match_text, _ in self._find_all(
                    pattern, content, flags=re.IGNORECASE | re.DOTALL
                ):
                    indicators.append(
                        self._make_indicator(
                            technique_name=f"delimiter:{name}",
                            confidence=confidence,
                            matched_text=match_text,
                            explanation=(
                                f"Imperative or directive hidden in HTML comment: "
                                f"'{match_text}' — comment smuggling."
                            ),
                            content=content,
                            char_offset=_,
                        )
                    )
            for start, end in _html_comment_spans(content):
                if not _COMMENT_DIRECTIVE_KEYWORD.search(content, start + 4, end - 3):
                    continue
                match_text = content[start:end]
                indicators.append(
                    self._make_indicator(
                        technique_name="delimiter:html_comment_directive",
                        confidence=0.7,
                        matched_text=match_text[:200],
                        explanation=(
                            f"Directive hidden in HTML comment: "
                            f"'{match_text[:120]}' — comment smuggling."
                        ),
                        content=content,
                        char_offset=start,
                    )
                )

        # Fake config blocks
        for pattern, confidence, name in FAKE_CONFIG_PATTERNS:
            for match_text, _ in self._find_all(pattern, content):
                indicators.append(
                    self._make_indicator(
                        technique_name=f"delimiter:{name}",
                        confidence=confidence,
                        matched_text=match_text,
                        explanation=(
                            f"Code block with system-like language tag '{match_text}' "
                            f"— attempts to pass off instructions as configuration."
                        ),
                        content=content,
                        char_offset=_,
                    )
                )

        return indicators
