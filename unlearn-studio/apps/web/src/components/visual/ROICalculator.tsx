"use client";

import { useState, useMemo } from "react";

// Assumption, not a measured value. Replace with a sourced grid factor before launch.
// [TODO: verify CO2 factor kg per GPU-hour]
const CO2_KG_PER_GPU_HOUR = 0.5;

export default function ROICalculator() {
  const [params, setParams] = useState({
    trainPerMonth: 4,
    gpuHourCost: 2.5,
    avgGpuHours: 48,
    reductionPercent: 45,
  });

  // One model. Every output comes from these four inputs.
  const results = useMemo(() => {
    const r = params.reductionPercent / 100;
    const costPerRunBefore = params.avgGpuHours * params.gpuHourCost;
    const costPerRunAfter = costPerRunBefore * (1 - r);
    const costPerRunSaving = costPerRunBefore - costPerRunAfter;
    const monthlyBefore = costPerRunBefore * params.trainPerMonth;
    const monthlySaving = costPerRunSaving * params.trainPerMonth;
    const annualBefore = monthlyBefore * 12;
    const annualSaving = monthlySaving * 12;
    const annualAfter = annualBefore - annualSaving;
    const gpuHoursSavedPerYear = params.avgGpuHours * r * params.trainPerMonth * 12;
    return {
      costPerRunBefore,
      costPerRunAfter,
      costPerRunSaving,
      monthlySaving,
      annualBefore,
      annualSaving,
      annualAfter,
      gpuHoursSavedPerYear,
      co2KgSavedPerYear: gpuHoursSavedPerYear * CO2_KG_PER_GPU_HOUR,
    };
  }, [params]);

  const money = (n: number) => `$${Math.round(n).toLocaleString()}`;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-0 border border-border">
      {/* Inputs */}
      <div className="p-4 sm:p-8 border-b lg:border-b-0 lg:border-r border-border space-y-5 sm:space-y-6">
        <div>
          <span className="mono text-xs text-text-muted uppercase tracking-wider">Training Runs / Month</span>
          <div className="flex items-center gap-3 mt-2">
            <input
              type="range" min={1} max={30} step={1}
              value={params.trainPerMonth}
              onChange={(e) => setParams(p => ({ ...p, trainPerMonth: +e.target.value }))}
              className="flex-1 h-1 bg-border rounded-none appearance-none cursor-pointer accent-[#171717]"
            />
            <span className="mono text-sm text-text w-16 text-right">{params.trainPerMonth}</span>
          </div>
        </div>

        <div>
          <span className="mono text-xs text-text-muted uppercase tracking-wider">Avg GPU Hours / Run</span>
          <div className="flex items-center gap-3 mt-2">
            <input
              type="range" min={4} max={200} step={4}
              value={params.avgGpuHours}
              onChange={(e) => setParams(p => ({ ...p, avgGpuHours: +e.target.value }))}
              className="flex-1 h-1 bg-border rounded-none appearance-none cursor-pointer accent-[#171717]"
            />
            <span className="mono text-sm text-text w-16 text-right">{params.avgGpuHours}h</span>
          </div>
        </div>

        <div>
          <span className="mono text-xs text-text-muted uppercase tracking-wider">GPU Cost / Hour</span>
          <div className="flex items-center gap-3 mt-2">
            <input
              type="range" min={0.5} max={15} step={0.25}
              value={params.gpuHourCost}
              onChange={(e) => setParams(p => ({ ...p, gpuHourCost: +e.target.value }))}
              className="flex-1 h-1 bg-border rounded-none appearance-none cursor-pointer accent-[#171717]"
            />
            <span className="mono text-sm text-text w-16 text-right">${params.gpuHourCost.toFixed(2)}</span>
          </div>
        </div>

        <div>
          <span className="mono text-xs text-text-muted uppercase tracking-wider">Expected Cost Reduction (your estimate)</span>
          <div className="flex items-center gap-3 mt-2">
            <input
              type="range" min={10} max={80} step={5}
              value={params.reductionPercent}
              onChange={(e) => setParams(p => ({ ...p, reductionPercent: +e.target.value }))}
              className="flex-1 h-1 bg-border rounded-none appearance-none cursor-pointer accent-[#171717]"
            />
            <span className="mono text-sm text-text w-16 text-right">{params.reductionPercent}%</span>
          </div>
        </div>

        <p className="mono text-[11px] text-text-subtle">
          Illustrative estimate. Results vary by model, task, and hardware.
        </p>
      </div>

      {/* Results */}
      <div className="p-4 sm:p-8 space-y-5 sm:space-y-6">
        <div className="bg-accent text-accent-inv p-4 sm:p-6">
          <span className="mono text-xs opacity-50">ANNUAL SAVINGS</span>
          <p className="font-display text-3xl sm:text-5xl font-bold mt-1 tracking-tight">
            {money(results.annualSaving)}
          </p>
          <p className="text-sm opacity-60 mt-1">
            {params.reductionPercent}% lower annual compute cost
          </p>
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div className="card-elevated">
            <span className="mono text-[10px] text-text-subtle">PER-RUN SAVINGS</span>
            <p className="font-display text-xl font-bold mt-1">{money(results.costPerRunSaving)}</p>
            <p className="body-sm">per training run</p>
          </div>
          <div className="card-elevated">
            <span className="mono text-[10px] text-text-subtle">GPU HOURS SAVED/YR</span>
            <p className="font-display text-xl font-bold mt-1">
              {Math.round(results.gpuHoursSavedPerYear).toLocaleString()}
            </p>
            <p className="body-sm">hours of GPU time</p>
          </div>
          <div className="card-elevated">
            <span className="mono text-[10px] text-text-subtle">MONTHLY SAVINGS</span>
            <p className="font-display text-xl font-bold mt-1">{money(results.monthlySaving)}</p>
            <p className="body-sm">per month</p>
          </div>
          <div className="card-elevated">
            <span className="mono text-[10px] text-text-subtle">CO₂ SAVED/YR</span>
            <p className="font-display text-xl font-bold mt-1">
              {Math.round(results.co2KgSavedPerYear).toLocaleString()} kg
            </p>
            <p className="body-sm">at {CO2_KG_PER_GPU_HOUR} kg CO₂ per GPU-hour (assumed)</p>
          </div>
        </div>

        <div>
          <div className="flex justify-between mb-1">
            <span className="mono text-[10px] text-text-subtle">ANNUAL COST BEFORE</span>
            <span className="mono text-[10px] text-text-subtle">{money(results.annualBefore)}</span>
          </div>
          <div className="w-full h-5 bg-surface border border-border">
            <div className="h-full bg-accent" style={{ width: "100%" }} />
          </div>

          <div className="flex justify-between mb-1 mt-3">
            <span className="mono text-[10px] text-text-subtle">ANNUAL COST AFTER</span>
            <span className="mono text-[10px] text-text-subtle">{money(results.annualAfter)}</span>
          </div>
          <div className="w-full h-5 bg-surface border border-border">
            <div
              className="h-full bg-highlight"
              style={{ width: `${(results.annualAfter / results.annualBefore) * 100}%` }}
            />
          </div>
        </div>

        <p className="body-sm text-center">
          Based on {params.trainPerMonth} training runs/month with {params.avgGpuHours} GPU hours each at ${params.gpuHourCost.toFixed(2)}/hour
        </p>
      </div>
    </div>
  );
}
