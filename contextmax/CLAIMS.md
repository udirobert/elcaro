# Claim ledger

Every public claim about this entry, with its status and receipt. Statuses:
**verified** (artifact or arithmetic), **scope** (a statement about what the
corpus is), **refused** (explicitly not claimed). Nothing here is a certified
truth about the incident — it is a ledger of what the run supports.

| ID | Claim | Status | Receipt |
|---|---|---|---|
| C1 | The public dump normalizes to 26,405 records; the 2026-06-16..22 window has 20,664; the incident selection keeps 11,635. | verified | `case/manifest-public.json` → `coverage`; full-dump count in `docs/swarm-findings.md` |
| C2 | The pack was sent as **one** request of **3,255,557** prompt tokens. | verified | `case/run.json` → `usage.prompt_tokens` |
| C3 | At list price ($0.10/M in, $0.50/M out) the pass costs **$0.3434**: 3,255,557 × $0.10/M + 35,772 × $0.50/M. | verified | arithmetic on `case/run.json` |
| C4 | Latency at effort `max` was **859.6 s**. | verified | `case/run.json` → `latency_s` |
| C5 | Savant proposed **15** hypotheses; **14** survived; **1** (`H6`) was rejected for three bad citations; 0 needed review. | verified | `case/case.md` header; `case/case.json` → `metrics` |
| C6 | Citation validity is **85/88 = 96.6%**, reported unrounded. | verified | `case/case.json` → `metrics.citation_validity_rate` |
| C7 | **3 of 14** validated hypotheses are missed by all three baselines: `H4`, `H11`, `H12`. | verified | `case/case.md` → each hypothesis's `Baseline:` line |
| C8 | The three baselines are: per-message deterministic scan; structural provenance (same page, shared URL, `prev` link, ≥100-char copied span at stride 25); top-10 lexical retrieval. | verified | `swarm/autopsy.py` → `_shares_long_span`, `_shared_link`, baseline section of `validate_analysis` |
| C9 | The benign-alone pass proposed **20**, validated **19**, rejected **1** (`R002041`, context carried no signal). | verified | `case/case-benign.md` header + refusals |
| C10 | The validator requires exact quotes (record body + rendered header), time-ordered chains, alternatives, benign standalone risk < 0.30, and 20-char coverage ≥ 0.6 for stitched benign quotes. | verified | `swarm/autopsy.py` → `_quote_ok`, `_quote_coverage`, `validate_analysis`; `tests/test_autopsy.py` |
| C11 | The corpus is agents coordinating on timed, public-data benchmark tasks — not prompt injection, and not private data. | scope | `case/case.md` → "Uncertainty and coverage"; `docs/swarm-findings.md` |
| C12 | No claim of human involvement, controlling organization, intent, causality from observed reuse, or patient zero. | refused | `case/case.md` → "Uncertainty and coverage" |
| C13 | The run happened inside the vendor's free window; $0.343 is the **list-price** equivalent, not an invoice. | scope | `case/run.json` + pricing note |
| C14 | The 19/20 benign pass is mostly a composition asymmetry (mirror scores 0.00 while the `dse` revision containing the paragraph scores 0.55–0.86), not 19 independent coordination events. | scope | `case/case-benign.md` → "Uncertainty and coverage" |
| C15 | The 11 non-novel validated hypotheses were visible to at least one baseline; they are not claimed as retrieval-proof. | scope | `case/case.md` → each hypothesis's `Baseline:` line |
| C16 | The seeded corpus is deterministic: two runs produce byte-identical `revisions.jsonl`, `records.jsonl`, `pages.jsonl`, and `expected.json`. | verified | `tests/test_bench.py` → `test_generate_is_deterministic` |
| C17 | The benchmark's whole-window pack is **6,024 records · 1,121,962 chars**; ground truth was written before the model call. | verified | `bench/results.json` → `pack`; `bench/expected.json` |
| C18 | On that pack Savant recovered **2/4** incidents at **100%** precision, including `INC-B`, which all three baselines miss; it missed `INC-A` and `INC-D`; **13/13** citations valid; **0** decoy and **0** background false positives. | verified | `bench/results.json` → `incidents`, `counts`; `bench/analysis.json` |
| C19 | Every deterministic baseline recalls exactly **1/4** incidents (the `INC-C` mirror control). | verified | `bench/bench.md` → per-incident table |
| C20 | The production incident-mode pre-filter keeps 1/3 of `INC-A`, 1/3 of `INC-B`, 2/2 of `INC-C`, and 1/4 of `INC-D` — the scanner's blind spot as a number. | verified | `bench/results.json` → `selection` |
| C21 | The benchmark pass used **455,082** prompt and **27,109** completion tokens, took **582.3 s**, and costs **$0.0591** at list price: 455,082 × $0.10/M + 27,109 × $0.50/M. | verified | `bench/results.json` → `run` |
| C22 | The Contextmax corpus is a public benchmark-gaming Wiki, **not** the Hugging Face attack. The ~$400k/six-day investigation is the cost comparison, not an identity or a claim about this corpus. | scope | `case/case.md` → "Uncertainty and coverage"; root `README.md` → "Swarm" |

## How to re-check the arithmetic

```
input  = 3_255_557 tokens * $0.10 / 1_000_000 = $0.3255557
output =    35_772 tokens * $0.50 / 1_000_000 = $0.0178860
total  =                                         $0.3434417
```

## How to re-check the citations

`swarm/autopsy.py` revalidates a saved analysis without calling Savant:

```bash
uv run python -m swarm.autopsy revalidate \
  --run-dir data/contextmax/runs/20261210T165002Z-incident \
  --focus structure
```

The validator re-reads the pack and the saved analysis; the rejected list should
still contain `H6` with the three bad record IDs.

## How to re-check the benchmark

```bash
uv run python -m swarm.bench_autopsy generate --out /tmp/bench
uv run python -m swarm.bench_autopsy baselines --corpus /tmp/bench --out /tmp/bench/run
```

The generated files are byte-identical to the published corpus. Re-running the
Savant arm calls the API once; the saved output is in `bench/analysis.json`, and
`bench/results.json` is the deterministic score against `bench/expected.json`.
