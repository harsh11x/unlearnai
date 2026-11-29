#!/usr/bin/env python3
"""Original dark-trap score for the 30s light cut. 144 BPM, D minor, 18 bars.

Same energy lane as modern UK trap: half-time snare, gliding 808s, eerie bell
motif, distorted synth stabs. No sampled material.
"""
import wave

import numpy as np

SR = 44100
DUR = 30.0
N = int(SR * DUR)
BPM = 144.0
S = 60.0 / BPM
BAR = 4 * S
SECT = 2 * BAR
NSECT = 9

rng = np.random.default_rng(77)

pad_bus = np.zeros(N)
sub_bus = np.zeros(N)
drum_bus = np.zeros(N)
fx_bus = np.zeros(N)
bell_bus = np.zeros(N)

t_all = np.arange(N) / SR
kick_times = []

NAMES = {"C": -9, "C#": -8, "Db": -8, "D": -7, "D#": -6, "Eb": -6, "E": -5,
         "F": -4, "F#": -3, "Gb": -3, "G": -2, "G#": -1, "Ab": -1, "A": 0,
         "A#": 1, "Bb": 1, "B": 2}


def note(name):
    pitch, octv = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((NAMES[pitch] + (octv - 4) * 12) / 12.0)


def lp(sig, cutoff, taps=127):
    n = np.arange(taps) - (taps - 1) / 2.0
    h = np.sinc(2.0 * cutoff / SR * n) * np.hanning(taps)
    h /= h.sum()
    return np.convolve(sig, h, mode="same")


def hp(sig, cutoff, taps=127):
    return sig - lp(sig, cutoff, taps)


def fade_env(n, attack, release):
    a = min(n, max(1, int(attack * SR)))
    r = min(n, max(1, int(release * SR)))
    env = np.ones(n)
    env[:a] = np.linspace(0, 1, a) ** 0.6
    env[n - r:] = np.linspace(1, 0, r) ** 1.4
    return env


def add(bus, at, sig, gain=1.0):
    i0 = int(at * SR)
    if i0 >= N or i0 < 0:
        return
    n = min(len(sig), N - i0)
    if n <= 0:
        return
    bus[i0:i0 + n] += gain * sig[:n]


# ------------------------------------------------------------------- drums

def kick(at, amp=0.42):
    n = int(0.42 * SR)
    lt = np.arange(n) / SR
    f = 44 + 130 * np.exp(-lt * 30)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-lt * 6.5)
    click = hp(rng.normal(0, 1, n), 2200) * np.exp(-lt * 210) * 0.35
    add(drum_bus, at, body + click, amp)
    kick_times.append(at)


def snare(at, amp=0.20, tight=False):
    n = int((0.16 if tight else 0.30) * SR)
    lt = np.arange(n) / SR
    noise = hp(rng.normal(0, 1, n), 900) * np.exp(-lt * (34 if tight else 15))
    tone = np.sin(2 * np.pi * 186 * lt) * np.exp(-lt * 26)
    add(drum_bus, at, noise * 0.9 + tone * 0.55, amp)


def hat(at, amp=0.045, open_=False):
    n = int((0.20 if open_ else 0.045) * SR)
    lt = np.arange(n) / SR
    sig = hp(rng.normal(0, 1, n), 7000) * np.exp(-lt * (16 if open_ else 150))
    add(drum_bus, at, sig, amp)


def crash(at, amp=0.14):
    n = int(2.0 * SR)
    lt = np.arange(n) / SR
    sig = hp(rng.normal(0, 1, n), 2600) * np.exp(-lt * 2.4)
    sig *= fade_env(n, 0.004, 1.2)
    add(fx_bus, at, sig, amp)


# ---------------------------------------------------------------- tonal

def sub808(at, dur, f0, f1=None, amp=0.34, glide=0.10):
    n = int(min(dur, 4.0) * SR)
    lt = np.arange(n) / SR
    if f1 is None:
        f1 = f0
    g = np.clip(lt / glide, 0, 1)
    f = f0 * (1 - g) + f1 * g
    if f1 != f0:
        f = f1 + (f0 - f1) * np.exp(-lt / max(0.03, glide))
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = np.exp(-lt * 1.9) * np.minimum(1.0, lt / 0.008)
    sig = np.tanh(1.9 * np.sin(ph)) * env
    add(sub_bus, at, sig, amp)


def pad_chord(t0, t1, names, amp=0.062):
    i0, i1 = int(t0 * SR), min(N, int(t1 * SR))
    n = i1 - i0
    if n <= 0:
        return
    lt = np.arange(n) / SR
    env = fade_env(n, 0.35, 0.6) ** 1.3
    acc = np.zeros(n)
    for nm in names:
        f = note(nm)
        for det in (-0.006, -0.002, 0.0, 0.003, 0.007):
            ph = (f * (1 + det) * lt) % 1.0
            acc += (2 * ph - 1) * 0.2
    acc = lp(acc, 2100)
    pad_bus[i0:i1] += amp * acc * env


def bell(at, f, amp=0.075, dur=2.8):
    n = int(dur * SR)
    lt = np.arange(n) / SR
    env = np.exp(-lt * 1.5) * np.minimum(1.0, lt / 0.004)
    sig = (np.sin(2 * np.pi * f * lt) * 1.0
           + np.sin(2 * np.pi * f * 2.01 * lt) * 0.30
           + np.sin(2 * np.pi * f * 3.02 * lt) * 0.12
           + np.sin(2 * np.pi * f * 4.98 * lt) * 0.05)
    add(bell_bus, at, sig * env, amp)


def stab(at, names, amp=0.16, dur=0.5):
    n = int(dur * SR)
    lt = np.arange(n) / SR
    env = np.exp(-lt * 9) * np.minimum(1.0, lt / 0.004)
    acc = np.zeros(n)
    for nm in names:
        f = note(nm)
        for det in (-0.01, 0.0, 0.011):
            acc += (2 * ((f * (1 + det) * lt) % 1.0) - 1) / 3.0
    acc = lp(acc, 1700)
    add(fx_bus, at, np.tanh(acc * 2.2) * env, amp)


def impact(at, amp=0.55, big=False):
    n = int((2.2 if big else 1.3) * SR)
    lt = np.arange(n) / SR
    f = 92 * np.exp(-lt * 1.2) + 34
    ph = 2 * np.pi * np.cumsum(f) / SR
    sub = np.sin(ph) * np.exp(-lt * (1.7 if big else 2.4))
    noise = lp(rng.normal(0, 1, n), 900) * np.exp(-lt * 11)
    add(drum_bus, at, sub + noise * 0.7, amp)
    add(fx_bus, at, hp(rng.normal(0, 1, n), 1800) * np.exp(-lt * 5.5), amp * 0.24)


def riser(at, dur=0.95, amp=0.15):
    n = int(dur * SR)
    lt = np.arange(n) / SR
    env = (lt / dur) ** 2.6
    noise = hp(lp(rng.normal(0, 1, n), 5200), 700)
    sweep = np.sin(2 * np.pi * np.cumsum(180 * (1 + 9 * (lt / dur) ** 2)) / SR)
    add(fx_bus, at, noise * 0.9 + sweep * 0.35, amp * env)


# --------------------------------------------------------------- harmony

ROOTS = ["D2", "Bb1", "F2", "C2", "D2", "Bb1", "G1", "A1", "D2"]
CHORDS = [["D3", "F3", "A3", "E4"],
          ["Bb2", "D3", "F3", "A3"],
          ["F2", "A2", "C3", "E3"],
          ["C3", "E3", "G3", "Bb3"],
          ["D3", "F3", "A3", "E4"],
          ["Bb2", "D3", "F3", "A3"],
          ["G2", "Bb2", "D3", "F3"],
          ["A2", "C#3", "E3", "G3"],
          ["D3", "F3", "A3", "D4"]]

for s in range(NSECT):
    pad_chord(s * SECT, (s + 1) * SECT, CHORDS[s], amp=0.070 if s else 0.055)

BELL_SEQ = ["D5", "F5", "A5", "C6", "E5", "F5", "D5", "A4", "D5"]
for s in range(NSECT):
    bell(s * SECT, note(BELL_SEQ[s]), 0.070, 3.0)
    bell(s * SECT + 1.5 * S, note(BELL_SEQ[s]) * 1.5, 0.030, 2.2)

for s in range(2, NSECT):
    stab(s * SECT, [CHORDS[s][0], CHORDS[s][2]], 0.10, 0.6)

# ------------------------------------------------------------------- beat

FULL = {1, 2, 3, 4, 6, 7, 8}       # sections with the full drum pattern
BREAK = {5}                        # detach section: 808 + snare only

for b in range(18):
    t0 = b * BAR
    s = b // 2
    root = note(ROOTS[s])
    fifth = root * 1.4983
    octv = root * 2.0

    # 808 line: root, drop to the fifth, back, then octave
    sub808(t0, 1.35, root, amp=0.36)
    sub808(t0 + 6 * S / 4, 0.55, root * 1.06, fifth, amp=0.26, glide=0.08)
    sub808(t0 + 10 * S / 4, 0.50, fifth, root, amp=0.24, glide=0.09)
    sub808(t0 + 12 * S / 4, 0.60, root, octv, amp=0.22, glide=0.06)

    if s in FULL:
        for k in (0, 6, 8, 11):
            kick(t0 + k * S / 4, 0.44 if k == 0 else 0.34)
        if b % 2 == 1:
            kick(t0 + 14 * S / 4, 0.28)
        snare(t0 + 8 * S / 4, 0.22)
        snare(t0 + 15 * S / 4, 0.075, tight=True)
        for h in range(16):
            acc = 0.062 if h % 4 == 0 else (0.040 if h % 2 == 0 else 0.030)
            hat(t0 + h * S / 4, acc)
        hat(t0 + 14 * S / 4, 0.055, open_=True)
        # 32nd roll into the next bar
        if b % 2 == 1:
            for j in range(3):
                snare(t0 + (15 + j * 0.33) * S / 4, 0.070, tight=True)
    elif s in BREAK:
        kick(t0, 0.40)
        kick(t0 + 10 * S / 4, 0.30)
        snare(t0 + 8 * S / 4, 0.24)
        for h in range(0, 16, 2):
            hat(t0 + h * S / 4, 0.034)
    else:  # intro: filtered pulse only
        kick(t0, 0.30)
        kick(t0 + 8 * S / 4, 0.20)
        for h in range(0, 16, 4):
            hat(t0 + h * S / 4, 0.028)

CUTS = [s * SECT for s in range(NSECT)]
for i, c in enumerate(CUTS):
    if 0 < c < DUR - 0.2:
        impact(c, 0.60 if c in (10.0, 26.6667) else 0.42, big=(c in (10.0, 26.6667)))
        crash(c, 0.13 if c in (10.0, 26.6667) else 0.07)
        riser(c - 0.95, 0.95, 0.16 if c in (10.0, 26.6667) else 0.11)

impact(0.0, 0.30)
crash(0.0, 0.06)
riser(DUR - 1.1, 1.05, 0.06)

# ---------------------------------------------------------------- mixing

duck = np.ones(N)
for kt in kick_times:
    i0 = int(kt * SR)
    n = min(int(0.30 * SR), N - i0)
    if n <= 0:
        continue
    env = 1.0 - 0.72 * np.exp(-np.arange(n) / SR * 17)
    duck[i0:i0 + n] = np.minimum(duck[i0:i0 + n], env)

pad = lp(pad_bus, 1900) * duck
sub = lp(sub_bus, 220)

ir_n = int(2.0 * SR)
ir = rng.normal(0, 1, ir_n) * np.exp(-np.arange(ir_n) / SR * 2.6)
ir = lp(ir, 3200)
ir /= np.max(np.abs(ir)) * 5.5
ir2 = rng.normal(0, 1, ir_n) * np.exp(-np.arange(ir_n) / SR * 2.2)
ir2 = lp(ir2, 2600)
ir2 /= np.max(np.abs(ir2)) * 5.0


def conv(sig, kernel=ir):
    n = len(sig) + ir_n - 1
    nfft = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(sig, nfft) * np.fft.rfft(kernel, nfft), nfft)[:len(sig)]


wetL = conv(bell_bus) * 0.50 + conv(fx_bus) * 0.16 + conv(pad) * 0.20
wetR = conv(bell_bus, ir2) * 0.56 + conv(fx_bus, ir2) * 0.18 + conv(pad, ir2) * 0.22
airL = rng.normal(0, 1, N) * 0.0016
airR = rng.normal(0, 1, N) * 0.0016

haas = np.roll(bell_bus, int(0.011 * SR)) * 0.22

L = pad * 0.95 + sub + drum_bus * 0.94 + bell_bus + fx_bus + wetL + airL
R = pad * 0.95 + sub + drum_bus * 0.90 + bell_bus * 0.88 + fx_bus + wetR + haas + airR
L += 0.05 * lp(np.roll(bell_bus, 260), 3000)
R += 0.05 * lp(np.roll(bell_bus, -300), 3000)

fade = np.minimum(1.0, t_all / 0.06) * np.minimum(1.0, np.maximum(0.0, (DUR - t_all) / 1.1))
L *= fade
R *= fade

peak = max(np.max(np.abs(L)), np.max(np.abs(R)))
g = 0.95 / peak
L = np.tanh(L * g * 1.55)
R = np.tanh(R * g * 1.55)
norm = 0.90 / max(np.max(np.abs(L)), np.max(np.abs(R)))
L *= norm
R *= norm

stereo = np.stack([L, R], axis=1)
pcm = (np.clip(stereo, -1, 1) * 32767).astype("<i2")
with wave.open("music.wav", "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("music.wav", len(pcm) / SR, "s")
