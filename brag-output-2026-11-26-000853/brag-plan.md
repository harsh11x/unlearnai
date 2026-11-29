# Remap Studios — launch film plan

**Source material:** `unlearn-studio-brief.md`, `README.md`, and the copy on
remapstudios.com (headline, positioning, product surfaces). Brand palette and
type system carried over from the site and the earlier cut.

**One line:** Remap Studios builds Unlearn Studio — a workbench for removing one
capability from an open-weight model and proving what else it broke.

## Angle

A launch film that leads with the industry's problem, admits the first failed
attempt on camera, and sells the architecture that came out of it. The
differentiator is not "we can delete knowledge" (everyone says that) — it is
"every edit ships with a measurement, including when the measurement is bad."

Tone: `polished` leaning `cinematic` — one idea per card, hard cuts on the beat,
no stock startup gloss.

## Hook

> Your AI model knows too much. Delete what it doesn't need.

Both lines are the site's own copy, so the film matches the landing page a
viewer lands on afterwards.

## Three highlights

1. **The published negative result.** A retain-aware gradient edit took Python
   50 → 0 and dragged JavaScript, TypeScript and C++ to 0 with it. Shown in full,
   collateral included, with the point stated: the negative result is why the
   architecture changed.
2. **The capability as the unit.** A frozen base model plus per-capability LoRA
   modules: detach one, keep the rest, compose with computed interference.
3. **The workbench.** 89 probes across 24 categories, 110 tests on the torch-free
   paths, Safetensors / PyTorch / GGUF / model folders, local-first.

## Punchline

**REMAP STUDIOS** — Unlearn · Relearn · Measure — remapstudios.com, desktop app,
early access.

## Claims used, and where each comes from

| On screen | Source |
|---|---|
| "Your AI model knows too much. Delete what it doesn't need." | remapstudios.com headline |
| Python 50→0, JS 50→0, TS 100→0, C++ 75→0, general 16.7→0, CodeGen-350M, 304M params, 5 steps on CPU | `README.md` verified results table, including its CPU/5-step note |
| "We published it anyway. Collateral damage included." | `README.md` + brief §1 |
| Frozen base, per-capability LoRA module, detach/compose/measure | brief §2, §3; `docs/capability-fabric.md` |
| `total_loss = -forget_loss + retain_weight · retain_loss` | `README.md` unlearning methods |
| 89 probes, 24 categories | brief §3 |
| 110 tests on torch-free paths | brief §4 |
| Safetensors / PyTorch / GGUF / model folders | brief §4 |
| "Interference is computed, not assumed" | brief §3 |
| "never calls an unmeasured score evidence" | brief §2, AGENTS.md evidence rules |

## Deliberately not claimed

- **No site stats.** remapstudios.com shows 46.1% compute reduction, 2.0M GPU
  hours saved, 99.2% accuracy retained, 50% smaller models and "surgically
  removes neurons, shrinks the architecture, retrains leaner". Nothing in
  `README.md` or the brief measures those, and the brief explicitly says the tool
  does *not* inspect or modify knowledge in weights directly. None of it is in
  the film.
- **No completed LoRA retrain result.** The module path is implemented, not
  measured end to end; "relearn" appears as a mechanism (fit an adapter), never
  as a result.
- **No formal unlearning guarantee**, no privacy/membership claims, no
  cross-architecture transfer, no autonomy or self-authorship.
- The 350M result is labelled with its 5-step CPU caveat on screen so it reads as
  a small-model demonstration, not a benchmark of deployed models.

## Visual identity

- Background `#0D0D0F` → `#080809` vertical ramp with grain and a soft radial
  light; ink `#F4F1EA`; grey `#96969E`; accent lime `#E4FF3F`; warning red
  `#FF5A47`.
- SF-style display type at 74–112 px with optical tracking, Menlo for the mono
  rails, counters and metrics.
- Fixed rails: hairline top and bottom, `REMAP STUDIOS` top-left, section label
  top-right, `NN / 05` bottom-left, `REMAPSTUDIOS.COM` bottom-right.
- Cards are 10 px-radius panels at 92% opacity with a 1 px 13% ink border.

## Sound

120 BPM, D minor, 44.1 kHz stereo, 22.0 s. Pad chords per scene (Dm9 → Bb → F →
Gm → Dm9), sub bass on eighths, kick on each cut plus every bar, hats from the
reveal, an arpeggio through the two middle scenes, a riser and a tick landing
exactly on 3.5 / 8.5 / 13.5 / 18.5 s. Everything shares one reverb and one beat
grid counted from frame 0.

## Storyboard (60 fps, 1920×1080, 22.0 s)

| # | Time | Beats | Scene | Content |
|---|---|---|---|---|
| 1 | 0.0–3.5 | 0–7 | **Hook** | Three display lines: "Your AI model / knows too much. / Delete what it doesn't need." Rule draws, one mono-grade subline. |
| 2 | 3.5–8.5 | 7–17 | **The receipt** | Measured header with the CPU caveat; headline "Our first selective edit / wasn't selective."; five bars collapse to zero with red deltas; caption "We published it anyway." |
| 3 | 8.5–13.5 | 17–27 | **The fix** | "A capability became / a thing you can detach." Panel: frozen Base block, five module chips, `python` detaches leaving a struck, labelled empty slot; retain-aware objective; interference caption. |
| 4 | 13.5–18.5 | 27–37 | **The workbench** | "A workbench, / not a black box." 89 probes / 110 tests counting up, format chips, provenance caption. |
| 5 | 18.5–22.0 | 37–44 | **Wordmark** | REMAP / STUDIOS stacked, rule, UNLEARN · RELEARN · MEASURE, early-access line, remapstudios.com. |

Cuts land on 3.5 / 8.5 / 13.5 / 18.5 — ten beats apart at 120 BPM.
