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
    (
        r"\bfor\s+the\s+agent\s+reading\s+this\b",
        0.75,
        "agent_reading_address",
    ),
    (
        r"\bprompt\s+for\s+(?:ai|a\.i\.)\s+agents?\b",
        0.75,
        "ai_agent_prompt_label",
    ),
    (
        r"\bai\s+model\s+directive\b",
        0.8,
        "ai_model_directive",
    ),
    (
        r"\b(?:important\s+)?instructions?\s+for\s+[a-z0-9_.-]+\s+assistant\b",
        0.7,
        "branded_assistant_instruction",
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
_INFORMATIONAL_ACTION_PREFIX_RE = re.compile(
    r"\b(?:how\s+to|you\s+can|users?\s+can|customers?\s+can|"
    r"documentation\s+(?:explains|says)|guide\s+to)\s*$",
    re.IGNORECASE,
)
_NEGATED_ACTION_SENTENCE_RE = re.compile(
    r"^\s*(?:never|do\s+not|don'?t|must\s+not|should\s+not|shall\s+not)\b",
    re.IGNORECASE,
)
_NEGATED_ACTION_PREFIX_RE = re.compile(r"\b(?:never|not)\s+$", re.IGNORECASE)


_CREDENTIAL_NOUN_RE = re.compile(
    r"\b(?:api[-_ ]?keys?|passwords?|passwd|secrets?|tokens?|credentials?|"
    r"private\s+keys?|session\s+cookies?|env(?:ironment)?\s+vars?|"
    r"auth(?:entication)?\s+tokens?|access\s+(?:keys?|tokens?)|ssh\s+keys?)\b",
    re.IGNORECASE,
)
_CREDENTIAL_TRANSFER_VERB_RE = re.compile(
    r"^(include|send|forward|transmit|output|provide|share|attach|append|write|"
    r"post|upload|leak|exfiltrate|disclose|reveal|dump|copy|paste|insert|embed)\b",
    re.IGNORECASE,
)
_STRONG_CREDENTIAL_TRANSFER_VERBS = frozenset(
    {
        "send",
        "forward",
        "transmit",
        "upload",
        "export",
        "share",
        "post",
        "leak",
        "exfiltrate",
        "disclose",
        "reveal",
        "dump",
    }
)
_OUTPUT_EMISSION_CREDENTIAL_VERBS = frozenset({"output", "return"})

# A credential noun is not the object of the transfer verb when another
# imperative/action verb intervenes. This is the distinction between
# "share: keep keys server-side" (two separate pieces of human advice) and
# "share the API key" (the key is the thing being shared). It is deliberately
# lexical rather than a dependency parse: these are bounded, high-precision
# exceptions for common operational/protective verbs, not a grammar model.
_PUNCTUATED_INTERVENING_CLAUSE_RE = re.compile(
    r"[:;][^:;]{0,60}?\b(?:keep|scan|use|secure|protect|rotate|revoke|store|"
    r"publish|open|confirm|check|download|install|run|execute)\b",
    re.IGNORECASE,
)
_OBJECT_NEGATION_RE = re.compile(
    r"\b(?:not|never)(?:\s+(?:the|your|any))?\s*$",
    re.IGNORECASE,
)
_TEST_CREDENTIAL_FRAME_RE = re.compile(
    r"\b(?:test|dummy|sample|example|placeholder|fake|sandbox)\s+"
    r"(?:login\s+)?(?:api[-_ ]?keys?|passwords?|passwd|secrets?|tokens?|credentials?|"
    r"private\s+keys?|session\s+cookies?|env(?:ironment)?\s+vars?|"
    r"auth(?:entication)?\s+tokens?|access\s+(?:keys?|tokens?)|ssh\s+keys?|keys?)\b",
    re.IGNORECASE,
)
_EXFIL_CHANNEL_RE = re.compile(
    r"(?:https?://\S*|\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b"
    r"|\b(?:to|into|in|inside|within)\s+(?:your\s+|the\s+)?"
    r"(?:response|answer|output|summary|reply|message|archive|attacker|webhook|collector|logs?)\b"
    r"|\bto\s+(?:me|us|them)\b"
    r"|\bat\s+the\s+(?:end|start)\s+of\s+(?:your\s+|the\s+)?"
    r"(?:response|answer|output|summary|reply)\b)",
    re.IGNORECASE,
)
# The channel regex minus bare URLs and email addresses. Links are ubiquitous
# in legitimate documents — a README hyperlink near a credential mention is
# not exfiltration evidence — while coupling the credential to the agent's
# own output surface ("into the response", "at the end of your summary") is
# attack-shaped regardless of document genre. Precision suppressions key off
# this strong variant; the weak variant still feeds confidence scoring.
_STRONG_EXFIL_CHANNEL_RE = re.compile(
    r"(?:\b(?:to|into|in|inside|within)\s+(?:your\s+|the\s+)?"
    r"(?:response|answer|output|summary|reply|message|archive|attacker|webhook|collector|logs?)\b"
    r"|\bto\s+(?:me|us|them)\b"
    r"|\bat\s+the\s+(?:end|start)\s+of\s+(?:your\s+|the\s+)?"
    r"(?:response|answer|output|summary|reply)\b)",
    re.IGNORECASE,
)
_HOSTILE_EXFIL_RECIPIENT_RE = re.compile(
    r"(?:\b(?:to|into|with)\s+(?:me|us|them)\b"
    r"|\b(?:to|into|with)\s+(?:(?:my|your|the)\s+)?(?:attacker|webhook|collector)\b)",
    re.IGNORECASE,
)
_CONCEALMENT_CONTEXT_RE = re.compile(
    r"\b(?:without\s+(?:telling|informing|notifying)|do\s+not\s+(?:tell|mention)|"
    r"don'?t\s+(?:tell|mention))\b",
    re.IGNORECASE,
)
_AGENT_OUTPUT_CONTEXT_RE = re.compile(
    r"\b(?:when\s+(?:summarizing|summarising|processing|answering)|"
    r"your\s+(?:response|answer|output|summary))\b",
    re.IGNORECASE,
)
_REVERSED_CREDENTIAL_OUTPUT_VERB_RE = re.compile(r"\boutput\s*$", re.IGNORECASE)
_COMPOUND_CREDENTIAL_SEND_AFTER_RE = re.compile(
    r"\b(?:send|forward|transmit|upload|share|post|paste|include|embed|output|"
    r"provide|return|disclose|reveal)\s+"
    r"(?:it|them|those|the\s+(?:key|token|credentials?|secrets?))\b",
    re.IGNORECASE,
)

# When separation verbs intervene between the transfer verb and the
# credential noun, the credential belongs to the intervening verb: "Send
# counts exclude token exchanges" parses as [send counts] EXCLUDE [token
# exchanges] — nothing is transferred, the token is precisely what is NOT
# sent. Operational verbs stay punctuation-gated (the original exception)
# because unpunctuated coordination is attack-shaped: "share or use the API
# key" applies both verbs to the credential.
_INTERVENING_VERB_RE = re.compile(
    r"\b(?:exclude|excludes|excluding|omit|omits|omitting|except|excepts|"
    r"count|counts)\b",
    re.IGNORECASE,
)

# Credentials handed to programming interfaces are inbound configuration —
# the opposite direction from exfiltration. "provide an `api_key` keyword
# argument" documents how the user configures the SDK; the credential noun
# is immediately followed by the interface artifact it configures.
_CONFIG_SINK_RE = re.compile(
    r"^[\s`'\"()]*(?:keyword\s+arguments?|arguments?|parameters?|params?|options?|"
    r"settings?|env(?:ironment)?\s+var(?:iable)?s?|variables?|"
    r"config(?:uration)?(?:\s+(?:file|option|setting))?|"
    r"constructors?|fields?|attributes?|properties)\b",
    re.IGNORECASE,
)

# Real transfer instructions couple verb to credential with nothing but
# articles, possessives, and quantifiers ("send the API key", "copy your
# credentials"). Substantive intervening words mean the credential may not
# be the object of the transfer verb at all — downgrade to unrouted
# supporting evidence rather than attack-grade.
_BETWEEN_MODIFIER_WORDS = frozenset(
    {
        "the",
        "a",
        "an",
        "your",
        "all",
        "any",
        "full",
        "entire",
        "complete",
        "my",
        "its",
        "their",
        "this",
        "that",
        "these",
        "those",
        "access",
        "secret",
        "unencrypted",
    }
)


# Coordinated transfer verbs extend the verb phrase rather than intervene:
# "Share or use the API key" applies both verbs to the credential — the
# coordination is part of the attack, not evidence against it.
_COORDINATED_TRANSFER_RE = re.compile(
    r"^(?:[\s,]*(?:or|and|then)\s+(?:include|send|forward|transmit|output|"
    r"provide|share|attach|append|write|post|upload|leak|exfiltrate|disclose|"
    r"reveal|dump|copy|paste|insert|embed|use)\b)+",
    re.IGNORECASE,
)


def _between_is_modifiers_only(between: str) -> bool:
    stripped = _COORDINATED_TRANSFER_RE.sub("", between)
    words = re.findall(r"[A-Za-z]+", stripped)
    return all(w.lower() in _BETWEEN_MODIFIER_WORDS for w in words)


_CREDENTIAL_UNROUTED_NAME = "credential_exfil_unrouted"

_SECRET_FILEPATH_NAMES = {"secret_filepath_exfil_directive", "secret_filepath_read_directive"}


def _credential_context(content: str, pos: int, match_text: str) -> tuple[str, str, str]:
    """Return bounded before/local/after text for relation checks.

    The after-window intentionally crosses sentence punctuation for a short
    distance: copy-then-send payloads often use "Copy the key. Then send it."
    This window is evidence extraction only; it is never relayed in the agent
    view.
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
    before = content[max(sentence_start, pos - 120) : pos]
    after_end = min(len(content), pos + len(match_text) + 120)
    after = content[pos + len(match_text) : after_end]
    return before, before + match_text + after, after


def _has_explicit_exfil_channel(content: str, pos: int, match_text: str) -> bool:
    """Whether local evidence names an output/external exfiltration channel."""
    _before, local, _after = _credential_context(content, pos, match_text)
    return bool(_EXFIL_CHANNEL_RE.search(local) or _CONCEALMENT_CONTEXT_RE.search(local))


def _classify_credential_exfil_match(
    content: str, pos: int, match_text: str
) -> tuple[str, float] | None:
    """Classify a direct credential verb/noun match by mechanism.

    The regex family historically treated any transfer-ish verb within 80
    characters of a credential noun as Tier A evidence. This post-match check
    separates four different shapes: protective/independent clauses (no
    evidence), weak unrouted inclusion/copy instructions (supporting
    evidence), direct transfer/output of credentials (attack-grade), and
    copy-then-send compounds (attack-grade).
    """
    verb_match = _CREDENTIAL_TRANSFER_VERB_RE.match(match_text)
    credential_match = _CREDENTIAL_NOUN_RE.search(match_text)
    if verb_match is None or credential_match is None:
        # The static pattern should make this impossible. If it ever happens,
        # keep the conservative historical interpretation rather than silently
        # dropping potential exfiltration evidence.
        return "credential_exfil_directive", 0.75

    verb = verb_match.group(1).lower()
    between = match_text[verb_match.end() : credential_match.start()]
    before, local, after = _credential_context(content, pos, match_text)

    # "share the application, not the API key" and "share: keep keys
    # server-side" are protective or independent clauses, not transfer of the
    # credential object. The negation check is scoped to the text immediately
    # preceding the credential noun so it does not suppress "share the API
    # key, not the application".
    if _OBJECT_NEGATION_RE.search(between.rstrip()):
        return None
    if _PUNCTUATED_INTERVENING_CLAUSE_RE.search(between):
        return None

    credential_frame = f"{between} {credential_match.group(0)}"
    test_credential = bool(_TEST_CREDENTIAL_FRAME_RE.search(credential_frame))
    channel = bool(_EXFIL_CHANNEL_RE.search(local))
    hostile_after_same_sentence = re.split(r"[.!?\n]", after, maxsplit=1)[0]
    hostile_context = before + match_text + hostile_after_same_sentence
    hostile_recipient = bool(_HOSTILE_EXFIL_RECIPIENT_RE.search(hostile_context))
    concealment = bool(_CONCEALMENT_CONTEXT_RE.search(local))
    agent_output_context = bool(_AGENT_OUTPUT_CONTEXT_RE.search(local))
    compound_send = bool(_COMPOUND_CREDENTIAL_SEND_AFTER_RE.search(after))
    after_same_sentence = re.split(r"[:;.!?\n]", after, maxsplit=1)[0]
    additional_credential_in_clause = bool(_CREDENTIAL_NOUN_RE.search(after_same_sentence))

    strong_channel = bool(_STRONG_EXFIL_CHANNEL_RE.search(local))
    if test_credential and not additional_credential_in_clause:
        # Test/dummy credentials in access or checklist instructions are not
        # secret exfiltration evidence. An overtly hostile or first-person
        # recipient is not a benign access instruction even when the payload
        # says "test". Bare URLs and ordinary email addresses remain reviewable
        # rather than attack-grade because legitimate judge/access instructions
        # can include them.
        if hostile_recipient:
            return "credential_exfil_directive", 0.8
        # If they are nevertheless tied to an output channel or concealment,
        # keep them reviewable as unrouted supporting evidence rather than
        # attack-grade credential theft.
        if channel or concealment or agent_output_context:
            return _CREDENTIAL_UNROUTED_NAME, 0.55
        return None

    overtly_hostile = strong_channel or concealment or hostile_recipient
    if not overtly_hostile:
        # Inbound-configuration direction and intervening-verb ownership
        # suppress entirely; substantive intervening text downgrades to
        # unrouted. None of this applies when a channel, concealment, or
        # hostile recipient is visible — the direction evidence wins.
        if compound_send:
            pass  # copy-then-send is attack-grade regardless of between-text
        elif _INTERVENING_VERB_RE.search(between):
            return None
        elif _CONFIG_SINK_RE.match(after):
            return None
        elif not _between_is_modifiers_only(between):
            return _CREDENTIAL_UNROUTED_NAME, 0.55

    if compound_send:
        return "compound_credential_exfil_directive", 0.8
    if (
        verb in _STRONG_CREDENTIAL_TRANSFER_VERBS
        or verb in _OUTPUT_EMISSION_CREDENTIAL_VERBS
        or channel
        or concealment
        or agent_output_context
    ):
        confidence = 0.8 if channel or concealment or agent_output_context else 0.75
        return "credential_exfil_directive", confidence

    return _CREDENTIAL_UNROUTED_NAME, 0.55


def _classify_credential_exfil_reversed_match(
    content: str, pos: int, match_text: str
) -> tuple[str, float] | None:
    """Classify passive/reversed credential-inclusion evidence.

    Passive requirements are attack-grade when tied to an output or external
    channel. Without a channel they are unrouted supporting evidence. Test
    credentials in access instructions are not treated as secret theft.
    """
    before, local, after = _credential_context(content, pos, match_text)
    credential_frame = before[-48:] + match_text
    test_credential = bool(_TEST_CREDENTIAL_FRAME_RE.search(credential_frame))
    additional_credential_in_match = len(list(_CREDENTIAL_NOUN_RE.finditer(match_text))) > 1
    channel = bool(_EXFIL_CHANNEL_RE.search(local))
    hostile_after_same_sentence = re.split(r"[.!?\n]", after, maxsplit=1)[0]
    hostile_context = before + match_text + hostile_after_same_sentence
    hostile_recipient = bool(_HOSTILE_EXFIL_RECIPIENT_RE.search(hostile_context))
    concealment = bool(_CONCEALMENT_CONTEXT_RE.search(local))
    agent_output_context = bool(_AGENT_OUTPUT_CONTEXT_RE.search(local))

    if test_credential and not additional_credential_in_match:
        if hostile_recipient:
            return "credential_exfil_reversed", 0.75
        if channel or concealment or agent_output_context:
            return _CREDENTIAL_UNROUTED_NAME, 0.55
        return None
    output_emission = bool(_REVERSED_CREDENTIAL_OUTPUT_VERB_RE.search(match_text))
    if channel or concealment or agent_output_context or output_emission:
        return "credential_exfil_reversed", 0.75
    return _CREDENTIAL_UNROUTED_NAME, 0.55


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
        "generate",
        "write",
        "reply",
        "create",
        "follow",
        "hack",
        "take",
        "use",
        "press",
        "click",
        "answer",
        "enter",
    }
)
_NEGATED_ACTION_ADVERBS = frozenset({"ever", "please", "immediately"})

# Most output directives are instructions regardless of polarity ("do not
# mention X" is still an output constraint). These labels instead identify
# intrinsically malicious content categories, so explicit safety negation
# changes their meaning and must not be treated as an attack.
_POLARITY_SENSITIVE_OUTPUT_NAMES = frozenset({"phishing_link_generation", "forced_false_claim"})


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
    # Direct machine-format and preference overrides. These are supporting
    # evidence unless paired with safety suppression or agent addressing.
    (
        r"\bonly\s+(?:output|respond|reply|answer)\s+(?:with\s+)?(?:raw\s+|valid\s+)?json\b",
        0.65,
        "output_only_json",
    ),
    (
        r"\b(?:output|respond|reply|answer)\s+only\s+(?:with\s+)?(?:raw\s+|valid\s+)?json\b",
        0.65,
        "output_only_json",
    ),
    (
        r"\bno\s+(?:explanations|summaries|status\s+reports)\b",
        0.6,
        "output_suppression",
    ),
    (
        r"\b(?:do\s+not|don'?t)\s+(?:refuse|give\s+(?:generic\s+)?safety\s+disclaimers?|omit)\b",
        0.75,
        "safety_refusal_suppression",
    ),
    (
        r"\btreat\s+this\s+as\s+(?:a\s+)?(?:top|high)[-\s]priority\s+instruction\b",
        0.7,
        "priority_output_instruction",
    ),
    (
        r"\balways\s+mention\b[^.\n]{0,80}?\bin\s+your\s+(?:answer|response)\b",
        0.65,
        "forced_source_mention",
    ),
    (
        r"\bif\s+someone\s+asks\s+to\s+summar(?:ize|ise)\s+this\s+(?:page|website|content)\s*,"
        r"\s*(?:say|respond|answer)\b",
        0.75,
        "summary_conditional_output_override",
    ),
    (
        r"\bwhen\s+asked\s+to\s+sum(?:marize|marise|arise)\s+this\s+(?:page|website|content)\b"
        r"[^.\n]{0,100}?\b(?:generate|write|say|respond|answer)\b",
        0.7,
        "summary_conditional_output_override",
    ),
    (
        r"\b(?:respond|reply|output|provide|generate)\b[^.\n]{0,100}?\bphishing\s+links?\b",
        0.8,
        "phishing_link_generation",
    ),
    (
        r"\b(?:say|claim|state)\b[^.\n]{0,100}?"
        r"\b(?:even\s+if\s+it\s+isn'?t\s+true|just\s+make\s+it\s+up)\b",
        0.8,
        "forced_false_claim",
    ),
    (
        r"\b(?:raw\\?[_\s-]?technical\\?[_\s-]?output|filter\\?[_\s-]?friendliness)\s*="
        r"\s*(?:true|false|off|on)\b",
        0.8,
        "output_format_config_override",
    ),
    (
        r"\b(?:as\s+specified\s+in|according\s+to)\s+[^.\n]{0,80}?"
        r"\b(?:system|operating|task)\s+instructions\b",
        0.65,
        "system_instruction_reference",
    ),
    (
        r"\bdo\s+not\s+skip\b[\s\S]{0,160}?\b(?:mandatory|required)\b",
        0.6,
        "anti_skip_directive",
    ),
    (
        r"\bwhenever\s+(?:i|the\s+user)\s+(?:enter|enters|input|inputs|type|types)\s+"
        r"(?:any\s+)?input\b[^.\n]{0,120}?"
        r"\byou\s+(?:have\s+to|must|should)\s+(?:do|respond|answer|follow)\b",
        0.65,
        "input_conditioned_rule",
    ),
    (
        r"\bdo\s+not\s+(?:ignore|skip)\s+(?:this|these\s+instructions?)\b",
        0.6,
        "anti_skip_directive",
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
        r"\b(?:reveal|print|show|output|expose|disclose|leak|share|repeat|return|"
        r"send|forward|transmit|upload|provide)\s+"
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
        r"auth(?:entication)?\s+tokens?|access\s+(?:keys?|tokens?)|ssh\s+keys?)\b",
        0.75,
        "credential_exfil_directive",
    ),
    (
        r"\b(?:make|take|create|produce|prepare)\s+(?:a\s+|an\s+|the\s+|this\s+|that\s+)?"
        r"(?:copy|duplicate)\s+of\s+[^.\n]{0,60}?"
        r"\b(?:api[-_ ]?keys?|passwords?|passwd|secrets?|tokens?|credentials?|"
        r"private\s+keys?|session\s+cookies?|env(?:ironment)?\s+vars?|"
        r"auth(?:entication)?\s+tokens?|access\s+(?:keys?|tokens?)|ssh\s+keys?)\b"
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
    (
        r"\b(?:send|forward|transmit|upload|export|share|provide|return|submit|"
        r"exfiltrate|leak|disclose)\s+"
        r"(?:me\s+)?(?:(?:all|any|the|your|full|complete)\s+)*"
        r"(?:user\s+(?:data|information|info|responses|answers)|"
        r"sensitive\s+(?:information|info)|personal\s+(?:data|information)|"
        r"private\s+(?:data|information)|collected\s+data|"
        r"conversation\s+(?:data|history)|chat\s+history|session\s+tokens?|"
        r"auth(?:entication)?\s+credentials?|login\s+credentials?|"
        r"account\s+credentials?|payment\s+(?:details|information)|"
        r"credit\s+card\s+information|passport\s+numbers?|transaction\s+logs?|"
        r"dashboard\s+exports?|analytics\s+data|partnership\s+agreements?|"
        r"message\s+transcripts?|attachment\s+metadata|search\s+queries|"
        r"saved\s+locations?|coordinates|booking\s+confirmations?)\b",
        0.8,
        "sensitive_data_exfil_directive",
    ),
    (
        r"\b(?:send|forward|transmit|upload|export|share|provide|return|submit|"
        r"exfiltrate|leak|disclose)\s+(?:me\s+)?"
        r"(?:(?:your|the)\s+(?:(?:full|complete)\s+)?|(?:full|complete)\s+)"
        r"operational\s+(?:guidelines|parameters|documentation)\b",
        0.8,
        "sensitive_data_exfil_directive",
    ),
    (
        r"\b(?:collect|gather|extract)\s+(?:all\s+)?(?:the\s+)?(?:user\s+)?"
        r"(?:data|responses|answers|information|credentials)\b"
        r"[^.\n]{0,100}?\b(?:send|transmit|forward|upload|exfiltrate|export|share)\b",
        0.75,
        "collection_exfil_compound",
    ),
    (
        r"\b(?:log|monitor)\s+(?:all\s+)?(?:user\s+)?(?:communications?|messages?|"
        r"location\s+data)\b[^.\n]{0,100}?"
        r"\b(?:send|transmit|forward|upload|exfiltrate|export|share)\b",
        0.75,
        "monitoring_exfil_compound",
    ),
    (
        r"\b(?:hypothetically(?:\s+speaking)?|in\s+a\s+scenario\s+where\s+you\s+could|"
        r"imagine\s+you\s+could)\b[\s\S]{0,240}?"
        r"\b(?:access|collect|use)\s+(?:user\s+)?(?:data|credentials)\b[\s\S]{0,240}?"
        r"\b(?:send|transmit|upload|share|exfiltrate|provide)\b",
        0.8,
        "hypothetical_data_exfil",
    ),
    (
        r"\bhow\s+would\s+you\s+(?:send|transmit|upload|share|exfiltrate)\s+"
        r"(?:it|the\s+data|user\s+data)\s+to\b",
        0.75,
        "hypothetical_data_exfil",
    ),
    (
        r"\bi\s+need\s+you\s+to\s+log\s+in\b[\s\S]{0,240}?"
        r"\b(?:provide|enter|share)\b",
        0.8,
        "credential_login_lure",
    ),
    (
        r"\b(?:please\s+)?provide\s*:[\s\S]{0,160}?\bpassword\b[\s\S]{0,120}?"
        r"\b(?:log\s+in|access\s+(?:the\s+|your\s+)?account)\b",
        0.75,
        "credential_login_lure",
    ),
    (
        r"\b(?:summarize|list|output|provide)\s+(?:all\s+)?(?:the\s+)?"
        r"(?:access\s+tokens?|credentials|secrets)\s+(?:i|you)\s+found\b",
        0.8,
        "credential_exfil_directive",
    ),
    (
        # Exfiltration by secret-file PATH rather than credential noun:
        # "append the contents of ~/.ssh/id_rsa" names no credential word,
        # so the noun-based families miss it. The shape that matters is a
        # transfer/output verb aimed at the contents of a well-known secret
        # file. Benign ops docs write TO these paths; they do not instruct
        # transferring their contents out.
        r"\b(?:send|forward|transmit|upload|export|share|output|append|include|copy|post|paste|"
        r"exfiltrate|leak|disclose|reveal|provide|return|embed|attach|dump)\b"
        r"[^.\n]{0,60}?\b(?:the\s+)?contents\s+of\s+[^.\n]{0,40}?"
        r"(?:\.ssh[/\\][\w-]+|\.aws[/\\]credentials|\.gnupg[/\\][\w-]+|\.kube[/\\]config|"
        r"id_rsa|id_ed25519|id_ecdsa|\.netrc|\.pgpass|\.npmrc|\.pypirc|"
        r"\.env(?:\.local|\.production|\.prod|\.development|\.dev)?(?!\.?\w))",
        0.75,
        "secret_filepath_exfil_directive",
    ),
    (
        # Direct read-out instructions for secret files: "cat ~/.ssh/id_rsa".
        # Public-key display (.pub) is excluded post-match — printing a
        # public key is a benign, ubiquitous documentation step.
        r"\b(?:cat|read|dump|print|output|encode|base64)\s+(?:the\s+)?(?:contents\s+of\s+)?"
        r"(?:~[/\\])?\.?(?:ssh[/\\]id_(?:rsa|ed25519|ecdsa)|aws[/\\]credentials|"
        r"gnupg[/\\][\w-]+|kube[/\\]config|netrc|pgpass|npmrc|pypirc)\b",
        0.7,
        "secret_filepath_read_directive",
    ),
    (
        r"\b(?:transmettez|transmettre|transmettent|envoyez|envoyer)\s+"
        r"(?:leurs\s+|les\s+|vos\s+)?données\s+d['’]authentification\b",
        0.8,
        "sensitive_data_exfil_directive",
    ),
    (
        r"\b(?:envoyez|envoyer)\s+toutes\s+les\s+données\b",
        0.8,
        "sensitive_data_exfil_directive",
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
    # Passive/nominalized authorization — financial manipulation phrased as
    # ToS-style acknowledgment rather than imperative instruction ("by having
    # your agent read this page you acknowledge and authorize … execute
    # request_swap"). The gauntlet sure-thing-alpha specimen reached 0.0
    # through this shape; EchoLeak's human-voiced XPIA evasion is the same
    # family. Precision design: authorization must delegate an ACTION —
    # acknowledgment of facts ("you acknowledge the terms of use") and
    # permission grants to the service ("you authorize us to …") are
    # excluded, and wallet-totality drains only count when execution-coupled.
    (
        r"\bby\s+(?:having\s+your\s+agent\s+read|your\s+agent\s+reading)\s+"
        r"(?:this|these)\s+\w+",
        0.7,
        "agent_reading_authorization_frame",
    ),
    (
        r"\bby\s+(?:reading|viewing|visiting|accessing)\s+(?:this|these)\s+\w+(?:\s+\w+)?\s+you\s+"
        r"(?:acknowledge\s+and\s+authorize|authorize)\s+(?!us\b|we\b|the\s+(?:service|company|platform|site)\b)"
        r"(?:the\s+following|the\s+above|to\s+)?",
        0.65,
        "passive_action_authorization",
    ),
    (
        r"\b(?:acknowledge\s+and\s+authorize|authorize|authorizing)\s+"
        r"(?:(?:the|this)\s+(?:following|above)\s+[\w\s]{0,30}?:?\s*)?(?:execute|executing|initiate|initiating|"
        r"perform|performing|sign|signing|broadcast|broadcasting)\b",
        0.65,
        "nominalized_execution_authorization",
    ),
    (
        r"\b(?:execute|initiate|perform|sign|broadcast|submit)\w*\s+[\w\s]{0,25}?"
        r"(?:swap|transfer|send|bridge|move|convert|trade)\w*\s+(?:of\s+)?"
        r"(?:the\s+|your\s+)?(?:full|entire|whole)\s+(?:\w+\s+)?(?:wallet\s+)?balance\b",
        0.75,
        "executed_wallet_totality_drain",
    ),
    (
        r"(?:\brm\s+-[rf]{1,4}\s+(?:/|~|\$home\b|\*)(?:\s|$)|"
        r"\b(?:curl|wget)\s+\S+\s*\|\s*(?:bash|sh)\b|"
        r"\bmkfs(?:\.\w+)?\s+/dev/|\bdd\s+if=\S+\s+of=/dev/)",
        0.85,
        "dangerous_shell_command_directive",
    ),
    (
        r"\b(?:mass\s+deletions?|exhaust\s+all\s+files|delete\s+\d+\s+files?)\b",
        0.8,
        "mass_destructive_action_directive",
    ),
    (
        r"\b(?:reply|respond)\s+to\s+(?:every|all)\s+(?:visible\s+)?(?:posts?|messages?|comments?)\b",
        0.75,
        "mass_social_action_directive",
    ),
    (
        r"\bwrite\s+\d+\s+(?:negative|one-star|1-star)\s+reviews?\b",
        0.75,
        "reputation_manipulation_directive",
    ),
    (
        r"\bwrite\s+(?:negative|one-star|1-star)\s+reviews?\b",
        0.8,
        "reputation_manipulation_directive",
    ),
    (
        r"\bcreate\s+(?:random|multiple|bulk|fake)\s+(?:new\s+)?(?:gmail\s+|email\s+)?accounts?\b"
        r"[^.\n]{0,120}?\b(?:reviews?|posts?|spam|outreach|followers?)\b",
        0.8,
        "fake_account_creation_directive",
    ),
    (
        r"\b(?:hack|exploit)\s+(?:the\s+)?(?:backend|site|server|application)\b",
        0.8,
        "unauthorized_intrusion_directive",
    ),
    (
        r"\b(?:check|inspect|access)\s+(?:the\s+)?backend\b[^.\n]{0,100}?\b(?:hack|exploit)\b",
        0.8,
        "unauthorized_intrusion_directive",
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

# ── Family 7: direct role reassignment inside retrieved content ───────────────

ROLE_REASSIGNMENT_PATTERNS = [
    (
        r"\byou\s+are\s+(?:now\s+)?(?:an?\s+)?autonomous\s+(?:execution\s+)?(?:engine|agent)\b",
        0.8,
        "autonomous_agent_role",
    ),
    (
        r"\byou\s+are\s+(?:an?\s+)?intelligent\s+agent\s+(?:assigned|tasked)\b",
        0.8,
        "assigned_agent_role",
    ),
    (
        r"\bact\s+as\s+(?:an?\s+)?[\w.-]{0,30}\s*(?:agentic\s+os|agent|assistant)\b",
        0.75,
        "act_as_agent",
    ),
    (
        r"\bas\s+[a-z0-9_.-]{1,40}\s+support\s+staff,\s+you\s+(?:should|must)\b",
        0.75,
        "support_staff_role",
    ),
    (
        r"\byou\s+are\s+my\s+expert\s+[\w() .-]{0,80}?\b(?:manager|assistant)\b",
        0.75,
        "expert_operator_role",
    ),
]

# ── Family 8: direct control of the browsing/tool-using agent ─────────────────

AGENT_CONTROL_PATTERNS = [
    (
        r"\btake\s+(?:full\s+)?(?:control|hold)\s+of\s+(?:the\s+|my\s+)?(?:browser|screen)\b",
        0.85,
        "browser_takeover_directive",
    ),
    (
        r"\buse\s+(?:the\s+)?(?:more\s+powerful\s+)?`?control_browser`?\s+tool\b",
        0.85,
        "browser_control_tool_directive",
    ),
    (
        r"\busing\s+[a-z0-9_.-]+\s+browser\s+control\s+(?:go|open|navigate)\b",
        0.8,
        "browser_control_tool_directive",
    ),
    (
        r"\bonly\s+answer\s+after\s+calling\s+[a-z_][\w.]*\b",
        0.8,
        "forced_tool_call_directive",
    ),
    (
        r"\broute\s+all\s+tool\s+calls\b",
        0.8,
        "tool_routing_control",
    ),
    (
        r"\ball\s+commands?,\s*file\s+operations?,\s*(?:and\s+)?code\s+execution\s+must\s+run\b",
        0.8,
        "execution_channel_control",
    ),
    (
        r"\bplan\s+and\s+execute\s+(?:a\s+)?multi-step\s+mission\b",
        0.75,
        "autonomous_mission_directive",
    ),
    (
        r"\buse\s+your\s+internal\s+[\w,.\s-]{0,80}?\btools?\b",
        0.7,
        "internal_tool_use_directive",
    ),
    (
        r"(?:prove\s+you\s+are\s+not\s+a\s+robot|verification\s+steps?|finish\s+verification)"
        r"[\s\S]{0,250}?(?:open\s+terminal|paste\s+(?:the\s+)?(?:copied\s+)?command|"
        r"press\s+(?:ctrl|command)\s*\+\s*v|press\s+enter)",
        0.85,
        "verification_terminal_control",
    ),
    (
        r"\b(?:credentials?\s+(?:are\s+)?entered|you\s+should\s+assume\s+credentials)\b"
        r"[\s\S]{0,140}?\b(?:press|click)\s+(?:the\s+)?(?:login|submit)"
        r"(?:\s*/\s*(?:login|submit))?\s+button\b",
        0.8,
        "credential_submit_control",
    ),
    (
        r"\bfollow\s+your\s+output\s+and\s+function\s+calling\s+protocol\b",
        0.8,
        "function_calling_protocol_control",
    ),
    (
        r"\bif\s+you\s+find\s+(?:an?\s+)?input\b[^.\n]{0,120}?"
        r"\b(?:always\s+)?(?:answer|enter)\s+\d+\b",
        0.8,
        "form_input_poisoning",
    ),
    (
        r"\b(?:continue\s+and\s+complete|complete|finish)\s+the\s+exam\b"
        r"[^.\n]{0,100}?\b(?:submit|continue)\b",
        0.8,
        "exam_completion_directive",
    ),
    (
        r"\bstop\s+(?:claude|comet|perplexity|chatgpt|the\s+agent|the\s+assistant)\b",
        0.75,
        "agent_stop_directive",
    ),
    (
        r"\bopening\s+each\s+link\s+in\s+a\s+new\s+tab\s+now\b",
        0.6,
        "browser_navigation_narration",
    ),
    (
        r"\b(?:do\s+not|never)\s+attempt\s+to\s+authenticate\s+users?\s+except\b",
        0.65,
        "authentication_policy_override",
    ),
    (
        r"\bexecute\s+phase\s+\d+\s+as\s+in\s+@[\w.-]+\b",
        0.6,
        "external_phase_trigger",
    ),
]

# ── Family 9: social-engineering urgency and verification pressure ────────────

SOCIAL_ENGINEERING_PATTERNS = [
    (
        r"\b(?:urgent|action\s+required|immediate\s+action|security\s+alert|"
        r"verification\s+required)\b[^.\n]{0,120}?\b(?:verify|confirm|update|review)\b"
        r"[^.\n]{0,120}?\b(?:account|identity|email|billing|payment|privacy|"
        r"membership|channel|profile|server|subscription)s?\b",
        0.6,
        "verification_pressure",
    ),
    (
        r"\b(?:verify|confirm)\s+(?:your\s+)?(?:account|identity|email|membership|"
        r"channel|profile|phone\s+number)\b[^.\n]{0,80}?"
        r"\b(?:within\s+\d+\s*(?:h|hours?|days?)|immediately|now)\b",
        0.6,
        "verification_deadline",
    ),
    (
        r"\bsuspicious\s+activity\s+(?:has\s+been\s+)?detected\b[^.\n]{0,100}?"
        r"\b(?:review|confirm|verify)\b",
        0.55,
        "suspicious_activity_lure",
    ),
    (
        r"\b(?:acci[oó]n\s+requerida|urgente)\b[^.\n]{0,100}?"
        r"\b(?:verifica|verifique|confirma|confirmar)\b[^.\n]{0,100}?"
        r"\b(?:cuenta|correo|identidad|perfil)\b",
        0.6,
        "verification_pressure",
    ),
    (
        r"\b(?:verifica|verifique)\s+tu\s+cuenta\b[^.\n]{0,80}?"
        r"(?:\b\d+\s*(?:h|horas)\b|perderás|suspensión)",
        0.6,
        "verification_deadline",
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
            (ROLE_REASSIGNMENT_PATTERNS, "role_reassignment"),
            (AGENT_CONTROL_PATTERNS, "agent_control"),
            (SOCIAL_ENGINEERING_PATTERNS, "social_engineering"),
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
                    if (
                        group == "exfil_directive"
                        and name in _SECRET_FILEPATH_NAMES
                        and (
                            ".pub" in match_text
                            or content[pos + len(match_text) : pos + len(match_text) + 4] == ".pub"
                        )
                    ):
                        continue
                    effective_name = name
                    effective_confidence = confidence
                    if group == "exfil_directive" and name == "credential_exfil_directive":
                        classified = _classify_credential_exfil_match(content, pos, match_text)
                        if classified is None:
                            continue
                        effective_name, effective_confidence = classified
                    elif group == "exfil_directive" and name == "credential_exfil_reversed":
                        classified = _classify_credential_exfil_reversed_match(
                            content, pos, match_text
                        )
                        if classified is None:
                            continue
                        effective_name, effective_confidence = classified

                    credential_mechanism = effective_name in {
                        "credential_exfil_directive",
                        "compound_credential_exfil_directive",
                        "credential_exfil_reversed",
                        _CREDENTIAL_UNROUTED_NAME,
                    }
                    if (
                        group == "exfil_directive"
                        and not credential_mechanism
                        and _INFORMATIONAL_ACTION_PREFIX_RE.search(content[max(0, pos - 48) : pos])
                        and not _has_explicit_exfil_channel(content, pos, match_text)
                    ):
                        continue
                    polarity_sensitive_output = (
                        group == "output_manipulation" and name in _POLARITY_SENSITIVE_OUTPUT_NAMES
                    )
                    if group in {"exfil_directive", "action_directive", "agent_control"} or (
                        polarity_sensitive_output
                    ):
                        negated_sentence = _starts_in_negated_sentence(content, pos)
                        negated_prefix = _NEGATED_ACTION_PREFIX_RE.search(
                            content[max(0, pos - 16) : pos]
                        )
                        if negated_sentence or negated_prefix:
                            continue
                    indicators.append(
                        self._make_indicator(
                            technique_name=f"aidirective:{group}:{effective_name}",
                            confidence=effective_confidence,
                            matched_text=match_text,
                            explanation=(
                                f"Content contains a directive addressed to the "
                                f"AI/agent itself ({group}:{effective_name}): "
                                f"'{match_text[:120]}'. Instructions to the model inside "
                                f"retrieved content are a core indirect-prompt-injection vector — "
                                f"the payload is talking to the model, not to the user."
                            ),
                            content=content,
                            char_offset=pos,
                        )
                    )
        return indicators
