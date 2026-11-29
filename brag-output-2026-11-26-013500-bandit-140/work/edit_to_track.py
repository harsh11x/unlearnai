#!/usr/bin/env python3
"""Retime the light cut to a supplied track.

    python3 edit_to_track.py ~/Downloads/bandit.m4a
    python3 edit_to_track.py track.wav --target 30 --shot-beats 8

Detects tempo and beat phase, scores the eight beat slots of a shot cycle by
onset strength, and starts the film on the slot whose cuts land on transients.
Then picks the loudest section of the requested length and writes
work/timeline.json, which render.py picks up automatically: the picture cuts on
those bars and the film is muxed with the supplied master.

    python3 make_audio.py && python3 render.py     # then, with a track:
    python3 edit_to_track.py track.m4a && python3 render.py
"""
import argparse
import json
import os
import subprocess

import numpy as np

SR = 22050
NFFT = 1024
HOP = 256
FR = SR / HOP

HERE = os.path.dirname(os.path.abspath(__file__))


def decode(path):
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR),
           "-f", "f32le", "-"]
    raw = subprocess.run(cmd, check=True, stdout=subprocess.PIPE).stdout
    x = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    if x.size < SR:
        raise SystemExit("track too short after decode: %s" % path)
    return x


def stft_mag(x):
    win = np.hanning(NFFT)
    n = 1 + (len(x) - NFFT) // HOP
    idx = np.arange(NFFT)[None, :] + HOP * np.arange(n)[:, None]
    return np.abs(np.fft.rfft(x[idx] * win, axis=1)).T.astype(np.float64)


def flux(S):
    L = np.log1p(12.0 * S)
    return np.concatenate([[0.0], np.maximum(0.0, np.diff(L, axis=1)).sum(0)])


def detrend(o, seconds=1.2):
    w = max(3, int(round(FR * seconds)) | 1)
    trend = np.convolve(o, np.ones(w) / w, mode="same")
    o = np.maximum(0.0, o - trend)
    return o / (o.max() + 1e-12)


def tempo(o):
    y = o - o.mean()
    ac = np.correlate(y, y, "full")[len(y) - 1:]
    ac = ac / (ac[0] + 1e-12)
    lags = np.arange(len(ac))

    def at(la):
        return float(np.interp(la, lags, ac))

    best = (-1e9, 120.0)
    # The tactus an edit cuts on, not the half-time pulse a trap snare implies.
    for bpm in np.arange(88.0, 181.0, 0.25):
        lag = 60.0 * FR / bpm
        s = at(lag) + 0.5 * at(2 * lag) + 0.25 * at(4 * lag)
        if s > best[0]:
            best = (s, bpm)
    return best[1]


def refine(o, bpm):
    """Beat comb: the tempo and phase that actually line up with transients."""
    best = (-1e9, bpm, 0.0)
    for cand in np.arange(bpm - 2.0, bpm + 2.01, 0.05):
        p = 60.0 * FR / cand
        if p * 4 >= len(o):
            continue
        for ph in np.arange(0.0, p, 0.5):
            pos = np.arange(ph, len(o) - 1, p)
            s = np.interp(pos, np.arange(len(o)), o).mean()
            if s > best[0]:
                best = (s, cand, ph)
    return best[1], best[2]


def peaks(env, q, back=1, fwd=5):
    """Local max around each beat, so a 1-2 frame transient offset doesn't matter."""
    out = np.zeros(len(q))
    for i, v in enumerate(q):
        a = max(0, int(round(v)) - back)
        b = min(len(env), int(round(v)) + fwd)
        if b > a:
            out[i] = env[a:b].max()
    return out


def seg_db(x, t0, t1):
    a = int(max(0.0, t0) * SR)
    b = int(min(len(x) / SR, t1) * SR)
    if b <= a:
        return -60.0
    seg = x[a:b]
    return float(20 * np.log10(np.sqrt((seg ** 2).mean()) + 1e-9))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("track")
    ap.add_argument("--target", type=float, default=30.0)
    ap.add_argument("--shot-beats", type=int, default=8,
                    help="beats per shot; 8 = two 4/4 bars")
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--out", default=os.path.join(HERE, "timeline.json"))
    args = ap.parse_args()

    track = os.path.abspath(os.path.expanduser(args.track))
    x = decode(track)
    song_len = len(x) / SR
    S = stft_mag(x)
    o = detrend(flux(S))
    low = detrend(flux(S[1:8]))

    bpm = tempo(o)
    bpm, _ = refine(o, bpm)
    beat_s = 60.0 / bpm
    p = 60.0 * FR / bpm
    ph = 0.0
    best = -1e9
    for cand in np.arange(0.0, p, 0.25):
        pos = np.arange(cand, len(o) - 1, p)
        s = np.interp(pos, np.arange(len(o)), o).mean()
        if s > best:
            best, ph = s, cand

    # extend the grid backwards so a cut can land on the very first beat
    back = int(np.ceil(ph / p)) if ph > 1e-9 else 0
    pos = np.arange(ph - back * p, len(o) - 1, p)
    beat_times = (pos * HOP + NFFT / 2) / SR
    valid = np.nonzero(beat_times >= -0.001)[0]

    # accent per slot of the shot cycle; the low end marks the bar, hats don't
    slot_full = np.zeros(args.shot_beats)
    slot_low = np.zeros(args.shot_beats)
    for j in range(args.shot_beats):
        idx = valid[valid % args.shot_beats == j]
        if len(idx):
            slot_full[j] = peaks(o, pos[idx]).mean()
            slot_low[j] = peaks(low, pos[idx]).mean()

    # 4/4: a cut belongs on beat 1 or beat 3 of the window, never on the offs
    if args.shot_beats % 4 == 0:
        cands = [0, 4 % args.shot_beats]
    else:
        cands = list(range(args.shot_beats))

    shot_s = args.shot_beats * beat_s
    nshots = max(4, int(round(args.target / shot_s)))
    window = nshots * shot_s

    top = None
    for slot in cands:
        idx = valid[valid % args.shot_beats == slot]
        if len(idx) < 3:
            continue
        ctimes = beat_times[idx]
        perf = np.array([seg_db(x, t, t + shot_s) for t in ctimes])
        for i, t0 in enumerate(ctimes):
            if t0 < -0.06:      # a beat within a frame of zero is the top
                continue
            t0 = max(0.0, float(t0))
            avail = song_len - t0
            play = min(args.target, window, avail)
            if play < 0.5 * args.target:
                continue
            win = perf[i:i + nshots]
            rise = max(0.0, perf[i] - (perf[i - 1] if i > 0 else perf.min()))
            lift = float(np.mean(win[2:4]) - np.mean(win[0:2])) if len(win) >= 4 else 0.0
            sc = (float(np.mean(win)) + 0.55 * min(rise, 12.0)
                  + 0.3 * max(0.0, min(lift, 8.0))
                  - 1.5 * max(0.0, args.target - play))
            if top is None or sc > top[0]:
                top = (sc, slot, float(t0))
    if top is None:
        raise SystemExit("could not find a %.1f s section to cut" % args.target)
    _, j0, t0 = top

    idx = valid[valid % args.shot_beats == j0]
    ctimes = beat_times[idx]
    ctimes = ctimes[ctimes >= t0 - 1e-6]
    N = int(round(min(args.target, nshots * shot_s, song_len - t0) * args.fps))
    frames = [int(round((float(t) - t0) * args.fps)) for t in ctimes]
    frames = sorted({max(0, f) for f in frames if -2 <= f < N})
    if not frames or frames[0] != 0:
        frames = [0] + frames
    if len(frames) < 2:
        raise SystemExit("could not build a cut grid (found %d cuts)" % len(frames))

    shots = []
    for i, f0 in enumerate(frames):
        f1 = frames[i + 1] if i + 1 < len(frames) else N
        shots.append({"start": f0, "end": f1})

    tl = {
        "track": track,
        "audio_path": track,
        "audio_start": round(t0, 4),
        "bpm": round(float(bpm), 3),
        "beat_s": round(beat_s, 5),
        "shot_beats": args.shot_beats,
        "fps": args.fps,
        "frame_count": N,
        "shots": shots,
    }
    with open(args.out, "w") as fh:
        json.dump(tl, fh, indent=2)

    print("track    %s  (%.2f s)" % (track, song_len))
    print("tempo    %.2f BPM   beat %.4f s   shot %d beats = %.4f s"
          % (bpm, beat_s, args.shot_beats, shot_s))
    print("bars     " + "  ".join("%d(%.2f/%.2f)" % (j, slot_low[j], slot_full[j])
                                 for j in range(args.shot_beats)))
    print("cut slot %d   start %.3f s   shots %d" % (j0, t0, len(shots)))
    print("length   %.3f s  (%d frames at %d fps)" % (N / args.fps, N, args.fps))
    for i, s in enumerate(shots):
        print("  shot %d  %6.3f -> %6.3f s" % (i + 1, s["start"] / args.fps,
                                               s["end"] / args.fps))
    print("wrote    %s" % args.out)


if __name__ == "__main__":
    main()
