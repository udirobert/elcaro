#!/usr/bin/env python3
"""Generate narration segments via stepaudio-3-tts. Usage: gen_tts.py <segment> [<segment>...]"""
import os, sys, json, urllib.request

SEGMENTS = {
    "coldopen": (
        "Your coding agent reads hundreds of files and web pages every session. "
        "Each one is a suggestion it might obey. OWASP ranks prompt injection "
        "the number one LLM risk. In 2025, a single email pulled private data "
        "out of Microsoft 365 Copilot. Zero clicks. Production software."
    ),
    "act2": (
        "But rules have a price. The genuine migration guide — nothing hostile — "
        "is held too: how-to language looks like injection to deterministic "
        "rules. Consent declined. The work stops. This is what rules-only "
        "scanning costs."
    ),
    "act4": (
        "Two outcomes, side by side: the notice, and the recovered fact. Not a "
        "sandbox — mediation, infrastructure any Step Code session can adopt. "
        "Tool text leaves the machine; self-hosting is one variable. Built on "
        "Step primitives — including this narration, voiced by stepaudio. The "
        "link is in the README."
    ),
}

def gen(name, text):
    key = os.environ["STEPFUN_API_KEY"]
    payload = {"model": "stepaudio-3-tts", "voice": "soft-spoken-gentleman", "input": text}
    req = urllib.request.Request(
        "https://api.stepfun.ai/v1/audio/speech",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    data = urllib.request.urlopen(req, timeout=120).read()
    out = f"demo/video/assets/narration/{name}.mp3"
    with open(out, "wb") as f:
        f.write(data)
    print(f"{name}: {len(data)} bytes -> {out}")

if __name__ == "__main__":
    names = sys.argv[1:] or list(SEGMENTS)
    for n in names:
        gen(n, SEGMENTS[n])
