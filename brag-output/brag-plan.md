# brag-plan — remapstudios.com

## What it is (one sentence)
A machine-unlearning platform: it deletes the redundant knowledge already baked into a
trained model, so the model gets smaller and cheaper to run while keeping its accuracy.

## Who it's for / what it does for them
ML engineers and teams running open-weight models (LLaMA, Mistral, CodeLlama, Falcon,
Phi-2, Gemma) who pay for GPU hours on every retrain and every inference. It removes
neurons they don't need and retrains leaner in a fraction of the compute.

## What sets it apart
It doesn't compress after the fact or distil into a smaller model — it surgically erases
nodes from the network and retrains what's left. The site's own copy makes the claim
sharper than any compression pitch: *"Your AI model knows too much. Delete what it
doesn't need."*

## Claims used (all verbatim from the site — nothing invented)
- 46.1% average compute reduction
- 2.0M GPU hours saved (equivalent to $6.3M in compute)
- 99.2% accuracy retained after selective unlearning
- LLaMA 2 7B: 13.5 GB → 9.3 GB, 2.3× faster inference
- Cost per training cycle: GPU hours $2,940 → $1,705; total saved $1,764 (42%)
- Supported: LLaMA 2, Mistral 7B, CodeLlama, Falcon, Phi-2, Gemma, Qwen 2, DeepSeek

## Angle
**Surgical, not magical.** The product is a pair of tweezers, not a magic wand. The video
is a procedure: a dense network, a cut, a smaller network that still works. Dry, clinical,
confident; the joke (if any) is how casually it says "delete."

## Hook
Frame 0 is already the hook — no entrance animation on the headline, it is simply *there*,
140px of Space Grotesk over a breathing neural net:

> **Your AI model knows too much.**

## Highlights
1. **The cut** — the same sentence finishes itself: *"Delete what it doesn't need."* while
   the network behind loses a third of its nodes.
2. **The sandbox, in use** — the abstract network docks into real product chrome: a cursor
   clicks nodes dead, the node counter falls, the model-size bars collapse 13.5 GB → 9.3 GB,
   and "accuracy retained 99.2%" stays green. This is the site's actual "Erase Nodes
   Yourself" widget, rebuilt in its own design language.
3. **The receipt** — 46.1% / 2.0M / 99.2% as three hairline cells, counted up on the beat,
   with the model roster underneath as texture.

## Punchline / outro
Logo, tagline ("Make AI models smaller, faster, smarter."), a black Download button and
`remapstudios.com`. Held for three settled seconds.

## Tone
`surgical deadpan` (deadpan base, polished finish). Nothing is winking; the delete is the
joke. Cuts land on the beat; type is big, still and readable; the only motion that matters
is the network losing nodes.

## Visual identity (lifted from the site's CSS)
- bg `#fafafa`, surface `#f0f0f0`, hairline `#d4d4d4`, text `#0a0a0a`,
  muted `#525252`, subtle `#737373`, accent `#22c55e` (green), erased `#ef4444` (red)
- Display: **Space Grotesk** 700, tracking −0.035em. Body: **Inter**.
  Micro-labels: **JetBrains Mono**, uppercase, +0.18em, inside 1px-bordered chips.
- Devices reused from the site: 1px bordered stat cells, mono chip labels, black filled
  buttons, before/after bars, node-and-edge network diagrams, faint blue-less technical
  grid. Real logo (`logo.png`) and real webfonts, downloaded locally.

## Music
120 BPM, 0.5s per beat, 40 beats = 20.0s. A minor, sparse: soft four-on-the-floor, sub
bass on eighths, one detuned pad chord per scene, a three-note pluck motif. Every cut and
every node deletion has an in-key tick/whoosh sitting low in the mix.

## Storyboard (30 fps, 1920×1080)

| # | Time | Beats | Scene | What happens |
|---|---|---|---|---|
| 1 | 0.0–2.5 | 0–5 | **Hook** | Dense net breathing behind; chip + "Your AI model / knows too much." already settled at frame 0. |
| 2 | 2.5–5.0 | 5–10 | **Reveal** | First sentence shrinks to 40px and rises; "Delete what it doesn't need." lands at 128px. Net drops 12 nodes in red-flash waves. |
| 3 | 5.0–10.5 | 10–21 | **Show the thing** | Camera docks the net into the sandbox panel. Cursor clicks 12 nodes (5.5–8.9), auto-erase takes 6 more (9.1); NODES 37→19, COMPUTE SAVED→49%, bars collapse 13.5→9.3 GB, green accuracy retained 99.2%. |
| 4 | 10.5–15.0 | 21–30 | **Receipt** | Hard cut. Three hairline cells count up: 46.1% / 2.0M / 99.2%, with the model roster as a mono strip. |
| 5 | 15.0–20.0 | 30–40 | **Outro** | Logo + wordmark, tagline, black Download button, remapstudios.com. Settles by 17.2 and holds. |

Cut points all fall on the 0.5s beat grid. No crossfades between busy layouts — content
leaves, then the next arrives (staggered), over the constant #fafafa ground.
