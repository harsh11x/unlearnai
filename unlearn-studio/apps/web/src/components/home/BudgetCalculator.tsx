"use client";

import { useState } from "react";

const usd = (n: number) => "$" + n.toLocaleString("en-US", { maximumFractionDigits: 0 });
const usd2 = (n: number) =>
  "$" + n.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

const SLIDERS = [
  { id: "hours", label: "GPU hours per run", min: 1, max: 200, step: 1 },
  { id: "price", label: "GPU price / hour", min: 0.5, max: 10, step: 0.1 },
  { id: "runs", label: "Runs per month", min: 1, max: 30, step: 1 },
  { id: "reduction", label: "Expected reduction", min: 0, max: 90, step: 5 },
] as const;

type Key = (typeof SLIDERS)[number]["id"];

export default function BudgetCalculator() {
  const [values, setValues] = useState<Record<Key, number>>({
    hours: 48,
    price: 2.5,
    runs: 4,
    reduction: 30,
  });

  const set = (key: Key, value: number) => setValues((prev) => ({ ...prev, [key]: value }));

  const perRunBefore = values.hours * values.price;
  const monthBefore = perRunBefore * values.runs;
  const yearBefore = monthBefore * 12;
  const reduction = values.reduction / 100;
  const yearAfter = yearBefore * (1 - reduction);
  const savedYear = yearBefore - yearAfter;
  const perRunAfter = perRunBefore * (1 - reduction);
  const hoursSaved = values.hours * values.runs * 12 * reduction;
  const co2Kg = hoursSaved * 0.5;
  const afterPct = yearBefore > 0 ? (yearAfter / yearBefore) * 100 : 0;

  return (
    <div className="grid gap-14 lg:grid-cols-12 lg:gap-16">
      {/* Inputs */}
      <div className="lg:col-span-5">
        <div className="space-y-7">
          {SLIDERS.map((s) => {
            const value = values[s.id];
            const display =
              s.id === "price"
                ? `$${value.toFixed(2)}`
                : s.id === "reduction"
                  ? `${value}%`
                  : String(value);
            return (
              <div key={s.id}>
                <div className="flex items-baseline justify-between gap-4">
                  <label htmlFor={`calc-${s.id}`} className="text-sm font-medium text-ink/60">
                    {s.label}
                  </label>
                  <span className="font-display text-lg font-semibold">{display}</span>
                </div>
                <input
                  id={`calc-${s.id}`}
                  type="range"
                  min={s.min}
                  max={s.max}
                  step={s.step}
                  value={value}
                  onChange={(event) => set(s.id, Number(event.target.value))}
                  className="range mt-1 w-full"
                />
              </div>
            );
          })}
        </div>
        <p className="mt-8 max-w-sm text-xs leading-relaxed text-ink/40">
          Illustrative estimate. Results vary by model, task, and hardware. This models GPU
          compute only, not fine-tuning cost.
        </p>
      </div>

      {/* Outputs */}
      <div className="lg:col-span-7">
        <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-ink/40">
          Saved per year
        </p>
        <p className="mt-2 font-display text-[clamp(3.5rem,7vw,6rem)] font-bold leading-none tracking-[-0.05em]">
          {usd(savedYear)}
        </p>
        <span className="mt-4 block h-1.5 w-24 bg-signal-yellow" aria-hidden="true" />

        <div className="mt-10 space-y-6">
          <div>
            <div className="flex items-baseline justify-between">
              <span className="text-sm font-medium text-ink/55">Before</span>
              <span className="font-display text-xl font-semibold">{usd(yearBefore)}</span>
            </div>
            <div className="mt-2.5 h-2.5 w-full bg-ink" />
          </div>
          <div>
            <div className="flex items-baseline justify-between">
              <span className="text-sm font-medium text-ink/55">After</span>
              <span className="font-display text-xl font-semibold text-signal-green">
                {usd(yearAfter)}
              </span>
            </div>
            <div className="mt-2.5 h-2.5 w-full bg-ink/10">
              <div
                className="h-full bg-signal-green transition-[width] duration-500 ease-out"
                style={{ width: `${afterPct}%` }}
              />
            </div>
          </div>
        </div>

        <div className="mt-10 grid grid-cols-1 gap-6 border-t border-ink/10 pt-6 sm:grid-cols-3">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-ink/40">
              Cost per run
            </p>
            <p className="mt-1.5 font-display text-lg font-semibold">
              {usd2(perRunBefore)}
              <span className="mx-1.5 text-ink/30">→</span>
              <span className="text-signal-green">{usd2(perRunAfter)}</span>
            </p>
          </div>
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-ink/40">
              GPU-hours saved / yr
            </p>
            <p className="mt-1.5 font-display text-lg font-semibold">
              {Math.round(hoursSaved).toLocaleString("en-US")}
            </p>
          </div>
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-ink/40">
              CO₂e / yr (rough)
            </p>
            <p className="mt-1.5 font-display text-lg font-semibold">
              {co2Kg.toLocaleString("en-US", { maximumFractionDigits: 0 })} kg
            </p>
          </div>
        </div>
        <p className="mt-4 text-[11px] leading-relaxed text-ink/35">
          CO₂e uses a rough 0.5 kg per GPU-hour. [TODO: replace with a real regional factor]
        </p>
      </div>
    </div>
  );
}
