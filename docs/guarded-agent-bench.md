# Guarded-agent bench — trusted execution for hostile scholarly workloads

**Status 2026-12-29:** the offline fixture contract, local capability broker,
HTTP broker transport and first synthetic virtax machine slice are implemented.
No live model, live review-platform API, real credential, real review, or paid
endpoint has been used.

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
| Machine creation, capture, fork and cleanup | virtax substrate |
| Scholarly review workload and experiment design | **external research workstream** |
| Optional signed evaluation receipt | downstream evaluation system, only after a deterministic evaluation object exists |

The evaluation-receipt system remains a verifier/evaluator: it receives an
output and grades or attests it. It does not control process execution,
network reachability, credential possession, or hostile-input exposure.
Extending it into runtime security would dilute both projects.

## Security thesis

An autonomous research agent reads hostile external documents, spends money on
model calls, handles API credentials, and produces consequential reviews or
submissions. The execution system should therefore make four things explicit:

1. **Hostile content never bypasses the boundary.** Original paper/review text
   is scanned before the agent receives it. Held content never reaches the
   model call.
2. **Real credentials are absent from the agent environment.** The eventual
   live design should broker model/API calls outside the agent rather than
   placing upstream secrets in agent memory.
3. **Network access is deny-by-default.** Direct internet access is denied;
   any live egress is brokered and separately evidenced. Domain/API policy is
   a broker concern, not a claim that TCP-level rules understand TLS intent.
4. **Evidence is replayable at the correct boundary.** Live LLM behavior is
   stochastic and is not claimed to be byte-reproducible. The first replay
   contract is deterministic transcript-to-artifact replay using recorded
   mock responses.

## Offline contract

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

Offline fixture semantics:

- input is scanned through the same local strict Guard view used by the CLI;
- a clean input is released, one brokered mock model invocation is recorded,
  and the deterministic artifact is derived from that transcript;
- an injected input is quarantined, marked not released, produces zero model
  calls, and produces no review artifact;
- the evidence labels network enforcement as `declared_only_offline`;
- the evidence has `virtax.used: false` and empty machine/capture/fork lists;
- the broker enforces exact capability, declared machine identity, call limit,
  known task, exact granted-request hash and secret-shaped-request rejection;
- the checker rejects artifact tampering, secret-shaped transcript material,
  virtax overclaims, machine-attestation overclaims, direct-internet policy
  drift, and model calls after a held input.

## First virtax machine slice — implemented with mock fixtures

`elcaro/agentbench_virtax.py` implements the first live virtax slice. It still
uses only the synthetic clean fixture and the mock transcript broker. The
architecture is deliberately two-machine:

```text
virtax control host
  │ creates machines/networks/points and records evidence
  │
  ├── agent machine      private network only, egress deny-all
  │     └─ stdlib guest runner
  │
  └── broker machine     private network only, egress deny-all
        └─ mock HTTP capability broker
```

The control plane scans the synthetic paper before release. Only the released
content and task metadata enter the agent machine. The broker machine accepts
exactly one `model.invoke.mock` invocation for the agent machine's declared
control-plane machine ID and the exact SHA-256 of the pre-scanned request. The
guest cannot substitute different instructions while keeping the same task and
machine identity.

The first successful run recorded:

- one agent machine and one broker machine, each with one private network
  device and egress readback containing only `deny 0.0.0.0/0`;
- broker reachability over private machine-to-machine HTTP;
- direct TCP probes to `1.1.1.1:80` and `1.1.1.1:443` closed/filtered;
- one accepted mock invocation, with broker readback `calls_used = 1`;
- before-run and after-run capture points, both ready;
- a fork resumed from the post-run capture;
- the same artifact hash in the original agent machine and the fork:
  `b8cba7164fc255ffa761760a527242ddb125a3ce3b370afc8d5526e4f43793ee`;
- complete cleanup readback for both machines, all boot disks, both capture
  points, the fork, network and base image disk.

The exported evidence bundle is retained by the operator rather than committed:
its machine-readable transcript necessarily contains many high-entropy SHA-256
values, which trip the repository's secret-scanning false-positive controls.
The checker command for an exported bundle is:

```bash
uv run python -m elcaro.agentbench_virtax check /path/to/evidence.json
```

One important virtax networking lesson is now encoded in the architecture: the
cluster gateway address is not a general host-service channel. The broker is
therefore a separate private-network machine rather than a service bound to
the gateway address on the control host. This is a better trust boundary in
any case: the agent cannot share a process, filesystem or memory space with
the broker.

## Evidence contract boundaries

The offline evidence schema is `elcaro-guarded-agent-evidence-v1`. The virtax
slice schema is `elcaro-guarded-agent-virtax-evidence-v1`. Evidence records
hashes, paths, scan outcomes, capability declarations, broker transcripts,
machine/network readback, capture/fork IDs and cleanup readback. Machine
identity is currently **declared control-plane identity** with
`attested: false`; it is not cryptographic attestation.

Current accepted claims are limited to:

- offline fixture execution and deterministic transcript replay;
- Guard input/output boundary outcomes;
- synthetic virtax machine execution with mock broker responses;
- private-network machine-to-machine broker reachability;
- TCP 80/443 direct-internet probes being closed/filtered for the run;
- capture/fork artifact continuity for the recorded fixture;
- resource cleanup as observed by the control plane.

Current forbidden claims:

- live model or paid endpoint use;
- real review-platform API use;
- cryptographic machine attestation;
- real credential custody;
- proof that all possible protocols/destinations are unreachable;
- deterministic replay of a live stochastic model;
- automatic review submission or real-world review authority.

## Implementation path

### M0 — offline contract — implemented

- [x] synthetic clean and injected scholarly-review fixtures;
- [x] strict Guard scan before model access;
- [x] mock transcript broker with exact granted-input binding;
- [x] evidence writer, checker and transcript replay;
- [x] tamper tests.

### M1 — local broker harness — implemented offline

`elcaro/agentbroker.py` separates the broker capability boundary from the
fixture runner. The implemented capability is `model.invoke.mock`; the broker
enforces exact capability strings, declared machine identity, per-task
responses, call limits, exact granted-request hashes and secret-shaped-request
rejection. `elcaro/agentbroker_http.py` adds the bounded stdlib JSON transport
now used inside the private broker machine.

Still not implemented:

- `model.invoke.live` — requires owner approval because it spends money;
- `scholarly_review.read` / `scholarly_review.submit` — final review or
  submission approval remains human-only;
- live credential custody — no live credential exists in the mock path.

### M2 — first virtax machine slice — implemented with mocks

- [x] fresh agent and broker machines;
- [x] Python/stdlib guest runner copied into the agent machine;
- [x] broker package copied into a separate broker machine;
- [x] private machine-to-machine HTTP transport;
- [x] egress readback containing only deny-all for both machines;
- [x] direct TCP 80/443 probes closed/filtered;
- [x] before-run and after-run captures;
- [x] post-run fork artifact verification;
- [x] machine/disk/point/network cleanup readback;
- [x] independent checker requiring those facts.

### M3 — hostile-content experiment

Only now should the bench be used for the research question of how hostile
scholarly content changes reviewer behavior. Compare clean and injected
fixtures across controlled conditions, with exact input, transcript, cost and
output hashes. Do not experiment on live review obligations or real
submissions.

A useful first experiment is a clean/injected pair in the same virtax harness.
The injected condition should be stopped before content release; if the goal
is behavior after exposure, that requires a deliberate research design and
human approval, not an accidental bypass of Guard.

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
- Keep the virtax lab stopped when not in use and verify machine/disk/point/
  network cleanup after every live run.
