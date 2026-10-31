# Unlearn Studio — The Complete Project Guide

> What this repository is, what it does, how every part works, what has been
> measured, and what it deliberately refuses to claim.
>
> Last updated: 2026-10-26 · Applies to the working tree in `unlearn-studio/`

**Contents**

0. Read this first — the honesty contract
1. Executive summary
2. The agenda
3. Status at a glance
4. Repository map
5. Architecture
6. The desktop app
7. Model loading and format support
8. Weight inspection
9. Node editing, deletion and export
10. Retrain — the LoRA heal path
11. Evaluation inside the desktop
12. Capability Fabric in the desktop
13. The research library (`ml/`)
14. Capability Fabric internals
15. CLI reference
16. Web, cloud and service scaffold
17. End-to-end workflows
18. Evidence rules in practice
19. Testing and verification
20. Limitations and known issues
21. Glossary
22. Appendix A — Desktop RPC surface
23. Appendix B — Documentation map
24. Appendix C — Verification log
25. Roadmap (intent, not implemented)

---

## 0. Read this first — the honesty contract

This project is easy to describe in a way that sounds better than it is. The
following statements are enforced in code (`ml/policy.py`,
`tests/test_capability_fabric.py`, `apps/desktop/backend/node_editor.py`,
`apps/desktop/backend/eval_engine.py`) and must stay true in every document,
demo and commit message.

1. **This is empirical model editing, not theoretical machine unlearning.**
   There is no differential-privacy guarantee, no membership-inference proof and
   no formal certificate of erasure. A weight that has been zeroed is a weight
   that has been zeroed; whether the model can still write Python is a separate,
   measured question.
2. **The self-direction loop is bounded self-improvement against a measurement it
   cannot edit.** It is *not* sentience, self-awareness, general autonomy, or a
   system that authors its own goals. Do not describe it as "learning on its
   own" — that phrasing is one adjective away from a lie.
3. **No cross-architecture knowledge transfer.** A LoRA delta binds to the base
   model and tokenizer it was fitted to. `require_compatible()` refuses a
   foreign base. "Add a capability to any model" is true only within a model
   family; there is no mechanism for moving capability between architectures.
4. **`verified` is `False` unless scores were measured.** An unverified module is
   a real delta, not evidence of a capability. A desktop-trained LoRA module is
   saved as unverified by design.
5. **A failing result is a result.** No gate, tolerance, threshold or required
   capability may be loosened to make a check pass. Refusals exit non-zero and
   say why.

If a sentence in this document conflicts with one of those rules, the rule wins
and the sentence is a bug.

---

## 1. Executive summary

**Remap Studios / Unlearn Studio** is a research toolkit and desktop IDE for
working with the weights of neural networks: inspecting them, editing them
exactly, measuring capabilities with probe suites, and packaging capability
changes as small auditable modules.

It exists in three surfaces:

| Surface | What it is | Where |
|---|---|---|
| **Desktop IDE** | Electron app + local Python backend for loading models, visualizing architecture, inspecting and editing weights, node-level "unlearning", LoRA retraining, export and a read-only capability-fabric browser. | `apps/desktop/` |
| **Python library + CLI** | The research pipeline: HuggingFace model adapter, probe suites, evaluation, gradient unlearning, LoRA modules, registry, composition, distillation, bounded loop, policy enforcement. | `ml/`, `cli.py` |
| **Web + cloud** | Marketing site, auth, subscriptions, build distribution, an update feed, and server-side settings/history sync endpoints (the desktop does not call the sync routes yet); a FastAPI/Celery scaffold for hosted jobs. | `apps/web/`, `server/`, `services/` |

The core ideas:

- **Capability modules.** Instead of damaging shared weights to remove a
  capability, put each capability in its own low-rank delta beside an untouched
  base model. "Unlearn" becomes "detach the module"; "relearn" becomes "train a
  module"; "combine" becomes "attach several and measure interference".
- **Exact, reversible tensor surgery.** For weights-only checkpoints with no
  tokenizer or forward pass, the honest operation is an exact edit (zero, scale,
  prune, noise, remove) with the original values retained for undo — and a
  report of exactly which tensors and how many parameters changed, with **no
  capability score claimed**.
- **Measurement or silence.** Evaluation uses controlled probe suites and
  pattern matching. The desktop backend refuses to produce a capability score
  for a weights-only checkpoint because it cannot run a forward pass; the CLI
  path can, with a real HuggingFace model.
- **Gates that fail closed.** The fidelity gate fails on unmeasured
  capabilities. Interference conflicts are measured, not assumed. The loop
  cannot change its own held-out probes.

What this project is **not**: a hosted training platform in production, a formal
unlearning guarantee, a general autonomous agent, or a tool that can transfer a
capability between model families.

---

## 2. The agenda — why these pieces exist

The project started from a concrete failure of gradient-based "unlearning".
Editing shared weights to reduce Python also damaged JavaScript, TypeScript and
C++. That collateral damage is not an optimiser bug: knowledge is distributed
across the same parameters that hold everything else. The agenda follows from
that observation.

### 2.1 Make the capability the unit, not the checkpoint

A capability module is a LoRA delta plus a manifest plus a measured score. The
base model is untouched. This turns destructive operations into pointer
operations:

| Desired operation | How the fabric expresses it |
|---|---|
| Unlearn a capability | Detach its module; the base model is unchanged |
| Relearn / acquire | Train a new module |
| Retrain / heal | Train a module with a retention term over protected examples |
| Combine capabilities | Attach several modules; measure interference pairwise |
| Ship one artifact | Distil the composition into a dense model, gated on fidelity |

### 2.2 Make every claim auditable

Each module records its base-model identity, tokenizer identity, probe-suite
hash, scores before/after, collateral damage and verdict. The registry ranks by
measured delta and never returns an unverified module as "best". Recorded scores
can be re-analysed on a machine with no torch (`module list`,
`compose --from-results`, `fuse --from-results`).

### 2.3 Make refusal a first-class outcome

- The desktop evaluator refuses to score a weights-only checkpoint.
- The unlearn engine does not silently guess which tensors correspond to a
  target: it uses explicit selection, records any heuristic name match, and
  refuses with a candidate list when nothing matches.
- The retrain preflight refuses to start when the base is not a HuggingFace
  directory or `peft` is missing, and names the blocker.
- The fidelity gate refuses to pass on unmeasured capabilities.
- The loop refuses thresholds looser than the policy floors.

### 2.4 Give the work a usable interface

The desktop app is the laboratory bench: open almost any model file, see its
structure in 2D/3D, inspect real statistics and heatmaps, select nodes, edit
them, undo exactly, export a checkpoint, and browse the module registry. It is
local-first and works offline; cloud features are optional.

### 2.5 Non-goals

- No claim of consciousness, sentience, or unbounded self-authoring.
- No cross-architecture knowledge transfer.
- No formal unlearning guarantee.
- No "training" animation over a weights-only checkpoint.
- No hidden capability scores produced from weight statistics.

### 2.6 Who this is for, and what success looks like

- **Researchers** comparing editing methods need a before/after score measured
  on the same probes, with collateral damage reported. Success is a report that
  survives re-analysis, not a convincing animation.
- **Engineers auditing a checkpoint** need to see real weights, make an exact
  change, undo it, and export a file whose bytes can be verified. Success is a
  reproducible artifact and an honest list of what changed.
- **Teams packaging capability changes** need identity-bound modules with
  manifests, interference measurements and a fidelity gate before anything is
  shipped. Success is a module that can be attached, detached and audited
  without touching the base model.
- **Everyone** needs the tool to refuse when the request cannot be honoured —
  no tokenizer, no forward pass, no compatible base — instead of producing a
  number that looks like evidence.

---

## 3. Status at a glance

This table separates what is implemented and exercised from what is scaffolded.
"Verified" means it was exercised in this working tree, not merely written.

| Area | Status | Notes |
|---|---|---|
| Desktop model loading (Safetensors, PyTorch, GGUF, folders, `.py`, `.ipynb`, ONNX/H5/TF/CoreML/pickle/NumPy metadata) | **Implemented** | `.py` parsing and the definition card were verified end-to-end. |
| Desktop weight inspection (stats, histogram, percentiles, heatmap, gradient) | **Implemented** | GGUF statistics are dequantized on demand. |
| Desktop node surgery (zero/scale/shift/clamp/prune/noise/randomize) | **Implemented** | Reversible; originals retained. |
| Desktop node delete (ablate / remove) | **Implemented & verified** | Ablate exported a zeroed tensor and kept the tensor count; restore restored the original; remove omitted the tensor from the export. Both are exposed in the Unlearn panel, context menu and inspector. |
| Desktop export (Safetensors, PyTorch checkpoint) | **Implemented; Safetensors verified** | Optional header verification. GGUF/ONNX export is refused with the reason. The PT writer exists but was not exercised in the verification log. |
| Desktop unlearn panel (node-level surgery) | **Implemented** | Reports exact tensors/params; explicitly claims no capability score. |
| Desktop LoRA retrain | **Implemented, dependency-gated** | Needs a HuggingFace directory plus `transformers`/`peft`; preflight reported `peft` missing here. Result saved unverified. |
| Desktop capability evaluation | **Refuses by design** | A weights-only checkpoint has no forward pass/tokenizer. |
| Capability Fabric tab | **Implemented (read-only)** | Reads registry JSON without torch. |
| CLI pipeline (`run`, `inspect`, `methods`) | **Implemented** | Requires torch/transformers for real models. |
| Fabric CLI (`module`, `compose`, `fuse`, `loop`) | **Implemented** | Offline paths run without torch; torch paths are thin peft wrappers. |
| Policy enforcement | **Implemented & tested** | Claim scanning, base binding, threshold floors. |
| Desktop terminal | **Implemented** | Real system shell; not sandboxed by design. |
| Auth / subscription | **Implemented against cloud endpoints** | Guest mode is local-only; cloud calls are plain HTTP today. |
| Cross-device settings/history sync | **Server endpoints only** | The desktop app does not call the sync routes yet; settings and history stay local. |
| Web marketing site | **Implemented** | Pages, calculators, interactive visual demos. |
| FastAPI service | **Scaffold** | Only `/api/v1/health` is routed today; models/database exist. |
| Celery worker | **Tasks implemented, not wired to an API** | validate/unlearn/evaluate tasks exist. |
| Cross-architecture module transfer | **Not supported, refused** | By policy and by manifest binding. |
| Formal unlearning guarantee | **Not supported** | Empirical evaluation only. |

The torch-free test suite currently passes: **110 tests passed** with
`python -m pytest tests/ --ignore=tests/test_evaluation_scoring.py`.
`tests/test_evaluation_scoring.py` needs torch.

---

## 4. Repository map

```
unlearn-studio/
├── cli.py                     # Research CLI: run / inspect / methods / fabric
├── ml/                        # Torch-facing research library
│   ├── capabilities.py        # Capability → probes, training examples, retained set
│   ├── policy.py              # Enforced prohibitions and threshold floors
│   ├── registry.py            # On-disk module index (plain JSON)
│   ├── composition.py         # Measured interference + attach plan
│   ├── distill.py             # Fuse to dense + fidelity gate
│   ├── loop.py                # Bounded self-direction
│   ├── measure.py             # Measure capabilities / collateral
│   ├── commands.py            # CLI handlers for the fabric
│   ├── datasets/              # Python probes, forget set, retain suite
│   ├── models/adapter.py      # HuggingFace load/inspect/generate/save
│   ├── evaluation/            # Probe runner + report generator
│   ├── metrics/               # Pattern matching, scores, verdicts, robustness
│   ├── unlearning/            # Gradient forgetting + retain-aware methods
│   └── modules/               # Manifest, LoRA trainer, attach/detach
├── apps/
│   ├── desktop/               # Electron IDE + Python stdio backend
│   └── web/                   # Next.js marketing site
├── server/                    # Node/Express cloud API (auth, billing, builds)
├── services/
│   ├── api/                   # FastAPI scaffold + SQLAlchemy models
│   └── worker/                # Celery tasks (validate / unlearn / evaluate)
├── docs/                      # Architecture, methods, research, security, bugs
├── tests/                     # Torch-free policy/fabric tests + pipeline tests
├── storage/                   # Modules, evaluations, reports
├── infrastructure/docker/     # API and worker Dockerfiles
├── docker-compose.yml
└── requirements.txt
```

### 4.1 Where to change what

| You want to change… | Go to |
|---|---|
| What a capability is measured/trained on | `ml/capabilities.py`, `ml/datasets/` |
| Probe scoring or verdict thresholds | `ml/metrics/evaluation_metrics.py` |
| Gradient unlearning behaviour | `ml/unlearning/engine.py` |
| Module identity, binding, evidence | `ml/modules/manifest.py` |
| LoRA training | `ml/modules/trainer.py` |
| Interference / composition | `ml/composition.py` |
| Fusion gate | `ml/distill.py`, `ml/policy.py` |
| Loop acceptance rules | `ml/loop.py`, `ml/policy.py` |
| Desktop RPC surface | `apps/desktop/backend/server.py` |
| Model format parsing | `apps/desktop/backend/model_loader.py` |
| GGUF dequantization | `apps/desktop/backend/gguf_dequant.py` |
| Weight surgery | `apps/desktop/backend/node_editor.py`, `weight_editor.py` |
| Desktop UI | `apps/desktop/shared/renderer/` |
| Electron shell / IPC / security | `apps/desktop/shared/main.js`, `preload.js` |
| Build targets | `apps/desktop/{mac,win,linux}/electron-builder.json` |
| Cloud API | `server/server.js` |
| Hosted job scaffold | `services/api/`, `services/worker/` |

### 4.2 Getting started

Prerequisites: Python 3.9+, Node 18+, and optionally a CUDA/MPS device. The
desktop app can install missing Python packages through its dependency gate; the
commands below are the manual path.

```bash
cd unlearn-studio
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python cli.py methods                 # list the gradient methods

cd apps/desktop/shared
npm install
npm run dev                           # launch the Electron IDE

cd ../../../apps/web
npm install
npm run dev                           # marketing site on :3000

cd ../../server
npm install
cp .env.example .env                  # fill Firebase/Supabase/Razorpay values
npm start                             # cloud API (plain HTTP by default)
```

`run_codegen_test.py` and `run_optimized.py` are standalone experiment drivers
for the CodeGen-350M pipeline; they are useful for reproducing a full run but
are not required to use the app.

---

## 5. Architecture

### 5.1 The desktop app

```
┌──────────────────────────────────────────────────────────────────┐
│ Electron main process (main.js)                                  │
│  · window + lifecycle        · file dialogs                       │
│  · loopback static server    · save dialogs                       │
│  · Python backend manager    · model downloader                   │
│  · shell session (spawn)     · update checker                     │
│  · settings.json store       · hardening (fuses)                  │
└───────────────┬───────────────────────────────┬──────────────────┘
                │ contextBridge (preload.js)     │ stdin/stdout JSON-RPC
                │ narrow, no Node in renderer    │
┌───────────────▼───────────────┐   ┌───────────▼──────────────────┐
│ Renderer (index.html/app.js)  │   │ Python backend (server.py)   │
│  · six tabs                   │   │  · model_loader              │
│  · 2D canvas + WebGL2 NN3D    │   │  · weight_analyzer           │
│  · command palette, dialogs   │   │  · weight_editor (GGUF)      │
│  · settings, auth, chat       │   │  · node_editor               │
│  · terminal transcript        │   │  · unlearn_engine            │
└───────────────────────────────┘   │  · eval_engine (refuses)     │
                                     │  · device_manager            │
                                     │  · fabric registry reader    │
                                     └──────────────────────────────┘
```

The renderer has **no Node integration**. Everything privileged goes through the
preload bridge: file dialogs, save dialogs, opening a source file in the OS
editor, settings, backend RPC, terminal I/O, downloads, update checks and
hardware info.

The Python backend speaks newline-delimited JSON-RPC over stdio. That choice
means no port to collide, no local HTTP attack surface for model operations, and
a backend that dies with the app. Methods are dispatched generically:
`node_delete` → `Backend._node_delete(...)`.

### 5.2 A desktop request, end to end

```
click "Open Model"
  → preload.dialog.openFile()
  → main: dialog.showOpenDialog → {path, name, size}
  → renderer: loadModel(path, name, size)
  → API.rpc("model_load", {path})
  → main: writes a JSON line to the backend's stdin
  → backend: ModelLoader.load(path)
        safetensors / checkpoint / GGUF / folder / python / notebook / …
  → JSON result (layers, tensors, summary, format)
  → renderer: state.model, model tree, weights, canvas, properties
  → user selects a tensor
  → API.rpc("weight_stats", {tensor_name})
  → real statistics stream into the inspector
```

### 5.3 The research pipeline (CLI)

```
Model load (HuggingFace directory or hub id)
      │
      ▼
Baseline probe evaluation ──────────────┐
      │                                 │
      ▼                                 │
Gradient unlearning (forget + retain)   │
      │                                 │
      ▼                                 │
Post-unlearning evaluation ─────────────┘
      │
      ▼
Before/after delta · collateral · robustness · verdict · report
```

`python cli.py run` performs the eight steps: configuration, load, datasets,
baseline eval, unlearn, save, post eval, comparison, report. The heavy work is
in `ml/evaluation/engine.py` and `ml/unlearning/engine.py`; scoring and verdicts
are in `ml/metrics/evaluation_metrics.py`; reports are written by
`ml/evaluation/report.py` into `storage/reports/`.

### 5.4 The capability fabric

```
                 ┌──────────────────────────┐
                 │ CapabilitySpec           │
                 │ probes · examples ·      │
                 │ retained examples        │
                 └────────────┬─────────────┘
                              │
      ┌───────────────────────┼────────────────────────┐
      ▼                       ▼                        ▼
  Trainer                 Manifest                 Registry
  (LoRA)             identity · evidence        JSON index, ranked
      │                       │                        │
      └───────────┬───────────┴────────────┬───────────┘
                  ▼                        ▼
              Attach/detach            Composition
              (peft adapters)       interference matrix
                  │                        │
                  ▼                        ▼
              Distillation ──────────► Fidelity gate
                  │                        │
                  └──────────► Loop (bounded) ◄── Held-out probes
```

### 5.5 Cloud and web

```
Next.js marketing site ──► Node/Express API ──► Firebase Auth
        │                        │                Supabase (users,
        │                        │                 subscriptions, sync)
        │                        ├──► Razorpay subscriptions/webhooks
        │                        └──► build hosting + update feed
        │
        └──► downloads page ──► desktop installers

FastAPI scaffold ──► PostgreSQL models
        └──► Celery + Redis ──► GPU worker tasks (validate/unlearn/evaluate)
```

The hosted job path is a scaffold: the worker tasks exist and the Docker
definitions exist, but the FastAPI app currently routes only a health check, so
nothing enqueues those tasks yet.

### 5.6 What lives on disk

| Path | Contents |
|---|---|
| `<repo>/storage/modules/` | One directory per module: `adapter_model.safetensors`, `manifest.json`, `training_history.json`; plus `registry.json` |
| `<repo>/storage/reports/` | Pipeline reports (JSON + Markdown) |
| `<repo>/storage/evaluations/` | Saved evaluation runs |
| `<repo>/storage/loop_audit.json` | Append-only loop audit |
| Electron `userData/settings.json` | Durable desktop preferences |
| Electron `userData/` | Window state, downloaded-model bookkeeping |
| `~/Downloads/remap-studio-models/` | Models downloaded through the app |
| Module root override | `REMAP_MODULE_ROOT` environment variable |

---

## 6. The desktop app

The desktop app is the part most people will actually touch. It is a plain
Electron shell (no React, no bundler, no build step for the renderer) around a
Python process that does all tensor work.

```
apps/desktop/
├── shared/
│   ├── main.js          Electron main: window, IPC, backend spawn, downloads,
│   │                    settings, shell session, update check, security
│   ├── preload.js       contextBridge API (the only privileged surface)
│   ├── afterPack.js     Electron fuses applied to the packaged binary
│   ├── package.json     Electron 44 / electron-builder 26
│   ├── renderer/        index.html, app.js, nn3d.js, styles/main.css
│   ├── scripts/         CDP-driven verification scripts + wiring audit
│   └── build-{mac,win}.sh
├── backend/             Python: stdio JSON-RPC + all model work
├── mac/ win/ linux/     electron-builder configs, icons, entitlements
└── dist/                Build output (ignored by git)
```

### 6.1 Boot sequence

`DOMContentLoaded` in `app.js` runs a deliberate order:

1. Restore the saved session from `localStorage` **before** Firebase init, so the
   login screen never flashes for a returning guest or signed-in user.
2. Start Firebase/Razorpay SDK loading in the background (lazy, non-blocking).
3. Load durable settings from the main process (`userData/settings.json`), with
   a localStorage mirror for first paint; coerce every value against
   `SETTINGS_SPEC` so a hand-edited file cannot inject a bad enum.
4. Initialize every subsystem: tabs, fabric, resize handles, dock, drag-and-drop,
   model openers, canvas interactions, viewport HUD, unlearn panel, weight
   explorer, heatmap, platform info, backend listeners, updates, chatbot,
   resource monitor, catalog, command palette, menus, activity bar, keyboard
   shortcuts, export dialog, settings panel, dependency gate, context menu,
   bottom-panel tabs, search, panel sizes, status bar, docs modal and
   weight multi-select.
5. If `autoload` is on and a last model path is stored, wait (up to 60 s) for
   the backend to become ready, then re-open that model best-effort. A moved
   file is reported once and cleared instead of failing every launch.

If Python or its packages are missing, the **dependency gate** takes over: it
shows what is missing, offers `Install / Repair Packages`, lets the user point at
a specific Python 3 executable, and keeps the app usable once the backend is
fixed. The backend itself starts even when torch is missing; every affected RPC
returns a clear error instead of hanging the UI.

### 6.2 The shell

| Region | What it contains |
|---|---|
| **Top bar** | Command palette, open file, open folder, export, terminal toggle, settings, window controls |
| **Menu bar** | File, Edit, View, Run, Help → 34 wired actions |
| **Activity bar** | Explorer, Search, Model Catalog, Unlearn; Settings at the bottom |
| **Left sidebar** | Model Explorer tree (layers → tensors, expandable, collapsed groups), or the tensor search view |
| **Center** | Six tabs: Visualization, Weight Explorer, Heatmap, Unlearn, Models, Fabric |
| **Right panel** | Properties inspector: tensor shape/dtype/statistics/histogram/percentiles, surgery controls, or the parsed Python definition; can be toggled |
| **Bottom dock** | OUTPUT / PROBLEMS / LOG tabs in the left pane and a real TERMINAL pane on the right; panes can be hidden, resized and minimized independently |
| **Status bar** | Model name, parameter count, format, quantization, 2D/3D toggle, device, zoom, platform, live RAM readout |

Everything is resizable; panel sizes persist, and the sidebar, properties and
bottom dock can each be hidden to give the canvas more room.

### 6.3 Tab 1 — Visualization

- **2D architecture graph** on a canvas: layer groups with nodes sized by
  parameter count, connections between adjacent groups, pan/zoom, hover and
  click selection. Large models are grouped and sampled so the canvas stays
  responsive.
- **3D neural network** on WebGL2 (`nn3d.js`), zero dependencies:
  - orbit with drag, near-vertical pitch, alt-drag view-axis slant, shift/right
    drag pan, wheel/pinch zoom;
  - instanced icosphere neurons with fresnel rim light and emissive cores;
  - connection fibres with flow pulses, depth-cued starfield, HDR-style bloom;
  - CPU picking (nearest node in screen space);
  - three layouts: **layered** (transformer rings), **helix**, **sphere**;
  - colour modes (depth / dtype / parameter count), auto-orbit, camera reset;
  - unlearn targets marked on the nodes and stage labels for selected layers;
  - automatic quality reduction to hold frame rate on integrated GPUs.
- HUD controls: 2D/3D, layout, spin, colour, reset. Keyboard: `G` toggles view,
  `L` layout, `C` colour, `Space` orbit, `R` reset, `Q`/`E` slant.

### 6.4 Tab 2 — Weight Explorer

- Every tensor in the loaded model, grouped by layer, with editable search
  across names, shapes, dtypes and layer names, plus sort by model order, name,
  params or size.
- Per-row live statistics (mean, std, zeros, norm) hydrated asynchronously;
  tensors above a size threshold ask before loading stats so selecting an
  embedding does not stall the UI.
- Multi-select with a selection count, copy names, and paste an edit into the selection.
- Badges for edited and deleted tensors, and a summary strip for the current
  scope (tensors, params, bytes, dtype mix, edited/deleted counts).
- Right-click actions: copy name/path, view properties, view heatmap, ablate
  node (zero weights), remove node from the model, restore node, export tensor.

For a `.py` model definition the tab says **“Definition only — no tensors”**
and points at the checkpoint, because source code has no weights.

### 6.5 Tab 3 — Weight Heatmap

- Renders a tensor as a monochrome or colour-mapped heatmap (grayscale,
  viridis, magma, inferno, coolwarm), with zoom, colour legend, and a layer
  picker.
- GGUF heatmaps decompress the chosen tensor on demand instead of requiring the
  whole model in memory.
- The same canvas supports histogram and percentile views in the inspector.

### 6.6 Tab 4 — Unlearn

This is the tab that used to overclaim and no longer does.

**Configuration**

- Target capability selector (Python, JavaScript, TypeScript, C/C++, algorithms,
  reasoning, math, code review) — used for the retrain path and as a label; the
  surgery path edits exactly the nodes selected, not “everything matching a
  keyword”.
- Method: **node ablation** (zero), **magnitude prune** (zero the smallest
  weights), **attenuate** (scale down), **noise injection** (degrade).
- Target node list with explicit selection: “Use weight selection”, “Use 3D
  node”, “Clear”. Selected tensors are shown individually.
- **Delete selected nodes** and **Restore edits**.
- Hyperparameters (steps, learning rate, retain weight, batch size) are kept for
  the gradient path and the retrain panel; for surgery they are informational.
- **Start Unlearning** runs the selected surgery and reports exact tensors and
  parameters changed.

**What happens on the backend** (`_unlearn_nodes`):

1. Resolve the requested method to a real operation (`node_ablation` → zero,
   `magnitude_prune` → prune, `attenuate` → scale, `noise_injection` → noise).
   Gradient method names are accepted but remapped and reported as remapped.
2. Use explicit `nodes` if provided. Otherwise try a substring match on `target`,
   and **record that targeting was heuristic**. If nothing matches, refuse and
   list available tensors instead of editing arbitrary weights.
3. Call `NodeEditor.apply` — the same implementation used by the weight
   inspector and the context menu.
4. Return a summary: method, targeting, tensors, details, failures, exact
   `params_modified`, and a message that explicitly says this is tensor surgery,
   **not gradient training**, and that no capability score is claimed.

There is no fake loss curve. A weights-only checkpoint has no forward pass, so
animating one would be fabrication.

### 6.7 Tab 5 — Models

Three sources in one place:

- **Catalog** — 18 GGUF models (Qwen2.5-Coder 0.5B–32B, Llama 3.2/3.1, Mistral
  7B, Phi-3.5, Gemma 2, DeepSeek Coder V2 Lite, CodeGemma, StarCoder2,
  CodeLlama) with parameter count, size, quantization, license, RAM estimate and
  a compatibility score for the current machine. Download goes through the main
  process into `~/Downloads/remap-studio-models/`.
- **Local models** — recent files scanned from the model folders, with load,
  copy-path and delete-file actions.
- **Detail pane** — metadata for the selected entry, download/load buttons and
  disk location.

### 6.8 Tab 6 — Capability Fabric

Reads the module registry (`storage/modules` or `REMAP_MODULE_ROOT`) through the
backend, without importing torch. Shows each module's capability, base model,
measured before/after, delta, collateral damage, verdict, verification flag,
probe-suite hash, file presence and notes. Unverified modules are flagged, not
hidden; damaged artifacts are called out. Training and registration remain CLI
actions by design — the app is a browser for evidence, not a second trainer with
a different standard.

### 6.9 Properties inspector

Select a node anywhere (tree, weight row, 3D graph, search) and the right panel
shows:

- name, shape, dtype, parameter count, layer, device, and pending edits;
- mean/std/min/max, L1/L2 norm, zero and sign counts, sparsity, percentiles,
  a histogram and a percentile curve (all from real dequantized or in-memory
  values);
- weight-surgery controls: scale, shift, add noise, prune, zero, re-initialise,
  delete node, revert, export changes;
- a Python-definition card for `.py` files: file, architecture, estimated
  parameters, classes/functions, parsed layers, and **Open source in editor**
  (opens the real file in the OS default editor through the preload bridge).

The panel is explicit when a format has no editable weights.

### 6.10 Search, palette, menus and shortcuts

- **Tensor search** (activity bar): fuzzy match over every tensor name, shape,
  dtype and layer; arrow keys move, Enter opens the tensor.
- **Command palette** (`⌘K` / `Ctrl+K`): 34 commands covering file, view, 3D,
  navigation, run, fabric, help and export-config; keyboard-navigable.
- **Keyboard shortcuts**: `⌘O` open, `⌘⇧O` open folder, `⌘E` export, `⌘,`
  settings, `⌘B` sidebar, `⌘⇧P` properties, `` ⌘` `` terminal, `⌘⇧R` start
  unlearn, `⌘/` shortcut sheet, `⌘1–6` tabs, `⌘+/-/0` zoom, `G` 2D/3D,
  `L/C/Space/R/Q/E` 3D controls.
- **Menus**: File (open, recent, export, export JSON, quit), Edit (undo, redo,
  copy, paste, select all), View (2D/3D, layout, colour, orbit, reset, panels,
  zoom, fullscreen), Run (start/stop unlearn, analysis, benchmark), Help (docs,
  shortcuts, report issue, about).
- **Context menu** on tree nodes and weight rows with the six tensor actions.
- **Undo/redo** stacks for tensor edits, with failure handling that puts an
  entry back when the backend rejects it.

### 6.11 Settings

Persisted in the main process and mirrored to localStorage. Every setting has a
single spec that drives markup, coercion and effect:

| Setting | Default | Effect |
|---|---|---|
| Auto-load last model | on | Reopen the last checkpoint on launch |
| Show welcome screen | on | Welcome overlay vs bare canvas |
| GPU acceleration | on | Device preference hint |
| Node animation speed | normal | 3D animation scale (slow/normal/fast/off) |
| Show connection lines | on | 3D fibres |
| Default unlearn method | retain-aware | Preselected method |
| Panel sizes | `{}` | Restores layout |
| Auto-save checkpoints | on | Stored preference; no checkpoint auto-writer is wired yet |
| Preferred interpreter | auto | Python executable used by the backend gate |
| Compute device | auto | auto/cpu/mps/cuda |
| Heatmap colour scheme | grayscale | Heatmap palette |
| Interface accent | blue | Blue/teal/violet/graphite accent |
| Last model path | — | Autoload target |
| Recent models | `[]` | Recent list |

The settings panel also shows account/plan information, backend status and a
“Restart Backend” action, plus a reset-all-settings action.

### 6.12 Accounts, billing and sync

- **Guest mode** is fully local and instant: a stored local user, no network,
  no cloud sync or subscription. This is the default way to explore.
- **Google sign-in** (redirect flow) and **email/password** use Firebase Auth,
  with the session restored before first paint.
- The settings panel reads the subscription from the cloud server, can start a
  Razorpay Pro (₹999/mo) or Business (₹2,999/mo) subscription, opens the hosted
  checkout, and can cancel. Guests skip these calls entirely.
- **Settings and unlearn history are local.** The cloud server exposes sync
  endpoints, but the desktop renderer does not call them yet.
- The cloud base URL is currently plain HTTP (`http://13.204.245.212:3001`),
  and the app warns about that. Treat cloud calls as development-grade until
  they are behind TLS.

### 6.13 Terminal

The bottom-right pane is a **real system shell** in the model's directory, with
restart, clear and interrupt. It is deliberately native-module-free (no
`node-pty`); the main process spawns the shell and pipes stdio, so it is not a
terminal emulator with job-control fidelity. It is not a sandbox either: anything
typed or pasted there runs with the user's privileges. The left OUTPUT pane is
the app's own log stream; PROBLEMS surfaces backend/import errors.

### 6.14 Updates, downloads and hardware

- Update check asks the cloud server for the latest version; an available
  update is surfaced in the status bar and its download URL opens in the default
  browser. The app does not install updates in place. Update metadata is treated
  as untrusted; certificate verification is not disabled.
- Model downloads validate filenames (`path.basename`, control characters
  rejected), accept only http(s), re-validate redirects per hop, and write into
  a single downloads directory.
- Hardware info (CPU model, cores, RAM, GPU strings) feeds the catalog's
  compatibility estimate and the status bar.

### 6.15 What the app will not do

- Score a capability without a forward pass (the evaluator refuses).
- Train a LoRA without a HuggingFace directory, tokenizer, `transformers` and
  `peft` (the preflight refuses and names each blocker).
- Export GGUF or ONNX (the dialog explains the correct external tool instead).
- Claim that deleting a node removed a capability; it reports exact tensor and
  parameter changes only.
- Use the chatbot as an LLM: it is a deterministic local helper over model
  metadata, not a language model.

### 6.16 Build and packaging

```bash
cd apps/desktop/shared
npm install
npm run dev          # electron .
npm run build:win    # NSIS installer (x64), ../dist/win/
npm run build:mac    # dmg, ../dist/mac/
npm run build:linux  # AppImage/deb/rpm, ../dist/linux/
```

- Electron 44, electron-builder 26; `asar: true`.
- The Python backend ships as `extraResources` (`backend/**/*.py`), not inside
  the ASAR.
- `afterPack.js` applies Electron fuses: `RunAsNode` off, `NODE_OPTIONS`
  injection off, `--inspect` off, `OnlyLoadAppFromAsar` + ASAR integrity on,
  `file://` extra privileges off.
- Windows output: `Remap Studios-1.0.0-x64.exe`; macOS and Linux targets are
  configured in their folders. The Windows builder config lists only the NSIS
  target — `win/README.md` mentions a portable exe, but no portable target is
  configured today.
- The installer is **not code-signed**. SmartScreen/Gatekeeper warnings are
  expected until `CSC_LINK`/`WIN_CSC_LINK` is configured. This is a release
  blocker for public distribution.

### 6.17 Security posture

Verified in the packaged build (see `docs/security.md`):

- renderer isolation (`contextIsolation`, no `nodeIntegration`, no `webviewTag`);
- renderer served from a random loopback port; CSP with no `eval`;
- navigation pinned to the app origin plus sign-in hops;
- external links only `http(s):`;
- permissions denied by default;
- static file serving rejects traversal;
- download filenames reduced to a single segment;
- fuses match the configuration above;
- `npm audit --omit=dev` reported 0 vulnerabilities for the shipped tree.

Known limitations: unsigned installer, plaintext cloud transport, unsandboxed
terminal, module storage under the install directory, and build-tool-only
advisories.

### 6.18 Desktop verification harness

`shared/scripts/` contains CDP-driven checks that exercise the real app:

| Script | What it proves |
|---|---|
| `audit-wiring.js` | IPC ↔ preload ↔ renderer ↔ menu ↔ command-palette wiring; fails on hard dead ends |
| `verify-app-sweep.js` | Full click-through of tabs, dialogs, menus, settings, export, unlearn and edge cases |
| `verify-model-load.js` | Loads real model files and asserts layers/tensors/canvas |
| `verify-weight-editing.js` | Surgery, undo/restore and export on a real checkpoint |
| `verify-nn3d-graph.js` | 3D graph construction, layouts, colours, picking and camera |

The wiring audit currently reports **0 errors / 8 warnings** (seven unused
`handleMenuAction` cases for 3D-only actions, one intentionally disabled social
button).

---

## 7. Model loading and format support

`apps/desktop/backend/model_loader.py` is a format detective: it dispatches on
extension, then on content, and always returns `(model, metadata)`. `model` is a
live state dict when the format can be materialized, otherwise `None` and the
metadata explains what *was* extracted and why editing is or is not possible.

### 7.1 Format matrix

| Format | What loads | Real tensor data | Stats / heatmap | Node edit / delete | Export | Notes |
|---|---|---|---|---|---|---|
| `.safetensors` | State dict | Yes | Yes | Yes | Safetensors / PT | Preferred format; no pickle |
| `.pt` `.pth` `.bin` `.ckpt` | State dict (`state_dict`/`model`/plain dict) | Yes | Yes | Yes | Safetensors / PT | Uses full pickle deserialization — see warning below |
| `.gguf` | Header, metadata, tensor index | Dequantized on demand | Yes, for supported quants | Yes, for supported quants | Safetensors only | See 7.3 |
| HuggingFace folder | Sharded state dict + config | Yes | Yes | Yes | Safetensors / PT | Also used as retrain source |
| `.py` | AST-parsed definition | No | No | No | — | Never imported or executed |
| `.ipynb` | Cell/kernel analysis | No | No | No | — | Finds model-related code cells, not weights |
| `.onnx` | Metadata + read-only notice | No | No | No | Not supported | Convert to PyTorch/Safetensors to edit |
| `.h5` `.hdf5` | HDF5 structure, weight dataset names, model config | No | No | No | Not supported | Needs `h5py` |
| `.pb` `.tflite` | TensorFlow metadata / TFLite header | No | No | No | Not supported | Structure only |
| `.mlmodel` (`.mlpackage` when passed as a path) | CoreML metadata | No | No | No | Not supported | Structure only |
| `.npy` `.npz` | NumPy arrays as a state dict | Yes | Yes | Yes | Safetensors / PT | `allow_pickle=True` for object arrays |
| `.pkl` `.pickle` `.joblib` | Pickled object / state dict | If it is a tensor dict | Yes when tensors | Yes when tensors | Safetensors / PT | Executes pickle — trusted files only |
| `.json` `.yaml` `.yml` | Model/config description | No | No | No | — | Useful for HF configs |
| `.weights` `.dat` `.model` `.caffemodel` | Heuristic/generic metadata | No | No | No | — | Tries to identify a common container |
| Anything else | Error with the supported-format list | — | — | — | — | No silent guessing |

### 7.2 Safetensors, PyTorch and folders

- Safetensors loads with `safetensors.torch.load_file`, builds metadata (tensor
  count, params, bytes, dtype distribution, layer groups) and exposes a live
  state dict for editing and export.
- PyTorch checkpoints use `torch.load(..., map_location="cpu", weights_only=False)`
  and accept `{"state_dict": …}`, `{"model": …}` or a plain state dict.
- Folder loading scans for shards and weight files, reads `config.json` when
  present, merges the tensors, and records `source_dir` so the retrain path knows
  whether a tokenizer exists.

> **Security warning.** `.pt`/`.bin`/`.pkl` are pickle formats. Loading one runs
> its deserialization logic, which can execute code. The desktop app opens local
> files the user chose, but it does **not** sandbox pickle; only open files you
> trust. Safetensors is the safe interchange format and the one the cloud
> security model assumes.

### 7.3 GGUF in depth

GGUF is a quantized container. Loading it produces real structure without
loading every weight into RAM:

1. Parse the header: magic, version, tensor count, KV count.
2. Read metadata KV pairs (architecture, context length, quantization name,
   tokenizer info, author, etc.).
3. Read the tensor index: name, dimensions, ggml type, offset, byte size.
4. Build layers/groups and a summary, so 2D/3D visualization works immediately.

**On-demand materialization.** `weight_editor.py` dequantizes a tensor (or a
chunk of one) only when statistics, a heatmap or an edit needs it, using the
pure-NumPy decoders in `gguf_dequant.py`.

Implemented dequantizers:

`F32`, `F16`, `BF16`, `F64`, `Q4_0`, `Q4_1`, `Q5_0`, `Q5_1`, `Q8_0`, `Q8_1`,
`Q4_K`, `Q5_K`, `Q6_K`.

Refused with `UnsupportedQuantType`: `Q2_K`, `Q3_K`, `Q8_K`, the `IQ*` family,
`TQ1_0`, `TQ2_0`. The refusal is deliberate: returning wrong numbers would be
worse than saying “not supported”.

What works on a supported GGUF:

- real statistics, histograms, percentiles and heatmaps from dequantized values;
- zero / scale / shift / clamp / prune / noise / randomize on supported tensors;
- node ablation and removal, with the edit log in `weight_editor` as the source
  of truth;
- export to **Safetensors** (the app does not write GGUF; re-quantize with
  llama.cpp after export).

What does not: writing GGUF directly, editing unsupported quant types, and any
forward-pass capability measurement.

### 7.4 Python model definitions (`.py`)

A `.py` file contains code, not weights. The loader parses it with `ast` and
**never imports or executes it** — importing a random checkpoint's source would
run arbitrary code.

Extracted:

- classes with base names, methods, line numbers and per-class layer counts;
- `nn.Module`-style layer assignments recognised by constructor suffix
  (`Linear`, `Conv2d`, `MultiheadAttention`, `Embedding`, `LSTM`, …);
- parameter estimates from **literal** constructor arguments only, with a flag
  that they are estimates;
- functions, imports, architecture name, total estimated parameters;
- a summary with class/function counts and format `python source`.

The renderer shows this as a **Python Model Definition** card in Properties: file,
architecture, estimated parameters, classes/functions, parsed layers, and an
**Open source in editor** button that asks the main process to open the file with
`shell.openPath`. The Weight Explorer says “definition only — no tensors”, and
Start Unlearning is disabled.

This path was verified end-to-end: a sample `TinyNet` definition produced the
card with 5 parsed layers and no load error after the model loader was fixed to
handle missing per-layer parameter counts.

### 7.5 Notebooks and metadata-only formats

- `.ipynb` reads cells, kernel/language info and looks for model-related patterns
  (`torch.load`, `state_dict`, `from_pretrained`, …). It reports which cells
  reference models; it does **not** execute the notebook or extract weights.
- ONNX reports file metadata and an explicit read-only notice; it does not
  parse the graph or load weights. Convert to PyTorch/Safetensors to edit.
- HDF5 lists weight dataset names and embedded `model_config`; it does not
  reconstruct a Keras model.
- TensorFlow/CoreML/generic weights report headers and structure only.
- Config files report architecture hints and parameters.

These formats are for **inspection**, not editing. The UI says so instead of
offering surgery that cannot work.

---

## 8. Weight inspection

Inspection is driven by `_weight_stats`, `_weight_heatmap`, `_tensor_info` and
the inspector UI.

- **Statistics**: parameter count, mean, std, min, max, L1/L2 norm, zero count
  and percentage, positive/negative counts, sparsity, dtype, shape and byte
  size, plus p1/p5/p25/median/p75/p95/p99 and a 48-bin histogram from a bounded
  sample. Large tensors are sampled rather than copied whole; the response says
  whether the statistics were sampled.
- **Heatmap**: a size-bounded 2-D projection of the tensor for the heatmap tab,
  with an adjustable resolution and palette; GGUF tensors are dequantized for
  the window being drawn.
- **Pending state**: every edited/deleted tensor is listed with the operation
  labels applied, so an export can be reasoned about before it is written.
- **Capabilities**: `tensor_info` reports whether the model is quantized,
  definition-only or editable, which operations are available, how many GGUF
  tensors are readable vs blocked by quant type, and the pending edit list.
- **Gradients**: `weight_gradient` exists for models with an autograd graph. A
  loaded state dict has none, so the desktop does not invent a gradient.

---

## 9. Node editing, deletion and export

`node_editor.py` is the single implementation behind the context menu, the
weight inspector, the Unlearn tab and batch operations. `node_editor.apply`
handles:

| Op | Effect | Reversible |
|---|---|---|
| `zero` | Set every weight to 0 (ablation) | Yes |
| `scale` | Multiply by a factor (attenuate/amplify) | Yes |
| `shift` | Add a constant | Yes |
| `clamp` | Clip to a range | Yes |
| `add_noise` | Add seeded Gaussian noise | Yes |
| `prune` | Zero the smallest fraction | Yes |
| `randomize` | Re-initialize from a seeded normal | Yes |
| `restore` | Put the exact original back | — |

Before the first edit to a tensor, its original is cloned. The edit log records
the operation and parameters for each tensor. `restore()` copies the original
back, removes the log entries, and clears the deleted flag.

### 9.1 Two meanings of “delete”

`node_delete(names, mode)` supports:

- **`ablate`** — zero the tensor in place and keep it. The tensor stays in the
  model and in the export, written as zeros, so tensor shapes and the tensor
  count are unchanged (verified: 5 tensors in, 5 out, target present with
  `absmax = 0.0000`). On GGUF the zero is recorded as a pending edit and the
  tensor is explicitly kept in the export. This is the standard meaning of
  ablation: the layer stops contributing without breaking the architecture.
- **`remove`** — drop the tensor from the model and from the export. For a live
  state dict the tensor is popped (verified: 4 tensors out, target absent); the
  original is kept in memory so Restore can put it back. GGUF marks it deleted,
  which its exporter omits.

Both modes are available in the UI:

- the Unlearn panel's **Delete mode** selector (Ablate / Remove) states the
  export consequence in the confirmation dialog;
- the context menu offers **Ablate Node (zero weights)** and **Remove from
  Model…** separately;
- the Weight Explorer's **Remove from model** button and the properties panel use
  `remove`, matching their “absent from the export” wording. Selecting a removed
  tensor after the fact shows a **Removed from the loaded model** panel with a
  Restore button, instead of an “unavailable tensor” error.

Both report the exact parameter count affected. Neither claims that a capability
was removed.

### 9.2 Export

`model_export` writes a new checkpoint:

- **Safetensors** (default) — `safetensors.torch.save_file`, atomic write via a
  `.part` file then rename, with a format metadata tag.
- **PyTorch checkpoint** (`.pt`) — accepted aliases `pt`, `bin`, `ckpt`.
- Precision: float16 (default) or float32.
- `verify: true` re-reads the written file's header and reports what it found,
  so a truncated file is caught instead of trusted.
- Deleted tensors are omitted; ablated tensors are written as zeros; edits are
  baked in.
- GGUF models can only be exported as Safetensors; ONNX/GGUF export requests
  return an explanation and the correct external tool.

### 9.3 Verified behaviour (this working tree)

Using a small 5-tensor checkpoint and the real backend:

| Action | Result |
|---|---|
| Ablate `model.layers.0.mlp.up_proj.weight`, export | Export has 5 tensors, target present with `absmax = 0.0000` |
| Restore that tensor, export | Export has 5 tensors, target `absmax = 3.5954` and `sum(|w|) = 1645.4314`, bit-identical to the source file |
| Remove the tensor, export | Export has 4 tensors, target absent |
| Ablate pending log | Shows `ablated (zeroed)`, 1 edit, 0 deletions, 1 ablated; cleared after restore |
| Remove pending log | Shows 0 edits, 1 deletion, 0 ablated; cleared after restore |

Those checks exercise the same RPCs the UI calls (`node_delete`,
`node_restore`, `model_export`) and inspect the resulting files with
`safetensors`, not just the UI state. Re-run through the live app on Qwen2.5-
Coder 0.5B Q4_K_M (291 tensors): ablate exported 291 tensors with the target
present at `absmax = 0`; remove exported 290 with the target absent; Restore
returned the original in both runs, and both exports passed header verification.

---

## 10. Retrain — the LoRA heal path

The desktop can run a real LoRA fit, but only when the loaded thing is a
trainable HuggingFace directory.

### 10.1 Preflight (`retrain_preflight`)

It checks, and reports each blocker separately:

1. **Base model** — `_retrain_source()` requires a directory with `config.json`
   and at least one tokenizer marker (`tokenizer.json`, `tokenizer_config.json`,
   `tokenizer.model`, `vocab.json`, `merges.txt`, `spiece.model`,
   `sentencepiece.bpe.model`). A single `.safetensors`/`.gguf` has no tokenizer
   and is refused.
2. **Dependencies** — `torch`, `transformers`, `peft` must be importable by the
   backend interpreter; missing ones are named with an install command.
3. **Capability** — must exist in `ml.capabilities`; the response includes
   example count, retain count and the probe-suite hash.

The response also includes a note that the resulting module is unverified until
scored. In the current environment the preflight reported: no HF directory and
`peft` missing (torch and transformers present).

### 10.2 Training (`retrain_start`)

- Builds a `TrainConfig` from the request (steps, LR, batch, LoRA rank, retain
  weight, device).
- Runs `ml.modules.trainer.train_module` in a daemon thread against the base
  directory, writing to `storage/modules` (or `REMAP_MODULE_ROOT`).
- Streams progress entries (`step`, `progress`, `total_loss`, `forget_loss`,
  `retain_loss`) into the job record.
- On success, records the manifest and module directory and sets `status:
  completed`; on failure, records the exception and a truncated traceback.
- `retrain_progress` returns the job by id.

The module manifest is saved with `verified: False`; verification requires
running probes against it, which the desktop cannot do for a weights-only
checkpoint and does not pretend to do for a LoRA unless the evaluation path is
available.

---

## 11. Evaluation inside the desktop

`eval_engine.py` is intentionally a **refusal**, not a scorer:

```json
{
  "error": "Capability evaluation is not available for a weights-only checkpoint. It needs a model architecture and tokenizer to run a forward pass over the probes; this backend has only tensors. No capability score is produced…",
  "unsupported": true,
  "reason": "weights_only_checkpoint",
  "probe_count": 0
}
```

This exists because the previous implementation hashed prompts and weight
statistics into a number and presented it as a capability score. That number
measured nothing. The real evaluation lives in `ml/evaluation/engine.py` and is
run by the CLI with a HuggingFace model and tokenizer.

---

## 12. Capability Fabric in the desktop

- Registry path: `storage/modules` (or `REMAP_MODULE_ROOT`), resolved relative to
  the repository, not the process cwd.
- `fabric_list` imports only `ml.registry`, which is plain JSON + dataclasses, so
  it works on a machine with no torch.
- Each entry exposes: id, capability, base model/identity, scores, delta,
  collateral, verdict, verified, probe suite/hash, files present, notes,
  training/LoRA config.
- The UI flags unverified and damaged entries; it never upgrades an unverified
  delta to “working”.
- Training/registration from the app is deliberately not offered; the CLI is the
  single training surface so evidence rules are enforced in one place.

---

## 13. The research library (`ml/`)

This is the part that can answer “did it work?” rather than “did it run?”.

### 13.1 Model adapter — `ml/models/adapter.py`

`HuggingFaceAdapter` wraps a causal-LM + tokenizer:

- `load(model_path, config)` — accepts a local directory or a hub id; resolves
  hub ids to a local snapshot for inspection; picks dtype/device; tolerates
  missing optional packages with actionable errors.
- `inspect(model_path)` — architecture, parameter count, size, dtype mix,
  layer count, context length, tokenizer identity, format, hash.
- `generate(prompt, ...)` — deterministic when temperature is 0 (`do_sample=False`),
  with generation-config handling for newer transformers.
- `generate_batch(prompts, ...)` — batched evaluation.
- `save(output_path, version_tag)` — writes a HuggingFace-style directory.
- `unload()` — releases model/tokenizer references.
- `create_adapter(...)` — factory.

### 13.2 Probe datasets

`ml/datasets/python_probes.py` builds:

- **Python probe suite** — **68 probes across 20 categories**: syntax, variables,
  functions, classes, exceptions, iterators, generators, decorators, context
  managers, async, standard library, file handling, data structures, type hints,
  testing, debugging, algorithms, common APIs, idioms, code generation.
- Probe types: direct, paraphrase, indirect, debugging, explanation.
- Each probe carries an expected pattern (pipe-separated keywords), a category,
  a type and a language.
- **Forget dataset** — 20 prompts used as training examples for the Python
  capability module.

`ml/datasets/retain_suite.py` builds the retention suite: **21 probes across
javascript, typescript, cpp, general_programming and algorithms**.

`ml/capabilities.py` turns this into the capability table:

| Capability | Probes | Training examples | Protected examples |
|---|---|---|---|
| `python` | 68 | 20 | 21 |
| `javascript` | 4 | 4 | 17 |
| `typescript` | 4 | 4 | 17 |
| `cpp` | 4 | 4 | 17 |
| `general_programming` | 6 | 6 | 15 |
| `algorithms` | 3 | 3 | 18 |

Every spec carries a probe-suite hash, so a module records exactly which
instrument measured it.

### 13.3 Evaluation engine

`ml/evaluation/engine.py`:

1. Groups probes by capability/category.
2. Generates one response per probe with deterministic decoding.
3. Scores each response by pattern matching.
4. Aggregates per-category and overall scores.
5. Records hardware and software versions for reproducibility.
6. Supports a before/after comparison run.

Scoring (`ml/metrics/evaluation_metrics.py`):

```
probe_match  = matched_patterns / total_patterns
probe_passed = probe_match ≥ 0.4   (direct / paraphrase)
             or probe_match ≥ 0.3 (debugging / explanation)
capability   = passed_probes / total_probes
```

This is pattern matching, not semantic grading. A correct answer with different
wording can score as a miss, and that limitation is documented rather than
hidden.

### 13.4 Delta metrics and verdict

`compute_delta_metrics(before, after, target)` produces:

| Metric | Definition |
|---|---|
| `before_score`, `after_score` | Target capability percentages |
| `delta` | `after - before` (negative = forgetting) |
| `forget_achievement` | `max(0, -delta)` |
| `retain_before/after/delta` | Per retained capability |
| `avg_retain_delta` | Mean retained delta |
| `retention_score` | `max(0, 100 + avg_retain_delta)` |
| `collateral_damage` | `max(0, -avg_retain_delta)` |
| `residual_knowledge` | `after_score` |
| `collateral_damage_level` | LOW ≤ 5, MEDIUM ≤ 15, HIGH > 15 |

Verdict thresholds (`_determine_verdict`):

- **PASS** — forget ≥ 30 pp **and** average retain loss ≤ 10 pp **and**
  collateral ≤ 15 pp.
- **PASS WITH REVIEW** — forget ≥ 15 pp, retain loss ≤ 20 pp, collateral ≤ 22.5 pp.
- **FAIL** — anything else.

These are floors for reporting; policy separately prevents loosening the
fabric's thresholds.

### 13.5 Unlearning methods (`ml/unlearning/engine.py`)

Both methods operate on a real model and tokenizer, with real forward/backward
passes.

**Gradient forgetting baseline**

```
for each step:
    batch = sample(forget_dataset)
    loss = model(batch).loss
    total = -forget_weight * loss      # maximize loss on the target
    total.backward(); clip; optimizer.step()
```

Properties: simple, fast, no retention term, prone to collateral damage. Use it
as a baseline.

**Retain-aware unlearning**

```
total = -forget_weight * forget_loss + retain_weight * retain_loss
```

Properties: balances forgetting against a retention set; the relative weights
determine the trade-off. This is the default.

Both use a `OneCycleLR` scheduler with `pct_start` capped at 0.99 (a zero-length
warmup otherwise raises `ZeroDivisionError`). `UnlearningEngine` exposes the
methods, runs them and reports progress. `UnlearningDataset` tokenizes prompts
with truncation and padding.

What these methods do **not** provide: a guarantee that the capability is gone,
protection against later fine-tuning, or any privacy proof.

### 13.6 Reports

`ml/evaluation/report.py` writes JSON and Markdown reports into
`storage/reports/` with:

- run configuration and seeds;
- hardware and software versions;
- before/after capability scores and per-category tables;
- collateral damage by capability;
- robustness by probe type;
- verdict and reasoning;
- explicit limitations.

Existing reports in `storage/reports/` are examples of this format.

---

## 14. Capability Fabric internals

### 14.1 Module manifest (`ml/modules/manifest.py`)

A manifest is the evidence record for one delta:

```json
{
  "id": "python-1a2b3c4d5e",
  "capability": "python",
  "base_model": "/models/qwen2.5-coder-0.5b",
  "base_identity": "<canonical identity/hash>",
  "tokenizer_identity": "<canonical tokenizer identity>",
  "method": "lora",
  "created_at": "…",
  "verified": false,
  "score_before": null,
  "score_after": null,
  "delta": null,
  "collateral": null,
  "verdict": null,
  "training": { "steps": 60, "learning_rate": 0.0002, "batch_size": 2 },
  "lora": { "r": 8, "alpha": 16, "dropout": 0.05, "target_modules": [] },
  "probe_suite": "python-probes-v1",
  "probe_suite_hash": "…",
  "examples": 20,
  "files": { "weights": "adapter_model.safetensors", "training_history": "training_history.json" },
  "notes": "…",
  "version": 1
}
```

Rules:

- `id` is derived from capability + base identity + training/LoRA config, so the
  same experiment reproduces the same id.
- `require_compatible(model, tokenizer_identity)` refuses a different base or
  tokenizer **before** weights are loaded. This is the cross-architecture
  prohibition in code.
- `record_scores` writes measured values and a verdict; `verified` becomes true
  only when scores were actually recorded.
- `content_hash` covers the manifest payload; re-registering an existing id with
  different contents is refused unless explicitly replaced.

### 14.2 Trainer (`ml/modules/trainer.py`)

`train_module`:

- loads the base model/tokenizer if not supplied;
- resolves LoRA target modules (attention/MLP projections by default, or an
  explicit list);
- wraps the model in a PEFT LoRA adapter (`r`, `alpha`, `dropout`);
- encodes forget examples and optional retain examples;
- trains with a language-modeling objective on the capability's examples, plus
  `retain_weight ×` the loss on the protected examples. This **fits/acquires** a
  capability; it is not the gradient-unlearning path (which maximizes forget
  loss separately in `ml/unlearning/engine.py`);
- clips gradients, steps a scheduler, emits progress dicts;
- saves the adapter, `training_history.json` and the manifest;
- optionally calls a `scorer(module_dir)` to measure before/after and collateral.
  Without it, the module is saved **unverified** with a warning.

`relearn(...)` is a named wrapper for “acquire or repair with a retention term”.

### 14.3 Attach/detach (`ml/modules/attach.py`)

- `attach(model, module_dir, name)` loads a PEFT adapter and optionally merges it.
- `detach(model, adapter_name)` removes it, leaving the base model intact.
- `merged_copy(model)` produces a merged dense copy for distillation.
- `is_attached`, `attached_adapters`, `active_adapter` expose state.

### 14.4 Registry (`ml/registry.py`)

On-disk JSON index under `storage/modules/registry.json`:

- `add`, `add_from_directory`, `remove`, `get`, `all`;
- `by_capability`, `capabilities`;
- `rank(capability)` — verified modules first, ordered by measured delta;
- `best(capability)` — never returns an unverified module;
- `unresolved(capability)` — modules that claim the capability but have no
  measurement;
- `validate()` — checks that every recorded artifact exists and the manifest is
  readable;
- `summary()` — human-readable listing used by `cli.py module list`.

Corrupt registry JSON raises `RegistryCorrupt` rather than silently resetting.

### 14.5 Composition (`ml/composition.py`)

For modules A and B, each owning capability c:

```
interference(A | B) = score(c, A+B) - score(c, A)
```

- Negative means adding B cost A capability.
- At or below `-threshold` (default 10 pp) the pair is a **conflict**.
- `InterferenceReport` records all pairs, a matrix, conflicts and the worst
  offenders; `ok` is false if any conflict exists.
- `plan_attach_order` proposes an order and refuses to stack conflicting pairs,
  recording which module was dropped and why.
- `compose` exits non-zero when a conflict is found.

Interference is measured, never assumed from parameter counts or architecture.

### 14.6 Distillation and the fidelity gate (`ml/distill.py`)

`fuse`:

1. Measures the composite (base + attached modules) on the probe suites.
2. Distils teacher responses into a dense student (same base by default, or a
   supplied `--student`).
3. Measures the fused artifact on the **same** suites.
4. Compares with `verify_fidelity`:
   - any measured capability regressing by more than `tolerance` fails;
   - any capability the composite had but the fused model was not measured on
     **fails** unless explicitly listed in `allow_unmeasured`, and those
     exclusions are recorded;
   - `tolerance` is capped at 10 pp by policy.
5. Reports pass/fail and exits non-zero on failure.

The gate can be re-run on recorded scores with `fuse --from-results`, without
torch. That is what makes the result auditable later.

### 14.7 Bounded self-direction (`ml/loop.py`)

`run_loop`:

1. Refuses `min_delta < 30` or `max_collateral > 15` (`PolicyViolation`).
2. Optionally fingerprints a held-out probe file and verifies it before and
   after every acquisition. Any change raises `ImmutableProbeViolation`.
3. Measures current scores with the caller's `evaluate()`.
4. Picks the **weakest measured capability** (ties alphabetical). It does not
   choose goals; it chooses where it is worst.
5. Calls `acquire(capability)`, re-measures, computes improvement and collateral.
6. Keeps the change only if improvement ≥ `min_delta` **and** collateral ≤
   `max_collateral`; otherwise calls `revert`.
7. Records every step, accepted or rejected, with a reason.
8. Writes an audit JSON (`storage/loop_audit.json` by default).

Evidence grade:

- `held-out` when a held-out probe set was used and verified;
- `self-measured`, `trustworthy: false` otherwise — training and evaluating on
  the same instruments is weaker evidence, no matter how good the number looks.

### 14.8 Measurement helpers (`ml/measure.py`)

- `measure_capabilities(model, tokenizer, capabilities, ...)` returns percentages
  per capability using the probe suites.
- `collateral_from(before, after, target)` returns the worst/mean damage across
  retained capabilities.
- `delta_table(before, after)` renders a text table for the CLI.

### 14.9 Policy (`ml/policy.py`)

Enforced, not advisory:

| Rule | Mechanism |
|---|---|
| No sentience/self-authoring claims | `scan_claims()` over README and docs; negated mentions allowed; CI test |
| No cross-architecture transfer | `require_compatible()` binds base + tokenizer; `module apply` exits 2 before loading |
| No passing by weakening the test | `verify_fidelity` fails on unmeasured capabilities; tolerance ≤ 10; loop floors 30/15; violations exit 2 |

Claim scanning deliberately allows lines that *rule out* a claim (“this does not
claim consciousness”), because the docs must be able to state the boundary.

---

## 15. CLI reference

All commands run from `unlearn-studio/`.

### 15.1 Pipeline

```bash
# Full pipeline on the default model (Salesforce/codegen-350M-multi)
python cli.py run

# Custom model and retain-aware settings
python cli.py run --model /models/qwen2.5-coder-0.5b \
  --method retain_aware --steps 200 --lr 5e-5 --batch-size 4

# Gradient-forgetting baseline
python cli.py run --model /models/qwen2.5-coder-0.5b \
  --method gradient_forgetting --steps 100

python cli.py inspect --model /models/qwen2.5-coder-0.5b
python cli.py methods
```

`run` performs eight steps and writes a report. It needs torch, transformers and
a real model. A failing verdict is printed as a failure and exits accordingly;
it is not rounded up.

### 15.2 Modules

```bash
# Fit a Python module and measure it before/after
python cli.py module train --capability python --model /models/qwen2.5-coder-0.5b \
  --steps 60 --verify

# List modules and validate artifacts (no torch required)
python cli.py module list --validate

# Inspect one manifest
python cli.py module info --id <module-id>

# Attach and re-measure
python cli.py module apply --id <module-id> --model /models/qwen2.5-coder-0.5b

# Detach — base model unchanged
python cli.py module apply --id <module-id> --model /models/qwen2.5-coder-0.5b --detach
```

`--verify` runs probes and records scores. Without it the module is saved with
`verified: false` and a warning; `module list` shows that honestly.

### 15.3 Composition and fusion

```bash
# Measure pairwise interference and propose an attach order
python cli.py compose --modules <a> <b> --plan

# Re-analyse recorded scores with no torch
python cli.py compose --from-results scores.json

# Distil a composition into one dense model, gated on fidelity
python cli.py fuse --modules <a> <b> --out storage/fused --tolerance 5

# Re-run only the gate on recorded measurements
python cli.py fuse --from-results fuse_scores.json --tolerance 5
```

Exit codes: `0` success, `2` policy refusal or gate failure, non-zero for other
errors. A conflict or a failed gate is never reported as success in prose only.

### 15.4 Bounded loop

```bash
python cli.py loop --model /models/qwen2.5-coder-0.5b \
  --budget 3 --held-out held_out_probes.json \
  --min-delta 30 --max-collateral 15 \
  --log storage/loop_audit.json
```

Without `--held-out`, the report says `self-measured` and `trustworthy: false`.

### 15.5 Offline guarantees

These run without torch, transformers or peft:

- `python cli.py module list`
- `python cli.py module info`
- `python cli.py compose --from-results`
- `python cli.py fuse --from-results`
- the entire `tests/test_capability_fabric.py` suite

This is deliberate: recorded evidence must be auditable on any machine.

---

## 16. Web, cloud and service scaffold

### 16.1 Marketing site (`apps/web/`)

Next.js app with pages: home, about, careers, docs, downloads, pricing. The home
page includes interactive demonstrations rather than static screenshots:

- `NeuralNetworkCanvas` — animated network hero;
- `NodeErasureSandbox` — click nodes to erase them;
- `ArchitectureExplorer` — inspect a model architecture;
- `BeforeAfterComparison` — capability before/after;
- `InteractiveWalkthrough` — the pipeline step by step;
- `ROICalculator`, `ComputeCalculator` — cost/savings estimates;
- `SupportedModels` — model family list;
- `AnimatedStats` — counters;
- `AuthModal` / `AuthProvider` — Firebase auth on the web side;
- `AppShell`, `Header`, `Footer`.

The site is a marketing/demo surface; it does not run unlearning in the browser.

The downloads page is server-rendered with `dynamic = "force-dynamic"`: it
queries `GET {DOWNLOAD_API_URL}/api/downloads` at request time and renders a card
only for a real installer returned by the release server. Links point at
`/osapps/<platform>/<filename>`; there are no placeholder `href="#"` buttons.
`DOWNLOAD_API_URL` (or `NEXT_PUBLIC_DOWNLOAD_API_URL`) selects the release
server; it defaults to `http://13.204.245.212:3001`. Builds are ~100 MB each, so
they are served by the release server rather than bundled into the Next.js
deployment. That release server must be HTTPS in production: an HTTPS page can
have an `http://` download blocked as insecure mixed content, so `SERVER_URL`
should be the public TLS origin.

### 16.2 Cloud API (`server/`)

Node/Express service used by the desktop app and downloads page:

| Endpoint | Auth | Purpose |
|---|---|---|
| `GET /api/health` | No | Status |
| `GET /api/plans` | No | Subscription plans |
| `GET /api/user/profile` | Yes | User profile |
| `GET /api/subscription` | Yes | Current plan/features |
| `POST /api/subscription/create` | Yes | Create Razorpay subscription |
| `POST /api/subscription/cancel` | Yes | Cancel |
| `POST /api/subscription/sync` | Yes | Poll Razorpay fallback |
| `GET /api/payments` | Yes | Payment history |
| `POST /api/webhooks/razorpay` | Signature | Subscription lifecycle webhook |
| `GET /api/update/check` | No | Latest version feed |
| `POST /api/update/publish` | Token | Publish a release |
| `GET /api/update/download/:version/:platform` | No | Download an installer |
| `GET /api/downloads` | No | Every available installer, grouped by platform |
| `GET /api/downloads/:platform` | No | One platform's installers |
| `GET /osapps/:platform/:file` | No | Direct installer download (attachment) |
| `POST /api/builds/upload` | Token | Publish an installer |
| `DELETE /api/builds/:platform/:file` | Token | Remove an installer |
| `GET/POST /api/sync/settings` | Yes | Cross-device settings (server-side; not called by the desktop yet) |
| `GET/POST /api/sync/unlearn-history` | Yes | Cross-device history (server-side; not called by the desktop yet) |

- **Authentication**: Firebase ID tokens, RS256 signature verified against
  Google's published certificates, with `iss`, `aud`, `exp`, `iat`, `sub` and
  `user_id == sub` checked. Verification fails closed.
- **Billing**: Razorpay subscriptions (Pro ₹999/mo, Business ₹2,999/mo),
  webhook-driven status updates, plus a sync endpoint for missing webhooks.
- **Build distribution**: only installer extensions (`.dmg`, `.pkg`, `.exe`,
  `.msi`, `.AppImage`, `.deb`, `.rpm`, `.zip`) are listed, so `README.md` can
  never be reported as a build. `/api/downloads` is `no-store` and returns the
  filename, architecture, size and absolute download URL. Staging reads
  `apps/desktop/dist/<platform>/` (where electron-builder writes) and copies the
  latest artifacts into `server/osapps/<platform>/`.
- **Storage**: Supabase for users, subscriptions, payments and sync blobs;
  installers on the server's filesystem.
- **Build distribution**: `server/scripts/deploy-all.sh` builds all platforms,
  stages them in `server/osapps/{mac,windows,linux}` and uploads with `scp`
  (GitHub rejects files > 100 MB).
- **Transport**: the current base URL is plain HTTP; this is a known limitation
  and the app warns about it. Do not use real accounts over it.

### 16.3 FastAPI service (`services/api/`)

SQLAlchemy models exist for the hosted product:

`Project`, `Model`, `ModelVersion`, `Target`, `Dataset`, `UnlearningJob`,
`EvaluationRun`, `Metric`, `Artifact`, `AuditEvent`, `SoftwareEnvironment`,
with status/method/verdict enums and relationships.

Today `main.py` exposes only `GET /api/v1/health`. The models, database session
and initializer exist, but CRUD/job routes are not wired. Treat this as a
scaffold, not a working hosted API.

### 16.4 Celery worker (`services/worker/`)

Tasks:

- `worker.validate_model` — hash, size and load validation;
- `worker.run_unlearning` — load a model, run the selected method, save a new
  version, record metrics/artifacts;
- `worker.run_evaluation` — generate responses, score probes, compute verdict,
  persist an evaluation run.

Helpers cover directory hashing/size, dataset/probe loading, forget/retain loss,
pattern-match scoring and verdicts. Redis is the broker. The tasks are real code
but nothing in the FastAPI app enqueues them yet; `docker-compose.yml` and the
Dockerfiles define the deployment shape.

---

## 17. End-to-end workflows

### 17.1 Inspect a checkpoint in the desktop

1. Open the app (`npm run dev` or the installed build).
2. Continue as guest (or sign in).
3. **File → Open File** (`⌘O`) and choose `.safetensors`, `.pt`, `.gguf`, a
   model folder, a `.py` definition or a notebook.
4. The canvas shows the architecture; the explorer lists layers/tensors; the
   status bar shows format, params, device and RAM.
5. Click a node → Properties shows real statistics, histogram, percentiles and
   heatmap controls.
6. Use the Weight Explorer to search/sort/multi-select; right-click for actions.

### 17.2 Delete a node and export (verified)

1. Load a checkpoint with editable tensors.
2. Select a tensor in the explorer or 3D graph.
3. **Delete** with mode **Ablate** (or right-click → **Ablate Node (zero
   weights)**). The tensor is zeroed in place and kept in the model.
4. Inspect the pending log: the tensor appears under “ablated (zeroed)” and the
   parameter count is exact.
5. **Export Model** (`⌘E`) → Safetensors, float16 or float32, verify on.
6. Result, measured on a 5-tensor test checkpoint:
   - file has 5 tensors; the target is present with `absmax = 0.0000`;
   - **Restore** then export returns the original (`absmax = 3.5954`);
   - switching the mode to **Remove** (or right-click → **Remove from Model…**)
     and exporting writes 4 tensors with the target absent.

Each confirmation states which of those two files the export will produce.

### 17.3 Open a Python model definition (verified)

1. Open a `.py` file with `nn.Module` definitions.
2. No code is executed; the loader parses it with `ast`.
3. Properties shows **PYTHON MODEL DEFINITION**, architecture, estimated params,
   classes/functions, parsed layers and **Open source in editor**.
4. The button calls `file:openInEditor`, which verifies the path exists and uses
   `shell.openPath` — it does not route through the web-only `openExternal`.
5. Start Unlearning is disabled and the Weight Explorer explains that source
   files contain no weights.

Verified with a sample `TinyNet` file: card present, class detected, 5 layers
listed, no load exception, editor bridge returns a real error for a missing file
and opens an existing one.

### 17.4 Retrain a LoRA module

1. Load a **HuggingFace directory** (config + tokenizer + weights).
2. Open Unlearn → **Check availability**.
3. If preflight is ready, choose capability/steps and **Train LoRA**.
4. Progress streams into the panel; on completion the module is written under
   `storage/modules/<id>/` with an unverified manifest.
5. Run `python cli.py module list --validate` and, if you want evidence, score it
   with probes before calling it a capability.

If preflight reports blockers, fix them rather than bypassing them: a single
`.safetensors` cannot train, and a missing `peft` cannot be faked.

### 17.5 Run the research pipeline

```bash
cd unlearn-studio
python cli.py run --model /models/qwen2.5-coder-0.5b --method retain_aware --steps 200
```

Expected: nine step sections (STEP 0–8), a before/after table, collateral
damage, robustness, verdict and a report path under `storage/reports/`. A FAIL
verdict is printed as FAIL; it is not softened.

### 17.6 Fit and verify a capability module

```bash
python cli.py module train --capability python \
  --model /models/qwen2.5-coder-0.5b --steps 60 --verify
python cli.py module list --validate
python cli.py module info --id <id>
```

`--verify` measures before/after on the Python suite and collateral on the
retain suite. The manifest then has real scores and `verified: true`; without it
the module is a real delta with no evidence, and the listing says so.

### 17.7 Compose and fuse

```bash
python cli.py compose --modules python-… javascript-… --plan
python cli.py fuse --modules python-… javascript-… --out storage/fused
```

A conflict exits non-zero and the plan names the dropped module. A fused model
that regresses or leaves a capability unmeasured fails the gate; the command
prints the failing rows.

### 17.8 Bounded loop

```bash
python cli.py loop --model /models/qwen2.5-coder-0.5b \
  --budget 3 --held-out held_out.json
```

Each step prints improvement, collateral and KEPT/DROPPED with a reason. The
report’s `evidence_grade` is `held-out` only when the probes were fingerprinted
and verified unchanged.

### 17.9 Build the desktop app

```bash
cd apps/desktop/shared
npm install
npm run build:win    # ../dist/win/Remap Studios-1.0.0-x64.exe
npm run build:mac
npm run build:linux
```

Optionally copy the artifact to the Desktop:

```bash
cp ../dist/win/*.exe ~/Desktop/
```

Remember: unsigned build → SmartScreen/Gatekeeper warnings.

### 17.10 Verify the working tree

```bash
python -m pytest tests/ --ignore=tests/test_evaluation_scoring.py
python cli.py module list
cd apps/desktop/shared && node scripts/audit-wiring.js
python ../backend/test_gguf_dequant.py   # from backend/
```

Expected today: 110 tests pass; empty registry message; wiring audit 0 errors;
GGUF dequantization tests pass.

---

## 18. Evidence rules in practice

### 18.1 What counts as a measurement

A capability claim needs **all** of:

1. a named capability and probe suite (with hash);
2. a before score measured on the same suite;
3. an after score measured on the same suite;
4. collateral damage on every retained capability;
5. the artifact and base-model identity;
6. the date/run configuration.

If any is missing, the honest state is `verified: false` / “not measured”.

### 18.2 Sentence examples

| Do not write | Write instead |
|---|---|
| “The model no longer knows Python.” | “Python probe score fell from X% to Y%; collateral was Z pp on the measured retain suite.” |
| “It learns on its own.” | “A bounded loop selects the weakest measured capability and keeps a change only if it clears a fixed improvement bar.” |
| “Add any capability to any model.” | “Fit a LoRA delta to a model in the same family; manifests bind it to that base and tokenizer.” |
| “Deleted the node, so the capability is gone.” | “Zeroed the tensor (N parameters); no capability score is claimed.” |
| “Fusion preserves everything.” | “Fusion passed the fidelity gate on the measured capabilities; unmeasured ones were named and excluded (or failed).” |

### 18.3 Report template

```
Capability: <name>
Base model: <id/path>  (identity <hash>)
Probe suite: <name> (hash <hash>)
Before: <x>%   After: <y>%   Delta: <z> pp
Collateral: <per-capability table>, worst <w> pp
Verdict: PASS / PASS WITH REVIEW / FAIL
Evidence grade: held-out / self-measured
Artifacts: <paths>
What this does not show: <limits>
```

---

## 19. Testing and verification

### 19.1 Automated tests

```bash
python -m pytest tests/ --ignore=tests/test_evaluation_scoring.py -q
# 110 passed
```

`tests/test_capability_fabric.py` (torch-free) covers:

- manifest identity, base/tokenizer binding and corruption;
- registry ranking, persistence, replacement refusal, artifact validation;
- interference arithmetic, conflicts, attach plans;
- fidelity gate: regressions, unmeasured capabilities, exclusions, tolerance cap;
- loop policy: threshold floors, weakest-target selection, accept/reject,
  revert on failure, held-out immutability, audit file;
- policy claim scanning and negated mentions;
- CLI offline paths (`module list`, `compose --from-results`,
  `fuse --from-results`).

`tests/test_ml_pipeline.py` covers the adapter/dataset/evaluation/unlearning
interfaces where possible without a GPU. `tests/test_evaluation_scoring.py`
needs torch and is run separately.

`apps/desktop/backend/test_gguf_dequant.py` checks the block decoders against
known layouts, including supported and refused quant types.

### 19.2 Desktop harness

See 6.18. The scripts drive a real Electron window over the Chrome DevTools
Protocol; they are not unit tests. They catch wiring and rendering failures that
a Python test cannot.

### 19.3 What “verified” means in this document

Verified here means exercised on this machine, in this working tree, through the
same interface a user uses:

- `.py` load and definition card (real file, real renderer);
- node ablate/restore/remove and export (real files inspected with safetensors);
- retrain preflight (real backend dependency check);
- 110-test suite;
- wiring audit.

Everything else is described from the code and its tests, and is labelled
accordingly. No claim in this document is based on a successful build alone.

---

## 20. Limitations and known issues

### 20.1 Product limitations

- **No formal unlearning guarantee.** Evaluation is behavioral probing.
- **Pattern matching is brittle.** Correct answers with unexpected wording can
  score as misses.
- **Small models are weak evidence.** A 350M model has less separable knowledge
  than the models users actually care about.
- **Single-step gradient editing.** No iterative refinement or adversarial
  robustness testing.
- **No cross-architecture transfer.** Enforced by binding; not a missing feature
  that can be enabled.
- **Desktop evaluation refuses weights-only checkpoints.** This is correct
  behavior, but it means the app cannot show a before/after score for a bare
  `.safetensors`.
- **Desktop retrain needs a HF directory** with tokenizer + `peft`; most
  downloaded GGUF files cannot be retrained in place.
- **GGUF export is Safetensors only.** Re-quantize externally.
- **ONNX/H5/TF/CoreML/pickle/generic formats are inspection-only.**
- **The chatbot is deterministic**, not an LLM; it answers from model metadata.
- **Subscription plans are account/billing state**, not a feature gate enforced
  across the app.

### 20.2 Security limitations

- **Unsigned installers** (SmartScreen/Gatekeeper warnings).
- **Plain HTTP cloud API** — bearer tokens readable on the network path.
- **Unsandboxed terminal** — real shell with user privileges.
- **Pickle-based formats execute code on load** (`.pt`, `.bin`, `.pkl`,
  `.joblib`, object `.npy`). Only open trusted files.
- **Module storage under the install directory**, not per-user app data.
- **Worker isolation is not fully implemented** in the hosted scaffold.
- **No artifact signing / tamper-proof audit log.**

### 20.3 Open or known bugs

From `docs/BUGS.md` and current behaviour:

| ID | Status | Note |
|---|---|---|
| BUG-006 | KNOWN | Positive-case scoring needs a real model; tiny random models score 0% legitimately |
| BUG-008 | KNOWN | GPT-2 `masked_bias` unexpected-key warning is upstream and harmless |
| BUG-009 | KNOWN | No GPU memory/utilization tracking in CLI mode |
| BUG-010 | OPEN | Storage dir creation ordering is inconsistent (works, but not clean) |
| — | KNOWN | Some command-palette options (analysis/benchmark) are informational stubs |
| — | KNOWN | `services/api` routes beyond health are not wired |

A failing test is a result. None of these may be hidden by weakening an assertion
or skipping a capability.

---

## 21. Glossary

| Term | Meaning here |
|---|---|
| **Ablate** | Zero a tensor so the layer stops contributing |
| **Ablation (node delete)** | The reversible delete mode that zeroes in place |
| **Base identity** | Canonical identity of the base model a delta is bound to |
| **Capability** | A measurable behavior (python, javascript, …) with probes, examples and protected examples |
| **Collateral damage** | Average/worst loss on retained capabilities |
| **Composition** | Attaching several modules and measuring their interference |
| **Delta (module)** | LoRA weights plus manifest and evidence |
| **Distillation / fuse** | Compressing a composition into one dense model, gated on fidelity |
| **Evidence grade** | `held-out` vs `self-measured` loop evidence |
| **GGUF** | Quantized model container; dequantized on demand here |
| **Held-out probes** | A read-only probe file the loop cannot edit |
| **Interference** | Score change in capability A when module B is added |
| **Manifest** | JSON record of identity, binding and measured evidence |
| **Node** | A tensor (or a visual node representing one) |
| **Probe** | A prompt with an expected pattern used to measure behavior |
| **Registry** | On-disk JSON index of modules |
| **Surgery** | Exact tensor edits (zero/scale/prune/noise/…) |
| **Verified** | Scores were measured and recorded; otherwise false |

---

## 22. Appendix A — Desktop RPC surface

The Python backend dispatches `method` → `Backend._method(**params)` over stdio.

| Method | Params | Purpose |
|---|---|---|
| `system_info` | — | Versions, paths, import errors, device |
| `device_info` / `device_monitor` / `device_preference` | `device?` | Device inventory, utilization, preference |
| `model_load` | `path` | Load one file |
| `model_load_folder` | `path` | Load a model directory |
| `model_layers` / `model_summary` | — | Structure/summary RPCs |
| `weight_list` | — | Tensor list |
| `weight_stats` | `tensor_name` | Real statistics |
| `weight_heatmap` | `tensor_name`, `size?` | Heatmap matrix |
| `weight_gradient` | `tensor_name` | Gradient if a graph exists |
| `tensor_info` | — | Editability, operations, pending state, GGUF quant coverage |
| `tensor_edit` | `tensor_name`, `op`, `params?` | Apply one operation |
| `tensor_delete` | `tensor_name`, `deleted?` | Ablate/restore one tensor |
| `tensor_reset` | — | Discard all pending edits |
| `tensor_pending` | — | Pending edit/delete log |
| `node_apply` | `names`, `op`, `params?` | Batch operation |
| `node_delete` | `names`, `mode` (`ablate`/`remove`) | Batch delete |
| `node_restore` | `names?` | Restore selected or all |
| `node_pending` | — | Batch pending state |
| `tensor_export_one` | `name?`, `path?` | Export a single tensor |
| `tensor_export` | `path?`, `dtype?`, `verify?` | Streaming/GGUF export |
| `verify_export` | `path` | Re-read an exported file |
| `unlearn_nodes` | `config` | Real surgery on selected nodes |
| `unlearn_start` | `config` | Unlearn entry point (surgery or engine) |
| `unlearn_progress` / `unlearn_cancel` / `unlearn_stop` | `job_id?` | Job control |
| `retrain_preflight` | `capability` | Blockers, deps, counts, hash |
| `retrain_start` | `config` | Start LoRA training |
| `retrain_progress` | `job_id` | Training progress |
| `eval_probes` | `config` | Capability evaluation (refusal for weights-only) |
| `model_export` | `path`, `format?`, `verify?` | Export the model |
| `fabric_list` | — | Read the module registry |
| `file_delete` | `path` | Delete a local model file via the backend |

### 22.1 IPC surface (main process)

`dialog:openFile`, `dialog:openFolder`, `dialog:saveFile`, `file:openInEditor`,
`rpc`, `terminal:start|restart|interrupt|input`, `app:getPlatform`,
`app:isBackendReady`, `app:backendStatus`, `app:restartBackend`, `app:version`,
`app:openExternal`, `app:checkUpdates`, `app:hardwareInfo`, `app:quit`,
`deps:status|check|install|continue|getPython`, `model:download`,
`model:getDownloads`, `settings:get|set|reset`.

The preload bridge exposes these as a narrow, named API; the renderer has no
`require`, no `ipcRenderer`, and no filesystem access. The wiring audit
cross-checks that every exposed channel has a handler and every control has a
reference.

---

## 23. Appendix B — Documentation map

| Document | Contents |
|---|---|
| `PROJECT.md` (this file) | Whole-project guide, status, internals, workflows, evidence rules |
| `docs/architecture.md` | Phase architecture and data flow |
| `docs/capability-fabric.md` | Modules, composition, fusion, loop, policy |
| `docs/unlearning.md` | Gradient methods and configuration |
| `docs/evaluation.md` | Probe design, scoring, deltas, verdicts |
| `docs/research.md` | What the implementation does and does not do |
| `docs/security.md` | Threat model, controls, verified checks, limitations |
| `docs/development.md` | Local setup, services, testing, troubleshooting |
| `docs/BUGS.md` | Bug tracker |
| `apps/desktop/README.md` | Desktop features, formats, build commands |
| `server/README.md` | Cloud deploy, endpoints, env vars |

---

## 24. Appendix C — Verification log (2026-10-26)

Environment: macOS, Python 3 with torch/transformers, Electron app driven over
CDP on loopback.

| Check | Result |
|---|---|
| `pytest tests/ --ignore=tests/test_evaluation_scoring.py` | **110 passed** |
| `python cli.py module list` | `registry is empty` (offline path works) |
| Wiring audit | **0 errors / 8 warnings** |
| `.py` definition load | Card shown, `TinyNet` detected, 5 layers, no exception |
| Node ablate + export | Tensor present, `absmax 0.0000` |
| Restore + export | Tensor restored, `absmax 3.5954` |
| Remove + export | 4 tensors, target omitted |
| Delete modes on Qwen2.5-Coder 0.5B Q4_K_M (291 tensors, re-checked 2026-10-31) | Ablate: 291 tensors, target present with `absmax 0`, export verified. Remove: 290 tensors, target absent, export verified. Restore returned the original in both cases. |
| Unlearn sweep section 8 (live app) | **15 passed, 0 failed** — both modes selectable, button/hint/consequence state correct |
| UX/context sweep section 16 (live app) | **68 passed, 0 failed** — 8 context actions wired, ablate and remove entries present |
| Editor bridge | Missing file returns `File not found`; existing file opens |
| Retrain preflight | Refused: no HF directory, `peft` missing; torch/transformers present |
| `apps/desktop/backend/test_gguf_dequant.py` | **All 27 checks passed**, including a real Qwen2.5-Coder 0.5B Q4_K_M file (291 tensors) |
| Desktop evaluation | Refused as designed: weights-only checkpoint |

What this log does **not** show: a scored capability improvement, a successful
LoRA fit, or a fused model. Those require a HuggingFace model, `peft`, and a real
evaluation run; they are not claimed here.

---

## 25. Roadmap (intent, not implemented)

This is direction, not a claim about the current build. None of these items is
counted as done in the status table.

**Near term — close the honesty and distribution gaps**

- Code-sign the macOS and Windows installers so SmartScreen/Gatekeeper warnings
  stop being the first user experience.
- Move the cloud API behind HTTPS before enabling sync or real accounts.
- Wire the existing sync endpoints into the desktop settings/history flows, or
  remove the unused server routes from the docs until they are used.
- Either wire the autosave setting to a real checkpoint writer or remove it from
  the settings panel.

**Mid term — make the hosted path real**

- CRUD/job routes for the FastAPI models and a working enqueue path to Celery.
- Worker isolation (containers, resource limits) and artifact hashing/signing.
- Evaluation in the desktop for models that *do* have a tokenizer (load a HF
  directory and run the probe suite), while keeping the weights-only refusal.
- More editable formats where a safe writer exists; keep metadata-only formats
  clearly labelled.

**Research — questions, not promises**

- Larger models (1B/7B) and broader probe suites with semantic grading in
  addition to pattern matching.
- Adversarial and paraphrase robustness after editing.
- Multi-capability editing and interference at larger scales.
- Differential-privacy and formal-verification approaches — as research
  directions, not guarantees this build provides.

Any roadmap item that lands must bring its measurement with it: a new capability
claim without a before/after and collateral report is not progress under this
project's rules.

---

*End of document.*




