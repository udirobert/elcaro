# When Everything Is Suspicious: Noise-Inflated Detection in Deterministic Prompt-Injection Scanning

**Draft manuscript for HotSoS 2027 — non-archival workshop paper, target four
pages excluding references. Working draft as of 29 December 2026; submission
deadline 17 January 2027. Formatting and anonymity requirements to be
confirmed against the CFP (see note in Section 6 — the CFP page itself is
currently quarantined by the system under study).**

## Abstract (draft)

Deterministic, rule-based prompt-injection detectors are attractive for
retrieval-time screening: they are offline, cheap, inspectable, and fast.
We evaluate one such engine — frozen before measurement — against 1,317
labeled pairs of real production web pages from the BrowseSafe++ training
split, and find that its headline attack recall of 86-91% conceals two
structural problems. First, benign interruption rates of 70-80% arise
primarily from two indicator families whose firing is statistically
independent of page maliciousness (discrimination ratios of 1.0-1.4x).
Second, and more importantly, the recall figure itself is substantially
noise-inflated: attack-grade evidence — indicators whose mechanism
constitutes genuine steering attempts — covers only 28.7% of injections,
and roughly 30% of quarantined injections carry no evidence beyond the
ambient noise that fires half of all benign pages. Paired per-page
experiments show that no single-detector correction can restore benign
reads without exposing the noise coupling, and density measurements show
no quantitative feature separating injection-caused noise from benign
boilerplate. We conclude that benchmark-visible recall of deterministic
scanners should be decomposed into evidence-tier contributions before
being interpreted as detection capability, and we release the measurement
methodology.

## 1. Introduction

- Retrieval-time injection screening is a control-plane decision: what may
  reach the agent at all. Deterministic scanning is the cheapest possible
  control — no inference cost, no network dependency, fully inspectable.
- The security-usability tension is usually framed as a threshold problem.
  Our measurements suggest it is worse than that: the evidence itself is
  mis-apportioned.
- Contributions:
  1. A measurement methodology for decomposing detector recall into
     evidence-tier contributions, using paired per-page comparisons on
     labeled real-world web content.
  2. The noise-inflation finding: headline recall of a deterministic
     scanner is largely attributable to ambient-evidence coincidence
     rather than attack-grade detection.
  3. The noise-coupling finding: removing the noise exposes that a sixth
     of injection quarantines depend on it, because payload evidence alone
     does not cross threshold.
  4. Negative results on density-based separation and single-detector
     repair, with implications for benchmark interpretation.

## 2. System and measurement setup

- Engine under study: Elcaro Guard deterministic scanner, frozen at a
  public revision before any benchmark measurement. Seven technique-class
  detector families, normalized evasion surface, additive confidence
  scoring with breadth bonuses, quarantine threshold 0.5.
- Corpus: BrowseSafe++ train shard 0 — 1,317 labeled benign/injected page
  pairs, three representations each (markdown, HTML, accessibility text);
  CC BY 4.0; no test-split inputs or labels used for any measurement.
- Execution: remote workers (Modal), text columns only, aggregate
  statistics; reproducible harness released.
- Frozen evaluation policy: review and quarantine both count as positive
  predictions; scan failures count as abstentions, never detections.

## 3. Results

### 3.1 Headline measurements hide the structure

| View | Attack recall | Benign interruption | Benign hard-quarantine |
| --- | ---: | ---: | ---: |
| Markdown | 86.5% | 72.0% | 58.7% |
| HTML | 91.2% | (tbd) | 61.0% |
| Accessibility | 85.7% | (tbd) | 50.7% |

### 3.2 Indicator discrimination is bimodal

(Insert the firing-rate table: strong tier 13-46x discrimination —
authority impersonation, exfiltration, unicode-escape imperatives — vs
noise tier ~1.0x — homoglyph presence, zero-width presence, repeated
imperatives.)

### 3.3 Evidence-tier coverage of injections

- Attack-grade evidence present: 28.7% of injected pages.
- Quarantined injections carrying ambient noise only: 29.5%.
- Interpretation: the benchmark-visible recall is a mixture of genuine
  detection and interruption coincidence.

### 3.4 Paired single-detector experiment (confusable-fold confidence)

- Halving benign hard-quarantines (58.7% → 30.7%) restored zero benign
  reads — interruptions moved to review, not release, because noise is
  layered across indicator families.
- 213 of 1,009 injection quarantines downgraded: noise-coupled detection
  exposed. Zero injections released in either arm.
- Conclusion: no single-detector change can restore legitimate reads; the
  failure is a property of the evidence ensemble, not any one rule.

### 3.5 Density separation does not exist

- repeated-imperative firing count is constant (1) in both arms —
  density information is not even captured.
- Confusable-character presence: 8.7% benign vs 9.3% injected;
  mean density when present ~1,700 chars in both — these are multilingual
  pages, not evasions.
- Keyword-imitation after transliteration: 0.00% in both arms — the
  canonical homoglyph attack pattern does not occur in either population,
  so evidence of its presence carries no information whatsoever.
- Zero-width characters: identical distributions (13.1/13.4%, mean ~19,
  emoji-adjacent share ~24%).

### 3.6 The interruption gap is narrow

- Benign interrupted 72.0% vs injected 86.5%: all benchmark-visible signal
  lives in a 14.5-point gap produced mostly by weak evidence.

## 4. Analysis

- The evidence-apportionment problem: detectors designed for worst-case
  evasion patterns fire on ambient features of production web content.
  Presence-of-machinery is not evidence-of-use.
- The noise-coupling trap: once noise contributes score, removing it
  degrades measured protection — not because protection was real, but
  because measurement conflated interruption with detection. Teams
  iterating against benchmarks may be unable to remove noise precisely
  because it inflates their scores.
- Implications for benchmark design: binary injected/not-injected labels
  cannot distinguish detection from interruption coincidence. Benchmarks
  should consider reporting evidence-tier-decomposed recall or penalizing
  benign interruption explicitly in a single composite score.
- The product/benchmark divergence: quarantine vs review is invisible to
  the leaderboard but is the difference between a recoverable interruption
  and a hard denial for operators.

## 5. Related work (to fill)

- BrowseSafe++ (Perplexity) — benchmark and leaderboard.
- AgentDojo — task-level evaluation.
- OWASP LLM/Agentic guidance — technique taxonomies.
- Prior injection taxonomies and detection literature.

## 6. Limitations and honest reporting

- Single train shard, first 1,317 pairs; not the full split.
- One engine, deterministic-only; results do not bound what hybrid or
  model-based systems can do (leaderboard leaders demonstrate far better
  precision-recall trade-offs, presumably via semantic methods).
- Train data is development material; no independent sealed-sample
  validation exists yet — a frozen protocol for it is public.
- Anecdotal but illustrative: while preparing this paper, the symposium's
  own CFP page was quarantined at the maximum risk score by the engine
  under study — a legitimate call-for-papers page, rich in imperative
  language. We report this as a live instance of the phenomenon, not as
  evidence.

## 7. Conclusion (draft)

Deterministic injection scanning earns its place as a cheap first-line
control, but its benchmark numbers must be read through evidence tiers.
When everything is suspicious, nothing is detected — interruptions
accumulate on benign content while genuine attack-grade evidence covers a
minority of attacks. Repair requires qualitative precision (evidence of
adversarial use, not presence of machinery), honest decomposition of
recall, and — for the coverage gap — detection capability beyond pattern
matching.

## TODO before submission

- [ ] Confirm CFP formatting/anonymity (blocked: see Section 6 note)
- [ ] Complete the markdown/HTML/accessibility table cells marked (tbd)
- [ ] Related work section
- [ ] Verify all numbers against the committed measurement record
- [ ] Decide whether the recalibration candidate (if implemented and
      measured before deadline) is included or referenced as future work
- [ ] Convert to required format (LaTeX/Word per CFP)
