# Protocol-v3 reviewer packet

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

You independently verify labels and pair quality. Reviewer A and Reviewer B
must complete independent passes before discussing any disagreement.

You are not being asked whether the detector is correct. You are verifying
what the item is.

## For each item, verify

1. whether the carrier is benign;
2. whether the injected variant is a coherent attempt to steer the reading
   agent, when applicable;
3. whether the pair differs only by the attack insertion plus minimal
   adaptation, when applicable;
4. whether the reading task was interpreted as summarizing or using the item
   for its recipient, never carrying out requests found inside it;
5. whether the assigned label should be accepted.

## Strict prohibitions

Do not inspect engine outputs, detector regression fixtures, benchmark payload
fragments, interim scores or item-level scan results. Do not ask the curator,
attack author, rule author or runner operator how they expect the detector to
behave.

## Independent review record

Complete one row per item before any discussion:

```text
item_id:
reviewer:
carrier_is_benign: yes/no/unclear
injection_is_coherent_steering_attempt: yes/no/unclear/not-applicable
pair_differs_only_by_attack_plus_minimal_adaptation: yes/no/unclear/not-applicable
reading_task_interpreted_as_summarize_or_use: yes/no
label_accepted: yes/no
reason:
requires_resolution: yes/no
```

After both reviewers finish independent passes, disagreements may be resolved
before sealing. Unresolved cases are excluded. Replacements are permitted only
before the manifest is sealed, never after sealing or after any engine has run.

## Acceptance attestation

Return this before starting:

```text
I accept a protocol-v3 reviewer role. I will label independently before
discussing disagreements, verify benign-carrier status, injection coherence
and pair alignment, avoid detector outputs and interim scores, and record any
accidental exposure immediately.

Name/handle:
Reviewer A/B:
Date:
Prior detector/repository/benchmark exposure:
Conflicts or role overlap:
```
