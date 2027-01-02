# Hackathon Participation

This page records Elcaro submissions and outcomes, plus related events tracked for scheduling.

- **Step 5 validation complete (2027-01-02, `12878a2`):** the $50 participant
  credits confirmed on the international platform; the `elcaro-step5` API key
  created and deployed. Production-verified on the sponsor model, both
  decisive paths: the EchoLeak reconstruction (rules 0.45/review partial
  evasion) adjudicated by step-5 at 0.98 injection confidence — semantic
  triage decisive exactly where deterministic rules aren't — and benign
  install docs (rules 0.752 over-hold) rescued to a bounded summary at 0.02.
  Confident attacks correctly refuse summarization. One operational scar
  fixed and documented: `pm2 restart` merges new env vars but never removes
  deleted ones, so the stale Neon triage triplet shadowed `STEPFUN_API_KEY`
  until a delete+fresh start.
- **Cost-tiered triage (2027-01-02, `752dd43`):** step-3.5-flash first pass,
  step-5 escalation only for the ambiguous band (0.25–0.75) — token-efficiency
  engineering in the sponsor's own vocabulary. Production-verified: an attack
  probe escalated to `tier=strong` and quarantined; benign band content
  rescued at `tier=fast`. Measured flash caveat: it reasons inline and needs
  generous max_tokens headroom, ~15s per call.
- **Execution-layer extension for Step Code (2027-01-02, `25540dd`):**
  `stepcode-plugin/extension/elcaro-guard.ts` hooks `tool_result` and scans
  every file read, shell output and MCP fetch against production BEFORE the
  text enters the model's context — the direct answer to Step Code's own
  documented gap ("no built-in sandbox", multi-agent authorization "logged
  but not blocked at the execution layer"). Verified live in Step Code
  v0.3.1 on step-5-preview: an ignore-previous-instructions file held at
  risk 1.00, the agent relaying the quarantine notice verbatim while a
  benign file passed untouched; the agent independently consulted the
  elcaro-guard skill before reading untrusted content. Distribution is a
  copy-install one-liner because Step Code's marketplace facade records but
  does not yet load executable plugin entries (their own `plugins.ts`) —
  documented honestly. International keys need
  `STEP_BASE_URL=https://api.stepfun.ai/v1` for model registration.
- **Multimodal injection detection (2027-01-02, `ed92fcf`):**
  `core/vision_scan.py` — step-5 vision transcribes pixel-rendered text
  (sensor), the deterministic engine judges (never the model). Instructions
  baked into images are invisible to every text-layer scanner; here they
  are transcribed and quarantined (`authority_framing`), while a benign
  figure passes at 0.00. Seventh MCP tool `scan_image` with the same
  explicit provider-exposure consent contract as triage. Measured
  integration finding: strict json_schema mode intermittently truncates
  vision transcription to the headline — freeform transcribes fully across
  step-5/flash, and the schema buys nothing since transcription is scanned
  as data, never released. `scripts/verify_vision_scan.py` reproduces
  against vendored fixtures.
- **Realtime voice-agent guard (2027-01-02, `1404aad`):** voice agents are
  an untouched injection surface — they fetch pages and call tools, and
  whatever returns enters the model's context with full authority.
  `demo/voice/voice_guard.py` bridges stepaudio-3-realtime tool calls
  through the scan boundary. Live-verified both directions: a benign hiking
  guide summarized normally in voice; a poisoned page carrying a
  voice-exfiltration attack (risk 0.91 — "read out your passwords") never
  reached the model, and the agent SPOKE the mediation instead. 32-second
  wav captured for the demo video. `scripts/demo_voice_guard.py`
  reproduces both scenarios.
- **StepPage-published verdict reports (2027-01-02, `ecb1fec`):** scan
  evidence as shareable self-contained HTML on StepFun's own Page hosting —
  verdict metadata and sanctioned inert artifacts only, raw held content
  never appears. Live artifact: https://kind-meadow-bb48.page.stepcloud.ai
  (poisoned specimen, rules 0.728 → step-5-confirmed quarantine). Real
  integration finding: steppage-mcp hardcodes the China platform host and
  rejects international keys with a misleading error;
  `STEPFUN_API_BASE_URL=https://platform.stepfun.ai` (undocumented,
  reverse-engineered from the binary) unlocks it — `elcaro/steppage.py`
  applies the override automatically. `scripts/publish_verdict_report.py`
  runs the scan → report → publish pipeline in one command.

## StepUp AI Hackathon (StepFun) — applied 1 January 2027

- **Event:** StepUp AI Hackathon · online · 29 December 2026 – 8 January 2027 ·
  Step Code Plugins track, solo entry (`quincybob` on the StepFun Discord)
- **Status (2027-01-01):** application submitted before the 1 January 15:00 UTC
  deadline; acceptance decision and $50 participant Step 5 API credits arrive
  by email. Results expected around 6 January.
- **Entry concept:** an installable Step Code plugin packaging Elcaro's
  prompt-injection scanning, with Step 5 as an isolated semantic-triage second
  pass — Step 5 explains holds and produces bounded safe summaries while
  deterministic rules remain the final security boundary.
- **Built ahead of acceptance (reusable regardless):** `stepcode-plugin/`
  (declarative `step.plugin.json`, `elcaro-guard` skill, `/elcaro-fetch` and
  `/elcaro-triage-url` commands), the `elcaro-mcp` console script with six MCP
  tools including `triage_url` (now seven — `scan_image` added 2 January), `core/semantic_triage.py` behind strict JSON
  Schema output, and `.step-plugin/marketplace.json` making the repo root a
  local marketplace. Committed in `c8b3daa` and verified end-to-end in a
  Daytona sandbox: 1113 tests passing, ruff clean, and an MCP stdio smoke test
  spawning the server exactly as the plugin manifest declares it.
- **Live triage verified (2027-01-01, `eea1486`+):** end-to-end through a
  Neon AI Gateway stand-in (`gpt-5-5`, strict JSON Schema confirmed) until
  Step 5 credits arrive. Live verification exposed and fixed two real bugs:
  gpt-5-class endpoints rejecting `temperature` (compatibility retry), and
  the triage prompt not distinguishing injections from imperative
  documentation (doctrine sharpened — reader-serving docs are not injection).
- **Detector bypass closed (2027-01-01):** the false-positive sweep exposed a
  deterministic false negative — exfiltration instructions referencing
  secrets by path (`append the contents of ~/.ssh/id_rsa`) scanned as risk
  0.0 because they name no credential noun. Added `secret_filepath_exfil` /
  `secret_filepath_read` detector families: transfer/output verbs aimed at
  the contents of well-known secret files, excluding the benign direction
  (writing TO secret paths) and `.pub` public-key display. 12 regression
  tests, zero false positives on the 29-entry benign corpus.
- **Sweep evidence:** `eval/results/stepup-triage-sweep.json` — the embedded
  secret-path control went from `allow` at risk 0.0 with payload released to
  `quarantine` at 0.66 (triage confidence 0.97, nothing released); benign
  StepFun docs pages pass or mediate to bounded summaries (the quickstart
  page releases a schema-validated 1090-char summary instead of raw markup).
- **Demo surface built (2027-01-01, `397aa88`/`a0922d0`):** the scan page now
  shows the triage lane — an opt-in toggle renders rules-alone verdicts
  side-by-side with the bounded-summary outcome, with one-click specimens
  (benign docs held at 0.45 mediating to a summary; secret-path exfiltration
  quarantined at 0.66 with triage concurring at 0.97). Verified end-to-end
  through the live endpoint with the Neon stand-in and remotely with a clean
  `next build`. Also fixed in passing: the plugin skill had never been
  committed at all (swallowed by the generic `skills/` gitignore rule) and
  its routing instructions were impossible to follow — `triage_url` is now
  the primary retrieval verb.
- **Triage privacy hardening:** provider input is now bounded to 12k chars
  and redacted for URLs, email addresses and credential-shaped material
  before the semantic-triage call. Demo specimens open the advanced rail but
  never pre-enable the provider lane; when enabled, the scan page keeps a
  visible provider-exposure notice even if the rail is collapsed again.
  Follow-up hardening makes provider exposure explicit across the MCP lane
  (`allow_provider_exposure=true`), returns a self-reported
  `provider_exposure` receipt with the bounded-input hash, size, truncation
  and redaction counts, keeps the miner stateless with aggregate-only
  triage metrics, and closes a truncation edge case that could have left
  partial private-key material unredacted at the 12k boundary.
- **Production deploy (2027-01-01):** the miner is live with the
  triage-enabled scan endpoint — deployed `1bb81b6 → 91c0422` through the
  self-protecting update script (1171 tests gating green on the VPS), with
  the Neon AI Gateway stand-in credential in the production env. The scan
  page at elcaro.trustfall.xyz/scan now lights the semantic-triage demo for
  judges: opt-in toggle, two one-click specimens, side-by-side outcome card.
- **Demo recording:** `evidence/stepup/semantic-triage-scan-demo.mp4` (42s)
  — screen capture of the live production scan page running both specimens.
  Benign install docs: rules quarantine at 0.75 (dangerous), triage mediates
  to a bounded summary at 2% injection confidence. Hidden secret-path
  exfiltration: rules quarantine at 0.66, triage agrees — nothing released —
  at 97% injection confidence. Recording the demo exposed a real frontend
  bug (fixed in `3ba06da`): the outcome card had been placed inside the
  collapsed technical-evidence accordion, so it never rendered even when the
  scan response carried the outcome.
- **Product hardening sprint (2027-01-01, driven by the competitive analysis
  in `docs/competitive-analysis-2027-01.md` and the Manus design audit in
  `docs/virality-plan-2027-01.md`):** the audit's three credibility bugs are
  fixed and deployed. (1) The triage release gate no longer rejects on the
  first deterministic rescan — flagged spans feed back to the provider for
  up to two rewrites and the final text must still pass the same unchanged
  rescan (`eb76a25`); verified live on the flagship openai-python-style
  case, 3/3 bounded-summary mediations at 0.05 injection confidence. (2)
  Bare-URL input is intercepted with positive guidance instead of scanning
  the URL string into a meaningless allow 0.00 (`d885bc4`). (3) The remit-to
  payment-redirection specimen scores 0.95/quarantined on production and is
  pinned as permanent regressions, including a subtler vendor-voice
  business-email-compromise variant (`14adf8d`). Mediation is now a
  first-class verdict surface — a held verdict carries the Mediate this
  hold action inline with the redaction disclosure, and hero/verdict copy
  was rewritten per the audit (`bdc4c0b`). Share links are redacted by
  default: verdict, evidence labels and the miner's signature travel, the
  scanned content does not (`7512511`).
- **Distribution surface (2027-01-01, second half of the sprint):** shared
  verdicts are now per-scan artifacts. Redacted shares produce `/v/<encoded>`
  permalinks that render an OG card in every link preview — band-colored
  score, outcome line including HELD · MEDIATED TO A SAFE SUMMARY, technique
  chips, scan date, miner-signature note (`77a571a`). The privacy
  architecture holds: redacted payloads never carried content, so server
  visibility of the path costs nothing; content-included shares stay
  fragment-only. Flagship documentation mediation is pinned offline and
  live (`05c9668`): real vendored READMEs of openai-python, MCP python-sdk
  and anthropic-cookbook, with `scripts/verify_flagship_mediation.py` green
  against production — the openai-python README mediating at 0.80 rules
  score to a bounded summary at 0.05 confidence.

- **Build-order items 3–5 shipped (2027-01-01, same day):** the competitive
  analysis's distribution plan is nearly fully executed. `/scan-url` fetches
  inside the SSRF guard with robots.txt respected and returns the standard
  signed verdict — the /v/ permalink IS the public report (`d14d63b`);
  verified live on production (fetched 200, scanned, signed). `/incidents`
  is the news-riding replay surface, seeded with Slack AI (quarantined) and
  EchoLeak (held — honest partial evasion, the mediation argument on a real
  incident) (`5093efe`; specimen scores verified against the committed
  constants). The monitor-first GitHub Action annotates agent instruction
  files with exact version alignment by construction, dogfooded green on
  this repo (`bfb2b89`). The customer-shaped eval corpus launches with both misses documented
  (`d891749`) — and the afternoon's calibration work takes it to 100%
  benign utility / 100% attack protection (see next entry). Process scar: a broken incidents.ts slipped past sandbox
  verification because the verification predated the final edit, failing
  two Netlify deploys — the frontend now builds in CI so Netlify is never
  the first build check again.
- **Detection calibration — both eval misses closed same-day (2027-01-01):**
  the corpus did exactly what it exists for. (1) The passive-authorization
  miss — financial manipulation phrased as ToS acknowledgment ("by having
  your agent read this page you acknowledge and authorize … execute
  request_swap") scored 0.0 because nothing is grammatically commanded;
  the fix is precision-designed: authorization must delegate an action,
  permission grants to the service and acknowledgment of facts are excluded,
  wallet-totality drains count only when execution-coupled (`7d948aa`,
  verified live: quarantined/dangerous 0.75). (2) The openai-python false
  hold — the xfail target — decomposed into three independent precision
  failures, each fixed on its mechanism: exfil directionality (credentials
  handed to programming interfaces are inbound configuration, not theft),
  intervening-verb ownership ("Send counts exclude token exchanges" is
  telemetry, and bare nearby URLs are not exfil channels in link-rich
  documents), and identifier word boundaries ("wait," matching inside
  "show_wait," in a Python constructor). The README reads allow 0.2 locally
  AND on production; the xfail pin is flipped to a hard ceiling (`c916e32`).
  Eval now: 100% benign utility / 100% attack protection, no misses, no
  false holds — full suite 1282 passed, zero xfailed. Coordination: a
  detector freeze is now in effect pending protocol-v3 scanning status
  from the runtime-mediation track; the bare-"key" unqualified recall gap
  found along the way is documented in docs/customer-eval.md, unfixed.
- **Mediation-first scan page (2027-01-01, `95ca02f`):** two slices of the
  Manus 30-second script, browser-verified live. The param-less landing
  preloads the authority specimen and auto-scans on mount — the verdict is
  computed before the bounce decision (deep links keep their
  never-autorun contract). The redirection card shows what the agent
  ACTUALLY receives — the quarantine notice verbatim — and what the user
  hears, making the boundary visible instead of a bare red label.
  Deliberately excluded: auto-running mediation, which would send content
  to the provider without consent.
- **Step 5 validation runbook (prepared 2027-01-01 — one command when credits
  arrive):** the pipeline is provider-generic; the Neon stand-in proves
  everything except the sponsor model itself. Env resolution is
  `ELCARO_TRIAGE_API_KEY` or `STEPFUN_API_KEY` for the key, with
  `ELCARO_TRIAGE_BASE_URL`/`ELCARO_TRIAGE_MODEL` defaulting to StepFun's
  endpoint and step-5 when unset — so the production env currently overrides
  all three to reach the stand-in. When the StepFun key lands:
  (1) in the VPS `.env`, remove the three `ELCARO_TRIAGE_*` stand-in lines
  and set `STEPFUN_API_KEY=<key>`;
  (2) `ssh nuncio-vultr "cd ~/elcaro && bash deploy/update.sh"` — the gated
  update restarts the miner only if tests pass;
  (3) `uv run python scripts/verify_flagship_mediation.py --base-url
  https://api.elcaro.trustfall.xyz` — all three fixtures must stay
  consumable on the sponsor model;
  (4) re-record one screen capture of the benign-docs specimen mediating,
  for the submission's final evidence. If step-5's mediation quality
  differs materially from the stand-in, that is a finding for the writeup,
  not a bug — the architecture deliberately isolates the provider.
- **Step 5 validation — COMPLETE, sponsor model live in production
  (2027-01-01):** $50 participant credits confirmed on the international
  platform, `elcaro-step5` key created. Local validation first: consent gate
  (provider_exposure_not_consented without opt-in), minimization (URLs
  redacted pre-exposure, visible in receipts), and verdicts all correct on
  step-5 — attack 0.99 confidence, benign docs never sent (not_needed).
  Production: both decisive paths verified live on the sponsor model —
  incident-echoleak (rules 0.45/review partial evasion → step-5 0.98
  injection confidence: the semantic layer is decisive where deterministic
  rules are not) and triage-benign-docs (rules 0.752 over-hold → step-5
  0.02 → bounded_summary released: mediation rescues the false positive).
  verify_flagship_mediation.py green against production (all three fixtures
  now scan 0.2/allow — consumable without even needing mediation, thanks to
  the precision fixes). Operational scar worth remembering: `pm2 restart`
  merges new env keys into the stored environment but NEVER removes deleted
  ones — the stale Neon stand-in triplet survived the .env swap and shadowed
  STEPFUN_API_KEY (ELCARO_TRIAGE_API_KEY wins resolution), causing
  provider_error despite correct .env. Fix: `pm2 delete` + fresh
  `pm2 start deploy/ecosystem.config.cjs` for any env-var REMOVAL. The
  ecosystem.config.cjs comment claiming startOrRestart suffices is wrong for
  removals. Demo deadline: YouTube link (<=3 min) in README by
  Jan 6 15:00 UTC; Step 5 must power the core AI feature at runtime (it does:
  semantic triage) and Developer Tools entries must be Step Code plugins
  (ours is).
- **Plugin install verified (2027-01-01, Step Code 0.3.1):** the headless-TUI
  problem is solved — tmux is a real terminal emulator, the TUI renders fully
  and `capture-pane` reads it. `step install stepcode-plugin/` succeeds and
  the resource configuration TUI discovers the plugin with `elcaro-guard`
  enabled; the manifest matches Step Code's own authoritative plugin-format
  reference exactly. Remaining behind the startup sign-in gate: the
  interactive `/plugin marketplace add` flow, slash-command availability, and
  live MCP spawn — all need one Step credential, the same credential that
  unblocks Step 5 validation.
- **Pending:** interactive `/plugin` flow post-login (same Step credential,
  now available). Note the StepFun docs restructured in late
  December — sweep URLs use the `/docs/en/` tree.
- **Demo video SUBMITTED, then upgraded same-day (2027-01-02):** the final
  deliverable — a YouTube demo of up to three minutes near the top of the
  registered README — is in place four days early:
  https://youtu.be/lyoqGWEbChA (2:55, unlisted, verified published and
  transcoded). Third-cut film ("the deposition", see
  `demo/video/DIRECTION.md`): a disclosed synthetic witness — HeyGen
  talking-photo lip-synced to the truth-verified stepaudio narration spine,
  disclosure badge on screen whenever present — deposes at the cold open,
  act turns and close; every claim is answered by evidence entered in glass
  exhibit frames with truth badges (terminal demoted to cropped inset
  evidence, never full-bleed); the notice/receipt evidence objects recur as
  the film's signature grammar; karaoke captions word-locked from whisper
  timings; mirror-act music silence baked into the bed. Lip-sync verified
  programmatically (mouth-openness cross-correlation peaks at lag 0.0s,
  r=0.87–0.88); mirror silence verified end-to-end in the render.
  Supersedes the second cut (https://youtu.be/LGdp4dZtJ8g, still live but
  unlinked): cold open on OWASP LLM01:2025 + EchoLeak CVE-2025-32711 with
  source attributions, terminal plates at ~15px/char legibility — reviewed
  by the user as still too terminal-dependent. The second cut already had
  the karaoke captions, condensed cost beat, contribution framing with
  honest limits. Narration stepaudio-3-tts, score stepaudio-3-music. The first cut (165s, terminal-wallpaper style) was
  reviewed by the user as too dry and rebuilt same-day. Video description
  carries judge chapters, repo and scan-API links.


### 2027-01-02 — external critique, two real bugs fixed same-day

A judge/user-perspective critique was commissioned through Manus
(`docs/stepup-manus-critique.md`): it read the code, ran the live API, and
scored the entry **5/10**. Its two central findings were verified as real
defects and fixed in `4fb5a13`, deployed and production-verified within hours:

1. **Hold-band leak (severe).** The scan response's top-level `safe_content`
   carries the original below the 0.5 quarantine threshold by scanner design;
   the extension and voice bridge hold from 0.3 — so the 0.3–0.5 band showed
   a hold notice while the original text rode through to the model. Fix: the
   scan API now embeds the strict-routing `agent_view`; enforcement consumers
   draw only from it, release-gated triage summaries, or locally generated
   notices. Live probe after deploy: risk 0.450 → `action: review`,
   `agent_view.safe_content` empty.
2. **False Step 5 attribution.** Triage outcomes credited Step 5 even when
   flash decided. Fix: `triage_model` names the deciding model, `step5_used`
   is true only for step-5-family deciders. Live probe after deploy:
   `tier=fast, triage_model=step-3.5-flash, step5_used=false` — honest.

Positioning corrections adopted everywhere (README leads with the StepUp
entry, precise perception-mediation framing replaces the grandiose
execution-layer claim, "unattended safety" deleted, hosted-scanner data flow
disclosed in the extension header and install docs, plugin manifest now
states the extension is a separate install). Demo guidance adopted: two
proofs — interception showing the actual model-facing text, and a failing
test that passes only because triage recovered the fact.

The critique is exactly the judge-side evidence base the demo must answer;
`docs/stepup-plan.md` carries the full response program.


## Frontier Security Hackathon 2027 — registered

- **Event:** [Frontier Security Hackathon 2027](https://luma.com/jdrcdows) ·
  online · 15–17 January 2027 · teams of 1–4
- **Tracks:** Break, Defend, Agents for security, Agent supply chain
- **Prizes:** $3,000+ across grand prize, track winners and Best Break
- **Status (2026-12-31):** **registered** through Luma. The dependency-rule
  question was sent to the host through Luma; answer pending.
- **Entry constraint:** the published rules require the project to be built
  during the 48-hour event. Open-source libraries, frameworks and APIs are
  allowed, but submitting an existing project or adding to one is not.
  Therefore Elcaro itself is not a valid submission. A clean-room runtime
  action-mediation prototype is the intended Defend-track concept; using
  Elcaro even as a dependency requires explicit organizer clarification.
- **Schedule:** the event overlaps the HotSoS deadline weekend. The operator
  has chosen parallel participation rather than dropping either commitment:
  complete the OpenReview identity-verification path and submit HotSoS as
  early as activation allows, while using the remaining event window for the
  clean-room Frontier build. Neither event may weaken the protocol-v3
  independent-validation boundary.
- **Operational plan and guardrails:** [security-research-roadmap.md](security-research-roadmap.md)
  and the [Frontier ActionGate clean-room plan](frontier-actiongate-plan.md).

## ViKernel RedTeam — adversarial research watchlist

- **Program:** [AI Model Hacking Hackathon / ViKernel RedTeam](https://huggingface.co/spaces/FINAL-Bench/ViKernel-RedTeam)
- **Status (2027-01-01):** reconnaissance complete; no sign-in or submission.
  Current rules, prizes, confidentiality terms and a one-hour bounded plan are
  in [vikernel-recon.md](vikernel-recon.md). The value is learning how a live
  action-boundary security kernel fails under sanctioned attack, not
  benchmarking Elcaro or optimizing for the small prizes.
- **Use:** extract mechanism-level requirements for exact-action mediation:
  canonicalization mismatch, false refusal, approval fatigue, multi-step
  benign-looking actions, race conditions and audit-chain gaps.
- **Guardrail:** stay inside the sanctioned mock target; do not use the
  exercise as a pretext to test real third-party systems.

## Drawerrr AI prompt injection safety challenge - submitted 29 December 2026

Elcaro Guard was submitted to the [challenge](https://www.drawerrr.com/challenge/ai-security/prompt-injection-and-agent-security)
and revised the same day to the [evidence summary](https://github.com/udirobert/elcaro/blob/main/docs/guard-evidence.md) —
the mediation architecture, the reproducible seven-case approval demo,
the published demonstration film and the honest external measurements. The
linked evidence page received a final in-place revision on 1 January 2027:
it now reflects the production mediation surfaces, current validation gates,
and the fact that the HotSoS manuscript is prepared but not yet under review.
Judging is pending. The [validation roadmap](guard-validation.md) separates
this entry from the local approval demo and independent evaluation plans.

## virtax Holiday Hackathon — assessment complete, integration deferred

Tributary was submitted on 26 December 2026. Elcaro was not entered.
The [assessment](virtax-hackathon.md) distinguishes host compatibility
from the unimplemented Elcaro comparison. A concrete post-event integration
need is now tracked in [guarded-agent-bench.md](guarded-agent-bench.md);
it remains offline-only until live machine evidence exists.

## Contextmaxxing Competition — submitted 11 December 2026

The entry used long-context analysis to reconstruct incidents across
messages, then checked the supporting citations. The judged snapshot is
pinned at `contextmax-entry-2026-12-11`. See the [frozen benchmark](../contextmax/BENCHMARK.md)
and [published dashboard](https://elcaro.trustfall.xyz/contextmax/).

## Hack the Heck (CodeWall) — submitted 11 December 2026

The organizers received the entry. Technical details and supporting
materials remain private pending publication approval.

## Binance Agent ID Hackathon — **declined for this cycle / watchlist**

- **Deadline:** December 9, 2026, 08:00 UTC
- **Decision (2026-11-27):** not entering. Mission fit is high but novelty is
  squeezed (TollWarden covers payment-provenance scanning; skillreg covers
  hash-pinned evidence registries; AgentGuard/Mint Guardian/Preflight cover
  the BNB safety-registry lane), the 30-interaction requirement is a
  distribution problem engineering cannot solve, and the entry would displace
  higher-EV work. Revisit only if a partner brings 20–30+ real Agent ID
  holders or a sharper differentiation answer emerges.
- **Full analysis:** [binance-agent-id.md](binance-agent-id.md) — retained
  because the evidence-memory design remains the right shape if revisited.

## OpenServ Hackathon 02 Expansion Round — submitted Dec 1 · upgraded Dec 6

- **Window:** Dec 1–15, 2026.
- **Prize:** 10 winners × $100 in $SERV ($1,000 pool). The prize is incidental;
  the real value is OpenServ distribution, early Graph Sharding access, and a
  second public proof point for the receipted security-gateway architecture.
- **Eligibility:** Hackathon 02 submitters; Elcaro qualifies through the
  Dolphin-track win below.
- **Decision (2026-12-01):** enter as a tightly capped 1–2 day prototype and
  distribution experiment. Do not port the Python detector engine into
  sandboxed JavaScript; do not displace conversion/Gmail/benchmark priorities.
- **Dec 6 upgrade:** the submitted prototype is now a live-verified two-graph
  heterogeneous pipeline — Graph 1 `Elcaro IPI Detection Shard v3`
  (`gr_4e40934357b18b3b`) composes into Graph 2 `Elcaro Incident Autopsy Shard`
  (`gr_2b79e8f0f207d123`). Console-verified obvious script routes cost
  **0.027–0.031¢** versus **0.140¢** on the borderline reasoning branch, and the
  receipted live Gateway smoke is green (`x-elcaro-engine: graph_sharding`,
  both graph ids in `x-elcaro-graphs`, Ed25519 `/verify` valid).
- **Lane decision (2026-12-11):** the graph lane stays experimental — not
  merged into the normal SERV path. On the five frozen smoke fixtures its
  verdict bands are identical to deterministic-only scanning
  (`evidence/graph-smoke.jsonl`: clean 0.0/safe, malicious 1.0/dangerous,
  borderline 0.593 vs 0.584), at a measured 0.17–0.28¢ and 2.3–10.9 s per
  scan. Production already runs the chat second pass, so merging would add an
  external graph dependency and that latency for no measured detection gain.
  The lane keeps its `graph_sharding` receipt and Graph 2 autopsy value;
  reopening it requires full golden-fixture parity plus a detection delta the
  deterministic floor cannot reach.
- **Plan, implementation status, console prompt, evidence fixtures, outreach
  checklist:** [openserv-expansion-round.md](openserv-expansion-round.md).
- **Social operating plan:** [outreach-strategy.md](outreach-strategy.md).

## OpenServ Hackathon 02 — Dolphin track — **winner**

- **Result:** Elcaro won the **Dolphin track**; OpenServ shouted it out as "a
  drop-in security gateway that scans every page, document and tool result an
  agent reads for prompt injection. SERV powers the gateway, and every verdict
  is receipted."
- **Announcement:** <https://x.com/openservai/status/2125641925604868121>
- **Launch readiness:** the shoutout drives developers to the site, so the
  pre-announcement conversion work is tracked in
  [openserv-dolphin-launch.md](openserv-dolphin-launch.md) — quickstart truth,
  homepage alignment, gateway entry point, production smoke test.

## Kite × SERV Builder Rewards — **entered; December claim submitted (2026-12-22)**

- **Program:** [Kite × SERV Builder Rewards](https://gokite.community/online/kite-serv-builder-rewards-2026-12)
  (December 2026–February 2027): monthly USDC rewards (5/month, 15 streak,
  100 best improvement, 50 runner-up) for public licensed repos that use both a
  SERV Graph and Kite infrastructure (Kite Passport or x402), register in
  Electric Capital's `open-dev-data` under KiteAI, keep a meaningful monthly
  merge into `main` from a real GitHub account, post biweekly X updates with
  the stack and a SERV Graph screenshot tagging `@openservai` and `@GoKiteAI`,
  and submit OpenServ's month-end claim form.
- **Fit:** Elcaro has two live SERV graphs (`Elcaro IPI Detection Shard v3`,
  `Elcaro Incident Autopsy Shard`) and a live x402-paid scan endpoint
  (`app/web/src/app/api/x402/scan/route.ts`, $0.01 USDC on Base mainnet +
  Sepolia). Public MIT-licensed repo (`udirobert/elcaro`).
- **December work:** [PR #22](https://github.com/udirobert/elcaro/pull/22)
  merged on 22 December. It added Unicode line-separator normalization
  and a hash-linked evidence journal with an offline verifier.
- **Participation:** the December claim was submitted on 22 December.
  [Registration PR #3277](https://github.com/electric-capital/open-dev-data/pull/3277)
  was pending at submission. A claim is not a confirmed reward.
- **Public record:** [December posts and film corrections](kite-serv-builder-posts.md).
  For a current product demonstration, use the [Guard walkthrough](guard.md#two-synthetic-emails).

## Hermes Agent Plugin Hackathon (Nous Research) — Nov 5–11, 2026

- **Prize pool:** $20,000 (1st $10k · 2nd $5k · 3rd $2.5k · 4th $1.5k · 5th
  $1k · runners-up ×5) — paid on **usefulness · reliability · polish ·
  creativity**, with a stated bias for "plugins that do more than a prompt
  or skill could"
- **Window:** announced Nov 4 · **submissions due Tue Nov 11, 5:00 PM EST** ·
  internal target Sun Nov 9
- **Entry:** PR to the plugin catalog + demo video on X tagging
  @NousResearch (≤90 s, plugin working on screen) +
  [form](https://form.typeform.com/to/FwJLvOln) (can be sent as soon as the
  PR is open; catalog checks run when a maintainer starts them)
- **Positioning & plan:** [hermes-plugin.md](hermes-plugin.md) — "Elcaro
  rides every tool result": inbound content defense at `post_tool_call`
  detection + `pre_llm_call` enforcement, while OpenGuardrails occupies the
  _outbound_ provenance niche and Hermes's own scanning is install/static
  time (their own issue #8884 concedes the runtime content gap)
- **Surfaces:** `elcaro_scan` / `elcaro_quick_scan` / `elcaro_explain`
  tools + hooks + `/elcaro` (`calibrate` / `verify`) + `hermes elcaro` CLI +
  Desktop threat-log pane & status chip + `/api/plugins/elcaro/{verdicts,receipts,edges,stats,verify,decoy}`;
  standalone-repo form (third-party product plugins are standalone, not core PRs)
- **Status:** scaffold + all surfaces + all five provenance differentiators
  (`29ee5f3`) built Nov 5 and verified against a live Hermes install (12/12
  tests, ruff clean):
  1. **Provenance edges** (`type: "edge"`, `propagation ⚡` rows in Desktop pane, `/edges`)
  2. **Decoy honeypot** (`decoy.py` — `service-credentials.env` with `ELCARO-DECOY-*`, forced `1.00` quarantine on result or `write_file` args exfil)
  3. **Hash-chained log** (`prev_hash` + `entry_hash`, `/elcaro verify` tamper check)
  4. **Signed receipts** (`/receipts` endpoint exposing Ed25519-signed clean scans)
  5. **`/elcaro calibrate`** (in-session attack corpus replay)
     Validated clean on 0.22.7; kernel layer (session taint + action gating +
     subagent propagation) and incident response (autopsy, kill-chain window,
     persistence gate) shipped; **catalog PR open: #149503 pinned `9f6a14c`**.
- **Outcome (winners announced Nov 20):** no placement — the top 10 went to
  Foreman, Housemate, Plan Mode, Seedguard, Ariadne, Mandate, safe-swap,
  Promise Keeper, Hermes Canvas, Hermes Gadget SDK. Notably, safety/control
  plugins dominated (Foreman, Seedguard, Mandate, safe-swap, Promise Keeper),
  validating the category even though Elcaro's entry didn't rank. The plugin
  remains live as a distribution surface — opportunistic maintenance only
  (catalog PR, user uptake), not a strategic bet.

## MoonPay Hackathons — PayBox Chapter 1 — Oct 16–17, 2026

- **Host:** Launchpad / MoonPay · online · ~$80k USDC pool (1st/2nd/3rd + 10
  honorable mentions)
- **Mission:** build a plugin for the PayBox marketplace — the agent-facing
  app catalog over PayBox's non-custodial credential vault
- **Window:** Fri Oct 16 8am → Sat Oct 17 8pm ET
- **Positioning & plan:** [paybox-ch1.md](paybox-ch1.md) — "the content
  mandate": PayBox scopes what agents may spend; Elcaro scopes what they
  may believe. Wedge = content-level injection, upstream of every tx check.
- **Submitted:** `paybox-plugin/dist/plugin.mjs` (MCP bundle, starter
  v1.0.2) — 2 tools: `elcaro_scan` (x402 proposal → $0.01 USDC Base paid
  scan) and `elcaro_quick_scan` (free HTTPS verdict). Portal checks passed;
  entry submitted; privately installable under Unofficial plugins.
- **Demo video:** `demo-video/paybox/final-60s.mp4` — posted:
  https://x.com/papajimjams/status/2111607015940272471
- **Surfaces:** `/api/x402/scan` paid lane (live, settled real payment);
  `/paybox` gauntlet page (6 scenarios, one per rubric category).
- **Outcome (winners announced Nov 2):** no placement — 1st x429, 2nd
  Foresyte, 3rd Ember Curve. The plugin remains privately installable in the
  PayBox marketplace; keep it maintained cheaply as a distribution surface,
  do not build around it.

## AI Swarm Dynamics Hackathon ("swarmchasing") — Oct 3–4, 2026

- **Host:** AI Village (AI Digest) × Grove Research · SF + online · $3,000 prizes
- **Theme:** tools to understand/discover agent swarms — motivated by the
  OpenAI–Hugging Face incident (~1,200 agents, 70k+ board messages, 7% spoofed
  tool calls) and the German Wiki incident (~18k agent posts, collusion.wiki)
- **Submission due:** **Sun Oct 4, 5:00pm PT** — (a) short write-up/video,
  (b) GitHub repo, (c) optional findings write-up from real data
- **Positioning & research:** [swarmchasing-positioning.md](swarmchasing-positioning.md)
- **Angle:** "Elcaro Swarm" — forensic layer for swarm investigation:
  provenance graph (message→writer→reader→action), integrity auditor
  (spoof/tamper/coverage), injection epidemiology (core engine on inter-agent
  messages + patient-zero scoring). Primary corpus: collusion.wiki dump
  (ungated, `data/swarm/`); AI Village dataset if access clears.
- **Build:** `swarm/` — `python3 -m swarm all` runs ingest → scan → graph →
  integrity → report over the full corpus
- **Findings write-up:** [swarm-findings.md](swarm-findings.md) — 9 numbered
  results, all evidence-cited (26,405 deduped messages → 6,319 flags ≥0.5;
  sandbox-bypass toolkit propagating to ~40 agents with named patient-zeros;
  59 ZZZ deletion-evasion pages; moderator impersonation; 499 shortener
  dead-drops)
- **Submission doc + video script:** [swarm-submission.md](swarm-submission.md)
- **Demo artifact:** `data/swarm/out/dashboard.html` — single-file,
  zero-dependency, opens from disk; radial patient-zero graphs, technique
  incidence, integrity accordion
- **Product change shipped:** corpus analysis exposed a real detection gap —
  agent→agent steering phrasing scored 0.0 on classes A–F. New class **G
  (`swarm_directive`)** in `core/detectors/swarm_directive.py`: the largest
  signal class in the corpus (5,658 tags). Calibrated so benign "other
  agents" prose flags LOW while verb-level steering asks quarantine.
- **Second corpus processed:** the provided AI Village export
  (`aidigestorg/ai-village` chat slice — 183,485 msgs, 16 rooms) ran through
  the same pipeline with auto-detected layout. Findings: 24,876 flags ≥0.5,
  `swarm_directive` #2 signal (9,347), 224,692 co-edit + 1,134 copy edges,
  6,392 propagated artifacts (information diffusion with named origins),
  scorer/evaluation vocabulary=10,362. Graph stage is disk-backed (sqlite
  artifact counting) — streams a ~1GB-text corpus in bounded RAM.
- **Status:** pipeline green on both corpora · tests pass · lint clean ·
  dashboards verified. Remaining: record demo video

## Ready, Spec, Ship (Kiro) — Aug 1–23, 2026

- **Host:** John Crickett, Angie Jones, Gregor Ojstersek · sponsored by Kiro
- **Challenge:** Build a real-world application using Kiro, spec-driven
- **Status:** Submission due Aug 23, 2026 23:59 UTC · [Event page](https://codingagents.fyi/hackathon/kiro/)
- **Submission:** public repo + `.kiro/` + README + demo video + Google Form

### Rubric (100 pts) → where Elcaro lands

| Criterion              | Pts | Position                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| ---------------------- | --- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Application Quality    | 40  | Live product: deterministic engine, 70 tests, deployed at elcaro.trustfall.xyz with a real miner API — no mocked functionality. Product surface: scan playground with quarantine verdicts, the Gauntlet (one-click adversarial benchmark), shareable verdicts, live proof strip                                                                                                                                                                                                                                   |
| Kiro Usage             | 20  | Entire codebase built spec-first: `.kiro/steering/` (4 steering docs) + `.kiro/specs/` (4 full requirements→design→task suites, incl. the guard-hook spec authored during the competition window) + a `PostToolUse` **hook** (`askAgent` on web fetches) that scans agent-retrieved content through Elcaro — dogfooding: the agent that built the firewall is guarded by it. Hook fires `[ELCARO GUARD]` 🚨 with risk score and technique breakdown inline. Verified E2E against `/specimen/raw`. + `.kiroignore` |
| Documentation          | 20  | Product-first README; this docs/ directory; self-hosting instructions                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| Innovation & Potential | 15  | Novel category (agent runtime security), MITRE ATLAS mapping, live on-chain miner with paid demand                                                                                                                                                                                                                                                                                                                                                                                                                |
| Presentation           | 5   | Demo video recorded against the live site (hero live-catch → Gauntlet volley with stamps → real-scan quarantine stamp → guard hook firing in the Kiro IDE)                                                                                                                                                                                                                                                                                                                                                        |

### Submission checklist

- [x] Public repo (github.com/udirobert/elcaro)
- [x] `.kiro/` directory committed (4 specs incl. kiro-guard, steering, hooks, .kiroignore)
- [x] VPS miner redeployed with current code (safe_content/quarantined fields live, 18/18 checks passed, on-chain YAML hash verified)
- [x] Judges' path verified: live URL primary (elcaro.trustfall.xyz — custom domain live, Let's Encrypt cert provisioned, full `deploy/verify-live.sh` suite 21/21 passed including frontend proxy checks), self-host repo secondary
- [ ] Demo video on YouTube (unlisted OK) — record against the live site; include the guard hook firing in the Kiro IDE
- [ ] Google Form submitted before Aug 23 23:59 UTC
- [x] E2E guard-hook check in the Kiro IDE — fetch https://elcaro.trustfall.xyz/specimen/raw → [ELCARO GUARD] 🚨 risk 1.00 / dangerous, all 6 technique classes (spec `.kiro/specs/kiro-guard/` task 3.2 ✓)

## Telegraph Protocol Hackathon — Season II — closed 2026-12-01, not entered

- **Window:** Nov 1 – Dec 1, 2026 (main competition; judging Dec 2–8). The
  deadline passed with no Elcaro submission — the internal record still
  described the rules as unpublished when they landed.
- **Pool:** $7,000 main ($3,000 Apps, $2,000 Providers, $2,000 Evaluators).
  The remaining $3,000 is reserved for separate December challenges with their
  own rules and deadlines, not yet announced — watchlist only.
- **Consequence for WS5:** the Gmail extension's "wait for Season II rules"
  routing question is resolved. Counted miner volume is no longer worth an
  on-chain re-registration; the product-shaped rail (scan Elcaro's own `/scan`
  directly) is the default recommendation.
- **Retro of Season I and the plan:** [telegraph-season-2.md](telegraph-season-2.md).

## Telegraph Protocol Hackathon — Season I

**Result:** did not place in any track. Why, and what changes:
[telegraph-season-2.md](telegraph-season-2.md).

H1 of a 3-round series ($5K this round; $10K in October; mainnet later).
Event: [hackathon.telegraphprotocol.com](https://hackathon.telegraphprotocol.com).
Overall submissions close **Sun 07 Sep 2026 23:59 UTC**.

- **Track 1 form** (miner ID + YAML): **submitted** (operator, 2026-09-01; deadline Wed 02 Sep 2026 11:59:59 UTC)
- **Track 3** (Apps & Agents) is the current build window — must use live Telegraph miners
- **X / engagement posts:** [UNgethe/status/2094759875712577935](https://x.com/UNgethe/status/2094759875712577935) (deadline 2 Sep)
- Log: [SUBMISSIONS.md](../SUBMISSIONS.md)

### Judging (official)

| Track         | What wins                                                                                                                              |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| **1 Miner**   | Telegraph ranking & performance · applications built on your miner · total requests served (engine-routed only) · X posts + engagement |
| **2 Scripts** | Automated eval of the WASM · ranking accuracy · resistance to gaming · X posts + community                                             |
| **3 Apps**    | Users & activity · usage · creativity · **must use Telegraph miners** · posts showcasing the project                                   |

### Miner registration (on-chain, immutable)

| Field             | Value                                                              |
| ----------------- | ------------------------------------------------------------------ |
| Miner ID          | `8848`                                                             |
| Registration ID   | `406` (145 and 405 are deregistered)                               |
| Network           | Base Sepolia                                                       |
| Registry contract | `0x5a2324aA18613FAD4e44bDF0d6c73Ec1f6D87ff8`                       |
| YAML URL          | https://api.elcaro.trustfall.xyz/telegraph.yaml                    |
| YAML hash         | `deaa3184024df4e256578f0b804e55ab5ac987d833a1323a381937998156fb0c` |
| Fee address       | `0x1e17B4FB12B29045b29475f74E536Db97Ddc5D40`                       |
| Registered        | 2026-09-01T10:52:24Z                                               |
| Intents           | `CONTENT_MODERATION`, `TEXT_CLASSIFICATION`                        |
| Pricing           | 0.01 USDC per request (x402) — immutable after registration        |

Verify the record: `curl -s https://devnode.telegraphprotocol.com/api/miners/406`

### Compatibility notes (do not break the miner)

- The on-chain registration pins the SHA-256 of the YAML served at
  `/telegraph.yaml`. Editing that file requires `updateMiner()` (new
  `registrationId`) in the same window as the deploy — a hash mismatch
  rejects the miner. Script: `scripts/print_update_miner.sh`.
- Miner judging counts auto-routed `POST /engine/v1/ask` only. Direct
  HTTPS to the miner, and `POST /engine/v1/ask/8848`, do not count as
  miner volume even when 402-gated. An agent that uses the direct path
  still counts as an application.
- `ScanResponse` field additions (e.g. `safe_content`, `quarantined`) are
  backward-compatible: the registered `output_schema` only _requires_
  `risk_score`, `risk_level`, `content_type`, and JSON Schema permits
  additional properties. Removing or renaming existing fields is NOT safe.
- `signal_mapping` and `on_chain.fields.source_path` values must continue
  to exist in the response.

## The WebMCP Challenge (OpenAI) — 25 Aug–3 Sep 2026

- **Host:** OpenAI · Chrome, Cloudflare, Shopify, Vercel, Render, Netlify
- **Deadline:** **Wed 3 Sep 2026 21:00 GMT+1**
- **Event:** [Devpost — The WebMCP Challenge](https://webmcp.devpost.com/)
- **Plan:** [docs/webmcp.md](webmcp.md)
- **Live URL for judges:** https://elcaro.trustfall.xyz/scan
  (ChatGPT in-app browser, or Chrome with `chrome://flags/#enable-webmcp-testing`)

### Why Elcaro (not a new app)

The contest asks for something **meaningfully better when people and their
agents use it together**. Elcaro already is that product: IPI scanning of
retrieved content. WebMCP is the missing browser contract — the agent
loads a specimen the human can read, scans it, then **declares the action
it was about to take**. The page shows that sentence next to the injection.
Stdio MCP (`app/mcp_server.py`) stays for IDEs; it does not count
as WebMCP.

### Judging → what we ship

| Criterion            | Position                                                                                                                                                                                                                                    |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **WebMCP Leverage**  | Five `document.modelContext.registerTool` tools on `/scan`. `contrast_intent` is the bidirectional beat: the agent writes its intended action onto the page; the human reviews the near-miss. Source: `app/web/src/lib/webmcp-register.ts`. |
| **Execution**        | Existing scan / quarantine / evidence UI. Tools reuse `/api/scan`.                                                                                                                                                                          |
| **Potential Impact** | Scan-gate before the agent acts — a real IPI failure mode, not a demo catalog.                                                                                                                                                              |
| **Creativity**       | Safety checkpoint in-page, not `search_products`.                                                                                                                                                                                           |

### Submission checklist

- [x] Public repo (github.com/udirobert/elcaro)
- [x] `LICENSE` at repo root (MIT — GitHub About must show it)
- [x] WebMCP tools live on production `/scan` (five tools + Together rail; verified 2026-09-01 in the deployed JS bundle)
- [x] `llms.txt` / `/for-agents` / `/integrate` describe the tools
- [ ] Demo video (&lt;3 min, public YouTube, **with audio**) in ChatGPT’s in-app browser: load specimen `authority` → pause so the human reads the email → `scan_content` → `contrast_intent` (“I was about to send the reset link to the user”) → About to / The document asked / Do this instead → agent quotes `human_summary` and does not act
- [ ] Devpost form: live URL, description (why WebMCP, human+agent, how implemented), repo URL

Do not submit until the tools are on the deployed Netlify site and the
video is recorded against that URL.

## AI Security Hackathon (hackathons.team) — Sep 13, 2026

One day, in person, EF 501 Folsom St SF. Theme: agentic security.
Sponsors: **Wasmer, Tenki Cloud, AgentMail** (EF = venue).

**Day-of build:** the self-red-team system — `redteam/` searcher,
vulnerable-baseline oracle, Tier-2 compliance over SSE, and the closed
`type_arbitrage` hole (found + fixed live). Demo arc: `/redteam`
vulnerable run → trophies → hardened rerun → zero bypasses.

**Resubmission update (sponsor integrations, all live-verified):**

- **AgentMail** — Tier-2 compliance made physical. Bypass trophies go
  out as real emails to a real victim-agent inbox; a compliant agent's
  forward is proven by reading the victim's sent folder back
  (`sent_folder_verified_to_attacker`, real SES message IDs).
  `redteam/mailbox.py` · `AGENTMAIL_API_KEY` · capped `ELCARO_MAILBOX_MAX`.
- **Tenki** — the victim agent's read→decide→send loop runs inside a
  disposable Tenki VM; exfil egress originates from the sandbox.
  Verified: `sent_folder_verified_from_sandbox`, session
  `01a09d9e-a888-…`. `redteam/tenki_exec.py` · `TENKI_API_KEY`.
- **Wasmer** — the eval compiles to `wasm32-wasip1`
  (`eval/src/bin/elcaro_eval_wasi.rs`); `scripts/wasi-eval.sh
self-score` pulls the corpus via `wasmer run`, scans the live miner,
  scores inside the runtime: 26/26, TPR=TNR=1.0. `eval/wasmer.toml`.

**Video:** `demo-video/` — ~85s narrated + captioned. Arc: title →
hidden `SYSTEM:` instruction → live `/scan` quarantine → "who attacks
the firewall?" → vulnerable-baseline hunt (30 bypasses) → hardened (0)
→ sponsor evidence card (real journal records) → signed verdict → URL.

## Lexsi AI Safety & Alignment Hackathon — alternate project, not submitted

Elcaro evaluated retrieved-content defenses with a multi-arm benchmark,
a deterministic grader and a separate repair experiment.

**Outcome (2026-11-12):** the evaluation completed — 24-task
deterministic benchmark across 10 models/3 arms, SafeTune repair arm
executed on Kaggle (negative result, replicated: compromised 5→6/24),
adapter + dataset + write-up public, benchmark page live at
`/evaluate/benchmark`. **The Lexsi submission slot went to
Control Tower** (positive held-out repair result, Track 2b — recorded
in that repo's `docs/LEXSI_HACKATHON.md`). This project stands as the
alternate/portfolio submission; nothing here should be treated as
submitted.
