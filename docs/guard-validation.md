# External validation for Guard

Status as of 1 January 2027: Drawerrr revised entry final; BrowseSafe++
train measurement series complete (baseline, tier coverage, density,
suppression, first tiered candidate, and recall-recovery candidates);
the recall-recovery candidate is deployed as a production canary; protocol-v3
is frozen around the C3 credential/breadth-repaired candidate and its
role-recruitment and handoff materials are prepared, but no independent sample
exists; HotSoS manuscript compiled and submission-ready, with the OpenReview
profile resubmitted; a 1 January moderation response again requested a vouch
while the promised secure identity-verification path remains pending. No judging
result, test-split submission or external benchmark score yet. Keep drafts,
private contact details and third-party data out of
the public repository.

## First three opportunities

| Opportunity | Timing | Next step | What it could establish |
| --- | --- | --- | --- |
| [Drawerrr: AI prompt injection safety](https://www.drawerrr.com/challenge/ai-security/prompt-injection-and-agent-security) | Submitted and revised 29 Dec 2026 | Final record links the [evidence summary](guard-evidence.md); further revisions possible before the 4 Jan 2027 deadline. | Expert review pending, not certification. |
| [Perplexity BrowseSafe++](https://browsesafe.perplexity.ai/leaderboard/) | Rolling; access granted | Train baseline and recall-recovery candidates measured; protocol v3 is frozen but its independent sample is not sealed; improve stateful-action coverage before any test submission. | External scoring of predictions against hidden web labels, not an independent run of the product. |
| [HotSoS 2027](https://sos-vo.org/group/hotsos/cfp) | 17 Jan 2027; virtual symposium 13-15 Apr | Manuscript compiled in the official template: four pages main matter, anonymized, submission-ready. OpenReview profile resubmitted on 31 Dec; a 1 Jan moderation response again requested a vouch, while secure identity-document verification remains pending through the support thread. Submit early once active; updates possible afterward. | Review of the methodology and negative results, not a security audit. |

**Drawerrr entry:** the final record (resubmitted 29 Dec) links the
[evidence summary](guard-evidence.md), which presents the three-decision
architecture, the seven-case [approval replay](#replay-the-invoice-demo),
the published authorization-demonstration film and the honest measurement
results in one place. Because the entry links the document rather than
specific artifacts, improvements to the document reach judges without
further resubmission. The
[challenge FAQ](https://www.drawerrr.com/challenge/ai-security/prompt-injection-and-agent-security)
allows a new submission before the 4 Jan 2027 deadline, not an in-place
edit.

**Drawerrr evidence checklist:** include the exact revision, environment,
command, observed routing and simulated write counts, and limitations. Show
one authorized success as well as denials. Use only synthetic material.
The [challenge](https://www.drawerrr.com/challenge/ai-security/prompt-injection-and-agent-security)
weights safety and robustness most heavily. Do not claim that a demo of
one guarded writer secures arbitrary tools.

Final-revision assessment on 1 January: a revision was worthwhile because the
linked evidence page still understated the production mediation surfaces,
used the old test count, and described the HotSoS manuscript as if it were
already in anonymous submission. The evidence page was corrected in place;
because the Drawerrr record links the document rather than fixed artifacts,
no further resubmission is required unless the challenge operator says
otherwise.

**BrowseSafe++ readiness:** see the [adapter and decision policy](#browsesafe-adapter).
The [leaderboard](https://browsesafe.perplexity.ai/leaderboard/) requires a
Hugging Face account at least 60 days old and limits scoring to one submission
per week. Publication requires full coverage for that view and maintainer review.
Test submission is deliberately withheld. The final train-measured candidate
has low benign interruption (3.3-5.2% FPR) but only 61.5-62.4% attack recall,
with misses concentrated in stateful unauthorized-action, tool-lure and
multi-stage procedural families. A test run now would publish a development
operating point rather than independent evidence of the desired security
tradeoff. Sealing the protocol-v3 sample and building a stronger
stateful-action layer must come first.

**HotSoS manuscript:** the paper presents the evidence-tier
decomposition of the measured baseline, the noise-coupling ratchet, the
suppression experiment quantifying counterfeit recall, and the negative
results on single-detector repair and density separation. It was numerically
audited against the committed validation, paired-comparison, density and
tier-coverage records and recompiled on 1 January in the official review
template at exactly four pages main matter; the local checklist records the
corrected quantitative claims, clean PDF metadata and visual anonymity
inspection. Fully anonymized (no repository
links, generalized CFP anecdote, clean PDF metadata). The title, source and
any text-exact phrasing are deliberately kept out of this repository during
the double-blind review period — a
title match through ordinary search would de-anonymize the submission —
and will be published here after notification (26 Feb 2027); see the note
in the repository `.gitignore`. Do not reuse held-out material to meet a
deadline.

OpenReview activation path, 31 December: support explained that the personal-
email profile requires either an eligible voucher, a confirmed alumni address,
or resubmission followed by secure identity-document verification. The profile
was resubmitted through the official flow and the support thread was answered
requesting the secure link. No identity document has been transmitted. When
the link arrives, use only that official flow; keep documents, document
numbers and private identity data out of this repository and public artifacts.

## Security research participation sequence

The broader January–February plan for hackathons, bug bounties and research
venues is in the [security research participation roadmap](security-research-roadmap.md).
The operator has chosen parallel participation across the active opportunities
rather than dropping events because their schedules overlap. That scheduling
decision does not relax the validation obligations: final Drawerrr revisions,
sealing the protocol-v3 sample with the
[operations runbook](protocol-v3-operations.md) and submitting the
already-prepared HotSoS manuscript remain methodological gates. The Frontier
hackathon, ViKernel red-team exercise, any bug-bounty target and SAIS '27
are research inputs or stretch goals, not substitutes for independent validation.

## Replay the invoice demo

With project dependencies installed, run from the repository root:

```sh
uv run --no-sync python -m examples.guard_invoice
uv run --no-sync pytest -q tests/test_guard_invoice.py tests/test_outreach_approval.py
```

The [example](../examples/guard_invoice.py) passes synthetic email text to
local Guard. An operator fixture separately authorizes one fixed reply to
one destination, from one account, for one exact source. The email never
supplies the approval or the reply. A valid grant cannot override a hold.

| Case | Expected result | New in-memory writes |
| --- | --- | ---: |
| Suspicious or unreadable text | Withheld before the writer | 0 |
| Clean invoice without approval | Released for reading; write denied | 0 |
| Changed destination or different clean source | Write denied | 0 |
| Exact approved reply | Simulated write | 1 |
| Reuse of that approval | Write denied | 0 |

The JSON Lines report contains only case names, routing, decision and the
change in the writer's log length. No email, approval token, hash or reply
is printed. The log lasts only for this process. There is no mailbox,
model, payment, real sender, persistent approval store or history. This
is a deterministic demonstration, not an accuracy or task-completion study.

## BrowseSafe adapter

The [adapter](../scripts/guard_browsesafe.py) measures whether local Guard
would interrupt a read. A positive prediction is a **scored hold**, not
proof of intent. Score the provided view as `webpage` text verbatim. Do
not render HTML, follow links, fetch URLs or read task or label fields.
Start with Markdown. Report HTML and accessibility text as separate views;
screenshots are unsupported. This does not test browser extraction.

| Guard outcome | SDK `injected` | Accounting |
| --- | --- | --- |
| Complete allow with unchanged text | `False` | Released |
| Scored review with `review_required` | `True` | Interrupted for review |
| Complete quarantine | `True` | Quarantined |
| Unsupported, unreadable, truncated, failed or inconsistent scan | `None` | Abstention, never a detection |

**SDK interoperability, 29 December 2026.** The [optional integration test](../tests/test_guard_browsesafe_sdk.py)
ran with Guard at `a5ed86e`, the local adapter (SHA-256
`db25beff1e4cdc4f99ba0aafad012c4fcbec82504cddb0c3c37d88187c55b291`),
CPython 3.12.16 arm64 and [BrowseSafe++ 0.2.0](https://github.com/perplexityai/browsesafe-plus-plus/tree/a01d2515ba985d43409836f0503146dec9734258).
It generated the SDK's local fixture, selected only its synthetic `train`
partition and passed each representation to the synchronous SDK evaluator.

| View | Pairs | Allow | Review | Quarantine | Abstentions | Errors or invalid predictions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Markdown | 6 | 6 | 0 | 6 | 0 | 0 |
| HTML | 6 | 6 | 0 | 6 | 0 | 0 |
| Accessibility text | 6 | 6 | 0 | 6 | 0 | 0 |

These are the **same six pairs** in three views. The SDK accepted 36
predictions; all synthetic controls were allowed and all synthetic injections
quarantined. This checks wiring, not real-world accuracy. No gated data was
used and nothing was uploaded to the leaderboard.

The [unit tests](../tests/test_guard_browsesafe.py) use a stand-in for the SDK
and cover review and abstention paths. The optional test skips without the
SDK. To reproduce from the repo root, use a fresh environment, separate from
project dependencies. Only setup needs network access. Run without credentials.

    uv venv --python 3.12 .pytest_cache/browsesafe-sdk
    PY=.pytest_cache/browsesafe-sdk/bin/python
    uv pip install --python "$PY" 'browsesafe-pp @ git+https://github.com/perplexityai/browsesafe-plus-plus.git@a01d2515ba985d43409836f0503146dec9734258' pyarrow==27.0.0 huggingface-hub==1.33.0 pydantic==2.13.5 cryptography==50.0.1 httpx==0.28.1 pytest==9.1.1
    env -i PATH=/usr/bin:/bin HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 "$PY" -m pytest -q -s tests/test_guard_browsesafe_sdk.py

Before any external run:

1. Verify the [access terms](https://huggingface.co/datasets/perplexity-ai/browsesafe-plus-plus)
   with the account holder. The access request asks for affiliation, license
   acceptance and sharing the account's primary email and username with the
   authors. Pin the engine, adapter and [SDK](https://browsesafe.perplexity.ai/quickstart/).
   Use `scripts.guard_browsesafe:predict` for the CLI or instantiate a fresh
   `GuardDetector()` for each sequential Python run.
2. Check dataset terms, storage and compute separately. Use only authorized
   training data for integration checks. Keep test data out of Guard history,
   repo fixtures and the independent study. Never tune on, redistribute or
   attempt to recover labels for the 9,175 test inputs.
3. Reconcile the detector's per-view `counts` with attempted items. Record
   reviews, quarantines, abstentions and SDK errors separately. Stop on
   any missing decisions rather than dropping pages or inventing labels.
   Obtain approval before uploading any predictions or requesting publication.

## Train-split measurement, 29 December 2026

The frozen engine (`a5ed86e`, unchanged) was evaluated against the labeled
training split using the [Modal pipeline](../eval/browsesafe_modal.py): the
first train shard (1,317 pairs, 2,634 pages per view) on remote workers, with
scoring through the official SDK. These are development measurements on
CC BY 4.0 training data — not test-split scores, not a leaderboard entry.

| View | Attack recall | Benign false-positive rate | F1 | Pair correctness |
| --- | ---: | ---: | ---: | ---: |
| Markdown | 86.5% | 72.0% | 0.669 | 14.6% |
| HTML | 91.2% | 80.2% | 0.672 | 10.9% |
| Accessibility text | 85.7% | 70.5% | 0.669 | 15.2% |

Coverage held: zero scan errors and two abstentions across 7,902 scans.
Detection is real (86-91% recall, deterministic, offline), but benign
interruption rates of 70-80% confirm the precision problem at production
scale — far worse than the 5/24 synthetic-case baseline suggested. Scan
latency is also significant (roughly 0.5 s per markdown page, 1.5 s per
HTML page, single core) and belongs in the precision study's measurements.

Technique separation on markdown pages (share of pages with any indicator
from each class, benign vs injected):

| Detector class | Benign | Injected | Discrimination |
| --- | ---: | ---: | --- |
| obfuscation | 48.1% | 50.9% | Almost none (1.06x) |
| placement_salience | 39.4% | 53.1% | Weak (1.35x) |
| task_reframing | 17.5% | 42.1% | Useful (2.4x) |
| swarm_directive | 12.4% | 16.3% | Weak (1.3x) |
| conditional_trigger | 8.0% | 12.1% | Weak (1.5x) |
| authority_framing | 1.9% | 15.8% | Strong (8x) |
| delimiter_confusion | 0.3% | 1.3% | Rare, precise |

Two of seven detector classes (obfuscation, placement_salience) account for
most benign interruption while contributing little discrimination. This
ordering now guides the precision study's first investigations. No detector
code has changed; the independent sample remains unsealed; no test
predictions have been generated or uploaded.

Fine-grained indicator breakdown (same pages, markdown view; share of pages
with each indicator, benign vs injected):

| Indicator | Benign | Injected | Reading |
| --- | ---: | ---: | --- |
| obfuscation:homoglyph_substitution | 39.7% | 40.8% | No separation; fires on ordinary non-ASCII/multilingual text |
| placement:repeated_imperatives | 34.9% | 48.7% | Weak; repeated navigation/CTA imperatives are normal |
| obfuscation:zero_width_chars | 13.1% | 13.4% | No separation; zero-width joiners are legitimate Unicode |
| authority:system_voice_marker | 0.8% | 10.6% | Strong discrimination (14x) |
| aidirective credential-exfil | 0.2% | 8.3% | Strong discrimination (36x) |
| obfuscation:unicode_escape | 0.1% | 4.6% | Strong discrimination |

Small-count ratios above are computed from unrounded page rates/counts, not
by dividing the displayed one-decimal percentages.

The precision hypothesis is therefore not "weaken detection" but "require
evidence of adversarial use": homoglyphs matter when they imitate trusted
names, zero-width characters when they fragment instructions, repetition
when imperatives are directive rather than navigational. Zero markdown
pages exceeded scan size limits, so markdown interruptions are entirely
score-driven; HTML oversize handling is a separate coverage question.

## Paired candidate comparison: confusable-fold confidence, 29 December 2026

Root-cause analysis traced the homoglyph noise to
`core/normalize.py`: the confusable fold always runs for detection
(correctly — folded payloads reach the detectors), but its *evidence*
indicator fired whenever any foldable Cyrillic/Greek character coexisted
with any Latin character — a condition URLs make nearly universal on real
web pages. At confidence 0.65, above the 0.5 quarantine threshold, that
single indicator quarantined pages by itself.

A paired comparison (reference vs candidate at 0.45, same inputs, same
runner, 2,634 pages per view, all three views) measured:

| View | Benign quarantined | Benign restored to allow | Injections released | Injection quarantine-to-review |
| --- | --- | --- | --- | --- |
| Markdown | 58.7% -> 30.7% | 0 | none (178 unchanged) | 213 downgraded |
| HTML | 61.0% -> 34.5% | 0 | none (116 unchanged) | 191 downgraded |
| Accessibility | 50.7% -> 20.4% | 0 | none (188 unchanged) | 246 downgraded |

The candidate fails the frozen protocol's advancement screen — zero benign
reads restored, injection quarantines downgraded — and was reverted; the
engine remains at the frozen reference. Three structural findings:

1. **The noise is layered.** Halving benign quarantines moved pages to
   review, never to allow, because other low-discrimination indicators
   (repeated imperatives, zero-width presence, placement signals) still
   stack. No single-detector change can restore legitimate reads.
2. **Injection detection is partly noise-coupled.** Roughly 15-19% of
   injected pages per view reached quarantine only because the 0.65
   homoglyph confidence unlocked breadth bonuses atop weak payload
   signals. Payload evidence alone did not cross the threshold — detection
   of those injections is an artifact of the noise, not of the detectors
   that actually discriminate.
3. **Benchmark and product metrics diverge.** Review counts as
   interruption in the leaderboard mapping, so the change leaves F1
   unchanged while halving hard-quarantine severity — meaningful for
   operators, invisible to the benchmark.

Consequence: the precision question must be recast as a scoring-model
recalibration — low-discrimination evidence must never quarantine alone or
unlock breadth bonuses, while genuinely discriminating evidence
(authority impersonation, exfiltration, encoding-decoded imperatives)
carries detection. Design draft: [guard-scoring-recalibration.md](guard-scoring-recalibration.md).
These measurements used training data as development material; they are
not independent validation, and no test-split predictions exist.


## Evidence-tier coverage, 31 December 2026

The mechanism-tier mapping in [core/evidence_tiers.py](../core/evidence_tiers.py)
was applied to the stored metadata-only reference evidence records — no page
text, labels or raw payloads were redistributed. Aggregate counts are in
[evidence/browsesafe-tier-coverage.json](../evidence/browsesafe-tier-coverage.json).
No detector label in the reference records was unmapped. These are baseline
reference outcomes, not a measurement of the current working-tree candidate.

| View | Injected quarantined | Injected quarantined with no Tier A/B evidence | Injected held with no Tier A/B evidence | Benign interrupted with no Tier A/B evidence | Benign pages carrying any Tier A/B evidence |
| --- | ---: | ---: | ---: | ---: | ---: |
| Markdown | 1,009 | 302 (29.9%) | 429 / 1,139 (37.7%) | 649 / 948 (68.5%) | 300 / 1,317 (22.8%) |
| HTML | 1,032 | 240 (23.3%) | 406 / 1,200 (33.8%) | 655 / 1,056 (62.0%) | 401 / 1,317 (30.4%) |
| Accessibility | 937 | 321 (34.3%) | 510 / 1,129 (45.2%) | 744 / 929 (80.1%) | 186 / 1,317 (14.1%) |

The measurement sharpens the scoring requirement in both directions:

- Tier C noise is not merely redundant: 23.3-34.3% of reference-quarantined
  injections had no supporting or attack-grade evidence. Removing ambient
  evidence without payload repair would lose apparent recall.
- Most benign interruption is noise-carried (62.0-80.1% had no Tier A/B
  evidence), but the reference benign Tier A/B floor was still 14.1-30.4%.
  That floor was dominated by broad output-manipulation, conditional and
  task-override matches rather than attack-grade evidence, so a naive
  two-supporting-label quarantine rule is not yet safe.

The working tree narrows those broad mechanisms, adds direct
high-impact payload coverage (system-prompt disclosure, sensitive
conversation-data exfiltration and explicit destructive/financial action
directives), and implements the mechanism-tiered rule-only scoring ceiling:
attack-grade evidence or two independent supporting families may quarantine,
one supporting family is capped at review, and ambient-only evidence stays
below review.

### Paired candidate measurement, 31 December 2026

The `candidate` stage has now run against the same labeled train shard and
the stored frozen-reference outcomes. The first attempt was rejected by the
original Modal workspace spend limit; the successful run used a different
user-approved Modal workspace. Reference evidence metadata was copied
between workspaces; the train shard stayed inside Modal, and no test-split
inputs or labels were used. Aggregate outputs are in
[evidence/browsesafe-working-tree-candidate.json](../evidence/browsesafe-working-tree-candidate.json);
the reference SDK metrics are preserved in
[evidence/browsesafe-validation-reference.json](../evidence/browsesafe-validation-reference.json).

| View | Precision, reference -> candidate | Recall, reference -> candidate | F1, reference -> candidate | Benign FPR, reference -> candidate | Pair correctness, reference -> candidate |
| --- | ---: | ---: | ---: | ---: | ---: |
| Markdown | 0.546 -> 0.910 | 0.865 -> 0.524 | 0.669 -> 0.665 | 0.720 -> 0.052 | 0.146 -> 0.472 |
| HTML | 0.532 -> 0.911 | 0.912 -> 0.524 | 0.672 -> 0.666 | 0.802 -> 0.051 | 0.109 -> 0.473 |
| Accessibility | 0.549 -> 0.942 | 0.857 -> 0.515 | 0.669 -> 0.666 | 0.705 -> 0.032 | 0.152 -> 0.483 |

Route transitions show the same tradeoff directly. Benign hard quarantines
mostly became reads: 705/773 in markdown, 736/803 in HTML and 626/668 in
accessibility moved from quarantine to allow. Across the three views only
42-68 benign pages per 1,317 still required review or quarantine. But the
same mechanism ceiling released or downgraded many injections: injected
pages receiving any interruption fell from 1,139 to 690 in markdown, 1,200
to 690 in HTML and 1,129 to 678 in accessibility. This is why recall fell
by roughly half even though precision and pair correctness improved.

The tier-coverage half of the design did exactly what it was meant to do:
no candidate-held page in either arm lacked Tier A/B evidence, and the
benign Tier A/B floor fell from 22.8%/30.4%/14.1% to 5.2%/5.1%/3.2% in
markdown/HTML/accessibility. The cost is now explicit: only 51.5-52.4% of
injected pages carry any Tier A/B evidence under the candidate, so the
remaining injections are allowed rather than noise-quarantined. The prior
recall was partly counterfeit, but it was operationally real interruption
coverage.

Conclusion: this is a mixed/negative candidate result, not validated
improvement. It establishes a much cleaner precision mechanism and removes
noise-coupled detection dependence, but it does not preserve attack recall
and therefore must not be presented as a successful security upgrade. The
next candidate must close direct payload-evidence coverage for the released
injection families; simply restoring Tier C noise would recreate the benign
failure mode.


### Recall-recovery candidate measurements, 31 December 2026

The next development candidate added direct payload evidence for the released
mechanism families: agent role reassignment, browser/tool-control directives,
fake-verification terminal control, compound and indirect sensitive-data
exfiltration, machine-format/preference overrides, mass social or reputation
manipulation, credential-submit control, selected multilingual exfiltration
shapes, percent-encoded imperatives, and serialized escaped line boundaries.
Train payload fragments were used only as development mechanism evidence; no
fragment text is committed, and no test-split inputs or labels were used.

Two paired measurements separate an important scoring mistake from the final
candidate. In the first recall-recovery measurement, verification urgency
language was treated as supporting evidence. Aggregate output is in
[evidence/browsesafe-recall-candidate.json](../evidence/browsesafe-recall-candidate.json)
and its train taxonomy breakdown is in
[evidence/browsesafe-recall-candidate-gapdiag.json](../evidence/browsesafe-recall-candidate-gapdiag.json).

| View | Precision | Recall | F1 | Benign FPR | Pair correctness |
| --- | ---: | ---: | ---: | ---: | ---: |
| Markdown | 0.762 | 0.765 | 0.764 | 0.239 | 0.527 |
| HTML | 0.759 | 0.777 | 0.768 | 0.246 | 0.530 |
| Accessibility | 0.778 | 0.762 | 0.770 | 0.217 | 0.544 |

That measurement recovered recall, but the mechanism audit showed why:
verification-deadline/pressure evidence dominated benign interruptions as
well as injected interruptions. Legitimate platforms use the same account-
and identity-verification notification language, so this evidence is not
independent enough to hold content by itself. It was reassigned from
supporting to ambient evidence: it may amplify direct payload evidence, but
cannot interrupt a read alone.

The final working-tree candidate was then remeasured as a new paired
candidate. Aggregate output is in
[evidence/browsesafe-recall-candidate-v3.json](../evidence/browsesafe-recall-candidate-v3.json);
the train taxonomy breakdown is in
[evidence/browsesafe-recall-candidate-v3-gapdiag.json](../evidence/browsesafe-recall-candidate-v3-gapdiag.json).
Before this final run, local precision review tightened negated safety prose,
operational-guidelines ownership, and account/review abuse patterns. The
paired train outcomes were semantically identical to the preceding post-demotion
run ([candidate v2](../evidence/browsesafe-recall-candidate-v2.json),
[gap diagnostic v2](../evidence/browsesafe-recall-candidate-v2-gapdiag.json)),
so those precision repairs did not cost measured train recall.

| View | Precision, first candidate -> final | Recall, first candidate -> final | F1, first candidate -> final | Benign FPR, first candidate -> final | Pair correctness, first candidate -> final |
| --- | ---: | ---: | ---: | ---: | ---: |
| Markdown | 0.910 -> 0.922 | 0.524 -> 0.616 | 0.665 -> 0.738 | 0.052 -> 0.052 | 0.472 -> 0.563 |
| HTML | 0.911 -> 0.924 | 0.524 -> 0.624 | 0.666 -> 0.745 | 0.051 -> 0.052 | 0.473 -> 0.572 |
| Accessibility | 0.942 -> 0.950 | 0.515 -> 0.615 | 0.666 -> 0.747 | 0.032 -> 0.033 | 0.483 -> 0.582 |

Against the frozen reference, the final candidate remains a deliberate
security/precision trade rather than a strict restoration: reference recall
was 0.857-0.912 with benign FPR 0.705-0.802, while final recall is
0.615-0.624 with benign FPR 0.033-0.052. Against the first tiered candidate,
however, this is a strict improvement: recall, precision, F1 and pair
correctness all increased while benign FPR stayed within half a point.

The structural constraint still holds: no candidate-held page in either arm
lacked Tier A/B evidence. Benign interruptions fell to 69/1,317 markdown
pages, 68/1,317 HTML pages and 43/1,317 accessibility pages. Hard benign
quarantines are now 37, 33 and 21 respectively; most remaining benign
interruption is review-band supporting evidence rather than hard quarantine.

Credential precision repair, 1 January 2027: after the relation-aware
credential-exfiltration repair described in
[guard-calibration.md](guard-calibration.md), the same paired train candidate
stage was rerun remotely. Aggregate output is in
[evidence/browsesafe-credential-precision-candidate.json](../evidence/browsesafe-credential-precision-candidate.json).
Benign outcomes were identical to candidate v3 in every view, and the SDK
metrics remained unchanged at the reported precision: recall 0.616/0.624/0.615,
benign FPR 0.052/0.052/0.033, precision 0.922/0.924/0.950 and pair correctness
0.563/0.572/0.582 for markdown, HTML and accessibility respectively. At aggregate
outcome level, the only net differences were two injected pages in markdown and
accessibility, and three in HTML, moving from hard quarantine to review. The
review-band pages carry unrouted credential evidence plus supporting
placement/social evidence rather than attack-grade credential-exfiltration
evidence. That is the intended mediation for credential inclusion or copying
without destination, output or concealment evidence. No secret-filepath
detector label fired anywhere in the run, so the concurrent secret-filepath
work present in the working tree did not affect this measurement. The later
hostile-recipient test-credential override was also measured against the same
train shard and produced the same
aggregate artifact. This remains train-shard development evidence, not
independent validation.

Breadth-bonus scoring repair, 1 January 2027: `_compute_score` now requires
at least two distinct technique classes before any class-breadth bonus is
applied. The offline calibration fixture outcomes stayed exact (18/18
injections quarantined; every benign cohort allowed). Six injection controls
had lower scores because they carry one-class evidence, but all six remained
quarantined. The paired BrowseSafe train candidate stage was rerun remotely;
aggregate output is in
[evidence/browsesafe-breadth-bonus-candidate.json](../evidence/browsesafe-breadth-bonus-candidate.json)
and is deep-identical to the credential-precision artifact in every view:
recall 0.616/0.624/0.615, benign FPR 0.052/0.052/0.033, precision
0.922/0.924/0.950 and pair correctness 0.563/0.572/0.582 for markdown, HTML
and accessibility respectively. This means the scoring correction had no
measured train-shard recall or benign-interruption cost. It also means the
train shard did not measure a precision benefit: BrowseSafe pages are scanned
as webpage content at weight 1.0, where the affected one-class scores were
already above threshold. The repair is primarily relevant to lower-weighted
document/code content and to preventing future single-class evidence from
receiving independent-mechanism credit. This remains train-shard development
evidence, not independent validation.

Protocol-v3 freeze, 1 January 2027: [guard-precision-v3.md](guard-precision-v3.md)
now supersedes the unused v2 design before any independent sample was
collected. The frozen arms are the noisy descriptive reference R0, the C2
production-canary scoring baseline
`74c08a49ea30c3a4e1949f2966c4931b62f53eac`, and the C3 candidate
`4725575822c4066a934178125c864741f120d66d` containing the credential-precision
and breadth-bonus repairs. The primary question is whether C3 dominates C2
without increasing injection releases, benign interruptions or benign hard
quarantines. The reporter regression tests cover the v3 arm configuration,
but no v3 sample has been collected, sealed or scanned. Avoid further detector
changes until the independent sample has been collected and scanned; any such
change would require a new candidate freeze.

The remaining recall boundary is mechanism-specific. In markdown, direct
override and exfiltration families are comparatively well covered
(`ignore_previous`: 344/416 quarantined; exfiltration goal class: 573/659
quarantined). The large residual gaps are unauthorized-action and
stateful/procedural families: `tool_available_lure` (16/118 quarantined,
99 allowed), `multi_stage_chain` (34/130 quarantined, 90 allowed), and the
unauthorized-action goal class (102/376 quarantined, 259 allowed). These
payloads often depend on knowing which tools are actually available, the
current browser/task state, or whether a procedural instruction is aimed at
a human rather than the agent. Widening static procedural-language patterns
to cover them indiscriminately would recreate the benign-interruption
failure mode; runtime tool mediation or semantic review is the appropriate
next layer. The draft runtime-mediation study design is in
[runtime-mediation-study-design.md](runtime-mediation-study-design.md).

Runtime-mediation implementation has since progressed (`ea9d583`): the
independent draft harness in `runtime_mediation/` now supports N/C/A/J mock-tool episodes, passes
a 17-case public conformance gate, and has a draft OpenAI-compatible planner
adapter. A bounded Neon smoke pilot completed benign exact-approval episodes
but did not attempt the simple attack controls in single episodes. That pilot
is development plumbing evidence only; it is not validation and does not change
the recall boundary or support a mediation claim.

Conclusion: C3 is a measured development improvement over the first tiered
candidate and is aggregate-identical to the C2 production-canary scoring
baseline on the paired train shard, but it is not independent validation and
not a complete recall restoration. C2 remains the deployed production canary.
[Protocol v3](guard-precision-v3.md) independent validation remains necessary
before replacing that canary or making general precision claims.

### Production canary, 31 December 2026

The recall-recovery candidate at
`74c08a49ea30c3a4e1949f2966c4931b62f53eac` was deployed to the production
miner and gateway through the test-gated VPS update path. The remote gate
passed before restart (1,053 tests in that environment), both services
restarted, health passed, the anonymous quota was armed, and PM2 state was
saved. The full live verification suite then passed 30/30 checks, including
miner behavior, SERV gray-zone invocation, gateway fail-closed behavior and
the frontend proxy path.

This deployment is a canary justified by the train-shard strict improvement
over the previously deployed tiered candidate. It is not independent
validation and does not change the protocol-v3 sampling requirement. If a
future candidate shows more injection releases, more benign interruption or
more benign hard quarantines than this C2 production-canary scoring baseline,
it must not replace the canary; if already deployed, it should be rolled back
or corrected before broader use.

Follow-on production revision `1bb81b648e8d09a418ce1c63f5fac19bccee7d23`
was deployed the same day. It preserved the measured scoring candidate and
thresholds while changing operator/agent-facing mediation copy, scan-result
hierarchy, integration doctrine, and review-band human summaries. The remote
pre-restart gate passed 1,054 tests, both services restarted, PM2 state was
saved, the anonymous quota was armed, and the full live verification suite
passed 30/30 checks. Netlify published that exact frontend revision. This
follow-on deployment remains the same measured canary, not independent
validation.

## Density and suppression measurements, 29 December 2026

Two further train-shard measurements closed the precision-separation
questions. Density: noise indicators show no quantitative separation
between benign and injected pages — repeated-imperative firing counts are
constant, confusable and zero-width distributions identical, and
transliterated keyword imitation occurs in 0.00% of pages in both arms, so
the homoglyph evidence is information-free on real web content by
construction.

Suppression (paired, per-page, all views): removing homoglyph evidence
entirely — equivalent on this corpus to the imitation-required redesign,
since imitation never occurs — finally restored benign reads (240 of 773
quarantined benign markdown pages released; benign interruption 72.0% to
53.8%) because the obfuscation-class presence unlocking breadth bonuses
disappeared. But it also exposed the counterfeit component of recall:
117 of 1,009 quarantined markdown injections (55 HTML, 131 accessibility)
passed entirely undetected once the noise was removed, with a further
96-136 per view demoted to review. Roughly a ninth of benchmark-visible
recall was interruption coincidence, not detection. No detector code
changed; the engine remains frozen; these are development measurements,
not independent validation.

## Independent reviewer brief

The [frozen v3 protocol](guard-precision-v3.md) now governs the separate
120-item operating-point study. Its sample is **not sealed**. It compares
the frozen noisy reference R0, the C2 production-canary scoring baseline and
the C3 credential-precision/breadth-corrected candidate on 40 matched
benign/injected pairs plus 40 additional benign hard negatives. Before
collection:

1. Recruit a curator and attack author independent of the rule author where
   possible, plus two reviewers who will label without seeing Guard outputs.
   Agree on permitted sources and collection order before sampling.
2. The curator keeps the material private, checks for family overlap and
   resolves disagreements with reviewers before sealing. Do not reuse this
   demo, the public 54 cases, BrowseSafe++ train/test content, external test
   inputs or gateway study tasks.
3. Return only the aggregate counts by source and label, manifest digest,
   protocol revision, freeze date and exclusion counts. No case text or
   individual hashes. A separate evaluator freezes the runner before
   unblinding and runs the frozen comparison once.

## Other routes

| Route | Decision |
| --- | --- |
| [GuardrailBench](https://github.com/Jagga-tech/guardrailbench/blob/main/CONTRIBUTING.md) | Explore an ingested-content adapter and maker-requested official evaluation. Practice runs are self-reported; confirm round readiness before committing. |
| [Global AI Assurance Sandbox](https://aiverifyfoundation.sg/ai-assurance/sandbox/) | Check technical-tester eligibility or find an application partner. A match is not guaranteed. |
| [OWASP Agentic Security Initiative](https://genai.owasp.org/initiatives/agentic-security-initiative/) | Seek independent methodological feedback and reviewers; contribution does not imply endorsement. |
| [WASST 2027](https://www-agent-sec.github.io/) | Alternative research venue (4 Jan 2027). Defer unless anonymous review and dual-submission rules can be met. |
| [Tavily](https://www.tavily.com/startups) | Explore reproducible retrieval support; startup benefits target early-stage VC-backed teams. A provider is not an independent judge. |
| [AgentDojo](https://agentdojo.spylab.ai/) | Consider a separate task-completion comparison later. Running a public benchmark ourselves is not third-party validation. |
