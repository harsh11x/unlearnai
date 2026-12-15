"use client";

import { useState } from "react";

// Simulation. Sizes are an example pair, not a measured result.
// [TODO: replace with measured before/after file sizes from the benchmark]
const EXAMPLE = { label: "Example 7B-class model (simulated)", beforeGB: 13.5, afterGB: 9.3 };

export default function BeforeAfterComparison() {
  const [sliderVal, setSliderVal] = useState(100);

  // Slider moves from original (0) to the example's optimized size (100).
  const shownGB = EXAMPLE.beforeGB - (EXAMPLE.beforeGB - EXAMPLE.afterGB) * (sliderVal / 100);
  const shownGBText = shownGB.toFixed(1);
  const reductionPercent = ((EXAMPLE.beforeGB - shownGB) / EXAMPLE.beforeGB) * 100;

  return (
    <div className="border border-border">
      <div className="p-4 sm:p-8">
        <div className="flex items-center justify-between mb-4 sm:mb-6">
          <span className="mono text-[10px] text-text-subtle uppercase tracking-wider">Simulation · {EXAMPLE.label}</span>
        </div>

        <div className="flex items-start justify-between mb-6">
          <div>
            <span className="mono text-[10px] text-text-subtle uppercase tracking-wider">Original file size</span>
            <p className="font-display text-2xl sm:text-3xl font-bold mt-1">{EXAMPLE.beforeGB} GB</p>
          </div>
          <div className="text-right">
            <span className="mono text-[10px] text-highlight uppercase tracking-wider">Optimized file size</span>
            <p className="font-display text-2xl sm:text-3xl font-bold mt-1 text-highlight">{EXAMPLE.afterGB} GB</p>
            <p className="body-sm">{reductionPercent.toFixed(0)}% smaller (computed)</p>
          </div>
        </div>

        <div className="space-y-3">
          <div>
            <div className="flex justify-between mb-1">
              <span className="mono text-[10px] text-text-subtle">BEFORE</span>
              <span className="mono text-[10px] text-text-subtle">{EXAMPLE.beforeGB} GB</span>
            </div>
            <div className="w-full h-6 bg-surface border border-border">
              <div className="h-full bg-accent" style={{ width: "100%" }} />
            </div>
          </div>
          <div>
            <div className="flex justify-between mb-1">
              <span className="mono text-[10px] text-text-subtle">AFTER</span>
              <span className="mono text-[10px] text-text-subtle">{shownGBText} GB</span>
            </div>
            <div className="w-full h-6 bg-surface border border-border">
              <div className="h-full bg-highlight" style={{ width: `${(shownGB / EXAMPLE.beforeGB) * 100}%` }} />
            </div>
          </div>
        </div>

        <div className="mt-8">
          <label htmlFor="size-sim" className="mono text-[10px] text-text-subtle uppercase tracking-wider">
            Optimization level (simulation)
          </label>
          <input
            id="size-sim"
            type="range"
            min={0}
            max={100}
            value={sliderVal}
            onChange={(e) => setSliderVal(+e.target.value)}
            className="w-full h-1 mt-3 bg-border rounded-none appearance-none cursor-pointer accent-[#171717]"
          />
          <div className="flex justify-between mt-1">
            <span className="text-[10px] font-mono text-text-subtle">None</span>
            <span className="text-[10px] font-mono text-text">{sliderVal}%</span>
            <span className="text-[10px] font-mono text-text-subtle">Example result</span>
          </div>
        </div>

        <p className="mono text-[11px] text-text-subtle mt-6">
          Illustrative estimate. Results vary by model, task, and hardware.
        </p>
      </div>
    </div>
  );
}
