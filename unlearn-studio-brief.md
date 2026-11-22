# Unlearn Studio — Project Brief

**One line:** a research toolkit and desktop app for removing a specific
capability from an open-weight language model, and for measuring honestly
whether the removal worked and what else it broke.

**Status:** V1 proof of concept. Implementation and measurement exist; formal
guarantees do not.

---

## 1. The problem

You cannot reliably subtract one skill from a trained model. Knowledge is spread
across the same parameters that hold everything else, so an edit aimed at one
capability usually lands on several.

We hit this directly. A retain-aware gradient edit on a 350M code model reduced
Python from 50% to 0% on our probe suite — and took JavaScript (50% → 0%),
TypeScript (100% → 0%) and C++ (75% → 0%) with it. That run was short and on CPU,
so the exact numbers are not the finding. The finding is the shape: a
single-capability edit was not selective, and the usual demo would have shown
only the first row of that table.

## 2. The agenda

1. **Make the capability the unit, not the checkpoint.**
   Each capability lives in a small low-rank adapter beside an untouched base
   model. Unlearning becomes detaching an adapter; relearning becomes training a
   new one; combining becomes attaching several and measuring the interference.
   The base model is never overwritten, so edits stay reversible by construction.

2. **Make every claim auditable.**
   Every adapter carries its base-model identity, the probes it was scored on,
   before/after numbers, collateral damage and a verdict. An adapter whose
   scores were not measured is stored as unverified and is never presented as
   evidence of a capability. Recorded results can be re-analysed later without a
   GPU, so a number can be checked instead of believed.

3. **Treat refusal as a valid outcome.**
   No tokenizer, no forward pass, no compatible base model — the tool says so and
   stops. It does not guess which weights correspond to a target, and it does not
   turn weight statistics into a capability score.

4. **Bound the self-improvement loop.**
   The loop can change adapters, but the held-out probes it is judged by are
   read-only and fingerprinted. If they change mid-run, the run stops. That is
   bounded self-improvement against a fixed measurement — not general autonomy,
   and not a system that authors its own goals.

5. **Put a real interface on it.**
   A local-first desktop app is the workbench: open a model, see its structure,
   inspect real weights, make exact reversible edits, export, and browse the
   module registry. Everything works offline; cloud features are optional.

## 3. How it works

**Measuring.** Capability is observed behaviour, not an internal inspection.
Each capability has a probe suite — currently 89 probes across 24 categories,
covering 20 Python areas plus five capabilities we protect — with direct,
paraphrased, indirect, debugging and explanation variants. The same suite runs
before and after an edit, so target reduction, retention and collateral damage
come from one instrument.

**Editing (two paths).**

- *Gradient editing* on shared weights: forget the target while trying to retain
  everything else, then re-measure. This is the path that produced the
  collateral-damage result above.
- *Capability modules*: fit a small low-rank adapter for one capability, score
  it, and keep it beside an untouched base model. Attach and detach replace
  destructive edits.

**Combining.** Adding module B to module A changes A's score by a measurable
amount. That interference is computed, not assumed; beyond a threshold the pair
is reported as a conflict and the tool refuses to stack them.

**Shipping.** A set of modules can be compressed into one dense model, but only
behind a fidelity gate: the fused model is measured against the composition, and
any capability that regresses beyond tolerance fails the gate. Unmeasured
capabilities fail it too, so the gate cannot be passed by measuring less.

**Working at the tensor level.** For weights-only checkpoints with no tokenizer
or forward pass, the honest operation is an exact edit — zero, scale, prune,
remove — with originals retained for undo, plus a report of exactly which
tensors and how many parameters changed. No capability score is claimed for
those files, because none can be measured.

## 4. What has been achieved

- **A measurement stack.** Probe suites, scoring, robustness checks, verdict
  logic and per-run reports covering before/after, retention and collateral
  damage.
- **A defensible negative result.** The first selective-editing attempt failed on
  selectivity, and we report that as the reason the architecture changed rather
  than as a footnote.
- **A working module system.** Train, attach, detach, register, rank by measured
  delta, compute interference, fuse behind a fidelity gate, and run a bounded
  improvement loop — with policy enforcement that refuses incompatible bases,
  unmeasured claims and loosened thresholds.
- **A working desktop IDE.** Opens Safetensors, PyTorch, GGUF and model folders;
  shows real weight statistics, distributions and heatmaps; supports reversible
  tensor edits with undo and verified export; dequantizes GGUF weights on demand;
  browses the module registry read-only.
- **Verification, not assertion.** 110 tests pass on the torch-free paths;
  tensor ablation, removal and restore were checked end to end against exported
  files; GGUF dequantization was checked against a real 0.5B Q4_K_M model with
  291 tensors.

## 5. What is deliberately not claimed

- **No formal unlearning guarantee.** This is empirical model editing measured by
  behavioural probes — no differential-privacy proof, no membership-inference
  certificate, no proof of erasure.
- **No cross-architecture transfer.** An adapter binds to the base model and
  tokenizer it was fitted to. Moving a capability between model families is
  refused, not merely unsupported.
- **No sentience or general autonomy.** The loop is bounded self-improvement
  against a measurement it cannot edit.
- **No completed LoRA retrain result yet.** The path is implemented; it has not
  finished a real fit on our machine due to a missing dependency.
- **No hosted training platform in production.** The cloud job path is a
  scaffold; the desktop and CLI are the working surfaces.

## 6. Known limits and next steps

Known: pattern-matched scoring is brittle to unexpected wording; a 350M model is
weak evidence for models people actually deploy; evaluation is behavioural, so
unmeasured capabilities may still be affected.

Next: larger models (1B–7B) with real GPU runs, broader and semantically graded
probe suites, adversarial and paraphrase robustness after editing, and
interference measurement at a scale where the module framing can be judged on
its merits.

The rule that does not change: a new capability claim arrives with its
before/after and its collateral damage, or it is not a result.
