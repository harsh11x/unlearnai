#!/usr/bin/env python3
"""Launch score for the Remap Studios cut: 120 BPM, D minor, 22.0s."""
import numpy as np
import wave

SR = 44100
DUR = 22.0
N = int(SR * DUR)
BEAT = 0.5
rng = np.random.default_rng(23)

t = np.arange(N) / SR
pad_bus = np.zeros(N)
drum_bus = np.zeros(N)
fx_bus = np.zeros(N)


def note(name):
    names = {"C": -9, "C#": -8, "Db": -8, "D": -7, "D#": -6, "Eb": -6, "E": -5,
             "F": -4, "F#": -3, "Gb": -3, "G": -2, "G#": -1, "Ab": -1, "A": 0,
             "A#": 1, "Bb": 1, "B": 2}
    pitch, octv = name[:-1], int(name[-1])
    semis = names[pitch] + (octv - 4) * 12
    return 440.0 * 2 ** (semis / 12.0)


def lowpass(sig, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR)
    out = np.empty_like(sig)
    y = 0.0
    for i in range(len(sig)):
        y = (1 - a) * sig[i] + a * y
        out[i] = y
    return out


def seg(start, end, notes, amp=0.13, attack=0.5, release=0.6):
    i0, i1 = int(start * SR), min(N, int(end * SR))
    n = i1 - i0
    if n <= 0:
        return
    lt = np.arange(n) / SR
    env = np.minimum(1.0, lt / attack) * np.minimum(1.0, np.maximum(0.0, (end - start - lt) / release))
    env = env ** 1.5
    for nm in notes:
        f = note(nm)
        for det, w in ((1.0, 1.0), (1.0023, 0.5), (0.9977, 0.45), (2.0, 0.10)):
            pad_bus[i0:i1] += amp * w * np.sin(2 * np.pi * f * det * lt + rng.uniform(0, 6.28)) * env


CHORDS = [
    (0.0, 3.6, ["D3", "F3", "A3", "E4"]),
    (3.5, 8.6, ["Bb2", "D3", "F3", "A3"]),
    (8.5, 13.6, ["F2", "A2", "C3", "E3"]),
    (13.5, 18.6, ["G2", "Bb2", "D3", "F3"]),
    (18.5, 22.0, ["D3", "F3", "A3", "E4"]),
]
for s, e, ns in CHORDS:
    seg(s, e, ns, amp=0.085 if e - s > 2 else 0.07)

# sub bass on eighths
ROOTS = [(0.0, 3.5, "D2"), (3.5, 8.5, "Bb1"), (8.5, 13.5, "F1"),
         (13.5, 18.5, "G1"), (18.5, 22.0, "D2")]
for s, e, r in ROOTS:
    f = note(r)
    k = s
    while k < e - 0.05:
        i0 = int(k * SR)
        n = int(0.42 * SR)
        lt = np.arange(n) / SR
        env = np.exp(-lt * 5.0) * np.minimum(1.0, lt / 0.012)
        drum_bus[i0:i0 + n] += 0.22 * np.sin(2 * np.pi * f * lt) * env
        k += BEAT


def kick(at, amp=0.34):
    i0 = int(at * SR)
    n = min(int(0.34 * SR), N - i0)
    if n <= 0:
        return
    lt = np.arange(n) / SR
    f = 50 + 95 * np.exp(-lt * 40)
    ph = 2 * np.pi * np.cumsum(f) / SR
    drum_bus[i0:i0 + n] += amp * np.sin(ph) * np.exp(-lt * 8.5)


def hat(at, amp=0.045):
    i0 = int(at * SR)
    n = int(0.055 * SR)
    if i0 + n > N:
        return
    drum_bus[i0:i0 + n] += amp * rng.normal(0, 1, n) * np.exp(-np.arange(n) / SR * 95)


TICKS = [3.5, 8.5, 13.5, 18.5]
for tt in TICKS:
    kick(tt, 0.40)
for b in np.arange(3.5, 21.6, 1.0):
    kick(b, 0.20)
for b in np.arange(8.5, 21.9, 0.25):
    hat(b, 0.032 if (round(b * 4) % 4) else 0.048)


def tick(at, amp=0.10):
    i0 = int(at * SR)
    n = int(0.09 * SR)
    if i0 + n > N:
        return
    lt = np.arange(n) / SR
    env = np.exp(-lt * 40)
    sig = np.sin(2 * np.pi * 1480 * lt) * 0.5 + rng.normal(0, 0.35, n)
    fx_bus[i0:i0 + n] += amp * sig * env


for tt in TICKS:
    tick(tt, 0.12)


def riser(start, dur=0.55, amp=0.07):
    i0 = int(start * SR)
    n = min(int(dur * SR), N - i0)
    if n <= 0:
        return
    lt = np.arange(n) / SR
    env = (lt / dur) ** 2.3
    noise = lowpass(rng.normal(0, 1, n), 3200)
    fx_bus[i0:i0 + n] += amp * noise * env * 6.0


for tt in TICKS:
    riser(tt - 0.55)

# arpeggio motif from the reveal on
ARP = []
seq = ["D4", "F4", "A4", "E5"]
for base in (8.5, 13.5):
    for i in range(8):
        ARP.append((seq[i % 4], base + i * 0.5))
for nm, at in ARP:
    f = note(nm)
    i0 = int(at * SR)
    n = min(int(0.55 * SR), N - i0)
    lt = np.arange(n) / SR
    env = np.exp(-lt * 7.0) * np.minimum(1.0, lt / 0.006)
    s = np.sin(2 * np.pi * f * lt) + 0.3 * np.sin(4 * np.pi * f * lt)
    fx_bus[i0:i0 + n] += 0.038 * s * env

PLUCKS = [("D4", 0.0), ("A4", 0.5), ("F5", 3.5), ("A4", 8.5), ("D5", 13.5), ("F5", 18.5)]
for nm, at in PLUCKS:
    f = note(nm)
    i0 = int(at * SR)
    n = min(int(1.0 * SR), N - i0)
    lt = np.arange(n) / SR
    env = np.exp(-lt * 4.0) * np.minimum(1.0, lt / 0.008)
    s = (np.sin(2 * np.pi * f * lt) + 0.35 * np.sin(4 * np.pi * f * lt)
         + 0.12 * np.sin(6 * np.pi * f * lt))
    fx_bus[i0:i0 + n] += 0.05 * s * env

pad = lowpass(pad_bus, 1600)

# reverb
ir_n = int(1.6 * SR)
ir = rng.normal(0, 1, ir_n) * np.exp(-np.arange(ir_n) / SR * 3.2)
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

fade = np.minimum(1.0, t / 0.25) * np.minimum(1.0, np.maximum(0.0, (DUR - t) / 0.7))
left *= fade
right *= fade

peak = max(np.max(np.abs(left)), np.max(np.abs(right)))
g = 0.89 / peak
left = np.tanh(left * g * 1.15) * 0.92
right = np.tanh(right * g * 1.15) * 0.92

stereo = np.stack([left, right], axis=1)
pcm = (np.clip(stereo, -1, 1) * 32767).astype("<i2")
with wave.open("music.wav", "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("music.wav", len(pcm) / SR, "s")
