# Direction — Elcaro StepUp demo film

Product: Elcaro — the mediation layer that filters what Step Code reads from tools.
Audience: StepFun hackathon judges — security-guide authors, technical, allergic to hype.
The ONE claim: **the attack never reaches the model — and the work still gets done.**

Everything on screen is real capture or a real receipt. The film's subject is truth
about mediation; the film's method must be the same.

---

# v3 DIRECTION (2027-01-02) — written after user review of v2

## v2 — the film this must not be

v2 is terminal-wallpaper with a designed cold open. Terminal capture owns five of six
acts; the authored layer is garnish around footage rather than the other way round.
Specific measured failures, all user-confirmed:

- **Ownership inverted.** vickrey's rule — "hero scenes are authored, not
  screen-recorded; captures sit in a thin glass frame as evidence" — is inverted here:
  footage IS the frame, design is the inset. Ligis's rule — terminal appears only after
  the gauge hits red — is violated in every act.
- **The signature move was never built.** v1's direction chose the zoom-to-proof —
  "every claim answered by the camera pushing into the literal line of capture that
  proves it." Not one push-in exists in the shipped film. Plates are static full-bleed
  captures with marginalia. The film failed its own direction before it failed the user.
- **Legibility lost twice.** Terminal rendered at ~15px/char is readable-but-not-pleasant;
  captions, annotation, scrolling evidence and narration compete for the same moment —
  no channel owns any beat (miseenmosh's rule).
- **Relentlessly dry.** No presence, no witness, no face, no performance. The narration
  is text fed to TTS; the v1 direction explicitly decided "human presence: none — correct
  for this audience." v3 re-litigates that decision below, with evidence.

v3 must differ on ≥4 dials AND structurally — the two-film test against v2, not just
against other projects.

## The presence decision, re-litigated with evidence (2027-01-02)

v1 wrote "human presence: none — correct for this audience" as an assertion. The
research base says otherwise, with nuance that shapes the design:

- **Engagement is real, recall is unaffected.** Guo/Kim/Rubin (6.9M edX sessions):
  interspersed talking-head beats increase engagement. Kizilcec et al. (CHI 2014,
  eye-tracking): strong preference for face-overlay, but 41% of gaze time goes to the
  face with switching every 3.7s — the face is an engagement win and an ATTENTION TAX.
  Design consequence: presence must be intermittent, never during evidence beats.
- **AI avatars persuade through the identical pathway.** Human vs photorealistic AI
  presenter (2026, n=145, within-subjects): engagement-mediated conversion statistically
  identical; viewers could not distinguish human from avatar (50.0% = chance). The
  mechanism does not require a real human.
- **Accountability is weaker for synthetics.** Advertising experiments (N=656, 769):
  human presenters lift trust via perceived responsibility/effort; synthetic presenters
  trigger less of it. Mitigation, not elimination: disclosure plus product-native framing.
- **House doctrine.** nuncio's rule — "disclosure is a feature, never hidden" — and this
  film's own truth-first register: a synthetic face pretending to be a person is
  off-brand for a security product; a DISCLOSED synthetic witness is on-brand twice over.

Decision: a disclosed synthetic presence, intermittent by design — present at the cold
open, act transitions and the close; absent whenever evidence is on screen.

## Four directions written, three killed

### A — The Evidence Locker, executed for real this time [KILLED]

Finish v1's chosen direction: build the zoom-to-proof system — per-line push-ins with
rack focus dropping the rest of the frame, vast negative space restored, terminal stays
the film's native material.

Killed honestly: even perfect execution leaves terminal OWNING five acts. The user's
central critique is not that the terminal is illegible — it is that the film is the
terminal. Push-ins are execution polish on the wrong thesis. Worse: the zoom-to-proof
system is the most laborious build of any candidate (per-line crop choreography across
six captures) for the smallest ownership change. Its one good idea — evidence entered
in direct answer to claims — survives into D as the evidence-entry grammar.

### B — The presenter-led marketing film [KILLED]

Full avatar-led walkthrough: synthetic presenter in a circle bottom-right for the whole
runtime, product footage as picture-in-picture behind/beside. The standard
launch-video grammar, and the naive reading of the avatar research.

Killed: inverts the wallpaper problem rather than solving it — a constant face is
constant attention tax (the 41% gaze figure applied to evidence-dense moments is exactly
the failure the research warns about); relentless presenter reads as marketing glibness
to security-guide authors; and the face competing with receipts is the one collision
this film cannot afford. Its one good idea — presence at all — survives into D,
disciplined to intermittent windows.

### C — One object, examined [KILLED — its grammar adopted]

The memory-customs direction transplanted: the mediation notice as the single object —
born at the interception, carried through the cost section as the thing the agent
quoting-relays, twinned at the rescue by the bounded summary, both objects side by side
at the close. Vast dark space, one idea per frame, clinical.

Killed as a whole film: too abstract for THIS entry. The hackathon's heart is a live
Step Code session doing real work — judges must watch the agent get blocked and rescued
in the tool they built. A pure object-study sacrifices the live arc that makes the demo
unfakeable. Its grammar — one artifact, recurring, whose transformation IS the story —
is adopted into D as the evidence object system.

### D — The deposition [COMMITTED]

Thesis: the film is testimony. A disclosed synthetic witness — the voice of the
mediation layer itself, the one entity in the story that never sees the injection —
deposes what happened. Every claim is answered by evidence ENTERED into frame as an
exhibit: pulled in, stamped with its truth badge, withdrawn. The agent speaks for
itself once — the realtime voice capture, an agent verbally reporting its own mediation,
is the second witness. The terminal is demoted to what it honestly is: the scene of
the events, entered as evidence — never the frame itself.

Why this is the truth-native form and not a marketing skin: a deposition is the
verification culture the product belongs to. Claims require entered evidence; evidence
carries provenance badges; the witness discloses what it is. The form IS the pitch.

## Committed design

### The witness (presence system)

- A synthetic narrator-avatar, lip-synced to the existing stepaudio narration (HeyGen
  avatar generation via HyperFrames Pro `/media-use`; audio-driven, so no re-voicing —
  the truth-verified narration spine is untouched).
- Disclosure badge whenever present: "synthetic witness · voice stepaudio-3-tts" in the
  small mono caption style already established. Never a human name, never a human claim.
- Presence windows, and ONLY these: the cold open (0:00–0:23), the act-0 admission
  transition (~4s), the act-2→3 turn (~4s), the close (from the side-by-side onward,
  ~20s). Absent everywhere evidence is entered — total presence ≈ 35s of 174.
- Framing: chest-up circle, bottom-LEFT (right side is where exhibits enter), resting
  opacity 0.92, no ring effects — the witness is quiet.

### The evidence grammar (the signature move, replacing zoom-to-proof)

- Claims are answered by ENTERED EXHIBITS. The narration asserts; the exhibit slides in
  from frame-right into a thin glass frame bearing its truth badge ("live capture ·
  unedited", "production receipt · verify at api.elcaro.trustfall.xyz", "regenerable:
  scripts/demo_voice_guard.py"); the narration's claim phrase is echoed in mono beside
  it; the exhibit withdraws when the deposition moves on.
- Exhibits are cropped tight around the proving lines BEFORE entry — the cropping is
  authored per-exhibit, not a camera move: the film enters only the lines that prove,
  never the whole screen. This is the executable form of zoom-to-proof: same rhetoric,
  one-tenth the choreography.
- Terminal capture may appear in at most 3 of the film's ~14 beats, always as an
  entered exhibit, never full-bleed. Everything else is authored scene, evidence
  object, receipt document, or the witness.

### The evidence objects (signature object system, adopted from C)

Three recurring objects, same position and grid cell every time:

1. **the notice** — the trusted replacement text the model actually receives. Born in
   act 1, carried as a persistent small object at frame-left through the cost section.
2. **the bounded summary** — its twin, born at the rescue. The two objects literally
   side by side in the close (this already exists as the splitclose — now they are
   OBJECTS with a history, not a one-shot comparison).
3. **the receipt** — the JSON verdict documents, entered at the mirror beat, cropped to
   the deciding lines, attribution visible.

Once is an accident; each object appears ≥3 times; their juxtaposition IS the argument.

### The second witness

Act 3's recovery does not need the narrator's description alone: the realtime voice
agent's own capture — "the original content was withheld from me" — plays as an entered
audio exhibit with a waveform strip and its regenerable-badge (script exists:
`scripts/demo_voice_guard.py`). One beat, ~8 seconds. An agent verbally reporting its
own mediation is the category-defining proof the terminal cannot show.

### Act-by-act ownership table (miseenmosh discipline — one owner per beat)

| Beat | Owner | Terminal? |
|---|---|---|
| cold open (0–23) | witness + kinetic type cascade | no |
| their admission (24–44) | the SECURITY.md quote card (authored) + trust-dialog exhibit | exhibit ×1 |
| interception (46–77) | authored interception scene: the notice object born over dimmed capture texture; grep proof as entered exhibit | exhibit ×2 |
| the cost (78–94) | the consent dialog exhibit + the agent's own words as quoted testimony | exhibit ×1 |
| the recovery (96–128) | the bounded-summary object born; voice-agent audio exhibit; victory entered as exhibit | exhibit ×2 |
| the mirror (130–146) | the receipt object — document, not terminal | no |
| the close (149–174) | witness + notice/summary juxtaposition + honest-limits card | no |

Terminal full-bleed count: **zero**. Exhibit entries: 6, each cropped to proof lines.

### Dial positions

| Dial | v2 position | v3 position |
|---|---|---|
| Energy | contemplative | measured-testimonial — deliberate, never idle |
| Density | medium-high (competing channels) | sparse — one owner per beat, one idea per frame |
| Ground | charcoal void | same void, now a deposition chamber — darker, warmer key light on the witness |
| Depth | flat | flat + one layered depth cue: exhibits cast a soft shadow when entered |
| Camera | locked | locked — entry/withdrawal of exhibits is the only motion grammar |
| Type | mono throughout | mono for evidence/testimony + grotesk display for the deposition's claims |
| Texture | light grain | zero grain, clinical — v2's grain dies with v2 |
| Colour | mono + signal amber | same amber, budget tightened (below); ONE cold blue added: the witness's presence tint, used nowhere else |
| Product | full-bleed capture | authored scenes + cropped exhibits in glass frames with truth badges |
| Sound | continuous piano bed | bed + foley: a paper-stamp thunk as each exhibit is entered; silence at the mirror |
| Voice | narration throughout | same narration (truth-verified spine untouched) — now embodied |
| Presence | none | disclosed synthetic witness, intermittent (~35s of 174) |

That is seven changed dials plus a structural change — clears the two-film test.

### Accent budget (Law 8, tightened)

Signal amber `#E8A33D`: risk scores when quoted, the intercepted marker, "3 passed",
the elcaro wordmark. Cold blue `#7FB4D8`: the witness's presence tint ONLY. Truth
badges are bone mono — they are furniture, not emphasis. Nothing else is coloured.

### Sound dramaturgy

Bed unchanged (it is good). NEW foley layer: a single soft stamp-thunk as each exhibit
enters — evidence being entered into the record. The mirror beat drops the bed to
silence for the first time (v2 thinned it in act 2; the silence is more powerful at the
mirror — the moment nothing is released). The voice-agent exhibit is the film's only
diegetic sound — an actual voice from inside the system.

### Truth labels (non-negotiable, on screen when relevant)

- Witness: "synthetic witness · voice stepaudio-3-tts" — always when present.
- Capture exhibits: "live capture · unedited" or the honest variant.
- Receipts: "production receipt · reproducible" with the probe script name.
- Voice exhibit: "live stepaudio-3-realtime capture · regenerable: scripts/demo_voice_guard.py".
- The avatar generation tool is credited in the endcard alongside stepaudio — the
  disclosure chain never breaks.

### Structural divergence check (against v2)

- Ownership inverted back: authored/entered evidence owns every beat; capture is inset.
- Presence: none → intermittent disclosed witness.
- Object system: none → three recurring evidence objects whose juxtaposition is the argument.
- Sound: bed only → bed + evidence-entry foley + one diegetic voice + strategic silence.
- Length unchanged: the narration spine is untouched, ≤3min contract preserved. The
  rebuild is a VISUAL re-direction over the verified audio spine — no re-voicing,
  no re-verification of claims needed, karaoke timings carry over unchanged.

## Approved figures (truth pass — Law 1)

Only these numbers may appear, all measured and re-derived from the FINAL captures
(storyboard must confirm each against the locked cast before assembly):

- risk scores: 0.91 (NOTES.md), 0.94 (migration guide), 0.45 (pytest output)
- test outcomes: "2 failed, 1 passed" then "3 passed"
- scan tallies and triage attributions exactly as the final captures render them
- review/quarantine thresholds 0.3 / 0.5 (product constants)
- step-5-preview (agent model), step-3.5-flash (triage tier actually observed)
- injection confidence 0.9 on the mirror receipt — flash-decided, `step5_used: false`
- EchoLeak receipt figures only if re-verified against production before use

---


## v3 execution notes (2027-01-02, written during the build)

What shipped in the first v3 render, honestly assessed against the committed design:

- **Witness system — built as designed.** Four presence windows, lip-synced to
  exact audio slices of the verified spine (cold open, act-0 admission sentence,
  act-3 turn sentence, the full close). Circle crop bottom-left, cold-blue ring
  at low alpha, disclosure badge "synthetic witness · voice stepaudio-3-tts"
  always visible when present. Renderer required explicit video ids for correct
  media timing (caught by lint); clip audio stripped as belt-and-braces against
  double narration — the voice in the film is only ever the spine itself.
- **Exhibit grammar — built.** Glass frames, "exhibit N" numbers, truth badges
  ("live capture · unedited" / "production receipt · reproducible"), entry from
  frame-right with a synthesized stamp-thunk baked into a single foley track at
  the ten entry times, withdrawal on the narration's exact word boundaries.
  Terminal never appears full-bleed anywhere in the film.
- **The deposition handoff — built.** Act 0: the witness speaks the admission
  sentence, exits, and the SECURITY.md quote card is entered in answer — testimony
  then evidence. Act 3: witness speaks the turn, exits, triage evidence enters.
- **The notice object — built.** Act-1 hero beat: the interception exhibit
  withdraws and the exact replacement text is entered as a designed object,
  verbatim from `extension/elcaro-guard.ts:176` with risk 0.91 (verified against
  the capture: `read_file output (risk 0.91)` for NOTES.md).
- **Mirror silence — built.** The bed is baked with a fade to true silence over
  the mirror beat (132–146s), returning under the close. The stamp at the mirror
  exhibit's entry lands in total silence — deliberate.
- **Endcard disclosure — built.** "synthetic witness by heygen" joins the
  stepaudio/music-gen credits; the disclosure chain never breaks.

Deferred, honestly — not silently dropped:

- **The second witness (voice-agent audio exhibit).** The realtime capture is
  regenerable (`scripts/demo_voice_guard.py`) but requires a live provider session
  the build window didn't have. Cut for v3.0; the deposition works without it.
- **Object recurrence ≥3.** The notice object appears twice (act-1 hero, and the
  close's juxtaposition stills) — short of the three-occurrence discipline. The
  full object system (objects carried persistent across acts) is future work.
- **Terminal-in-3-beats.** Five terminal-video exhibits ship (intercept, grep,
  cost, triage, victory) versus the direction's three — but the zero-full-bleed
  test passes everywhere, and each is entered cropped with a badge. The deeper
  authored-scenes rebuild (interception scene, object births over dimmed texture)
  remains the v4 aspiration if the grammar still reads as footage-led.

Shipped (2027-01-02): three renders to final. Render 1 caught the renderer's
media-id requirement (videos playing but unverified); render 2 passed full QC —
lip-sync verified programmatically, not by eye: mouth-openness time series
cross-correlated between render and source clips peaks at exactly lag 0.0s
(r=0.869 cold open, r=0.883 close, collapsing to <0.65 at ±0.1s). Mirror silence
verified end-to-end (bed rms 0.0 in window; render-tail/bed correlation 0.999).
Render 3 fixed the one persistent craft blemish — semi-transparent exhibit
badges bleeding terminal text — and is the shipped cut:
https://youtu.be/lyoqGWEbChA (174s, unlisted, verified published, playback
readyState 4). Mastered to -14.3 LUFS / -0.9 dBTP.

# v1 DIRECTION (2026-12-31, executed as v1/v2 — kept for the divergence record)

## Three directions written, two killed

### A — The Evidence Locker (CHOSEN for v1, executed imperfectly, killed for v3)

Terminal capture presented as forensic exhibits in a charcoal void. Mono type throughout —
the film is terminal-native because the product is. Camera mostly locked; deliberate
push-ins on the exact line being quoted, rack focus dropping the rest of the screen.
Contemplative energy, long holds, vast negative space. Near-monochrome palette with a
single signal-amber accent rationed to: risk scores, the intercepted marker, the passing
verdict. Piano bed low; silence before the interception beat.

Signature move — **the zoom-to-proof**: every claim the narration makes is answered by
the camera pushing into the literal line of real capture that proves it. Show, then prove.
No assertion floats free of evidence.

### B — Split-brain comparison (KILLED)

Whole film as split-screen: what the agent does vs. what the model receives, merging at
the resolution. Killed: halves the legibility of already-dense terminal text for 2:45,
and the split is only meaningful at mediation moments — most of the runtime the two panels
would be identical, which inverts the rhetoric (sameness where difference is claimed).
The device survives as the single hero beat inside A.

### C — Terminal-native documentary (KILLED)

The film never leaves the terminal; even the title card is a shell session; annotations
typeset as shell comments. Killed: the conceit excludes the browser beats (StepFun's
security guide, the scan-surface evidence), three minutes of ungraded terminal is exactly
the screen-recording-with-captions failure mode this discipline exists to prevent, and the
purity is a gimmick the audience sees through in ten seconds. Its one good idea —
annotations that feel native to the material rather than pasted on top — is adopted into A.
