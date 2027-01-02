#!/usr/bin/env python3
"""Extract word-level timings for all narration segments via whisper-cli."""
import json, subprocess, sys
from pathlib import Path

NARR = Path("assets/narration")
MODEL = str(Path.home() / ".cache/whisper/ggml-base.en.bin")

def extract(seg: str) -> list:
    wav = f"/tmp/narr-{seg}.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(NARR / f"{seg}.mp3"),
                    "-ac", "1", "-ar", "16000", wav], check=True)
    subprocess.run(
        ["whisper-cli", "-m", MODEL, "-f", wav, "-ojf"],
        capture_output=True, text=True, cwd="/tmp",
    )
    jpath = Path("/tmp/narr-%s.wav.json" % seg.split("/")[-1])
    if not jpath.exists():
        raise SystemExit(f"no json for {seg}")
    j = json.loads(jpath.read_text())
    # merge subword tokens into words: a new word starts at a leading space
    words = []
    for chunk in j["transcription"]:
        cur = None
        for tok in chunk.get("tokens", []):
            t = tok["text"]
            if not t.strip() or t.startswith("[_"):
                continue
            start = tok["offsets"]["from"] / 1000.0
            end = tok["offsets"]["to"] / 1000.0
            if t.startswith(" ") or cur is None:
                if cur:
                    words.append(cur)
                cur = {"w": t.strip(), "start": start, "end": end}
            else:
                cur["w"] += t
                cur["end"] = end
        if cur:
            words.append(cur)
    return words

if __name__ == "__main__":
    segs = sys.argv[1:] or ["coldopen", "act0", "act1", "act2", "act3", "act3b", "act4"]
    result = {}
    path = NARR / "word-timing.json"
    if path.exists():
        result = json.loads(path.read_text())
    for s in segs:
        words = extract(s)
        result[s] = words
        print(f"{s}: {len(words)} words, first={words[0] if words else '?'}")
    path.write_text(json.dumps(result, indent=1))
    print("word-timing.json updated")
