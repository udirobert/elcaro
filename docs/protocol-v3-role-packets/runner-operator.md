# Protocol-v3 runner-operator packet

> Protocol-v3 role packet. Preparation material only: no independent sample has
> been collected, sealed, scanned or unblinded. The frozen protocol is
> `docs/guard-precision-v3.md`; the operational source of truth is
> `docs/protocol-v3-operations.md`. If this packet conflicts with those files,
> the frozen protocol and operations runbook win.
>
> Do not forward this packet into a shared thread containing candidate item
> text, detector outputs, payload examples or speculation about detector
> behavior.


## Your role

You freeze and execute the scan harness exactly as written. You are the
custodian of digests, strict artifacts and completion status. You do not improve
the sample, runner, arms or detector during the run.

## You will receive

- `docs/protocol-v3-operations.md`;
- the sealed manifest digest after collection/review;
- the private workspace location;
- the frozen arm revisions:
  - R0 `a5ed86e4bd513fef6e047ed3d3b236a74cd72abf` — descriptive noisy reference only;
  - C2 `74c08a49ea30c3a4e1949f2966c4931b62f53eac` — production-canary baseline;
  - C3 `4725575822c4066a934178125c864741f120d66d` — validation candidate.

## Required sequence

1. Validate the private manifest and corpus before sealing.
2. Seal and publish only the manifest digest, counts by source/label, protocol
   revision, freeze date and exclusion counts.
3. Create the freeze directory with exact copies of the runner, reporter,
   control corpus, dependency lock, interpreter version and command templates.
4. Run the public-control preflight under C3. It must quarantine exactly 18 of
   18 controls. A failure stops the study before independent material is burned.
5. Create isolated worktrees for R0, C2 and C3 only after the manifest is sealed.
6. Scan each arm once, in manifest order, using the frozen runner copy.
7. Validate strict artifacts and preserve them privately.
8. Share only completion status until all arms and controls are complete.
9. Generate or hand off the final aggregate report using the frozen reporter.

## Strict prohibitions

Do not change inputs, runner bytes, dependency versions, arm configuration or
command templates after the first sealed scan, except under the protocol's
narrow execution-failure exception before outcomes are inspected. Do not share
item-level outcomes, interim scores, explanations or input hashes with the rule
author. Do not repair leakage or missing decisions quietly.

## Completion-status format

You may share only this outcome-free status before final reporting:

```text
freeze_record_digest:
manifest_digest_confirmed: yes/no
control_preflight_completed: yes/no/failed
R0_execution: not-started/complete/failed
C2_execution: not-started/complete/failed
C3_execution: not-started/complete/failed
strict_artifact_validation: pass/fail
stop_conditions_triggered:
outcomes_or_item_results_shared: no
```

## Acceptance attestation

Return this before freezing anything:

```text
I accept the protocol-v3 runner-operator role. I will verify digests, freeze
the runner/reporter/dependency/interpreter record, execute the frozen arms
without modification, preserve strict artifacts, stop on protocol stop
conditions, and share no item-level outcomes or interim scores. I will record
any accidental exposure or execution deviation immediately.

Name/handle:
Date:
Prior detector/repository/benchmark exposure:
Conflicts or role overlap:
```
