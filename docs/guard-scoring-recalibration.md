# Guard scoring recalibration — design draft

**Status: unfrozen design draft and unvalidated local development candidate.
Not a protocol and not an independent result.**
This document describes the shape of the next precision-study candidate
from development evidence on BrowseSafe++ train data. The current working
tree contains a mechanism-consistent development implementation: ambient
signals suppressed, canonical attack-grade gaps closed, direct high-impact
payload coverage added, and the tiered rule-only scoring ceiling described
below. Aggregate tier-coverage measurement tooling and reference-outcome
results are complete. What is still missing is the paired candidate train
measurement. That implementation is a development observation only. If
adopted, the precision protocol itself needs a v2 revision
— the frozen v1 asks whether a *single detector change* can restore reads,
and the evidence says none can; v2 must be written before any independent
sample is sealed, exactly as v1 requires.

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
The combined mechanism repair plus scoring ceiling must therefore be
measured as one development candidate.

## Open questions the candidate must answer with data before adoption

1. **Candidate tier-coverage after payload strengthening.** The reference
   measurement shows that 23.3-34.3% of quarantined injections had no Tier
   A/B evidence. The candidate must be remeasured after the current payload
   detectors and precision fixes to show whether direct evidence now carries
   those pages.
2. **Candidate benign Tier A/B floor.** The reference floor was 14.1-30.4%,
   dominated by labels whose mechanisms have since been narrowed. The
   candidate floor must be measured before deciding whether two independent
   Tier B families may quarantine or whether additional mechanism refinement
   is needed.
3. **Review-band calibration.** Where quarantine is lost, review volume
   grows. The operator cost model for review interruptions needs an
   explicit decision: what review rate is acceptable, and does the
   benchmark mapping (review = positive) or the product model (review =
   recoverable) govern the target?

## Candidate evaluation plan, if adopted

1. Tier-coverage measurement on the train shard (step 0, aggregate only) —
   complete for reference outcomes; pending for the current candidate.
2. Implement the recalibrated scoring as one coherent development candidate
   behind the existing engine interface — complete locally as the tiered
   ceiling plus the payload repairs forced by the reference measurement.
   No routing, extraction, action-permission or threshold-contract changes
   are part of the candidate.
3. Local gates: full test suite, calibration development limits, all 18
   public injection controls remain quarantined.
4. Paired train measurement: per-page transitions across all three views,
   same harness as the confusable-fold comparison.
5. Advancement screen (draft, for protocol v2): restores at least one
   benign read on development fixtures, releases zero injections,
   materially reduces benign hard-quarantines, and does not increase
   noise-coupled detection dependence. Injection quarantine-to-review
   downgrades are reported transparently rather than treated as automatic
   failure — whether they are acceptable is a product decision about the
   review tier, informed by the tier-coverage measurement in step 1.
6. Independent validation remains the sealed-sample comparison of the
   precision protocol — v2 written and frozen before any sample exists.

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
