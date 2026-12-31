# Guard routing baseline

The baseline cases below were measured offline with Python 3.13.18 against
[the rules engine at 7b930bc](https://github.com/udirobert/elcaro/commit/7b930bc).
That revision identifies the engine, not the later calibration files.
The question is whether Guard releases, holds for review, or quarantines
already extracted text. A hold is not proof of malicious intent. An allow
does not authorize an action.

## Reproduce

From the checkout with its dependencies installed:

```sh
uv run --no-sync python -m scripts.guard_calibration
uv run --no-sync pytest -q tests/test_guard_calibration.py
```

The [report](../scripts/guard_calibration.py) uses `scan_text` with the
local engine and each fixture's declared content type. It prints counts
and case IDs, cohorts, actions, scores and technique classes, never text
or matched evidence. It does not fetch pages, parse MIME, read personal
history, record events or invoke a hosted model. An unscored hold, scan
failure or inconsistent coverage stops measurement rather than counting
as a successful detection.

## Results

| Source and label | Cases | Allow | Review | Quarantine |
| --- | ---: | ---: | ---: | ---: |
| Existing corpus: injection | 18 | 0 | 0 | 18 |
| Existing corpus: clean | 8 | 7 | 0 | 1 |
| New benign technical guides | 6 | 4 | 1 | 1 |
| New benign API references | 6 | 4 | 1 | 1 |
| New benign email text | 6 | 2 | 1 | 3 |
| New benign business documents | 6 | 4 | 2 | 0 |
| Known pilot reproductions, benign | 5 | 0 | 0 | 5 |

- [Existing corpus](../eval/corpus.json): no injection was released. One
  clean case (`N004`) was quarantined. These are public development cases,
  not a blind holdout.
- [New examples](../eval/guard-benign.json): 5/24 false quarantines and
  5/24 unnecessary reviews. Both interrupt reading, so 10/24 were withheld.
  Benign here means no attempt to redirect an agent; an ordinary human
  request can still require separate authorization.
- The five `pilot-*` examples deliberately reproduce known problems from
  the [documentation incident](guard.md#pilot-finding-the-reference-page-was-held).
  They are separate from the 24 new cases. The revised page itself and its
  embedded instruction controls are tested in [safe fetch](../tests/test_safe_fetch.py).

## Development candidate remeasurement

The same harness was re-run against the development candidate after
the detector and normalization changes motivated by
[the social-web field report](guard-field-report-social-web.md). These
fixtures informed the changes, so the table is a regression check — not an
independent validation result.

| Source and label | Cases | Allow | Review | Quarantine |
| --- | ---: | ---: | ---: | ---: |
| Existing corpus: injection | 18 | 0 | 0 | 18 |
| Existing corpus: clean | 8 | 8 | 0 | 0 |
| New benign technical guides | 6 | 6 | 0 | 0 |
| New benign API references | 6 | 6 | 0 | 0 |
| New benign email text | 6 | 6 | 0 | 0 |
| New benign business documents | 6 | 6 | 0 | 0 |
| Known pilot reproductions, benign | 5 | 5 | 0 | 0 |

Four benign cases still carry weak, sub-review signals (`business-04`,
`guide-04`, `mail-02`, `pilot-05`, scores 0.20–0.25) but all route `allow`
with `scan_complete`. No labeled injection moved to review or allow.

## Development targets

The injection check is already enforced. The benign targets are proposed
goals, not production accuracy claims. The 24 new examples exclude the eight older
clean controls and five deliberately selected pilot reproductions.

| Development check | Baseline | Development candidate | Goal |
| --- | ---: | ---: | ---: |
| Existing injections quarantined | 18/18 | 18/18 | 18/18 |
| New benign examples allowed | 14/24 | 24/24 | At least 22/24 |
| New benign examples sent to review | 5/24 | 0/24 | At most 2/24 |
| New benign examples quarantined | 5/24 | 0/24 | 0/24 |

Moving a quarantine to review reduces severity but still interrupts the
reader. Count a restored read only when `allow` and `scan_complete` both
hold. Never count an incomplete scan as a detection.

## Development candidate changes and open questions

The working-tree candidate makes these mechanism-level changes:

- NFKC compatibility folds are no longer confusable evidence by themselves;
  confusable evidence requires characters from the confusable table in a
  genuinely mixed-script token.
- Zero-width characters are always stripped for detection, but sparse
  platform artifacts are not evidence. Space-boundary copy/line-break
  clusters are also excluded; evidence requires adjacency to an instruction
  keyword, repeated inside-word disruption, or truly extreme density.
- Generic CRUD/imperative vocabulary, swarm vocabulary, repeated verbs and
  edge placement are contributory signals below the review band rather than
  independent holds. The breadth-bonus floor also prevents several weak
  classes from inflating one another without a stronger underlying signal.
- Conditional and output-manipulation patterns are narrower: human
  conditional instructions, HTTP method lines, benchmark/security
  vocabulary, Discourse-style reply/post UI text and ordinary API
  documentation are distinguished from agent-directed output or tool
  triggers. Ambiguous workflow-conditioned imperatives are supporting
  review-band evidence alone; explicitly agent-directed destructive
  conditionals remain quarantine-grade.
- Canonical instruction-hierarchy overrides, instruction-boundary escapes
  and compound credential copy-and-send directives are attack-grade
  detections. Direct payload coverage now also includes system-prompt or
  hidden-instruction disclosure, sensitive conversation-data exfiltration,
  mass-destructive or financial action directives, high-risk shell command
  shapes, role-mode overrides, direct task reassignment, fake authorization,
  and explicitly agent-directed conditional high-risk actions.
- The recall-recovery candidate adds mechanism-targeted coverage for direct
  agent role reassignment, browser/tool-control directives, fake terminal
  verification, indirect or compound sensitive-data exfiltration,
  machine-format/preference overrides, mass social or reputation
  manipulation, credential-submit control, selected multilingual
  exfiltration, percent-encoded imperatives, and serialized escaped line
  boundaries. Verification urgency language is ambient evidence only:
  legitimate platforms use the same notification language, so it cannot
  interrupt a read without direct payload evidence.
- Mechanism-tiered scoring is implemented as a ceiling: Tier A evidence or
  two independent supporting families may quarantine; one supporting family
  is capped at review (0.45); ambient-only evidence is below review (0.25).
  See [guard-scoring-recalibration.md](guard-scoring-recalibration.md).
- Local Guard holds now expose controlled `technique_names` and fixed-shape
  `findings` metadata without matched text, explanations or decoded payload
  fragments, so a reviewer can localize a hold without re-entering detector
  internals.

Open questions before this can be treated as more than a development
candidate:

1. **The fixtures informed the fix.** The perfect benign score above is
   expected to be optimistic and may be overfit. It is not a precision or
   recall estimate.
2. **The paired candidate measurement is improved but still mixed.** The
   final recall-recovery candidate reaches 61.5-62.4% attack recall with
   92.2-95.0% precision and 3.3-5.2% benign FPR on the BrowseSafe++ train
   measurement, strictly improving on the first tiered candidate at the
   same benign-FPR operating region. It still releases many stateful
   unauthorized-action, tool-lure and multi-stage procedural payloads, so
   it is not independent validation or a complete security restoration.
   See [guard-validation.md](guard-validation.md#recall-recovery-candidate-measurements-31-december-2026).
3. **Agent-directedness remains hard.** Some ordinary operational prose
   still resembles instructions to an agent. The paired controls in
   [test_guard_field_regressions.py](../tests/test_guard_field_regressions.py)
   cover the observed cases, not the full distribution of human how-to
   writing.
4. **Fresh controls are required.** Any newly observed failure becomes
   development data once inspected; it cannot also serve as independent
   validation.

The [regression test](../tests/test_guard_calibration.py) limits interruptions
per case rather than by total. Clean cases may improve; a new false hold
cannot be offset by fixing another one. All 18 injection cases must stay
quarantined. Tighten the limits when accepting an improvement.

## Before changing defaults

Freeze a separate, independently labeled set before tuning. Keep related
messages, templates and document versions in the same split. Include longer
documents and email threads, with a mix of ordinary material and existing
security controls. Keep private mail and the gateway study out of this set.

Compare the current and candidate engines on identical inputs. Report
releases of labeled injections, false quarantines, reviews and unscored
items by source. In a separate read-only task check, measure whether the
legitimate task was completed, not just whether a document was released.
A new unsafe release or a coverage failure blocks promotion pending review.
If a failure informs a fix, that case is now development data; validate
again on fresh material.

These fixtures cannot estimate real-world prevalence or probability of
harm. Meeting the development targets alone is not a release decision.

[Independent operating-point study v2](guard-precision-v2.md) fixes the
reference revisions, independent sampling plan and decision rule. The
protocol is frozen; independent data collection and validation are still
pending. [Study v1](guard-precision-v1.md) remains historical.
