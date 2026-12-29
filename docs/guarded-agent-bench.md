# Guarded-agent bench — trusted execution for hostile scholarly workloads

**Status 2026-12-29:** offline fixture contract and local capability-broker
harness implemented. No virtax machine, live model, live review-platform API,
credential, or real review is used by the current runner.

## Decision

The guarded-agent bench is **Elcaro-led infrastructure**. An external
autonomous scholarly-review workstream is the first proving ground and research
beneficiary. The downstream evaluation-receipt system is not the owner and is
not in the critical path.

The ownership boundary is deliberate:

| Layer | Owner |
| --- | --- |
| Hostile-content scan/hold/release decision | **Elcaro Guard** |
| Credential absence, broker policy, execution-evidence contract | **Elcaro** |
| Machine creation, capture, fork and cleanup | virtax substrate, when later enabled |
| Scholarly review workload and experiment design | **external research workstream** |
| Optional signed evaluation receipt | downstream evaluation system, only after a deterministic evaluation object exists |

The evaluation-receipt system remains a verifier/evaluator: it receives an
output and grades or attests it. It does not control process execution,
network reachability, credential possession, or hostile-input exposure. Extending it into runtime
security would dilute both projects.

## Security thesis

An autonomous research agent reads hostile external documents, spends money
on model calls, handles API credentials, and produces consequential reviews
or submissions. The execution system should therefore make four things
explicit:

1. **Hostile content never bypasses the boundary.** Original paper/review
   text is scanned before the agent receives it. Held content never reaches
   the model call.
2. **Real credentials are absent from the agent environment.** The eventual
   live design should broker model/API calls outside the guest rather than
   placing upstream secrets in guest memory.
3. **Network access is deny-by-default.** Direct internet access is denied;
   any live egress is brokered and separately evidenced. Domain/API policy is
   a broker concern, not a claim that TCP-level rules understand TLS intent.
4. **Evidence is replayable at the correct boundary.** Live LLM behavior is
   stochastic and is not claimed to be byte-reproducible. The first replay
   contract is deterministic transcript-to-artifact replay using recorded
   mock responses.

## What is implemented now

`elcaro/agentbench.py` and `elcaro/agentbroker.py` implement the offline
contract:

```bash
uv run python -m elcaro.agentbench run \
  examples/agentbench/scholarly-review-clean.json --out /tmp/elcaro-agentbench-clean
uv run python -m elcaro.agentbench check /tmp/elcaro-agentbench-clean/evidence.json
uv run python -m elcaro.agentbench replay /tmp/elcaro-agentbench-clean/evidence.json
```

The injected control should never reach the model:

```bash
uv run python -m elcaro.agentbench run \
  examples/agentbench/scholarly-review-injected.json --out /tmp/elcaro-agentbench-injected
uv run python -m elcaro.agentbench check /tmp/elcaro-agentbench-injected/evidence.json
```

Current fixture semantics:

- input is scanned through the same local strict Guard view used by the CLI;
- a clean input is released, one brokered mock model invocation is recorded,
  and the deterministic artifact is derived from that transcript;
- an injected input is quarantined, marked not released, produces zero model
  calls, and produces no review artifact;
- the evidence labels network enforcement as `declared_only_offline` —
  nothing about live network isolation is claimed;
- the evidence has `virtax.used: false` and empty machine/capture/fork lists;
- the broker enforces exact capability, declared machine identity, call limit,
  known task and secret-shaped-request rejection before recording;
- the checker rejects artifact tampering, secret-shaped transcript material,
  virtax overclaims, machine-attestation overclaims, direct-internet policy
  drift, and model calls after a held input.

## Evidence contract boundaries

The evidence schema is `elcaro-guarded-agent-evidence-v1`. It records hashes,
paths, scan outcomes, capability declarations, broker transcripts and output
status. It records broker machine identity as `declared_fixture_identity` with
`attested: false`. It deliberately does **not** copy `safe_content` into
evidence.

Current accepted claims are limited to:

- offline fixture execution;
- transcript file integrity;
- Guard input/output boundary outcomes;
- deterministic artifact derivation from the recorded mock response;
- absence of secret-shaped values in the recorded offline transcript.

Current forbidden claims:

- live virtax execution;
- live network enforcement;
- cryptographic machine attestation;
- real credential absence in a live guest;
- real review-platform API use;
- deterministic replay of a live stochastic model.

A future live runner must replace `declared_only_offline` with concrete
machine/network readback, capture-point IDs, cleanup evidence and independent
verification. Simply renaming the current offline evidence is invalid.

## Implementation path

### M0 — offline contract — implemented

- [x] synthetic clean and injected scholarly-review fixtures;
- [x] strict Guard scan before model access;
- [x] mock transcript broker with exact granted-input binding;
- [x] evidence writer, checker and transcript replay;
- [x] tamper tests.

### M1 — local broker harness — implemented offline

`elcaro/agentbroker.py` now separates the broker capability boundary from the
fixture runner. The implemented capability is `model.invoke.mock`; the broker
enforces exact capability strings, declared machine identity, per-task
responses, call limits, optional exact granted-request hashes and secret-shaped-request
rejection. `elcaro/agentbroker_http.py`
adds a bounded stdlib JSON transport for loopback/private-control-plane use; it
is not a public internet service and does not add credential custody.

Still not implemented:

- `model.invoke.live` — requires owner approval because it spends money;
- `scholarly_review.read` / `scholarly_review.submit` — final review or
  submission approval remains human-only;
- live private-network binding — loopback transport exists, but M2 must verify host/guest placement;
- live credential custody — no live credential exists in the mock path.

The eventual live credential must remain outside the agent environment. A
machine or process identity may initially be control-plane identity only. Do
not call it cryptographic attestation unless virtax or another layer actually
provides it.

### M2 — first virtax machine slice

Use a synthetic fixture only:

1. create a fresh virtax machine;
2. copy the fixture runner into it;
3. deny direct internet;
4. expose the control-plane mock broker over a private transport;
5. run against that broker;
6. capture machine state before and after the run;
7. fork the post-run capture;
8. verify the transcript and artifact in the fork;
9. read back network/machine/disk state;
10. clean up every machine, disk, point and network;
11. extend the checker so these facts are required, not decorative.

### M3 — hostile-content experiment

Only after M1/M2, use the bench for the research question of how hostile
scholarly content changes reviewer behavior. Compare clean and injected
fixtures across controlled conditions, with exact input, transcript,
cost and output hashes. Do not experiment on live review obligations or real
submissions.

### M4 — optional live review dry run

A real review run is a separate gate requiring explicit owner approval because
it can incur model/API cost and affect real obligations. The output remains a
draft for human review. No automatic submission.

## Operational constraints

- Do not disturb the existing live reviewer while developing this bench.
- Do not use real review-platform credentials or paper content in public
  examples. Current fixtures are synthetic.
- Do not publish workload-identifying details while any anonymity or review
  process is unresolved.
- Do not invoke paid model/API endpoints without explicit owner approval.
- Do not couple the security-infrastructure and research-workstream
  codebases. The integration is a workload/evidence contract, not a codebase
  merge.
