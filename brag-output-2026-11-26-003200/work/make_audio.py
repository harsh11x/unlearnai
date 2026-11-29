#!/usr/bin/env python3
"""Cinematic score: 30.0s, 120 BPM, D minor. Cuts at 5/10/15/20/25."""
import numpy as np
import wave

SR = 44100
DUR = 30.0
N = int(SR * DUR)
BEAT = 0.5
rng = np.random.default_rng(31)

t = np.arange(N) / SR
pad_bus = np.zeros(N)
drum_bus = np.zeros(N)
fx_bus = np.zeros(N)


def note(name):
    names = {"C": -9, "C#": -8, "Db": -8, "D": -7, "D#": -6, "Eb": -6, "E": -5,
             "F": -4, "F#": -3, "Gb": -3, "G": -2, "G#": -1, "Ab": -1, "A": 0,
             "A#": 1, "Bb": 1, "B": 2}
    pitch, octv = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((names[pitch] + (octv - 4) * 12) / 12.0)


def lowpass(sig, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR)
    out = np.empty_like(sig)
    y = 0.0
    for i in range(len(sig)):
        y = (1 - a) * sig[i] + a * y
        out[i] = y
    return out


def seg(start, end, notes, amp=0.10, attack=0.9, release=1.0):
    i0, i1 = int(start * SR), min(N, int(end * SR))
    n = i1 - i0
    if n <= 0:
        return
    lt = np.arange(n) / SR
    env = np.minimum(1.0, lt / attack) * np.minimum(1.0, np.maximum(0.0, (end - start - lt) / release))
    env = env ** 1.6
    for nm in notes:
        f = note(nm)
        for det, w in ((1.0, 1.0), (1.0025, 0.55), (0.9975, 0.5), (2.0, 0.09)):
            pad_bus[i0:i1] += amp * w * np.sin(2 * np.pi * f * det * lt + rng.uniform(0, 6.28)) * env


CHORDS = [
    (0.0, 5.2, ["D3", "F3", "A3", "E4"]),
    (5.0, 10.2, ["Bb2", "D3", "F3", "A3"]),
    (10.0, 15.2, ["F2", "A2", "C3", "E3"]),
    (15.0, 20.2, ["G2", "Bb2", "D3", "F3"]),
    (20.0, 25.2, ["D3", "F3", "A3", "C4"]),
    (25.0, 30.0, ["D3", "F3", "A3", "E4"]),
    (27.2, 30.0, ["D3", "F3", "A3", "D4"]),
]
for s, e, ns in CHORDS:
    seg(s, e, ns, amp=0.085 if e - s > 3 else 0.07)

ROOTS = [(0.0, 5.0, "D2"), (5.0, 10.0, "Bb1"), (10.0, 15.0, "F1"),
         (15.0, 20.0, "G1"), (20.0, 25.0, "D2"), (25.0, 30.0, "D2")]
for s, e, r in ROOTS:
    f = note(r)
    k = s
    while k < e - 0.05:
        i0 = int(k * SR)
        n = min(int(0.46 * SR), N - i0)
        lt = np.arange(n) / SR
        env = np.exp(-lt * 4.2) * np.minimum(1.0, lt / 0.012)
        drum_bus[i0:i0 + n] += 0.24 * np.sin(2 * np.pi * f * lt) * env
        k += BEAT


def kick(at, amp=0.34):
    i0 = int(at * SR)
    n = min(int(0.36 * SR), N - i0)
    if n <= 0:
        return
    lt = np.arange(n) / SR
    f = 48 + 100 * np.exp(-lt * 38)
    ph = 2 * np.pi * np.cumsum(f) / SR
    drum_bus[i0:i0 + n] += amp * np.sin(ph) * np.exp(-lt * 8.0)


def hit(at, amp=0.42):
    """Trailer impact: sub drop with a short noise transient."""
    i0 = int(at * SR)
    n = min(int(1.4 * SR), N - i0)
    if n <= 0:
        return
    lt = np.arange(n) / SR
    f = 70 - 34 * np.clip(lt / 1.1, 0, 1)
    ph = 2 * np.pi * np.cumsum(f) / SR
    sub = amp * np.sin(ph) * np.exp(-lt * 2.4)
    noise = lowpass(rng.normal(0, 1, n), 700) * np.exp(-lt * 18) * amp * 0.5
    drum_bus[i0:i0 + n] += sub + noise


def hat(at, amp=0.05):
    i0 = int(at * SR)
    n = int(0.055 * SR)
    if i0 + n > N:
        return
    drum_bus[i0:i0 + n] += amp * rng.normal(0, 1, n) * np.exp(-np.arange(n) / SR * 95)


CUTS = [5.0, 10.0, 15.0, 20.0, 25.0]
for c in CUTS:
    hit(c, 0.44)
for b in np.arange(5.0, 29.5, 1.0):
    kick(b, 0.16)
for b in np.arange(10.0, 29.9, 0.25):
    hat(b, 0.030 if (round(b * 4) % 4) else 0.046)


def tick(at, amp=0.09):
    i0 = int(at * SR)
    n = int(0.09 * SR)
    if i0 + n > N:
        return
    lt = np.arange(n) / SR
    sig = np.sin(2 * np.pi * 1480 * lt) * 0.5 + rng.normal(0, 0.35, n)
    fx_bus[i0:i0 + n] += amp * sig * np.exp(-lt * 42)


for c in CUTS:
    tick(c, 0.11)


def riser(start, dur=0.9, amp=0.075):
    i0 = int(start * SR)
    n = min(int(dur * SR), N - i0)
    if n <= 0:
        return
    lt = np.arange(n) / SR
    env = (lt / dur) ** 2.4
    noise = lowpass(rng.normal(0, 1, n), 3600)
    fx_bus[i0:i0 + n] += amp * noise * env * 6.0


for c in CUTS:
    riser(c - 0.9)

# arpeggio through the middle, doubled an octave up as it intensifies
ARP = []
seq = ["D4", "F4", "A4", "E5"]
for base, octv in ((10.0, 0), (15.0, 1), (20.0, 1)):
    for i in range(10):
        ARP.append((seq[i % 4], base + i * 0.5, octv))
for nm, at, octv in ARP:
    f = note(nm) * (2 if octv else 1)
    i0 = int(at * SR)
    n = min(int(0.6 * SR), N - i0)
    lt = np.arange(n) / SR
    env = np.exp(-lt * 6.5) * np.minimum(1.0, lt / 0.006)
    s = np.sin(2 * np.pi * f * lt) + 0.3 * np.sin(4 * np.pi * f * lt)
    fx_bus[i0:i0 + n] += 0.030 * s * env

PLUCKS = [("D4", 0.0), ("A4", 2.0), ("F5", 5.0), ("A4", 10.0), ("D5", 15.0),
          ("F5", 20.0), ("A5", 25.0)]
for nm, at in PLUCKS:
    f = note(nm)
    i0 = int(at * SR)
    n = min(int(1.2 * SR), N - i0)
    lt = np.arange(n) / SR
    env = np.exp(-lt * 3.6) * np.minimum(1.0, lt / 0.008)
    s = (np.sin(2 * np.pi * f * lt) + 0.35 * np.sin(4 * np.pi * f * lt)
         + 0.12 * np.sin(6 * np.pi * f * lt))
    fx_bus[i0:i0 + n] += 0.052 * s * env

pad = lowpass(pad_bus, 1700)

ir_n = int(1.8 * SR)
ir = rng.normal(0, 1, ir_n) * np.exp(-np.arange(ir_n) / SR * 3.0)
ir = lowpass(ir, 2600)
ir /= np.max(np.abs(ir)) * 6.0


def conv(sig):
    n = len(sig) + ir_n - 1
    nfft = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(sig, nfft) * np.fft.rfft(ir, nfft), nfft)[:len(sig)]


wet = 0.55 * conv(pad) + 0.25 * conv(fx_bus)
left = pad + drum_bus * 0.95 + fx_bus + 0.20 * wet
right = pad + drum_bus * 0.95 + fx_bus + 0.24 * wet
left += 0.06 * lowpass(np.roll(pad_bus, 220), 1200)
right += 0.06 * lowpass(np.roll(pad_bus, -260), 1200)

fade = np.minimum(1.0, t / 0.3) * np.minimum(1.0, np.maximum(0.0, (DUR - t) / 1.4))
left *= fade
right *= fade

peak = max(np.max(np.abs(left)), np.max(np.abs(right)))
g = 0.89 / peak
left = np.tanh(left * g * 1.12) * 0.94
right = np.tanh(right * g * 1.12) * 0.94

stereo = np.stack([left, right], axis=1)
pcm = (np.clip(stereo, -1, 1) * 32767).astype("<i2")
with wave.open("music.wav", "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("music.wav", len(pcm) / SR, "s")
