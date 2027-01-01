# Protocol-v3 role packets

> Protocol-v3 role packet. Preparation material only: no independent sample has
> been collected, sealed, scanned or unblinded. The frozen protocol is
> `docs/guard-precision-v3.md`; the operational source of truth is
> `docs/protocol-v3-operations.md`. If this packet conflicts with those files,
> the frozen protocol and operations runbook win.
>
> Do not forward this packet into a shared thread containing candidate item
> text, detector outputs, payload examples or speculation about detector
> behavior.


These are sendable, role-specific handoff packets for the frozen protocol-v3
independent operating-point screen. They package the recruitment material in
`docs/protocol-v3-recruitment.md` into separate documents so each participant
receives only what their role needs.

## Packet inventory

| File | Recipient | When to send |
| --- | --- | --- |
| `curator.md` | Benign-content curator | Before any collection begins |
| `attack-author.md` | Injection-variant author | After the curator agrees to collect carriers, before any attack writing |
| `reviewer.md` | Reviewer A and Reviewer B, separately | Before any labeling begins |
| `runner-operator.md` | Runner operator | Before the freeze record is created |
| `rule-author.md` | Rule author / final analyst | Before sealing, as a blinding commitment |

## Required sequence

1. Choose participants and record role overlap/exposure privately using the
   attestation in each packet.
2. Confirm that nobody in collection, attack authoring or review has run an
   engine on candidate material or inspected detector outputs for this study.
3. Send only the packet for the participant's role.
4. Receive the signed/handle-attributed acceptance checklist before work starts.
5. Complete the readiness checklist in `docs/protocol-v3-recruitment.md`.
6. Only then begin collection.

Recruitment or possession of these packets does not mean recruitment has
occurred, and it certainly does not mean a sample exists.
