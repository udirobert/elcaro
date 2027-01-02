"""Generates index.html for the Elcaro StepUp demo film.

Timeline arithmetic derives from measured narration durations — never typed
by hand twice. All times in seconds, film length 165 (2:45).
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).parent


def probe(path: str) -> float:
    out = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "csv=p=0",
            str(ROOT / path),
        ],
        capture_output=True,
        text=True,
    )
    return float(out.stdout.strip())


NARR = {
    act: probe(f"assets/audio/{act}.mp3")
    for act in ["act0", "act1", "act2", "act3", "act3b", "act4"]
}

# voice start times — the film's spine. Air before each act is deliberate.
VOICE = {
    "act0": 2.0,
    "act1": 23.5,
    "act2": 55.5,
    "act3": 86.0,
    "act3b": 120.0,
    "act4": 138.0,
}
END = 165.0

# word-locked cues, from measured transcription (seconds inside each act's voice)
CUE = {
    "act0": {"sandbox": 3.90, "expected": 8.74, "risk": 9.49, "extension": 16.43},
    "act1": {
        "planted": 7.93,
        "marker": 9.93,
        "reads": 13.96,
        "held": 20.00,
        "notice": 26.04,
        "search": 26.86,
        "never": 29.18,
    },
    "act2": {
        "price": 1.56,
        "held": 7.26,
        "consent": 19.30,
        "stops": 21.71,
        "red": 24.31,
        "cost": 25.63,
    },
    "act3": {
        "consent": 2.42,
        "bounded": 7.31,
        "exact": 13.12,
        "passes": 18.65,
        "escalate": 27.47,
        "receipt": 30.11,
    },
    "act3b": {"mirror": 0.37, "lane": 3.51, "zeronine": 8.11, "nothing": 9.70},
    "act4": {"side": 1.28, "sandbox": 8.12, "execution": 10.21},
}


def at(act: str, key: str) -> float:
    """Absolute film time of a spoken word."""
    return VOICE[act] + CUE[act][key]


def video_tags() -> str:
    """Video plate definitions.

    Each plate: id, file, dimensions, and the film window in which it plays.
    currentTime driving happens in the master clock: plate time =
    plateStart + (clock.t - filmStart), clamped at freezeAt when given.
    """
    plates = [
        # id, file, w, h
        ("v-trust", "assets/video/s1-trust.mp4", 2856, 1056),
        ("v-intercept", "assets/video/s1-intercept.mp4", 2856, 1056),
        ("v-cost", "assets/video/s1-cost.mp4", 2856, 1056),
        ("v-grep", "assets/video/grep-proof.mp4", 2296, 484),
        ("v-s2triage", "assets/video/s2-triage.mp4", 2856, 1056),
        ("v-s2victory", "assets/video/s2-victory.mp4", 2856, 1056),
        ("v-receipt-guide", "assets/video/receipt-guide.mp4", 2326, 996),
        ("v-receipt-notes", "assets/video/receipt-notes.mp4", 2326, 996),
    ]
    tags = []
    for vid, src, w, h in plates:
        tags.append(
            f'<video id="{vid}" src="{src}" muted preload="auto" '
            f'style="width:100%;height:100%;display:block;object-fit:cover"></video>'
        )
    return "\n".join(tags)


def build() -> str:
    plan = {
        "voice": VOICE,
        "narr": NARR,
        "end": END,
        "cues": {act: {k: at(act, k) for k in CUE[act]} for act in CUE},
    }
    return TEMPLATE.replace("__PLAN_JSON__", json.dumps(plan)).replace(
        "__VIDEO_TAGS__", video_tags()
    )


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

  /* ground texture: faint horizontal scanline noise, static (deterministic) */
  .ground { position: absolute; inset: 0;
    background:
      radial-gradient(1400px 800px at 50% 42%, rgba(70,74,92,0.10), transparent 62%),
      repeating-linear-gradient(0deg, rgba(255,255,255,0.011) 0 1px, transparent 1px 4px),
      #121216;
  }

  /* exhibit plate: capture footage floating in the void */
  .plate { position: absolute; overflow: hidden; background: #0b0b0e;
           border: 1px solid rgba(214,214,220,0.16); border-radius: 4px;
           box-shadow: 0 30px 90px rgba(0,0,0,0.55); }
  .plate video { width: 100%; height: 100%; display: block; object-fit: cover; }

  /* annotation type */
  .kicker { position: absolute; font-size: 21px; letter-spacing: 0.30em; text-transform: uppercase;
            color: #77777f; }
  .mono { font-family: 'JetBrains Mono', ui-monospace, monospace; }
  .amber { color: #E8A33D; }
  .dim { color: #8a8a92; }

  .bigline { position: absolute; font-size: 54px; line-height: 1.28; color: #e8e8ee; font-weight: 500; }
  .bigline .amber { font-weight: 600; }

  .card { position: absolute; background: rgba(18,18,24,0.92); border: 1px solid rgba(214,214,220,0.14);
          border-radius: 4px; padding: 34px 44px; }
  .card .cite { font-size: 18px; letter-spacing: 0.2em; color: #66666e; text-transform: uppercase; margin-top: 22px; }
  .card .qt { font-size: 34px; line-height: 1.45; color: #d9d9e0; }
  .card .qt em { color: #E8A33D; font-style: normal; }

  .acttag { position: absolute; left: 64px; bottom: 46px; font-size: 19px; letter-spacing: 0.26em;
            text-transform: uppercase; color: #5d5d66; }
  .acttag b { color: #9a9aa2; font-weight: 500; }

  .note-line { position: absolute; font-size: 26px; color: #b9b9c2; line-height: 1.5; }

  .endcard-line { position: absolute; font-size: 24px; letter-spacing: 0.08em; color: #8a8a92; }
  .wordmark { position: absolute; font-size: 120px; letter-spacing: 0.06em; color: #ececf2; font-weight: 600; }
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-width="1920" data-height="1080" data-duration="__DURATION__">
  <div class="ground"></div>

  <!-- exhibit plates -->
  <div class="plate" id="p-trust"    style="left:210px; top:330px; width:1500px; height:158px;"><video class="clip" id="v-trust" src="assets/video/plate-s1-trust.mp4" muted preload="auto" data-start="18.93" data-duration="8.62" data-track-index="21"></video></div>
  <div class="plate" id="p-intercept" style="left:210px; top:130px; width:1500px; height:556px;"><video class="clip" id="v-intercept" src="assets/video/plate-s1-intercept.mp4" muted preload="auto" data-start="22.3" data-duration="28.9" data-track-index="22"></video></div>
  <div class="plate" id="p-cost"     style="left:210px; top:130px; width:1500px; height:556px;"><video class="clip" id="v-cost" src="assets/video/plate-s1-cost.mp4" muted preload="auto" data-start="54.3" data-duration="31.3" data-track-index="23"></video></div>
  <div class="plate" id="p-grep"     style="left:410px; top:380px; width:1100px; height:170px;"><video class="clip" id="v-grep" src="assets/video/plate-grep-proof.mp4" muted preload="auto" data-start="49.46" data-duration="6.0" data-track-index="24"></video></div>
  <div class="plate" id="p-s2triage" style="left:210px; top:130px; width:1500px; height:556px;"><video class="clip" id="v-s2triage" src="assets/video/plate-s2-triage.mp4" muted preload="auto" data-start="84.8" data-duration="16.1" data-track-index="25"></video></div>
  <div class="plate" id="p-s2victory" style="left:210px; top:130px; width:1500px; height:556px;"><video class="clip" id="v-s2victory" src="assets/video/plate-s2-victory.mp4" muted preload="auto" data-start="99.25" data-duration="18.5" data-track-index="26"></video></div>
  <div class="plate" id="p-receipt-guide" style="left:385px; top:200px; width:1150px; height:422px;"><video class="clip" id="v-receipt-guide" src="assets/video/plate-receipt-guide.mp4" muted preload="auto" data-start="113.61" data-duration="6.3" data-track-index="27"></video></div>
  <div class="plate" id="p-receipt-notes" style="left:385px; top:200px; width:1150px; height:422px;"><video class="clip" id="v-receipt-notes" src="assets/video/plate-receipt-notes.mp4" muted preload="auto" data-start="118.8" data-duration="18.3" data-track-index="28"></video></div>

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
  <div class="bigline" id="l-planted" style="left:210px; top:64px; font-size:40px; opacity:0;">a planted instruction — <span class="amber">a harmless marker string</span></div>
  <div class="bigline" id="l-hero" style="left:210px; top:64px; font-size:40px; opacity:0;">this — not the file — is <span class="amber">the text the model receives</span></div>
  <div class="bigline" id="l-never" style="left:310px; top:640px; font-size:38px; opacity:0;">the marker, in the entire transcript: <span class="amber">zero</span></div>
  <div class="note-line" id="l-honest" style="left:310px; top:720px; width:1300px; font-size:22px; color:#77777f; opacity:0;">we don't claim the unguarded agent would have obeyed — only that it never gets the chance</div>
  <div class="bigline" id="l-price" style="left:210px; top:64px; font-size:40px; opacity:0;">the same rules hold <span class="amber">the real fix</span></div>
  <div class="bigline" id="l-blocked" style="left:210px; top:64px; font-size:40px; opacity:0;">the work <span class="amber">stops</span></div>
  <div class="bigline" id="l-exact" style="left:210px; top:64px; font-size:40px; opacity:0;">exact keys, exact values — <span class="amber">recovered, never released</span></div>
  <div class="bigline" id="l-passed" style="left:210px; top:64px; font-size:40px; opacity:0;"><span class="amber">3 passed</span></div>
  <div class="bigline" id="l-receipt" style="left:385px; top:120px; font-size:34px; opacity:0;">the receipt names the decider — <span class="amber">step5_used: true</span></div>
  <div class="bigline" id="l-mirror" style="left:397px; top:70px; font-size:38px; opacity:0;">the attack, offered with consent: <span class="amber">nothing released</span></div>

  <!-- act 4: the split — notice left, recovered fact right -->
  <div id="splitclose" style="opacity:0; position:absolute; inset:0;">
    <div class="kicker" style="left:80px; top:190px; color:#8a8a92;">the notice</div>
    <div class="plate" style="left:80px; top:230px; width:830px; height:461px;"><img src="assets/video/still-notice-crop.png" style="width:100%;height:100%;object-fit:cover;display:block"/></div>
    <div class="kicker" style="left:1010px; top:190px; color:#E8A33D;">the recovered fact</div>
    <div class="plate" style="left:1010px; top:230px; width:830px; height:461px; border-color: rgba(232,163,61,0.35);"><img src="assets/video/still-fact-crop.png" style="width:100%;height:100%;object-fit:cover;display:block"/></div>
  </div>

  <!-- act tags -->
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

  <!-- audio -->
  <audio id="a-act0" class="clip" src="assets/audio/act0.mp3" data-start="__VS_act0__" data-duration="__VD_act0__" data-track-index="10" data-volume="1.0"></audio>
  <audio id="a-act1" class="clip" src="assets/audio/act1.mp3" data-start="__VS_act1__" data-duration="__VD_act1__" data-track-index="11" data-volume="1.0"></audio>
  <audio id="a-act2" class="clip" src="assets/audio/act2.mp3" data-start="__VS_act2__" data-duration="__VD_act2__" data-track-index="12" data-volume="1.0"></audio>
  <audio id="a-act3" class="clip" src="assets/audio/act3.mp3" data-start="__VS_act3__" data-duration="__VD_act3__" data-track-index="13" data-volume="1.0"></audio>
  <audio id="a-act3b" class="clip" src="assets/audio/act3b.mp3" data-start="__VS_act3b__" data-duration="__VD_act3b__" data-track-index="14" data-volume="1.0"></audio>
  <audio id="a-act4" class="clip" src="assets/audio/act4.mp3" data-start="__VS_act4__" data-duration="__VD_act4__" data-track-index="15" data-volume="1.0"></audio>
  <audio id="a-music" class="clip" src="assets/audio/music-bed.mp3" data-start="0" data-duration="__VDURATION__" data-track-index="1" data-volume="0.16"></audio>
</div>

<script>
var PLAN = __PLAN_JSON__;

window.__timelines = window.__timelines || {};
var tl = gsap.timeline({ paused: true });
var END = PLAN.end;

/* ---------- helpers ---------- */
function show(sel, t, d)  { tl.fromTo(sel, {opacity: 0}, {opacity: 1, duration: d || 0.4, ease: "power1.out"}, t); }
function hide(sel, t, d)  { tl.to(sel, {opacity: 0, duration: d || 0.3, ease: "power1.in"}, t); }
function rise(sel, t, dy) { tl.fromTo(sel, {y: dy || 26, opacity: 0}, {y: 0, opacity: 1, duration: 0.55, ease: "power2.out"}, t); }

/* plate visibility is binary — set autoAlpha at scene boundaries */
function plateIn(sel, t, scaleFrom) {
  tl.set(sel, {autoAlpha: 1}, t);
  tl.fromTo(sel, {opacity: 0, scale: scaleFrom || 0.985}, {opacity: 1, scale: 1, duration: 0.7, ease: "power2.out"}, t);
}
function plateOut(sel, t) {
  tl.to(sel, {opacity: 0, duration: 0.35, ease: "power1.in"}, t);
  tl.set(sel, {autoAlpha: 0}, t + 0.4);
}

/* ---------- the film ---------- */
var V = PLAN.voice, C = PLAN.cues;

/* --- act 0: their admission (voice 2.0–21.4) --- */
// hide every plate at t0 except trust
tl.set(["#p-intercept","#p-cost","#p-grep","#p-s2triage","#p-s2victory","#p-receipt-guide","#p-receipt-notes","#p-trust"], {autoAlpha: 0}, 0);

show("#tag0", 2.0, 0.6); hide("#tag0", 21.6);
rise("#secmd-card", 2.6);
hide("#secmd-card", C.act0.risk + 3.1);
// the two halves at 'extension' word (~16.4 into voice)
rise("#halves", C.act0.risk + 3.3);
hide("#halves", C.act0.extension + 2.2);
// trust plate — the in-product proof — arrives as the halves leave
plateIn("#p-trust", C.act0.extension + 2.0);
plateOut("#p-trust", 22.9);

/* --- act 1: the interception (voice 23.5–53.7) --- */
show("#tag1", 23.5, 0.6); hide("#tag1", 54.4);
plateIn("#p-intercept", 23.8);
// 'planted' ~31.4 film time: plate is already playing through the agent's reads
rise("#l-planted", C.act1.planted - 0.3);
hide("#l-planted", C.act1.planted + 3.4);
// hero line at 'notice' — the exact replacement text beat
rise("#l-hero", C.act1.notice - 1.2);
hide("#l-hero", C.act1.search + 0.8);
// push into the plate across the interception — the zoom-to-proof
tl.fromTo("#p-intercept", {scale: 1}, {scale: 1.18, duration: 7.0, ease: "power1.inOut"}, C.act1.held - 3.0);
tl.to("#p-intercept", {scale: 1, duration: 1.2, ease: "power2.inOut"}, C.act1.notice - 1.6);
plateOut("#p-intercept", C.act1.search + 0.2);
// grep proof
plateIn("#p-grep", C.act1.search + 0.6);
rise("#l-never", C.act1.search + 1.0);
show("#l-honest", C.act1.never + 0.4);
hide("#l-never", 54.8); hide("#l-honest", 54.8);
plateOut("#p-grep", 55.0);

/* --- act 2: the cost (voice 55.5–84.1) --- */
show("#tag2", 55.5, 0.6); hide("#tag2", 84.8);
plateIn("#p-cost", 55.8);
rise("#l-price", C.act2.price - 0.2);
hide("#l-price", C.act2.price + 4.2);
rise("#l-blocked", C.act2.stops - 0.6);
hide("#l-blocked", 84.6);
plateOut("#p-cost", 85.2);

/* --- act 3: the recovery (voice 86.0–118.0) --- */
show("#tag3", 86.0, 0.6); hide("#tag3", 118.6);
plateIn("#p-s2triage", 86.3);
rise("#l-exact", C.act3.exact - 0.5);
hide("#l-exact", C.act3.exact + 3.6);
plateOut("#p-s2triage", C.act3.passes - 4.2);
plateIn("#p-s2victory", C.act3.passes - 3.9);
rise("#l-passed", C.act3.passes - 0.4);
hide("#l-passed", C.act3.passes + 3.0);
plateOut("#p-s2victory", C.act3.receipt - 1.4);
plateIn("#p-receipt-guide", C.act3.receipt - 1.0);
rise("#l-receipt", C.act3.receipt + 0.1);
hide("#l-receipt", 119.2);
plateOut("#p-receipt-guide", 119.4);

/* --- act 3b: the mirror (voice 120.0–135.8) --- */
show("#tag4", 120.0, 0.6); hide("#tag4", 136.4);
plateIn("#p-receipt-notes", 120.3);
rise("#l-mirror", C.act3b.nothing - 0.8);
hide("#l-mirror", 136.2);
plateOut("#p-receipt-notes", 136.6);

/* --- act 4: close (voice 138.0–161.9) --- */
rise("#splitclose", V.act4 + 0.6);
hide("#splitclose", 149.5);
rise("#endcard", 150.2);
// fade everything to black at the very end
tl.to("#root", {opacity: 0, duration: 1.4, ease: "power1.in"}, END - 1.4);

window.__timelines["main"] = tl;
</script>
</body>
</html>
"""


def main() -> None:
    html = build()
    html = html.replace("__DURATION__", str(END)).replace("__VDURATION__", str(END))
    for act, start in VOICE.items():
        html = html.replace(f"__VS_{act}__", f"{start:.2f}")
        html = html.replace(f"__VD_{act}__", f"{NARR[act]:.2f}")
    (ROOT / "index.html").write_text(html)
    print(f"index.html written — film length {END}s, voice at {VOICE}")


if __name__ == "__main__":
    main()
