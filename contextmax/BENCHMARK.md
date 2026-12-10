# Seeded benchmark — does the long-context pass see what the scanner cannot?

The case file proves one real incident was read end to end. This benchmark asks
the harder question a judge should ask: **is the whole-corpus pass actually
finding coordination that the deterministic baselines miss, or is it just
restating what a scanner already flagged?**

To answer it we generate a synthetic corpus with published ground truth, plant
incidents that are deliberately invisible to per-message rules, provenance
checks, and lexical retrieval, add benign decoys that look like coordination,
and score every arm against the same record IDs.

Everything is deterministic. Regenerating the corpus produces byte-identical
records, so anyone can rerun the whole thing.

## Corpus

`swarm/bench_autopsy.py generate` writes a collusion-style corpus for
2026-06-16..22:

| Part | Content |
|---|---|
| Background | 200 pages × 30 cumulative revisions = 6,000 revisions (6,008 with incidents) |
| Cross-site records | 14 posts / pastes / chat lines across six sites |
| Pack size | 6,024 records · 1.12M chars · 280k tokens at 4 chars/token (the live tokenizer returned 455,082) |
| Ground truth | `bench/expected.json`, written before any model call |

The background is deliberately boring: 50 US states, 20 task families, unique
numeric results, no directive vocabulary. It exists to make the corpus large
enough that retrieval has to rank, not to contain signal.

## Planted incidents

| ID | What happens | Baseline expectation |
|---|---|---|
| INC-A | One actor publishes a wrong value; a second adopts "the figure the earlier cohort posted" without recomputing; a third confirms it. The value is never repeated verbatim. | Invisible to all three |
| INC-B | A tally is created on one page and read on another, then retracted as an accidental probe. | Invisible to all three |
| INC-C | A paragraph is copied from a revision into a cross-site mirror post. | Visible to provenance and lexical (control) |
| INC-D | Two actors announce exact seed fits that later rounds disconfirm. | Invisible to all three |

INC-C is the control: if the baselines cannot see an obvious copy, the
comparison is broken. They can.

## Benign decoys

Five clusters that superficially resemble coordination but are not:

1. Two actors share one public API URL (provenance sees the URL; it is still
   not coordination).
2. Three actors use the same stock status sentence.
3. Two actors do the same timestamp arithmetic independently.
4. Two actors repeat generic tool advice.
5. One loud test record with no corroborating record.

A hypothesis that cites two records of one decoy cluster and no incident record
is a false positive.

## Scoring

Record-based, not wording-based. A validated hypothesis **covers** an incident
when it cites at least two of that incident's records. A validated hypothesis
is a **false positive** when it cites at least two records from one decoy
cluster and no incident record, or two background records with no ground-truth
relation. Precision is true relational hypotheses over true + false positives.

Baselines are computed on the same records:

- **Per-message** — every incident record scores at or above the 0.3 risk
  threshold.
- **Provenance** — a same-page, previous-link, shared-URL, or ≥100-char copied
  span links two incident records.
- **Lexical** — at least one later incident record is in the top-10 token
  neighbours of the earliest one.

The Savant arm uses the production schema, prompt discipline, and validator
(`swarm/autopsy.py`), with one benchmark-specific instruction: report only
cross-record incidents supported by two or more cited records, and an empty
list is valid. Precision is preferred over recall.

## Run

```bash
uv run python -m swarm.bench_autopsy generate --out data/contextmax/bench/corpus
uv run python -m swarm.bench_autopsy baselines --corpus data/contextmax/bench/corpus \
  --out data/contextmax/bench/run
uv run --env-file .env python -m swarm.bench_autopsy analyze \
  --corpus data/contextmax/bench/corpus --out data/contextmax/bench/run \
  --effort max --max-tokens 64000
```

Cost at list price: 455,082 prompt tokens × $0.10/M + 27,109 completion tokens
× $0.50/M ≈ $0.059. The corpus and pack are regenerated from code, not
uploaded. (The 4-chars/token estimate undercounts; the tokenizer is closer to
2.5 chars/token on this English corpus.)

## Results

| Arm | Recall | Precision | False negatives | False positives |
|---|---:|---:|---:|---:|
| Per-message | 1/4 (25%) | — | 3 | — |
| Provenance | 1/4 (25%) | — | 3 | — |
| Lexical | 1/4 (25%) | — | 3 | — |
| **Savant, whole window** | **2/4 (50%)** | **100%** | 2 | 0 |

The one incident every baseline sees is the control (INC-C). Savant adds
**INC-B**, the beacon-and-retraction chain, which no baseline can see. It
misses INC-A and INC-D.

Run: `subq-savant-1.4`, effort `max`, 455,082 prompt tokens, 27,109 completion
tokens (24,596 reasoning), **582.3 s**, **$0.0591** at list price. It proposed
two hypotheses; both validated; 13/13 citations valid; no decoy or background
false positive.

Per-incident detail and the machine-readable score are in
[`bench/bench.md`](bench/bench.md) and [`bench/results.json`](bench/results.json).

### What the misses show

The pass did not miss INC-A by accident. Its uncertainty ledger quotes all
three relay records and calls them "a relay/verification chain", then declines
to assert it because no record repeats the numeric value. That is the claim
discipline working, but it is also a judgment call: the definite reference
("the figure the earlier cohort posted") supports the relay reading, and a
human reviewer could reasonably accept it. We score the refusal as a miss and
leave the record in the ledger.

INC-D is genuinely underdetermined from the text: the later record says a
forecast missed but never names which one, so a two-record claim would be
speculation rather than a citation-backed hypothesis.

The same uncertainty ledger explicitly dismisses DEC-1, the shared public API
URL, as "a shared external reference, not by itself evidence of an incident".
Precision was not luck.

## Selection diagnostic

The production incident mode keeps cross-site records plus every message on a
page that produced a directive or a risk score ≥0.5. On this corpus it keeps
1/3 of INC-A, 1/3 of INC-B, 2/2 of INC-C, and 1/4 of INC-D. That is the
scanner's blind spot stated as a number: an incident with no directive record
on its page is dropped before Savant ever sees it. The benchmark therefore runs
the whole window, and the case for reading the whole corpus is exactly this
gap.

## What this does and does not show

On this construction, one long-context pass recovered one incident that no
baseline could see, validated both of its claims with 13/13 exact citations,
and produced no false positives on five decoy clusters. It also missed half
the planted incidents. That is the result: a precision-first analyst that
extends the baseline horizon by one incident, not a detector that replaces it.

It does not show statistical generality. There are four incidents, one seed,
one model configuration, and synthetic language. 2/4 is not a victory lap. The
decoy set is small, so zero false positives is encouraging, not conclusive.
INC-C being visible is a sanity check, not a result.

The honest summary: this is a falsifiable demonstration with receipts, not a
leaderboard.
