"use client";

import { useEffect, useRef } from "react";

const INK = "#0a0a0a";
const YELLOW = "#ffd60a";
const INK_RGB = "10, 10, 10";

type HNode = {
  x: number;
  y: number;
  phase: number;
  size: number;
};

export default function HeroNetwork() {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const reduceQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
    const finePointer = window.matchMedia("(pointer: fine)");
    let reduced = reduceQuery.matches;

    let w = 0;
    let h = 0;
    let mobile = false;
    let nodes: HNode[] = [];
    let edges: [number, number][] = [];

    const build = () => {
      const rect = canvas.getBoundingClientRect();
      w = Math.max(1, rect.width);
      h = Math.max(1, rect.height);
      mobile = w < 768;
      const dpr = Math.min(window.devicePixelRatio || 1, mobile ? 1.5 : 2);
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

      const counts = mobile ? [3, 4, 6, 4, 3] : [5, 7, 9, 9, 7, 5];
      const layers = counts.length;
      const left = w * 0.05;
      const right = w * 0.95;
      const cy = h * 0.5;
      const span = Math.min(h * 0.66, 620);
      const maxN = Math.max(...counts);

      nodes = [];
      const layerStart: number[] = [];
      let offset = 0;

      for (let li = 0; li < layers; li++) {
        layerStart.push(offset);
        const n = counts[li];
        const lx = left + (li / (layers - 1)) * (right - left);
        for (let j = 0; j < n; j++) {
          nodes.push({
            x: lx,
            y: cy + ((j - (n - 1) / 2) / ((maxN - 1) / 2)) * (span * 0.5),
            phase: (li * 1.7 + j * 2.1) % (Math.PI * 2),
            size: mobile ? 2.2 : 3,
          });
          offset++;
        }
      }

      edges = [];
      for (let li = 0; li < layers - 1; li++) {
        for (let a = 0; a < counts[li]; a++) {
          for (let b = 0; b < counts[li + 1]; b++) {
            edges.push([layerStart[li] + a, layerStart[li + 1] + b]);
          }
        }
      }
    };

    let px = -9999;
    let py = -9999;
    let active = false;

    const onMove = (event: PointerEvent) => {
      if (event.pointerType === "touch") return;
      const rect = canvas.getBoundingClientRect();
      px = event.clientX - rect.left;
      py = event.clientY - rect.top;
      active = px >= 0 && py >= 0 && px <= rect.width && py <= rect.height;
    };
    const onLeave = () => {
      active = false;
    };

    const draw = (time: number) => {
      ctx.clearRect(0, 0, w, h);
      const enter = reduced ? 1 : Math.min(1, Math.max(0, time / 1.1));
      const easedEnter = 1 - Math.pow(1 - enter, 3);
      const radius = mobile ? 0 : 150;

      const near =
        active && !reduced && radius > 0
          ? nodes.map((n) => Math.hypot(n.x - px, n.y - py) < radius)
          : null;

      // Edges
      ctx.lineWidth = 1;
      for (const [a, b] of edges) {
        const A = nodes[a];
        const B = nodes[b];
        if (!A || !B) continue;
        const hot = near ? near[a] || near[b] : false;
        const pulse = reduced ? 0.5 : 0.5 + 0.5 * Math.sin(time * 0.55 + A.phase + B.phase * 0.4);
        ctx.strokeStyle = hot
          ? `rgba(${INK_RGB}, 0.5)`
          : `rgba(${INK_RGB}, ${(0.05 + 0.06 * pulse) * easedEnter})`;
        ctx.beginPath();
        ctx.moveTo(A.x, A.y);
        ctx.lineTo(B.x, B.y);
        ctx.stroke();
      }

      // Nodes
      for (let i = 0; i < nodes.length; i++) {
        const n = nodes[i];
        const hot = near ? near[i] : false;
        const pulse = reduced ? 0.85 : 0.66 + 0.34 * Math.sin(time * 0.9 + n.phase);
        const size = n.size * (hot ? 1.7 : 1) * (reduced ? 1 : 0.6 + 0.4 * easedEnter);
        if (hot) {
          ctx.fillStyle = YELLOW;
          ctx.fillRect(n.x - size, n.y - size, size * 2, size * 2);
          ctx.strokeStyle = INK;
          ctx.lineWidth = 1;
          ctx.strokeRect(n.x - size, n.y - size, size * 2, size * 2);
        } else {
          ctx.fillStyle = INK;
          ctx.globalAlpha = Math.max(0.18, pulse * easedEnter);
          ctx.fillRect(n.x - size, n.y - size, size * 2, size * 2);
          ctx.globalAlpha = 1;
        }
      }

      // Probe ring + crosshair
      if (active && !reduced) {
        ctx.strokeStyle = `rgba(${INK_RGB}, 0.18)`;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.arc(px, py, radius, 0, Math.PI * 2);
        ctx.stroke();
      }
    };

    let raf = 0;
    let visible = true;
    let started = 0;

    const loop = (now: number) => {
      raf = requestAnimationFrame(loop);
      if (!visible || document.hidden || reduced) return;
      if (!started) started = now;
      draw((now - started) / 1000);
    };

    const resize = () => {
      build();
      draw(started ? (performance.now() - started) / 1000 : 0);
    };

    const start = () => {
      cancelAnimationFrame(raf);
      if (reduced) {
        draw(0);
        return;
      }
      raf = requestAnimationFrame(loop);
    };

    build();
    draw(0);
    start();

    window.addEventListener("resize", resize);
    if (finePointer.matches && !reduced) {
      canvas.addEventListener("pointermove", onMove);
      canvas.addEventListener("pointerleave", onLeave);
    }

    const io = new IntersectionObserver(
      (entries) => {
        visible = entries[0]?.isIntersecting ?? true;
      },
      { rootMargin: "10% 0px" }
    );
    io.observe(canvas);

    const onReduceChange = () => {
      reduced = reduceQuery.matches;
      if (reduced) {
        canvas.removeEventListener("pointermove", onMove);
        canvas.removeEventListener("pointerleave", onLeave);
        draw(0);
      } else {
        if (finePointer.matches) {
          canvas.addEventListener("pointermove", onMove);
          canvas.addEventListener("pointerleave", onLeave);
        }
        start();
      }
    };
    reduceQuery.addEventListener("change", onReduceChange);

    return () => {
      cancelAnimationFrame(raf);
      io.disconnect();
      window.removeEventListener("resize", resize);
      canvas.removeEventListener("pointermove", onMove);
      canvas.removeEventListener("pointerleave", onLeave);
      reduceQuery.removeEventListener("change", onReduceChange);
    };
  }, []);

  return <canvas ref={canvasRef} aria-hidden="true" className="block h-full w-full cursor-crosshair" />;
}
