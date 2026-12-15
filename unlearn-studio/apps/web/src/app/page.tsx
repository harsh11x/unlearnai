"use client";

import Header from "@/components/Header";
import Footer from "@/components/Footer";
import { useAuthModal } from "@/components/AppShell";
import NeuralNetworkCanvas from "@/components/NeuralNetworkCanvas";
import NodeErasureSandbox from "@/components/NodeErasureSandbox";
import ComputeCalculator from "@/components/ComputeCalculator";
import HowItWorks from "@/components/HowItWorks";
import BeforeAfterComparison from "@/components/visual/BeforeAfterComparison";
import AnimatedStats from "@/components/visual/AnimatedStats";
import ArchitectureExplorer from "@/components/visual/ArchitectureExplorer";
import ROICalculator from "@/components/visual/ROICalculator";
import SupportedModels from "@/components/visual/SupportedModels";
import InteractiveWalkthrough from "@/components/visual/InteractiveWalkthrough";

// Shared label for every calculator and demo.
const DISCLAIMER = "Illustrative estimate. Results vary by model, task, and hardware.";

export default function Home() {
  return (
    <div className="min-h-screen">
      <Header />

      {/* ─── HERO ─── */}
      <section className="pt-24 sm:pt-32 pb-14 sm:pb-20 px-4 sm:px-6">
        <div className="max-w-7xl mx-auto">
          <div className="max-w-4xl">
            <span className="section-label mb-6 inline-block animate-fade-up">
              Remap Studios · Early access
            </span>

            <h1 className="heading-xl mt-4 sm:mt-6 animate-fade-up stagger-1">
              Make existing AI models smaller, faster, and more efficient.
            </h1>

            <p className="body-lg mt-4 sm:mt-6 max-w-2xl animate-fade-up stagger-2">
              Bring a pretrained model. Analyze it, optimize it for the work you actually need,
              and run it locally.
            </p>

            <div className="flex flex-wrap gap-3 sm:gap-4 mt-6 sm:mt-8 animate-fade-up stagger-3">
              <a href="/downloads" className="btn-primary no-underline">
                Download the desktop app
              </a>
              <a href="#walkthrough" className="btn-outline no-underline">
                See how it works
              </a>
            </div>
          </div>

          {/* Product demo slot */}
          <div className="mt-10 border border-border bg-surface aspect-video flex items-center justify-center text-center p-6">
            <p className="mono text-xs text-text-subtle">
              [TODO: product demo. Screen recording or GIF of the real desktop app, 15–30 s, with alt text]
            </p>
          </div>
        </div>
      </section>

      {/* ─── SUPPORTED MODELS, FORMATS, ENGINES ─── */}
      <section className="py-14 sm:py-20 px-4 sm:px-6" id="models">
        <div className="max-w-7xl mx-auto">
          <span className="section-label mb-4 inline-block">Compatibility</span>
          <h2 className="heading-lg mt-4 mb-3">Supported models, formats and inference engines</h2>
          <p className="body-lg max-w-2xl mb-10">
            Status is what we have tested. Planned means not yet tested.
          </p>
          <SupportedModels />
        </div>
      </section>

      {/* ─── BENCHMARKS (placeholders until measured) ─── */}
      <section className="py-14 sm:py-20 px-4 sm:px-6 bg-surface border-y border-border" id="benchmarks">
        <div className="max-w-7xl mx-auto">
          <span className="section-label mb-4 inline-block">Benchmarks</span>
          <h2 className="heading-lg mt-4 mb-3">Measured results</h2>
          <p className="body-lg max-w-2xl mb-10">
            No benchmark results are published yet. Each row will show the model, hardware,
            evaluation, method, before and after size, VRAM and tokens per second.
          </p>
          <div className="border border-border overflow-x-auto">
            <table className="w-full text-left">
              <caption className="sr-only">Benchmark results (pending)</caption>
              <thead>
                <tr className="border-b border-border">
                  {["Model", "Hardware", "Eval (dataset)", "Method", "Size before → after", "VRAM", "Tokens/s"].map((h) => (
                    <th key={h} scope="col" className="p-3 mono text-[10px] text-text-subtle uppercase">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td colSpan={7} className="p-4 body-sm">[TODO: real benchmark rows]</td>
                </tr>
              </tbody>
            </table>
          </div>
          <p className="body-sm mt-4">
            Methodology: [TODO: write methodology note]. Reproduce: [TODO: link to benchmark scripts].
          </p>
        </div>
      </section>

      {/* ─── BEFORE / AFTER COMPARISON ─── */}
      <section className="py-14 sm:py-20 px-4 sm:px-6" id="compare">
        <div className="max-w-7xl mx-auto">
          <span className="section-label mb-4 inline-block">Simulation</span>
          <h2 className="heading-lg mt-4 mb-3">What a size reduction looks like</h2>
          <p className="body-lg max-w-2xl mb-6">
            Drag the slider to see the size change for one example model.
          </p>
          <p className="mono text-[11px] text-text-subtle mb-6">{DISCLAIMER}</p>
          <BeforeAfterComparison />
        </div>
      </section>

      {/* ─── ARCHITECTURE EXPLORER ─── */}
      <section className="py-14 sm:py-20 px-4 sm:px-6 bg-surface border-y border-border" id="architecture">
        <div className="max-w-7xl mx-auto">
          <span className="section-label mb-4 inline-block">Interactive</span>
          <h2 className="heading-lg mt-4 mb-3">Explore how a neural network works</h2>
          <p className="body-lg max-w-2xl mb-10">
            Click any layer to see what it computes and how many parameters it holds.
            Simulation: layer sizes are illustrative.
          </p>
          <ArchitectureExplorer />
        </div>
      </section>

      {/* ─── VISUALIZATION: NEURAL NETWORK BEFORE/AFTER ─── */}
      <section className="py-14 sm:py-20 px-4 sm:px-6" id="visualization">
        <div className="max-w-7xl mx-auto">
          <span className="section-label mb-4 inline-block">Simulation</span>
          <h2 className="heading-lg mt-4 mb-3">A simplified network diagram</h2>
          <p className="body-lg max-w-2xl mb-6">
            Hover over nodes to inspect them. Toggle between the original layout and a
            reduced-width layout. This is a drawing, not a model you run.
          </p>
          <p className="mono text-[11px] text-text-subtle mb-6">{DISCLAIMER}</p>
          <NeuralNetworkCanvas />
        </div>
      </section>

      {/* ─── INTERACTIVE WALKTHROUGH ─── */}
      <section className="py-14 sm:py-20 px-4 sm:px-6 bg-surface border-y border-border" id="walkthrough">
        <div className="max-w-7xl mx-auto">
          <span className="section-label mb-4 inline-block">Walkthrough</span>
          <h2 className="heading-lg mt-4 mb-3">From import to run and compare</h2>
          <p className="body-lg max-w-2xl mb-6">
            Import a model, analyze it, optimize it, export it, run it, and compare the result.
            Simulation: the screens are illustrative until the demo is recorded.
          </p>
          <p className="mono text-[11px] text-text-subtle mb-10">{DISCLAIMER}</p>
          <InteractiveWalkthrough />
        </div>
      </section>

      {/* ─── HOW IT WORKS ─── */}
      <section className="py-14 sm:py-20 px-4 sm:px-6" id="how-it-works">
        <div className="max-w-7xl mx-auto">
          <div className="max-w-2xl mb-12">
            <span className="section-label mb-4 inline-block">Process</span>
            <h2 className="heading-lg mt-4">How the optimization pipeline works</h2>
            <p className="body-lg mt-4">
              Analyze the weights, choose what to remove or scale, measure the result, and export.
              Each change is a reversible edit you can check before you export.
            </p>
          </div>
          <HowItWorks />
        </div>
      </section>

      {/* ─── INTERACTIVE SANDBOX ─── */}
      <section className="py-14 sm:py-20 px-4 sm:px-6 bg-surface border-y border-border" id="sandbox">
        <div className="max-w-7xl mx-auto">
          <span className="section-label mb-4 inline-block">Simulation</span>
          <h2 className="heading-lg mt-4 mb-3">Remove nodes in a toy network</h2>
          <p className="body-lg max-w-2xl mb-6">
            This is a simplified network, not a real model. Click hidden-layer nodes to remove them
            and see the change in size. Real results depend on the model and task.
          </p>
          <p className="mono text-[11px] text-text-subtle mb-10">{DISCLAIMER}</p>
          <NodeErasureSandbox />
        </div>
      </section>

      {/* ─── ROI CALCULATOR ─── */}
      <section className="py-14 sm:py-20 px-4 sm:px-6 bg-surface border-y border-border" id="roi">
        <div className="max-w-7xl mx-auto">
          <span className="section-label mb-4 inline-block">Calculator</span>
          <h2 className="heading-lg mt-4 mb-3">Estimate annual compute cost</h2>
          <p className="body-lg max-w-2xl mb-6">
            Enter your training runs, GPU hours, and GPU price. Set the cost reduction you expect.
            Every figure below comes from these inputs.
          </p>
          <p className="mono text-[11px] text-text-subtle mb-10">{DISCLAIMER}</p>
          <ROICalculator />
        </div>
      </section>

      {/* ─── COMPUTE CALCULATOR ─── */}
      <section className="py-14 sm:py-20 px-4 sm:px-6" id="calculator">
        <div className="max-w-7xl mx-auto">
          <span className="section-label mb-4 inline-block">Detailed Calculator</span>
          <h2 className="heading-lg mt-4 mb-3">Estimate fine-tuning cost</h2>
          <p className="body-lg max-w-2xl mb-6">
            Model the cost of fine-tuning after optimization as a share of the original training cost.
            The default share is an assumption you should replace.
          </p>
          <p className="mono text-[11px] text-text-subtle mb-10">{DISCLAIMER}</p>
          <ComputeCalculator />
        </div>
      </section>

      {/* ─── CTA ─── */}
      <section className="py-16 sm:py-24 px-4 sm:px-6" id="cta">
        <div className="max-w-7xl mx-auto text-center">
          <span className="section-label mb-6 inline-block">Get Started</span>
          <h2 className="heading-lg mt-6 max-w-2xl mx-auto">
            Ready to make your model leaner?
          </h2>
          <p className="body-lg mt-4 max-w-xl mx-auto">
            Remap Studios is in early access. Download the desktop app to get started.
          </p>
          <CTAButtons />

          {/* Trust signals */}
          <div className="flex flex-wrap justify-center gap-8 mt-12">
            <div className="flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-highlight" />
              <span className="body-sm">Early access</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-highlight" />
              <span className="body-sm">Your model files are processed on your machine [TODO: confirm for every feature]</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-highlight" />
              <span className="body-sm">Not SOC 2 audited</span>
            </div>
          </div>
        </div>
      </section>

      <Footer />
    </div>
  );
}

function CTAButtons() {
  const { openAuth } = useAuthModal();
  return (
    <div className="flex flex-wrap justify-center gap-4 mt-8">
      <button onClick={() => openAuth("signup")} className="btn-primary no-underline cursor-pointer border-none font-display font-semibold">
        Get Started Free
      </button>
      <a href="/downloads" className="btn-outline no-underline">
        ↓ Download Desktop App
      </a>
      <a href="/pricing" className="btn-outline no-underline">
        View Pricing
      </a>
    </div>
  );
}
