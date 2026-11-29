# brag-plan — Unlearn Studio, investor cut v2 (unlearn → relearn)

## What it is (one sentence)
A measurement-first toolkit for taking a capability out of a language model and
putting the one you actually need back in — with the target reduction, the
retention and the collateral damage measured on the same probe suite.

## Who it is for / what it does for them
ML and platform teams running open-weight models who need a model that does
less: no code generation in a customer-facing assistant, no licensed-language
output, no behaviour the deployment does not need. Today the only honest answer
to "what did that edit change?" is to re-run the whole eval suite and hope.
Unlearn Studio makes the answer a per-capability measurement, before and after.

## What sets it apart
The category's failure mode is public and this project measured it. A gradient
edit to remove Python also removed JavaScript, TypeScript, C++ and general
programming — on a 304M-parameter model, in 5 CPU steps. That is not an
optimiser bug; it is what shared parameters do. So the product is two-sided by
construction: a forgetting objective for the capability you do not want, and a
retention term over protected examples for the ones you do. Removal without the
retention term is damage.

## Claims used (every one traceable to the repo's own recorded measurements)
- CodeGen-350M-multi (304M params), 5 steps, CPU: Python 50→0, JavaScript 50→0,
  TypeScript 100→0, C++ 75→0, general programming 16.7→0 (the collateral table
  in `README.md`).
- 89 probes across 24 categories, run before and after.
- Retain-aware objective `total_loss = -forget_loss + retain_weight·retain_loss`
  is implemented (`ml/unlearning/engine.py`, `ml/modules/trainer.py`), and the
  pass gate is ≥30pp forget, ≤10pp retain loss, ≤15pp collateral
  (`docs/evaluation.md`, `ml/policy.py`).
- Relearn / acquire / heal are LoRA-module operations bound to the base model;
  the base is not overwritten.
- Every module records base identity, tokenizer identity, probe-suite hash,
  scores, collateral, verdict. `verified` is false unless scores were measured.

## What is deliberately not claimed
- No measured retain-aware result. The repo's README says a GPU run with 200+
  steps "achieves proper selective forgetting with minimal collateral damage",
  but no such run is recorded here, so the film shows the method and its gate,
  not a retention score.
- No compute / cost / accuracy-reduction percentages. The marketing site's
  numbers are not measured by anything in this repository.
- No formal unlearning guarantee. No cross-architecture transfer (a delta binds
  to its base model family). No sentience or autonomy narrative.
- Six capabilities in the probe suite are capabilities, not six trained modules.

## Angle
**Remove what isn't needed. Keep what is.** The film opens on the product's
premise, then earns it with the negative result: removal alone took four other
languages with it. The turn is the two-sided objective, not an architecture
diagram — the module system appears only where it answers "how does this scale",
as per-capability refinement beside a base that is never retrained.

## Hook
Frame 0–1s: "Your model knows too much." — then "Remove what it doesn't need."
The first cut lands on the evidence table with five bars turning red.

## Highlights
1. **The five collapsing bars** — target and collateral in one frame, deltas
   settling after the bars do. This is the reason the company exists.
2. **The two-sided panel** — one capability collapsing under the forget term,
   four held under the retain term, the loss line beneath it, and the pass gate
   it has to clear.
3. **What scales** — 1 base / 6 capabilities / 89 probes, then a chip row of
   refinements: a variant is a capability, not a retrain of the base.

## Punchline / outro
"Remove what isn't needed. Keep what is." Wordmark, UNLEARN · RELEARN · MEASURE,
repo, hold.

## Tone
`polished` with investor pacing: 3.5–5s holds, hard cuts on the beat, restrained
motion, one accent colour for measured/positive signal and one for damage.

## Visual identity
- bg `#0A0A0B` (vertical gradient + fine noise), panel `#141416`,
  ink `#F4F1EA`, muted `#8A8A92`, hairline `rgba(255,255,255,0.14)`,
  signal `#E4FF3F`, damage `#FF5A47`
- Display: **SF Pro** (variable, Semibold/Medium), tight tracking;
  micro-labels: **Menlo** uppercase at +0.22em.
- Devices: 1px rails at 160px margins, mono scene counter bottom-left, hairline
  stat cells, before/after bars, capability chips with a lime state dot.

## Music
120 BPM (0.5s per beat), 44 beats = 22.0s, A minor. Pad chord per scene
(Am9 → Fmaj7 → Cmaj7 → Am7 → Fmaj7), sub bass on eighths, soft kick, quiet pluck,
noise risers 0.4s before each cut and a low tick on the cut. Everything on the
same grid counted from frame 0.

## Storyboard (60 fps, 1920×1080)

| # | Time | Beats | Scene | What happens |
|---|---|---|---|---|
| 1 | 0.0–3.5 | 0–7 | **Premise** | Rails in. "Your model knows too much." settles at 0.15s, "Remove what it doesn't need." at 0.75s, hairline under both, then the sub-line. |
| 2 | 3.5–8.5 | 7–17 | **The evidence** | Hard cut. Run conditions in mono. "We removed Python. It took four more languages with it." Five rows land on 16ths; each bar collapses as the red loss segment sweeps in; deltas settle to −50 / −100. |
| 3 | 8.5–13.5 | 17–27 | **Two-sided** | "So unlearning has to be two-sided." Panel: python bar collapses under a ghost outline, four protected bars hold with lime caps. Formula line types out beneath, then the pass gate, then "the retention term is the difference between unlearning and damage." |
| 4 | 13.5–18.5 | 27–37 | **What scales** | "Refine it to your use." Stat cells 1 / 6 / 89, then the chip row of capabilities fills left to right and a dashed "+ next capability" closes it. |
| 5 | 18.5–22.0 | 37–44 | **Outro** | "Remove what isn't needed. / Keep what is." Rule draws, wordmark, UNLEARN · RELEARN · MEASURE, repo, hold. |

All cuts on the 0.5s grid. No crossfades between dense layouts; content enters
with a short offset-and-fade.
