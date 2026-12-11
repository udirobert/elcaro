#!/usr/bin/env python3
"""Synthesize the sound bed for the Elcaro x OpenServ clip.

Pure stdlib, no samples, no licensing questions. Cue sheet is tied to the
picture timeline in clip.html (25 s @ 24 fps).
"""

import math
import random
import struct
import sys
import wave

SR = 48000
DUR = 25.0
N = int(SR * DUR)
TAU = math.tau

random.seed(7)

L = [0.0] * N
R = [0.0] * N


def add(i, v, pan=0.0):
    if 0 <= i < N:
        gl = math.sqrt(0.5 * (1.0 - pan))
        gr = math.sqrt(0.5 * (1.0 + pan))
        L[i] += v * gl
        R[i] += v * gr


def env_exp(t, decay):
    return math.exp(-t / decay)


def sine_burst(start, freq, dur, amp, decay, pan=0.0, detune=0.0):
    n0 = int(start * SR)
    n1 = min(N, int((start + dur) * SR))
    for i in range(n0, n1):
        t = (i - n0) / SR
        w = TAU * (freq + detune) * t
        add(i, amp * math.sin(w) * env_exp(t, decay), pan)


def noise_burst(start, dur, amp, decay, cut=1200.0, mode="low", pan=0.0):
    n0 = int(start * SR)
    n1 = min(N, int((start + dur) * SR))
    a = 1.0 - math.exp(-TAU * cut / SR)
    y = 0.0
    for i in range(n0, n1):
        t = (i - n0) / SR
        x = random.uniform(-1.0, 1.0)  # noqa: S311 — noise generator, not crypto
        y = y + a * (x - y)
        v = y if mode == "low" else x - y
        att = min(1.0, t / 0.006)
        add(i, amp * v * att * env_exp(t, decay), pan)


def tick(start, amp=0.05, pan=0.0):
    noise_burst(start, 0.02, amp, 0.004, cut=3200.0, mode="low", pan=pan)
    sine_burst(start, 1900.0, 0.015, amp * 0.35, 0.003, pan=pan)


def pad_note(start, dur, freq, amp, attack=0.8, release=1.2, pan=0.0, vib=0.0):
    n0 = int(start * SR)
    n1 = min(N, int((start + dur) * SR))
    for i in range(n0, n1):
        t = (i - n0) / SR
        a = min(1.0, t / attack) * min(1.0, (dur - t) / release)
        v = math.sin(TAU * freq * t)
        if vib:
            v += 0.35 * math.sin(TAU * freq * 2 * t + 0.7 * math.sin(TAU * 0.9 * t))
        add(i, amp * v * a, pan)


# ---- drone bed -------------------------------------------------------------
for i in range(N):
    t = i / SR
    fade = min(1.0, t / 1.6) * min(1.0, max(0.0, (DUR - t) / 1.4))
    lfo = 0.85 + 0.15 * math.sin(TAU * 0.08 * t)
    add(i, 0.045 * math.sin(TAU * 55.0 * t) * fade * lfo)
    add(i, 0.016 * math.sin(TAU * 110.0 * t + 0.4) * fade * lfo)

# ---- clock ticks -----------------------------------------------------------
for k in range(0, 25, 1):
    start = 0.25 + k * 0.625
    if 0.25 <= start < 5.5 or 14.5 <= start < 19.4:
        tick(start, amp=0.030, pan=(-0.12 if k % 2 else 0.12))

# ---- sub pulse under the scan and graph beats -------------------------------
for k in range(0, 9):
    start = 5.625 + k * 0.625
    accent = 0.16 if k % 4 == 0 else 0.10
    sine_burst(start, 48.0, 0.35, accent, 0.10)
for k in range(0, 8):
    start = 14.5 + k * 0.5
    accent = 0.13 if k % 4 == 0 else 0.08
    sine_burst(start, 44.0, 0.35, accent, 0.09)

# ---- scene-transition whooshes ---------------------------------------------
for start, amp in [(5.42, 0.050), (10.5, 0.045), (14.38, 0.050), (19.42, 0.055)]:
    noise_burst(start, 0.55, amp, 0.30, cut=900.0, mode="low", pan=-0.15)
    noise_burst(start + 0.05, 0.5, amp * 0.6, 0.30, cut=2400.0, mode="high", pan=0.15)

# ---- riser into the stamp ----------------------------------------------------
n0 = int(7.4 * SR)
n1 = int(8.85 * SR)
a = 0.0
for i in range(n0, n1):
    p = (i - n0) / (n1 - n0)
    t = (i - n0) / SR
    freq = 240.0 + 900.0 * p * p
    add(i, 0.028 * (p**2) * math.sin(TAU * freq * t))
    x = random.uniform(-1.0, 1.0)  # noqa: S311 — noise generator, not crypto
    a = a + 0.05 * (x - a)
    add(i, 0.05 * (p**2.2) * a)

# ---- the stamp ---------------------------------------------------------------
sine_burst(8.85, 42.0, 1.4, 0.52, 0.22)
sine_burst(8.85, 84.0, 0.5, 0.10, 0.08)
noise_burst(8.85, 0.45, 0.20, 0.10, cut=700.0, mode="low")

# ---- notice reveal chime -----------------------------------------------------
pad_note(11.02, 1.9, 880.0, 0.016, attack=0.02, release=1.5, pan=-0.08)
pad_note(11.02, 1.9, 1318.5, 0.010, attack=0.02, release=1.5, pan=0.08)

# ---- graph entry swell --------------------------------------------------------
pad_note(15.1, 4.2, 220.0, 0.020, attack=1.2, release=1.8, vib=1)

# ---- CTA blip -----------------------------------------------------------------
pad_note(21.02, 0.6, 440.0, 0.045, attack=0.006, release=0.45)
pad_note(21.16, 0.7, 659.25, 0.038, attack=0.006, release=0.5)

# ---- closing pad -----------------------------------------------------------------
pad_note(19.6, 5.4, 110.0, 0.035, attack=1.6, release=1.6, vib=1)
pad_note(19.7, 5.2, 130.81, 0.026, attack=1.8, release=1.6)
pad_note(19.8, 5.1, 164.81, 0.022, attack=2.0, release=1.6)
pad_note(21.6, 3.3, 329.63, 0.012, attack=1.4, release=1.4, pan=0.1)

# ---- normalise + soft clip ---------------------------------------------------------
peak = max(max(abs(v) for v in L), max(abs(v) for v in R))
gain = 0.86 / peak if peak > 0 else 1.0

out = wave.open(sys.argv[1] if len(sys.argv) > 1 else "build/audio.wav", "wb")
out.setnchannels(2)
out.setsampwidth(2)
out.setframerate(SR)
frames = bytearray()
for i in range(N):
    lv = math.tanh(L[i] * gain)
    rv = math.tanh(R[i] * gain)
    frames += struct.pack("<hh", int(lv * 32767), int(rv * 32767))
out.writeframes(bytes(frames))
out.close()
print(f"wrote {N} frames, peak gain {gain:.3f}")
