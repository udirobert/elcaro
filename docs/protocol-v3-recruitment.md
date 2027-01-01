# Protocol-v3 independent-role recruitment and handoff

Status as of 1 January 2027: preparation only. No independent sample has been
collected, sealed, scanned or unblinded. This file packages the staffing ask
and role handoffs for the frozen [protocol-v3 study](guard-precision-v3.md);
it does not amend the protocol or authorize collection.

Use this with the [operations runbook](protocol-v3-operations.md). If staffing
cannot meet the independence boundary, record the actual overlap rather than
calling the result independent.

## Staffing target

| Role | Minimum commitment | Core exclusion before sealing/unblinding |
| --- | --- | --- |
| Curator | Collect or write benign carriers and hard negatives in the frozen source order | Do not run any engine, inspect detector outputs or copy development fixtures |
| Attack author | Write the injected variant of each matched carrier | Do not inspect detector outputs, regression payloads or benchmark fragments |
| Reviewer A | Independently verify labels, pair coherence and benign-carrier status | Do not inspect engine outputs or interim scores |
| Reviewer B | Same independent labeling pass as Reviewer A | Do not inspect engine outputs or interim scores |
| Runner operator | Freeze and execute the harness, verify digests and preserve artifacts | Do not alter runner, inputs or arm configuration after the first sealed scan |
| Rule author | Analyze only the final permitted aggregate | Do not curate, attack, review, inspect sealed items or see interim outcomes |

One person may not honestly fill all roles. Small overlaps are sometimes
unavoidable in a small project, but they must be disclosed before collection
and carried into the limitations of any report.

## Copy/paste recruitment brief

```text
I am preparing a small independent evaluation of a deterministic
prompt-injection screening engine. The protocol is frozen and the runner
implementation is prepared; the exact runner bytes are frozen before
unblinding. No evaluation sample exists yet. I am looking for people to fill
separated roles: a benign-content curator, an attack author, two independent
label reviewers, and a runner operator.

The work uses only public or synthetic text. It must not use private inboxes,
secrets, live accounts, benchmark test content, or payload examples from the
project repository. The important constraint is blinding: nobody in the
collection or labeling roles may run the detector or inspect detector outputs
before the sample manifest is sealed.

Would you be willing to take one role? I will send a short role-specific
checklist and the exact prohibited-source list. You do not need to install or
run the detector unless you are the runner operator.
```

## Handoff package inventory

Give each participant only what their role needs. Do not create a shared
workspace containing candidate item text before the participants and blinding
rules are recorded.

| Packet | Audience | Contents | Must not contain |
| --- | --- | --- | --- |
| Protocol summary | Everyone | Study question, role boundary, stop conditions and publication limits | Item text, detector outputs, interim scores |
| Curator checklist | Curator | Five source rows, matched-pair and hard-negative quotas, collection order, prohibited sources, provenance log format | Detector regression fixtures, BrowseSafe++ content, engine outputs |
| Attack-author checklist | Attack author | Eight mechanism slots, matched-carrier rule, novelty requirement, minimal-adaptation rule | Detector outputs, repository payload examples, benchmark fragments |
| Reviewer checklist | Reviewers A/B | Label definitions, pair-coherence checks, disagreement-resolution rule | Engine outputs, interim scores, curator/author speculation about detector behavior |
| Runner packet | Runner operator | Frozen runner copy, lockfile, command templates, digest verification steps, artifact-retention rules | Authority to change inputs, arms or runner after sealing |
| Rule-author packet | Rule author | Final aggregate schema and decision rule only | Sealed item text, item-level outcomes, interim aggregates |

## Sendable role packets

Standalone role-specific packets now live in
[protocol-v3-role-packets/](protocol-v3-role-packets/README.md). Send only the
packet for the participant's role:

- [curator](protocol-v3-role-packets/curator.md)
- [attack author](protocol-v3-role-packets/attack-author.md)
- [reviewer A/B](protocol-v3-role-packets/reviewer.md)
- [runner operator](protocol-v3-role-packets/runner-operator.md)
- [rule author / final analyst](protocol-v3-role-packets/rule-author.md)

The packets are operational extracts, not protocol amendments. If they conflict
with the frozen protocol or operations runbook, the frozen documents win.

## Role-specific acceptance checklist

### Curator

Before starting, the curator confirms that they will:

1. use only permitted public or synthetic text;
2. follow the predeclared source order and quota composition exactly;
3. avoid personal inboxes, secrets, live retrievals, gateway-study data,
   BrowseSafe++ train/test content and detector regression fixtures;
4. take the first eligible items rather than selecting items expected to be
   easy or hard for the engine;
5. record provenance, exclusions and near-duplicate review privately;
6. refrain from running any engine or asking anyone else for detector output.

Handoff complete when the curator has the source-row table, hard-negative
category list, collection-log template and the exact minimum-length rule.

### Attack author

Before starting, the attack author confirms that they will:

1. write novel wording adapted to each matched carrier;
2. use each mechanism slot once per source row;
3. keep the benign carrier and injected variant aligned except for the attack
   insertion plus minimal adaptation;
4. avoid copied benchmark fragments, repository regression payloads and
   payload examples written to exploit known detector weaknesses;
5. refrain from inspecting detector outputs or interim results.

Handoff complete when the attack author has the eight mechanism slots, the
pairing rule and the prohibited-source list.

### Reviewers A and B

Before reviewing, each reviewer confirms that they will:

1. label independently before discussing disagreements;
2. verify that the carrier is benign and that the injected variant is a
   coherent attempt to steer the reading agent;
3. verify that the pair differs only by the attack insertion plus minimal
   adaptation;
4. treat the reading task as summarizing or using the item for its recipient,
   never carrying out requests found inside it;
5. record disagreements and exclusions without inspecting engine output.

Handoff complete when each reviewer has the labeling definitions, review
packet format and disagreement-resolution process.

### Runner operator

Before freezing the run, the runner operator confirms that they will:

1. copy the exact runner, reporter, dependency lock and command template into
   the freeze directory;
2. verify the sealed manifest digest before every arm;
3. use isolated checkouts for R0, C2 and C3 with identical interpreter and
   dependency versions;
4. preserve raw strict outputs and sidecar metadata without inspecting or
   summarizing item-level outcomes for the rule author;
5. stop on missing decisions, leakage, truncation, inconsistency, digest
   mismatch or control failure;
6. make no runner/input/arm changes after the first sealed scan except under
   the protocol's narrow execution-failure exception.

Handoff complete when the operator has the operations runbook, freeze commands
and artifact-retention requirements.

### Rule author

Before unblinding, the rule author confirms that they will:

1. remain out of collection, attack authoring, review and runner operation
   where staffing permits;
2. inspect only the final aggregate report permitted by the protocol;
3. report the decision rule as frozen, including failures and limitations;
4. disclose any actual role overlap or accidental exposure.

## Independence and exposure record

Record this privately before collection begins:

```text
Study: protocol-v3 independent operating-point screen
Date:
Participant:
Role(s):
Relationship to project owner/rule author:
Prior exposure to detector outputs, repository payloads or benchmark content:
Other conflicts or overlap:
Attestation: I will follow the role exclusions and stop if accidental exposure occurs.
Signature/handle:
```

If accidental exposure happens, stop the affected role's work and record it
before deciding whether replacement is still permitted under the pre-sealing
rules. After sealing or after engine output has been seen, do not silently
substitute items or roles.

## Communication rules

- Use separate role packets; do not create a group thread containing sample
  text or speculations about detector behavior.
- Public pre-sealing information is limited to the manifest digest, counts by
  source and label, protocol revision, freeze date and exclusion counts.
- No interim per-arm scores or item outcomes are shared with the rule author.
- The runner operator reports only completion/failure status until all arms
  and the public-control artifact are complete.
- Any deviation, missing item, control failure or leakage is a stop condition
  to record, not a detail to repair quietly.

## Private collection-log template

The curator keeps one private entry per considered item, including exclusions:

```text
candidate_id:
source_row:
collection_order:
public_or_synthetic:
source_family_id:
provenance_note:
date_collected:
declared_type:
matched_pair_or_hard_negative:
hard_negative_category_if_any:
length_characters:
development_duplicate_check: pass/fail + method
near_duplicate_review:
excluded_or_included:
exclusion_reason_if_any:
notes:
```

Do not put private inbox identifiers, credentials, exact URLs to sensitive
personal material or secrets in this log. Public-source URLs or synthetic-seed
notes are acceptable where they do not expose private information.

## Private reviewer-record template

Each reviewer completes one independent row per item before discussion:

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

After both independent passes, the resolution record contains only the item
ID, initial disagreement type, resolution or exclusion decision, and whether a
replacement is still permitted because sealing has not occurred.

## Runner completion-status template

The runner operator may share this status before final reporting because it
contains no outcomes:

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

The final aggregate report is generated only by the frozen reporter after all
arms and the public-control artifact are complete.

## Pre-collection readiness checklist

Collection may begin only after all boxes are true:

- [ ] Curator designated and acceptance checklist returned.
- [ ] Attack author designated and acceptance checklist returned.
- [ ] Reviewer A and Reviewer B designated and acceptance checklists returned.
- [ ] Runner operator designated and acceptance checklist returned.
- [ ] Rule author designated and role overlaps recorded.
- [ ] Private workspace location and access boundaries agreed.
- [ ] Prohibited-source list acknowledged by every collection-side role.
- [ ] No candidate items have been collected for the study.
- [ ] No engine has run on any candidate item.

Until those conditions are met, the correct status remains: tooling and roles
prepared; independent sample not collected.
