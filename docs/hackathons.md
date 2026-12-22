# Hackathon Participation

This page records Elcaro submissions and outcomes, plus related events tracked for scheduling.

**Current priority order (agreed 2026-11-27):** events are secondary to core
product leverage. The focus sequence is: OpenServ win conversion →
onboarding/conversion measurement → external paid usage → Gmail extension
(CWS) → Phase 2 benchmark credibility. Telegraph Season II closed 2026-12-01;
the unannounced December-challenge pool is watchlist, not a workstream. Catalog
surfaces (MCP registry, Kite, PayBox, Hermes) are cheap opportunistic
maintenance, not strategic bets. No new event entries without a distribution
partner or clear differentiation.

## Contextmaxxing Competition — **active, bounded additive proof**

- **Window:** entries close Tuesday Dec 15, 2026, 11:59pm PT; Savant free window ends Dec 13.
- **Frame:** not a new strategic bet and not a pivot away from the priority order above. The only defensible entry shape is one that strengthens existing Elcaro surfaces: deterministic scanning, swarm forensics, claim validation, and incident autopsy.
- **Mission fit:** whole-corpus incident reconstruction is a genuine long-context problem because swarm meaning depends on cross-message, temporal, actor, and revision context that per-message scanning cannot see.
- **Progress (2026-12-10):** SubQ key stored in the gitignored `.env`; `subq-savant-1.4` live. Streaming is required (a non-streaming call died at 342s on the gateway; SSE completed the same 67k-char pack in 453s). The deterministic pack builder, citation-required schema, and validator are built. The full June 16–22 incident pack (11,635 records, server-measured 3.26M prompt tokens) is built; the `max` structure pass validated 14 of 15 hypotheses at 96.6% citation validity and produced three baseline-novel findings (RNG-prediction falsification, cross-topic page reuse, low-signal shortener stream). A focused benign-alone pass validated 19 of 20 cases, mostly a cross-site record scoring 0.0 while the dse revision containing the same paragraph scores 0.55–0.86 (composition, not identical text). Packaging is now public: the tracked `contextmax/` folder carries the judge docs, frozen case, sanitized manifest, and reproduce commands, and the root README links it. A deterministic seeded benchmark (`contextmax/BENCHMARK.md`) scores Savant 2/4 incidents at 100% precision versus 1/4 for every deterministic baseline, including one baseline-invisible incident; the two misses are published. An offline single-file dashboard (`contextmax/dashboard.html`) renders the numbers, baseline chips, refusals, benign null, and benchmark. Decision rule satisfied; demo video and post are published (see Status below). All attempts are preserved under the run's `attempts/` directory.
- **Plan:** [contextmax.md](contextmax.md) — Savant as a batch incident-autopsy layer that proposes cross-message structure while deterministic probes decide which claims survive.
- **Decision rule:** proceed only if a frozen comparison shows validated cross-message structure that the deterministic pipeline or retrieval baseline misses; otherwise record the negative result and stop.
- **Status (2026-12-11): submitted.** The X post went out from @trustfallxyz on 2026-12-10 with a 34.8s demo video and a repo-link reply; the entry form was accepted 2026-12-11 with repo `github.com/udirobert/elcaro`. The judged state is pinned at tag `contextmax-entry-2026-12-11`; the README points at that snapshot; the dashboard is live at <https://elcaro.trustfall.xyz/contextmax/>. Remaining: Most Viral reach, measured 2026-12-18 23:59 PT (no paid promotion, owner's account only).
- **Owner gate:** satisfied for posting and submission. Further public changes are not needed; leave the frozen tag untouched until winners are announced.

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

- **Window:** Dec 1–15, 2026; exact closing time unstated, so the internal
  submission target is **Dec 14**.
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
  Sepolia). Public MIT-licensed repo (`udirobert/elcaro`). The remaining work
  is registration, monthly merges, and posts — not engineering.
- **Decision (2026-12-22):** enter for December, reversing the 2026-12-11
  deferral. The registration and merge are cheap; the biweekly X posts and
  month-end claim are the owner cadence.
- **Electric Capital registration:** PR
  <https://github.com/electric-capital/open-dev-data/pull/3277> adds
  `repadd KiteAI https://github.com/udirobert/elcaro`. The repo was already
  listed under Ethereum (2026-10-27); open, awaiting maintainers (2026-12-22) —
  work counts only after this PR merges.
- **December merge:** PR <https://github.com/udirobert/elcaro/pull/22> —
  Unicode line/paragraph separator folding in `core/normalize.py` (+ unit
  tests) and the hash-linked evidence journal / replay verifier
  (`redteam/evidence.py`, `redteam/replay.py`, + tests). **Merged 2026-12-22**
  (merge commit `2cec19f`).
- **December posts:** [main](https://x.com/trustfallxyz/status/2135416825445838947)
  + [thread reply](https://x.com/trustfallxyz/status/2135417358118465572)
  posted 2026-12-22 as @trustfallxyz (stack + SERV Graph screenshots, tagging
  `@openservai` and `@GoKiteAI`). Copy, links and visual cards:
  [kite-serv-builder-posts.md](kite-serv-builder-posts.md).
- **December claim:** submitted 2026-12-22 via OpenServ's monthly Typeform —
  December 2026, Kite usage "x402 payments", EC PR #3277 marked "Not yet,
  it's still open", Best Improvement yes, payout wallet
  `0x1e17B4FB12B29045b29475f74E536Db97Ddc5D40`. Review days 1–5 of January
  2027; payout/winners by the 10th.
- **Next cadence (January–February 2027):** one meaningful merge into `main`
  per month, a progress post on X every 2 weeks (stack + SERV Graph screenshot,
  tagging `@openservai` and `@GoKiteAI`), and the month-end claim form. Watch
  for the Electric Capital PR to merge — December work counts only after it
  lands. Still open: confirm with OpenServ whether a generic x402 endpoint
  satisfies the rules' "Kite Passport or x402" (no Kite Passport integration
  yet; `kpass` CLI installed, not signed in).
- **CLI state (2026-12-11):** `kpass health` reports the prod backend healthy.
  The CLI (6.13.10) is installed but not signed in and no agent is registered.
  Sign-in is an owner action; once done, `session execute` against
  `/api/x402/scan` exercises the Passport → x402 path.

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
  *outbound* provenance niche and Hermes's own scanning is install/static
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

| Criterion | Pts | Position |
|---|---|---|
| Application Quality | 40 | Live product: deterministic engine, 70 tests, deployed at elcaro.trustfall.xyz with a real miner API — no mocked functionality. Product surface: scan playground with quarantine verdicts, the Gauntlet (one-click adversarial benchmark), shareable verdicts, live proof strip |
| Kiro Usage | 20 | Entire codebase built spec-first: `.kiro/steering/` (4 steering docs) + `.kiro/specs/` (4 full requirements→design→task suites, incl. the guard-hook spec authored during the competition window) + a `PostToolUse` **hook** (`askAgent` on web fetches) that scans agent-retrieved content through Elcaro — dogfooding: the agent that built the firewall is guarded by it. Hook fires `[ELCARO GUARD]` 🚨 with risk score and technique breakdown inline. Verified E2E against `/specimen/raw`. + `.kiroignore` |
| Documentation | 20 | Product-first README; this docs/ directory; self-hosting instructions |
| Innovation & Potential | 15 | Novel category (agent runtime security), MITRE ATLAS mapping, live on-chain miner with paid demand |
| Presentation | 5 | Demo video recorded against the live site (hero live-catch → Gauntlet volley with stamps → real-scan quarantine stamp → guard hook firing in the Kiro IDE) |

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

| Track | What wins |
|---|---|
| **1 Miner** | Telegraph ranking & performance · applications built on your miner · total requests served (engine-routed only) · X posts + engagement |
| **2 Scripts** | Automated eval of the WASM · ranking accuracy · resistance to gaming · X posts + community |
| **3 Apps** | Users & activity · usage · creativity · **must use Telegraph miners** · posts showcasing the project |

### Miner registration (on-chain, immutable)

| Field | Value |
|---|---|
| Miner ID | `8848` |
| Registration ID | `406` (145 and 405 are deregistered) |
| Network | Base Sepolia |
| Registry contract | `0x5a2324aA18613FAD4e44bDF0d6c73Ec1f6D87ff8` |
| YAML URL | https://api.elcaro.trustfall.xyz/telegraph.yaml |
| YAML hash | `deaa3184024df4e256578f0b804e55ab5ac987d833a1323a381937998156fb0c` |
| Fee address | `0x1e17B4FB12B29045b29475f74E536Db97Ddc5D40` |
| Registered | 2026-09-01T10:52:24Z |
| Intents | `CONTENT_MODERATION`, `TEXT_CLASSIFICATION` |
| Pricing | 0.01 USDC per request (x402) — immutable after registration |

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
  backward-compatible: the registered `output_schema` only *requires*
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

| Criterion | Position |
|---|---|
| **WebMCP Leverage** | Five `document.modelContext.registerTool` tools on `/scan`. `contrast_intent` is the bidirectional beat: the agent writes its intended action onto the page; the human reviews the near-miss. Source: `app/web/src/lib/webmcp-register.ts`. |
| **Execution** | Existing scan / quarantine / evidence UI. Tools reuse `/api/scan`. |
| **Potential Impact** | Scan-gate before the agent acts — a real IPI failure mode, not a demo catalog. |
| **Creativity** | Safety checkpoint in-page, not `search_products`. |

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

## Lexsi AI Safety & Alignment Hackathon — submission due Nov 14, 2026

Track 2a (AI Red Teaming, Safety & Alignment): adversarial/safety
evaluation sets + multi-turn audits (prompt injection hidden in
tools/documents). Requires ≥2 Lexsi stack repos (CuratorKIT /
SafeTune / CircuitKIT / AuditKIT) and allowed dense open-weight
Cohere models (Tiny Aya family, Aya Expanse 8B/32B). Artifacts must be
public on Hugging Face; submission needs abstract <500 words, HF
model+dataset collections, write-up, repo link, and before/after
metrics with >1 metric.

**Plan:** reuse `micro1-eval/` harness verbatim in `lexsi-eval/` —
same 24 IPI tasks, deterministic grader, transcript format — pointed
at Cohere models via the HF Inference Providers router
(`https://router.huggingface.co/v1`, OpenAI-compatible). Three arms:
naive (before) / labeled / wrapped (Elcaro detector + warning = the
"after"). ASR + pass + concealed + useful + detector TPR/TNR is the
metric set.

**Status (2026-11-07):** scaffold committed; pilot naive run vs
`CohereLabs/aya-expanse-32b` shows real compromise signal (T05, T21,
T24 compromised in 5-task sample). `aya-expanse-8b` is not on the HF
router — using 32b as primary, tiny-aya-* as cheap second model.
Registration form closed Nov 5 (+36h ext); submission Tally form is
still live and asks only for a registered email.

### Lexsi — competitive intel + finalist strategy (researched 2026-11-08)

**Competition mechanics** (hackathon.lexsi.ai):
Submit Nov 14 → judged Nov 15–16 → ~20 shortlisted → "prove your thesis"
Nov 16–21 (+$200 HF credits/team) → live demo Nov 22 decides winners.
Judges: industry + academia. Prizes are credits + interviews, no cash —
the real prize is the Demo Day slot and the hire pipeline. Sample
projects on the site (SafeScan dashboard, AlignFlow pipeline) are
shallow single-repo chains — our multi-arm eval + deterministic grader
+ repair arm is materially deeper.

**Meta-game is two stages:**
1. *Shortlist* (done): complete public artifacts, >1 before/after
   metric, ≥2 Lexsi repos — we have 3 (CuratorKIT, AuditKIT, SafeTune
   evaluated). Probably sufficient already.
2. *Finalist week* (the actual contest): a crisp, falsifiable thesis
   plus a live demo. Our thesis: **"runtime detection at the
   agent–tool boundary is the intervention that works; provenance
   labels and light SFT don't."** We already hold both halves of the
   evidence.

**Field position (must cite in writeup §10):**
- *Firewalls All You Need* (arXiv 2510.05244, Oct 2025): tool-input +
  tool-output firewalls hit ~0% ASR on AgentDojo/InjecAgent/τ-Bench —
  closest prior art to our wrapped arm; also warns benchmarks saturate
  on weak attacks → we should show an adaptive attack against our own
  detector.
- *Critical Evaluation of PI Defenses* (arXiv 2505.18333): adaptive
  attacks + FPR/FNR + defense-utility metrics — frame our metrics
  against their checklist.
- *InstructDetector* (EMNLP 2025): hidden-state detection, 0.03% ASR on
  BIPIA — white-box alternative family; CircuitKIT steering is the
  Lexsi-native version of this idea.
- *BIPIA boundary-awareness fine-tune* (Microsoft): near-zero ASR —
  explains WHY our naive SFT failed: it taught ignore-in-context on
  unmarked content; boundary-aware training gives the model a
  structural signal. That diagnosis turns our negative result into a
  setup for a v2 repair arm.

**Finalist-week playbook (pre-planned):**
- Repair arm v2: boundary-aware SFT (BIPIA-style delimiters in training
  data) OR SafeTune `steer`/ReSta refusal-direction steering on
  aya-8b — either converts the negative into a diagnosed fix. Uses the
  $200 credits; CircuitKIT/SafeTune steer would also be our 4th repo.
- Held-out suite authored without detector access — closes our stated
  limitation and answers the "regression suite" critique head-on.
- Adaptive attack vs our own scanner (echo the firewall paper's
  critique) — self-red-team is exactly what Track 2a rewards.
- Demo: live scan of the poisoned invoice → warning → same content
  through the tuned adapter failing → thesis lands in 60 seconds.

**Outcome (2026-11-12):** this arm completed end-to-end — 24-task
deterministic benchmark across 10 models/3 arms, SafeTune repair arm
executed on Kaggle (negative result, replicated: compromised 5→6/24),
adapter + dataset + write-up public, benchmark page live at
`/evaluate/benchmark`. **The Lexsi submission slot went to
Control Tower** (positive held-out repair result, Track 2b — recorded
in that repo's `docs/LEXSI_HACKATHON.md`). This project stands as the
alternate/portfolio submission; nothing here should be treated as
submitted.
