"use client";

import { useState, useMemo } from "react";

// Default fine-tune cost is an assumption, not a measurement.
// [TODO: replace default with measured fine-tune cost ratio from benchmark data]
const DEFAULT_FINETUNE_PERCENT = 30;

export default function ComputeCalculator() {
  const [params, setParams] = useState({
    originalGpuHours: 48,
    gpuHourCost: 2.5,
    removedPercent: 35,
    finetunePercent: DEFAULT_FINETUNE_PERCENT,
  });

  // Inputs: original training cost, fraction of parameters removed, and
  // the fine-tuning cost as a share of the original training cost.
  const results = useMemo(() => {
    const originalCost = params.originalGpuHours * params.gpuHourCost;
    const finetuneCost = originalCost * (params.finetunePercent / 100);
    const savings = originalCost - finetuneCost;
    const savingsPercent = originalCost > 0 ? (savings / originalCost) * 100 : 0;
    const shrunkParamsPercent = 100 - params.removedPercent;
    return { originalCost, finetuneCost, savings, savingsPercent, shrunkParamsPercent };
  }, [params]);

  const money = (n: number) => `$${n.toFixed(2)}`;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 sm:gap-8">
      {/* Controls */}
      <div className="space-y-6">
        <div>
          <div className="flex justify-between mb-2">
            <label className="text-[10px] sm:text-xs font-mono text-text-muted uppercase tracking-wider">
              Original Training GPU-Hours
            </label>
            <span className="text-xs font-mono text-text">{params.originalGpuHours} h</span>
          </div>
          <input
            type="range" min={4} max={200} step={4}
            value={params.originalGpuHours}
            onChange={(e) => setParams((p) => ({ ...p, originalGpuHours: +e.target.value }))}
            className="w-full h-1 bg-border rounded-none appearance-none cursor-pointer accent-[#171717]"
          />
        </div>

        <div>
          <div className="flex justify-between mb-2">
            <label className="text-[10px] sm:text-xs font-mono text-text-muted uppercase tracking-wider">
              GPU Cost / Hour
            </label>
            <span className="text-xs font-mono text-text">${params.gpuHourCost.toFixed(2)}</span>
          </div>
          <input
            type="range" min={0.5} max={15} step={0.25}
            value={params.gpuHourCost}
            onChange={(e) => setParams((p) => ({ ...p, gpuHourCost: +e.target.value }))}
            className="w-full h-1 bg-border rounded-none appearance-none cursor-pointer accent-[#171717]"
          />
        </div>

        <div>
          <div className="flex justify-between mb-2">
            <label className="text-[10px] sm:text-xs font-mono text-text-muted uppercase tracking-wider">
              Fine-Tune Cost (% of original)
            </label>
            <span className="text-xs font-mono text-text">{params.finetunePercent}%</span>
          </div>
          <input
            type="range" min={5} max={100} step={5}
            value={params.finetunePercent}
            onChange={(e) => setParams((p) => ({ ...p, finetunePercent: +e.target.value }))}
            className="w-full h-1 bg-border rounded-none appearance-none cursor-pointer accent-[#171717]"
          />
          <p className="text-[11px] font-mono text-text-subtle mt-2">
            Default {DEFAULT_FINETUNE_PERCENT}% is an assumption. Set it to what you measure.
          </p>
        </div>

        <div>
          <div className="flex justify-between mb-2">
            <label className="text-[10px] sm:text-xs font-mono text-text-muted uppercase tracking-wider">
              Parameters Removed
            </label>
            <span className="text-xs font-mono text-text">{params.removedPercent}%</span>
          </div>
          <input
            type="range" min={5} max={80} step={5}
            value={params.removedPercent}
            onChange={(e) => setParams((p) => ({ ...p, removedPercent: +e.target.value }))}
            className="w-full h-1 bg-border rounded-none appearance-none cursor-pointer accent-[#171717]"
          />
          <p className="text-[11px] font-mono text-text-subtle mt-2">
            Shown for context. Does not change the cost model above.
          </p>
        </div>

        <p className="mono text-[11px] text-text-subtle">
          Illustrative estimate. Results vary by model, task, and hardware.
        </p>
      </div>

      {/* Results */}
      <div className="space-y-4">
        <div className="card">
          <span className="mono text-xs text-text-subtle">ESTIMATED COST SAVING</span>
          <p className="stat-number mt-1">{results.savingsPercent.toFixed(0)}%</p>
          <p className="body-sm mt-2">
            Fine-tuning at {params.finetunePercent}% of the original cost, after removing {params.removedPercent}% of parameters.
          </p>
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div className="card">
            <span className="mono text-xs text-text-subtle">BEFORE</span>
            <p className="stat-number mt-1 text-xl">{money(results.originalCost)}</p>
            <p className="body-sm mt-1">Original training cost</p>
          </div>
          <div className="card border-highlight">
            <span className="mono text-xs text-highlight">AFTER</span>
            <p className="stat-number mt-1 text-xl">{money(results.finetuneCost)}</p>
            <p className="body-sm mt-1">Fine-tuning cost (estimate)</p>
          </div>
        </div>

        <div className="bg-accent text-accent-inv p-6">
          <span className="mono text-xs opacity-60">ESTIMATED SAVING</span>
          <p className="font-display text-3xl font-bold mt-1 tracking-tight">{money(results.savings)}</p>
          <p className="text-sm opacity-70 mt-1">per cycle, at the GPU cost above</p>
        </div>
      </div>
    </div>
  );
}
