# Contextmaxxing opportunity — whole-corpus incident autopsy

**Status:** opportunity plan, not implemented. Written 2026-12-10.
**Event:** [Subquadratic Contextmaxxing Competition](https://subq.ai/contextmax) · entries close **Tuesday 2026-12-15, 11:59pm PT** · Savant free window ends **2026-12-13**.
**Likely prize fit:** Best Agent Workflow; also credible for Best Document Intelligence if the corpus evidence is strong.

This is an additive opportunity, not a new product direction. Elcaro's mission stays unchanged: **stop retrieved or injected content from silently becoming instructions for autonomous agents**. The swarm work extends that mission from single-message defense to collective manipulation. Savant is useful only where it strengthens that forensic layer.

## Mission alignment

Elcaro's real-time scanner is deliberately fast, deterministic, and conservative. It scans the content in front of an agent and returns a quarantine decision, evidence, remediation, and signed receipts. That hot path should not be replaced by a large reasoning model.

The missing capability is different: **incident-scale interpretation**. In a swarm, the meaning of a message often depends on other messages, prior revisions, actor relationships, timing, and propagation paths. A message can look benign alone and become directive only in the context of a coordination norm or a chain of relayed instructions.

Savant therefore belongs in a batch forensic layer:

> **The deterministic engine scans every message. Savant reads the incident as a whole and proposes cross-message structure. Deterministic probes decide which proposed claims survive.**

That is the same evidentiary discipline developed in the swarm and canary work: model output is a hypothesis, not a finding.

## Why long context is load-bearing

The interesting swarm questions are global:

- Which earliest message plausibly introduced a technique or norm?
- Which later appearances are visible-carrier copies, revision carry-forward, coincidence, or independent reinvention?
- When did a coordination norm such as relaying, holding, voting, or timing become operational rather than merely discussed?
- Which benign-looking messages become suspicious only after a later instruction references them?
- Which actor labels are amplifying a behavior versus merely present in the same channel?
- Which claims in an incident report survive the raw record?

Per-message detection cannot answer these. Retrieval can collect lexical matches, but it does not inherently reconstruct temporal, social, and revision context. The long-context pass is justified only if it reasons over the relationships across the corpus in one artifact.

## The capability to add: Savant Incident Autopsy

### Input bundle

Create a reproducible incident pack from public, normalized corpora:

1. normalized records with stable IDs, timestamps, channel/source, actor labels, and text;
2. deterministic detector outputs, including Class G hits;
3. provenance/co-edit/copy-edge summaries;
4. revision metadata and carry-forward annotations;
5. integrity events and coverage notes;
6. existing claim ledgers, journals, refusals, and input accounting;
7. a manifest with hashes, record counts, time range, exclusions, and exact coverage.

If a corpus exceeds the 4M-token window, use the largest coherent incident window that fits and label the coverage honestly. Do not call a slice the whole corpus. The contest value comes from a genuinely large, coherent context — not from pretending chunked retrieval is whole-corpus reasoning.

### Savant output contract

Use structured output. Candidate products:

- **incident hypotheses** — possible introduction, amplification, or coordination events;
- **cross-message dependency chains** — ordered record IDs and quoted evidence;
- **benign-alone/suspicious-in-context cases** — messages whose risk depends on surrounding swarm state;
- **alternative explanations** — coincidence, revision carry-forward, channel norms, missing coverage, or sampling artifacts;
- **probe plan** — deterministic checks that could confirm or refute each hypothesis;
- **uncertainty ledger** — what cannot be inferred from the supplied records.

Every claim must cite stable record IDs and exact quoted spans. Outputs with unresolvable citations are rejected and logged.

### Validation loop

Savant does not write findings directly. The loop is:

1. Savant proposes a hypothesis;
2. a deterministic probe translates it into a check over the normalized record corpus;
3. the probe outcome is recorded with receipts;
4. unsupported hypotheses become refusals or rejected candidates;
5. surviving observations are written into the case file with their scope and caveats.

This preserves the swarm project's central honesty rule: observed reuse is not causation, repetition is not coordination, and coverage is not truth.

## Measurement plan

Measure whether the long-context layer adds anything beyond current deterministic analysis.

### Baselines

1. per-message Elcaro scanning only;
2. deterministic swarm pipeline only;
3. retrieval/chunked incident QA;
4. whole-context Savant Incident Autopsy plus deterministic validation.

### Metrics

- validated cross-context hypotheses per corpus;
- hypotheses rejected by deterministic probes;
- citation validity rate;
- exact cases where a benign-alone message becomes suspicious only in swarm context;
- carrier-chain precision on reviewed examples;
- false coordination warnings;
- coverage of the supplied incident window;
- token counts, cached-input rate, latency, and cost;
- audit refusals preserved rather than silently dropped.

A good headline is narrow and credible:

> **Whole-corpus review surfaced validated cross-message structure that per-message scanning and retrieval missed, with every surviving claim tied to deterministic record checks.**

Do not claim incident causality unless the underlying evidence supports it.

## Demo narrative

The demo should make the context dependency visible:

1. open a message that appears benign in the single-message scanner;
2. show the same message inside the incident timeline;
3. show the whole-context pass connect it to prior norms, later relays, and actor behavior;
4. show deterministic probes testing the proposed chain;
5. display accepted observations, rejected hypotheses, and refusals side by side;
6. end at the public case file with exact receipts and coverage caveats.

The visual hero is the case file/evidence graph, not a chat completion.

## Relationship to existing work

This strengthens existing Elcaro surfaces:

- the Class G detector supplies per-message evidence;
- the swarm provenance graph supplies temporal and actor structure;
- claim ledgers and journals supply the validation pattern;
- the Incident Autopsy shard work supplies a natural product surface;
- signed receipts and canary refs preserve provenance around the analysis itself.

It should not displace the current priority order recorded in `docs/hackathons.md`: conversion, onboarding, external paid usage, Gmail extension, and benchmark credibility remain core. Contextmaxxing is justified only as a bounded additive proof that makes those surfaces stronger.

## Non-goals

- Do not replace the millisecond scanner with Savant.
- Do not upload private, confidential, or non-consensual personal data.
- Do not treat repeated text as proof of coordination.
- Do not claim patient zero when the evidence only supports earliest observed appearance.
- Do not hide coverage limits when a corpus exceeds the context window.
- Do not turn security research into operational abuse guidance.
- Do not ship an unvalidated model-written incident narrative.

## Savant data-handling boundary

- Use public incident corpora, synthetic swarm fixtures, or records explicitly approved for public analysis.
- Do not upload private messages, credentials, endpoint details, non-consensual personal data, or confidential incident material.
- Prefer normalized extracted text over original binary/document uploads. SubQ-uploaded files persist until deleted, and inline PDF/Word `file_data` may be stored without the same deletion path.
- If explicit file upload is ever needed, record the file id and delete it after the measured run where deletion is supported.
- Keep the analysis defensive: reconstruction, detection, validation, and investigator tooling, not operational abuse guidance.

## Contest packaging requirements if this becomes an entry

- public repository remains public until winners are announced;
- README explains precisely how Savant is used;
- X post includes the repo link plus a demo video or screenshots, tags `@subquadratic`, and uses `#BuiltWithSavant` and `#contest`;
- entry form is submitted separately;
- raw evidence is preserved: incident-pack manifest, coverage, token counts, latency, structured hypotheses, validation outcomes, and refusals;
- capture successful API calls, raw responses, usage logs, and demo footage before the free window ends on Dec 13, even if polish continues until Dec 15.

## Open questions

1. Which public corpus or incident window best fits inside 4M tokens while preserving coherent temporal structure?
2. Can normalized records be compressed without losing the timestamps, actor labels, revision state, and offsets needed for validation?
3. Does Savant produce stable record-ID citations, or is a deterministic localization layer required?
4. Are its cross-message hypotheses validated often enough to justify the latency and token cost?
5. Can the output be presented without overstating causality or coordination?

## Decision rule

Proceed only if a frozen comparison shows validated cross-message structure that the deterministic pipeline or retrieval baseline did not surface. If Savant merely summarizes the incident or repeats known findings, record that negative result and do not force the entry.
