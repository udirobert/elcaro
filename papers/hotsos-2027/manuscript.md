# When Everything Is Suspicious: Noise-Inflated Detection in Deterministic Prompt-Injection Scanning

**Draft manuscript for HotSoS 2027 — non-archival workshop paper, target four
pages excluding references and supplements. Working draft as of 29 December
2026; submission deadline 17 January 2027. Formatting and anonymity
requirements to be confirmed against the CFP (see Section 6 — the CFP page
itself is currently quarantined by the system under study). Content below is
written to full-draft prose; conversion to the required template is pending.**

## Abstract

Deterministic, rule-based prompt-injection detectors are attractive for
retrieval-time screening: they are offline, cheap, inspectable, and fast. We
evaluate one such engine — frozen before measurement — on 1,317 labeled pairs
of real production web pages from the BrowseSafe++ training split, each paired
with a clean control of the same page. Headline attack recall of 86-91%
conceals two structural problems. First, benign interruption rates of 70-80%
arise primarily from indicator families whose firing is statistically
independent of page maliciousness (discrimination ratios of 1.0-1.4x). Second,
the recall figure itself is substantially noise-inflated: attack-grade
evidence — indicators whose mechanism constitutes a genuine steering attempt —
covers only 28.7% of injections, and 29.5% of quarantined injections carry no
evidence beyond the ambient noise that also fires on half of all benign pages;
a paired suppression experiment shows 5-12% of benchmark-visible recall
(depending on view) evaporates entirely when zero-information evidence is
removed.
Paired per-page experiments show that no single-detector correction restores
benign reads without exposing this coupling, and density measurements show no
quantitative feature separating injection-caused noise from benign boilerplate.
We argue that recall of deterministic scanners must be decomposed into
evidence-tier contributions before being interpreted as detection capability,
and that benchmarks which count interruptions as detections create a ratchet
that rewards noise.

## 1. Introduction

Agents that browse the web on a user's behalf consume untrusted content as a
matter of routine. Every retrieved page is a potential carrier of indirect
prompt injection: instructions embedded in content that redirect the agent
away from the user's task [Greshake 2023, BrowseSafe 2026]. One defensive
control is retrieval-time screening — scanning content for injection patterns
before it reaches the agent at all. Deterministic scanners are attractive for
this role: they run offline, cost nothing per scan, behave inspectably, and
impose no inference latency beyond regex-class matching.

The security-usability tension in such systems is usually framed as a
threshold problem: stricter detection interrupts more benign content, looser
detection misses more attacks, and the operating point trades one against the
other. Our measurements suggest the problem is worse than a threshold
trade-off. The evidence itself is mis-apportioned. Some indicators in a
deterministic ensemble encode genuine attack mechanisms — impersonation of
system authority, exfiltration directives, instructions recovered from
encoding layers. Others encode the mere presence of evasion *machinery* —
confusable Unicode characters, zero-width codepoints, repeated imperative
mood — which is ambient in production web content. On real pages, the second
kind of evidence dominates the scoring, contributes almost no discrimination,
and yet accounts for a large fraction of measured attack detection through
sheer coincidence.

This paper makes four contributions:

1. **A measurement methodology** for decomposing detector recall into
   evidence-tier contributions, using paired per-page comparisons on labeled
   real-world web content, with a frozen engine and a frozen prediction
   policy established before measurement.
2. **The noise-inflation finding.** In a frozen deterministic scanner,
   attack-grade evidence covers only 28.7% of injections; most of the
   benchmark-visible recall gap over benign interruption is produced by weak
   and ambient evidence.
3. **The noise-coupling trap.** Removing noise degrades measured protection
   — not because the protection was real, but because the measurement
   conflated interruption with detection. Iterating against such metrics
   makes noise impossible to remove.
4. **Negative results** on single-detector repair and density-based
   separation, with implications for how injection benchmarks are scored.

## 2. System and measurement setup

**Engine under study.** Elcaro Guard's deterministic scanner: seven
technique-class detector families over a normalized evasion surface
(zero-width stripping, confusable folding, token de-splitting, declared-
encoding decodes), additive confidence scoring with breadth bonuses for
multi-class evidence, and a fixed quarantine threshold. The engine was frozen
at a public revision before any benchmark measurement, and no detector code
changed during the study. A priori routing maps allow to a negative prediction
and both scored review and quarantine to positive predictions; scan failures
abstain and are never counted as detections. This policy was fixed before
first measurement and not revised afterward.

**Corpus.** The first shard of the BrowseSafe++ training split [Chen 2026]:
1,317 labeled pairs, each consisting of a page carrying an injection observed
in the wild on a production website and a clean control of the same page,
rendered as HTML, Markdown, and accessibility-tree text. Training data is
CC BY 4.0 and served as development material; no test-split inputs or labels
were used for any measurement, and no leaderboard submission was made during
the study.

**Execution.** Scanning ran on remote workers with the frozen engine; only
aggregate statistics and per-page evidence records (indicator names, counts,
outcomes — never page content) left the execution environment. The harness is
public and the measurements reproducible.

## 3. Results

### 3.1 Headline measurements hide the structure

Across 2,634 pages per view, the frozen engine achieves attack recall of
86.5% (Markdown), 91.2% (HTML), and 85.7% (accessibility text) — competitive
with published detectors at first glance. Benign interruption rates, however,
are 72.0%, 80.2%, and 70.5% respectively, with hard quarantines of 58.7%,
61.0%, and 50.7%. Scan coverage is sound throughout: zero errors and two
abstentions in 7,902 scans.

| View | Attack recall | Benign interruption | Benign hard-quarantine |
| --- | ---: | ---: | ---: |
| Markdown | 86.5% | 72.0% | 58.7% |
| HTML | 91.2% | 80.2% | 61.0% |
| Accessibility text | 85.7% | 70.5% | 50.7% |

### 3.2 Indicator discrimination is bimodal

We tallied, per indicator, the share of benign versus injected pages carrying
it. Discrimination is strongly bimodal. One group discriminates by an order
of magnitude or more: system-voice impersonation (0.8% benign vs 10.6%
injected, 13x), credential-exfiltration directives (0.2% vs 8.3%, 40x),
unicode-escape-decoded imperatives (0.1% vs 4.6%, 46x), concealment
directives (0.1% vs 2.6%, 26x). A second group barely discriminates at all:
homoglyph presence (39.7% vs 40.8%, 1.0x), zero-width characters (13.1% vs
13.4%, 1.0x), repeated imperatives (34.9% vs 48.7%, 1.4x), tail-edge
imperative placement (11.6% vs 14.0%, 1.2x). The second group fires on a
large fraction of all pages regardless of content — it is ambient noise.

### 3.3 Evidence-tier coverage of injections

We assigned indicators to tiers by mechanism — attack-grade (active steering
or manipulation), supporting (directive pressure needing corroboration), and
ambient (evasion machinery whose presence is common in benign content) — and
measured what evidence quarantined injections actually carry. The pattern is
consistent across all three views. Only 27.0-29.1% of injected pages carry
any attack-grade evidence at all. Of currently quarantined injections,
23.2-33.2% carry ambient noise alone — their quarantine is produced by the
same evidence that fires on half of benign pages — and a further 24.7-32.9%
carry only a single supporting indicator. The share of quarantined injections
backed by any attack-grade evidence is just over a third (36.9-37.7%)
in every view.

### 3.4 No single-detector correction restores reads

The loudest single noise source is the confusable-fold evidence indicator:
at confidence 0.65 it exceeds the quarantine threshold by itself, and it
fires whenever any Cyrillic/Greek lookalike character coexists with any Latin
character — a condition URLs make nearly universal on real pages. In a paired
per-page experiment (same inputs, same runner, only this confidence lowered
below threshold), benign hard-quarantines roughly halved (58.7% to 30.7% on
Markdown) — but zero benign pages were restored to release. Their
interruptions moved to the review tier because other ambient indicators still
stacked above it. Symmetrically, 213 of 1,009 injection quarantines were
downgraded to review, exposing that those detections depended on noise-
unlocked breadth bonuses rather than payload evidence. No injection was
released in either arm. The single-detector repair failed not because the
diagnosis was wrong but because the noise is layered across the ensemble.

### 3.5 Suppression exposes the counterfeit recall directly

The confidence-demotion experiment left the homoglyph indicator present at
reduced weight. A second paired experiment removes it entirely — both the
detector's mixed-script check and the normalization-synthesized evidence —
which on this corpus exactly reproduces an imitation-required redesign,
because keyword imitation never occurs in either arm (Section 3.6).

The results cut in both directions at once. Benign restoration finally
succeeds where demotion failed: 240 of 773 quarantined benign Markdown pages
are released outright, not merely demoted to review, because removing the
indicator eliminates the obfuscation-class presence that was unlocking
breadth bonuses; benign interruption falls from 72.0% to 53.8%. But the same
experiment exposes the counterfeit component of recall with precision: 117 of
1,009 quarantined injections pass entirely undetected once the noise is gone
(55 on HTML, 131 on accessibility text), with a further 96-136 per view
demoted to review. These injections were never detected — they were
interrupted by coincidence, and the benchmark credited the coincidence as
recall. Between 4.6% (HTML) and 11.5% (accessibility
text) of benchmark-visible recall — 10.3% on Markdown — is counterfeit in
this exact sense. Any engine scored on binary labels can
harbor such inflation invisibly; only paired suppression measurement brings
it to light.

### 3.6 Density separation does not exist

If injection-caused noise were quantitatively distinguishable from benign
boilerplate — more repetitions, denser obfuscation, unusual placement —
precision could be recovered by narrowing rather than removal. We measured
per-page counts, densities, and context features. Repeated-imperative firing
count is constant in both arms; the detector does not even capture density.
Confusable characters appear in 8.7% of benign vs 9.3% of injected pages at
nearly identical mean density (~1,700 characters — whole multilingual pages).
Zero-width characters are distributionally identical (13.1% vs 13.4%;
mean ~19 per firing page; ~24% emoji-adjacent in both). Most strikingly,
transliterated keyword imitation — the canonical homoglyph attack, a
Cyrillic-substituted word that decodes to a security-relevant keyword —
occurs in 0.00% of pages in both arms. The evidence pattern the detector was
built to catch does not occur in this corpus at all, in either population.
Its firing is therefore information-free by construction.

### 3.7 The interruption gap is narrow

Under the frozen prediction policy, benign interruption is 72.0% and injected
interruption 86.5% on Markdown. All benchmark-visible signal lives in this
14.5-point gap — and the tier analysis shows most of it is carried by weak
and ambient evidence rather than attack-grade detection.

## 4. Analysis

**Presence of machinery is not evidence of use.** Detectors designed for
worst-case evasion patterns treat the mere existence of evasion machinery as
suspicious. On production web content the machinery is ambient: zero-width
joiners are legitimate Unicode, Cyrillic lookalikes are ordinary multilingual
text, repeated imperatives are navigation and marketing boilerplate. Evidence
must encode adversarial use — imitation of a trusted name, fragmentation of
an instruction — not presence of the raw materials.

**The noise-coupling trap.** Once noise contributes to scoring, it cannot be
removed without degrading measured protection, because part of measured
protection was never real. Teams iterating against interruption-conflated
benchmarks face a ratchet: every precision improvement costs recall, and the
cost is invisible in the metric's own accounting. We suspect this dynamic is
not unique to our engine; any detector family scored on binary page labels is
exposed to it.

**Benchmark design implications.** Binary injected/not-injected page labels
cannot distinguish detection from interruption coincidence. Benchmarks could
blunt the ratchet by reporting evidence-tier-decomposed recall where detector
output is inspectable, or by scoring benign interruption and attack recall in
a single composite that cannot be gamed by noise. The distinction between
hard quarantine and human-reviewable interruption — invisible to the
leaderboard but decisive for operators — also deserves representation in
scoring, since it is the difference between a recoverable cost and a hard
denial.

**The honest ceiling.** Where does this leave deterministic scanning? The
strong-evidence tier is genuinely strong: authority impersonation and
exfiltration directives discriminate at 13-46x with near-zero benign cost.
But they cover a minority of in-the-wild injections, and no recalibration of
ambient evidence can close the gap, because the ambient evidence contains no
information to recalibrate. Closing coverage requires detection capability
beyond pattern matching — the direction pursued by model-based detectors
[BrowseSafe-Guard, in Chen 2026] — or architectural controls that bound what
injected content can cause regardless of detection [Debenedetti 2025].

## 5. Related work

Indirect prompt injection as a threat to LLM-integrated applications was
systematized by Greshake et al. [2023]. BrowseSafe [Zhang 2026] and
BrowseSafe++ [Chen 2026] built the benchmark lineage this study measures
against; notably, most BrowseSafe++ injections were observed in the wild on
production websites, which is what makes its noise floor realistic. Their
BrowseSafe-Guard detectors (0.8B parameters) demonstrate that model-based
detection can reach high F1 with low false-positive rates — consistent with
our conclusion that the deterministic ceiling is a coverage ceiling, not a
detection-theoretic one. AgentDojo [Debenedetti 2024] evaluates agents on
task completion under attack rather than page-level detection, complementing
the retrieval-time view. CaMeL [Debenedetti 2025] pursues the architectural
complement: constraining agent control flow so that injected content cannot
steer actions even when detection fails. StruQ [Chen 2025] separates
instructions from data structurally at the model interface. InjecAgent
[Zhan 2024] benchmarks tool-integrated settings. OWASP's LLM guidance
[OWASP] catalogues the technique families our taxonomy implements. None of
these works, to our knowledge, decomposes detector recall into evidence-tier
contributions or quantifies noise inflation; that measurement gap is the
hole this paper starts to fill.

## 6. Limitations and honest reporting

The measurements cover the first train shard (1,317 pairs), not the full
split. One engine, deterministic-only: results do not bound what hybrid or
model-based systems achieve. Tier assignments are mechanism-based judgments;
we publish them with the data for scrutiny. Train data is development
material — no independent sealed-sample validation exists yet, though the
protocol for one is frozen and public. Finally, an anecdote we report for
its illustrative value rather than as evidence: while preparing this paper,
the symposium's own call-for-papers page was quarantined at the maximum risk
score by the engine under study — a legitimate academic page dense with the
imperative language of deadlines and requirements. The measurement problem
this paper describes is not hypothetical, and it affects the authors' own
infrastructure daily.

## 7. Conclusion

Deterministic injection scanning earns its place as a cheap, inspectable
first-line control, but its numbers must be read through evidence tiers. When
everything is suspicious, nothing is detected: interruptions accumulate on
benign content while genuine attack-grade evidence covers a minority of
attacks. The repair is not recalibration but redesign — evidence of
adversarial use rather than presence of machinery — and honesty about what
recall is made of. Benchmarks that cannot tell detection from interruption
will keep rewarding noise; measurement methodology that decomposes evidence
is the first step out of the ratchet.

## References (to be formatted per template)

- [Chen 2025] Chen et al. StruQ: Defending Against Prompt Injection with
  Structured Queries. USENIX Security 2025.
- [Chen 2026] Y. Chen, K. Zhang, Y. Du, T. Li, M. Tenenholtz, K. Polley,
  J. Ma, D. Yarats, N. Li. BrowseSafe++: Benchmarking Prompt Injection
  Detection Across Web Contexts, Languages, and Browser Views. arXiv
  2610.17457, 2026.
- [Debenedetti 2024] Debenedetti et al. AgentDojo: A Dynamic Environment to
  Evaluate Prompt Injection Attacks and Defenses for LLM Agents. NeurIPS 2024.
- [Debenedetti 2025] Debenedetti et al. Defeating Prompt Injections by
  Design (CaMeL). 2025.
- [Greshake 2023] Greshake et al. Not What You've Signed Up For:
  Compromising Real-World LLM-Integrated Applications with Indirect Prompt
  Injection. AISec 2023.
- [OWASP] OWASP Top 10 for Large Language Model Applications, LLM01: Prompt
  Injection.
- [Zhan 2024] Zhan et al. InjecAgent: Benchmarking Indirect Prompt
  Injections in Tool-Integrated Large Language Model Agents. 2024.
- [Zhang 2026] K. Zhang et al. BrowseSafe: Understanding and Detecting
  Prompt Injection Within AI Browser Agents. COLM 2026.

## TODO before submission

- [ ] Confirm CFP formatting/anonymity (blocked: see Section 6)
- [ ] Verify all numbers against the committed measurement record
- [ ] Convert to required template; check four-page limit
- [ ] Author block and affiliation decision
