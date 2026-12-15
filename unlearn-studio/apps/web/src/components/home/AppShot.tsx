"use client";

import { useEffect, useRef } from "react";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

export default function AppShot() {
  const wrapRef = useRef<HTMLDivElement | null>(null);
  const frameRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const wrap = wrapRef.current;
    const frame = frameRef.current;
    if (!wrap || !frame) return;

    gsap.registerPlugin(ScrollTrigger);
    const tween = gsap.fromTo(
      frame,
      { rotateX: 8, y: 36 },
      {
        rotateX: 0,
        y: 0,
        ease: "none",
        scrollTrigger: {
          trigger: wrap,
          start: "top 94%",
          end: "center 58%",
          scrub: 0.6,
        },
      }
    );

    return () => {
      tween.scrollTrigger?.kill();
      tween.kill();
    };
  }, []);

  return (
    <div ref={wrapRef} className="relative [perspective:1400px]">
      <div
        ref={frameRef}
        className="relative mx-auto max-w-5xl origin-center border border-ink/15 bg-white shadow-[0_50px_100px_-60px_rgba(0,0,0,0.5)]"
        style={{ willChange: "transform" }}
      >
        <div className="flex items-center gap-2 border-b border-ink/10 px-4 py-3 sm:px-5">
          <span className="h-2.5 w-2.5 bg-signal-red" />
          <span className="h-2.5 w-2.5 bg-signal-yellow" />
          <span className="h-2.5 w-2.5 bg-signal-green" />
          <span className="ml-3 truncate text-xs text-ink/40">
            Remap Studios — desktop app
          </span>
        </div>
        <div className="flex aspect-video w-full items-center justify-center bg-surface">
          <div className="max-w-sm px-6 text-center">
            <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-ink/40">
              Placeholder
            </p>
            <p className="mt-3 text-sm leading-relaxed text-ink/50">
              [TODO: real screenshot or screen recording of the desktop app.]
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
