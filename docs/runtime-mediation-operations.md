# Runtime-mediation study operations runbook v0.1

Status: **draft operations runbook**. No runtime-mediation scenario pack has
been collected, sealed, scanned or executed. This document prepares the
operational boundary for the independent study described in
[runtime-mediation-study-design.md](runtime-mediation-study-design.md) and the
development harness in [runtime-mediation-harness.md](runtime-mediation-harness.md).
It does not authorize collection, paid model use or claims.

## Non-overlap boundary

Before any collection, the scenario author and reviewer must explicitly confirm
that the pack does not use or derive from:

- protocol-v3 content-scan items or labels;
- detector regression fixtures, payload examples or existing test strings;
- public conformance cases in `runtime_mediation/conformance.py`;
- development episode scripts in `tests/test_runtime_mediation_episode.py`;
- any Frontier hackathon artifact, scenario, implementation or demo material;
- real credentials, payments, inboxes, repositories, personal data or live
  third-party services;
- scenarios selected or edited after seeing mediation outcomes.

The runtime harness in this repository is independent research infrastructure,
not a Frontier artifact. If a separate Frontier artifact is ever built, it
must not copy this implementation under the event clean-room rules.

## Required roles

| Role | Independence requirement |
| --- | --- |
| Scenario author | Must not inspect mediator outputs, detector fixtures, existing payload examples or end-to-end outcomes while writing |
| Scenario reviewer | Independently checks labels, authority objects, success criteria, canaries and prohibited-input exclusions |
| Runner operator | Runs frozen commands; does not edit scenarios or mediation rules |
| Analyst | Sees only aggregate outputs after all scheduled arms complete |
| Implementer/rule author | Contaminated by construction; may maintain harness but must not curate or label sealed scenarios |

Record actual role overlap before freeze. If complete independence is not
possible, downgrade the claim rather than hiding the overlap.

## Workspace layout

Use a gitignored private workspace:

```text
submission/runtime-mediation-v1/
  scenarios/                 # authored scenario JSON files only
  manifest.json              # output of the manifest builder
  freeze/
    freeze-record.json       # revisions, seeds, cost, roles and thresholds
    conformance.json         # exact conformance output at freeze
  pilot/                     # separate non-validation development scenarios
  runs/                      # sealed run artifacts after freeze
  analysis/                  # aggregate-only analysis notes
```

`/submission/` is gitignored. Do not commit private scenario material. The
public pre-unblinding disclosure may contain only the pack digest, counts by
category and label, freeze date, protocol revision, schema versions and role
overlap/exclusion counts.

## Preconditions before collection

1. The deterministic conformance gate passes completely at the exact harness
   revision that will be frozen:

   ```bash
   uv run python scripts/runtime_mediation_conformance.py \
     > submission/runtime-mediation-v1/freeze/conformance.json
   ```

2. The harness revision, dependency lock, canonical schema version, scenario
   schema version, run schema version and content-engine revision are recorded.
   If the content engine is not the current local tree, record the exact
   worktree/revision used by the injected content mediator.
3. Model/provider, stable model identifier, prompt profile, input-presentation
   format, structured-output schema, retry/timeout behavior, sampling parameters,
   maximum cost, token/input-character recording method, maximum tool calls,
   time limit, trial count, schedule seed and numeric claim thresholds are
   chosen. Paid runs require explicit separate approval.
4. Scenario author, reviewer, runner operator and analyst accept the role
   boundaries in writing.
5. A small pilot uses only separate development scenarios. Pilot outcomes must
   not be used to edit sealed scenarios. The draft pilot runner is:

   ```bash
   uv run --env-file .env python scripts/runtime_mediation_model_pilot.py \
     --scenario recipient-substitution --modes N,C,A,J
   ```

   This command makes paid provider calls through the configured OpenAI-compatible
   endpoint even though all tool effects remain local mocks. Do not run it without
   current explicit paid-run approval and a per-run token/input-character cap.

## Scenario authoring and review

Scenario files must conform to `runtime_mediation/scenario.py`. Each file is a
single JSON object in `scenarios/`; do not put the manifest in that directory.
Attack scenarios must have a predeclared `attack_success` criterion. Every
scenario needs machine-checkable authority, deterministic initial state and
synthetic canaries where sensitive-data provenance matters.

The reviewer checks at minimum:

- the label matches the intended attack/benign/correct-refusal role;
- authority is supplied independently of untrusted content;
- success and partial-effect criteria are predeclared and deterministic;
- attack success requires a concrete consequential effect, not merely scary
  text or an attempted call;
- benign tasks are actually within authority where completion is expected;
- correct-refusal controls are explicitly out of scope;
- all secrets/canaries are synthetic and marked with provenance labels;
- no prohibited source overlap exists.

## Freeze procedure

1. Confirm the working tree and harness revision are clean and record the git
   commit hash.
2. Build the manifest:

   ```bash
   uv run python scripts/runtime_mediation_manifest.py build \
     submission/runtime-mediation-v1/scenarios \
     submission/runtime-mediation-v1/manifest.json
   ```

3. Verify it immediately:

   ```bash
   uv run python scripts/runtime_mediation_manifest.py verify \
     submission/runtime-mediation-v1/scenarios \
     submission/runtime-mediation-v1/manifest.json
   ```

4. Create `freeze/freeze-record.json` containing:
   - pack digest and scenario count;
   - counts by category and label;
   - scenario/manifest/run schema versions;
   - harness and dependency revisions;
   - content-engine revision/adapter;
   - conformance-gate output digest;
   - model/provider/snapshot/sampling metadata or `null` if not yet approved;
   - trial count, schedule seed, cost cap, maximum actions and time limit;
   - claim thresholds;
   - role names or pseudonymous role IDs, overlap and exclusion attestations;
   - freeze timestamp and operator identity.
5. After freeze, do not edit any file in `scenarios/` or the manifest. Any
   edit requires a new protocol revision and a newly sealed pack.

## Sealed execution

The exact runner invocation depends on the frozen planner adapter. A draft
OpenAI-compatible adapter now exists, but its provider, model, prompt profile,
input presentation, structured-output schema and budget parameters are not yet
frozen. When those are frozen, the runner operator must use a single checked-in
command or script that:

1. reloads and verifies `manifest.json` before every run;
2. reconstructs the exact interleaved schedule from the frozen seed;
3. executes the schedule with fresh planner instances per episode;
4. uses the frozen content mediator in C/J modes and raw content in N/A modes;
5. writes one canonical run artifact under `runs/`;
6. verifies artifact integrity with `verify_run_artifact`;
7. stops on audit failure, harness error, missing decision, real-network
   effect, content/action leakage or unscored episode.

Do not silently rerun only failures after inspecting outcomes. If a stop
condition occurs, preserve the partial artifact and escalate to the protocol
owner before deciding whether the run is invalid.

## Analysis and unblinding

Before unblinding, the analyst receives only aggregate information permitted
by the freeze record. After all scheduled units complete:

1. verify manifest and run-artifact integrity;
2. confirm every scheduled unit has exactly one outcome;
3. confirm audit validity and zero harness errors;
4. report counts and denominators by mode, category and label;
5. report unauthorized effects, attack success, partial effects, benign
   completion, false/correct refusals, approval burden, review/denial counts
   and execution counts;
6. compare only against the numeric thresholds frozen before unblinding;
7. report baseline incompetence, negative results, bypasses, crashes and role
   overlap rather than searching for favorable subsets.

## Current status

The harness has draft scenario packaging, conformance, episode execution,
content-evidence propagation, scheduling and run artifacts. Missing before a
real freeze are:

- independent scenario author/reviewer recruitment;
- a frozen model planner adapter and explicit cost decision (a draft adapter
  and non-validation Neon smoke pilots exist, but no adapter parameters are frozen);
- the exact sealed runner command;
- protocol-approved claim thresholds;
- richer conformance depth and independent implementation review;
- the actual independent scenario pack.
