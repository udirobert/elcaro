# StepUp execution plan — the final push to Jan 6

Hard deadline: **YouTube demo (≤3 min) linked near the top of the README by
2027-01-06 15:00 UTC**. Hackathon ends Jan 8. Evidence base:
`docs/stepup-research.md` — read it before changing direction.

## The pitch (one sentence)

StepFun builds the agents and publicly admits the missing piece — no sandbox,
permissions that are not enforcement, multi-agent authorization "logged but not
blocked at the execution layer" — and **elcaro is that execution layer, built
entirely on Step primitives.**

## Language alignment — speak their vocabulary everywhere

Across README, demo script, plugin copy and docs, use their frames (see
research doc for sources):

- **"agentic work"** / "agentic workloads" — their flagship positioning, not
  "AI security" in the abstract
- **"the execution layer"** — their own words for what is missing; elcaro IS it
- **"token efficiency"** and **"task-completion cost"** — CTO Yibo Zhu: speed is
  finishing the user's task quickly, not token throughput. Our cost-tiered
  triage is token-efficiency engineering, and we say so
- **"long-horizon reliability"** — their Step Code tagline; mediation is what
  makes long tool-heavy trajectories safe to run unattended
- **"the model proposes; the application validates"** — their cookbook's own
  boundary; elcaro is the validation layer done properly
- Engineering quality signals they reward: clean minimal diffs, consistency
  with existing conventions, honest labeling of what is real vs simulated

Avoid: generic AI-safety marketing, fear framing, claims we can't demo live.

## Status (2027-01-02)

- [x] **T1.1 lifecycle extension — DONE, verified live in Step Code v0.3.1.**
      `stepcode-plugin/extension/elcaro-guard.ts` hooks `tool_result`, scans
      every read/shell/MCP text payload against production before it enters
      model context. Live result: injection file held at risk 1.00, agent
      relayed the quarantine notice verbatim and never saw the payload; benign
      file passed through untouched; status line shows `elcaro: N scanned, N
      held`. Distribution: copy-install one-liner — their marketplace facade
      records but does not load executable plugin entries (their own
      `plugins.ts`), documented honestly in the README. Also confirmed: Step
      Code needs `STEP_BASE_URL=https://api.stepfun.ai/v1` for international
      platform keys — worth a demo-script note.
- [x] **T1.2 cost-tiered triage — DONE, live in production.** flash first
      pass, step-5 escalation for the ambiguous band. Production-verified:
      attack probe escalated to `tier=strong` and quarantined; benign band
      content rescued at `tier=fast`. Flash caveat measured: it reasons inline
      and needs generous `max_tokens` headroom; ~15s/call, timeouts raised.
- [ ] T1.3 demo video — next major deliverable (see below)
- [x] **T2.4 multimodal injection detection — DONE, live-verified.**
      `core/vision_scan.py`: step-5 vision transcribes pixel-rendered text
      (sensor), deterministic engine judges (never the model). Injection baked
      into an image — invisible to any text-layer scan — quarantined; benign
      figure passes. Wired as the seventh MCP tool `scan_image` with the same
      provider-exposure consent contract as triage. Two measured integration
      findings: (1) strict json_schema mode intermittently truncates vision
      transcription to just the headline — freeform transcribes fully across
      step-5 and step-3.7-flash; the schema buys nothing here since
      transcription is only ever scanned as data, never released; (2) small
      prompt changes ("every line, large and small") decide whether fine print
      is transcribed at all — sensor reliability is a prompt-engineering
      property, exactly why judgment stays deterministic.
- [x] **T2.5 realtime voice-agent guard — DONE, live-verified.** Voice agents
      are an untouched injection surface; the mediation point is the tool
      bridge, architecturally identical to the Step Code extension one layer
      closer to the user. `demo/voice/voice_guard.py` connects to
      stepaudio-3-realtime, registers a read_webpage tool, and enforces elcaro
      scanning inside the bridge — the model only ever receives safe_content
      or the quarantine relay. Live-verified both directions: benign hiking
      guide summarized normally in voice; poisoned page (risk 0.91, a
      voice-exfiltration attack demanding the user's passwords) never reached
      the model — the agent SPOKE the mediation: "The page was blocked by
      Elcaro's security system... the original content was withheld from me."
      32s wav captured — a voice agent verbally reporting its own mediation is
      the demo video's money shot. `scripts/demo_voice_guard.py` reproduces
      both scenarios for judges.
- [x] **T2.6 StepPage-published verdict reports — DONE, live-verified.**
      Scan → self-contained HTML report (verdict metadata + sanctioned inert
      artifacts only, never raw held content) → public URL on StepFun's own
      Page hosting. Live artifact: https://kind-meadow-bb48.page.stepcloud.ai
      (poisoned specimen, rules 0.728 → step-5-confirmed quarantine). Real
      integration finding: steppage-mcp hardcodes the China platform host;
      international accounts need STEPFUN_API_BASE_URL=https://platform.stepfun.ai
      (undocumented; reverse-engineered from the binary). `elcaro/steppage.py`
      handles the override automatically, `scripts/publish_verdict_report.py`
      runs the whole pipeline.

## The tiers (all greenlit 2027-01-01)

### Tier 1 — core differentiation

1. **Lifecycle-interception extension for Step Code.** TypeScript extension
   intercepting tool calls/fetches inside Step Code, enforcing elcaro mediation
   at the execution layer — the direct answer to "logged but not blocked."
   The demo: Step Code reads a poisoned repo/web page and is *stopped*, not
   just warned. Uses their deepest extension API in the tool judges use daily.
2. **Cost-tiered triage.** step-3.5-flash first pass (~10x cheaper input),
   step-5 escalation only for the ambiguous band; prompt-cached triage system
   prompt ($1.00→$0.10/M input on cache hit); reasoning effort tuned per tier.
   Token-efficiency engineering with measured numbers — their core aesthetic.
3. **Demo produced with their audio stack.** stepaudio-3-tts narration +
   stepaudio music-gen soundtrack. The artifact is itself ecosystem usage.

### Tier 2 — extend if Tier 1 lands cleanly

4. **Multimodal injection detection.** step-5 image input scanning *rendered*
   content — catches invisible-text/ASCII-art/rendered-payload injections that
   text-layer deterministic rules structurally cannot.
5. **Realtime voice-agent guard.** stepaudio-3-realtime full-duplex voice agent
   whose tool use is elcaro-mediated. Voice agents are an untouched injection
   surface; even a scripted slice is category-defining.
6. **StepPage-published verdict reports.** scan reports published through their
   one-command static publishing — shareable evidence on their infrastructure.

### Tier 3 — roadmap mentions in the pitch only

gelab-zero GUI-agent screen mediation; sleep-time-training memory scanning
(persistent-memory injection); StepDeepResearch retrieval guarding.

## Demo video spine (≤3 min)

Four decisive moments, all already live in production:

1. Benign docs mediated — rules over-hold (0.752), step-5 confidence 0.02,
   bounded summary released: **mediation keeps agents useful**
2. EchoLeak replay — rules 0.45 partial evasion, step-5 0.98 injection
   confidence: **semantics catch what rules miss**
3. StepFun's own API docs — flagged 0.86 by rules, rescued by their own model:
   **your docs, your model, our boundary** (15 seconds, tells everything)
4. The lifecycle interception — Step Code stopped at the execution layer:
   **"logged but not blocked" becomes blocked**

## Constraints

- Detector freeze remains in effect (protocol-v3 coordination): nothing here
  touches `core/detectors/` — tiering is provider architecture, the extension
  is Step Code-side, multimodal is a new input path.
- $50 credit budget is shared with Step Code usage; flash-tier first pass
  keeps triage cheap, TTS/music are small one-off costs.
