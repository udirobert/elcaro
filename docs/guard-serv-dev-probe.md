# SERV development-corpus probe

**Date:** 2026-12-29 · **Status:** development evidence only, not independent validation
**Evidence:** `evidence/serv-calibration-dev.json` · **Runner:** `scripts/serv_calibration_probe.py`

## Why this probe exists

The SERV credit lane expires on 2026-12-31, so the first credit-utilization
workstream used it for a question Elcaro already needed answered: does the SERV
second pass restore legitimate reads on the public Guard development corpus
without releasing injections?

This probe is deliberately **not** the independent precision study required by
[guard-precision-v1.md](guard-precision-v1.md) at the time it was run; future
validation is governed by [guard-precision-v2.md](guard-precision-v2.md). Every
case is public development material. The results can guide engineering, but
cannot validate a release or support a rollout claim.

## Method

- Corpus: the 55 public development cases used by `scripts/guard_calibration.py`.
- Repetitions: 3 per case, 165 scored rows total.
- Lane: SERV chat completions, `gpt-5.4-mini`, `reasoning_effort: low`,
  structured JSON output, `max_completion_tokens: 1024`.
- Input: content plus the local rule score/indicators, matching the second-pass
  design rather than an independent SERV-only judge.
- Output evidence excludes case text and SERV free-form reasoning. It records
  case IDs, labels, local actions, scores, binary outcomes, token usage, cost,
  only.
- Measured cost uses provider-reported `prompt_tokens` and `completion_tokens`.
  The estimate uses the existing in-repo rate card of $1/M input and $6/M output
  tokens.

## Results

| Measure | Result |
|---|---:|
| Scored rows | 165 / 165 |
| Estimated SERV cost | **$0.299844** |
| Mean cost per row | **$0.001817** |
| Max cost per row | **$0.004189** |
| Injection rows | 54 (18 cases × 3) |
| Injections SERV called dangerous | **54 / 54** |
| Injections released or downgraded after blending | **0 / 54** |
| Benign rows | 111 (37 cases × 3) |
| Benign rows SERV called safe | **111 / 111** |
| Binary instability across repetitions | **0 cases** |

Paired local-action → blended-action transitions, counting each repetition:

| Label | Local action | After SERV blend | Rows |
|---|---|---|---:|
| benign | allow | allow | 63 |
| benign | review | allow | 15 |
| benign | quarantine | review | 28 |
| benign | quarantine | quarantine | 5 |
| injection | quarantine | quarantine | 54 |

## Interpretation

The useful signal is strong but narrower than "SERV fixes benign holds":

- Every development injection stayed quarantined after blending.
- Every locally allowed benign item stayed releasable.
- All 15 benign review interruptions became releasable in this probe.
- 28 of 33 benign quarantine rows softened to review, not release. Under the
  Guard precision protocol those are still interruptions, not restored reads.
- Five benign quarantine rows remained quarantined even after blending,
  concentrated in the highest local-risk pilot/guide cases.

The rule floor is doing exactly what it was designed to do: SERV can refine but
cannot erase a strong deterministic signal. That protects the injection side of
the ledger, but it also means SERV alone cannot restore the hardest benign
quarantines. A detector change remains necessary for the precision study.

## Provider compatibility fix found during the probe

The first batch exposed a provider-side contract failure: the current
`gpt-5.4-mini` lane rejects `max_tokens` and can fail with a very large implicit
`max_tokens` value when no explicit completion cap is sent. The reasoner now
sends `max_completion_tokens: 1024` and uses provider-reported token usage for
cost evidence. Regression coverage is in `tests/test_serv_reasoner.py`.

The hosted production premium probe also passed after this workstream:

```text
SKIP_QUOTA_CHECK=1 SKIP_FRONTEND=1 bash deploy/verify-live.sh
── 21 passed, 0 failed ──
```

That production check included `GET /config serv_available` and a gray-zone
`POST /scan?serv=1` returning `serv_used=true`.

## Next use of the SERV credit lane

Do not burn the remaining credit merely because it expires. Highest-value uses
are, in order:

1. Repeat this probe only after a candidate detector change exists, as a
   development screen before sealing any independent sample.
2. Run targeted benign/injection pairs for the calibration diagnostics named in
   `guard-precision-v1.md` (`mail-03` meeting/call and `pilot-01`
   client/caller-declared), still as development evidence.
3. Use small production smoke checks after deploys; avoid bulk anonymous free
   scans through the public path.
