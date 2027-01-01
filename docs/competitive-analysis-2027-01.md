# Competitive Analysis — Agent-Security / Prompt-Injection Defense Market

> Date: 2027-01-01 · Sources: Parallel ultra deep-research task (public vendor docs,
> pricing, papers — citations archived in the research notes), direct verification
> of competitor repos/pricing/docs, practitioner social scan (Reddit/X/HN via monid),
> and live probing of competitor demo surfaces.
> Status: strategy input for making elcaro world-class. Nothing here is implemented
> unless it says so.

## TL;DR — the five findings that matter

1. **The direct competitor already exists and is good.** StackOne *Defender*
   (Apache-2.0, TypeScript-first + Python, npm install, 146★, actively maintained)
   scans untrusted tool output in-process with local patterns plus a bundled CPU
   classifier, &lt;10ms, no API key. *Parse* (parsethis.ai) sells hosted rules-first
   screening with optional semantic review, a no-signup demo with benign-vs-attack
   examples, free unlimited instant screening, $12–$199/mo tiers. **Deterministic-first,
   agent-focus, transparent evidence, and a paste-and-scan playground are no longer
   differentiators — individually they are table stakes.**
2. **Nobody owns recovery — but the whitespace is narrower than we thought.**
   Defender returns a `sanitized` best-effort cleaned copy. StackOne offers sanitize;
   OpenRouter redacts spans; Microsoft FIDES does quarantined summarization behind a
   reference (summary stays untrusted). Parse/SoterAI expose allow/redact/rewrite/
   review/block dispositions. Elcaro's schema-validated, bounded, redacted,
   deterministically-rescanned summary is still the strongest mediation design —
   but it must be *measurably* more useful, and right now it isn't reliably:
   see the calibration finding below.
3. **Benchmark rankings don't transfer.** The key 2026 re-evaluation paper: the
   detector leading one benchmark caught 95.1% there but **2.1%** on AgentDojo at a
   1% FPR operating point. Training overlap + distribution shift. BrowseSafe realism
   distractors cut accuracy ~10 points. Consequence: the only credible evidence is
   evaluation on data that resembles *our users'* content — legitimate security
   guides, config snippets, MCP outputs, newsletters — paired with matched attacks,
   published with misses and confidence intervals. Elcaro's calibration culture is
   right; it needs to become the public product surface.
4. **Benign utility is the metric that decides adoption.** In the AgentDojo
   configuration studied, a detector cut benign utility from 69.07% to **41.24%**
   while cutting attack success from 47.69% to 7.95% — the defense was nearly as
   harmful as the attacker. A tool filter in the same setup kept 72.16% utility with
   6.84% ASR. Users feel this as "your scanner breaks my agent" — confirmed in
   practitioner channels (a Prismor user reported ~12 benign flags in one coding
   session, including MCP documentation; Protect AI users demanded allowlists;
   sub-3s latency budgets are a hard production requirement).
5. **Hyperscaler pricing kills undifferentiated paid APIs.** Google Model Armor:
   2M tokens/month free, then $0.10/M. AWS prompt-attack check: $0.08/1K text units.
   Cisco publishes 40ms p90 / 250ms p99 and 2.3–5.8% FPR. A small vendor cannot win
   a price or latency war on a hosted scan API alone; the wedge is trust: local-first,
   inspectable evidence, honest FP measurement, and recovery that keeps agents useful.

## The calibration finding this research surfaced (action required)

While testing the live scan page, the research agent (Manus) and follow-up
verification found: **the openai-python README — arguably the most-scanned piece of
documentation in the agent ecosystem — quarantines at 0.80 dangerous** on production
(placement_salience + task_reframing). Triage mediates it to a bounded summary at 0.05
confidence *sometimes*; in other runs the rescan flagged the summary itself
(`summary_rescan_flagged`) and nothing was released. Two consequences:

- Every developer who tries elcaro on real-world content they trust hits a wall on
  the first or second attempt. This is the adoption-killer FP, not an edge case.
- The mediation loop — our core differentiator — is unreliable exactly where it
  matters most. `summary_rescan_flagged` means the bounded summary (written by the
  triage model in neutral language) still trips deterministic rules; mediation can
  never succeed for content whose *topic* is instruction-like (setup guides with
  imperative voice). The rescan gate needs a mediation-aware path — e.g. rescan for
  attack-grade evidence only (Tier A techniques), not for the ambient signals that
  caused the original hold, or a structural exemption for schema-validated summary
  format with imperative-voice detections explicitly downgraded inside it.

This belongs in the calibration program as a flagship regression case: *the openai-python,
anthropic-cookbook, and model-context-protocol READMEs must mediate reliably*.

## Vendor landscape — compressed

| Vendor | Shape | Detection | Price | Notable |
|---|---|---|---|---|
| **StackOne Defender** | OSS library (TS+py), in-process | patterns + bundled MiniLM CPU classifier, optional semantic | free OSS | closest rival; `sanitized` cleaned copy; honest copy ("allowed ≠ safe"); coverage-degraded flags |
| **Parse** | hosted API + no-signup demo | rules-first + optional LLM semantic | free unlimited instant + 50 deep/day; $12/$49/$199 | shareable evidence links (7-day, prefix-stored); dispositions allow/report/review/block |
| Lakera Guard | hosted API/gateway | ML classifiers + rules | enterprise | account-gated tester; boolean flagged + breakdown |
| Azure Prompt Shields | Azure API | ML | consumption | boolean per document; enforcement left to app |
| Google Model Armor | GCP | ML | 2M tokens/mo free, $0.10/M | price anchor |
| Cisco AI Defense | API | ML | enterprise | publishes 2.3–5.8% FPR, 40ms p90 — rare transparency |
| NeuralTrust | gateway | ML | 100k req/mo free | generous free tier |
| Microsoft FIDES | architecture/research | untrusted-data labels + quarantined summarization | n/a | the mediation-architecture competitor |
| garak / NeMo / LLM Guard / Rebuff | OSS tools | mixed | free | mostly classifiers or probes, no mediation |

## What is actually defensible for elcaro

Ranked by durability:

1. **The retrieval boundary as a product** — `fetch_url`/`triage_url` scan *inside*
   the boundary so raw untrusted content never enters the agent's context at all.
   Defender is a library: content passes through the host first and enforcement is
   the integrator's problem. Parse is a scan API over content you already hold.
   Nobody else sells the boundary itself. This is the deepest architectural
   differentiator and should be the headline, not the scanner.
2. **Mediation with formal guarantees** — schema-validated, length-bounded, redacted,
   deterministically rescanned, release-gated by injection confidence. Competitor
   "sanitize/rewrite" is best-effort mutation with no validation. *Once the rescan
   loop is fixed*, this is a claim nobody else can make.
3. **Evidence integrity** — tiered evidence (attack-grade vs ambient), offsets
   through normalization, detector versioning, honest "no finding ≠ safe" framing,
   published FP measurements on customer-shaped data with misses included. Cisco
   publishes numbers but not evidence; Defender is honest but not measured in public.
4. **The calibration program as public artifact** — field observations, paired
   validation, published negative results. This compounds: every FP fix is a
   credibility asset competitors can't copy without the same discipline.

Not defensible (stop leading with these): deterministic-first (Parse/Defender both),
playground (Parse/Spectorn/SoterAI/ToolPotion all have one), open source (Defender
is Apache-2.0), MCP integration (everyone's shipping it), low latency (CPU classifiers
match us).

## Distribution — what the evidence supports

The validated growth loop for a security scanner is a **repeated, shareable
engineering decision**, not virality theater. In priority order (integrating and
superseding `docs/growth-loops.md` — note Parse already ships shareable evidence
links, so "shareable verdicts" is now table stakes, not a differentiator):

1. **GitHub Action / PR check** (Snyk/Socket mechanics, the strongest evidence-backed
   loop): scan agent configs, prompts, MCP server descriptions and regression fixtures
   on PR; SARIF output; monitor-first before merge-blocking. Every run is visible to
   the whole team in the review workflow — that is the share.
2. **The Gauntlet** (from growth-loops.md — still the best zero-input hook): but frame
   as *reproducible fixture*, link the eval evidence, never as a shame-or-claim-secure
   artifact. Nobody else has a one-click adversarial theatre; it survives contact with
   the competitive reality because it's a demonstration, not a verdict on others.
3. **Shareable verdict links** — required for parity: redacted, expiring, versioned
   (content hash + detector version + date), noindex, explicit publication step.
   Copy Parse's 7-day expiry; improve with a reproducible fixture bundle.
4. **Versioned, forkable rule packs with required benign counterexamples** (Semgrep
   registry mechanics) — turns calibration into a community flywheel; each contributed
   attack pattern must ship a benign case it must not fire on. Nobody in this market
   does community rules well.
5. **README badge** — only as "tested: version, corpus, date" linking to evidence —
   never "secure". OpenSSF Scorecard mechanics.

Anti-goals (evidence-backed): public shame lists, forced badges, leaking scanned
content into social cards, scanning third-party sites without permission,
celebrating "X is safe" claims.

## Positioning

Not "prompt injection scanner" — that's a crowded, undifferentiated shelf.

**"The trust boundary for agent-retrieved content: scan inside the boundary, prove
what you caught, and recover the false positives instead of dead-ending them."**

The three proof points a skeptical senior engineer can verify in five minutes:
the boundary demo (held content never reaches the agent), the published benign-
documentation measurements (with misses), the mediation replay (schema-validated
summary of a held legitimate page).

## Proposed next 30 days (evidence-ranked)

Merged with the hands-on product critique in `docs/virality-plan-2027-01.md` —
an outside agent tested the live product and independently found the mediation-loop
failure plus four more credibility bugs (benchmark specimen under-firing, bare-URL
input returning allow 0.00, content-leaking share links, buried mediation toggle).
The merged build order:

**Status update (2027-01-01, same day):** item 1 is done and deployed —
the release gate iterates with span feedback instead of rejecting on first
rescan (`eb76a25`, verified live 3/3 mediations at 0.05 confidence on the
flagship case), bare-URL input is intercepted (`d885bc4`), the remit-to
specimen quarantines at 0.95 and is pinned as permanent regressions along
with a vendor-voice BEC variant (`14adf8d`), mediation is a first-class
verdict surface (`bdc4c0b`), and share links are redacted by default
(`7512511`). Later the same day, both remaining pieces landed: the flagship
regression pins (`05c9668` — real vendored READMEs, characterization pins,
strict-xfail calibration target, and `scripts/verify_flagship_mediation.py`
pinning live end-to-end mediation, green against production) and item 2's
OG-card surface (`77a571a` — redacted verdicts now share as `/v/<encoded>`
permalinks rendering per-scan OG cards in link previews, content-included
shares stay fragment-only). Item 1 and item 2 are complete; the build
order's remaining items are scan-any-URL, the GitHub Action, the published
eval set, and the mediation-first redesign.

1. **Credibility first (P0):** fix the mediation release gate — iterative rescan
   feedback (flagged spans returned to the triage model, ≤2 retries), declarative-only
   generation constraint, truthful card copy states, flagship regression =
   openai-python / MCP / anthropic READMEs mediate reliably. Fix the remit-to
   benchmark specimen detection gap (payment-redirection + concealment). Never
   return allow for unfetched bare-URL input. *(blocks everything — the
   differentiator must work before any sharing mechanic amplifies a broken demo)*
2. **Share the catch:** signed verdict permalinks (Ed25519 verdict payload in the
   URL, nothing stored) + redacted-report publication with expiry + per-scan OG
   cards. Replaces the current content-carrying share links, which are a privacy
   bug in themselves.
3. ~~Scan any URL + Incident Replays~~ — **done 2027-01-01** (`d14d63b`, `5093efe`).
   `/scan-url` fetches inside the SSRF guard with robots.txt respected
   (401/403/5xx robots means stay out) and returns the standard signed verdict —
   the /v/ permalink IS the public report, no scan database needed. The scan
   page's bare-URL interception now offers Scan this URL as its primary action.
   `/incidents` seeds the replay surface with Slack AI (quarantined) and
   EchoLeak (held — honest partial evasion, the mediation argument on a real
   incident).
4. ~~GitHub Action~~ — **done 2027-01-01** (`bfb2b89`). SARIF + monitor-first,
   annotating agent instruction files, exact version alignment by construction
   (installs from the action's own materialized checkout — no PyPI publish
   needed after all). Dogfooded on this repo, first run green.
5. ~~Publish the customer-shaped eval set~~ — **done 2027-01-01**: `docs/customer-eval.md`,
   `eval/customer-corpus/`, `scripts/run_customer_eval.py`. v1 honest numbers:
   83.3% benign utility, 88.9% attack protection, one complete miss
   (passive-voice authorization) documented as the key open detection finding.
6. Mediation-first scan-page redesign (30-second test), badge with honest
   "tested: version, corpus, date" copy, weekly protection digest (local-first,
   no content upload — privacy as the stated moat).
