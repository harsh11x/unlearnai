const FORMATS = [".safetensors", "PyTorch .pt", "GGUF", "Model folder"];
const EDITS = ["Zero", "Scale", "Prune", "Remove"];

export default function SystemFlow() {
  return (
    <div
      className="grid gap-12 border-t border-ink/10 pt-10 sm:grid-cols-2 lg:grid-cols-4 lg:gap-0"
      data-reveal-group
    >
      {/* Inputs */}
      <div className="lg:pr-10">
        <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-ink/40">
          01 — Inputs
        </p>
        <ul className="mt-6 space-y-3.5">
          {FORMATS.map((format) => (
            <li
              key={format}
              className="flex items-center gap-3 font-display text-lg font-semibold tracking-[-0.02em] sm:text-xl"
            >
              <span className="h-2.5 w-2.5 shrink-0 bg-signal-green" />
              {format}
            </li>
          ))}
        </ul>
        <p className="mt-5 text-sm text-ink/45">Local files. No upload.</p>
      </div>

      {/* Edits */}
      <div className="lg:border-l lg:border-ink/10 lg:px-10">
        <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-ink/40">
          02 — Edit
        </p>
        <div className="mt-6 grid grid-cols-2 gap-2.5">
          {EDITS.map((op) => (
            <span
              key={op}
              className="border border-ink/15 px-3 py-2.5 text-center font-display text-base font-semibold tracking-[-0.01em]"
            >
              {op}
            </span>
          ))}
        </div>
        <p className="mt-5 text-sm text-ink/45">Undo restores the original values.</p>
      </div>

      {/* Export */}
      <div className="lg:border-l lg:border-ink/10 lg:px-10">
        <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-ink/40">
          03 — Export
        </p>
        <ul className="mt-6 space-y-4 text-sm leading-snug">
          <li className="flex items-start gap-3">
            <span className="mt-1.5 h-2.5 w-2.5 shrink-0 bg-signal-green" />
            <span>
              <strong className="font-semibold">Safetensors</strong> — verified
            </span>
          </li>
          <li className="flex items-start gap-3">
            <span className="mt-1.5 h-2.5 w-2.5 shrink-0 bg-signal-red" />
            <span>
              <strong className="font-semibold">GGUF export</strong> — refused with a reason
            </span>
          </li>
          <li className="flex items-start gap-3">
            <span className="mt-1.5 h-2.5 w-2.5 shrink-0 bg-signal-yellow" />
            <span>
              <strong className="font-semibold">PyTorch export</strong> — writer untested
            </span>
          </li>
        </ul>
      </div>

      {/* Run */}
      <div className="lg:border-l lg:border-ink/10 lg:pl-10">
        <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-ink/40">
          04 — Run
        </p>
        <p className="mt-6 font-display text-xl font-semibold tracking-[-0.02em]">
          Ollama / llama.cpp
        </p>
        <p className="mt-4 flex items-start gap-3 text-sm leading-snug text-ink/50">
          <span className="mt-1.5 h-2.5 w-2.5 shrink-0 bg-signal-yellow" />
          Planned. [TODO: verify a real local run]
        </p>
      </div>
    </div>
  );
}
