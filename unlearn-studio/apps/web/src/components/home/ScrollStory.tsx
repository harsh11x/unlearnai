"use client";

import { useEffect, useRef, useState } from "react";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

const STEPS = [
  { id: "import", name: "Import", caption: "Import a pretrained model." },
  { id: "analyze", name: "Analyze", caption: "Find redundant weights." },
  { id: "optimize", name: "Optimize", caption: "Cut them. Shrink the network." },
  { id: "result", name: "Result", caption: "Measure the result." },
  { id: "run", name: "Export / Run", caption: "Export it. Run locally." },
];

const BREAKS = [0, 0.2, 0.4, 0.6, 0.8, 1];
const GAUGES = ["Model size", "VRAM", "Tokens / sec"];

const INK = "#0a0a0a";
const INK_RGB = "10, 10, 10";
const RED = "#cc2a1e";
const RED_RGB = "204, 42, 30";
const YELLOW = "#ffd60a";

const clamp01 = (v: number) => Math.min(1, Math.max(0, v));
const smooth = (a: number, b: number, v: number) => {
  const t = clamp01((v - a) / (b - a));
  return t * t * (3 - 2 * t);
};
const easeOutCubic = (t: number) => 1 - Math.pow(1 - clamp01(t), 3);
const easeInOutCubic = (t: number) => {
  const x = clamp01(t);
  return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
};
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

type StoryNode = {
  layer: number;
  kept: boolean;
  idx: number;
  x: number;
  y: number;
  tx: number;
  ty: number;
  phase: number;
};

type StoryLayout = {
  w: number;
  h: number;
  mobile: boolean;
  cx: number;
  cy: number;
  netLeft: number;
  netRight: number;
  spanY: number;
  nodes: StoryNode[];
  edges: [number, number][];
  layerIndices: number[][];
};

function buildLayout(w: number, h: number, mobile: boolean): StoryLayout {
  const counts = mobile ? [3, 4, 5, 4, 3] : [5, 7, 9, 7, 5];
  const layers = counts.length;
  const cx = w / 2;
  const cy = h * (mobile ? 0.4 : 0.43);
  const netW = Math.min(w * 0.74, mobile ? 440 : 1040);
  const netLeft = cx - netW / 2;
  const netRight = cx + netW / 2;
  const spanY = Math.min(h * (mobile ? 0.4 : 0.5), mobile ? 310 : 470);
  const maxN = Math.max(...counts);
  const keptCounts = counts.map((n) => Math.ceil(n / 2));
  const maxKept = Math.max(...keptCounts);

  const nodes: StoryNode[] = [];
  const layerIndices: number[][] = counts.map(() => []);
  let idx = 0;

  for (let li = 0; li < layers; li++) {
    const n = counts[li];
    const kc = keptCounts[li];
    const lx = netLeft + (li / (layers - 1)) * netW;
    let k = 0;
    for (let j = 0; j < n; j++) {
      const kept = j % 2 === 0;
      const x = lx;
      const y = cy + ((j - (n - 1) / 2) / ((maxN - 1) / 2)) * (spanY / 2);
      let tx = x;
      let ty = y;
      if (kept) {
        tx = cx + (lx - cx) * 0.76;
        ty = cy + ((k - (kc - 1) / 2) / ((maxKept - 1) / 2)) * ((spanY * 0.72) / 2);
        k++;
      }
      nodes.push({ layer: li, kept, idx, x, y, tx, ty, phase: (idx * 0.71) % (Math.PI * 2) });
      layerIndices[li].push(idx);
      idx++;
    }
  }

  const edges: [number, number][] = [];
  for (let li = 0; li < layers - 1; li++) {
    for (const ia of layerIndices[li]) {
      for (const ib of layerIndices[li + 1]) {
        edges.push([ia, ib]);
      }
    }
  }

  return { w, h, mobile, cx, cy, netLeft, netRight, spanY, nodes, edges, layerIndices };
}

function useReducedMotion() {
  const [reduced, setReduced] = useState(false);
  useEffect(() => {
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    setReduced(mq.matches);
    const onChange = () => setReduced(mq.matches);
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, []);
  return reduced;
}

export default function ScrollStory() {
  const reduced = useReducedMotion();
  const wrapRef = useRef<HTMLDivElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const cardRef = useRef<HTMLDivElement | null>(null);
  const foundRef = useRef<HTMLDivElement | null>(null);
  const gaugesRef = useRef<HTMLDivElement | null>(null);
  const exportRef = useRef<HTMLDivElement | null>(null);
  const slotRef = useRef<HTMLDivElement | null>(null);
  const chipRef = useRef<HTMLDivElement | null>(null);
  const barRefs = useRef<(HTMLDivElement | null)[]>([]);
  const captionRefs = useRef<(HTMLDivElement | null)[]>([]);
  const progressRef = useRef(0);

  useEffect(() => {
    if (reduced) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    const wrap = wrapRef.current;
    const canvas = canvasRef.current;
    if (!wrap || !canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    gsap.registerPlugin(ScrollTrigger);

    let layout: StoryLayout | null = null;

    const resize = () => {
      const rect = canvas.getBoundingClientRect();
      const w = Math.max(1, rect.width);
      const h = Math.max(1, rect.height);
      const mobile = w < 768;
      const dpr = Math.min(window.devicePixelRatio || 1, mobile ? 1.5 : 2);
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      layout = buildLayout(w, h, mobile);
    };

    const render = (progress: number, time: number) => {
      const L = layout;
      if (!L) return;

      ctx.clearRect(0, 0, L.w, L.h);

      const x = clamp01(progress) * 0.999999;
      let ph = 0;
      while (ph < BREAKS.length - 2 && x >= BREAKS[ph + 1]) ph++;
      const local = clamp01((x - BREAKS[ph]) / (BREAKS[ph + 1] - BREAKS[ph]));

      const scanT = smooth(0.04, 0.66, local);
      const scanX = lerp(L.netLeft - 44, L.netRight + 44, easeInOutCubic(scanT));
      const scanVis = ph === 1 ? smooth(0, 0.06, local) * (1 - smooth(0.72, 0.86, local)) : 0;

      const fadeOut = ph === 2 ? smooth(0, 0.34, local) : ph > 2 ? 1 : 0;
      const move = ph === 2 ? easeInOutCubic(smooth(0.06, 0.9, local)) : ph > 2 ? 1 : 0;
      const viewIn = ph === 3 ? easeInOutCubic(smooth(0, 0.32, local)) : ph > 3 ? 1 : 0;
      const exFade = ph === 4 ? smooth(0, 0.32, local) : 0;

      const viewScale =
        (1 - (1 - (L.mobile ? 0.62 : 0.72)) * viewIn) * (1 - 0.14 * exFade);
      const viewX = (L.mobile ? 0 : -L.w * 0.2) * viewIn;
      const viewY = (L.mobile ? -L.h * 0.3 : 0) * viewIn;

      const state = L.nodes.map((n) => {
        let px = n.x;
        let py = n.y;
        let a = 1;
        let kind = 0;
        let glow = 0;

        if (ph === 0) {
          const reveal = smooth(0.32 + n.layer * 0.055, 0.56 + n.layer * 0.055, local);
          a = reveal;
        }

        if (ph === 1) {
          const passed = smooth(0, 1, clamp01((scanX - n.x + 26) / 52));
          if (!n.kept) {
            a = lerp(1, 0.34, passed);
            kind = passed > 0.4 ? 1 : 0;
          } else {
            const d = scanX - n.x;
            glow = Math.exp(-(d * d) / (2 * 40 * 40));
          }
        }

        if (ph === 2) {
          if (!n.kept) {
            a = 0.34 * (1 - fadeOut);
            kind = 1;
            const dirY = n.y >= L.cy ? 1 : -1;
            py += dirY * 54 * fadeOut;
            px += (n.layer < 2 ? -1 : 1) * 26 * fadeOut;
          } else {
            px = lerp(n.x, n.tx, move);
            py = lerp(n.y, n.ty, move);
          }
        }

        if (ph >= 3) {
          px = n.tx;
          py = n.ty;
          if (!n.kept) {
            a = 0;
            kind = 1;
          } else {
            a = ph === 3 ? lerp(1, 0.28, smooth(0, 0.34, local)) : lerp(0.28, 0.07, exFade);
          }
        }

        if (ph >= 2) {
          px = L.cx + viewX + (px - L.cx) * viewScale;
          py = L.cy + viewY + (py - L.cy) * viewScale;
        }

        return { px, py, a, kind, glow };
      });

      // Layer frames: thin hairlines.
      for (let li = 0; li < L.layerIndices.length; li++) {
        let minY = Infinity;
        let maxY = -Infinity;
        let maxA = 0;
        let sumX = 0;
        let count = 0;
        for (const ni of L.layerIndices[li]) {
          const s = state[ni];
          if (s.a > 0.05) {
            minY = Math.min(minY, s.py);
            maxY = Math.max(maxY, s.py);
            maxA = Math.max(maxA, s.a);
            sumX += s.px;
            count++;
          }
        }
        if (count === 0) continue;
        const cw = (L.mobile ? 22 : 32) * (0.55 + 0.45 * viewScale);
        const pad = (L.mobile ? 18 : 24) * (0.55 + 0.45 * viewScale);
        const lx = sumX / count;
        ctx.fillStyle = `rgba(${INK_RGB}, ${0.018 * maxA})`;
        ctx.fillRect(lx - cw / 2, minY - pad, cw, maxY - minY + pad * 2);
        ctx.strokeStyle = `rgba(${INK_RGB}, ${0.1 * maxA})`;
        ctx.lineWidth = 1;
        ctx.strokeRect(lx - cw / 2, minY - pad, cw, maxY - minY + pad * 2);
      }

      // Edges.
      ctx.lineWidth = 1;
      for (const [ia, ib] of L.edges) {
        const A = state[ia];
        const B = state[ib];
        const ea = Math.min(A.a, B.a);
        if (ea < 0.014) continue;
        const removed = Math.max(A.kind, B.kind);
        ctx.strokeStyle =
          removed > 0
            ? `rgba(${RED_RGB}, ${0.2 * ea})`
            : `rgba(${INK_RGB}, ${0.14 * ea})`;
        ctx.beginPath();
        ctx.moveTo(A.px, A.py);
        ctx.lineTo(B.px, B.py);
        ctx.stroke();
      }

      // Scan sweep: soft yellow band with a crisp ink core.
      if (scanVis > 0.01) {
        const top = L.cy - L.spanY * 0.66;
        const height = L.spanY * 1.32;
        ctx.fillStyle = `rgba(255, 214, 10, ${0.34 * scanVis})`;
        ctx.fillRect(scanX - 15, top, 30, height);
        ctx.fillStyle = `rgba(${INK_RGB}, ${0.85 * scanVis})`;
        ctx.fillRect(scanX - 1, top, 2, height);
      }

      // Nodes
      for (const n of L.nodes) {
        const s = state[n.idx];
        if (s.a < 0.014) continue;
        const twinkle = 1 + 0.07 * Math.sin(time * 1.2 + n.phase);
        const half = (L.mobile ? 2.3 : 3.1) * (0.7 + 0.3 * viewScale) * Math.max(0.78, twinkle);
        const removed = s.kind > 0;
        const flash = !removed && s.glow > 0.4;
        ctx.globalAlpha = Math.min(1, s.a);
        if (flash) {
          ctx.fillStyle = YELLOW;
          ctx.fillRect(s.px - half * 1.4, s.py - half * 1.4, half * 2.8, half * 2.8);
          ctx.strokeStyle = INK;
          ctx.lineWidth = 1;
          ctx.strokeRect(s.px - half * 1.4, s.py - half * 1.4, half * 2.8, half * 2.8);
        } else {
          ctx.fillStyle = removed ? RED : INK;
          ctx.fillRect(s.px - half, s.py - half, half * 2, half * 2);
        }
      }
      ctx.globalAlpha = 1;

      // ── Overlays ────────────────────────────────────────────────
      const card = cardRef.current;
      if (card) {
        if (ph === 0) {
          const drop = easeOutCubic(smooth(0, 0.28, local));
          const unpack = smooth(0.36, 0.66, local);
          const y = lerp(-L.h * 0.5, 0, drop) - 34 * unpack;
          const op = smooth(0, 0.14, local) * (1 - unpack);
          card.style.opacity = String(op);
          card.style.transform = `translate(-50%, -50%) translateY(${y}px) scale(${1 - 0.08 * unpack})`;
        } else {
          card.style.opacity = "0";
        }
      }

      const found = foundRef.current;
      if (found) {
        const op = ph === 1 ? smooth(0.12, 0.28, local) * (1 - smooth(0.9, 1, local)) : 0;
        found.style.opacity = String(op);
        found.style.transform = `translate(-50%, ${(1 - smooth(0.12, 0.3, local)) * 8}px)`;
      }

      const gauges = gaugesRef.current;
      if (gauges) {
        const op = ph === 3 ? smooth(0, 0.16, local) * (1 - smooth(0.9, 1, local)) : 0;
        gauges.style.opacity = String(op);
      }
      const fill = ph === 3 ? easeOutCubic(smooth(0.06, 0.82, local)) : 0;
      barRefs.current.forEach((bar) => {
        if (bar) bar.style.width = `${fill * 100}%`;
      });

      const exp = exportRef.current;
      if (exp) {
        exp.style.opacity = String(ph === 4 ? smooth(0, 0.14, local) : 0);
      }
      const chip = chipRef.current;
      if (chip) {
        const land = easeOutCubic(smooth(0.14, 0.56, local));
        const dist = L.mobile ? 230 : 300;
        chip.style.opacity = String(ph === 4 ? smooth(0.05, 0.2, local) : 0);
        chip.style.transform = `translate(calc(-50% + ${-(1 - land) * dist}px), -50%) rotate(${(1 - land) * -5}deg)`;
      }
      const slot = slotRef.current;
      if (slot) {
        const land = easeOutCubic(smooth(0.14, 0.56, local));
        slot.style.borderColor =
          land > 0.55 ? "rgba(21, 127, 60, 0.9)" : "rgba(10, 10, 10, 0.25)";
      }

      captionRefs.current.forEach((el, i) => {
        if (!el) return;
        let op = 0;
        let dy = 0;
        if (i === ph) {
          const inT = i === 0 ? 1 : smooth(0, 0.14, local);
          const outT = i === STEPS.length - 1 ? 0 : smooth(0.88, 1, local);
          op = inT * (1 - outT);
          dy = (1 - smooth(0, 0.16, local)) * 10;
        }
        el.style.opacity = String(op);
        el.style.transform = `translateY(${dy}px)`;
      });
    };

    resize();

    const st = ScrollTrigger.create({
      trigger: wrap,
      start: "top top",
      end: "bottom bottom",
      onUpdate: (self) => {
        progressRef.current = self.progress;
      },
      onRefresh: (self) => {
        progressRef.current = self.progress;
      },
    });

    let raf = 0;
    let onScreen = true;
    let startedAt = 0;

    const loop = (now: number) => {
      raf = requestAnimationFrame(loop);
      if (!onScreen || document.hidden) return;
      if (!startedAt) startedAt = now;
      render(progressRef.current, (now - startedAt) / 1000);
    };

    const io = new IntersectionObserver(
      (entries) => {
        onScreen = entries[0]?.isIntersecting ?? true;
      },
      { rootMargin: "12% 0px" }
    );
    io.observe(wrap);

    const onResize = () => {
      resize();
      render(progressRef.current, startedAt ? (performance.now() - startedAt) / 1000 : 0);
    };
    window.addEventListener("resize", onResize);

    raf = requestAnimationFrame(loop);
    render(progressRef.current, 0);

    return () => {
      cancelAnimationFrame(raf);
      io.disconnect();
      window.removeEventListener("resize", onResize);
      st.kill();
    };
  }, [reduced]);

  if (reduced) return <StaticStory />;

  return (
    <section id="story" aria-label="How Remap Studios optimizes a model" className="border-b border-ink/10 bg-white">
      <div ref={wrapRef} className="relative" style={{ height: `${(STEPS.length + 1) * 100}vh` }}>
        <div className="sticky top-0 h-[100svh] overflow-hidden bg-white">
          <canvas ref={canvasRef} aria-hidden="true" className="absolute inset-0 block h-full w-full" />

          {/* Quiet labels */}
          <div className="pointer-events-none absolute inset-x-0 top-16 z-20 flex items-center justify-between px-6 sm:top-20 sm:px-10">
            <span className="text-[11px] font-semibold uppercase tracking-[0.18em] text-ink/40">
              02 — How it works
            </span>
            <span className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-[0.18em] text-ink/40">
              <span className="h-1.5 w-1.5 bg-signal-yellow" />
              Simulation
            </span>
          </div>

          {/* Import file */}
          <div
            ref={cardRef}
            className="pointer-events-none absolute left-1/2 top-[42%] z-20 w-[min(84vw,340px)]"
            style={{ opacity: 0, transform: "translate(-50%, -50%)" }}
          >
            <div className="flex items-center gap-4 border border-ink/15 bg-white p-5 shadow-[0_30px_70px_-36px_rgba(0,0,0,0.4)]">
              <div className="flex h-11 w-9 shrink-0 items-center justify-center bg-ink font-display text-sm font-bold text-white">
                M
              </div>
              <div className="min-w-0">
                <p className="truncate font-mono text-[13px] text-ink">model.safetensors</p>
                <p className="mt-0.5 text-xs text-ink/45">pretrained model</p>
              </div>
            </div>
          </div>

          {/* Analyze result */}
          <div
            ref={foundRef}
            className="pointer-events-none absolute left-1/2 top-[19%] z-20 whitespace-nowrap sm:top-[21%]"
            style={{ opacity: 0, transform: "translate(-50%, 0)" }}
          >
            <div className="flex items-center gap-2 bg-white px-3 py-1.5">
              <span className="h-2 w-2 bg-signal-yellow" />
              <span className="text-sm font-medium text-ink">Redundant weights found</span>
            </div>
          </div>

          {/* Result gauges */}
          <div
            ref={gaugesRef}
            className="pointer-events-none absolute inset-x-6 top-[34%] z-20 sm:inset-x-auto sm:right-10 sm:top-1/2 sm:w-[360px] sm:-translate-y-1/2"
            style={{ opacity: 0 }}
          >
            <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-ink/40">
              The result
            </p>
            <div className="mt-6">
              {GAUGES.map((label, i) => (
                <div key={label} className="mb-7 last:mb-0">
                  <div className="flex items-baseline justify-between gap-3">
                    <span className="font-display text-base font-semibold text-ink">{label}</span>
                    <span className="whitespace-nowrap text-[11px] text-ink/45">
                      Before [TODO] → After [TODO]
                    </span>
                  </div>
                  <div className="mt-2.5 h-[5px] w-full bg-ink/10">
                    <div
                      ref={(el) => {
                        barRefs.current[i] = el;
                      }}
                      className="h-full w-0 bg-ink"
                    />
                  </div>
                </div>
              ))}
            </div>
            <p className="mt-5 text-[11px] leading-relaxed text-ink/40">
              Illustrative. Bars show scroll progress, not measurements. [TODO: real benchmark]
            </p>
          </div>

          {/* Export / run */}
          <div
            ref={exportRef}
            className="pointer-events-none absolute inset-0 z-20 flex items-center justify-center px-6"
            style={{ opacity: 0 }}
          >
            <div
              ref={slotRef}
              className="relative w-[min(90vw,440px)] border border-dashed border-ink/30 bg-white p-6 transition-colors"
            >
              <div className="flex items-center justify-between text-[11px] font-semibold uppercase tracking-[0.16em] text-ink/45">
                <span>Export</span>
                <span>Ollama / llama.cpp</span>
              </div>
              <div className="relative mb-5 mt-7 flex items-center justify-center">
                <div className="h-16 w-full border border-ink/10 bg-surface" />
                <div
                  ref={chipRef}
                  className="absolute left-1/2 top-1/2 flex items-center gap-3 bg-ink px-5 py-3.5"
                  style={{ opacity: 0, transform: "translate(-50%, -50%) translateX(-300px)" }}
                >
                  <span className="text-[11px] font-semibold uppercase tracking-[0.14em] text-signal-yellow-on-dark">
                    GGUF
                  </span>
                  <span className="font-mono text-xs text-white">model.gguf</span>
                </div>
              </div>
              <p className="flex items-start gap-2 text-xs leading-relaxed text-ink/50">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 bg-signal-yellow" />
                Simulation. Ollama / llama.cpp compatibility is planned. [TODO: verify]
              </p>
            </div>
          </div>

          {/* Caption */}
          <div className="pointer-events-none absolute inset-x-0 bottom-0 z-20 pb-8 pt-10 sm:pb-12">
            <div className="relative mx-auto h-[122px] max-w-[1360px] px-6 sm:h-[130px] sm:px-10">
              {STEPS.map((step, i) => (
                <div
                  key={step.id}
                  ref={(el) => {
                    captionRefs.current[i] = el;
                  }}
                  className="absolute inset-x-6 bottom-0 sm:inset-x-10"
                  style={{ opacity: i === 0 ? 1 : 0 }}
                >
                  <p className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.18em] text-ink/45">
                    <span className="inline-block h-2 w-2 bg-signal-yellow" />
                    0{i + 1} — {step.name}
                  </p>
                  <p className="mt-3 max-w-4xl font-display text-3xl font-bold leading-[1.02] tracking-[-0.035em] text-ink sm:text-6xl">
                    {step.caption}
                  </p>
                </div>
              ))}
            </div>
          </div>

          <p className="sr-only">
            This scroll story is a simulation of the Remap Studios pipeline. Model values shown
            are placeholders until real benchmark data is published.
          </p>
        </div>
      </div>
    </section>
  );
}

/* ── Reduced-motion static fallback ─────────────────────────────── */

function StaticStory() {
  return (
    <section
      id="story"
      aria-label="How Remap Studios optimizes a model (static view)"
      className="border-b border-ink/10 bg-white px-6 py-24 sm:px-10 sm:py-32"
    >
      <div className="mx-auto max-w-[1360px]">
        <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-ink/45">
          02 — How it works · static view
        </p>
        <h2 className="mt-4 font-display text-4xl font-bold tracking-[-0.04em] sm:text-6xl">
          From file to local run.
        </h2>
        <ol className="mt-12 list-none divide-y divide-ink/10 border-y border-ink/10">
          {STEPS.map((step, i) => (
            <li
              key={step.id}
              className="grid grid-cols-[36px_1fr] items-start gap-4 py-8 sm:grid-cols-[56px_220px_1fr] sm:gap-8"
            >
              <span className="pt-1 font-display text-sm font-semibold text-ink/40">0{i + 1}</span>
              <div className="col-span-2 sm:order-2 sm:col-span-1">
                <StepGlyph index={i} />
              </div>
              <div className="col-span-2 sm:order-3 sm:col-span-1">
                <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-ink/45">
                  {step.name}
                </p>
                <p className="mt-2 font-display text-2xl font-bold leading-tight tracking-[-0.02em] sm:text-3xl">
                  {step.caption}
                </p>
              </div>
            </li>
          ))}
        </ol>
        <p className="mt-8 text-xs leading-relaxed text-ink/45">
          Static view. The animated pipeline is a simulation; all values are placeholders.
        </p>
      </div>
    </section>
  );
}

function StepGlyph({ index }: { index: number }) {
  const ink = "#0a0a0a";
  const yellow = "#ffd60a";
  const red = "#cc2a1e";
  const line = "rgba(10,10,10,0.14)";

  if (index === 3) {
    return (
      <svg viewBox="0 0 200 72" className="h-auto w-full max-w-[190px]" aria-hidden="true">
        {[0, 1, 2].map((i) => (
          <g key={i} transform={`translate(24, ${16 + i * 18})`}>
            <rect x="0" y="0" width="152" height="4" fill="rgba(10,10,10,0.12)" />
            <rect x="0" y="0" width={[116, 98, 132][i]} height="4" fill={i === 1 ? yellow : ink} />
          </g>
        ))}
      </svg>
    );
  }

  if (index === 4) {
    return (
      <svg viewBox="0 0 200 72" className="h-auto w-full max-w-[190px]" aria-hidden="true">
        <rect x="104" y="16" width="84" height="40" fill="none" stroke="rgba(10,10,10,0.3)" strokeDasharray="4 4" />
        <rect x="110" y="28" width="52" height="16" fill={ink} />
        <rect x="115" y="34" width="16" height="4" fill={yellow} />
        <rect x="134" y="35" width="20" height="2" fill="rgba(255,255,255,0.7)" />
        <path d="M88 36h10m-4-3 4 3-4 3" stroke={ink} strokeWidth="1.4" fill="none" />
      </svg>
    );
  }

  const compact = index === 2;
  const counts = compact ? [2, 2, 3, 2, 2] : [3, 4, 5, 4, 3];
  const xs = index === 0 ? [78, 102, 126, 150, 174] : [26, 60, 94, 128, 162];
  const maxN = 5;
  const pts = counts.map((n, li) =>
    Array.from({ length: n }, (_, j) => ({
      x: xs[li],
      y: 36 + ((j - (n - 1) / 2) / ((maxN - 1) / 2)) * 26,
      kept: index !== 1 || j % 2 === 0,
    }))
  );
  const lines: { x1: number; y1: number; x2: number; y2: number; key: string }[] = [];
  for (let li = 0; li < pts.length - 1; li++) {
    pts[li].forEach((p, j) => {
      pts[li + 1].forEach((q, k) => {
        lines.push({ x1: p.x, y1: p.y, x2: q.x, y2: q.y, key: `${li}-${j}-${k}` });
      });
    });
  }

  return (
    <svg viewBox="0 0 200 72" className="h-auto w-full max-w-[190px]" aria-hidden="true">
      {index === 0 && (
        <g>
          <rect x="6" y="18" width="42" height="36" fill="none" stroke="rgba(10,10,10,0.35)" />
          <rect x="14" y="28" width="18" height="2.5" fill="rgba(10,10,10,0.7)" />
          <rect x="14" y="36" width="26" height="2.5" fill="rgba(10,10,10,0.3)" />
          <rect x="14" y="44" width="12" height="2.5" fill="rgba(10,10,10,0.3)" />
        </g>
      )}
      {lines.map((l) => (
        <line key={l.key} x1={l.x1} y1={l.y1} x2={l.x2} y2={l.y2} stroke={line} strokeWidth="0.7" />
      ))}
      {index === 1 && (
        <>
          <rect x="90" y="10" width="10" height="52" fill="rgba(255,214,10,0.5)" />
          <line x1="95" y1="10" x2="95" y2="62" stroke={ink} strokeWidth="1.2" />
        </>
      )}
      {pts.map((layer, li) =>
        layer.map((p, j) => (
          <rect
            key={`${index}-${li}-${j}`}
            x={p.x - 2.4}
            y={p.y - 2.4}
            width="4.8"
            height="4.8"
            fill={p.kept ? ink : red}
            opacity={p.kept ? 0.9 : 0.6}
          />
        ))
      )}
    </svg>
  );
}
