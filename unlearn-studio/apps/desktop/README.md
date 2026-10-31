# Remap Studios — Desktop App

Cross-platform Electron IDE for AI model visualization and unlearning.

> The complete, status-honest project guide is
> [`docs/PROJECT.md`](../../docs/PROJECT.md).


```
desktop/
├── shared/          # Core Electron app (shared across all platforms)
│   ├── main.js      # Electron main process (IPC, file dialogs, model parsing)
│   ├── preload.js   # Secure context bridge
│   ├── afterPack.js # Build hook: flips Electron fuses on the shipped binary
│   ├── package.json
│   └── renderer/    # Frontend (HTML/CSS/JS — no framework, zero deps)
│       ├── index.html
│       ├── app.js   # All interactivity
│       └── styles/
│           └── main.css
│
├── mac/             # macOS-specific build config
│   ├── electron-builder.json
│   ├── entitlements.mac.plist
│   ├── build/icon.icns
│   └── README.md
│
├── win/             # Windows-specific build config
│   ├── electron-builder.json
│   ├── build/installer.nsh
│   ├── build/icon.ico   # 16–256 px, generated from renderer/logo.png
│   └── README.md
│
└── linux/           # Linux-specific build config
    ├── electron-builder.json
    ├── build/icons/
    └── README.md
```

## Quick Start

```bash
cd shared
npm install
npm run dev
```

## Build for Your Platform

Builds run on **Electron 44** with **electron-builder 26**. The Windows target
produces an NSIS installer in `desktop/dist/win/`:

```bash
cd shared
npm install
npm run build:win     # -> ../dist/win/Remap Studios-<version>-x64.exe
```

`afterPack.js` hardens the built executable with Electron fuses (Node runtime
modes off, ASAR integrity validation on). The installer is currently **not
code-signed**, so SmartScreen warns on first run — set `CSC_LINK` /
`WIN_CSC_LINK` before distributing it.

Security controls and their verified behaviour are documented in
[`docs/security.md`](../../docs/security.md).

| Platform | Command | Output |
|----------|---------|--------|
| macOS | `npm run build:mac` | `.dmg` (universal x64+arm64) |
| Windows | `npm run build:win` | `.exe` installer + portable |
| Linux | `npm run build:linux` | `.AppImage` + `.deb` + `.rpm` |

## What's Inside

### IDE Layout
- **Left sidebar** — Model Explorer (file tree of loaded model layers)
- **Center** — Tabbed workspace (Visualization, Weight Explorer, Heatmap, Unlearn, Models, Fabric)
- **Right panel** — Properties inspector (click any node to see details)
- **Bottom** — Output terminal (logs, status messages)

The shell uses a single accent token. `Settings → Visualization → Interface accent`
switches the whole app between Blue, Teal, Violet and Graphite; the choice
persists with the rest of the preferences.

### Capability Fabric
- Reads the module registry (`storage/modules`, or `REMAP_MODULE_ROOT`) directly
- Shows each module's capability, measured delta, collateral damage and verdict
- Flags unverified deltas and damaged artifacts instead of hiding them
- Read-only by design: training and registering modules stay a CLI action
- Needs no PyTorch — the backend imports only `ml.registry`, which is plain JSON

### Visualization Engine
- Canvas-rendered neural network with layer grouping
- Nodes sized by parameter count (larger = more params)
- Connections between adjacent layer groups
- Pan, zoom, hover inspection

### Weight Heatmap
- Generates a visual heatmap of weight matrices
- Select any layer from the dropdown
- Monochromatic rendering matching the IDE theme

### Unlearn Panel
- Queue explicit target nodes from a 3D-graph click or the Weight Explorer
- **Delete mode**: **Ablate** zeroes the selected tensors and keeps them in the
  export (same shapes, written as zeros); **Remove** omits them from the model
  and the export. The confirmation states the resulting file. **Restore** puts
  the exact originals back
- Operations: node ablation, magnitude prune, attenuation, noise injection
- Reports the real parameter count changed — no fabricated loss curve, because a
  weights-only checkpoint has no forward pass to train
- **Retrain (LoRA heal)** runs a real gradient fit against a HuggingFace
  directory through `ml.modules.trainer`; it reports the exact blocker (missing
  tokenizer, `transformers`, `peft`) instead of pretending to train

### Model Support
- `.safetensors` / `.pt` / `.pth` / `.bin` / `.ckpt` — full tensor inspection,
  node surgery and Safetensors export
- `.gguf` — header structure, streaming statistics, heatmaps and node ablation
  on supported quant types
- `.onnx`, `.h5` / `.hdf5`, `.npy` / `.npz`, `.pb` / `.tflite`, `.mlmodel`,
  `.pkl` / `.pickle` / `.joblib`, `.caffemodel`, `.weights` / `.dat` — metadata
  and structure where the format allows
- `.py` — parsed statically with `ast` (never imported or executed) into classes,
  `nn.Module` layers and estimated parameter counts from literal constructor args
- `.ipynb` — notebook cell and embedded-model analysis
- Model directories — HuggingFace-style shards plus a config

## Architecture Decisions

**No framework, no bundler.** The renderer is plain HTML/CSS/JS for:
- Zero build step — instant `npm run dev`
- Smallest possible bundle size
- Full control over rendering performance
- No React/Vue/Svelte overhead for a canvas-heavy app

**Shared core, platform configs.** All app logic lives in `shared/`. Platform folders only contain:
- `electron-builder.json` (build targets, signing, installer config)
- Platform-specific assets (icons, entitlements)
- Platform-specific README with build instructions

**Canvas-based visualization.** The neural network is rendered with the Canvas 2D API for:
- Smooth 60fps animation
- Direct pixel control for heatmaps
- No SVG DOM overhead with thousands of nodes
- Easy zoom/pan with transform matrix

## Platform Notes

### macOS
- Universal binary (Intel + Apple Silicon)
- Code signing + notarization for Gatekeeper
- Native title bar integration (`titleBarStyle: 'hiddenInset'`)
- See `mac/README.md` for signing setup

### Windows
- NSIS installer with custom install directory
- Portable exe (no installation)
- Code signing recommended for SmartScreen
- See `win/README.md` for signing setup

### Linux
- AppImage (universal, no install needed)
- DEB package (Ubuntu/Debian)
- RPM package (Fedora/RHEL)
- Wayland support via `--ozone-platform-hint=auto`
- See `linux/README.md` for GPU/sandbox setup
