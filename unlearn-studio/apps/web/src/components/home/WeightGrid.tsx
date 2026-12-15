"use client";

import { useMemo, useState } from "react";

const COLS = 24;
const ROWS = 8;
const COUNT = COLS * ROWS;

function pseudo(i: number) {
  const x = Math.sin(i * 12.9898 + 78.233) * 43758.5453;
  return x - Math.floor(x);
}

const VALUES = Array.from({ length: COUNT }, (_, i) => Math.pow(pseudo(i + 1), 1.9));
const BIN_COUNT = 12;
const BINS = Array.from({ length: BIN_COUNT }, (_, b) =>
  VALUES.filter((v) => Math.min(BIN_COUNT - 1, Math.floor(v * BIN_COUNT)) === b).length
);

export default function WeightGrid() {
  const [cutoff, setCutoff] = useState(25);
  const removed = useMemo(() => VALUES.map((v) => v * 100 <= cutoff), [cutoff]);
  const removedCount = removed.filter(Boolean).length;
  const maxBin = Math.max(...BINS);

  return (
    <div>
      <div className="flex items-center justify-between gap-4">
        <h3 className="font-display text-xl font-semibold tracking-[-0.02em] sm:text-2xl">
          Weights in a tensor slice
        </h3>
        <span className="flex shrink-0 items-center gap-1.5 text-[11px] font-semibold uppercase tracking-[0.16em] text-ink/40">
          <span className="h-1.5 w-1.5 bg-signal-yellow" />
          Simulation
        </span>
      </div>

      <div
        aria-hidden="true"
        className="mt-7 grid gap-[3px]"
        style={{ gridTemplateColumns: `repeat(${COLS}, minmax(0, 1fr))` }}
      >
        {VALUES.map((v, i) => (
          <div
            key={i}
            className="aspect-square w-full transition-colors duration-300"
            style={{
              backgroundColor: removed[i]
                ? "var(--color-signal-red)"
                : `rgba(10, 10, 10, ${(0.04 + v * 0.9).toFixed(2)})`,
            }}
          />
        ))}
      </div>

      <div className="mt-7 flex items-end justify-between gap-4 border-t border-ink/10 pt-7 sm:gap-6">
        <div className="shrink-0">
          <label
            htmlFor="weight-cutoff"
            className="whitespace-nowrap text-[11px] font-semibold uppercase tracking-[0.16em] text-ink/40"
          >
            Zero below
          </label>
          <p className="mt-2 font-display text-4xl font-bold leading-none">{cutoff}%</p>
        </div>
        <input
          id="weight-cutoff"
          type="range"
          min={0}
          max={80}
          step={1}
          value={cutoff}
          onChange={(event) => setCutoff(Number(event.target.value))}
          className="range min-w-0 flex-1"
        />
        <div className="shrink-0 text-right">
          <p className="font-display text-4xl font-bold leading-none">
            {removedCount}
            <span className="text-lg font-medium text-ink/35">/{COUNT}</span>
          </p>
          <p className="mt-2 text-xs text-ink/45">weights at zero</p>
        </div>
      </div>

      <div className="mt-8 border-t border-ink/10 pt-6">
        <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-ink/40">
          Magnitude distribution
        </p>
        <div className="mt-4 flex h-16 items-end gap-[3px]" aria-hidden="true">
          {BINS.map((count, b) => (
            <div
              key={b}
              className={`flex-1 transition-[height,background-color] duration-500 ${
                ((b + 1) * 100) / BIN_COUNT <= cutoff ? "bg-signal-red" : "bg-ink/80"
              }`}
              style={{ height: `${Math.max(6, (count / maxBin) * 100)}%` }}
            />
          ))}
        </div>
        <p className="mt-5 text-xs leading-relaxed text-ink/45">
          Illustrative values, not a real tensor. Small weights add little to the output. The real
          effect on accuracy depends on the model and task.
        </p>
      </div>
    </div>
  );
}
