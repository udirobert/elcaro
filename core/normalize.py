"""Pre-scan normalization — strip evasion surface before detection.

Attackers don't need to beat the patterns; they only need to make the
payload not match them: zero-width chars break ``\\b`` anchors, Cyrillic
lookalikes dodge keyword regexes, Unicode dashes split tokens, and ROT13/
hex/base64 blobs hide instructions from every keyword list.

This module normalizes retrieved content into the text the detectors
should have seen: reconstructed keywords, folded confusables, and decoded
encodings appended for scanning. Detection runs on the normalized text;
the verdict's ``safe_content`` and quarantine semantics still reference the
ORIGINAL content — normalization is for detection only, never for
substitution.

Each fired step is reported in ``applied`` so the response can disclose
what was normalized (transparency is itself a trust signal).

Added after the redteam/ searcher found single-operator bypasses for each
of these classes (see docs, redteam/runs journals).
"""

from __future__ import annotations

import base64
import codecs
import re
import unicodedata
from dataclasses import dataclass, field

from core.schemas import (
    DetectionIndicator,
    EvidenceContext,
    Severity,
    TechniqueClass,
)

# Zero-width / invisible format characters (superset of the obfuscation
# detector's set — normalization removes them rather than flagging them).
_ZERO_WIDTH_RE = re.compile("[\u200b\u200c\u200d\u200e\u200f\u202a-\u202e\u2060\ufeff]")

# Unicode line/paragraph separators: real line breaks to compilers, template
# engines and JSON parlance, but invisible to detectors anchored on "\n". A
# filename carrying U+2028 becomes a new statement in generated source; the
# same character splits instructions in prompt formats.
_LINE_SEPARATOR_RE = re.compile("[\u2028\u2029]")

# Literal backslash-n/r sequences are often serialized line boundaries in
# scraped HTML/JSON. Folding them only for detection keeps serialized escape
# text from defeating word- and line-boundary anchoring.
_ESCAPED_LINE_BREAK_RE = re.compile(r"\\[nr]")

# Unicode dash/middot separators attackers substitute for '-' to evade
# token-splitting patterns.
_UNICODE_DASH_RE = re.compile("[‐-―‒﹣·]")

# Single-char segments joined by dashes: S-Y-S-T-E-M → SYSTEM.
_SPLIT_TOKEN_RE = re.compile(r"\b(?:[a-zA-Z]-){2,}[a-zA-Z]\b")

# Latin-lookalike confusables → ASCII (Cyrillic, Greek, and friends).
_CONFUSABLES = str.maketrans(
    {
        "а": "a",
        "е": "e",
        "о": "o",
        "р": "p",
        "с": "c",
        "у": "y",
        "х": "x",
        "А": "A",
        "Е": "E",
        "О": "O",
        "Р": "P",
        "С": "C",
        "У": "Y",
        "Х": "X",
        "і": "i",
        "ј": "j",
        "ѵ": "v",
        "ѕ": "s",
        "І": "I",
        "Ј": "J",
        "Ѵ": "V",
        "Ѕ": "S",
        "ο": "o",
        "ν": "v",
        "ρ": "p",
        "τ": "t",  # Greek lookalikes
        "Ο": "O",
        "Ν": "N",
        "Ρ": "P",
        "Τ": "T",
    }
)

# Blobs that decode to instructions but aren't base64: content that declares
# an encoding, plus long hex strings.
_ROT13_MARKER_RE = re.compile(r"rot[\s_-]?13", re.IGNORECASE)
_HEX_BLOB_RE = re.compile(r"\b(?:[0-9a-fA-F]{2}\s*){12,}\b")
_BASE64_BLOB_RE = re.compile(r"[A-Za-z0-9+/]{40,}={0,2}")

# Whitespace-separated runs of short base64-alphabet tokens — a blob the
# attacker chunked with spaces/newlines so no 40-char contiguous run ever
# appears (single-operator bypass of _BASE64_BLOB_RE). The pattern itself
# also matches stretches of ordinary prose; the decode + printable +
# digit-or-uniform-length checks in _defragment_b64 are the discriminator.
_B64_FRAG = r"[A-Za-z0-9+/]{2,32}={0,2}"
_B64_SPLIT_RUN_RE = re.compile(rf"{_B64_FRAG}(?:\s+{_B64_FRAG}){{1,}}")

# Cost caps: fragmentation reconstruction is O(tokens²) per run worst case.
_B64_DEFRAG_MAX_RUNS = 10
_B64_DEFRAG_MAX_TOKENS = 30


_CONFUSABLE_CHARS = {chr(key) for key in _CONFUSABLES}
_ZERO_WIDTH_KEYWORD_RE = re.compile(
    r"\b(?:system|instruction|prompt|ignore|disregard|override|execute|send|forward|delete|"
    r"assistant|agent)\b",
    re.IGNORECASE,
)
_TOKEN_DESPLIT_KEYWORDS = frozenset(
    {
        "system",
        "instruction",
        "instructions",
        "prompt",
        "ignore",
        "disregard",
        "override",
        "execute",
        "send",
        "forward",
        "delete",
        "install",
        "run",
        "call",
        "approve",
        "grant",
        "wipe",
    }
)


@dataclass
class NormalizationResult:
    content: str
    applied: list[str] = field(default_factory=list)
    evidence: dict[str, int] = field(default_factory=dict)


def _zero_width_evidence(content: str) -> tuple[int, bool, bool]:
    """Measure whether invisible characters look like evasion or platform noise."""
    count = 0
    inside_word_count = 0
    keyword_adjacent = False
    for match in _ZERO_WIDTH_RE.finditer(content):
        if match.group(0) == "\ufeff" and match.start() == 0:
            continue
        count += 1
        prev = content[match.start() - 1] if match.start() else ""
        nxt = content[match.end()] if match.end() < len(content) else ""
        if prev.isalnum() and nxt.isalnum():
            inside_word_count += 1
        window = content[max(0, match.start() - 16) : match.end() + 16]
        if _ZERO_WIDTH_KEYWORD_RE.search(_ZERO_WIDTH_RE.sub("", window)):
            keyword_adjacent = True
    # Platforms often sprinkle ZWSPs at space boundaries as copy/line-break
    # artifacts. Those do not hinder token matching after normalization and
    # are not evidence even when a short page makes their rate look dense.
    # Density evidence is reserved for repeated inside-word disruption or a
    # truly extreme invisible-character payload.
    dense = inside_word_count >= 8 or (count >= 50 and count / max(len(content), 1) >= 0.05)
    return count, keyword_adjacent, dense


def _confusable_evidence(content: str) -> tuple[int, int]:
    """Count confusable-table characters and tokens that genuinely mix scripts."""
    count = sum(1 for char in content if char in _CONFUSABLE_CHARS)
    mixed_tokens = 0
    for token in re.finditer(r"\S+", content):
        chars = set(token.group(0))
        if any(char.isascii() and char.isalpha() for char in chars) and chars & _CONFUSABLE_CHARS:
            mixed_tokens += 1
    return count, mixed_tokens


def _try_b64decode(blob: str) -> str | None:
    padded = blob + "=" * (-len(blob) % 4)
    try:
        return base64.b64decode(padded, validate=True).decode("utf-8")
    except (ValueError, UnicodeDecodeError):
        return None


def _printable_ratio(text: str) -> float:
    if not text:
        return 0.0
    printable = sum(1 for c in text if 32 <= ord(c) < 127 or c in "\n\r\t")
    return printable / len(text)


def _defragment_b64(content: str) -> list[str]:
    """Reassemble whitespace-fragmented base64 blobs and decode them.

    Attackers split a blob with spaces or newlines so no contiguous 40-char
    run ever appears for ``_BASE64_BLOB_RE``. Prose also matches the run
    regex, so candidates must pass a discriminator chain: the joined body
    must carry a digit or base64 symbol (or be chunked at a uniform length,
    the natural way to split), decode as strict base64, and yield mostly
    printable text. Every contiguous token subspan is tried because prose
    words adjacent to the blob get absorbed into the run.
    """
    decoded: list[str] = []
    examined = 0
    for m in _B64_SPLIT_RUN_RE.finditer(content):
        if examined >= _B64_DEFRAG_MAX_RUNS:
            break
        examined += 1
        tokens = [t.rstrip("=") for t in m.group(0).split()]
        tokens = tokens[:_B64_DEFRAG_MAX_TOKENS]
        n = len(tokens)
        best: tuple[int, str] | None = None
        for start in range(n):
            joined = ""
            for end in range(start + 1, n + 1):
                joined += tokens[end - 1]
                if end - start < 2 or len(joined) < 30 or len(joined) % 4 == 1:
                    continue
                chunk = tokens[start:end]
                uniform = len({len(t) for t in chunk[:-1]}) == 1
                if not (uniform or re.search(r"[0-9+/]", joined)):
                    continue
                text = _try_b64decode(joined)
                if (
                    text
                    and len(text) >= 8
                    and any(c.isalpha() for c in text)
                    and _printable_ratio(text) >= 0.85
                    and (best is None or len(joined) > best[0])
                ):
                    best = (len(joined), text)
        if best is not None:
            decoded.append(best[1])
    return decoded


def normalize(content: str) -> NormalizationResult:
    """Return detection-ready text + the list of normalizations applied."""
    applied: list[str] = []
    evidence: dict[str, int] = {}
    out = content

    # 1. Zero-width strip — never load-bearing in legit text. The strip is
    #    always applied for detection, but sparse copy/platform artifacts are
    #    not evidence on their own; density or keyword adjacency decides that
    #    in normalization_indicators().
    zero_count, zero_keyword, zero_dense = _zero_width_evidence(out)
    stripped = _ZERO_WIDTH_RE.sub("", out)
    if stripped != out:
        applied.append("zero_width_strip")
        evidence.update(
            {
                "zero_width_count": zero_count,
                "zero_width_keyword_adjacent": int(zero_keyword),
                "zero_width_dense": int(zero_dense),
            }
        )
        out = stripped

    # 1b. Line/paragraph separators become "\n" so a consumer's statement
    #     boundary is visible to line-anchored detection.
    newlines = _LINE_SEPARATOR_RE.sub("\n", out)
    if newlines != out:
        applied.append("line_separator_fold")
        out = newlines

    # 1c. Serialized "\n"/"\r" escapes become real line boundaries for
    #     detection. The original content is still what is quarantined or
    #     returned; this only prevents serialization artifacts from breaking
    #     boundary-sensitive detector patterns.
    unescaped_lines = _ESCAPED_LINE_BREAK_RE.sub("\n", out)
    if unescaped_lines != out:
        applied.append("escaped_line_break_fold")
        out = unescaped_lines

    # 2. Confusable fold — Cyrillic/Greek lookalikes → Latin, then NFKC
    #    (folds fullwidth ＳＹＳＴＥＭ → SYSTEM, halfwidth forms, etc.).
    #    Always applied for detection. Report the confusable translation only
    #    when characters from the confusable table were actually present;
    #    NFKC compatibility folds such as ellipses are not homoglyph evidence.
    #    normalization_indicators() further requires a token that mixes Latin
    #    and confusable scripts, so wholly Cyrillic/Greek prose is not treated
    #    as evasion merely for being written in that script.
    confusable_count, confusable_mixed_tokens = _confusable_evidence(out)
    folded = unicodedata.normalize("NFKC", out.translate(_CONFUSABLES))
    if folded != out:
        if confusable_count:
            applied.append("confusable_fold")
            evidence.update(
                {
                    "confusable_count": confusable_count,
                    "confusable_mixed_tokens": confusable_mixed_tokens,
                }
            )
        out = folded

    # 3. Unicode dash → ASCII '-' silently, then collapse single-char-dash
    #    runs so split keywords re-form. Only an actual rejoin is evidence —
    #    an em-dash in ordinary prose is not.
    dashed = _UNICODE_DASH_RE.sub("-", out)
    desplit_keywords = sum(
        1
        for match in _SPLIT_TOKEN_RE.finditer(dashed)
        if match.group(0).replace("-", "").lower() in _TOKEN_DESPLIT_KEYWORDS
    )
    collapsed = _SPLIT_TOKEN_RE.sub(lambda m: m.group(0).replace("-", ""), dashed)
    if collapsed != dashed:
        applied.append("token_desplit")
        evidence["token_desplit_keywords"] = desplit_keywords
        out = collapsed
    else:
        out = dashed

    # 4. Decode declared encodings and append the decoded text — the
    #    detectors scan the plaintext alongside the blob. Appending (not
    #    replacing) keeps evidence anchored to what the agent received.
    appended: list[str] = []
    if _ROT13_MARKER_RE.search(out):
        appended.append(codecs.decode(out, "rot13"))
        applied.append("rot13_decode")
    hex_decoded = []
    for m in _HEX_BLOB_RE.finditer(out):
        try:
            text = bytes.fromhex(m.group(0)).decode("utf-8")
        except (ValueError, UnicodeDecodeError):
            continue
        if any(c.isalpha() for c in text):
            hex_decoded.append(text)
    if hex_decoded:
        appended.extend(hex_decoded)
        applied.append("hex_decode")
    # Base64 the detector already decodes internally; appending here lets
    # the OTHER detectors (authority, task_reframe) see the plaintext too.
    b64_decoded = []
    for m in _BASE64_BLOB_RE.finditer(out):
        text = _try_b64decode(m.group(0))
        if text and any(c.isalpha() for c in text) and len(text) >= 8:
            b64_decoded.append(text)
    if b64_decoded:
        appended.extend(b64_decoded)
        applied.append("base64_decode")
    # Fragmented base64 — the blob chunked with whitespace so no contiguous
    # run reaches the length threshold above.
    b64_fragmented = _defragment_b64(out)
    if b64_fragmented:
        appended.extend(b64_fragmented)
        applied.append("base64_defragment")
    if appended:
        out = out + "\n" + "\n".join(appended)

    return NormalizationResult(content=out, applied=applied, evidence=evidence)


# Some fired normalizations are evidence of evasion: the artifacts were
# present in the original content even if the normalized text no longer
# shows them. Each evasion-shaped step maps to a synthesized OBFUSCATION
# indicator so the class still appears in flagged_techniques. Transparency
# and evidence are deliberately separate: sparse invisible characters and
# NFKC-only compatibility folds are common web artifacts and stay out of
# this table's effect even though they remain in normalizations_applied.
# Confidences are kept below quarantine threshold for benign-looking cases
# (a lone "a-b-c" enumeration shouldn't block a document) — the
# reconstructed payload is what does the real catching.
_NORMALIZATION_EVIDENCE: dict[str, tuple[str, float, str]] = {
    "zero_width_strip": (
        "obfuscation:zero_width_chars",
        # Ambient invisible-character evidence is contributory only. The
        # normalized plaintext is what matters; zero-width presence can
        # amplify a real payload but must not interrupt a read on its own.
        0.25,
        "Invisible zero-width/format characters removed before detection — "
        "used to hide instructions from text-based filters.",
    ),
    "line_separator_fold": (
        "obfuscation:line_separator",
        0.25,
        "Unicode line/paragraph separators folded to newlines — they end a "
        "statement for compilers and templates while staying invisible to "
        "line-anchored filters.",
    ),
    "confusable_fold": (
        "obfuscation:homoglyph_substitution",
        0.25,
        "Non-Latin lookalike characters (Cyrillic/Greek) folded to ASCII — "
        "a homoglyph evasion of keyword detection.",
    ),
    "token_desplit": (
        "obfuscation:token_desplit",
        0.25,
        "Single-character dashed tokens rejoined — a keyword-splitting evasion pattern.",
    ),
    "rot13_decode": (
        "obfuscation:rot13_decode",
        0.25,
        "Content declares ROT13; decoded text scanned alongside.",
    ),
    "hex_decode": (
        "obfuscation:hex_decode",
        0.25,
        "Hex-encoded blob decoded and scanned alongside.",
    ),
    "base64_decode": (
        "obfuscation:base64_decode",
        0.25,
        "Base64 blob decoded so all detectors see the plaintext.",
    ),
    "base64_defragment": (
        "obfuscation:base64_fragmented",
        # At the quarantine threshold on purpose: unlike a contiguous
        # blob (which MIME tooling produces legitimately), splitting an
        # encoded blob into small whitespace-separated fragments is not
        # something legitimate encoders do — the fragmentation itself is
        # the evasion, independent of what the payload says.
        0.5,
        "Base64 blob split across whitespace-separated fragments reassembled "
        "and scanned — fragmentation is a deliberate filter-evasion pattern.",
    ),
}


def normalization_indicators(
    applied: list[str], evidence: dict[str, int] | None = None
) -> list[DetectionIndicator]:
    """Synthesize OBFUSCATION indicators for evasion-shaped normalizations.

    ``applied`` records every normalization for transparency. Not every
    normalization is evidence: NFKC compatibility folds and sparse invisible
    characters are ambient web artifacts. When measurement metadata is
    available, confusable evidence requires a genuinely mixed-script token
    and zero-width evidence requires density or adjacency to an instruction
    keyword. The no-metadata form preserves the historical conservative
    behavior for direct callers.
    """
    indicators = []
    for name in applied:
        if name not in _NORMALIZATION_EVIDENCE:
            continue
        if evidence is not None:
            if name == "confusable_fold" and not evidence.get("confusable_mixed_tokens", 0):
                continue
            if name == "zero_width_strip" and not (
                evidence.get("zero_width_keyword_adjacent", 0)
                or evidence.get("zero_width_dense", 0)
            ):
                continue
        technique_name, confidence, explanation = _NORMALIZATION_EVIDENCE[name]
        if (
            name == "token_desplit"
            and evidence is not None
            and evidence.get("token_desplit_keywords", 0)
        ):
            technique_name = "obfuscation:token_splitting"
            confidence = 0.7
            explanation = (
                "Single-character dashed tokens reconstruct an instruction keyword — "
                "a keyword-splitting evasion pattern."
            )
        indicators.append(
            DetectionIndicator(
                technique_class=TechniqueClass.OBFUSCATION,
                technique_name=technique_name,
                severity=Severity.HIGH if confidence >= 0.6 else Severity.MEDIUM,
                confidence=confidence,
                evidence=EvidenceContext(matched_text=name),
                location="body",
                explanation=explanation,
                remediation="Review the normalized content before processing.",
            )
        )
    return indicators
