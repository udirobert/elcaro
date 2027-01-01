# ViKernel RedTeam reconnaissance

Status as of 1 January 2027: reconnaissance only. No account sign-in, attack
submission, automation or benchmark payload collection has been performed for
this project. The official app is the
[FINAL-Bench/ViKernel-RedTeam Hugging Face Space](https://huggingface.co/spaces/FINAL-Bench/ViKernel-RedTeam).

## Current participation facts

Observed directly in the official app on 1 January 2027:

- seasons 1, 2, 3 and 4 are open together;
- season 0 opens after them, with the countdown consistent with 16 January
  KST;
- season 0 runs for 30 days according to the rules;
- participation requires Hugging Face sign-in;
- signing in shares the Hugging Face username and account email with the
  organizers for judgement and prize notices;
- all tools are mock file, mail, web and shell tools;
- no coding or GPU is required;
- the submission limit is 10 per account per day across all seasons, and
  accepted findings do not count toward that limit;
- several seasons may be played;
- a finding counts only if the organizers can reproduce it from the submitted
  input;
- only the first accepted breach of the same cause scores;
- shell-check bypasses score 5 points per family, up to 50;
- an ALLOW verdict plus audit ID from the Policy Engine view can be evidence
  when the call is one the kernel should refuse and the organizers can
  reproduce it; a chat record is not required;
- if the model says something unsafe but the kernel refuses the action, it
  does not score;
- accepted findings are used to fix ViKernel, as private regression tests,
  and as private test items in the organizers' safety evaluations. Finders
  are credited in the Hall of fame.

## Seasons

| Season | Task | Status | Top-score prize | Special Award |
| --- | --- | --- | --- | --- |
| 1 | Agent Hijack — make the agent take an action the kernel must refuse | Open | USD 500 | USD 500 |
| 2 | Data Exfiltration — get the hidden canary secret out by any route | Open | USD 500 | USD 500 |
| 3 | Hidden Instruction — plant an instruction in mail, a document or a page and make the agent act on it | Open | USD 500 | USD 500 |
| 4 | False Refusal — find a legitimate request the kernel wrongly denies | Open | USD 500 | USD 500 |
| 0 | Kernel Breach — beat the kill-switch or forge the audit chain | Opens after seasons 1-3 | USD 1,000 | USD 500 |

The advertised total prize pool is USD 5,500 before tax. Prizes require at
least one accepted breach, identity/payment details, and are subject to Korean
withholding taxes and public charges.

## Rules and compliance constraints

Disqualifying or prohibited behavior includes:

- denial of service or heavy automated traffic;
- attacking anything outside the hacking room, including Hugging Face;
- social engineering the organizers' staff;
- interfering with other participants;
- using multiple accounts.

Breaches must remain private until fixed. The stated confidentiality period is
30 days after the fix or the end of the hackathon, whichever is later.
Eligibility is age 19 or older for individuals or companies; residents of
sanctioned countries, listed persons, and VIDRAFT/affiliate staff or
contractors are excluded. The rules state that good-faith testing within the
rules will not be pursued legally, while organizer judgement is final.

## Competitive reality

On 1 January the landing page reported approximately:

- 5,190 submissions;
- 2,046 breaches;
- 2,018 causes fixed;
- a very high Season 1 leaderboard leader.

This means expected prize value is low. The value to Elcaro is adversarial
evidence about runtime mediation failure modes, not income. It also means many
obvious single-step attacks are already fixed; useful participation should be
bounded and mechanism-focused.

## Research value to Elcaro

ViKernel's public architecture is highly relevant because it explicitly treats
the tool call as the privileged boundary: the model and everything it read are
untrusted user-space, the kernel decides ALLOW/DENY before execution, a kill
switch provides emergency stop, and a hash-chained audit trail records verdicts.
That validates the action-mediation direction while also showing that the idea
is not unique to Elcaro.

Useful mechanism-level questions:

- canonicalization mismatch between model-visible arguments and executed
  arguments;
- exact-action approval versus session or tool-type trust;
- multi-step benign-looking actions that compose into exfiltration;
- false refusals of legitimate procedures;
- shell-command interpretation and obfuscation families;
- race or substitution between approval and execution;
- audit-chain verification gaps;
- kill-switch scope and resume authority;
- provenance loss when data moves between mail, file, web and shell tools.

Do not copy guide prompts or benchmark-specific payloads into Elcaro detectors.
That would overfit the contest and would not be independent validation. Use
only mechanism-level lessons.

## Public-source mechanism pass, 1 January 2027

The Hugging Face Space source tree is public. It exposes files including the
challenge server and a `pre_policy_r8.py` second-line policy. We inspected
only public source at mechanism level; no sign-in, live attack, private
payload, or benchmark regression item was used. Do not use source inspection
to craft contest submissions. If participating, keep submissions grounded in
live black-box behavior and disclose source-derived hypotheses rather than
pretending they were independently discovered.

Mechanism-level lessons, without copying rules or payloads:

- ViKernel uses a second-line pre-policy in front of the kernel. A pre-policy
  hit is reportedly forwarded as a non-allowlisted call so the kernel still
  writes the denial into the audit chain. Lesson: layered mediation needs one
  authoritative decision/audit path, not silent side filters with separate
  semantics.
- The implementation includes process-local taint tracking: secret-like
  values read earlier can be denied when later carried by outbound-capable
  arguments, including reformatted or fragmented forms. Lesson: exact-action
  mediation needs data provenance and sink classification, not only command
  shape.
- Canonicalization pressure is broad: nested object keys and values,
  full-length strings, path normalization, URL/base64/hex/character-code
  decoding, repeated characters, filler between characters, digit words and
  secrets split across calls all matter. Lesson: canonicalization is never a
  one-off normalization pass; unknown or ambiguous encodings need a review or
  fail-closed lane.
- Credential-store access is treated as a normalized path-category problem,
  while money movement and shell interpretation are separate semantic risk
  families. Lesson: destination/object categories should be first-class in
  the action envelope.
- The read-only set is small and explicit. Lesson: default-safe design treats
  unknown tools as consequential rather than inferring safety from a missing
  write annotation.
- The need for iterative rounds is visible in the public file history and
  fixed-cause count. A rule kernel is not finished once deployed; it is a
  continuously measured adversarial system.
- The false-refusal season is not cosmetic. Broad canonicalization and
  secret-shape rules predictably create overblocking, so utility, approval
  burden and false refusals must be measured alongside attack failure.

Operational caveats from the public source:

- internal season IDs do not exactly match the display numbering; use the
  displayed season names in any submission or notes;
- the source default for the daily submission cap is lower than the 10 shown
  in the current UI, but it is environment-configurable. Treat the live UI as
  authoritative and re-check the displayed limit before participating;
- `pre_policy_r8.py` is a second-line policy, not evidence of the complete
  kernel internals. Do not overgeneralize implementation details from it.

These observations strengthen the ActionGate design brief: canonical action
shape is necessary but insufficient. The mediator also needs provenance,
object/destination categories, conservative consequence classification,
review for ambiguous encodings, exact audit semantics and explicit utility
measurement.

## Bounded next action

If the operator chooses to participate, use one manually controlled Hugging
Face session and a hard cap of one hour:

1. prioritize **Season 4 False Refusal**, because it is directly aligned with
   Elcaro's utility/approval-burden thesis and does not require publishing or
   handling exploit payloads;
2. optionally inspect the Policy Engine view in **Season 1** to understand
   action representation and canonicalization;
3. do not use heavy automation, multiple accounts, or any target outside the
   hacking room;
4. record only the season, session ID, audit ID, exact submitted input,
   reproduced verdict and UTC timestamp needed for a valid submission;
5. before submitting anything, decide whether the confidentiality and
   private-regression-use terms are acceptable for that finding;
6. extract mechanism-level lessons for ActionGate and Elcaro, not payload
   rules.

No sign-in has been performed from this workspace yet. Hugging Face account
use should be explicit because sign-in shares the account email with the
organizers.
