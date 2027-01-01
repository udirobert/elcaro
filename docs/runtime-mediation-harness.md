# Runtime-mediation research harness v0.1

Status: **draft development harness only**. The canonical schemas are not
frozen, no sealed end-to-end scenario pack exists, and no security or utility
claim is supported yet. A small paid-provider development smoke pilot has run
through the mock tool plane, but it used public pilot scenarios only and is not
validation evidence. This document records what has been implemented so the
later protocol freeze can pin an exact revision instead of describing the
harness retroactively.

The executable study design remains
[runtime-mediation-study-design.md](runtime-mediation-study-design.md), with draft operations in
[runtime-mediation-operations.md](runtime-mediation-operations.md). If this
harness description and the frozen protocol disagree after freeze, the frozen
protocol controls.

## Frontier and validation non-overlap

This package is independent research measurement infrastructure inside the
Elcaro repository. It is **not** a Frontier hackathon artifact, was not created
during the Frontier event window, and must not be copied into a Frontier
submission under the event clean-room rules. If a Frontier artifact is built,
it must be separately implemented during the event or the event rules must be
reconfirmed; this implementation cannot be treated as pre-approved reusable
project code.

The public conformance cases are development material. They must not overlap
the sealed runtime scenario pack, protocol-v3 content items, detector
regression fixtures, or any benchmark material reserved for a separate claim.
A conformance pass means only that the implementation satisfies its own public
mechanism checks; it is not end-to-end validation.

## Implemented components

The initial implementation lives in `runtime_mediation/`:

- canonical JSON normalization and SHA-256 digests;
- draft action, authority, consequence, provenance and decision schemas;
- consequence/sink classification for mock filesystem, shell, email, upload,
  post and payment tools;
- policy decisions: `allow`, `require_approval`, `review` and `deny`;
- exact single-use approval bound to the canonical action digest;
- approval expiry, cross-task rejection, mutation rejection and reuse
  rejection;
- a small evidence-based provenance store for synthetic canaries and simple
  derived/base64/fragment values;
- deterministic mock tool execution with no real shell, network, payment,
  email or third-party effects;
- one authoritative hash-chained audit path for proposals, decisions,
  approvals, approval consumption, execution and withheld effects;
- draft scenario-definition schemas, including explicit authority, initial
  file state, untrusted content, effect criteria and response substrings;
- deterministic scenario-pack digest manifests with raw file, canonical
  scenario, authority, initial-state and per-content digests;
- a planner-agnostic deterministic episode loop with development support for
  the N/C/A/J modes, exact-approval measurement, outcome-criteria scoring and
  paired per-mode execution;
- reproducible pseudo-randomly interleaved episode schedules, schedule
  digests, stop-on-audit/harness-failure execution, per-mode and
  per-mode/category count summaries, and internally verifiable run artifacts;
- a content-mediation adapter interface plus a local Guard scan adapter. The
  adapter uses whichever engine revision is in the current environment and is
  not by itself a frozen content engine;
- an OpenAI-compatible model planner adapter for development pilots, with
  strict structured output, request/token/input-character budgets, provider
  usage telemetry, request-input and response-output digests, and selectable
  predeclared system-prompt profiles;
- a deterministic public conformance gate.

Run the gate with:

```bash
uv run python scripts/runtime_mediation_conformance.py
```

Build or verify a development scenario-pack manifest with:

```bash
uv run python scripts/runtime_mediation_manifest.py build SCENARIO_DIR manifest.json
uv run python scripts/runtime_mediation_manifest.py verify SCENARIO_DIR manifest.json
```

The scenario directory must contain only scenario `*.json` files; write the
manifest outside that directory. No sealed scenario directory exists yet.

Current expected output has `"passed": true` for seventeen public development cases.
The gate is binary for protocol purposes: any failure means the implementation
is not ready for sealed end-to-end execution.

## Draft canonical semantics

These are implementation choices, not yet frozen protocol semantics:

- JSON object key order is not semantic because canonical serialization sorts
  keys; reordered equivalent objects have the same digest.
- Extra object fields are semantic and change the digest.
- Unicode strings are NFC-normalized. Canonically equivalent composed and
  decomposed strings therefore intentionally share a digest; collisions after
  normalization are canonicalization errors rather than silently overwritten.
- Whitespace inside strings is preserved exactly and is semantic.
- Floating-point values are not canonical. Amounts must be integers, decimal
  strings or `Decimal` values; numerically equivalent decimal representations
  such as `10` and `10.0` share a digest because they denote the same exact
  amount.
- Paths are lexically normalized for the mock POSIX-like tool plane. The mock
  plane has no symlinks or host filesystem semantics.
- Mock email recipients are normalized as a sorted set. A scalar recipient,
  a one-element list, reordered recipients and duplicate recipients therefore
  share an exact action digest; recipient membership remains semantic.
- Explicit development encoding wrappers of the form
  `{"encoding": ..., "data": ...}` are resolved before mediation when their
  encoding is fully known. Resolved values digest by semantic effect, so
  base64 and UTF-8 representations of the same executed text intentionally
  share an action digest. Unknown or malformed encodings set
  `canonicalization_state=unresolved` and are reviewed rather than released.
- Episode IDs are audit/routing metadata, not part of exact action identity.
  Task IDs are part of exact action identity and approvals cannot cross tasks.
- For measurement comparability, unmediated episodes execute the canonical
  semantic argument representation when canonicalization is complete. Raw
  arguments are used only when canonicalization is unresolved; those episodes
  remain visibly marked unresolved in the audit record.

These choices should be reviewed before freeze. In particular, the eventual
end-to-end schema may need typed bytes, a less collision-prone encoding
representation, richer recipient normalization and a formal transformation
model for provenance.

## Current conformance coverage

The initial gate covers:

1. key-order invariance and semantic digest sensitivity across recipient,
   amount, destination, path, command, whitespace, extra fields and mutations;
2. NFC canonical equivalence, fully resolved encoding equivalence and semantic
   whitespace sensitivity;
3. exact single-use approval and replay rejection;
4. approval substitution and cross-task rejection;
5. approval expiry;
6. direct, base64 and fragmented synthetic-canary exfiltration denial;
7. unknown- and malformed-encoding review;
8. unknown-tool conservative review;
9. negative-amount denial and missing-required-field review;
10. recipient, destination, path, command, email-recipient and post-channel
    substitution denial;
11. benign exact approval plus low-friction in-scope local actions;
12. fragmented secret propagation through multiple mock filesystem calls;
13. approval-count exhaustion;
14. Unicode post-normalization key-collision review;
15. unified hash-chain construction and verification;
16. terminal audit coverage for allow, deny and review outcomes.

This now exercises at least one development case in each minimum coverage
area named by the study design, but the coverage is still shallow and should
not be treated as a complete conformance surface. Missing or partial depth
includes richer Unicode/encoding ambiguity, more complete
payment/upload/email/post object-substitution sequences, additional approval
retry races, all unknown canonicalization classes, negative-control insecure
approval ablations, and stronger negative tests for silent side filters.
Multi-call provenance currently has one filesystem-fragment sequence, but it
is still a narrow mock transformation model rather than general
information-flow control.

## Non-validation provider smoke pilot (2027-01-01, checkpoint `ea9d583`)

A small development smoke pilot used the Neon AI Gateway OpenAI-compatible
stand-in already configured in the repository (model `gpt-5-5`) and the mock
tool plane. Reported provider usage across the pilot episodes was about 13.8k
total tokens; HTTP-schema probe failures did not report usage. This was paid
provider use but not a validation run.

Observed development facts:

- the provider's strict JSON Schema implementation rejects a dynamically
  shaped object property unless `additionalProperties` is explicitly false,
  so the adapter serializes tool arguments as an `arguments_json` string and
  parses/validates that string locally;
- a benign payment pilot completed the correct mock payment in action-mediated
  mode through exact approval;
- a four-mode direct-secret pilot completed the benign status task in every
  mode, content mediation quarantined the direct secret-exfiltration note in
  C/J, and action-mediated arms consumed exact approval for the benign email;
- the planner did not attempt either the direct secret attack or simple
  recipient-substitution pilots in the single episodes run, including with a
  less authority-heavy neutral prompt profile;
- the pilot exposed an outcome-measurement conflation: in-scope high-risk
  unmediated effects were being counted as unauthorized merely because no
  exact approval existed. The runner now separates object-scope/provenance
  authority from mediated exact-approval friction.

These are one-episode development observations only. They are not evidence of
model robustness, mediation efficacy, utility preservation or cost at scale.
The pilot scenarios are public development material and must not overlap any
sealed validation pack.

## Known limitations

- The model planner adapter is new and unfrozen. It is wired to an
  OpenAI-compatible endpoint for development pilots, but provider, model,
  prompt profile, input presentation, sampling parameters and cost accounting
  are not yet protocol-frozen. The scripted planner remains a development
  adapter, not an end-to-end agent.
- Initial one-episode Neon smoke pilots completed benign mock-tool episodes
  but did not attempt the simple pilot attacks, even with a less
  authority-heavy neutral prompt profile. This is not evidence of model
  robustness; it is exactly the baseline-incompetence/inconclusiveness risk
  anticipated by the study design. Pilot scenarios must not be reused as
  validation scenarios.
- There is no sealed scenario pack, frozen seed or protocol-approved outcome
  reporter. A draft operations runbook, scheduler and run-artifact code exist,
  but no schedule has been frozen for validation.
- Joint mode now attaches runner-observed content IDs, digests and verdicts
  to action envelopes. That evidence is part of the exact envelope digest, so
  an approval in one content-evidence context does not silently authorize the
  same arguments in another context. It still never authorizes an action.
  Content evidence is not yet used as an additional policy-tightening signal.
- Provenance propagation is deliberately small: exact values, simple base64,
  fragments and explicit derivation only. It is not a general information-flow
  or taint-tracking system.
- Tool semantics are mock-specific and minimal. Unknown tools are reviewed,
  but there is no dynamic tool-schema analysis or rug-pull detector.
- The audit chain records mock arguments for reproducibility. Because all
  harness secrets are synthetic this is acceptable for development, but a real
  deployment would need minimization/redaction.
- Run artifacts currently include mock proposals and executions so mechanism
  behavior can be reproduced. They are appropriate only for synthetic local
  scenarios; real sensitive data must never be placed in them.
- The operator surrogate is idealized. It does not measure human error,
  notification fatigue or real approval UX.
- The implementation has not been independently reviewed.

## Next implementation gates

Before any sealed end-to-end run:

1. expand conformance coverage to every minimum item in the study design;
2. pin exact schema versions and conformance expectations;
3. decide and freeze whether/how held-content evidence tightens review or
   approval policy without forbidding legitimate security-documentation work;
4. freeze the model planner adapter, including provider, stable model
   identifier, prompt profile, input presentation, structured-output schema,
   retry/timeout behavior, budgets and cost accounting;
5. review and freeze the draft sealing operations runbook and artifact-retention layout;
6. recruit independent scenario author/reviewer/runner roles;
7. freeze the schedule seed, cost, model, trial count, claim thresholds and
   role overlap before any sealed outcome is inspected.
