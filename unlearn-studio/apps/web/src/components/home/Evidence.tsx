"use client";

import { useEffect, useRef } from "react";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

const TOTAL_DOTS = 89;
const PY_DOTS = 68;

export default function Evidence() {
  const wrapRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const wrap = wrapRef.current;
    if (!wrap) return;
    gsap.registerPlugin(ScrollTrigger);

    const ctx = gsap.context(() => {
      const counters = Array.from(wrap.querySelectorAll<HTMLElement>("[data-count]"));
      counters.forEach((el) => {
        const target = Number(el.dataset.count || "0");
        el.textContent = "0";
        const obj = { v: 0 };
        gsap.to(obj, {
          v: target,
          duration: 1.5,
          ease: "power3.out",
          scrollTrigger: {
            trigger: wrap,
            start: "top 80%",
            toggleActions: "play none none reverse",
          },
          onUpdate: () => {
            el.textContent = String(Math.round(obj.v));
          },
          onReverseComplete: () => {
            el.textContent = "0";
          },
        });
      });

      gsap.fromTo(
        wrap.querySelectorAll("[data-dot]"),
        { scale: 0, opacity: 0 },
        {
          scale: 1,
          opacity: 1,
          duration: 0.45,
          stagger: 0.008,
          ease: "power2.out",
          scrollTrigger: {
            trigger: wrap,
            start: "top 82%",
            toggleActions: "play none none reverse",
          },
        }
      );

      gsap.fromTo(
        wrap.querySelectorAll("[data-ev]"),
        { y: 28, opacity: 0 },
        {
          y: 0,
          opacity: 1,
          duration: 0.85,
          stagger: 0.1,
          ease: "expo.out",
          scrollTrigger: {
            trigger: wrap,
            start: "top 85%",
            toggleActions: "play none none reverse",
          },
        }
      );
    }, wrap);

    return () => ctx.revert();
  }, []);

  return (
    <div ref={wrapRef} className="grid gap-14 lg:grid-cols-12 lg:gap-16">
      <div className="lg:col-span-7" data-ev>
        <div className="flex items-end gap-5">
          <span
            className="font-display text-[clamp(6rem,15vw,12rem)] font-bold leading-[0.78] tracking-[-0.06em]"
            data-count="89"
            aria-hidden="true"
          >
            89
          </span>
          <span className="pb-2">
            <span className="block font-display text-2xl font-semibold tracking-[-0.02em]">
              probes
            </span>
            <span className="mt-1 block text-sm text-ink/45">68 Python · 21 retain</span>
          </span>
        </div>
        <div
          className="mt-10 flex max-w-[620px] flex-wrap gap-[5px]"
          role="img"
          aria-label="89 probes: 68 Python probes in black and 21 retain probes in green"
        >
          {Array.from({ length: TOTAL_DOTS }, (_, i) => (
            <span
              key={i}
              data-dot
              className={`h-2.5 w-2.5 ${i < PY_DOTS ? "bg-ink" : "bg-signal-green"}`}
            />
          ))}
        </div>
      </div>

      <div className="lg:col-span-5">
        <div data-ev className="flex items-baseline gap-5 border-t border-ink/10 pt-7">
          <span
            className="font-display text-[clamp(3rem,6vw,4.5rem)] font-bold leading-none tracking-[-0.045em]"
            data-count="291"
            aria-hidden="true"
          >
            291
          </span>
          <span className="max-w-[240px] text-sm leading-snug text-ink/55">
            tensors checked in one real GGUF file (Qwen2.5-Coder 0.5B Q4_K_M)
          </span>
        </div>
        <div data-ev className="mt-9 flex items-baseline gap-5 border-t border-ink/10 pt-7">
          <span
            className="font-display text-[clamp(3rem,6vw,4.5rem)] font-bold leading-none tracking-[-0.045em]"
            data-count="4"
            aria-hidden="true"
          >
            4
          </span>
          <span className="max-w-[240px] text-sm leading-snug text-ink/55">
            input formats: safetensors, PyTorch, GGUF, folders
          </span>
        </div>
        <p data-ev className="mt-9 border-t border-ink/10 pt-6 text-xs leading-relaxed text-ink/40">
          Test coverage counts, not quality results. Benchmarks are pending real runs.
        </p>
      </div>
    </div>
  );
}
