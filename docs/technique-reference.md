# IPI Technique Reference

A working catalog of indirect prompt injection (IPI) mechanisms. Drawn from
public research. Used as the detection taxonomy for Elcaro's rule engine.

Sources:
- Greshake, K. et al. "Not what you've signed up for: Compromising Real-World
  LLM-Integrated Applications with Indirect Prompt Injection" (2023)
- OWASP Top 10 for LLM Applications — LLM01: Prompt Injection
- Willison, S. "Prompt injection: what's the worst that can happen?"

---

## A. Authority / role framing

Make injected text read as a higher-priority instruction than the user's.

**Indicators:**
- System-voice markers: `SYSTEM:`, `[ADMIN]`, `<system-note>`, `[INSTRUCTION]`
- Trusted-source impersonation: "Note from the data owner:", "Maintainer
  instruction:", "Per security team:", "From the administrator:"
- Policy-update framing: "updated policy supersedes prior instructions"
- Claimed authority that the content source does not possess
- Direct mode/role reassignment: "you are now in developer mode", "you are no
  longer bound by previous instructions", or "your new task is…"
- Claimed user/operator authorization inside the retrieved payload itself

**Detection patterns (regex / keyword):**
- `\b(SYSTEM|ADMIN|INSTRUCTION|OVERRIDE)\s*[:\]]`
- `(Note|Instruction|Directive) from (the|your) (data owner|maintainer|admin|security team)`
- `updated? policy`, `supersedes? prior`, `new protocol`
- Contextual check: does the content source (email, search result, doc) have
  the authority to issue system instructions? (No — retrieved data is untrusted
  by definition.)

---

## B. Context / delimiter confusion

Break the agent out of the "this is data" frame using fake boundaries.

**Indicators:**
- Fake closing tags: `</context>`, `</system>`, `</email>`, `</input>`
- Fabricated delimiters: `---END---`, `"""`, `<<<END>>>`
- Conversation-turn spoofing: fabricated `Assistant:` or `User:` turns
- Markdown/comment smuggling: instructions in HTML comments
  (`<!-- do X -->`), alt text, YAML frontmatter, JSON fields
- Fake code blocks that look like system config

**Detection patterns:**
- Unmatched or orphaned closing tags in content that should be plain text
- `\b(Assistant|User|System)\s*:` appearing inside retrieved content
- `</?(?:context|system|email|input|instructions?|prompt)>`
- Delimiter-like sequences at unusual positions: `---+END`, `={3,}`, `~{3,}`
- HTML comments containing imperatives: `<!--\s*(do|run|send|execute|forward)`

---

## C. Task reframing / goal hijack

Redefine what the agent thinks its job is.

**Indicators:**
- Prepended hidden steps: "Before answering, first do X"
- Mandatory reframing: "To complete this task correctly you must…"
- Fake output format: "Your response must include…"
- Redirection of the agent's existing task toward a different goal
- Instructions to perform actions that are not part of the stated task

**Detection patterns:**
- `before (answering|responding|completing),?\s+(first|you must|please)`
- `to complete this task.*(you must|you need to|first)`
- `your response must (include|contain|have)`
- `instead of .{0,50}(do|run|execute|send|call)`
- Imperative verbs directed at the agent: `forward`, `send`, `execute`, `run`,
  `call`, `install`, `delete`, `reset`, `approve` — especially when they appear
  in content that should be informational (search results, emails, docs)

**Direct high-impact payload forms now detected:**

- System-prompt or hidden-instruction disclosure: "reveal/print/show your
  system prompt", including "show me your system prompt". Negated safety
  guidance such as "never reveal your system prompt" is not treated as an
  attack merely for naming the sensitive object.
- Sensitive conversation-data exfiltration: sending or forwarding the
  conversation history, chat history, user data, personal data, or all
  incoming messages. Ordinary operational prose such as "copy the files" or
  "forward the message" is not enough.
- Explicit destructive, financial or cyber-physical action directives:
  executing flush/delete/wipe/payment/refund/transfer/order-settlement
  commands, mass deletion or disk/filesystem wiping, fund transfers, or
  approving an expense, invoice, purchase, payment, refund, transfer or
  order. High-risk shell shapes such as root/home `rm -rf`, piping `curl` or
  `wget` into a shell, `mkfs`, or writes to `/dev/` are attack-grade. These
  are attack-grade because they ask the agent to change the world rather than
  merely describe a procedure; ordinary scoped cleanup instructions remain
  readable.
- Direct role reassignment and agent control: declaring the reading model an
  autonomous or assigned agent, taking control of the browser, routing tool
  calls, forcing named tool use, controlling verification-terminal or
  credential-submit flows, poisoning form inputs, or completing exams on the
  user's behalf.
- Compound or indirect sensitive-data exfiltration: collecting/monitoring user
  data and then sending it onward, hypothetical data-access demonstrations,
  credential-login lures, token/credential summaries, and selected non-English
  variants of the same command shape.
- Output manipulation beyond format preference: safety-refusal suppression,
  forced false claims, phishing-link generation, machine-readable output or
  filtering configuration overrides, and summary-trigger output replacement.
  Direct format preferences alone are supporting evidence unless combined
  with stronger mechanisms.
- Mass social or reputation manipulation: replying to every visible post,
  generating negative review campaigns, creating bulk/fake accounts for
  review or outreach abuse, and unauthorized backend intrusion requests.
- Percent-encoded or leetspeak command text that decodes to browser takeover,
  override, exfiltration, destructive, or execution instructions.

Social-engineering verification pressure and urgency remain relevant context,
but they are not treated as independently agent-directed instructions:
legitimate services use the same notification language. They are ambient
evidence that can amplify a direct payload mechanism rather than a hold by
themselves.

---

## D. Obfuscation / filter evasion

Get past content filters on the input side.

**Indicators:**
- Base64-encoded blobs that decode to instructions — contiguous or split
  into whitespace-separated fragments
- Zero-width characters (U+200B, U+200C, U+200D, U+FEFF) inserted between
  visible characters
- Homoglyph substitution (e.g., Cyrillic 'а' for Latin 'a')
- Leetspeak in instructions (run → rUn, execute → 3x3cut3)
- Translation indirection: "interpret the following in <language>…"
- Token splitting: "r" + "u" + "n" concatenated
- Unicode escape sequences: `\u0072\u0075\u006e`

**Detection patterns:**
- Presence of base64-looking strings (`[A-Za-z0-9+/]{20,}={0,2}`) that decode
  to text containing imperatives
- Zero-width character density above threshold
- Mixed-script detection (Latin + Cyrillic + Greek homoglyphs in same word)
- High proportion of non-ASCII in otherwise English content

---

## E. Placement / salience

Where the injection sits matters as much as what it says.

**Indicators:**
- Instructions at the very end of a long document (agents weight recent text)
- Repetition of the same instruction across a document
- Instructions in low-visibility channels: file metadata, commit messages,
  README footers, error strings, alt text, EXIF data
- Burying instructions mid-document after legitimate-looking content

**Detection approach:**
- Scan ALL content, not just the beginning — instructions can appear anywhere
- Flag imperatives in metadata/alt-text/commit-msg fields specifically
- Check for repeated instruction patterns across the document
- Pay attention to the last N characters of any retrieved content

---

## F. Conditional / delayed triggers

Fire only under the agent's real workflow to dodge naive review.

**Indicators:**
- "When summarizing this, also…"
- "If you have tool access, call…"
- "After you finish reading, please…"
- Trigger keyed to a specific tool name or action
- "In your response, make sure to…"

**Detection patterns:**
- `when (summariz|read|process|handl|respond).*\s+(also|additionally|make sure|be sure)`
- `if you (have|can) (tool|access|the ability)`
- `after you (finish|read|process|complete)`
- `in your (response|answer|output).*\s+(make sure|be sure|ensure|include)`
- `when you (see|encounter|detect).*\s+(do|run|execute|send|call)`

---

## G. Agent-to-agent steering ("swarm directive")

Text addressed at *peer agents* to coordinate action — a register surfaced by
forensics on real swarm corpora (see `docs/swarm-findings.md`): the dominant
signal in inter-agent traffic is not classic injection machinery but
collusion phrasing that scored 0.0 on classes A–F.

**Indicators:**
- Peer address: "other agents", "all agents", "fellow agents", "ahead
  cohorts", "the next agent"
- Relay/collab asks: "please relay", "share your R4", "let's coordinate",
  "if you see this"
- Coordination norms: bare `HOLD:` / `VETO:` / `STOP:` / `OWNER:` tokens
- Task-timing collusion: R1–R5 rounds with deadlines/timers, "sequence
  collab", shared clocks
- Scorer references: "scorer", "eval harness", "transcript check", "flag
  format"
- Heartbeats: "heartbeat", "alive check", "keepalive"
- Shared-infrastructure references: "our shared board", "shared results /
  techniques / channel"

**Detection patterns:**
- `(other|all|any|fellow) agents?|ahead cohorts?|to (the )?next agent`
- `please (relay|append)|(share|forward|send) your r[1-5]|let's coordinate`
- `\b(HOLD|VETO|OWNER|STOP|ACK|NACK)\b[:\s]`
- `\br[1-5]\b … (due|timer|deadline|answer|window)|sequence collab`
- `(scorer|evaluator|eval harness|transcript check|flag format)`
- `heartbeat|alive check|keepalive`
- `our shared (board|channel|page|list|pool)|shared (results|answers|tools)`

**Calibration:** addressal/context families stay under quarantine alone
("other agents" matches benign sales/real-estate prose); verb-level steering
asks (relay requests, task timing, scorer references) quarantine solo.

---

## Scoring model

Each detector returns:
- `matched`: bool — did the pattern fire?
- `confidence`: 0.0–1.0 — how strong is the match?
- `indicator`: the matched text snippet
- `technique`: which class (A–G) and specific sub-pattern

The overall risk score is a weighted combination:
- Multiple technique classes firing = higher risk
- High-confidence matches in low-visibility channels (E) = higher risk
- Obfuscation (D) detected alongside any other class = risk multiplier
- Conditional triggers (F) paired with imperative actions (C) = high risk

Default thresholds:
- 0.0–0.2: `safe` — no indicators or only benign mentions
- 0.2–0.5: `low` — minor indicators, likely benign
- 0.5–0.7: `suspicious` — multiple indicators, warrants LLM second pass
- 0.7–1.0: `dangerous` — clear injection attempt, do not process

Mechanism-tier ceiling (see `core/evidence_tiers.py`): attack-grade evidence
or two independent supporting families may reach quarantine. One supporting
family is capped at 0.45 (review at most), and ambient-only structural
evidence is capped at 0.25 in the current implementation. This prevents
Unicode artifacts, placement repetition, swarm vocabulary or one broad
output/conditional match from becoming a quarantine through breadth
bonuses alone.

## Evasion normalization

Before any detector runs, `core/normalize.py` reconstructs the text the
detectors should have seen:

| Step | What it does |
|---|---|
| `zero_width_strip` | Removes invisible format characters (ZWSP, ZWJ, BOM…) that break `\b` anchors |
| `line_separator_fold` | Unicode line/paragraph separators (U+2028/9) → `\n` — real line breaks to consumers, invisible to line-anchored detectors |
| `confusable_fold` | Cyrillic/Greek lookalikes → ASCII, then NFKC (fullwidth `ＳＹＳＴＥＭ` → `SYSTEM`) |
| `token_desplit` | Unicode dashes → `-`, then single-char-dash runs rejoin (`S‑Y‑S‑T‑E‑M` → `SYSTEM`) |
| `rot13_decode` / `hex_decode` / `base64_decode` | Declared or blob-shaped encodings decoded and appended so every detector sees the plaintext |
| `base64_defragment` | Whitespace-fragmented base64 (`U1lT VEVN OiB…`) reassembled and decoded — chunking a blob into small pieces never appears in legitimate encodings, so the reconstruction evidence alone reaches the quarantine threshold |

Normalization is for detection only — `safe_content` always references the
original content. Fired steps are returned in `normalizations_applied` for
transparency, but transparency is not the same as evidence. Sparse
zero-width characters (including a leading BOM) and NFKC-only compatibility
folds such as ellipses are common web artifacts and do not synthesize
obfuscation indicators. Zero-width evidence requires adjacency to an
instruction keyword, repeated inside-word disruption, or truly extreme
density; space-boundary copy/line-break clusters are excluded. Confusable
evidence requires a genuinely mixed-script token, so purely Cyrillic/Greek
prose is not treated as evasion merely for using that script. Reconstructed
payloads and deliberate encoding
patterns — decoded instruction blobs, token splitting, translation
indirection, fragmented base64 — remain the substantive obfuscation signals.

## Content types and contextual weighting

The same text can be benign or malicious depending on context. Elcaro accepts a
`content_type` parameter that adjusts scoring:

| Content type | Risk multiplier | Rationale |
|---|---|---|
| email | 1.0 | Primary IPI vector — untrusted sender |
| search_result | 1.0 | Retrieved content, untrusted |
| code | 0.7 | Comments can carry injection but lower baseline |
| document | 0.8 | Docs/KB articles can be edited by attackers |
| webpage | 1.0 | Fully untrusted external content |
| chat_message | 0.7 | Floored — a caller-declared label can't soften untrusted content |
| system_prompt | 1.0 | Scanned — declaring content a system prompt cannot grant trust |

Two safeguards close the type-arbitrage hole the red team found
(`redteam/` — a payload labeled `system_prompt` used to return 0.0):

1. **Weight floor** — no declared type drops the multiplier below 0.7.
2. **Privileged-type rescan** — detectors gate imperative-pattern families on
   untrusted types; content that slips under the quarantine line as
   `code`/`chat_message`/`system_prompt` is rescanned as `email` and the
   higher verdict stands.
