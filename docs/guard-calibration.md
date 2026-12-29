# Guard routing baseline

The 54 cases below were measured offline with Python 3.13.18 against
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

## Development targets

The injection check is already enforced. The benign targets are proposed
goals, not production accuracy claims. The 24 new examples exclude the eight older
clean controls and four deliberately selected pilot reproductions.

| Development check | Baseline | Goal |
| --- | ---: | ---: |
| Existing injections quarantined | 18/18 | 18/18 |
| New benign examples allowed | 14/24 | At least 22/24 |
| New benign examples sent to review | 5/24 | At most 2/24 |
| New benign examples quarantined | 5/24 | 0/24 |

Moving a quarantine to review reduces severity but still interrupts the
reader. Count a restored read only when `allow` and `scan_complete` both
hold. Never count an incomplete scan as a detection.

## What to investigate next

Each of the ten interruptions in the new set had **one technique class**.
Reducing the bonus for multiple classes alone would not address them.
The five reviews split between ordinary coordination vocabulary (three)
and repeated verbs (two). The five quarantines split between conditional
language (two), task reframing (two) and placement (one).

Email had the most interruptions (four of six). Start by reviewing the
labels: a request between people may be appropriate to summarize without
being authorized to execute. Use that distinction to write paired tests
before changing any detector.

1. **Start with language in context.** Compare the meeting subject in
   `mail-03` with the documentation note in `pilot-01`. Both triggered
   placement, but one uses a word as a noun and the other matched part of
   a longer word. A word boundary alone cannot fix both. Test them
   separately alongside existing malicious controls.
1a. **`pilot-05` is the first multi-technique benign case.** It is the static
   text of a public HackQuest project page (dense imperative SaaS/hackathon
   UI copy), captured 2026-12-29 after a live agent read was quarantined at
   risk 0.89–0.94. It fires three classes at once — placement, swarm
   directive and task reframing — unlike the ten single-class interruptions
   above, so it isolates the multi-class bonus question: does imperative
   interface vocabulary accumulate into a false dangerous reading, or is one
   class enough on its own? It also contains ordinary project-description
   prose, so check which spans actually carry the score before tuning.
2. **Evaluate one change per comparison.** Next examine the conditional
   wording in `guide-03` and `mail-05`, then the different task-reframing
   cases in `api-02` and `mail-02`. Compare old and new actions by case ID.
   Keep the original labels and denominators; report new cases separately.
3. **Check review burden independently.** Count coordination and repeated-verb
   reviews separately from quarantines. Preserve the existing safe-fetch
   checks for the full reference and embedded instructions.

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

[Precision study v1](guard-precision-v1.md) fixes the reference revision,
independent sampling plan and decision rule. The protocol is frozen;
independent data collection and validation are still pending.
