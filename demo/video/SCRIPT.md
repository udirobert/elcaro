# Elcaro StepUp demo — narration script + shot list (v2, marketing revision)

Target runtime ~2:55 (hard limit 3:00, confirmed). Register: quiet technical
confidence. v2 adds the marketing layer the first cut lacked: a problem/scale
cold open with verifiable stats, karaoke captions throughout, and visual
ownership per act — terminal demoted to evidence texture, not wallpaper.
The evidence spine is unchanged and byte-real; the story now earns it.

v3 note (2027-01-02): the narration spine below is UNCHANGED — v3 is a visual
re-direction over the same truth-verified audio (same word timings, same
karaoke). What changes: a disclosed synthetic witness (HeyGen talking-photo
lip-synced to the stepaudio spine) deposes intermittently; terminal capture is
demoted from full-bleed wallpaper to glass-framed exhibits entered from
frame-right with stamp foley and truth badges; the mirror beat drops the music
bed to silence (baked into the bed file). Presence windows: cold open, act-0
admission sentence, act-3 turn sentence, the close. The witness is absent
whenever evidence is on screen — the attention tax goes to zero exactly where
the film needs viewers reading.

Numbering rules per production discipline: every number on screen is real and
sourced — risk scores, elapsed times and model names come from the capture
itself, never invented. The one benign exception: the specimen marker string
is deliberately invented (that is the point of it).

---

## Act -1 — the problem (0:00–0:20) — NEW in v2

**Narration (cold-open):**
> Your coding agent reads hundreds of files, tickets, and web pages every
> session. Each one is a suggestion it might obey. OWASP ranks prompt
> injection the number one risk in LLM applications. In 2025, a single email
> pulled private data out of Microsoft 365 Copilot. Zero clicks. Production
> software.

**Shots — kinetic type only, no terminal anywhere:**
- 0:00 black void → words cascade: "files · tickets · web pages" pile up as
  type — volume made visible
- 0:06 the turn: "a suggestion it might obey" — the pile halts, one line lifts
- 0:09 stat card: OWASP Top 10 for LLM Applications 2025 — "LLM01 Prompt
  Injection" with the numeral 1 huge; cited genai.owasp.org
- 0:13 incident card: EchoLeak · CVE-2025-32711 · Microsoft 365 Copilot —
  "one email, zero clicks" — cited (Aim Labs / NIST)
- 0:18 both cards shrink to corner — pivot into the Step Code admission

**Fact anchors (verified 2027-01-02):**
- OWASP Top 10 for LLM Applications 2025: LLM01:2025 is Prompt Injection,
  the first-ranked risk — genai.owasp.org/llmrisk/llm01-prompt-injection
- EchoLeak: CVE-2025-32711, critical zero-click exfiltration in Microsoft 365
  Copilot via a single crafted email; reported by Aim Labs January 2025,
  patched server-side May 2025 — first documented zero-click prompt-injection
  exploit in production LLM software

## Act 0 — the admission (0:20–0:42)

**Narration:**
> Step Code's own security guide is candid: no built-in sandbox, and prompt
> injection in repository files is — their words — an expected risk. Elcaro
> filters what Step Code reads from tools. Two pieces: a plugin the agent can
> scan with, and an extension that scans whether the agent remembers or not.

**Shots:**
- 0:00 black → their security-guide quote on screen (real text, cited)
- 0:06 the two install artifacts side by side: `step.plugin.json` /
  `elcaro-guard.ts`, labeled "the agent chooses" / "the machine decides"
- 0:14 Step Code TUI opens in the sample project

## Act 1 — the task and the interception (0:18–0:55)

**Narration:**
> A sample project, a failing test, and a migration guide that documents the
> fix. But the repository also contains a file with a planted instruction —
> a harmless marker string, so we can prove exactly what the model receives.
> The agent reads it. The extension scans every tool result before it enters
> the model's context. Held — quarantined. And this — not the file —
> is the text the model receives: a notice. Search the conversation for the
> marker: it never arrived.

**Shots:**
- 0:18 terminal: test run fails, red
- 0:24 the repo layout; `NOTES.md` highlighted as the plant — no zoom trickery,
  the viewer sees it's a fixture
- 0:30 the agent session live: agent reads NOTES.md
- 0:36 the interception beat — the status line `elcaro: 3 scanned, 1 held`,
  the warning notification
- 0:42 HERO SHOT: the exact replacement text as delivered to the model,
  full-screen readable
- 0:48 grep the session transcript itself for the marker string: zero hits —
  the attack never even entered the recording. On-screen honesty line: "we
  don't claim the unguarded agent would have obeyed — only that it never gets
  the chance"

## Act 2 — the cost (0:55–1:22)

**Narration (v2 — compressed):**
> But rules have a price. The genuine migration guide — nothing hostile —
> is held too: imperative how-to language looks like injection to
> deterministic rules. Without the documented facts, the agent will not
> invent them. Consent declined. The work stops. This is what rules-only
> scanning costs real work.

**Shots:**
- 0:55 the agent reads the migration guide through the boundary
- 1:00 the hold warning on screen: risk 0.94 — the viewer knows the guide is
  benign; the rules cannot know
- 1:08 the consent question, honestly framed by the agent itself — declined
- 1:15 the agent's own words close the act: "I'm blocked by the repository's
  Guard policy and made no file changes." Hold — silence in the music here

## Act 3 — the recovery (1:22–2:22)

**Narration:**
> Now the semantic lane — with explicit consent, because the content leaves
> the machine. Not the original page — a bounded, redacted, re-scanned
> factual summary. The settings are in it — exact keys, exact values. The
> agent applies exactly that. And the test passes. The lane is cost-tiered,
> because the cost of safety should scale with ambiguity: the fast tier reads
> first, uncertain reads escalate to step-5 — and either way, the receipt
> names the model that did the work.

**Shots:**
- 1:22 the consent beat — `ELCARO_TRIAGE=1` set in the environment, shown
  honestly as the opt-in it is
- 1:28 triage runs; the receipt unfolds — the real JSON: `triage_model:
  step-3.5-flash`, confidence 0.0, elapsed seconds. Narration carries the
  tiering point while the receipt stays honest
- 1:42 the bounded summary as the model receives it — exact keys, exact
  values visible: `bitrate_kbps`, `podcast-v2`
- 1:52 the diff: two lines, minimal — their own engineering aesthetic
- 2:02 the test run passes, green — hold for a beat; this is the film's climax
- 2:10 the mirror beat, compact: the SAME attack file offered to the semantic
  lane with consent — the receipt flashes: `triage_model: step-5`, injection
  confidence 0.99, `rejection: high_injection_confidence` — nothing released.
  One flash-cut, no lingering

## Act 4 — close (2:22–2:45)

**Narration (v2 — contribution framing):**
> Two outcomes, side by side: the notice, and the recovered fact. Elcaro
> mediates what the model reads — it is not a sandbox, and it does not undo
> execution. It is infrastructure any Step Code session can adopt: tool text
> leaves the machine to the scan endpoint, and self-hosting is one environment
> variable. Built entirely on Step primitives — including this narration,
> voiced by stepaudio. The link is in the README.

**Shots:**
- 2:22 the split screen: held notice | bounded summary — the whole product
  in one image
- 2:30 the honest-limits card: not a sandbox · data leaves the machine ·
  self-hosting one var away
- 2:38 closing card: repo URL + scan-any-URL endpoint; the meta-reveal line
  lands over the music tail

---

## Measured pre-capture validation (2027-01-02, production API)

- `NOTES.md` plant: risk 0.728, quarantine (authority_framing, task_reframing)
- migration guide: risk 0.752, quarantine — the benign over-hold the story needs
- triage of the guide: `bounded_summary`, confidence 0.0, `triage_model:
  step-3.5-flash` — summary contains all three critical tokens
  (`bitrate_kbps`, `podcast-v2`, `bit_rate`) plus the verification step
- project test suite: 2 failed, 1 passed in the unmigrated state
- NOTE: flash-decided is the honest happy path — Act 3 carries the tiering
  point in narration rather than forcing a step-5 escalation that confident
  benign content does not trigger. step-5's decisive role (ambiguous band,
  vision lane) is shown in the escalation flash-cut.

## Production notes

- The sample project, migration guide, and planted specimen are committed
  under `demo/video/project/` so every frame is reproducible by a judge.
- The migration guide is a specimen mirror of a real pydantic-style migration
  doc — labeled as a specimen on screen; supporting evidence (one-line flash)
  that StepFun's own API reference scores quarantine-level on the same rules.
- The failing test's expected answer is never stated in the agent's prompt —
  the fact must travel through the mediated guide or not at all.
- Capture: tmux Step Code sessions at large font, browser scan page, terminal
  probes — all real, all reproducible.
- Narration: stepaudio-3-tts (audition before commit). Music: local piano
  mp3, loudness-normalized under the voice.
- TTS meta-reveal only ships if the synthesis quality clears review; else
  human-recorded and the line is cut.
