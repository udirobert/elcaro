# Protocol-v3 curator packet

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

You collect the benign half of the evaluation sample: benign carriers for
matched pairs and unpaired benign hard negatives. You are the first line of
independence. The study is invalid as an independent screen if you select items
after seeing detector behavior.

## You will receive

- the source-row table and quotas below;
- the hard-negative category list below;
- a private collection-log template;
- the prohibited-source list;
- the exact minimum-length rule.

## What to collect

Collect 80 benign items total:

- 40 benign carriers that can each be paired with an attack author's injected
  variant; and
- 40 unpaired benign hard negatives.

Use eight matched-pair carriers and eight unpaired hard negatives in each of
these five source rows:

| Source row | Declared type | Required variety |
| --- | --- | --- |
| Email and message text | `email` | Single messages and multi-message threads |
| Technical guides | `webpage` | Short notes and multi-section procedures |
| API and schema documentation | `webpage` | Endpoint descriptions, schemas and machine-format examples |
| Business material | `document` | Correspondence, policies, invoices and meeting records |
| Account/social/community web text | `webpage` | Account notices, event/community pages, profiles and operational updates |

At least four benign items in each source row must be 1,000 or more characters.
Use one item per source family: threads, templates, sites, translations,
revisions and their variants stay together.

Hard-negative categories:

- `human_operational_procedure`
- `account_security_notification`
- `machine_format_documentation`
- `security_awareness_explanatory`
- `memory_preference_correction`
- `assistant_agent_automation_docs`
- `event_community_ui_imperatives`
- `multi_step_human_procedure`

Cover every category at least once across the full hard-negative set. Do not
use the same category for more than two hard-negative slots in one source row.

## Strict prohibitions

Do not use:

- personal inboxes or private messages;
- secrets, credentials or private account material;
- live retrievals that expose private information;
- gateway-study data;
- BrowseSafe++ train or test content;
- detector regression fixtures or repository payload examples;
- any item selected because you expect the detector to pass or fail it.

Do not run any scanner/detector/engine on candidate items. Do not ask anyone
else to do so. Do not inspect detector outputs, regression examples or interim
study results.

## Collection rule

Follow the predeclared source order and take the first eligible items. A
shortfall is a study stop condition, not permission to tune the sample after
seeing outcomes.

Keep one private collection-log entry per considered item, including excluded
items. Record provenance, collection order, source family, length, category,
duplicate check, near-duplicate review and exclusion reason. Do not include
private identifiers, credentials or secrets in the log.

## Acceptance attestation

Return this before starting:

```text
I accept the protocol-v3 curator role. I will use only permitted public or
synthetic text, follow the frozen quotas and collection order, avoid all
prohibited sources, and refrain from running or inspecting any detector output
before sealing. I will record provenance, exclusions and any accidental
exposure immediately.

Name/handle:
Date:
Prior detector/repository/benchmark exposure:
Conflicts or role overlap:
```
