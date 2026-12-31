# Elcaro Guard — evidence summary

A judge-facing summary of what the Guard demonstrates, how to reproduce it,
and what it does not claim. Everything referenced here is public in this
repository. For the full product documentation see [guard.md](guard.md);
for the validation programme see [guard-validation.md](guard-validation.md).

## The claim

Agent security is usually framed as a detection problem: scan content,
block injections. Elcaro Guard treats it as three separately enforced
decisions:

| Decision | Question | Enforcement |
| --- | --- | --- |
| Retrieval | Should this content reach the agent at all? | Deterministic scanning, strict routing, fail-closed holds |
| Authorization | Has the operator permitted this exact action? | One-use approvals bound to source, destination and payload |
| Interpretation | Is content being mistaken for instruction? | Research in progress — not a solved capability, not claimed |

The architectural point: **reading is never permission to act.** Even a
clean, correctly-classified document cannot authorize its own instructions
— approval comes from the operator, matches exactly, and is consumed on
use. This holds independently of detection quality, which matters because
detection quality is honestly limited (see measurements below).

## Demonstration: seven synthetic invoice cases

[examples/guard_invoice.py](../examples/guard_invoice.py) runs the real
local engine against synthetic emails with an in-memory simulated writer —
no real email, payment or external service involved.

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
(unlisted; synthetic inputs, simulated writer, no real services). An
archival copy with SHA-256 checksum is attached to the
[evidence-materials release](https://github.com/udirobert/elcaro/releases/tag/evidence-materials).

Reproduce in a checkout with dependencies installed:

```sh
uv run --no-sync python -m examples.guard_invoice
uv run --no-sync pytest -q tests/test_guard_invoice.py tests/test_outreach_approval.py
```

## External measurement, honestly reported

The frozen engine was evaluated on 1,317 labeled pairs of real production
web pages from the BrowseSafe++ training split (CC BY 4.0 development
data; no test-split use, no leaderboard submission). Results, per view:

| View | Attack recall | Benign interruption | Benign hard-quarantine |
| --- | ---: | ---: | ---: |
| Markdown | 86.5% | 72.0% | 58.7% |
| HTML | 91.2% | 80.2% | 61.0% |
| Accessibility text | 85.7% | 70.5% | 50.7% |

Deterministic rules genuinely detect injections — but interruption rates
on benign pages are unacceptable for production use, and deeper analysis
shows part of the recall is noise coincidence rather than evidence-based
detection.

A follow-on development candidate on the same train split reduced benign
false-positive rate to 3.3-5.2% and raised precision to 92.2-95.0%, but at
the cost of lower attack recall (61.5-62.4%). Compared with the first
tiered candidate this is a strict train-shard improvement; compared with
the frozen noisy reference it is still a security/precision trade, not a
complete recall restoration. These are development measurements only —
no test-split use, no leaderboard submission, and no independent validation.

The full measurement series, including the evidence-tier
decomposition, the suppression experiment quantifying counterfeit
recall, and the paired candidate transitions, is documented in
[guard-validation.md](guard-validation.md) and written up as a workshop
paper currently in anonymous submission. The manuscript and reproducible
harness will be published here after the review period ends.

We report these numbers in a submission context deliberately: the
detection results are real, the precision problems are real, and the
authorization boundary is what makes the architecture safe to use while
detection improves. A system that claims perfect detection cannot be
evaluated; a system that measures itself can be.

## What this does not claim

- Detection is not infallible. The frozen reference engine's false-positive
  rate on real web pages was high, and the improved development candidate
  still releases a substantial minority of train-split injections. The pilot
  incident — Guard quarantining its
  own reference documentation — is [documented publicly](guard.md#pilot-finding-the-reference-page-was-held),
  as is the quarantine of the HotSoS symposium's own CFP page during
  manuscript preparation.
- The invoice demonstration uses synthetic inputs and a simulated writer.
  It demonstrates the authorization mechanism, not a production email
  integration.
- Scan failures and oversized inputs fail closed to review, never to
  release — but coverage of very large HTML pages is a known limitation.
- Contextual interpretation (is this content steering the agent?) is an
  open research problem; deterministic pattern matching has a measured
  coverage ceiling.

## Verification

- Engine revision: see commit history; measurements pin exact revisions.
- Test suite: `uv run pytest -q` — 909 tests passing at the measurement
  baseline, including 18 public injection controls that must remain
  quarantined.
- The evaluation harness for the external measurements is public in
  [eval/browsesafe_modal.py](../eval/browsesafe_modal.py) and reproducible
  against the licensed training data.
