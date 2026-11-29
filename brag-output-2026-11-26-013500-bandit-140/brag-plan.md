# UNLEARN — 30s cut on "Bandit" (EsDeeKid)

**Spec** 1920×1080, 60 fps constant, 1800 frames, 30.000 s, H.264 CRF 17, AAC 192k stereo 48 kHz.
**Direction** warm paper light theme, ink type, lime accent, red for the negative result.
**Music** EsDeeKid — "Bandit", supplied by the client. Entry point 3.735 s, 30 s used, loudness-normalised
to −14 LUFS / −1.5 dBTP before the encode.

## Edit grid
Tempo measured from the file: **140.0 BPM**, beat 0.4286 s, so 1 shot = 8 beats = 3.4286 s.
Cuts fall on every 8th beat (a two-bar window in half-time feel), and the entry point is phase-locked to the
track's own beat grid (beats at 0.306 s + k·0.4286 s), not to t = 0.
Measured worst cut-to-beat error across the eight cuts: **7.2 ms (0.43 of a frame at 60 fps)**.

## Cut map
| # | in | shot | content |
|---|----|------|---------|
| 1 | 0.000 | hook | "Your AI model / knows too much." |
| 2 | 3.433 | delete | five capabilities struck, one per beat |
| 3 | 6.850 | instrument | 89-probe matrix, 24 categories, 5 variants, 110 tests |
| 4 | 10.283 | result | the published negative result, bars collapse to 0 |
| 5 | 13.717 | architecture | frozen base, five detachable capabilities |
| 6 | 17.150 | detach | python detaches, fidelity gate criteria |
| 7 | 20.567 | workbench | run report UI, counters, scanning line |
| 8 | 24.000 | ledger | six repo figures, moving type band |
| 9 | 27.433 | outro | REMAP STUDIOS wordmark, URL |

## Claims ledger
| on screen | source |
|---|---|
| 304M parameters, 5 steps on CPU | README / brief |
| python 50→0, javascript 50→0, typescript 100→0, c++ 75→0, general 16.7→0 | published negative result |
| 89 probes, 24 categories, 5 probe variants, 20 Python areas, 5 protected capabilities | instrument design |
| 110 torch-free tests, 291 GGUF tensors, 4 model formats | repo fixtures and runner |
| forget ≥30pp, retain loss ≤10pp, collateral ≤15pp | pass gate, shown as **implemented**, not as a result |
| base never overwritten, detachable capabilities | architecture description |
| negative result published | the failure shown in shot 4 |

## Deliberately excluded
Site marketing figures (46.1% compute, 2.0M GPU hours, 99.2% retained, 50% smaller) — nothing in the repo or
brief measures them. No retention result is claimed: the film says the gate is implemented, never that a LoRA
retrain passed it. No sentience, autonomy or cross-architecture transfer claims.

## Files
`brag.mp4` film · `brag.jpg` poster (1.9 s) · `share-copy.txt` caption · `edit-timeline.json` the cut grid
used · `work/edit_to_track.py` tempo/beat analyser · `work/render.py` frames · `work/track.mp3` the master.

Re-time to a different track: `cd work && python3 edit_to_track.py <file> && python3 render.py` (~60 s).
Stills: `python3 render.py stills 4.9 18.1`.

## Rights
Master used at the client's instruction, who states clearance with the artist has been agreed. The file is kept
in this folder only; it is not committed to the repo.
