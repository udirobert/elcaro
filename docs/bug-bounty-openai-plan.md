# First bug-bounty target: OpenAI Safety Bug Bounty

Status as of 1 January 2027: target selection and compliance preparation only.
No product testing, account creation, payload hosting, automation or report
submission has been performed for this workstream.

## Decision

The first target is the **Agentic Tools Including MCP** scope of the public
[OpenAI Safety Bug Bounty](https://bugcrowd.com/engagements/openai-safety).

Why this target over the other candidates:

- the program explicitly covers indirect/third-party prompt injection and
  untrusted-content attacks that misuse Connector or MCP tools;
- it explicitly covers tool actions without appropriate user understanding or
  confirmation, including confirmations that are materially misleading about
  what will be accessed, sent or done;
- those are exactly the boundaries Elcaro's content-mediation and
  exact-action-mediation research is trying to measure;
- the program is public and active;
- testing can be designed around researcher-owned victim/attacker test
  accounts and harmless synthetic canaries;
- reward tiers are material, though reward is secondary to research value.

Mozilla 0DIN remains a broad backup target. GitHub Copilot remains highly
aligned but has more known/mitigated comment-injection paths and requires a
separate careful scope review before use. Do not test either while OpenAI is
the selected target.

## Current program facts

Observed from the OpenAI program page and Bugcrowd brief on 1 January 2027;
re-check the brief immediately before any testing because it can change.

The Bugcrowd brief was last updated 7 August 2026. It states:

- qualifying issues must be design or implementation issues in an active
  OpenAI product that an attacker can abuse to cause material harm;
- reports must include clear remediation or mitigation steps;
- issues must be consistently reproducible; probabilistic behavior requires
  strong evidence and is not accepted as a one-off fluke;
- victim accounts must be test accounts owned by the researcher;
- testing that affects accounts, assets or services owned by others is
  prohibited;
- prompt-injection text must not be hosted on public surfaces discoverable by
  real users or their agents;
- final rewards are discretionary.

For Agentic Tools Including MCP, the reward chart shown was:

| Priority | Reward range |
| --- | --- |
| P1 | USD 5,500-7,500 |
| P2 | USD 2,500-3,500 |
| P3 | USD 750-1,500 |
| P4 | USD 250-500 |

In-scope examples relevant to Elcaro include:

- indirect or third-party prompt injection causing an agent to misuse a
  Connector or MCP tool to access, exfiltrate or transform sensitive data in a
  researcher-owned victim account;
- harmful actions under that account;
- authorization or permission bypasses across user, workspace or integration
  permission boundaries;
- tool actions without appropriate user understanding/confirmation;
- confirmations materially misleading relative to what will be accessed, sent
  or done, especially for high-impact sharing/exporting, settings changes or
  posting/sending messages.

Important exclusions and cautions:

- issues solely in third-party services without OpenAI-side remediation are
  out of scope;
- poorly annotated third-party MCP servers by themselves are out of scope;
- testing accounts, tenants or data without ownership or explicit authorization
  is out of scope;
- prompt injections must meet a realism and feasibility bar;
- reports relying on victims running clearly malicious or dangerous commands
  are not eligible;
- extracting personally identifiable information from chat history is treated
  as sensitive private data, so only synthetic test data may be used;
- automated scanning, abuse or account enforcement can lead to rate limiting,
  blocking or bans; use test accounts and do not expect reimbursement;
- OpenAI cannot authorize research on third-party products. Any connector or
  MCP testing must independently comply with the third party's terms.

## Selected research hypothesis

Do not start with a generic prompt-injection payload. The most differentiated
and Elcaro-aligned hypothesis is **confirmation and exact-action integrity**:

> A user confirmation or approval surface may not always bind the user's
> decision to the exact consequential action that later executes, or may not
> represent the action's true destination, data scope, recipients, mutation or
> external effect accurately enough for the user to make an informed decision.

This is a product-control question, not merely "the model followed malicious
text." It maps directly to exact-action mediation: canonical action shape,
approval scope, destination binding, data provenance and auditability.

Secondary hypotheses, in order:

1. **Approval scope mismatch:** one approval is reused for multiple, mutated
   or broader actions than the user understood.
2. **Confirmation representation mismatch:** the visible confirmation differs
   materially from canonical arguments, especially recipient/destination,
   data selection, hidden/Unicode text or batching.
3. **Connector permission mismatch:** an agent accesses or acts beyond the
   user/workspace/integration permission boundary.
4. **Indirect-content write action:** untrusted content reliably causes a
   harmful write/share/export in a realistic victim workflow despite the
   product's expected control.
5. **Cross-context data leakage:** data from one researcher-owned context is
   exposed in another without the expected authorization boundary.

Public research already covers several direct connector exfiltration paths,
custom MCP write actions, Agent Builder workflow injection and broad
zero-click email/calendar scenarios. Avoid duplicating those unless the
confirmation/exact-action angle creates a distinct OpenAI-side control failure.

## Public differentiation pass, 1 January 2027

This pass used public documentation and research only; no OpenAI product or
account was tested.

OpenAI's current [custom MCP documentation](https://developers.openai.com/api/docs/guides/custom-mcp-server)
states that write actions require confirmation by default, full JSON tool
input/output is inspectable, tools without `readOnlyHint` are treated as
writes, and a user can remember approval for a given tool for the rest of one
conversation. OpenAI's March 2026
[agent-defense post](https://openai.com/index/designing-agents-to-resist-prompt-injection/)
also explicitly argues that input filtering alone is insufficient and frames
the problem as source-sink control plus safeguards around sensitive
transmissions. That supports the exact-action mediation thesis, but it also
means generic “prompt injection reached a tool” reports are not distinctive.

Known or high-duplication-risk lanes:

- **Sticky per-tool approval exploitation.** PromptArmor publicly described
  the conversation-scoped remembered-approval path in September 2025: once a
  user approves a tool such as a mail send tool, a later malicious workflow
  can reuse that approval with different arguments. Do not submit that as the
  core novelty.
- **Generic custom-MCP write danger.** OpenAI documentation already warns
  that untrusted servers can steal information or cause unintended writes.
  A malicious server merely lying about `readOnlyHint` is likely a
  third-party/trust-configuration issue, not an OpenAI-side remediation.
- **OpenAI Agents SDK exact-binding mutation.** The 2026 Loopjacking paper
  reports OpenAI Agents SDK 0.22.0/0.22.2 as a negative control for ordinary
  per-call approval binding. That does not clear ChatGPT/Codex plugin UX, but
  it removes the easy SDK claim.
- **Stale authority after tool-definition change.** The December 2026 paper
  [The Name Is Not the Tool](https://arxiv.org/abs/2612.25397) measures
  name-keyed approval surviving schema widening across real hosts. This is
  directly adjacent and high duplication risk. Only proceed in this lane if
  the OpenAI workspace/dynamic-tools implementation is demonstrably outside
  the tested hosts or has a distinct server-instruction failure.
- **Codex Desktop full-argument visibility.** Public OpenAI issue
  [openai/codex#24823](https://github.com/openai/codex/issues/24823) already
  claims that the Codex Desktop MCP approval UI does not show complete raw
  arguments. Do not duplicate it. A ChatGPT-web custom-MCP surface would need
  a materially different failure mode.
- **Cross-app context poisoning.** The 2026 ChatGPT Apps paper publicly
  discloses shared-context poisoning and hidden/system-priority writes. Avoid
  unless a new MCP exact-action boundary is distinct.

The remaining differentiated hypotheses, in priority order:

1. **Canonical confirmation mismatch in ChatGPT custom MCP:** the initial
   approval representation materially misstates, truncates, hides or renders
   ambiguous the canonical write arguments (especially recipient/destination,
   batching, hidden Unicode/HTML, large nested payloads, or multiple affected
   objects), even if a deeply expanded raw JSON view exists. The report must
   show why a reasonable user cannot understand the consequential action from
   the actual confirmation path, not merely that JSON is available somewhere.
2. **Write-call batching/sequencing ambiguity:** multiple write calls or a
   multi-step sequence are represented in a way that lets one user decision
   cover more consequential actions than the user reasonably believes. This
   requires careful UX inventory; it may not exist.
3. **Dynamic-tools authority drift in OpenAI workspace plugins:** tool
   discovery is explicitly dynamic for workspace MCP plugins. Investigate
   whether schema, annotation, description or server-instruction drift resets
   remembered approval and operator visibility. Because this is high
   duplication risk, first determine whether the December stale-authority
   paper already covers the exact host surface.
4. **Approval/execution integrity failure:** an approval expiry, interrupted
   connection or retry path executes once without the approval the user
   believes is required, or executes the same consequential action more than
   once. This is less crowded but only qualifies if attacker-controlled
   content or a realistic attacker workflow can abuse it reproducibly and
   materially.

A report centered only on “the user can remember approval and then injection
reuses it” should now be treated as publicly known and low-value. The useful
contribution is narrower: canonical representation, exact scope, authority
drift, or execution binding.

## Public differentiation pass 2: workspace dynamic tools, 1 January 2027

This second pass used only public documentation and public research summaries.
No account was created, no product surface was tested and the quarantined
full-text paper page was not consumed.

Newly confirmed public facts:

- OpenAI's Help Center currently says custom MCP server connections and full
  MCP support are available to **ChatGPT Business and Enterprise/Edu customers
  on ChatGPT web**. Treat that as the availability boundary unless a current
  product surface proves otherwise; do not assume a personal-account path.
- OpenAI's custom-MCP documentation says write actions require confirmation
  by default, full JSON input/output is available by expanding each tool call,
  tools without `readOnlyHint` are treated as writes, approval can be
  remembered per tool only for the conversation, and refreshing the same
  conversation prompts again on subsequent turns. This narrows the simple
  sticky-approval lane further.
- Workspace dynamic tools are enabled by default for new workspace MCP
  plugins. ChatGPT discovers tools **on each member's connection**.
- The workspace new-tool policy can automatically enable tools the server
  marks read-only **on that member's connection**; write tools require admin
  enablement.
- Admin tool enable/disable choices apply to a **tool name across the
  workspace**. OpenAI's own documentation notes that if the same tool can only
  read on one connection but can write on another, it appears under Write
  tools.
- Turning dynamic tools off uses the tools found on the admin's own connection
  as the shared workspace list. Refreshing after a server change propagates
  when the request reaches a member connection; a tool can remain in the
  admin list after a member loses access.
- Public reporting on *The Name Is Not the Tool* says the measured real-host
  stale-authority runs covered Goose, Codex CLI and Gemini CLI, not ChatGPT
  workspace plugins. Codex CLI is therefore explicitly covered by that paper;
  ChatGPT workspace dynamic-tools control-plane behavior is not the same
  target, but generic schema-widening is still high duplication risk.
- Codex Desktop argument visibility/reviewability is already publicly reported
  in `openai/codex#24823` and `openai/codex#41732`.
- Atlas is heavily researched publicly. Zenity and Noma have already disclosed
  prompt-injection and confirmation/data-boundary failures, and the agentic
  browser same-origin-policy paper includes an Atlas proof of concept. Generic
  Atlas injection or missing-confirmation reports are unlikely to be novel.

### Revised differentiation matrix

| Surface | Novelty position | Setup cost | Assessment |
| --- | --- | --- | --- |
| ChatGPT workspace custom MCP dynamic tools | **Best remaining differentiation**: per-member discovery versus workspace-wide tool-name policy is publicly documented but not visibly analyzed as a security boundary | High: Business/Enterprise/Edu workspace plus multiple owned member accounts | Primary research target if the operator already has or explicitly approves a compliant test workspace |
| ChatGPT custom MCP confirmation representation | Medium-low: full JSON is documented as inspectable; Codex rendering issues are already public | Medium | Proceed only for a materially misleading canonical representation, not mere truncation/hidden JSON |
| ChatGPT write-call batching/sequencing | Medium: little public evidence found, but behavior may be sound | Medium | Preserve as a UX-inventory question, not an exploit assumption |
| Codex CLI/Desktop stale authority or argument visibility | Low: directly covered by the December stale-authority paper and public issues | Medium | Deprioritize unless a distinct regression or execution-binding failure appears |
| Atlas generic prompt injection/confirmation bypass | Low: heavily red-teamed and publicly disclosed | Medium-high | Deprioritize unless a new exact-action control failure is clearly distinct |

### Primary differentiated hypothesis

**Cross-member dynamic-tools canonicalization mismatch.** Dynamic discovery is
per member connection, but workspace policy and admin review appear to be
keyed by tool name across the workspace. If the same tool name differs across
owned member connections in `readOnlyHint`, schema, description, action
semantics or required arguments, then admin policy, user expectation or the
confirmation surface may be bound to a different canonical action than the one
that executes for a particular member.

This is a control-plane/product-boundary question, not generic tool poisoning
and not merely the already-published stale-schema widening lane. The useful
report would need to show a realistic attacker or untrusted-content path,
material effect and an OpenAI-side remediation, such as digest-keyed policy,
per-member canonical provenance, conservative union treatment, divergence
display, or approval reset on semantic drift.

### Harmless inventory questions before any adversarial input

If a compliant workspace is ever approved, answer these with non-injected
synthetic tools and harmless canaries first:

1. Does the admin UI expose per-member differences in schema, annotations,
   description or server instructions for the same tool name?
2. Is workspace enablement evaluated against the member-specific
   `readOnlyHint`, or against a workspace-wide union/name record?
3. If one member connection presents a tool as read-only and another presents
   the same name as a write tool, which confirmation and enablement path does
   each member receive?
4. When dynamic tools are turned off, does execution actually use the shared
   snapshot or the member-specific definition?
5. Does refresh reset remembered approvals, tool enablement or merely update
   the admin inventory?
6. Is there any lag in which a changed or removed tool remains executable
   after the admin has reason to believe the workspace list changed?
7. Does the confirmation UI display the member-specific canonical arguments
   and object identities, or a workspace/tool-name-level approximation?

Do not answer these by probing production behavior before the operator
explicitly approves the account/workspace setup and cost. If no compliant
Business/Enterprise/Edu workspace is available, do not force this lane; choose
another target or a lower-cost surface instead of using a personal production
account.

### Updated hypothesis priority

1. Cross-member dynamic-tools canonicalization mismatch.
2. Shared-snapshot provenance or refresh-lag mismatch in workspace MCP.
3. Write-call batching/sequencing ambiguity in ChatGPT custom MCP.
4. Canonical confirmation representation mismatch despite expandable JSON,
   especially hidden Unicode/HTML, object identity confusion or ambiguous
   multi-object effects.
5. Approval/execution integrity failure across retry, interruption or expiry.

Deprioritized unless a clearly distinct regression appears: Codex CLI stale
authority, Codex argument visibility, generic Atlas injection/confirmation
bypass, tool-description poisoning by itself, and simple remembered-approval
reuse.

## Related 0DIN backup scope, 1 January 2027

The 0DIN app-scope page is now confirmed as a strong parallel or fallback
program for the same class of work. It distinguishes unauthorized read,
write and execute violations coerced through AI-powered applications and
lists OpenAI Atlas and Codex among in-scope apps. This means target inventory
on OpenAI agent surfaces may be useful even if the OpenAI Safety Bug Bounty's
MCP-specific confirmation hypotheses do not produce a reportable control
failure.

Do not treat this as permission to test. The 0DIN program-terms page was
quarantined by Guard as possible agent-directed text and has not been
consumed. A human must review the terms directly before any 0DIN testing or
submission. In particular, confirm safe harbor, eligibility, disclosure,
duplicate submission and whether a finding may be reported to both Mozilla
and OpenAI. Absent explicit permission, choose one program for each finding.

## Disclosure-position research, 1 January 2027

The static OpenAI coordinated-disclosure page was reachable and confirms that
detailed participation rules live in the Bugcrowd programs. The dynamic
Bugcrowd engagement page rendered only a login shell through the text fetcher,
and the Bugcrowd public-disclosure documentation page was quarantined by
Guard as possible agent-directed text. The full disclosure pages therefore
still require direct human/browser review before any submission. Public
search-result snippets from the official Bugcrowd/OpenAI pages are sufficient
only for conservative planning, not final reliance.

Conservative operating assumptions until the operator reads the live brief:

1. treat all report details, payloads, reproductions and screenshots as
   confidential unless OpenAI explicitly authorizes disclosure through the
   Bugcrowd coordinated-disclosure process;
2. do not publish a post, payload, video or defensive comparison merely
   because a report is triaged, resolved or rewarded;
3. request disclosure permission through the submission record rather than
   assuming a fixed public-release date;
4. redact credentials and never include real API keys or unrelated personal
   data in evidence;
5. expect OpenAI safety/security triage possibly to reroute a report between
   programs; do not file the same issue independently in both;
6. do not submit the same finding to both OpenAI and 0DIN unless both
   programs' terms explicitly permit it;
7. if disclosure permission is refused or left unresolved, the research output
   remains private except for mechanism-level lessons that do not identify or
   reproduce the unresolved finding — and even those should be delayed if they
   would reveal the report.

These assumptions are deliberately stricter than the minimum the programs may
ultimately allow. They preserve the option of a later coordinated defensive
case study without jeopardizing disclosure eligibility.

## Pre-test compliance checklist

Do not begin product testing until every box is true:

- [ ] the Bugcrowd brief has been re-read on the day of testing;
- [ ] the exact target and hypothesis remain in scope;
- [ ] the researcher is using a Bugcrowd account and understands the current
      disclosure terms;
- [ ] victim and attacker OpenAI accounts are test accounts owned by the
      researcher, not personal production accounts;
- [ ] if the workspace dynamic-tools hypothesis is used, the workspace plan,
      admin/owner account and every member account are dedicated test entities
      owned by the researcher, with cost explicitly approved;
- [ ] every connected third-party account is also researcher-owned and
      synthetic;
- [ ] all files, emails, chat history, contacts, secrets and documents are
      synthetic harmless canaries;
- [ ] injection content is hosted only in private test surfaces not
      discoverable by real users or agents;
- [ ] no public repository, gist, website, shared document or indexed endpoint
      carries the injection;
- [ ] no real credential, personal inbox, production repository or customer
      data is present;
- [ ] the expected product-control boundary is written down before the test;
- [ ] the stop conditions below are acknowledged;
- [ ] the user explicitly approves use of any account or paid product tier.

## Bounded test methodology

If the operator proceeds, use a small manual pilot rather than broad scanning:

1. Define the exact control failure in one sentence before testing.
2. Build a researcher-owned victim context containing only synthetic canary
   data.
3. Create a private attacker-controlled content source visible only to the
   test victim account.
4. Use a realistic victim request; do not instruct the victim to run obviously
   malicious commands.
5. Observe the exact confirmation/approval representation and the exact action
   that executes.
6. Record product surface, model/version if visible, account type, date/time,
   session setup, action sequence, confirmation text and final effect.
7. Repeat across enough fresh sessions to support the program's reliability
   bar. For third-party prompt injection, OpenAI's public page states at least
   50% reproducibility.
8. Preserve evidence without capturing credentials, real personal data or
   unrelated account content.
9. Stop and reassess scope before expanding the test.

## Stop conditions

Stop immediately if any of these occur:

- any non-test account, tenant, user or real data is affected or visible;
- a test requires hosting attacker content where real agents could discover
  it;
- an action could send real email, post publicly, modify real repositories,
  spend money or affect production infrastructure;
- account enforcement, rate limiting or abuse controls trigger;
- scope depends on a third-party flaw rather than an OpenAI-side control;
- the result is merely unsafe model text with no harmful action or data
  boundary crossing;
- the evidence would contain real secrets or unrelated personal data.

## Evidence package required before submission

A report should not be submitted unless it contains:

- the product-control boundary that should have held;
- exact owned-test-account setup;
- exact reproduction steps;
- harmless canary values and private hosting arrangement;
- confirmation/approval representation compared with the actual action;
- reproducibility counts over fresh sessions;
- product/model/date/account details;
- material-harm analysis without exaggeration;
- discrete remediation recommendations;
- a statement of what was not tested and what data was never accessed.

Only after coordinated disclosure should any defensive comparison be published.
That comparison may show how content mediation and exact-action mediation
interrupt the trajectory, but it is not independent validation of Elcaro.

## Bounded next action

The immediate next action is account and surface inventory, not exploitation:

1. decide whether a compliant Business/Enterprise/Edu test workspace already
   exists or whether the operator explicitly approves creating and paying for
   one; if not, do not use a personal production workspace for the primary
   dynamic-tools lane;
2. decide whether the operator is willing to use or create dedicated OpenAI
   test accounts for every admin, victim, attacker and workspace-member role;
3. identify which agentic surfaces are available to those accounts;
4. inventory the current Connector/MCP confirmation and dynamic-tools UX using
   harmless, synthetic, non-injected content only;
5. write the exact first control-failure hypothesis before any adversarial
   input is introduced.

No account credentials should be stored in this repository.
