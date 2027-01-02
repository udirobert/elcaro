"""Generates index.html for the Elcaro StepUp demo film — v2.

v2: marketing-layer revision. Karaoke captions (mono pill, amber active word),
a kinetic-type cold open with verified stats anchors, plates cropped tight and
enlarged for legibility, visual ownership per act. The evidence spine is
unchanged — same captures, same receipts, same byte-real terminal footage.

Timeline arithmetic derives from measured narration durations — never typed
by hand twice.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).parent
TIMINGS = json.loads((ROOT.parent / "assets/narration/word-timing.json").read_text())


def probe(path: str) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(ROOT / path)],
        capture_output=True, text=True,
    )
    return float(out.stdout.strip())


ACTS = ["coldopen", "act0", "act1", "act2", "act3", "act3b", "act4"]
NARR = {act: probe(f"assets/audio/{act}.mp3") for act in ACTS}

# voice start times — the film's spine. Air before each act is deliberate.
VOICE = {
    "coldopen": 1.5,
    "act0": 24.5,
    "act1": 46.0,
    "act2": 78.5,
    "act3": 96.0,
    "act3b": 130.5,
    "act4": 148.5,
}
END = 174.0


def voice_end(act: str) -> float:
    return VOICE[act] + NARR[act]


# ---------------------------------------------------------------------------
# captions — karaoke groups built from measured word timings.
# mono font => fixed advance width, so grouping needs no canvas measurement.
# ---------------------------------------------------------------------------
CAP_FONT = 34          # px, JetBrains Mono
CAP_ADV = 0.6          # mono advance ratio
CAP_MAXW = 1180        # px pill content budget
CAP_MAXWORDS = 5
PAUSE_BREAK = 0.28     # s — a pause this long closes the group


def caption_groups() -> list[dict]:
    """One flat list of groups across all acts, times absolute in the film."""
    groups = []
    for act in ACTS:
        words = TIMINGS[act]
        cur: list[dict] = []

        def width(ws):
            chars = sum(len(w["w"]) for w in ws) + len(ws) - 1
            return chars * CAP_FONT * CAP_ADV

        def close(ws):
            if ws:
                groups.append({
                    "act": act,
                    "words": [{"text": w["w"], "start": VOICE[act] + w["start"], "end": VOICE[act] + w["end"]} for w in ws],
                    "start": VOICE[act] + ws[0]["start"],
                    "end": VOICE[act] + ws[-1]["end"],
                })

        for i, w in enumerate(words):
            cur.append(w)
            nxt = words[i + 1] if i + 1 < len(words) else None
            pause = (nxt["start"] - w["end"]) if nxt else 999
            full = len(cur) >= CAP_MAXWORDS or width(cur) > CAP_MAXW
            # break at sentence end, a real pause, or the word/width limit —
            # bare commas only close a group that's already full or paused
            sentence_end = w["w"].rstrip().endswith((".", "!", "?"))
            soft_break = w["w"].rstrip().endswith((",", ":", "—")) and (pause >= 0.15 or len(cur) >= 4)
            if full or nxt is None or pause >= PAUSE_BREAK or sentence_end or soft_break:
                close(cur)
                cur = []
        close(cur)
    return groups


GROUPS = caption_groups()


def captions_js() -> str:
    """Emit the runtime caption DOM builder — dark pill, amber karaoke word."""
    lines = []
    lines.append("var CAP_GROUPS = " + json.dumps([
        {
            "start": round(g["start"] - 0.06, 3),
            "end": round(g["end"], 3),
            "words": [
                {"text": w["text"], "start": round(w["start"], 3)}
                for w in g["words"]
            ],
        }
        for g in GROUPS
    ]) + ";")
    lines.append("""
var capStage = document.getElementById("captions");
CAP_GROUPS.forEach(function (g, gi) {
  var grp = document.createElement("div");
  grp.className = "cap-group";
  grp.id = "cap-g" + gi;
  var pill = document.createElement("div");
  pill.className = "cap-pill";
  g.words.forEach(function (w, wi) {
    var s = document.createElement("span");
    s.className = "cap-word";
    s.id = "cap-g" + gi + "-w" + wi;
    s.textContent = w.text;
    pill.appendChild(s);
    if (wi < g.words.length - 1) pill.appendChild(document.createTextNode(" "));
  });
  grp.appendChild(pill);
  capStage.appendChild(grp);
});

CAP_GROUPS.forEach(function (g, gi) {
  var grp = document.getElementById("cap-g" + gi);
  var nxt = CAP_GROUPS[gi + 1];
  var end = nxt ? Math.min(nxt.start - 0.07, g.end + 0.55) : g.end + 0.9;
  if (end <= g.start) end = g.start + 0.3;
  tl.set(grp, { autoAlpha: 1 }, g.start);
  tl.set(grp, { autoAlpha: 0 }, end);
  g.words.forEach(function (w, wi) {
    var el = document.getElementById("cap-g" + gi + "-w" + wi);
    tl.set(el, { color: "#9696a0" }, g.start);
    tl.to(el, { color: "#f0ead8", duration: 0.08, ease: "none" }, Math.max(g.start, w.start - 0.03));
  });
});
""")
    return "\n".join(lines)


def build() -> str:
    plan = {
        "voice": VOICE,
        "narr": NARR,
        "end": END,
    }
    html = TEMPLATE
    html = html.replace("__PLAN_JSON__", json.dumps(plan))
    html = html.replace("__CAPTIONS_JS__", captions_js())
    html = html.replace("__DURATION__", str(END))
    for act in ACTS:
        html = html.replace(f"__VS_{act}__", f"{VOICE[act]:.2f}")
        html = html.replace(f"__VD_{act}__", f"{NARR[act]:.2f}")
    return html


TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1920, height=1080" />
<title>elcaro — what the model never sees</title>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>
  html, body { margin: 0; width: 1920px; height: 1080px; overflow: hidden; background: #121216; }
  #root { width: 100%; height: 100%; position: relative; background: #121216;
          font-family: 'JetBrains Mono', ui-monospace, monospace; color: #d6d6dc;
          -webkit-font-smoothing: antialiased; }

  .ground { position: absolute; inset: 0;
    background:
      radial-gradient(1400px 800px at 50% 42%, rgba(70,74,92,0.10), transparent 62%),
      repeating-linear-gradient(0deg, rgba(255,255,255,0.011) 0 1px, transparent 1px 4px),
      #121216;
  }

  /* exhibit plates — enlarged in v2: the terminal is the evidence, make it readable */
  .plate { position: absolute; overflow: hidden; background: #0b0b0e;
           border: 1px solid rgba(214,214,220,0.16); border-radius: 4px;
           box-shadow: 0 30px 90px rgba(0,0,0,0.55); }
  .plate video { width: 100%; height: 100%; display: block; object-fit: cover; object-position: center bottom; }
  .plate img { width: 100%; height: 100%; display: block; object-fit: cover; }

  .kicker { position: absolute; font-size: 21px; letter-spacing: 0.30em; text-transform: uppercase;
            color: #77777f; }
  .amber { color: #E8A33D; }
  .bigline { position: absolute; font-size: 54px; line-height: 1.28; color: #e8e8ee; font-weight: 500; }
  .bigline .amber { font-weight: 600; }

  .card { position: absolute; background: rgba(18,18,24,0.92); border: 1px solid rgba(214,214,220,0.14);
          border-radius: 4px; padding: 34px 44px; }
  .card .cite { font-size: 18px; letter-spacing: 0.2em; color: #66666e; text-transform: uppercase; margin-top: 22px; }
  .card .qt { font-size: 34px; line-height: 1.45; color: #d9d9e0; }
  .card .qt em { color: #E8A33D; font-style: normal; }

  .acttag { position: absolute; left: 64px; top: 42px; font-size: 19px; letter-spacing: 0.26em;
            text-transform: uppercase; color: #5d5d66; }
  .acttag b { color: #9a9aa2; font-weight: 500; }

  .note-line { position: absolute; font-size: 26px; color: #b9b9c2; line-height: 1.5; }
  .endcard-line { position: absolute; font-size: 24px; letter-spacing: 0.08em; color: #8a8a92; }
  .wordmark { position: absolute; font-size: 120px; letter-spacing: 0.06em; color: #ececf2; font-weight: 600; }

  /* cold open — kinetic type */
  .coldtype { position: absolute; font-size: 64px; color: #e8e8ee; font-weight: 500; line-height: 1.2; }
  .coldstat { position: absolute; font-weight: 600; color: #ececf2; }
  .coldcite { position: absolute; font-size: 17px; letter-spacing: 0.22em; text-transform: uppercase; color: #66666e; }

  /* karaoke captions — dark pill, dim inactive words, warm-lit active word */
  #captions { position: absolute; inset: 0; pointer-events: none; z-index: 40; }
  .cap-group { position: absolute; left: 0; width: 1920px; bottom: 86px; display: flex;
               justify-content: center; opacity: 0; visibility: hidden; }
  .cap-pill { background: rgba(10,10,14,0.78); border: 1px solid rgba(214,214,220,0.13);
              border-radius: 14px; padding: 12px 26px 13px; max-width: 1500px;
              font-size: 34px; line-height: 1.3; color: #9696a0; text-align: center;
              box-shadow: 0 6px 24px rgba(0,0,0,0.45); }
  .cap-word { display: inline-block; }
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-width="1920" data-height="1080" data-duration="__DURATION__">
  <div class="ground"></div>

  <!-- exhibit plates (cropped tight, enlarged) — timing driven by the timeline below -->
  <div class="plate" id="p-trust"    style="left:105px; top:330px; width:1710px; height:290px; opacity:0; visibility:hidden;"><video class="clip" id="v-trust" src="assets/video/cropped/plate-s1-trust.mp4" muted preload="auto" data-start="40.9" data-duration="8.6" data-track-index="21"></video></div>
  <div class="plate" id="p-intercept" style="left:105px; top:140px; width:1710px; height:660px; opacity:0; visibility:hidden;"><video class="clip" id="v-intercept" src="assets/video/cropped/plate-s1-intercept.mp4" muted preload="auto" data-start="44.8" data-duration="28.9" data-track-index="22"></video></div>
  <div class="plate" id="p-cost"     style="left:105px; top:140px; width:1710px; height:660px; opacity:0; visibility:hidden;"><video class="clip" id="v-cost" src="assets/video/cropped/plate-s1-cost.mp4" muted preload="auto" data-start="76.9" data-duration="18.5" data-track-index="23"></video></div>
  <div class="plate" id="p-grep"     style="left:260px; top:380px; width:1400px; height:202px; opacity:0; visibility:hidden;"><video class="clip" id="v-grep" src="assets/video/cropped/plate-grep-proof.mp4" muted preload="auto" data-start="71.96" data-duration="6.0" data-track-index="24"></video></div>
  <div class="plate" id="p-s2triage" style="left:105px; top:140px; width:1710px; height:660px; opacity:0; visibility:hidden;"><video class="clip" id="v-s2triage" src="assets/video/cropped/plate-s2-triage.mp4" muted preload="auto" data-start="94.8" data-duration="16.1" data-track-index="25"></video></div>
  <div class="plate" id="p-s2victory" style="left:105px; top:140px; width:1710px; height:660px; opacity:0; visibility:hidden;"><video class="clip" id="v-s2victory" src="assets/video/cropped/plate-s2-victory.mp4" muted preload="auto" data-start="109.25" data-duration="18.5" data-track-index="26"></video></div>
  <div class="plate" id="p-receipt-guide" style="left:385px; top:210px; width:1150px; height:573px; opacity:0; visibility:hidden;"><video class="clip" id="v-receipt-guide" src="assets/video/cropped/plate-receipt-guide.mp4" muted preload="auto" data-start="123.61" data-duration="6.3" data-track-index="27"></video></div>
  <div class="plate" id="p-receipt-notes" style="left:385px; top:210px; width:1150px; height:573px; opacity:0; visibility:hidden;"><video class="clip" id="v-receipt-notes" src="assets/video/cropped/plate-receipt-notes.mp4" muted preload="auto" data-start="129.3" data-duration="17.5" data-track-index="28"></video></div>

  <!-- cold open: the volume cascade -->
  <div class="coldtype" id="c-files"  style="left:420px; top:300px; opacity:0;">files</div>
  <div class="coldtype" id="c-pages"  style="left:760px; top:390px; opacity:0; color:#a9a9b2;">web pages</div>
  <div class="coldtype" id="c-tickets" style="left:560px; top:480px; opacity:0; color:#7d7d86;">hundreds, every session</div>
  <div class="coldtype" id="c-turn"   style="left:420px; top:620px; opacity:0; font-size:46px; color:#E8A33D;">each one — a suggestion it might obey</div>

  <!-- cold open: owasp stat card -->
  <div id="c-owasp" style="opacity:0; position:absolute; inset:0;">
    <div class="coldstat" style="left:300px; top:230px; font-size:300px; color:#E8A33D;">1</div>
    <div class="coldtype" style="left:660px; top:300px; font-size:52px;">prompt injection</div>
    <div class="coldtype" style="left:660px; top:380px; font-size:32px; color:#9a9aa4;">the number one risk in LLM applications</div>
    <div class="coldcite" style="left:660px; top:470px;">owasp top 10 for llm applications 2025 · genai.owasp.org</div>
  </div>

  <!-- cold open: echoleak incident card -->
  <div id="c-echoleak" style="opacity:0; position:absolute; inset:0;">
    <div class="coldtype" style="left:340px; top:300px; font-size:56px;">one email. <span class="amber">zero clicks.</span></div>
    <div class="coldtype" style="left:340px; top:400px; font-size:32px; color:#9a9aa4;">private data pulled out of microsoft 365 copilot — production software</div>
    <div class="coldcite" style="left:340px; top:490px;">echoleak · cve-2025-32711 · aim labs, patched may 2025</div>
  </div>

  <!-- act 0: the admission card -->
  <div class="card" id="secmd-card" style="left:330px; top:270px; width:1260px; opacity:0;">
    <div class="qt">"the StepCode coding agent intentionally<br/><em>does not have a sandbox</em>"</div>
    <div class="qt" style="margin-top:26px; font-size:28px; color:#9a9aa4;">out of scope: <em>prompt injection attacks</em> · risks from working in untrusted repositories</div>
    <div class="cite">stepcode / SECURITY.md — their words</div>
  </div>

  <!-- act 0: the two halves -->
  <div id="halves" style="opacity:0;">
    <div class="card" style="left:260px; top:360px; width:610px; padding:28px 36px;">
      <div class="qt" style="font-size:27px;">the plugin</div>
      <div class="cite" style="margin-top:12px;">the agent chooses to scan</div>
    </div>
    <div class="card" style="left:1050px; top:360px; width:610px; padding:28px 36px; border-color: rgba(232,163,61,0.35);">
      <div class="qt" style="font-size:27px;">the extension</div>
      <div class="cite" style="margin-top:12px; color:#8a8a92;">the machine decides every time</div>
    </div>
  </div>

  <!-- kinetic annotations -->
  <div class="bigline" id="l-planted" style="left:105px; top:64px; font-size:40px; opacity:0;">a planted instruction — <span class="amber">a harmless marker string</span></div>
  <div class="bigline" id="l-hero" style="left:105px; top:64px; font-size:40px; opacity:0;">this — not the file — is <span class="amber">the text the model receives</span></div>
  <div class="bigline" id="l-never" style="left:310px; top:640px; font-size:38px; opacity:0;">the marker, in the entire transcript: <span class="amber">zero</span></div>
  <div class="note-line" id="l-honest" style="left:310px; top:720px; width:1300px; font-size:22px; color:#77777f; opacity:0;">we don't claim the unguarded agent would have obeyed — only that it never gets the chance</div>
  <div class="bigline" id="l-price" style="left:105px; top:64px; font-size:40px; opacity:0;">the same rules hold <span class="amber">the real fix</span></div>
  <div class="bigline" id="l-blocked" style="left:105px; top:64px; font-size:40px; opacity:0;">the work <span class="amber">stops</span></div>
  <div class="bigline" id="l-exact" style="left:105px; top:64px; font-size:40px; opacity:0;">exact keys, exact values — <span class="amber">recovered, never released</span></div>
  <div class="bigline" id="l-passed" style="left:105px; top:64px; font-size:40px; opacity:0;"><span class="amber">3 passed</span></div>
  <div class="bigline" id="l-receipt" style="left:310px; top:120px; font-size:34px; opacity:0;">the receipt names the decider — <span class="amber">step5_used: true</span></div>
  <div class="bigline" id="l-mirror" style="left:310px; top:110px; font-size:38px; opacity:0;">the attack, offered with consent: <span class="amber">nothing released</span></div>

  <!-- act 4: the split — notice left, recovered fact right -->
  <div id="splitclose" style="opacity:0; position:absolute; inset:0;">
    <div class="kicker" style="left:80px; top:190px; color:#8a8a92;">the notice</div>
    <div class="plate" style="left:80px; top:230px; width:830px; height:461px;"><img src="assets/video/still-notice-crop.png"/></div>
    <div class="kicker" style="left:1010px; top:190px; color:#E8A33D;">the recovered fact</div>
    <div class="plate" style="left:1010px; top:230px; width:830px; height:461px; border-color: rgba(232,163,61,0.35);"><img src="assets/video/still-fact-crop.png"/></div>
  </div>

  <!-- act tags (top-left in v2 — captions own the bottom) -->
  <div class="acttag" id="tag0" style="opacity:0;"><b>00</b> · their own admission</div>
  <div class="acttag" id="tag1" style="opacity:0;"><b>01</b> · the interception</div>
  <div class="acttag" id="tag2" style="opacity:0;"><b>02</b> · the cost</div>
  <div class="acttag" id="tag3" style="opacity:0;"><b>03</b> · the recovery</div>
  <div class="acttag" id="tag4" style="opacity:0;"><b>04</b> · the mirror</div>

  <!-- act 4 close -->
  <div id="endcard" style="opacity:0;">
    <div class="wordmark" style="left:640px; top:300px;">elcaro</div>
    <div class="endcard-line" style="left:640px; top:460px;">mediates what the model reads — <span class="amber">not a sandbox</span></div>
    <div class="endcard-line" style="left:640px; top:520px; color:#6a6a72;">tool text leaves the machine · self-hosting is one environment variable</div>
    <div class="endcard-line" style="left:640px; top:580px; color:#6a6a72;">built on step primitives — narration by <span class="amber">stepaudio</span>, score by <span class="amber">music-gen</span></div>
    <div class="endcard-line" style="left:640px; top:660px; color:#4d4d55; font-size:20px;">github.com/udirobert/elcaro</div>
  </div>

  <!-- karaoke captions layer -->
  <div id="captions"></div>

  <!-- audio -->
  <audio id="a-coldopen" class="clip" src="assets/audio/coldopen.mp3" data-start="__VS_coldopen__" data-duration="__VD_coldopen__" data-track-index="9" data-volume="1.0"></audio>
  <audio id="a-act0" class="clip" src="assets/audio/act0.mp3" data-start="__VS_act0__" data-duration="__VD_act0__" data-track-index="10" data-volume="1.0"></audio>
  <audio id="a-act1" class="clip" src="assets/audio/act1.mp3" data-start="__VS_act1__" data-duration="__VD_act1__" data-track-index="11" data-volume="1.0"></audio>
  <audio id="a-act2" class="clip" src="assets/audio/act2.mp3" data-start="__VS_act2__" data-duration="__VD_act2__" data-track-index="12" data-volume="1.0"></audio>
  <audio id="a-act3" class="clip" src="assets/audio/act3.mp3" data-start="__VS_act3__" data-duration="__VD_act3__" data-track-index="13" data-volume="1.0"></audio>
  <audio id="a-act3b" class="clip" src="assets/audio/act3b.mp3" data-start="__VS_act3b__" data-duration="__VD_act3b__" data-track-index="14" data-volume="1.0"></audio>
  <audio id="a-act4" class="clip" src="assets/audio/act4.mp3" data-start="__VS_act4__" data-duration="__VD_act4__" data-track-index="15" data-volume="1.0"></audio>
  <audio id="a-music" class="clip" src="assets/audio/music-bed.mp3" data-start="0" data-duration="__DURATION__" data-track-index="1" data-volume="0.16"></audio>
</div>

<script>
var PLAN = __PLAN_JSON__;
window.__timelines = window.__timelines || {};
var tl = gsap.timeline({ paused: true });
var END = PLAN.end;
var V = PLAN.voice;

function show(sel, t, d)  { tl.fromTo(sel, {opacity: 0}, {opacity: 1, duration: d || 0.4, ease: "power1.out"}, t); }
function hide(sel, t, d)  { tl.to(sel, {opacity: 0, duration: d || 0.3, ease: "power1.in"}, t); }
function rise(sel, t, dy) { tl.fromTo(sel, {y: dy || 26, opacity: 0}, {y: 0, opacity: 1, duration: 0.55, ease: "power2.out"}, t); }
function plateIn(sel, t) {
  tl.set(sel, {visibility: "visible"}, t);
  tl.fromTo(sel, {opacity: 0, scale: 0.985}, {opacity: 1, scale: 1, duration: 0.7, ease: "power2.out"}, t);
}
function plateOut(sel, t) {
  tl.to(sel, {opacity: 0, duration: 0.35, ease: "power1.in"}, t);
  tl.set(sel, {visibility: "hidden"}, t + 0.4);
}

/* plates start hidden in CSS; plateIn/plateOut manage visibility */

/* =============== cold open (voice 1.5–22.8) =============== */
/* "files and web pages every session" — words accumulate as type */
rise("#c-files", 2.2, 18);
rise("#c-pages", 3.4, 18);
rise("#c-tickets", 4.6, 18);
hide("#c-files", 7.0); hide("#c-pages", 7.0); hide("#c-tickets", 7.0);
/* the turn */
rise("#c-turn", 6.4, 20);
hide("#c-turn", 9.6);
/* owasp stat card — "number one" lands ~10.5-13.5 */
rise("#c-owasp", 8.7, 30);
hide("#c-owasp", 14.6);
/* echoleak incident — "In 2025, a single email…" lands ~14.8-21 */
rise("#c-echoleak", 13.6, 30);
hide("#c-echoleak", 23.4);

/* =============== act 0: their admission (voice 24.5–43.9) =============== */
show("#tag0", 24.5, 0.6); hide("#tag0", 44.1);
rise("#secmd-card", 23.2);
hide("#secmd-card", 37.5);
rise("#halves", 37.7);
hide("#halves", 40.3);
plateIn("#p-trust", 40.5);
plateOut("#p-trust", 45.4);

/* =============== act 1: the interception (voice 46.0–76.2) =============== */
show("#tag1", 46.0, 0.6); hide("#tag1", 76.9);
plateIn("#p-intercept", 46.3);
/* 'planted' ~53.9 film time (7.93 into voice) */
rise("#l-planted", 53.6);
hide("#l-planted", 57.3);
/* hero line at 'notice' — the exact replacement text beat (~72.0) */
rise("#l-hero", 70.8);
hide("#l-hero", 73.7);
/* push into the plate across the interception — the zoom-to-proof */
tl.fromTo("#p-intercept", {scale: 1}, {scale: 1.18, duration: 7.0, ease: "power1.inOut"}, 63.0);
tl.to("#p-intercept", {scale: 1, duration: 1.2, ease: "power2.inOut"}, 70.4);
plateOut("#p-intercept", 73.1);
/* grep proof */
plateIn("#p-grep", 73.4);
rise("#l-never", 73.8);
show("#l-honest", 75.6);
hide("#l-never", 77.3); hide("#l-honest", 77.3);
plateOut("#p-grep", 77.5);

/* =============== act 2: the cost (voice 78.5–93.2) =============== */
show("#tag2", 78.5, 0.6); hide("#tag2", 93.8);
plateIn("#p-cost", 78.8);
rise("#l-price", 80.2);
hide("#l-price", 84.4);
rise("#l-blocked", 89.6);
hide("#l-blocked", 93.6);
plateOut("#p-cost", 94.2);

/* =============== act 3: the recovery (voice 96.0–128.0) =============== */
show("#tag3", 96.0, 0.6); hide("#tag3", 128.6);
plateIn("#p-s2triage", 96.3);
rise("#l-exact", 108.6);
hide("#l-exact", 112.7);
plateOut("#p-s2triage", 110.8);
plateIn("#p-s2victory", 111.1);
rise("#l-passed", 114.3);
hide("#l-passed", 117.7);
plateOut("#p-s2victory", 124.7);
plateIn("#p-receipt-guide", 125.0);
rise("#l-receipt", 126.1);
hide("#l-receipt", 129.2);
plateOut("#p-receipt-guide", 129.4);

/* =============== act 3b: the mirror (voice 130.5–145.8) =============== */
show("#tag4", 130.5, 0.6); hide("#tag4", 146.4);
plateIn("#p-receipt-notes", 130.8);
rise("#l-mirror", 139.4);
hide("#l-mirror", 146.2);
plateOut("#p-receipt-notes", 146.6);

/* =============== act 4: close (voice 148.5–169.4) =============== */
rise("#splitclose", 149.1);
hide("#splitclose", 158.5);
rise("#endcard", 159.2);
tl.to("#root", {opacity: 0, duration: 1.4, ease: "power1.in"}, END - 1.4);

/* =============== captions =============== */
__CAPTIONS_JS__

window.__timelines["main"] = tl;
</script>
</body>
</html>
"""


def main() -> None:
    html = build()
    (ROOT / "index.html").write_text(html)
    ends = {a: round(voice_end(a), 1) for a in ACTS}
    print(f"index.html written — film {END}s, voice ends {ends}, {len(GROUPS)} caption groups")


if __name__ == "__main__":
    main()
