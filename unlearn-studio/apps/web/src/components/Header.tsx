"use client";

import { useState, useEffect } from "react";
import { useAuthModal } from "./AppShell";
import { useAuth } from "./AuthProvider";

export default function Header() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [pricingOpen, setPricingOpen] = useState(false);
  const { openAuth } = useAuthModal();
  const { user, userData } = useAuth();
  const planBadge = userData?.plan && userData.plan !== "free" ? userData.plan.toUpperCase() : null;

  // Close mobile menu on resize to desktop
  useEffect(() => {
    const handleResize = () => {
      if (window.innerWidth >= 1024) setMobileOpen(false);
    };
    window.addEventListener("resize", handleResize);
    return () => window.removeEventListener("resize", handleResize);
  }, []);

  // Prevent body scroll when mobile menu is open
  useEffect(() => {
    if (mobileOpen) {
      document.body.style.overflow = "hidden";
    } else {
      document.body.style.overflow = "";
    }
    return () => { document.body.style.overflow = ""; };
  }, [mobileOpen]);

  return (
    <header className="fixed top-0 left-0 right-0 z-50 border-b border-ink/10 bg-white">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 h-14 sm:h-16 flex items-center justify-between">
        {/* Logo */}
        <a href="/" className="flex items-center gap-2.5 no-underline shrink-0">
          <img src="/logo.png" alt="Remap Studios" className="h-7 w-7 object-contain" />
          <span className="font-display text-lg font-bold tracking-tight text-ink">
            remap<span className="font-normal text-text-subtle">studios</span>
          </span>
        </a>

        {/* Desktop nav */}
        <nav className="hidden lg:flex items-center gap-1 lg:gap-2.5 xl:gap-4 flex-nowrap min-w-0">
          <a href="/#story" className="inline-flex items-center text-[13px] font-medium text-ink/60 transition-colors hover:text-ink no-underline whitespace-nowrap px-2.5 py-1 leading-none">
            Pipeline
          </a>
          <a href="/#inside" className="inline-flex items-center text-[13px] font-medium text-ink/60 transition-colors hover:text-ink no-underline whitespace-nowrap px-2.5 py-1 leading-none">
            Inside
          </a>
          <a href="/#system" className="inline-flex items-center text-[13px] font-medium text-ink/60 transition-colors hover:text-ink no-underline whitespace-nowrap px-2.5 py-1 leading-none">
            System
          </a>
          <a href="/#benchmarks" className="inline-flex items-center text-[13px] font-medium text-ink/60 transition-colors hover:text-ink no-underline whitespace-nowrap px-2.5 py-1 leading-none">
            Benchmarks
          </a>
          <a href="/docs" className="inline-flex items-center text-[13px] font-medium text-ink/60 transition-colors hover:text-ink no-underline whitespace-nowrap px-2.5 py-1 leading-none">
            Docs
          </a>

          {/* Pricing dropdown */}
          <div
            className="relative inline-flex items-center leading-none"
            onMouseEnter={() => setPricingOpen(true)}
            onMouseLeave={() => setPricingOpen(false)}
          >
            <a href="/pricing" className="inline-flex items-center text-[13px] font-medium text-ink/60 transition-colors hover:text-ink no-underline whitespace-nowrap px-2.5 py-1 leading-none">
              Pricing
              <svg className="ml-0.5 h-3 w-3" viewBox="0 0 12 12" fill="none" stroke="currentColor" strokeWidth="1.5"><path d="M3 5l3 3 3-3" /></svg>
            </a>

            {pricingOpen && (
              <div className="absolute right-0 top-full mt-1 w-72 border border-ink/10 bg-white shadow-[0_20px_50px_-24px_rgba(0,0,0,0.35)]">
                <div className="p-4">
                  <span className="mono text-[10px] text-text-subtle uppercase tracking-wider">Plans</span>
                  <div className="mt-3 space-y-2">
                    {[
                      { name: "Free", price: "$0", desc: "1 model, CPU only" },
                      { name: "Basic", price: "$20/mo", desc: "5 models, GPU access" },
                      { name: "Pro", price: "$59/mo", desc: "Unlimited models, GPU", highlight: true },
                      { name: "Business", price: "$99/mo", desc: "Multi-GPU, SLA" },
                    ].map((plan) => (
                      <a
                        key={plan.name}
                        href="/pricing"
                        className="flex items-center justify-between p-2 hover:bg-surface transition-colors no-underline group"
                      >
                        <div>
                          <span className={`text-sm font-display font-semibold ${plan.highlight ? "text-text" : "text-text-muted"} group-hover:text-text`}>
                            {plan.name}
                          </span>
                          <span className="body-sm ml-2">{plan.desc}</span>
                        </div>
                        <span className="mono text-xs text-text-subtle">{plan.price}</span>
                      </a>
                    ))}
                  </div>
                  <div className="mt-3 pt-3 border-t border-border">
                    <a href="/pricing" className="block text-center text-xs text-text-muted hover:text-text transition-colors no-underline font-display font-medium">
                      Compare all plans →
                    </a>
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* CTA */}
          {user ? (
            <div className="flex items-center gap-2 shrink-0">
              {planBadge && (
                <span className="mono text-[9px] font-bold tracking-widest text-highlight border border-highlight/30 px-2 py-0.5">
                  {planBadge}
                </span>
              )}
              <button
                onClick={() => openAuth("profile")}
                className="flex items-center gap-2 bg-surface border border-border py-1.5 px-3 cursor-pointer hover:bg-surface/80 transition-colors"
              >
                {user.photoURL ? (
                  <img src={user.photoURL} alt="" className="w-5 h-5 rounded-full" />
                ) : (
                  <span className="w-5 h-5 bg-accent text-accent-inv flex items-center justify-center text-[10px] font-bold">{(userData?.displayName || user.email || "U")[0].toUpperCase()}</span>
                )}
                <span className="text-sm text-text-muted font-medium hidden xl:inline">{userData?.displayName || user.displayName || "Account"}</span>
              </button>
            </div>
          ) : (
            <a
              href="/downloads"
              className="shrink-0 whitespace-nowrap border border-ink bg-ink px-4 py-2 font-display text-xs font-semibold text-white no-underline transition-colors hover:bg-signal-yellow hover:text-ink"
            >
              Download the app
            </a>
          )}
        </nav>

        {/* Mobile menu button */}
        <button
          onClick={() => setMobileOpen(!mobileOpen)}
          className="lg:hidden w-10 h-10 flex flex-col items-center justify-center gap-1.5 bg-transparent border-none cursor-pointer -mr-2"
          aria-label="Toggle menu"
        >
          <span className={`w-5 h-[1.5px] bg-text transition-transform duration-200 ${mobileOpen ? "rotate-45 translate-y-[4.5px]" : ""}`} />
          <span className={`w-5 h-[1.5px] bg-text transition-opacity duration-200 ${mobileOpen ? "opacity-0" : ""}`} />
          <span className={`w-5 h-[1.5px] bg-text transition-transform duration-200 ${mobileOpen ? "-rotate-45 -translate-y-[4.5px]" : ""}`} />
        </button>
      </div>

      {/* Mobile menu backdrop */}
      {mobileOpen && (
        <div className="mobile-menu-backdrop lg:hidden" onClick={() => setMobileOpen(false)} />
      )}

      {/* Mobile nav */}
      <nav
        className={`fixed bottom-0 left-0 right-0 top-14 z-50 flex flex-col border-t border-ink/10 bg-white transition-transform duration-300 sm:top-16 lg:hidden ${
          mobileOpen ? "translate-x-0" : "translate-x-full"
        }`}
      >
        <div className="flex-1 overflow-y-auto px-6 py-6">
          <div className="space-y-1">
            {[
              { href: "/#story", label: "Pipeline" },
              { href: "/#inside", label: "Inside a model" },
              { href: "/#system", label: "System map" },
              { href: "/#evidence", label: "Evidence" },
              { href: "/#benchmarks", label: "Benchmarks" },
              { href: "/#pricing", label: "Pricing" },
              { href: "/docs", label: "Docs" },
              { href: "/about", label: "About" },
            ].map((link) => (
              <a
                key={link.href}
                href={link.href}
                className="flex items-center text-base text-text-muted no-underline py-3 border-b border-border/50 hover:text-text transition-colors"
                onClick={() => setMobileOpen(false)}
              >
                {link.label}
              </a>
            ))}
          </div>
        </div>

        {/* Mobile menu CTA */}
        <div className="px-6 pb-6 pt-4 border-t border-border safe-bottom">
          <a
            href="/downloads"
            onClick={() => setMobileOpen(false)}
            className="btn-primary w-full text-center no-underline"
          >
            Download the app
          </a>
        </div>
      </nav>
    </header>
  );
}
