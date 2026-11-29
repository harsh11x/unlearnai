# UNLEARN — 30 s launch cut (original beat, 144 BPM)

**Spec** 1920×1080, 60 fps constant, 1800 frames, 30.000 s, H.264 CRF 17 yuv420p,
AAC 192k stereo 48 kHz, faststart.
**Direction** warm paper light theme, ink type, lime accent, red for the negative result.
**Score** original, written for this edit. 144 BPM, D minor, 18 bars. No sampled material,
no third-party master, nothing to license.

## Why it moves this time
The first cut was nine shots of 3.43 s — picture followed the music, but the edit never
answered it. This version is built the other way round: one cut plan
(`work/cutplan.py`) holds every shot length, and the beat is generated **to that plan**,
placing a hit on the exact frame of every cut.

* 144 BPM at 60 fps gives a beat of exactly 25 frames, a bar of 100 frames, so 18 bars = 30.000 s.
* 20 shots, **19 cuts**; the longest hold is the 2-bar hook, the shortest is 2 beats (0.833 s).
* Thesis scenes are authored for a 200-frame shot and play a whole bar at **double speed**,
  so their internal animation completes instead of trailing off.
* Structure: 2-bar hook → six 1-bar thesis scenes → **six-bar drop of 12 stat slams on
  2-beat cuts** → 4-bar wordmark. The build (snare 16ths then 32nds) rolls into the drop.

## Cut map
| # | in | len | shot | content |
|---|----|-----|------|---------|
| 1 | 0.000 | 2 bars | hook | "Your AI model / knows too much." |
| 2 | 3.333 | 1 bar | delete | five capabilities struck, one per beat |
| 3 | 5.000 | 1 bar | instrument | 89-probe matrix, 24 categories, 5 variants, 110 tests |
| 4 | 6.667 | 1 bar | result | the published negative result, bars collapse to 0 |
| 5 | 8.333 | 1 bar | architecture | frozen base, five detachable capabilities |
| 6 | 10.000 | 1 bar | detach | python detaches, fidelity gate criteria |
| 7 | 11.667 | 1 bar | workbench | run report UI, counters, scan line |
| 8 | 13.333 | 2 beats | slam | 304M parameters |
| 9 | 14.167 | 2 beats | slam | 89 probes |
| 10 | 15.000 | 2 beats | slam | 24 categories |
| 11 | 15.833 | 2 beats | slam | 110 torch-free tests |
| 12 | 16.667 | 2 beats | slam | 291 GGUF tensors |
| 13 | 17.500 | 2 beats | slam | 4 model formats |
| 14 | 18.333 | 2 beats | slam | 5 CPU steps per edit |
| 15 | 19.167 | 2 beats | slam | 0 base rewrites |
| 16 | 20.000 | 2 beats | slam | 1 frozen base |
| 17 | 20.833 | 2 beats | slam | forget ≥ 30pp |
| 18 | 21.667 | 2 beats | slam | retain loss ≤ 10pp |
| 19 | 22.500 | 2 beats | slam | collateral ≤ 15pp |
| 20 | 23.333 | 4 bars | outro | REMAP STUDIOS wordmark, URL, CTA |

## Claims ledger
| on screen | source |
|---|---|
| 304M parameters, 5 steps on CPU | README / brief |
| python 50→0, javascript 50→0, typescript 100→0, c++ 75→0, general 16.7→0 | published negative result |
| 89 probes, 24 categories, 5 probe variants, 110 torch-free tests | instrument design |
| 291 GGUF tensors, 4 model formats | repo fixtures and runner |
| forget ≥30pp, retain loss ≤10pp, collateral ≤15pp | pass gate, caption says **implemented**, not a result |
| base never overwritten, 0 base rewrites, capabilities detach | architecture description |
| negative result published | shown in shot 4 |

## Deliberately excluded
Site marketing figures (46.1% compute, 2.0M GPU hours, 99.2% retained, 50% smaller) — nothing
in the repo or brief measures them. No retention result is claimed: the film says the gate is
implemented, never that a LoRA retrain passed it. No sentience, autonomy, self-authoring or
cross-architecture transfer claims.

## Verified on this render
* 1800 frames, `r_frame_rate=60/1`, video and audio both 30.000 s, AAC 48 kHz stereo.
* Muxed audio vs `work/music.wav`: lag **+0.00 ms**, correlation **0.9996**.
* Onset flux at every one of the 19 cut frames is **1.84×–3.00×** the local 95th percentile —
  i.e. each cut has a real transient on it, not just a beat near it.
* Loudness −14.1 LUFS integrated, −1.1 dBTP true peak, LRA 2.6.
* Stills at nine points inspected: no overlap, no clipped type, rails and shot counter correct.

## Files
`brag.mp4` film · `brag.jpg` poster (1.9 s) · `share-copy.txt` caption · `work/cutplan.py`
the cut plan · `work/make_beat.py` score · `work/render.py` frames · `work/music.wav`.

Re-render: `cd work && python3 make_beat.py && python3 render.py` (~70 s).
Change the edit: edit `PLAN` in `work/cutplan.py`, then re-run both — the music re-accentuates
whatever cuts you move. Stills: `python3 render.py stills 4.9 18.1`.
