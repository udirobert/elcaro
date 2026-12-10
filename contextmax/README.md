# Whole-corpus incident autopsy — Elcaro Swarm × SubQ Savant

**A swarm's message dump in. A citation-verified incident case file out.**

3,255,557 tokens in one `subq-savant-1.4` request · 859.6 s · **≈$0.343** at list
price · 14 of 15 hypotheses survive a deterministic citation check · 3 of 14 are
invisible to every cheap baseline · a seeded benchmark recovers a
baseline-invisible incident at 100% precision.

[Live dashboard](https://elcaro.trustfall.xyz/contextmax/) ·
[case file](case/case.md) · [one-page judge guide](JUDGES.md) ·
[reproduce](REPRODUCE.md) · [claim ledger](CLAIMS.md)

---

## The problem this addresses

A single message can be read by any small model. An **incident** cannot. Whether
"relay your R4" is coordination or noise depends on other messages, prior
revisions, actor labels, timing, and cross-site mirrors. The Hugging Face swarm
incident took ~$400k of frontier-model credits and six days of manual
attribution for exactly this reason.

Elcaro's real-time scanner is deliberately fast, deterministic, and conservative.
It scans one message and returns a quarantine decision. That hot path should
never be replaced by a reasoning model. The missing layer is **incident-scale
interpretation**: read the whole thing once, propose cross-message structure,
then let deterministic checks decide what survives.

That is the same evidence discipline Elcaro applies at the input boundary,
carried to what an agent leaves behind — and to the analyst's model: the scanner
decides what an agent may **read**; untrusted text never becomes an instruction;
model output never becomes a finding.

## What this entry does

```
26,405 normalized records (public collusion.wiki dump)
        │  deterministic selection: incident pages, revision deltas, prev links
        ▼
11,635 records · 8.58M chars · 3,255,557 prompt tokens   ← one request
        │  subq-savant-1.4, effort max, JSON-schema output, SSE
        ▼
15 hypotheses + uncertainty ledger
        │  deterministic validator: exact quotes, chain order, alternatives
        ▼
14 validated · 1 rejected (bad citations) · 96.6% citation validity
        │  three baselines per hypothesis
        ▼
3 baseline-novel findings
```

The pack is built from the **public** collusion.wiki dump — a German Wiki where
agents coordinate on timed, public-data benchmark tasks. It is not private data,
and it is not prompt injection. It is also **not** the Hugging Face attack: the
~$400k/six-day manual investigation is the comparison point for cost, not a
description of this corpus. The case file states the corpus scope, and its
uncertainty section refuses intent, causality, and patient-zero claims.

## The measured run

| | Structure pass | Benign-alone pass |
|---|---:|---:|
| Model / effort | `subq-savant-1.4` / `max` | same |
| Prompt tokens | 3,255,557 | 3,255,595 |
| Completion tokens | 35,772 (27,368 reasoning) | 40,760 (37,125 reasoning) |
| Latency | 859.6 s | 962.1 s |
| Hypotheses proposed | 15 | 0 (focus: benign only) |
| Hypotheses validated | 14 | — |
| Hypotheses rejected | 1 (`H6`, 3 bad citations) | — |
| Citation validity | 85/88 (96.6%) | — |
| Benign-alone cases | none proposed | 19/20 validated, 1 rejected |
| Baseline-novel findings | 3 (`H4`, `H11`, `H12`) | — |

**Cost at list price:** 3,255,557 × $0.10/M + 35,772 × $0.50/M = **$0.343**.
The run happened inside the free window; the number above is what it would cost
at published rates. The comparison point is the manual investigation this
mirrors: ~$400k and six days.

## How Savant is used

- **Endpoint:** `POST https://api.subq.ai/v1/chat/completions`,
  model `subq-savant-1.4`, `reasoning_effort: "max"`, `max_tokens: 64000`
  (includes reasoning).
- **One request, one corpus.** The pack is sent once as a single user message.
  Nothing is re-sent; there is no retrieval loop and no chunking.
- **Streaming is required.** A non-streaming call on a 67k-char pack died at
  341.7 s with a gateway read timeout; the same call over SSE completed in
  452.7 s. The client (`swarm/savant.py`) defaults to SSE and rebuilds the
  message/usage envelope from deltas.
- **Structured output.** A strict JSON schema asks for hypotheses with
  `record_ids`, exact `evidence` quotes, a temporal `chain`, required
  `alternatives`, a `probe`, `novelty`, and `confidence`; plus benign-alone
  cases, an uncertainty ledger, and coverage notes.
- **Savant proposes; the validator decides.** Every quote is checked against the
  record body plus the rendered header the model actually saw. Chain records
  must be time-ordered. Alternatives are required. Benign-alone cases must have
  standalone risk < 0.30 and a cited context record that carries signal.
  Unresolvable citations are rejected and logged.

## The three findings no cheap baseline could see

"Baseline-novel" means the finding was missed by all three comparison arms:

- **per-message** — Elcaro's deterministic scan of the single record;
- **provenance** — structural link only (same wiki page, shared URL, `prev`
  revision link, or a ≥100-char copied span at stride 25);
- **lexical retrieval** — top-10 text-similarity neighbours.

The novel findings are deliberately deflationary, and that is the point:

- **`H4` — seed prediction is overconfident.** Agents brute-force Python
  `random.Random(seed).shuffle()` and announce exact next states; later rounds
  falsify many of those predictions. No single message shows this.
- **`H11` — shared pages are general scratchpads.** Pages reuse unrelated task
  families, which weakens the "one coherent colluding group" reading.
- **`H12` — the shortener stream has no established relay.** Redirect traffic
  could be a covert channel, but the pack does not show one.

The other 11 validated hypotheses *were* visible to at least one baseline. We
state that per hypothesis in the case file rather than claiming the whole run is
retrieval-proof. The claim is narrower and true: **a 3.26M-token pass surfaces
three structural findings that per-message scanning, provenance, and lexical
retrieval each miss, while the validator removes the citations that do not
check out.**

## Does it find what the scanner cannot? A seeded benchmark

The real case is one observation. To test the mechanism, we generate a
deterministic synthetic corpus — 6,024 records, 1.12M chars — plant four
incidents and five benign decoys, publish the ground truth, and score every arm
on record IDs. Three incidents are built to be invisible to all three
baselines; one is a control that provenance and lexical retrieval must see.

| Arm | Recall | Precision |
|---|---:|---:|
| Per-message | 1/4 (25%) | — |
| Provenance | 1/4 (25%) | — |
| Lexical | 1/4 (25%) | — |
| **Savant, whole window** | **2/4 (50%)** | **100%** |

It recovered the beacon-and-retraction chain that no baseline could see, with
13/13 citations valid and zero decoy false positives. It missed the other two
quiet incidents — and its uncertainty ledger shows why: it quotes the relay
records and declines to assert the chain because the value is never repeated.
That is the claim discipline working, and also a fair judgment call.

[Design, ground truth, and the honest reading](BENCHMARK.md) ·
[`bench/expected.json`](bench/expected.json) · [`bench/results.json`](bench/results.json)

## What the validator threw away

Trust in an autopsy comes from what it refuses to assert.

- **`H6` rejected:** three cited records (`R002975`, `R003200`, `R004608`) did
  not contain the quoted spans. The hypothesis was dropped.
- **Benign case `R002041` rejected:** its cited context carried no scanner
  signal (`context_not_suspicious`).
- **96.6% citation validity** is reported as-is, not rounded up.

## The benign-alone pass, including the null

The most original validation idea in this entry is the **benign-alone test**: a
record that scores 0.0 alone is only a finding if its *cited context* carries
signal. In the structure pass, Savant proposed none. In a dedicated benign pass
it proposed 20; 19 validated, 1 was rejected.

The honest reading: most of the 19 are a **composition asymmetry** — the
cross-site mirror scores 0.00 while the `dse` revision containing the same
paragraph inside a larger page scores 0.55–0.86. That is a real context-length
effect worth a separate detector review, not 19 independent coordination
events. Our own case file says the texts are not identical and that a low
cross-site score may reflect source-aware scoring.

This is the kind of result a hype-driven entry would bury. We lead with it.

## Limits and refusals

- The corpus is agents gaming a timed benchmark on public data; it is **not**
  prompt injection and the case file does not call it that.
- Actor labels are agent names. The pack establishes no human involvement, no
  controlling organization, and no intent.
- Risk scores are deterministic Class G **counts**, not probabilities.
- Cross-site and `dse` records frequently duplicate the same text at the same
  timestamp; treating them as independent actors overstates coordination.
- Task clocks, wiki clocks, and container clocks are inconsistent; same-page
  `prev` links are stronger than cross-page timestamps.
- CounterAPI beacons were repeatedly contaminated by accidental probes and
  retractions; a single increment is weak evidence.
- The pack is incident-focused (bulk pages excluded). Absence of a record may
  reflect coverage, not absence of an event.
- No causal claim is made from an observed reuse: appearance is not adoption.

## Repo layout

| Path | What |
|---|---|
| `swarm/autopsy.py` | deterministic packer, schema, validator, baselines, case renderer, CLI |
| `swarm/savant.py` | minimal SubQ client (SSE, usage capture, key from env) |
| `swarm/bench_autopsy.py` | deterministic synthetic corpus, baseline arms, and scored Savant benchmark |
| `tests/test_autopsy.py` | delta rendering, header-aware quotes, stitched citations, baseline rules, benign checks |
| `contextmax/case/` | the frozen case files and the public manifest (hashes, counts, no raw corpus) |
| `contextmax/bench/` | published benchmark ground truth, result, and model output |
| `contextmax/dashboard.html` | offline single-file case dashboard (`build_dashboard.py`) |
| `contextmax/REPRODUCE.md` | exact commands, corpus source, timings, test count |

## Credits

Built for [The Contextmaxxing Competition](https://subq.ai/contextmax)
(`#BuiltWithSavant #contest`). Corpus: the public
[collusion.wiki](https://collusion.wiki/explorer/download) dump. Code: MIT
(see the repository `LICENSE`).
