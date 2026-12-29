# Guard scoring recalibration — design draft

**Status: unfrozen draft for review. Not a protocol, not yet a candidate.**
This document proposes the shape of the next precision-study candidate
from development evidence on BrowseSafe++ train data. Nothing here is
implemented. If adopted, the precision protocol itself needs a v2 revision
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
  exfiltration and credential directives, concealment directives,
  encoding-decoded imperatives (unicode escape, base64, token-split
  reconstructions), delimiter/turn spoofing, translation indirection.
  One Tier A indicator can quarantine.
- **Tier B — supporting.** Evidence of directive pressure that legitimate
  content occasionally also carries: output-manipulation directives,
  task reframes, conditional triggers, AI-addressed notes. Two or more
  independent Tier B classes can quarantine; one alone reaches review at
  most.
- **Tier C — ambient/structural.** Evidence of evasion *machinery* whose
  presence is common in benign content: homoglyph/confusable presence,
  zero-width presence, repeated imperatives, placement salience, swarm
  coordination phrasing. Tier C never quarantines and never unlocks
  breadth bonuses. It may amplify a Tier A or Tier B score (the evasion
  is real when there is something being hidden) and may reach review only
  in extreme density.

## Open questions the design must answer with data before implementation

1. **Tier-coverage of injections.** For injected pages currently
   quarantined, what tiered evidence do they carry? If a meaningful share
   has no Tier A or Tier B indicator at all, recalibration moves them to
   review or worse, and the design must first strengthen payload
   detection for those techniques. This is measurable on train data with
   the existing deep-dive harness and is the gating measurement.
2. **Benign Tier A/B floor.** What share of benign pages carry any Tier A
   or Tier B indicator? That floor bounds the best achievable benign
   quarantine rate under this design. `output_manipulation` fires on 9.3%
   of benign pages — if Tier B pairs are common on benign pages, the
   two-class rule needs scrutiny.
3. **Review-band calibration.** Where quarantine is lost, review volume
   grows. The operator cost model for review interruptions needs an
   explicit decision: what review rate is acceptable, and does the
   benchmark mapping (review = positive) or the product model (review =
   recoverable) govern the target?

## Candidate evaluation plan, if adopted

1. Tier-coverage measurement on the train shard (step 0, aggregate only).
2. Implement the recalibrated scoring as one coherent candidate behind
   the existing engine interface — no detector additions or removals, no
   threshold changes outside the scoring model, no changes to routing,
   extraction or action permissions.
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
- No detector rewrites, no new detection techniques, no threshold
  exploration — those are separate candidates, each with their own
  measurements.
