# Security research participation roadmap

Status as of 1 January 2027. This is the public operating plan for external
security research, hackathons, bug bounties and validation venues. The operator
has chosen parallel participation across the active January-February
opportunities where eligible, rather than dropping events because their
schedules overlap. That decision does not change the frozen
[protocol-v3 independent operating-point study](guard-precision-v3.md), and it
is not a blanket commitment to every future program.

## Product thesis under test

Elcaro's strongest research contribution is not another prompt-injection
classifier. It is **measured mediation for tool-using agents**:

1. route untrusted content before reasoning (`allow` / `review` / `quarantine`);
2. treat that routing as evidence, never as downstream action authorization;
3. mediate consequential actions separately at the exact tool-call boundary;
4. measure attack failure, benign utility, false refusals, review burden and
   approval burden together.

Runtime action mediation is an active research area, not a novel category
Elcaro can claim alone. Adjacent systems and benchmarks already examine
tool-call kernels, action auditors and two-layer defenses. Recent public work
specifically covers approval-binding attacks, name-keyed stale tool authority,
false-refusal measurement and MCP tool rug pulls. Exact-action approval alone
is therefore not a sufficient novelty claim. The contribution to prove is
comparative and operational: provenance-aware mediation, calibrated operator
review, exact-action approval semantics, unified audit evidence, and honest
security/utility measurement in a working open system.

## Sequencing constraints

The next month has several hard dependencies:

1. **Do not weaken the validation boundary.** The production canary remains a
   train-split-informed deployment, not independent validation. Protocol v3 is
   frozen, but its sample is not sealed.
2. **Drawerrr first.** The existing Drawerrr entry can be revised until 4
   January 2027. Do not displace that deadline.
3. **Run HotSoS and Frontier in parallel.** The HotSoS manuscript is
   submission-ready but still blocked on OpenReview profile activation; its
   deadline is 17 January, the same weekend as Frontier. The operator has
   chosen not to drop either commitment because of the collision. Maintain
   both workstreams explicitly: finish the OpenReview identity-verification
   path as soon as support provides it, submit HotSoS as early as activation
   allows, and use the remaining event window for Frontier.
4. **No overlapping submissions.** A SAIS paper must not substantially overlap
   the HotSoS manuscript or violate either venue's dual-submission rules.
5. **No hackathon pre-build.** Frontier requires the submitted project to be
   built during the 48-hour event. Design and validation work may be prepared;
   implementation of the hackathon artifact may not.

## Priority order

### 1. Seal the protocol-v3 independent sample

This remains the methodological prerequisite for stronger detector
operating-point claims. Before any broad detector claim:

- recruit the curator, attack author and reviewers specified by protocol v3;
- collect the 120 items without running any engine on candidates;
- seal the manifest digest before unblinding;
- freeze the runner and scan once under the frozen arms using the
  [protocol-v3 operations runbook](protocol-v3-operations.md);
- use the [role-recruitment and handoff materials](protocol-v3-recruitment.md)
  to document acceptance, independence and accidental-exposure boundaries
  before any collection;
- publish only the permitted aggregate outcomes.

A hackathon prototype or bug-bounty case study must not be presented as a
substitute for this study.

### 2. Complete OpenReview identity verification and submit HotSoS

OpenReview did not activate the submitter profile automatically because it
has no confirmed institutional email. Support offered three paths: a vouch
from an eligible former advisor or colleague, a confirmed alumni email, or
profile resubmission followed by secure identity-document verification. The
document-verification path was selected.

Status as of 1 January:

- the profile was resubmitted through the official activation flow and
  OpenReview initially reported that it was in the moderation queue;
- the resubmission corrected public institutional/history details and updated
  the public profile links;
- a reply was sent on the existing support thread requesting the secure
  document-verification link;
- a 1 January moderation response again requested a vouch rather than
  activating the profile, so the document-verification path remains
  unresolved;
- OpenReview support responses are delayed through 4 January;
- no identity document has been sent by email or uploaded yet.

The operator has chosen to wait for OpenReview support rather than send
another message during the holiday support delay. Do not send further email
unless the operator approves it. If activation remains blocked after support
resumes, the options are a concise follow-up in the existing thread or a
public homepage that visibly displays the operator's name, email and career
details; the latter requires explicit consent because it publishes personal
contact information. When OpenReview provides the secure link, follow only
that official flow and verify exactly what document or liveness step it
requests. Do not place identity documents, document numbers, selfies or
private contact details in this repository, issue trackers, chat logs or
public validation artifacts. Once activation clears, submit the prepared
HotSoS manuscript promptly; the deadline is 17 January.

### 3. Frontier Security Hackathon 2027 — registered parallel entry

- **Event:** [Frontier Security Hackathon 2027](https://luma.com/jdrcdows)
- **Format:** online, 48 hours, solo or teams of up to four
- **Dates:** 15–17 January 2027; confirm the exact kickoff/submission times in
  the organizer's kickoff materials because the public page displays multiple
  timezone conventions
- **Tracks:** Break, Defend, Agents for security, Agent supply chain
- **Judging:** impact/effectiveness 40%, technical depth 30%, code quality and
  docs 20%, originality 10%
- **Rules constraint:** build during the 48 hours. Open-source libraries,
  frameworks and APIs are allowed; submitting an existing project or adding to
  one is not. Offensive work is limited to the participant's own code or
  in-scope submissions.
- **Status:** **registered** through Luma on 31 December. The
  dependency-rule question below was sent to the host through Luma the same
  day; answer pending.

The suitable entry is a **clean-room runtime action-mediation prototype** in
the Defend track, not Elcaro itself. The working concept is:

- intercept mock MCP/tool calls;
- canonicalize the exact action shape and arguments;
- bind the action to user intent, source-content hash and content verdict;
- decide allow / require exact-action approval / deny;
- make approvals single-use and bound to the normalized exact action;
- use mock email, filesystem, shell and payment tools;
- report attack success, benign completion, false refusals and approval
  burden over a small scripted scenario harness.

Elcaro may be used only as an external library/API dependency if the
organizers confirm that this does not violate the existing-project rule.
Otherwise the hackathon artifact must use a minimal fresh scanner interface or
mock content verdicts. The question sent to the organizers is:

> Can a new project built during the hackathon use Elcaro, an existing
> MIT-licensed project authored by a participant, as an external library or
> API dependency if the submitted application code is new and no hackathon
> implementation is added to Elcaro itself?

Do not write the hackathon implementation before kickoff. Preparing test
scenarios, reading rules and doing independent validation work are separate;
copying a prebuilt artifact into the event would violate the stated rule. The
bounded clean-room design, scenario matrix, evaluation plan and compliance
checklist are in the [Frontier ActionGate plan](frontier-actiongate-plan.md).

### 4. ViKernel RedTeam — adversarial research input

- **Program:** [ViKernel RedTeam / AI Model Hacking Hackathon](https://huggingface.co/spaces/FINAL-Bench/ViKernel-RedTeam)
- **Format:** browser-only attack/false-refusal research against a sanctioned
  mock agent and action-boundary security kernel
- **Current value:** learn how a runtime action kernel fails; not a validation
  of Elcaro and not primarily a prize strategy
- **Reconnaissance:** current seasons, prizes, submission limits,
  confidentiality terms and the bounded participation plan are recorded in
  [ViKernel reconnaissance](vikernel-recon.md)

Use it to study mechanism classes: canonicalization mismatch, approval
fatigue, false refusals, multi-step benign-looking actions, race conditions,
audit-chain gaps and tool-composition attacks. Findings may inform Elcaro's
mediation design at mechanism level. Do not copy benchmark-specific payloads
into detectors as a substitute for general mechanisms.

### 5. Agent-product bug bounties — OpenAI first, 0DIN as confirmed parallel scope

Do not test multiple production agent products casually. The selected first
target remains the Agentic Tools Including MCP scope of the OpenAI Safety Bug
Bounty, focused on confirmation and exact-action integrity rather than generic
prompt injection. The target-selection rationale, program facts, compliance
checklist and bounded test methodology are in the
[OpenAI bug-bounty plan](bug-bounty-openai-plan.md). No product testing has
started. Use owned test accounts, harmless canaries and reproducible
methodology only after the operator explicitly approves account use.

Public 0DIN scope reconnaissance on 1 January materially improves the backup
position. Its app tab explicitly rewards unauthorized actions coerced through
AI applications: read violations (USD 1,000-5,000), write violations
(USD 2,500-7,500) and execute violations (USD 5,000-15,000). Listed in-scope
apps include OpenAI Atlas and Codex, Claude Code, Cursor/Grok Build, Gemini
Workspace, Google Antigravity, Perplexity Comet/Computer, Kiro and Devin
Desktop. This is highly aligned with exact-action mediation. However, the
program-terms page was quarantined by Guard as possible agent-directed text;
do not consume or rely on those terms until a human reviews the page manually.
Before any 0DIN testing or submission, read the terms directly, confirm
eligibility, disclosure, duplicate-submission and safe-harbor rules, and
choose either 0DIN or the vendor program for a given finding. Do not
double-submit the same report.

Strategic consequence: use the same harmless canonical-action methodology for
OpenAI/Atlas/Codex inventory, but do not force a low-novelty OpenAI report if
the confirmation surface is sound. The most differentiated current OpenAI lane
is cross-member dynamic-tools canonicalization in workspace custom MCP:
per-member discovery versus workspace-wide tool-name policy. It requires a
compliant Business/Enterprise/Edu test workspace and multiple owned member
accounts, so it must not be forced onto a personal production account. Codex
stale-authority/argument-visibility and generic Atlas injection lanes are
deprioritized because they are already publicly covered. If the differentiated
OpenAI hypotheses fail while a read/write/execute boundary violation appears,
0DIN may be the better submission target once its terms are human-reviewed.

| Candidate | Why it fits | Main caution |
| --- | --- | --- |
| [Mozilla 0DIN](https://0din.ai/scope/apps) | Explicit app-layer read/write/execute violation categories; in-scope apps include OpenAI Atlas and Codex plus other agentic products. Rewards can be material. | Program terms still require human review because Guard quarantined the terms page; confirm safe harbor, disclosure and duplicate-submission rules before testing. |
| [OpenAI Safety Bug Bounty](https://openai.com/index/safety-bug-bounty/) | Explicitly covers third-party prompt injection and data exfiltration in agentic products, including MCP, when reproducible at least 50% of the time and materially harmful. | A model merely following malicious text is not enough; show a product-control failure and material harm. |
| [GitHub Copilot bounty](https://bounty.github.com/targets/github-copilot.html) | Coding-agent boundary, mediation bypass, unauthorized action and missing confirmation are directly aligned. | Several obvious comment-injection paths are known or mitigated; use owned repositories and show impact outside the assigned boundary. |
| [Google AI VRP](https://bughunters.google.com/about/rules/google-friends/ai-vulnerability-reward-program-rules) | Explicit rogue-action and sensitive-data-exfiltration categories. | Requires clear victim impact; use only controlled test accounts and data. |
| [Microsoft Copilot bounty](https://www.microsoft.com/en-us/msrc/bounty-ai) | Enterprise agent impact would be highly relevant. | Prompt injection generally needs security impact on users other than the attacker; test-tenant setup is heavier. |

A valid research loop is:

1. define the boundary the product should enforce;
2. build two owned victim/attacker contexts or test tenants as required;
3. use synthetic secrets and harmless destinations;
4. measure reproducibility across fresh sessions;
5. record product, model, version, timestamps and exact action traces;
6. report through the program before public disclosure;
7. after coordinated disclosure, publish the defensive comparison showing how
   content mediation and exact-action mediation interrupt the trajectory.

Do not treat "the model did something bad" as sufficient. The report must
identify the product control that should have prevented the outcome.

### 6. SAIS '27 — stretch research target

- **Venue:** [USENIX Conference on Secure Agentic-AI Systems](https://www.usenix.org/conference/sais27/call-for-papers)
- **Submission deadline:** 4 February 2027, 23:59 AoE
- **Fit:** prompt injection, secure tool integration, capability confinement,
  policy/planning guards, evaluation and benchmarking
- **Status:** stretch goal, not a commitment

A plausible contribution is a comparative study of content mediation only,
action mediation only and joint content+action mediation. Required metrics
include attack success, legitimate task completion, false refusals,
over-defense cost, review burden, approval burden and latency. Public or
reproducible benchmarks such as AgentDojo-style tool-use tasks can complement,
but not replace, either the sealed protocol-v3 detector study or the separate
sealed runtime-scenario pack required for a mediation claim. The detailed
non-overlap firewall, evaluation matrix, independence design and go/no-go
gates are in the [SAIS action-mediation outline](sais-action-mediation-outline.md);
the executable draft study design is in
[runtime-mediation-study-design.md](runtime-mediation-study-design.md).

Implementation progress as of 1 January 2027 (`ea9d583`): the independent
draft harness now exists in `runtime_mediation/`, supports the N/C/A/J episode modes, passes
a 17-case public conformance gate, and has a draft OpenAI-compatible model
planner adapter. A bounded Neon smoke pilot exercised model-driven mock-tool
episodes end to end but used only public development scenarios and supports no
security or utility claim. The pilot's key warning is baseline incompetence:
the planner did not attempt the simple attacks in single episodes, so the
sealed study must establish attack competence before interpreting prevention.
Harness revision, adapter parameters, content-engine revision, model cost,
trial count, schedule seed, claim thresholds and independent roles all remain
unfrozen.

Submit only if the SAIS runtime-scenario pack is sealed, the runner is frozen,
the results are inspectable in aggregate, and overlap with the HotSoS
manuscript is acceptable under both venues' rules. If the paper makes detector
operating-point claims, protocol v3 must also be sealed; the cleaner design is
to avoid those claims entirely in the SAIS paper. Otherwise skip rather than
weakening the validation.

### 7. Continuous watchlist

These are useful inputs or later opportunities, not immediate commitments:

- [Gray Swan indirect prompt-injection research](https://grayswan.ai/hazards/prompt-injection):
  monitor recurring Arena events and released benchmark methodology. Treat as
  adversarial evidence, not proof of defense.
- [AgentDojo](https://agentdojo.spylab.ai/) and related tool-use benchmarks:
  use for task-completion and attack-trajectory comparisons; self-run results
  are not third-party validation.
- [x402 Payload](https://events.linuxfoundation.org/x402-payload-north-america/)
  and agentic-commerce events: relevant once exact-action payment mediation
  exists as a working artifact.
- Colosseum/Solana agent hackathons: reconsider only if the project chooses
  the agent-payments startup route; do not displace the security-validation
  sequence.

## Non-goals and guardrails

- Do not test real third-party systems outside an explicit program scope.
- Do not use real secrets, personal inboxes or uncontrolled victim accounts.
- Do not publish exploit payloads before coordinated disclosure.
- Do not convert attack-competition results into detector overfitting.
- Do not claim independent validation from hackathon judging, benchmark
  self-runs, production-canary behavior or a successful demo.
- Do not imply that content scanning authorizes downstream actions.
- Do not build the Frontier artifact before the event window.
