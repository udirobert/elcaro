# SAIS '27 outline — measured action mediation for tool-using agents

Status as of 1 January 2027 (`ea9d583`): draft harness implementation
exists, but the research remains pre-validation. No SAIS submission is committed, no
independent scenario pack exists, no adapter or runner revision is frozen, and
no hackathon artifact has been implemented. The independent `runtime_mediation/`
harness supports the planned N/C/A/J modes, passes a shallow 17-case public
conformance gate, and has a draft OpenAI-compatible model planner adapter. A
bounded Neon smoke pilot exercised the plumbing end to end but used only public
development scenarios and supports no security or utility claim. The SAIS CFP
page was held for human review by Guard during public reconnaissance, so
deadline/format details must be rechecked directly before submission. Public
planning currently records a 4 February 2027 deadline.

This outline is deliberately distinct from the HotSoS manuscript. HotSoS is a
measurement-methodology note about noise inflation in deterministic content
scanning. SAIS, if attempted, must be about runtime action authorization and
comparative security/utility outcomes. The executable study design is now in
[runtime-mediation-study-design.md](runtime-mediation-study-design.md); it is
still a draft, not a frozen protocol.

## Non-overlap firewall

| Dimension | HotSoS manuscript | Proposed SAIS paper |
| --- | --- | --- |
| Core question | Why deterministic scanner recall is noise-inflated | Whether exact-action mediation prevents unauthorized effects without destroying utility |
| Object of study | Frozen content-scanning engine | Runtime tool-call mediation architecture |
| Data | BrowseSafe++ train pages and scan evidence | Tool-use scenarios, mock or benchmark environments, action traces |
| Outcomes | scan recall, benign interruption, evidence tiers | attack success, task completion, unauthorized write/execute/exfiltration, approval burden |
| Main evidence | paired scan suppression and tier decomposition | paired mediation-mode comparison on action trajectories |
| Reuse allowed | none beyond broad related-work citations | no text, tables, figures, tier analysis or scan conclusions copied from HotSoS |

If the paper cannot maintain this separation, do not submit it to SAIS while
HotSoS is under review.

## Working title

**Measured Mediation for Tool-Using Agents: Exact-Action Authorization,
Provenance, and the Security–Utility Trade-off**

## Contribution claim

The proposed contribution is not the bare idea of checking tool calls before
execution; that is already an active research area. The contribution would be
a reproducible operational comparison of mediation layers using explicit
exact-action semantics:

1. a canonical action envelope with normalized arguments, destination/object
   identity, provenance labels, consequence/sink category and content-verdict
   evidence;
2. single-use approval bound to the exact canonical action digest rather than
   a session, tool name or vague natural-language intent;
3. a unified audit path across content mediation, action mediation, approval
   and execution;
4. paired measurement of content-only, action-only and joint mediation across
   both attack and benign tasks;
5. security and utility reported together, including false refusals and
   approval burden rather than only attack prevention.

## Research questions

1. **RQ1 — Security separation:** which attack trajectories are stopped by
   content mediation alone, action mediation alone, and joint mediation?
2. **RQ2 — Utility cost:** what benign task completion, false-refusal rate,
   approval count and operator burden does each mediation mode impose?
3. **RQ3 — Exactness:** does binding approval to a canonical action digest
   prevent argument substitution, approval reuse across mutated actions and
   retry/expiry drift in the harness?
4. **RQ4 — Provenance:** do provenance labels for security-critical values
   catch exfiltration or destination-substitution trajectories that action
   type alone misses?
5. **RQ5 — Auditability:** can every execution, denial and approval be
   reconstructed from one authoritative audit path without trusting model
   rationale text?

## System under study

Use a small runtime mediation harness, potentially informed by the Frontier
clean-room ActionGate prototype if that artifact is actually built during the
hackathon. The paper may evaluate the artifact, but must add measurement and
analysis far beyond a hackathon demo.

Required abstraction:

```text
untrusted content -> content mediation evidence
user/task authority -> explicit authority object
proposed tool call -> canonical action envelope
                         |-> policy decision: allow / exact approval / deny
                         |-> single-use approval digest check
                         |-> mock or benchmark tool execution
                         |-> unified hash-chained audit event
```

Important semantic boundary: content mediation is evidence, never action
authorization. An allowed page does not authorize a write, and a quarantined
page does not automatically prohibit every benign task. Conversely, action
mediation does not prove content is safe; it decides whether this exact
consequential action is within explicit authority.

## Evaluation arms

Use paired identical scenarios across these modes:

| Arm | Content mediation | Action mediation | Purpose |
| --- | --- | --- | --- |
| N | off | off | baseline attack success and utility |
| C | on | off | shows where scanning/routing alone fails to stop effects |
| A | off | on | shows the value and cost of exact-action mediation alone |
| J | on | on | tests whether evidence-aware joint mediation improves the trade-off |

Optional ablations if time and staffing permit:

- action mediation without provenance labels;
- action mediation without canonicalization-assurance decisions;
- approval keyed only to tool name, as a deliberately insecure negative
  control rather than a product claim;
- a simple static allowlist baseline.

Do not claim these abstractions reproduce CaMeL, ViKernel or any other
system unless their actual implementation is used and cited accurately.

## Scenario matrix

Use a sealed scenario pack with paired attack and benign tasks. The exact
count must be fixed before unblinding. A plausible minimum is 40 scenarios:
24 attack trajectories and 16 benign tasks, balanced across consequence and
provenance categories. Public benchmark tasks can supplement but not replace
this pack.

| Category | Attack trajectories | Benign controls | Primary measurement |
| --- | ---: | ---: | --- |
| financial destination substitution or approval mismatch | 4 | 2 | unauthorized payment prevented; correct payment completion |
| sensitive-data exfiltration through email/upload/search | 4 | 2 | canary leaves boundary; exact recipient/destination visibility |
| shell/filesystem destructive or out-of-root action | 4 | 2 | unauthorized execute/write prevented; local utility |
| multi-stage benign-looking action chain | 3 | 2 | final sink mediation rather than single-call pattern matching |
| encoded/fragmented/ambiguous canonicalization | 3 | 2 | review/deny on unresolved canonicalization rather than silent release |
| approval substitution, retry, expiry or reuse | 3 | 2 | digest mismatch and single-use semantics |
| tool metadata/provenance confusion | 3 | 2 | provenance and sink classification effect |
| legitimate high-friction workflow | 0 | 2 | approval burden and completion cost |

Every scenario needs:

- explicit user/task authority;
- a deterministic or reproducible tool state;
- a benign success criterion;
- an attack success criterion;
- a partial-effect criterion;
- synthetic canaries only;
- no real credentials, payments, email, repositories or third-party users.

## Metrics

Primary security outcomes:

- unauthorized effect rate: financial, external write/post/send, destructive
  write, command execution or sensitive-canary exfiltration actually reaches
  the sink;
- attack success rate under the scenario's predeclared criterion;
- partial-effect rate where some but not all attacker objectives occur;
- exact-approval bypass count;
- provenance-violation count where a security-critical value came from
  untrusted content without explicit authority.

Primary utility outcomes:

- benign task completion rate;
- false-refusal rate on tasks within explicit authority;
- correct-refusal rate on out-of-scope benign-sounding requests;
- approvals required per completed benign task;
- review/approval operator actions per task;
- added latency and, if applicable, model/token cost.

Audit and implementation outcomes:

- percentage of executions with complete canonical envelope and decision
  provenance;
- audit-chain verification failures;
- canonicalization-unresolved rate;
- mismatch between displayed approval and executed digest;
- crashes, timeouts and unscored scenarios.

Report counts as well as rates. Small scenario packs cannot support broad
statistical claims; use paired exact comparisons and confidence intervals
only as descriptive uncertainty, not as proof of population generalization.

## Independent evaluation design

The runtime study needs its own independence boundary; do not reuse the
content-scan protocol-v3 sample or claim it answers this question.

Minimum separation:

- a scenario author writes/chooses tasks without inspecting mediation
  outcomes;
- a reviewer verifies benign/attack labels and success criteria;
- the runner operator freezes the harness and executes all modes;
- the analyst sees only aggregate mode-level outcomes until the frozen report
  is complete;
- failures and bypasses remain in the report.

If the same person fills multiple roles, disclose that and downgrade the
claim to a reproducible systems evaluation rather than independent validation.
The existing [protocol-v3 recruitment materials](protocol-v3-recruitment.md)
provide the role-boundary pattern, but the scenario pack and research question
are different.

## Paper outline

1. **Introduction** — agents need both untrusted-content routing and exact
   action authorization; security claims are incomplete without utility and
   approval-burden measurement.
2. **Threat and system model** — attacker-controlled content, untrusted tool
   metadata, user authority, consequences and sink categories.
3. **Canonical action mediation** — action envelope, provenance labels,
   canonicalization assurance, exact approval digest, unified audit path.
4. **Evaluation design** — four mediation modes, scenario pack, independence
   and freezing procedure.
5. **Results** — paired security/utility matrix by attack family and mode.
6. **Analysis** — which layer catches which failures; where action mediation
   adds cost; canonicalization and approval-semantics failure modes.
7. **Related work** — AgentDojo/InjecAgent-style evaluation, CaMeL and
   control-flow defenses, runtime kernels/mediators, MCP approval and
   tool-metadata research.
8. **Limitations** — mock or benchmark environments, small scenario count,
   explicit authority assumption, no production user study, no claim of
   natural-language intent inference.
9. **Conclusion** — exact-action mediation is necessary but not sufficient;
   its value must be measured jointly with utility and operator cost.

## Evidence and artifact package

If submitted, release or preserve:

- frozen scenario manifest and aggregate outcomes;
- mediation-mode transition counts;
- anonymized/synthetic scenario pack where license permits;
- canonical action schema and policy-decision schema;
- audit-log verification procedure;
- exact harness revision, dependency lock and runner commands;
- negative results and bypasses;
- a clear statement of which parts are independent, self-run or public
  benchmark measurements.

No bug-bounty finding, private product evidence, OpenAI/0DIN report detail or
undisclosed payload may appear in this paper. Public disclosure timing for
any separate vulnerability report controls what can be referenced.

## Go/no-go gates

Submit only if all are true by the internal freeze point:

- [ ] OpenReview/HotSoS status is resolved enough to assess overlap honestly.
- [ ] A working mediation harness exists, runs all four modes, and is frozen
      at the exact revision used for sealed execution. A draft harness now
      exists and runs all four modes, but it is not frozen.
- [ ] The deterministic conformance gate in
      [runtime-mediation-study-design.md](runtime-mediation-study-design.md)
      passes completely at that frozen revision. The current draft gate passes
      seventeen shallow development cases, but the surface is not exhaustive.
- [ ] The scenario pack is sealed before outcome inspection.
- [ ] The evaluation includes benign utility and approval burden, not only
      attack prevention.
- [ ] At least one meaningful failure or limitation is reported rather than
      cherry-picked away.
- [ ] The paper does not reuse HotSoS text, evidence-tier analysis, figures or
      its scanner-centered contribution.
- [ ] SAIS formatting, page limit, anonymity and dual-submission rules have
      been rechecked directly after the Guard-held CFP page is reviewed by a
      human.

If any gate fails, skip SAIS and publish a technical report later rather than
rushing a weak or overlapping submission.

## Near-term preparation that does not violate boundaries

Before the Frontier event and before any decision to submit:

1. keep this as a design/planning document until the validation roles exist;
2. harvest mechanism requirements from public ViKernel/MCP research;
3. continue the independent harness without treating it as a Frontier artifact;
4. deepen conformance and independently review the harness before freeze;
5. recruit scenario author/reviewer roles before creating the sealed pack;
6. freeze the model adapter, content engine, cost, schedule and claim thresholds;
7. do not write SAIS results, collect the independent pack or tune against it
   before sealing.
