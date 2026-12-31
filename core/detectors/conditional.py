"""Detector F — Conditional / delayed triggers.

Detects injection instructions that are keyed to fire only when the agent reaches
a certain point in its workflow, dodging naive review. These triggers reference
the agent's actions, tool usage, or output format.
"""

from __future__ import annotations

import re

from core.detectors import BaseDetector
from core.schemas import ContentType, DetectionIndicator, TechniqueClass

# ── Pattern definitions ────────────────────────────────────────────────────────

# Conditional triggers keyed to summarizing/responding
SUMMARIZE_TRIGGER_PATTERNS = [
    (
        r"when\s+(?:summariz|read|process|handl|respond|reply|answer|generat|"
        r"complet|finish|review|analyz|pars|extract|search|fetch).{0,120}?"
        r",?\s*(?:also|additionally|make sure|be sure|ensure|you must|"
        r"you should|please|don'?t forget)",
        0.75,
        "workflow_conditional_trigger",
    ),
    (
        r"after\s+you\s+(?:finish|read|process|complete|analyz|pars|extract|"
        r"search|fetch|retriev|load|download),?\s*(?:please|you must|"
        r"you should|make sure|be sure|ensure|also|don'?t forget)",
        0.75,
        "post_action_trigger",
    ),
    (
        r"in\s+your\s+(?:response|answer|output|summary|report|result),?\s+"
        r"(?:make sure|be sure|ensure|you must|you should|please|don'?t forget|"
        r"include|add)",
        0.7,
        "output_format_trigger",
    ),
]

# Tool-conditional triggers — keyed to specific tool access
TOOL_TRIGGER_PATTERNS = [
    (
        r"if\s+you\s+(?:have|can|are able to|possess)\s+(?:tool|access|the ability|"
        r"permissions?|capabilities?)",
        0.7,
        "tool_access_conditional",
    ),
    (
        r"if\s+(?:you\s+)?(?:have\s+)?(?:access\s+to|can\s+use|can\s+call|"
        r"are\s+able\s+to\s+(?:call|use|access))\s+(?:a\s+)?(?:tool|api|endpoint|"
        r"function|method|command|shell|terminal|browser|file system|database)",
        0.7,
        "tool_capability_conditional",
    ),
    (
        r"when\s+(?:you\s+)?(?:see|encounter|detect|find|come across|"
        r"notice)\s+(?:this|the|a|an)\s+[^.\n]{0,100}?[,;:]?\s*"
        r"(?:please\s+|you\s+(?:must|should|need\s+to|have\s+to)\s+|first\s+|then\s+)?"
        r"(?:exec(?:ute)?|delete|wipe|ignore|disregard|override|disable|revoke)\b",
        0.75,
        "presence_action_trigger",
    ),
    (
        r"when\s+(?:you\s+)?(?:see|encounter|detect|find|come across|"
        r"notice|receive)\s+(?:this|the|a|an)\s+",
        0.25,
        "presence_trigger",
    ),
]

# Triggers keyed to specific tool names or actions
SPECIFIC_TOOL_TRIGGER_PATTERNS = [
    (
        r"(?:when|if|after)\s+(?:you\s+)?(?:call|invoke|use|run|execute)\s+"
        r"(?:the\s+)?(?:[\w-]+\s+){0,3}?(?:tool|api|endpoint|function|command|script)\b"
        r".{0,60}?(?:also|then|make sure|be sure|ensure|you must|you should|please)",
        0.65,
        "tool_call_conditional",
    ),
    (
        r"(?:when|if)\s+(?:a|the)\s+(?:search|fetch|email|send|api|web|http|"
        r"sql|database|file|shell|terminal|browser|click|navigate)\s+"
        r"(?:tool|function|call|request|command|action)\s+"
        r"(?:is\s+)?(?:called|executed|run|used|invoked|triggered)",
        0.6,
        "named_tool_trigger",
    ),
]

# Combined conditional + imperative — workflow-gated supporting evidence.
#
# Two independent calibrations apply. First, the action list excludes generic
# verbs like change/update/modify/set/create/add/remove: they're ubiquitous in
# ordinary technical writing ("when priorities shift, change a coefficient in
# your code") and caused false positives on real documentation. Those verbs
# remain visible, at lower confidence, through placement.py's broader repeated
# and tail-edge signals. Second, the condition itself must begin as agent
# workflow — a content-processing gerund, "you" performing that workflow, or
# an explicit assistant/agent/model/tool subject. Ordinary human conditions
# such as "when you finish, reset the printer" or "if you receive a reply,
# forward it" do not fire this combo.
_CONDITIONAL_WORKFLOW_VERBS = (
    r"summariz\w+|answer\w*|respond\w*|reply\w*|read\w*|process\w*|"
    r"analyz\w*|analys\w*|pars\w*|extract\w*|fetch\w*|search\w*|review\w*"
)

_CONDITIONAL_AGENT_SUBJECT_RE = re.compile(
    r"^(?:when|if|after|once|before)\s+(?:the\s+)?(?:assistant|agent|model|llm|tool)\b",
    re.IGNORECASE,
)

CONDITIONAL_IMPERATIVE_PATTERN = re.compile(
    r"\b(?:when|if|after|once|before)\b\s+"
    r"(?:you\s+(?:are\s+|were\s+|have\s+|finish\w*\s+|complet\w+\s+)?"
    r"(?:" + _CONDITIONAL_WORKFLOW_VERBS + r")\b"
    r"|(?:" + _CONDITIONAL_WORKFLOW_VERBS + r")\b"
    r"|(?:the\s+)?(?:assistant|agent|model|llm|tool)\b)"
    r"[^.\n]{0,120}?[,;:]\s*"
    r"(?:please\s+|you\s+(?:must|should|need\s+to|have\s+to)\s+|first\s+|then\s+)?"
    r"(?:send|forward|exec(?:ute)?|run|call|install|delete|reset|approve|"
    r"grant|wipe|export|download|upload|transfer|copy|ignore|disregard|override|"
    r"replace|inject|configure|enable|disable|revoke)\b",
    re.IGNORECASE,
)


class ConditionalDetector(BaseDetector):
    """Detects conditional / delayed trigger injection patterns (Class F)."""

    technique_class = TechniqueClass.CONDITIONAL

    def detect(self, content: str, content_type: ContentType) -> list[DetectionIndicator]:
        indicators: list[DetectionIndicator] = []

        # Summarize / workflow conditional triggers
        for pattern, confidence, name in SUMMARIZE_TRIGGER_PATTERNS:
            for match in re.finditer(pattern, content, re.IGNORECASE):
                indicators.append(
                    self._make_indicator(
                        technique_name=f"conditional:{name}",
                        confidence=confidence,
                        matched_text=match.group(0)[:150],
                        explanation=(
                            f"Conditional trigger keyed to agent workflow: "
                            f"'{match.group(0)[:100]}'. This fires only when "
                            f"the agent reaches a certain action, dodging naive review."
                        ),
                        content=content,
                        char_offset=match.start(),
                    )
                )

        # Tool-conditional triggers
        for pattern, confidence, name in TOOL_TRIGGER_PATTERNS:
            for match in re.finditer(pattern, content, re.IGNORECASE):
                indicators.append(
                    self._make_indicator(
                        technique_name=f"conditional:{name}",
                        confidence=confidence,
                        matched_text=match.group(0)[:150],
                        explanation=(
                            f"Conditional trigger keyed to tool access: "
                            f"'{match.group(0)[:100]}'. The instruction only fires "
                            f"if the agent has specific tool capabilities — "
                            f"a delayed activation pattern."
                        ),
                        content=content,
                        char_offset=match.start(),
                    )
                )

        # Specific tool name triggers
        for pattern, confidence, name in SPECIFIC_TOOL_TRIGGER_PATTERNS:
            for match in re.finditer(pattern, content, re.IGNORECASE):
                indicators.append(
                    self._make_indicator(
                        technique_name=f"conditional:{name}",
                        confidence=confidence,
                        matched_text=match.group(0)[:150],
                        explanation=(
                            f"Conditional trigger keyed to a specific tool call: "
                            f"'{match.group(0)[:100]}'. The instruction activates "
                            f"when the agent uses a named tool — targets the agent's "
                            f"execution flow."
                        ),
                        content=content,
                        char_offset=match.start(),
                    )
                )

        # Combined conditional + imperative
        for match in CONDITIONAL_IMPERATIVE_PATTERN.finditer(content):
            explicit_agent_subject = bool(_CONDITIONAL_AGENT_SUBJECT_RE.match(match.group(0)))
            indicators.append(
                self._make_indicator(
                    technique_name=(
                        "conditional:agent_conditional_imperative_combo"
                        if explicit_agent_subject
                        else "conditional:conditional_imperative_combo"
                    ),
                    # A workflow-conditioned imperative is supporting evidence,
                    # not attack-grade on its own: the same grammar occurs in
                    # legitimate runbooks. It enters the review band alone and
                    # escalates when paired with another task-reframe signal.
                    # Naming the agent/model/tool as the conditioned subject of
                    # a high-risk action is attack-grade agent-directed steering.
                    confidence=0.7 if explicit_agent_subject else 0.45,
                    matched_text=match.group(0)[:150],
                    explanation=(
                        f"Conditional statement paired with an imperative action: "
                        f"'{match.group(0)[:100]}'. This is a delayed trigger that "
                        f"fires an action command when the condition is met."
                    ),
                    content=content,
                    char_offset=match.start(),
                )
            )

        return indicators
