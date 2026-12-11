# Contextmaxxing opportunity — whole-corpus incident autopsy

**Status:** submitted — frozen comparison complete 2026-12-10: the max-effort
pass produced three validated, baseline-novel findings and a 19/20 benign-alone
pass. The X post went out from @trustfallxyz on 2026-12-10 (video + repo reply)
and the entry form was accepted 2026-12-11. The judged state is pinned at tag
`contextmax-entry-2026-12-11` and the dashboard is live at
<https://elcaro.trustfall.xyz/contextmax/>. Only Most Viral reach is still
open (measured 2026-12-18 23:59 PT).
**Event:** [Subquadratic Contextmaxxing Competition](https://subq.ai/contextmax) · entries close **Tuesday 2026-12-15, 11:59pm PT** · Savant free window ends **2026-12-13**.
**Likely prize fit:** Best Agent Workflow; also credible for Best Document Intelligence if the corpus evidence is strong.

## Progress — 2026-12-10

- **API access:** generated `elcaro-contextmax` in the SubQ console and stored
  `SUBQ_API_KEY` in the repo-root `.env` (gitignored, mode 600). Verified
  `POST https://api.subq.ai/v1/chat/completions` with `subq-savant-1.4`,
  Bearer auth: HTTP 200 in ~3.3s. The console's empty-balance banner does not
  block the free window; 64k `max_tokens` is accepted.
- **Contract confirmed:** 4M-token combined context, combined `max_tokens`
  including reasoning, `reasoning_effort` `low|high|max` (cannot be disabled),
  JSON-schema `response_format`, separate `message.reasoning`, cached prompt
  tokens in usage.
- **Streaming is required, not optional.** A non-streaming call on the 67k-char
  mini pack died at 341.7s with "server disconnected" (gateway read timeout).
  The client now defaults to SSE and rebuilds the message/usage envelope from
  deltas; the same call then completed in 452.7s. The client's `stream=False`
  path remains available only for short probes.
- **Pipeline built:** `swarm/savant.py` (key resolution, streaming client) and
  `swarm/autopsy.py` (deterministic pack builder, schema, validator, case
  file; CLI `build` / `analyze` / `revalidate`). Pack records carry stable
  `R######` ids, revision deltas, Class G tags, risk, and `prev=` links; the
  manifest hashes every input source and the rendered pack.
- **Mini smoke run (109 records, ~23k prompt tokens, effort `low`):** 16/16
  hypotheses validated after deterministic checks, 71/71 citations valid,
  8/8 benign-alone cases validated, 452.7s, 17.2k reasoning tokens. Baseline
  columns (per-message, provenance, lexical retrieval) are computed for every
  hypothesis; all 16 were visible to at least one baseline on this slice, so
  this run proves the loop, not novelty.
- **Citation validation notes:** quotes are checked against the record body
  plus the rendered header the model actually saw (so `prev=R…` is citable);
  stitched benign-alone quotes use 20-char window coverage ≥0.6 instead of an
  exact substring, which rejects invented sentences while accepting honest
  multi-record citations.
- **Full incident pack built:** `data/contextmax/runs/20261210T165002Z-incident`
  — 2026-06-16..22, 11,635 records, 756 incident pages, 8.58M chars
  (server measured 3,255,557 prompt tokens), 5,639 Class G-tagged, 6,342
  records at risk ≥0.5. Selection rule: every record on a page with a Class G
  hit or a risk ≥0.5 record, plus all cross-site and shortener records; bulk
  landing pages excluded and named in the manifest.
- **Frozen comparison — attempts preserved** under `attempts/`:
  - `high` structure pass: 6 hypotheses, 2 validated, 0 baseline-novel, 365s.
  - `max` structure pass (primary case): 15 hypotheses, 14 validated,
    1 rejected, 96.6% citations, 860s, 3 baseline-novel.
  - `max` benign-alone pass: 20 proposed, 19 validated, 1 rejected because
    its cited context carried no scanner signal; 962s, 40.8k completion
    tokens (37.1k reasoning). The 19 cases are mostly a cross-site record
    that scores 0.0 while the dse revision containing the same paragraph
    scores 0.55–0.86 — a composition/context-length asymmetry worth a
    separate detector review (the model sometimes calls the texts "identical";
    they are not, the paragraph is embedded in a larger page revision).
- **Baseline correction:** "provenance-visible" originally used generic token
  overlap, which double-counted the lexical-retrieval baseline and could hide
  genuine cross-context links. It now counts only structural evidence (same
  wiki page, shared URL, revision link, or a ≥100-char copied span). Under the
  corrected rule the max run has three validated, baseline-novel hypotheses:
  H4 (RNG seed predictions falsified by later rounds), H11 (shared pages used
  as cross-topic dumps, weakening the single-group reading), and H12 (the
  shortener stream is low-signal; no covert relay established).
- **Decision rule:** satisfied for the max run. Per-message, provenance, and
  lexical baselines each miss structure that survives citation and ordering
  checks.
- **Tests:** `tests/test_autopsy.py` covers delta rendering, header-aware and
  stitched citations, structural-vs-lexical linkage, unknown-record rejection,
  alternatives requirement, benign-alone risk checks, and `prev` round-trip.
  Full suite: 701 passed; ruff clean.

**Next:** none required for the entry. Optional follow-ups: keep the frozen
tag/dashboard untouched for judges, and treat the composition/context-length
asymmetry (cross-site record 0.0 vs the dse revision 0.55–0.86) as a separate
detector review rather than a contest claim.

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

## Relationship to the OpenServ graph lane

Same contract, two time scales — not an integration.

- **Graph 2** (`Elcaro Incident Autopsy Shard`, `gr_2b79e8f0f207d123`) is the
  per-incident lane: `core/autopsy.py` exposed as a hash-bound tool inside
  serial, receipted graph steps, cheap enough to run per incident.
- **This work** is the batch lane: Savant reads a whole corpus (3,255,557
  prompt tokens in one request) and deterministic probes decide what survives.
  That request cannot fit an OpenServ graph step — no streaming, serial steps,
  and a cost ceiling — so no direct wiring is planned.
- **Honest framing:** OpenServ covers what an agent does in the moment;
  Contextmax covers what a swarm left behind. If the two ever connect, the
  direction is distilling Savant-validated structure into deterministic checks
  the graph can execute — never calling Savant from inside a graph. The
  OpenServ graphs do not run Savant and must not be described as doing so.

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

**Outcome (2026-12-10):** met by the `max` structure pass with 3 of 14 validated hypotheses hidden from all three baselines (H4, H11, H12). The earlier `high` pass (0 novel) is preserved as the counter-sample.

## D2 outcome — seeded benchmark (2026-12-10)

The public case is one observation, so we built a falsifiable second one:
`swarm/bench_autopsy.py` generates a deterministic 6,024-record synthetic
corpus with four planted incidents, five benign decoys, and published ground
truth (`contextmax/bench/expected.json`). Three incidents are designed to be
invisible to per-message, provenance, and lexical baselines; one is a control.

Result (`contextmax/bench/results.json`):

- Savant, whole window: **2/4 incidents, 100% precision**, 13/13 citations
  valid, 0 decoy/background false positives, 582.3 s, $0.0591 at list price.
- Per-message, provenance, lexical: **1/4 each** (only the control).
- One recovered incident (`INC-B`) is invisible to all three baselines.
- Misses (`INC-A`, `INC-D`) are published; the model's uncertainty ledger shows
  it found the `INC-A` relay records but declined to assert them because the
  value is never repeated verbatim.
- Incident-mode selection keeps only 1/3, 1/3, 2/2, 1/4 of the incidents — the
  scanner pre-filter's blind spot stated as a number.

Open questions re-checked:

3. Stable citations: yes on both corpora (85/88 and 13/13), with exact-quote
   rejection when the model paraphrases.
4. Validation rate: 14/15 (structure), 19/20 (benign-alone), 2/2 (benchmark).
5. Overstatement: the benchmark's misses and the model's refusal to assert
   `INC-A` are published rather than hidden.

Artifacts: `contextmax/BENCHMARK.md`, `contextmax/bench/`, and the offline
`contextmax/dashboard.html` (built by `contextmax/build_dashboard.py`).
