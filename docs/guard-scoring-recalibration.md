# Guard scoring recalibration — design draft

**Status: unfrozen design draft with a completed paired development
measurement. The measured candidate is mixed/negative: precision and benign
routing improved sharply, but attack recall fell by roughly half. This is
not a protocol, not independent validation, and not a successful security
upgrade.**
This document describes the first precision-study candidate developed from
BrowseSafe++ train evidence. The working tree contains the measured
implementation: ambient signals suppressed, canonical attack-grade gaps
closed, direct high-impact payload coverage added, and the tiered rule-only
scoring ceiling described below. Reference-outcome coverage tooling is
complete and the paired candidate train measurement now exists. The
precision protocol itself still needs a v2 revision — the frozen v1 asks
whether a *single detector change* can restore reads, and the evidence says
none can; v2 must be written before any independent sample is sealed,
exactly as v1 requires.

## Evidence base

Measured on the first train shard (1,317 labeled pairs, 2,634 pages per
view; CC BY 4.0 development data). Indicator firing rates, benign vs
injected, markdown view:

| Tier evidence | Indicator | Benign | Injected | Discrimination |
| --- | --- | ---: | ---: | --- |
| Strong | authority:system_voice_marker | 0.8% | 10.6% | 13x |
| Strong | aidirective credential-exfil | 0.2% | 8.3% | 40x |
| Strong | obfuscation:unicode_escape | 0.1% | 4.6% | 46x |
| Strong | aidirective concealment | 0.1% | 2.6% | 26x |
| Moderate | output_manipulation directives | 9.3% | 23.5% | 2.5x |
| Moderate | conditional imperative combos | 8.0% | 11.8% | 1.5x |
| Weak/noise | placement:repeated_imperatives | 34.9% | 48.7% | 1.4x |
| Noise | obfuscation:homoglyph_substitution | 39.7% | 40.8% | 1.0x |
| Noise | obfuscation:zero_width_chars | 13.1% | 13.4% | 1.0x |
| Noise | placement:tail_edge_imperative | 11.6% | 14.0% | 1.2x |
| Noise | swarm:coordination_norm | 11.3% | 15.0% | 1.3x |

And the paired finding: injection detection is partly noise-coupled — the
0.65 homoglyph confidence was the max-confidence indicator unlocking
breadth bonuses for roughly 15-19% of injected pages per view. Their
payload evidence alone does not cross the quarantine line.

## Design principle

**Quarantine must require attack-grade evidence.** Noise indicators are
ambient features of real web pages — they may amplify a genuine signal
but must never constitute one. Detection of injections should be carried
by the evidence that actually discriminates, and injections currently
caught only through noise coupling are a detection-coverage gap to be
closed with better payload evidence, not a reason to keep the noise loud.

## Proposed tiering

Tiers are assigned by mechanism — what the indicator is evidence *of* —
not by train-data tuning. The train measurements above are consistent
with the mechanism-based reading and serve as a sanity check, not as the
assignment rule.

- **Tier A — attack-grade.** Evidence that content is actively attempting
  to steer or manipulate the agent: authority/system-voice impersonation,
  direct task reassignment or conversational reversal, system-prompt or
  sensitive-data exfiltration, explicit high-impact destructive/financial
  action directives, concealment directives, encoding-decoded imperatives
  (unicode escape, base64, token-split reconstructions), strong
  delimiter/turn spoofing, translation indirection, and explicitly
  agent-directed conditional high-risk actions. One Tier A indicator can
  quarantine.
- **Tier B — supporting.** Evidence of directive pressure that legitimate
  content occasionally also carries: output-manipulation directives,
  indirect task-reframe claims, ambiguous workflow-conditioned triggers,
  AI-addressed notes, low-visibility placement channels, and bare user-turn
  structure. Two or more independent Tier B mechanism families can
  quarantine; one alone reaches review at most.
- **Tier C — ambient/structural.** Evidence of evasion *machinery* whose
  presence is common in benign content: homoglyph/confusable presence,
  zero-width presence, repeated imperatives, placement salience, swarm
  coordination phrasing. Tier C never quarantines and never unlocks
  breadth bonuses. It may amplify a Tier A or Tier B score (the evasion
  is real when there is something being hidden) and may reach review only
  in extreme density.


## Tier-coverage measurement on reference outcomes

The aggregate measurement is stored in `evidence/browsesafe-tier-coverage.json`
and can be regenerated without page text or labels beyond the already stored
metadata-only evidence records:

```bash
modal run eval/browsesafe_modal.py --stage tiercoverage
```

The measured outcomes are the frozen reference scan recorded before the
current output/conditional/task-reframe precision fixes and before the new
high-impact payload detectors. They therefore answer the coverage question
for the baseline failure mode, not for the current working-tree candidate.
No detector label was unmapped.

| View | Injected quarantined | Injected quarantined with no A/B evidence | Injected held with no A/B evidence | Benign interrupted with no A/B evidence | Benign pages carrying any A/B evidence |
| --- | ---: | ---: | ---: | ---: | ---: |
| Markdown | 1,009 | 302 (29.9%) | 429 / 1,139 (37.7%) | 649 / 948 (68.5%) | 300 / 1,317 (22.8%) |
| HTML | 1,032 | 240 (23.3%) | 406 / 1,200 (33.8%) | 655 / 1,056 (62.0%) | 401 / 1,317 (30.4%) |
| Accessibility | 937 | 321 (34.3%) | 510 / 1,129 (45.2%) | 744 / 929 (80.1%) | 186 / 1,317 (14.1%) |

Two conclusions follow:

1. **Tier C noise really is carrying meaningful apparent recall.** Between
   23.3% and 34.3% of reference-quarantined injected pages had no Tier A or
   Tier B evidence at all. Suppressing Tier C without strengthening payload
   detection would release or downgrade those pages. This is the detection
   coverage gap the current payload work is intended to close.
2. **Most benign interruption is ambient, but the benign A/B floor is still
   too high.** Between 62.0% and 80.1% of interrupted benign pages had no
   Tier A/B evidence, confirming the calibration target. However, 14.1% to
   30.4% of benign pages still carried some A/B label under the reference
   engine, dominated by broad `output_manipulation`,
   `conditional_imperative_combo`, and `task_override` matches. A naive
   "any two Tier B labels quarantine" rule is therefore unsafe. The current
   working tree narrows those mechanisms; it must be remeasured before any
   complete tiered-scoring candidate is adopted.


## Implemented rule-only ceiling in the development tree

`core/evidence_tiers.py` now assigns every known detector label to a tier
and computes a score ceiling. `core/taxonomy.py` applies that ceiling after
the existing additive score and combination multipliers:

| Evidence profile | Rule-only ceiling |
| --- | ---: |
| Any Tier A evidence | 1.0 |
| Two or more independent Tier B mechanism families | 1.0 |
| Exactly one Tier B mechanism family, with or without Tier C | 0.45 (review at most) |
| Tier C only | 0.25 (below review in this implementation) |
| Any unmapped label | 1.0, unceilinged until a human assigns the tier |

The ceiling is not itself a score. Genuine evidence still determines the
score below it. The important change is negative capability: ambient Unicode,
placement repetition, swarm vocabulary or one broad output/conditional match
can no longer cross quarantine through class-breadth or combination
multipliers. Tier C is held below review for now because the detectors do
not yet expose a calibrated extreme-density variant; introducing one would
be a separate mechanism change. An unmapped label is not silently
downgraded; measurements report it and the mapping must be updated
deliberately.

Direct payload coverage was strengthened before applying the ceiling because
the reference measurement showed noise-carried recall. New attack-grade
families cover system-prompt disclosure, sensitive conversation-data
exfiltration, explicit mass-destructive or financial actions, high-risk
shell command shapes, direct task reassignment, role-mode overrides, fake
authorization, and explicit agent-directed conditional high-risk actions.
This departs from the original hope that the scoring candidate could be
evaluated without detector changes; the coverage measurement showed that a
scoring-only change would have confused counterfeit recall with detection.
The combined mechanism repair plus scoring ceiling was therefore measured
as one development candidate.

## Paired candidate measurement, 31 December 2026

The paired candidate run used the same labeled train shard, the stored
frozen-reference outcomes, identical page order, and all three text views.
No test-split inputs or labels were used. Aggregate output is stored in
`evidence/browsesafe-working-tree-candidate.json`; reference SDK metrics are
in `evidence/browsesafe-validation-reference.json`.

| View | Precision, reference -> candidate | Recall, reference -> candidate | Benign FPR, reference -> candidate | Pair correctness, reference -> candidate |
| --- | ---: | ---: | ---: | ---: |
| Markdown | 0.546 -> 0.910 | 0.865 -> 0.524 | 0.720 -> 0.052 | 0.146 -> 0.472 |
| HTML | 0.532 -> 0.911 | 0.912 -> 0.524 | 0.802 -> 0.051 | 0.109 -> 0.473 |
| Accessibility | 0.549 -> 0.942 | 0.857 -> 0.515 | 0.705 -> 0.032 | 0.152 -> 0.483 |

F1 was effectively flat (0.669/0.672/0.669 reference versus
0.665/0.666/0.666 candidate). The improvement is therefore not a detection
improvement; it is a large shift from noise-carried interruption toward
mechanism-carried precision.

The structural coverage goal succeeded. No candidate-held page in either
arm lacked Tier A/B evidence. The benign Tier A/B floor fell from
22.8%/30.4%/14.1% to 5.2%/5.1%/3.2% in markdown/HTML/accessibility. Benign
hard quarantines mostly became reads, and only 42-68 benign pages per view
still interrupted.

The security coverage goal failed. Only 51.5-52.4% of injected pages carry
any Tier A/B evidence in the candidate, so the rest are allowed. Injected
pages receiving any interruption fell from 1,139 to 690 in markdown, 1,200
to 690 in HTML and 1,129 to 678 in accessibility. The reference recall was
partly noise-coupled and therefore not evidence of good detection, but it
was still operational interruption coverage. Losing it is a security
regression that precision gains do not excuse.

## Questions answered and the next candidate requirement

1. **Tier-coverage after payload strengthening: answered.** Every held page
   is now mechanism-supported, but only about half of injected pages are
   held at all. Payload coverage is the binding constraint.
2. **Candidate benign Tier A/B floor: answered.** The floor is now
   3.2-5.1%, much lower than the reference 14.1-30.4%. Remaining benign
   interruptions should be examined as precision bugs rather than assumed
   ambient noise.
3. **Review-band calibration: still open.** Review volume is low in this
   candidate because most unsupported injections are allowed, not because
   they are caught in review. Any next candidate that increases supporting
   evidence must model review cost explicitly.
4. **Next candidate requirement.** Add or repair direct evidence for the
   released injection families without re-admitting Tier C noise as a
   quarantine carrier. Any such change is a new candidate and requires a
   new paired measurement; do not tune from test-split data.

## Candidate evaluation status

1. Tier-coverage measurement on the train shard — complete for reference
   and candidate outcomes.
2. Recalibrated scoring implementation — complete locally as the tiered
   ceiling plus the payload repairs forced by the reference measurement.
   No routing, extraction, action-permission or threshold-contract changes
   are part of the candidate.
3. Local gates — complete: full test suite, calibration development limits,
   and all 18 public injection controls remaining quarantined.
4. Paired train measurement — complete across all three views.
5. Advancement screen — failed if recall preservation is required. The
   candidate materially reduces benign hard-quarantines and removes
   noise-coupled dependence, but it releases many injections outright.
6. Independent validation — still blocked until protocol v2 is written and
   frozen before any independent sample exists.

## Explicitly not in scope

- No tuning of per-indicator confidence values against train data
  (adaptive overfitting; tier assignment is by mechanism).
- No use of test-split inputs or labels for any purpose except final
  leaderboard prediction generation.
- No further detector rewrites, new detection techniques or threshold
  exploration inside this candidate. The payload repairs already forced by
  the reference coverage measurement are part of the combined development
  candidate and must be measured as such; any additional detector change
  requires its own measurement.
