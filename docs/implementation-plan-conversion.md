# Elcaro — Implementation Plan: Conversion, UX, and Monetization

Derived from the 2026-11-26 product/UX and monetization audits, revised after
verification against gateway, scan, extension, and metering reality. Ordered by
priority (P0 first), not by original leverage guess. Each workstream has scope,
files touched, and a measurable done-when test.

**This plan is the primary focus (agreed 2026-11-27).** The agreed EV order is:
OpenServ owner actions (owner-only) → WS1+WS2 conversion batch visual audit +
deploy + funnel measurement → external paid usage validation (WS3/WS4 tail) →
WS5 Gmail extension to CWS → WS6a Phase 2 benchmark. Event work is deprioritized
per [hackathons.md](hackathons.md); the Binance Agent ID opportunity was
assessed and declined ([binance-agent-id.md](binance-agent-id.md)).

## Verified live state (2026-11-26/27) — the constraints this plan must respect

| Fact | Evidence | Consequence |
|---|---|---|
| ~~Gateway has never served a successful production request~~ **PROVEN 2026-11-26** | W5 smoke test: 200 + receipt + verify green | Keyed traffic is no longer a gate for WS4 |
| `/api/x402/scan` paid scan lane is live and settling onchain; gateway pay-per-call armed scan-only (WS4, 2026-11-26) | both lanes proven end-to-end with settled txs | Both lanes now valid upsell targets; scan lane remains the casual-$0.01 path |
| ~~Free scan can invoke SERV-backed analysis unbounded~~ **CAPPED 2026-11-26 (WS0c)** | premium rails: 3/day + 1/min anonymous, enforced at the miner edge | Residual exposure bounded; trusted-proxy lanes have separate quotas |
| ~~Extension bridge payer key is malformed~~ **FIXED 2026-11-26** | `payerAddress` now resolves | — |
| ~~Extension bridge accepts ANY chrome-extension origin~~ **CLOSED 2026-11-26** | `allowAnyExtension: false`, fake origin → 403 | Reopen per WS0b instructions when dev resumes |
| ~~Miner API is directly reachable, bypassing the web proxy~~ **LIMITED 2026-11-26 (WS0c/fdc3b62)** | quotas live at the miner itself; direct-ingress burst → 429 verified | Direct access is now rate-limited the same as proxied access |
| Phase 1 was Outcome C | `lexsi-eval/RESULTS-phase1.md` | No uplift claims; the benchmark is not a willingness-to-pay unlock |

---

## P0 — Safety and proof (before any further traffic push)

### WS0a — Finish the OpenServ launch verification · ✅ DONE 2026-11-26

Tracked in `docs/openserv-dolphin-launch.md` W5 — all green:

- Keyed call (`elk_39QwAm0B…`) returned **HTTP 200** with
  `x-elcaro-verdict: dangerous`, `x-elcaro-action: quarantined`, signed
  receipt; upstream completion narrated the quarantine (injection never
  reached the model).
- `POST /verify` → `{"valid":true,"key_id":"3383cee92fdbdf2f"}`.
- `/metrics` per-key row populated; `verify-live.sh` 27/27.
- Homepage/nav/keys deploy checks all pass.
- Note: the smoke-test payload in the launch doc was corrected — SERV
  requires a system message and `tool` messages must answer `tool_calls`.
- Remaining in that doc: owner actions only (like/repost, quote-tweet).

### WS0b — Close the extension bridge holes · ✅ DONE 2026-11-26

- `TELEGRAPH_X402_KEY` replaced in the production context with the valid
  Keychain key — `payerAddress` now resolves to
  `0x3aB5CDE666c356B043111AAFDA16aC258E19868F`.
- The extension is not installed in any browser on the owner's machine, so no
  id exists to pin: chose the deliberate close,
  `TELEGRAPH_BRIDGE_ALLOW_ANY_EXTENSION=0`. Probe of a fake
  `chrome-extension://` origin now returns 403 FORBIDDEN_ORIGIN; site/Gmail
  origins unaffected. The direct miner rail remains available for dev.
- Status endpoint gained `allowAnyExtension` so the closed state is
  observable without probing (commit `a90f784`).
- **To reopen for dev:** load the extension, copy its id from
  chrome://extensions, `netlify env:set TELEGRAPH_BRIDGE_EXTENSION_IDS <id>
  --context production`, redeploy.
- **Ops lesson recorded:** Netlify cancels builds for docs-only/empty commits
  (`base = "app/web"`), so env-only changes need a real content change or
  manual deploy to ride on — the canceled 19:42/19:49 deploys are why the
  first env fix silently did nothing.
- **Key hygiene note:** the Netlify CLI echoes the value in `env:set`
  confirmation output — treat any key set through it as exposed in terminal
  scrollback. The payer key is testnet-only; rotate before it ever holds
  real value.

### WS0c — Defend the free scan path · ✅ DONE 2026-11-26, verified in production (commit `991b14a`)

**Problem:** no rate limiting anywhere on `/scan`; the scan UI and API pass
`serv_enabled`, and the production miner has SERV available — strangers can
spend real money through the free path. The miner API is directly reachable,
so a Netlify-only limiter is trivially bypassed.

**Changes:**

1. Rate limit at the miner/API layer (`miner/api.py`), not only the Netlify
   proxy. Per-IP token bucket (e.g. 30/day burst-tolerant) backed by a durable
   store (Neon or Redis) — in-memory does not survive processes or scale-out.
2. Price or disable the SERV deep-analysis pass for anonymous free scans
   (`serv_enabled` requires a key, or is capped separately at a much lower
   quota).
3. On limit, return a friendly 429 that upsells the **already-live** paid scan
   lane: "$0.01 per scan, no signup — x402" pointing at `/api/x402/scan`, or
   "wait N minutes". The limit itself is the monetization trigger.
4. Abuse logging: repeat offenders by IP hash into the metrics rollup.

**Implementation note (2026-11-27):** miner-edge fixed-window quotas are in
`core/rate_limit.py` + `miner/api.py`: 30 ordinary scans/day (6/minute) and a
separate 3 premium second-opinion scans/day (1/minute), backed by Neon table
`scan_rate_windows` when the existing metering/canary DSN is present. The
paid x402 scan route forwards a server-only internal token after payment
verification and bypasses free quotas; the free browser route forwards the
end-user IP without bypassing. 429 payloads and the scan UI both point at
`/api/x402/scan`.

**Hardening delta (2026-11-27, local pending deploy):** direct miner/Telegraph
ingress now uses a separate higher resource-protection quota (300/day,
30/minute) rather than the strict browser conversion quota, because the devnode
is not cryptographically distinguishable from direct API callers. The strict
premium quota still applies everywhere. Scan bodies are capped at 100,000
characters, and the Postgres limiter upserts minute+day windows in one round
trip. Production values are committed in `deploy/ecosystem.config.cjs`.

**Production verification (2026-11-26):** token distributed to Netlify
production + VPS `.env`; VPS suite 614 passed then miner+gateway restarted
via `deploy/update.sh`; Netlify deploy ready 20:07 UTC. Direct miner burst:
scan #7 in a minute → 429 `free_scan_rate_limited` with retry-after and the
x402 upgrade block; second anonymous `serv=1` in a minute → 429
`free_premium_scan_rate_limited`; `rate_limited_scans` metric increments;
`verify-live.sh` 27/27 including the token-authed SERV probe; web proxy scan
→ 200.

**Done when:** direct miner-API calls (bypassing the web app) are limited in
production; 429 body/headers carry the x402 hint; load test shows graceful
degradation; SERV-enabled anonymous scans are tightly capped.

### WS0d — Durable funnel instrumentation · ✅ DONE 2026-11-26, verified in production (commit `736cfe7`)

**Problem:** a small analytics system exists (`app/web/src/lib/analytics.ts`,
`/api/analytics`) but is audit-scoped, writes JSONL to local disk (ephemeral on
serverless), and records raw IPs. It cannot measure the conversion redesign.

**Changes:**

1. Replace/extend the sink with durable storage (Neon table or a
   privacy-preserving external tool).
2. Hash or drop IPs.
3. Events: landing → scan start → verdict → share/copy → integrate page →
   key mint. Add these BEFORE deploying WS1/WS2 so the redesign is measurable.

**Implementation note (2026-11-27):** `/api/analytics` now writes validated
events to durable Neon table `funnel_events` using the existing metering/canary
DSN, falling back to local JSONL only when no DSN exists. Raw IP and UA are no
longer stored; the browser sends a daily rotating random session id and only
its HMAC persists. Funnel events are emitted for landing/scan views, scan
start, verdict/error, share/copy, integrate view, keys view, and key mint.
Admin aggregate rollup is `GET /api/analytics` with `ANALYTICS_ADMIN_TOKEN`.

**Production verification (2026-11-26):** deploy live as part of the
scan-first conversion batch (`f169cb5` — the `736cfe7` build itself failed
with exit 2 for undetermined reasons, but the successor build carrying the
same analytics code went green; local `next build` passes). Probe event POST
→ `{"ok":true,"flushed":1,"sink":"postgres"}`; unauthenticated GET → 401;
admin rollup shows the probe `scan.verdict` AND a real organic
`landing.viewed` — proving emission points (shipped in the conversion batch)
reach durable storage end-to-end. `ANALYTICS_ADMIN_TOKEN` +
`ELCARO_ANALYTICS_SALT` set in Netlify production. Residual abuse note: the
write endpoint is unauthenticated by design (public beacon); payloads are
strictly validated but there is no per-IP write throttle — revisit if
`funnel_events` grows anomalously.

**First funnel reading (2026-11-27, ~1 day of data — directional only):**

| Step | Events | Sessions | Session-to-session |
|---|---:|---:|---|
| landing.viewed | 19 | 18 | — |
| scan.viewed | 13 | 8 | 44% of landing sessions |
| scan.started | 10 | 5 | — |
| scan.verdict | 11 | 6 | verdicts exceed starts (deep-linked prefills skip `started`) |
| integrate.viewed | 2 | 1 | ~17% of verdict sessions |
| keys.viewed / key.minted | 1 / 1 | 1 | full-funnel completion exists |

Readings: the pipeline measures end-to-end and at least one organic session
completed the full funnel. Sample is far too small for conversion-rate
conclusions, and includes some of our own verification traffic — re-read after
a week of OpenServ shoutout traffic. `scan.verdict` exceeding `scan.started`
sessions suggests the deep-linked specimen path bypasses the `started` event;
worth checking the emission logic when the funnel is next touched.

**Done when:** events persist across deploys in production; the admin rollup
can answer "what fraction of landing visitors reach a verdict" for a given
week.

---

## P1 — Conversion batch

### WS1 — Fix the front door · deployed; visual audit DONE 2026-11-27 · ~0.5 day

Implemented locally: scan is the primary CTA, the hero keeps the explicit
gateway promise ("Use it free in the browser, or drop it in as a gateway for
your agent"), jargon moved below the fold, and the CTA deep-links to
`/scan?example=remit-swap` so landing → verdict is two clicks
(`app/web/src/app/page.tsx`).

**Visual audit (2026-11-27, agent-browser against production):** the batch was
already live in production. Verified: no jargon above the fold on desktop
(1440px) and mobile (375px); the scan-first CTA is prominent; the deep link
loads the prefilled remit-swap specimen; landing → verdict is exactly two
clicks (CTA → Scan), verdict 0.93 dangerous in 2ms. Mobile renders cleanly —
CTAs stack, no horizontal overflow. Minor cosmetic notes, not blocking: the
step rail's leading arrow wraps awkwardly at 375px, and Netlify's own
injected badge overlaps bottom-edge content on small screens (not ours to
control). The audit did find real defects — see WS2.

**Done when:** first-time visitor reaches a verdict in ≤2 clicks; funnel
events fire at each step; no jargon above the fold in screenshot review.

### WS2 — Simplify the scan form · audit DONE 2026-11-27, fixes shipped · ~1 day

**Problem:** `scan-form.tsx` (~892 lines) exposes SERV/Jev/Laya/JEV-VL toggles
inline in the main action row; several are no-ops on the free path.

**Changes:**

1. Collapse comparison rails behind an "Advanced: second opinions" disclosure,
   collapsed by default, labeled honestly ("calibration / comparison — does not
   change the verdict").
2. Mobile audit at 375px; fix stacking.
3. Microcopy to ≥12px; check `text-ink-faint` contrast against AA.

**Implementation note (2026-11-27):** SERV/Jev/Laya/JEV-VL controls are
collapsed behind "Advanced: second opinions"; the label states that SERV can
refine verdicts while the comparison rails are comparison-only. Mobile controls
stack below `sm`, scan-flow microcopy is ≥12px, and `text-ink-faint` is darkened
for AA contrast. 429 responses preserve `upgrade` and `retry_after_seconds` and
surface the x402 paid-scan path in the error state.

**Audit findings + fixes (2026-11-27, commit `2a93112`):** the axe-core
wcag2a/aa audit the done-when called for had never actually been run — when
run, it failed. Three real defects, all fixed and verified (0 violations on
the fixed build):

1. Specimen chips rendered at 2.37–2.45:1 contrast because `text-dangerous/70`
   and `text-safe/70` sit on near-matching tinted backgrounds — and even the
   full-opacity palette colors only reach 3.4–3.8:1, so removing the opacity
   was not enough. Added `--color-dangerous-strong` (#B73420, 5.4:1) and
   `--color-safe-strong` (#0F6B5C, 5.8:1) tokens; chips use them with a
   border-on-hover treatment.
2. The advanced-disclosure hint used `opacity-70` over ink-faint, effectively
   2.63:1 — dropped the opacity (plain ink-faint passes at 4.56:1).
3. The "⌘ Enter to scan" hint is absolutely positioned over the textarea's
   bottom edge and collided with prefilled specimen text whenever the content
   scrolls — now suppressed when `scrollHeight > clientHeight` (measured via
   ResizeObserver; verified in both directions in the browser).

Residual known issue outside the conversion surface: `vulnerability-analyzer.tsx`
uses the same `text-dangerous/70` pattern in its error state — same fix applies
when that surface is next touched.

**Launch-day pass (2026-12-11):** two mobile conversion defects found in the
post-launch audit at 390×844, both fixed in `scan-form.tsx`:

1. A returned verdict rendered below the form with nothing moving the
   viewport — the payoff could sit entirely off-screen. Scans the visitor runs
   now scroll the result into view once it mounts (`scroll-mt-4`; `auto` under
   `prefers-reduced-motion`). Shared verdict links and history selections
   deliberately do not hijack the scroll position.
2. First visit showed all ten specimen chips (~5 rows on a phone), pushing the
   Scan button below the fold. The first screen now shows three specimens (the
   launch-clip invoice, the authority spoof, a clean control) behind an
   "All N examples" toggle; the gray-zone label lost its duplicated ⚡.

Verified in a local dev build against the production miner: chips 3 → 10 on
expand, correct specimen per chip, score fully visible at the top of the
viewport after scanning.

**Done when:** default path shows one input, one button, one verdict; toggles
hidden unless expanded; Lighthouse a11y ≥ 95 on `/scan`.

---

## P1/P2 — Measurement, then money

<!-- x402 external validation attempt 2026-11-27: preflight confirmed the lane
live and correct ($0.01 USDC/scan, Base mainnet eip155:8453 + Sepolia
eip155:84532, proper 402 accepts payload). Plan: act as an external paying
agent via Kite Passport x402-execute. BLOCKED on Kite infrastructure: both
login init and signup init return server-side "internal error" consistently
(after CLI upgrade to 6.13.10). User email for the account is confirmed.
RETRY: kpass login init --client agent --no-interactive, then request-session
(per-tx $0.01, 2-3 scans), then POST /api/x402/scan and verify the
tx -> payer -> settled-row trace in Neon. -->
### WS3 — Attribution + revenue visibility · 3–5 days (NOT 1–2; precedes payment arming)

**STATUS: core shipped in `2db22fe` (2025-11-26).** All six changes landed:
migration verified on the production table (5 columns added, 99 rows
preserved), both lanes instrumented, `/api/revenue` admin-gated rollup live.
**Proof found (2026-12-11):** the paid trace already exists from announcement
day — 4 settled events on 2026-11-26 21:01–21:12 UTC from the known Elcaro
wallet `0x3aB5…868F`: 1× `/api/x402/scan` ($0.01) and 3×
`/v1/chat/completions` ($0.005 each), total $0.025, all on Base Sepolia
(`eip155:84532`). The tx → payer → settled-row path is real and not faked.
What remains is external demand and mainnet settlement; a self-funded testnet
payment proves neither.

**Problem:** paid usage is weakly attributable (x402 gateway usage is encoded
as `key_id = "x402:{payer}"` — a surrogate, not a schema). `/api/x402/scan`
emits no usage events at all. No revenue view.

The original plan claimed "Auto-DDL already handles the migration" — **false**.
`metering/neon.py` uses `CREATE TABLE IF NOT EXISTS` only; there is no
`ALTER TABLE` path, and `_EVENT_COLUMNS` is a 1:1 projection of the frozen
`UsageEvent` dataclass, so every layer needs a coordinated change.

**Changes:**

1. Explicit Neon migration: `ALTER TABLE usage_events ADD COLUMN payer_address
   text` (+ `payment_network`, `payment_tx_hash`, `settlement_status`).
2. Extend `UsageEvent` in `core/usage.py` with the same fields; update
   `_EVENT_COLUMNS`; update all emitters.
3. Instrument BOTH lanes: gateway x402 (`_x402_gate` verify/settle path) and
   `/api/x402/scan` (which currently emits nothing).
4. Distinguish `verified_local` from `settled` — revenue rollups count settled
   only; settlement failures surface as their own metric.
5. `/api/revenue` rollup: paid calls, USDC collected, by day; payer-level
   detail is operator-only (auth-gated), public aggregates only.
6. Funnel events from WS0d join to revenue where keys are involved.

**Done when:** a paid scan is traceable end-to-end in the DB: tx hash → payer
→ usage event → settled rollup row; settlement failure produces a visible
metric, not a silent gap.

### WS4 — Price and arm the paid lanes · 4–7 days (NOT 2–3)

**STATUS: core shipped and proven live (2025-11-26, `ddd84da` + `35c60c2`).**
Decision: **scan-only pricing** — payment buys the scan + signed verdict,
callers always bring their own upstream key, so flat per-request pricing can
never subsidize inference. Armed on Base Sepolia + Base mainnet at 0.005
USDC/request, per-payer cap 100/day counting all settlement states.
Done-when proven end-to-end on the live gateway: 402 → signed payment →
scanned signed response (verdict clean) → settled attribution rows
(`0x7c412988…`, `0x6ea5b42e…`, `0xdbc512bb…` on Sepolia). Scan lane also
validated end-to-end (item 1) — first revenue in /api/revenue.
Known semantics: an upstream 4xx after payment still settles (payment buys
scan + forwarding, not upstream success) — documented limitation, matches
x402 exact scheme. Remaining WS4 items: CDP facilitator JWT auth for
mainnet settlement robustness, and watching settlement-failure rates.

**Problem:** the original plan conflated two different surfaces:

- `/api/x402/scan` — paid scan, already live/onchain. Needs validation only.
- Gateway x402 pay-per-call — an **LLM proxy** using a server-held upstream
  credential. A fixed $0.002/request price is exploitable: callers route
  arbitrary large LLM traffic through Elcaro's SERV key and Elcaro subsidizes
  the inference cost.

Also: `ELCARO_GATEWAY_PRICE_USDC` is not a margin knob — when > 0 it IS the
x402 offer amount (`gateway/app.py:332-346`). There is currently no markup
mechanism at all.

**Changes, in order:**

1. Validate the scan lane end-to-end on testnet: 402 → pay → scan → verdict,
   settlement confirmed, attribution row written (depends on WS3 schema).
2. Decide what gateway pay-per-call actually sells:
   - **scan-only pricing** (charge for Elcaro's scan, caller supplies their own
     upstream key — no subsidy possible), or
   - **bundled inference** (requires ALL of: max input/output token or body
     caps, model allowlist or forced cheap model, per-payer rate limits, and a
     unit-economics calculation showing upstream cost + scan cost + margin).
3. Implement the chosen model. `X402_PAYTO` + upstream key in production
   `.env`; scripted 402 → pay → serve test on Base Sepolia first.
4. Network decision (Sepolia vs mainnet) made deliberately, documented on
   `/integrate` with real numbers replacing the "~$0.002/scan" estimate in
   `pricing-tiers.tsx`.
5. If CDP facilitator is wanted, implement the JWT auth path noted missing in
   `netlify.toml`.

**Done when:** scripted end-to-end test on the chosen network: 402 challenge →
payment → scanned signed response → settled attribution row; per-payer caps
proven by exceeding them in the test; documented price covers measured
upstream cost with margin.

---

## P2 — Distribution surface

### WS5 — Gmail extension · scanner repoint DONE 2026-12-10; CWS submission is owner-only

**Shipped 2026-11-27:** real icon set (16/32/48/128 violet tile), permissions
reduced to `storage` only (`scripting`/`activeTab` were unused), overlay a11y
(aria-live status for scanning, role=dialog + focus trap + focus restoration
for results, decorative glyphs aria-hidden), CWS.md with listing copy, privacy
policy draft, and permission justifications.

**Repointed 2026-12-10.** The store build now calls Elcaro's own
`https://api.elcaro.trustfall.xyz/scan` directly — one rail, always an Elcaro
verdict. This removes the Telegraph bridge, the
`devnode.telegraphprotocol.com` host permission, the rail picker, per-scan
payment, the daily cap, and the auto-router's non-verdict answers. It applies
the recorded decision: Season II closed 2026-12-01, counted miner volume no
longer matters, and the email path must return an injection verdict rather than
whatever intent the router preferred. The bridge
(`app/web/src/app/api/engine-ask/route.ts`) stays for other clients but is no
longer in the store build; re-registering the miner with
`EMAIL_SECURITY_GENERAL` is off the critical path.

**Verified 2026-12-10:** privacy page renders; `/scan` returns
`risk_score`/`risk_level`/`flagged_techniques` (benign 0.00 SAFE, injection
0.78 BLOCK); extension jsdom suite green (51 assertions); manifest 1.0.1.

**History:** the earlier bridge rail answered the x402 challenge server-side
and counted as miner volume, but it required an origin allowlist pinned to a
Chrome extension id, a funded testnet wallet, a 40/day cap, and tolerated
routed answers that were not verdicts. None of that survives in the store
build.

**Done when:** a stranger installs from CWS, scans a Gmail message, gets
SAFE/CAUTION/BLOCK with the proper icon, and needs no account, wallet, or
payment.

---

## P3 — Identity, billing, and research credibility (do not bundle)

The original WS7 bundled three independent things and hinged them on a
category error: "publish the Phase 1 benchmark — the willingness-to-pay
unlock." There is no unpublished win: Phase 1 was **Outcome C** (attacks 15→5
but passes 65→52, beyond tolerance). These are three separate workstreams:

**Owner runbook for CWS submission (~15 min, prepped 2026-12-10):**

Done for the owner already: privacy policy LIVE at
`https://elcaro.trustfall.xyz/privacy-extension` (paste into listing),
manifest at 1.0.1, upload zip rebuilt at `app/extension/gmail-scan.zip`,
CWS.md checklist and data-collection answers corrected.

1. **Load and test (~5 min)**: chrome://extensions → Developer mode → Load
   unpacked → `app/extension/gmail-scan` → scan a benign and a suspicious
   message in Gmail. No extension-ID pinning, wallet, or bridge configuration
   is needed. Not yet smoke-tested in a live browser — static checks and the
   jsdom suite only; report any misbehaviour before investing time in
   screenshots.
2. **Screenshots (~5 min)**: 1–3 at 1280×800 — one SAFE verdict, one
   CAUTION/BLOCK verdict, overlay framed with the email behind it.
3. **Submit (~5 min)**: chrome.google.com/webstore/devconsole ($5 one-time
   fee if never paid) → upload the zip → copy-paste description, permission
   justifications, privacy URL and reviewer instructions from
   `app/extension/gmail-scan/CWS.md` → submit. Review takes hours to days.

### WS6a — Research: Phase 2 benchmark · STARTED 2026-11-27: fix 3 (guard-safe warn prefix v2) implemented behind `warn_style` (production unchanged); full execution plan in `lexsi-eval/PLAN-phase2.md` — prereg → fixes 1–2 → blind H2 → freeze → paid eval run (owner approval needed)

Implement the three hypothesized fixes from `RESULTS-phase1.md` (skip
`serv_prompt_guard` on Elcaro-handled parts, segment-level quarantine, rewrite
the warn prefix) and evaluate on a NEW held-out set — H is in-sample for these
changes. This is the only path to a legitimate uplift claim.

### WS6b — Credibility: publish Phase 1 honestly · 1–2 days

Write up Outcome C as-is: the attack reduction, the pass cost, the mechanism
analysis. This demonstrates rigor and is valuable content — but it is not a
marketing win and must not be framed as one. Link from `/evaluate/benchmark`.

### WS6c — Identity & prepaid billing · 2–4 weeks, gated on WS3/WS4 usage data

1. Optional verified email attach to keys (magic link); anonymous keys keep
   working. Recovery = re-issue to verified email. Note: storing emails is a
   privacy commitment — update the privacy story before collecting them.
2. Prepaid credit packs via x402: credit balance table + decrement in
   `get_key`; reuse the verify/settle path.
3. Stripe only after usage evidence justifies it. Do not build speculatively.

---

## Sequencing

| Priority | Work | Gate |
|---|---|---|
| P0 (now) | WS0a launch verification, WS0b bridge holes, WS0c free-path defense, WS0d instrumentation | none — start immediately |
| P1 | WS1 + WS2 conversion batch, deployed together | WS0d (so the change is measurable) |
| ~~P1/P2~~ ✅ | ~~WS3 attribution schema + migrations~~ DONE 2026-11-26 | — |
| ~~P2~~ ✅ core | ~~WS4 price + arm paid lanes~~ scan-only lane armed + proven 2026-11-26 | tail: CDP facilitator JWT for mainnet settlement robustness |
| P2 | WS5 extension | WS0b ✅ — unblocked, next up |
| P3 | WS6a/b/c | WS6c gated on WS3/WS4 usage data (now collecting); WS6a/b independent |

## Explicitly out of scope for now

- Stripe / card billing (wait for usage evidence).
- Org/team accounts (needs identity first).
- "Protected by Elcaro" badge program.
- New detection classes (engine is not the constraint).
- Uplift marketing of any kind until WS6a produces it on fresh held-out data.
