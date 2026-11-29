# Remap Studios — 30s cinematic launch plan

**Tone:** `cinematic` — trailer scale, six cards, dramatic light-wipe cuts, data
on screen at every beat.
**Format:** 1920×1080, constant **60 fps**, 30.0 s, 120 BPM score.
**Source material:** `unlearn-studio-brief.md`, `README.md`, remapstudios.com copy.

## Angle

The same launch story as the 22 s cut, told at trailer scale: a problem stated in
one breath, a failure shown in full, the architecture that came out of it, the
instrument that keeps it honest, then the name.

## Hook

> Your AI model knows too much. Delete what it doesn't need.

Site copy, over a perspective floor grid, with a light sweep and a slow push-in.

## Data and motion, beat by beat

| Beat | Motion graphics | Data on screen |
|---|---|---|
| Hook | perspective floor lines drift, diagonal light sweep, 3.5% push-in, type rising | — |
| The instrument | 89-cell probe matrix lighting in sequence, four counters counting up, hairline rules drawing | 89 probes · 24 categories · 5 probe variants · 110 torch-free tests · 20 Python areas |
| The result | five bars filling then collapsing to zero, deltas arriving after the count settles | Python 50→0, JS 50→0, TS 100→0, C++ 75→0, general 16.7→0 · 304M params · 5 steps on CPU |
| The architecture | node-link graph drawing out from the base, one module detaching leaving a struck slot | pass gate ≥30 / ≤10 / ≤15 pp |
| The workbench | window mock, scanning highlight, dequantized-tensor bar strip, test sparkline, four counters | 291 tensors on a 0.5B GGUF, 89 probes, 110 tests, gate thresholds |
| Wordmark | light sweep, rule expanding, fade to black | remapstudios.com |

Transitions: a lime-edged light wipe at 5.0 / 10.0 / 15.0 / 20.0 / 25.0 s, each
landing on a trailer impact in the score.

## Claims used

Everything is traceable: the README verified-results table (with its CPU/5-step
note printed on screen), 89 probes across 24 categories, 20 Python areas, five
protected capabilities, 110 torch-free tests, 291 tensors from the GGUF
dequantization check, Safetensors/PyTorch/GGUF/folder support, the pass gate, and
the module system's frozen-base / attach / detach / computed-interference design.

## Deliberately not claimed

- No site statistics (46.1% compute, 2.0M GPU hours, 99.2% accuracy, 50% smaller,
  "removes neurons / retrains leaner"). Nothing in the repo measures them, and the
  brief says the tool does not edit knowledge inside weights directly.
- No completed LoRA retrain result; relearning is shown as a mechanism, not a result.
- No formal unlearning guarantee, no cross-architecture transfer, no autonomy.
- No invented tensor shapes, scores or verdicts: the workbench panels show counts,
  thresholds and the words "unsigned" — not a fabricated PASS.

## Storyboard (60 fps, 1920×1080, 30.0 s)

| # | Time | Scene | Content |
|---|---|---|---|
| 1 | 0.0–5.0 | Hook | Three display lines over a drifting perspective floor, light sweep, slow push-in. |
| 2 | 5.0–10.0 | The instrument | "Capability is measured, / not assumed." 89-cell probe matrix + four counters. |
| 3 | 10.0–15.0 | The result | "Our first selective edit / wasn't selective." Five bars collapse; published anyway. |
| 4 | 15.0–20.0 | The architecture | "One frozen base. / Detachable capabilities." Node graph, python detaches, pass gate. |
| 5 | 20.0–25.0 | The workbench | "Every edit leaves a receipt." 2×2 app window: probes, tensors, tests, gate. |
| 6 | 25.0–30.0 | Wordmark | REMAP / STUDIOS, tagline, URL, download line, fade to black. |

## Sound

120 BPM, D minor, 30.0 s. Pad per scene (Dm9 → Bb → F → Gm → Dm/C → Dm9), sub on
eighths, trailer impact + tick + riser on each cut, hats from 10 s, arpeggio
through the middle scenes, final swell resolving on the wordmark and fading with
the picture.
