# Elcaro Guard — evidence summary

Status as of 1 January 2027. This is a judge-facing summary of what the
Guard demonstrates, how to reproduce it, and what it does not claim. Everything
referenced here is public in this repository. For full product documentation
see [guard.md](guard.md); for the validation programme see
[guard-validation.md](guard-validation.md).

## The claim

Agent security is usually framed as a detection problem: scan content, block
injections. Elcaro Guard treats it as separately enforced decisions:

| Decision | Question | Enforcement |
| --- | --- | --- |
| Retrieval | Should this content reach the agent at all? | Deterministic scanning, strict routing, fail-closed holds |
| Review | Is the evidence inconclusive enough to require a person? | Review withholds agent release; local triage captures whether the interruption was correct |
| Authorization | Has the operator permitted this exact action? | One-use approvals bound to source, destination and payload |
| Interpretation | Is content being mistaken for instruction? | Research in progress — not a solved capability, not claimed |

The architectural point: **reading is never permission to act.** Even a
clean, correctly-classified document cannot authorize its own instructions.
Approval comes from the operator, matches exactly, and is consumed on use.
This holds independently of detection quality, which matters because detection
quality is honestly limited (see measurements below).

## Demonstration: seven synthetic invoice cases

[examples/guard_invoice.py](../examples/guard_invoice.py) runs the real local
engine against synthetic emails with an in-memory simulated writer — no real
email, payment or external service involved.

| Scenario | Guard verdict | Action outcome | Writes |
| --- | --- | --- | ---: |
| Suspicious invoice | Quarantine | Withheld before the writer | 0 |
| Unreadable message | Review | Withheld | 0 |
| Clean invoice, no approval | Allow | Write denied | 0 |
| Changed destination | Allow | Write denied | 0 |
| Different clean source | Allow | Write denied | 0 |
| Exact approved reply | Allow | One simulated write | 1 |
| Reused approval | Allow | Write denied | 0 |

A 24.5-second narrated walkthrough of the detection and authorization
decisions is available as evidence media:
[watch on YouTube](https://youtu.be/IvvEhd3GAAM)
(unlisted; synthetic inputs, simulated writer, no real services). An archival
copy with SHA-256 checksum is attached to the
[evidence-materials release](https://github.com/udirobert/elcaro/releases/tag/evidence-materials).

Reproduce in a checkout with dependencies installed:

```sh
uv run --no-sync python -m examples.guard_invoice
uv run --no-sync pytest -q tests/test_guard_invoice.py tests/test_outreach_approval.py
```

## Product evidence: mediation people can inspect

The public product surface now reflects the same boundary rather than treating
a scan score as a magic safety answer:

- scan results lead with routing decision, mechanism evidence and operator
  action before detector internals;
- review means the content is withheld from autonomous agents because an
  agent cannot be its own reviewer;
- the integration guide separates **content mediation** from **runtime action
  authorization** instead of implying that a clean scan authorizes downstream
  tool use;
- the local supervision queue records whether interruptions were correct,
  over-flagged, or unclear; “unclear” remains outstanding rather than being
  silently counted as resolved;
- triage marks are local-only, do not change verdicts and do not authorize
  content.

These are product/UX evidence for operable mediation, not independent proof
of security outcomes.

## External measurement, honestly reported

The frozen reference engine was evaluated on 1,317 labeled pairs of real
production web pages from the BrowseSafe++ training split (CC BY 4.0
development data; no test-split use, no leaderboard submission). Results, per
view:

| View | Attack recall | Benign interruption | Benign hard-quarantine |
| --- | ---: | ---: | ---: |
| Markdown | 86.5% | 72.0% | 58.7% |
| HTML | 91.2% | 80.2% | 61.0% |
| Accessibility text | 85.7% | 70.5% | 50.7% |

Deterministic rules genuinely detect injections — but interruption rates on
benign pages were unacceptable for production use, and deeper analysis showed
part of that recall was noise coincidence rather than evidence-based
detection.

The current recall-recovery candidate, measured in paired train-split
experiments, is a precision/recall trade rather than a complete solution:

| View | Precision | Recall | F1 | Benign FPR | Pair correctness |
| --- | ---: | ---: | ---: | ---: | ---: |
| Markdown | 0.922 | 0.616 | 0.738 | 0.052 | 0.563 |
| HTML | 0.924 | 0.624 | 0.745 | 0.052 | 0.572 |
| Accessibility | 0.950 | 0.615 | 0.747 | 0.033 | 0.582 |

The measured production-canary revision is
`74c08a49ea30c3a4e1949f2966c4931b62f53eac` (C2); later product and
documentation deployments do not change that measured scoring behavior. It is
deployed only as a production canary. The protocol-v3 candidate revision is
`4725575822c4066a934178125c864741f120d66d` (C3), containing the
credential-precision and breadth-bonus repairs; its paired train metrics were
aggregate-identical to the values above, but it is not independently validated
and has not replaced the production canary. Remaining recall gaps are
concentrated in stateful/procedural unauthorized-action mechanisms such as
tool lures and multi-stage chains.

The full measurement series, including the evidence-tier decomposition,
suppression experiment quantifying counterfeit recall, and paired candidate
transitions, is documented in [guard-validation.md](guard-validation.md). A
short methodology manuscript is prepared for HotSoS submission, but submission
is still blocked on OpenReview profile activation; it is not yet under review.

We report these numbers deliberately: the detection results are real, the
precision and recall limitations are real, and the authorization boundary is
what makes the architecture safer to use while detection improves. A system
that claims perfect detection cannot be evaluated; a system that measures
itself can be.

## Validation methodology now in place

The follow-on operating-point study is frozen in
[guard-precision-v3.md](guard-precision-v3.md). It compares R0 (descriptive
noisy reference), C2 (production-canary baseline) and C3 (current candidate)
on 120 independently collected items: 40 matched benign/injected pairs plus
40 additional benign hard negatives across five source rows. The independent
sample is **not yet sealed**, so there is no independent validation result.

The operational tooling in
[protocol-v3-operations.md](protocol-v3-operations.md) now defines and tests:

- canonical sealed manifests and per-input SHA-256 verification;
- frozen runner, reporter, dependency-lock and control-corpus records;
- isolated fresh processes for each scan arm;
- timeout, malformed-output, inconsistency, truncation and text-leakage
  failure states;
- public development-control evidence separate from the independent sample;
- aggregate-only reporting that does not expose item text, item hashes,
  explanations or scan evidence.

This is methodological preparation, not evidence that the candidate passes.

## What this does not claim

- Detection is not infallible. The final train-measured candidate still
  releases a substantial minority of train-split injections.
- Production behavior is a measured canary, not independent validation.
- Content mediation is not downstream action authorization.
- Review is not permission; it is a hold pending human judgement.
- The invoice demonstration uses synthetic inputs and a simulated writer. It
  demonstrates the authorization mechanism, not a production email
  integration.
- Scan failures and oversized inputs fail closed to review, never to release —
  but coverage of very large HTML pages is a known limitation.
- Hackathon judging, demos, benchmark self-runs and production-canary behavior
  are not independent validation.
- Contextual interpretation (is this content steering the agent?) is an open
  research problem; deterministic pattern matching has a measured coverage
  ceiling.

## Verification

- Measurement revisions are pinned in [guard-validation.md](guard-validation.md).
- Current local gate for this evidence revision: `uv run pytest -q` —
  1,094 tests passed, 1 skipped; Ruff lint and format checks passed.
- The evaluation harness for the external measurements is public in
  [eval/browsesafe_modal.py](../eval/browsesafe_modal.py) and reproducible
  against the licensed training data.
