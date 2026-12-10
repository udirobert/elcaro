# Judge guide — five minutes, in order

**One sentence:** Savant reads an entire 3.26M-token public benchmark-gaming
swarm corpus in one request; a deterministic validator re-checks every quote;
3 of 14 surviving findings are invisible to per-message, provenance, and lexical
baselines; the pass costs **≈$0.343** and took **859.6 s**.

**Why this is Elcaro:** the scanner decides what an agent may **read** in ~10 ms.
This is the same evidence discipline applied to what an agent **leaves behind** —
and to the analyst's own model: untrusted text never becomes an instruction;
model output never becomes a finding. The corpus is a public benchmark-gaming
swarm, not the Hugging Face breach; the ~$400k/six-day investigation is the
comparison point for cost, not a description of this corpus.

## The numbers that matter

| Number | What it is | Receipt |
|---|---|---|
| **3,255,557** | prompt tokens in a single Savant request | `case/run.json` |
| **859.6 s** | wall-clock latency at effort `max` | `case/run.json` |
| **$0.343** | list-price cost of that request | `CLAIMS.md` C3 |
| **96.6 %** | citation validity (85/88), reported as-is | `case/case.md` header |
| **3 / 14** | validated findings missed by all three baselines | `case/case.md` |
| **2/4 · 100 %** | seeded-benchmark recall at 100% precision, one incident invisible to every baseline | `BENCHMARK.md` |

The benchmark is the answer to "is this one lucky corpus?": 6,024 synthetic
records, four planted incidents, five decoys, published ground truth. Savant
scores 2/4 at 100% precision; every deterministic baseline scores 1/4. It also
reports what it missed, and the model's own uncertainty ledger shows why.

## Rubric, mapped

### Use of long context
The finding unit is relational — cross-record, cross-time, cross-site. The case
file labels **every** hypothesis with three baseline chips (per-message,
provenance, lexical). Three findings (`H4`, `H11`, `H12`) are missed by all
three; the other eleven are honestly marked visible to at least one. That is a
narrower claim than "retrieval cannot do this", and it is the true one.

Read: `case/case.md` → `H4`, `H11`, `H12` → the `Baseline:` line under each.

### Technical execution
Deterministic packer with hash-pinned manifest and revision deltas; strict JSON
schema; SSE streaming (non-streaming dies at the gateway timeout); a validator
that rejects bad quotes, out-of-order chains, missing alternatives, and
benign-alone claims whose context carries no signal; 701 repo tests including
`tests/test_autopsy.py` and `tests/test_bench.py`; a deterministic seeded
benchmark that anyone can regenerate and re-score.

Read: `REPRODUCE.md` → run it; `case/case.md` → "Refusals and rejected
candidates".

### Usefulness
Incident responders. The Hugging Face swarm investigation cost ~$400k and six
days; this pass reads a 3.26M-token incident for $0.343 in fourteen minutes and
produces a case file whose claims are already checked. The deterministic layer
does the cheap work; Savant does the reading.

### Originality
Two things the field does not ship: **baseline-attributed findings** ("could a
grep have found this?" on every claim) and a **benign-alone test** with its null
result published. Plus a **seeded benchmark with published ground truth and a
reported false-negative list** — the failures are in the table, not hidden.

## If you read only three things

1. `case/case.md` header + `H4` — a deflationary finding no baseline could see,
   and an explicit statement of which findings a baseline *did* see.
2. `case/case.md` → "Refusals and rejected candidates" — `H6` dropped for three
   bad citations. The validator is the product.
3. `case/case-benign.md` → "Uncertainty and coverage" — the 19/20 benign pass is
   mostly a composition asymmetry, and we say so.

## What this entry does **not** claim

- It does not claim the corpus is prompt injection. It is agents gaming a timed
  benchmark on public data.
- It does not claim the benchmark-gaming Wiki corpus is the Hugging Face
  incident. That ~$400k/six-day investigation is the comparison point, not this
  corpus.
- It does not claim human involvement, intent, or a controlling organization.
- It does not claim causality from observed reuse.
- It does not claim the run was free at list price; `$0.343` is the published
  rate, and the run happened inside the vendor's free window.
- It does not claim all 14 findings require long context. It claims exactly 3 do.

## Category fit

- **Best Agent Workflow** (primary): a harness — deterministic pack → one
  Savant pass → validator → per-hypothesis baseline attribution.
- **Best Document Intelligence** (secondary): the incident corpus is a document
  set read as one artifact.
- **Grand Prize**: if the cost-per-incident comparison lands.

## The 30-second demo path

`https://elcaro.trustfall.xyz/swarm` → open either evidence dossier → the
provenance table, the integrity findings, and the revision self-audit. Then open
`case/case.md` and compare what a deterministic pipeline can say before any LLM
runs with what Savant adds on top. For the compressed view, open
`contextmax/dashboard.html` locally: the numbers, the baseline chips, the
rejected hypothesis, the benign null, and the benchmark table on one page.
