"use client";

import { useState } from "react";

const VALS = [0.92, 0.18, 0.74, 0.06, 0.55, 0.31, 0.88, 0.12, 0.49, 0.97, 0.15, 0.67];
const CUT = 0.3;

const OPS = [
  {
    id: "zero",
    name: "Zero",
    blurb: "Set chosen weights to zero.",
    note: "Cut-off 0.30. Red marks show weights set to zero.",
  },
  {
    id: "scale",
    name: "Scale",
    blurb: "Multiply a tensor by one factor.",
    note: "Every bar shrinks together.",
  },
  {
    id: "prune",
    name: "Prune",
    blurb: "Drop the smallest weights.",
    note: "Cut-off 0.30. Red marks show removed weights.",
  },
  {
    id: "remove",
    name: "Remove",
    blurb: "Delete the whole tensor from the file.",
    note: "The tensor is omitted. Undo restores the original values.",
  },
] as const;

type OpId = (typeof OPS)[number]["id"];

export default function TensorOps() {
  const [tab, setTab] = useState<OpId>("zero");
  const [factor, setFactor] = useState(0.5);
  const op = OPS.find((item) => item.id === tab) ?? OPS[0];

  const after = VALS.map((v) => {
    if (tab === "zero") return v < CUT ? 0 : v;
    if (tab === "scale") return v * factor;
    if (tab === "prune") return v < CUT ? -1 : v;
    return -1;
  });

  return (
    <div>
      <div className="flex items-center justify-between gap-4">
        <h3 className="font-display text-xl font-semibold tracking-[-0.02em] sm:text-2xl">
          Four edits, one tensor
        </h3>
        <span className="flex shrink-0 items-center gap-1.5 text-[11px] font-semibold uppercase tracking-[0.16em] text-ink/40">
          <span className="h-1.5 w-1.5 bg-signal-yellow" />
          Illustrative
        </span>
      </div>

      <div role="tablist" aria-label="Tensor edit operations" className="mt-6 flex gap-7 border-b border-ink/10">
        {OPS.map((item) => {
          const selected = item.id === tab;
          return (
            <button
              key={item.id}
              role="tab"
              type="button"
              aria-selected={selected}
              onClick={() => setTab(item.id)}
              className={`relative -mb-px pb-3 text-sm font-semibold transition-colors duration-200 ${
                selected ? "text-ink" : "text-ink/35 hover:text-ink/70"
              }`}
            >
              {item.name}
              <span
                className={`absolute inset-x-0 bottom-0 h-[2px] transition-colors duration-200 ${
                  selected ? "bg-ink" : "bg-transparent"
                }`}
              />
            </button>
          );
        })}
      </div>

      <p className="mt-7 min-h-[2.4em] font-display text-2xl font-semibold leading-tight tracking-[-0.025em] sm:text-3xl">
        {op.blurb}
      </p>

      <div className="mt-7 grid grid-cols-2 gap-6 sm:gap-10">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-ink/40">Before</p>
          <div className="mt-3 flex h-40 items-end gap-1 sm:h-48" aria-hidden="true">
            {VALS.map((v, i) => (
              <div
                key={i}
                className="flex-1 bg-ink"
                style={{ height: `${Math.max(5, v * 100)}%` }}
              />
            ))}
          </div>
        </div>
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-ink/40">After</p>
          <div className="relative mt-3 flex h-40 items-end gap-1 sm:h-48" aria-hidden="true">
            {after.map((v, i) => (
              <div key={i} className="flex h-full flex-1 items-end">
                {v < 0 || v === 0 ? (
                  <div
                    className={`h-[6%] w-full transition-[height] duration-500 ${
                      v < 0 ? "bg-signal-red" : "bg-signal-red/60"
                    }`}
                  />
                ) : (
                  <div
                    className="w-full bg-signal-green transition-[height] duration-500 ease-out"
                    style={{ height: `${Math.max(5, v * 100)}%` }}
                  />
                )}
              </div>
            ))}
            {tab === "remove" && (
              <span className="absolute inset-0 flex items-center justify-center text-[11px] font-semibold uppercase tracking-[0.14em] text-signal-red">
                Tensor omitted
              </span>
            )}
          </div>
        </div>
      </div>

      {tab === "scale" && (
        <div className="mt-6 flex items-center gap-5">
          <label
            htmlFor="scale-factor"
            className="shrink-0 text-[11px] font-semibold uppercase tracking-[0.16em] text-ink/40"
          >
            Factor
          </label>
          <input
            id="scale-factor"
            type="range"
            min={0.1}
            max={1}
            step={0.05}
            value={factor}
            onChange={(event) => setFactor(Number(event.target.value))}
            className="range min-w-0 flex-1"
          />
          <span className="w-14 shrink-0 text-right font-display text-lg font-semibold">
            × {factor.toFixed(2)}
          </span>
        </div>
      )}

      <p className="mt-6 border-t border-ink/10 pt-5 text-xs leading-relaxed text-ink/45">
        {op.note} Illustrative tensor. Every edit keeps the original values for undo.
      </p>
    </div>
  );
}
