import Header from "@/components/Header";
import Footer from "@/components/Footer";
import SmoothScroll from "@/components/home/SmoothScroll";
import ScrollFX from "@/components/home/ScrollFX";
import HeroNetwork from "@/components/home/HeroNetwork";
import Ticker from "@/components/home/Ticker";
import ScrollStory from "@/components/home/ScrollStory";
import WeightGrid from "@/components/home/WeightGrid";
import TensorOps from "@/components/home/TensorOps";
import SystemFlow from "@/components/home/SystemFlow";
import Evidence from "@/components/home/Evidence";
import BudgetCalculator from "@/components/home/BudgetCalculator";
import Benchmarks from "@/components/home/Benchmarks";
import AppShot from "@/components/home/AppShot";

const PLANS = [
  { name: "Free", price: "$0", period: "", desc: "1 model, CPU only" },
  { name: "Basic", price: "$20", period: "/mo", desc: "5 models, GPU access" },
  { name: "Pro", price: "$59", period: "/mo", desc: "Unlimited models, GPU" },
  { name: "Business", price: "$99", period: "/mo", desc: "Multi-GPU, SLA" },
];

const LIMITS = [
  {
    title: "No erasure certificate",
    body: "Pruning is not proof that training data is gone. Do not sell it as compliance.",
    mark: "bg-signal-red-on-dark",
  },
  {
    title: "Accuracy can drop",
    body: "Test on your own task before you rely on it. Benchmarks are pending.",
    mark: "bg-signal-yellow-on-dark",
  },
  {
    title: "Local runners are planned",
    body: "Ollama and llama.cpp are not verified yet. [TODO: verify a real run]",
    mark: "bg-signal-yellow-on-dark",
  },
  {
    title: "Same architecture only",
    body: "Edits stay in the model you opened. No cross-architecture transfer.",
    mark: "bg-signal-green-on-dark",
  },
];

function SectionHead({
  index,
  label,
  title,
  lead,
}: {
  index: string;
  label: string;
  title: string;
  lead?: string;
}) {
  return (
    <div className="mb-14 grid gap-5 sm:mb-20 lg:grid-cols-12 lg:items-end lg:gap-10">
      <div className="lg:col-span-8" data-reveal>
        <p className="mb-5 flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.18em] text-ink/45">
          <span className="h-2 w-2 bg-signal-yellow" />
          {index} — {label}
        </p>
        <h2 className="max-w-3xl font-display text-[clamp(2.2rem,4.8vw,4rem)] font-bold leading-[0.98] tracking-[-0.04em]">
          {title}
        </h2>
      </div>
      {lead ? (
        <p className="max-w-sm text-base leading-relaxed text-ink/55 lg:col-span-4 lg:justify-self-end" data-reveal>
          {lead}
        </p>
      ) : null}
    </div>
  );
}

export default function Home() {
  return (
    <div className="min-h-screen bg-white text-ink">
      <SmoothScroll />
      <ScrollFX />
      <Header />

      <main>
        {/* ── HERO ───────────────────────────────────────────── */}
        <section
          aria-labelledby="hero-title"
          className="relative flex min-h-[100svh] items-center overflow-hidden border-b border-ink/10"
        >
          <div aria-hidden="true" className="absolute inset-0" data-parallax="8">
            <HeroNetwork />
            <div className="hero-veil absolute inset-0" />
          </div>

          <div className="relative z-10 mx-auto w-full max-w-[1360px] px-6 pb-24 pt-32 sm:px-10 sm:pb-28 sm:pt-36">
            <p className="hero-rise text-[11px] font-semibold uppercase tracking-[0.16em] text-ink/45 sm:tracking-[0.2em]">
              Remap Studios · Desktop app
              <span className="hidden sm:inline"> · Early access</span>
            </p>
            <h1
              id="hero-title"
              aria-label="Make your model smaller."
              className="hero-rise d1 mt-6 max-w-5xl font-display font-bold leading-[0.88] tracking-[-0.055em]"
              style={{ fontSize: "clamp(3rem, 8.6vw, 7.75rem)" }}
            >
              Make your model{" "}
              <span className="relative inline-block">
                smaller
                <span
                  aria-hidden="true"
                  className="absolute -bottom-1 left-0 h-[0.11em] w-full bg-signal-yellow sm:-bottom-2"
                />
              </span>
              <span className="text-signal-red">.</span>
            </h1>
            <p className="hero-rise d2 mt-8 max-w-xl text-lg leading-relaxed text-ink/60 sm:text-xl">
              Bring a pretrained model. Remove redundant weights. Export a smaller file. Run it
              locally.
            </p>
            <div className="hero-rise d3 mt-10 flex flex-wrap items-center gap-x-8 gap-y-4">
              <a href="/downloads" className="btn-primary no-underline">
                Download the app
              </a>
              <a
                href="#story"
                className="group inline-flex items-center gap-2 py-2 text-[15px] font-semibold text-ink no-underline"
              >
                Watch how it works
                <span aria-hidden="true" className="transition-transform duration-300 group-hover:translate-y-0.5">
                  ↓
                </span>
              </a>
            </div>
          </div>

          <span className="hero-rise d4 absolute bottom-6 right-6 z-10 hidden items-center gap-2 text-xs text-ink/40 sm:flex">
            <span className="h-1.5 w-1.5 bg-signal-yellow" />
            Simulated network — move your cursor
          </span>
        </section>

        <Ticker />

        {/* ── 02 / HOW IT WORKS ─────────────────────────────── */}
        <ScrollStory />

        {/* ── 03 / INSIDE A MODEL ────────────────────────────── */}
        <section id="inside" className="border-b border-ink/10">
          <div className="mx-auto max-w-[1360px] px-6 py-24 sm:px-10 sm:py-32">
            <SectionHead
              index="03"
              label="Inside a model"
              title="Not every weight matters."
              lead="A model is millions of numbers. Prune the ones that add little."
            />
            <div className="grid gap-16 lg:grid-cols-2 lg:gap-20">
              <div data-reveal>
                <WeightGrid />
              </div>
              <div data-reveal>
                <TensorOps />
              </div>
            </div>
            <p className="mt-16 max-w-2xl text-xs leading-relaxed text-ink/40" data-reveal>
              Low-magnitude weights are numbers near zero. &quot;Remove&quot; means a chosen edit
              on named tensors. This is pruning and compression, not a formal erasure guarantee.
            </p>
          </div>
        </section>

        {/* ── 04 / SYSTEM MAP ───────────────────────────────── */}
        <section id="system" className="border-b border-ink/10 bg-surface">
          <div className="mx-auto max-w-[1360px] px-6 py-24 sm:px-10 sm:py-32">
            <SectionHead
              index="04"
              label="System map"
              title="From file to local run."
              lead="Four input formats. Exact export and runner status."
            />
            <SystemFlow />
          </div>
        </section>

        {/* ── 05 / EVIDENCE ─────────────────────────────────── */}
        <section id="evidence" className="border-b border-ink/10">
          <div className="mx-auto max-w-[1360px] px-6 py-24 sm:px-10 sm:py-32">
            <SectionHead
              index="05"
              label="Evidence"
              title="The evidence is in the repo."
              lead="Test coverage, not marketing numbers. Quality benchmarks are pending."
            />
            <Evidence />
          </div>
        </section>

        {/* ── 06 / SAVINGS ──────────────────────────────────── */}
        <section id="savings" className="border-b border-ink/10 bg-surface">
          <div className="mx-auto max-w-[1360px] px-6 py-24 sm:px-10 sm:py-32">
            <SectionHead
              index="06"
              label="Savings"
              title="See what you save."
              lead="Set your GPU costs. Every number derives from your inputs."
            />
            <BudgetCalculator />
          </div>
        </section>

        {/* ── 07 / BENCHMARKS ──────────────────────────────── */}
        <section id="benchmarks" className="border-b border-ink/10">
          <div className="mx-auto max-w-[1360px] px-6 py-24 sm:px-10 sm:py-32">
            <SectionHead
              index="07"
              label="Benchmarks"
              title="Measured results."
              lead="Empty until real runs exist on named hardware."
            />
            <p className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.16em] text-ink/40" data-reveal>
              <span className="h-1.5 w-1.5 bg-signal-yellow" />
              Pending real data
            </p>
            <Benchmarks />
            <p className="mt-6 text-xs leading-relaxed text-ink/40" data-reveal>
              Method: [TODO: methodology note] · Reproduce: [TODO: reproducibility link]
            </p>
          </div>
        </section>

        {/* ── 08 / THE APP ─────────────────────────────────── */}
        <section id="app" className="border-b border-ink/10 bg-surface">
          <div className="mx-auto max-w-[1360px] px-6 py-24 sm:px-10 sm:py-32">
            <SectionHead
              index="08"
              label="The app"
              title="The whole pipeline in one window."
              lead="Real screen recording pending."
            />
            <AppShot />
          </div>
        </section>

        {/* ── 09 / LIMITS ──────────────────────────────────── */}
        <section id="limits" className="bg-ink text-white">
          <div className="mx-auto max-w-[1360px] px-6 py-24 sm:px-10 sm:py-32">
            <p className="mb-5 flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.18em] text-white/45">
              <span className="h-2 w-2 bg-signal-yellow-on-dark" />
              09 — Limits
            </p>
            <h2 className="max-w-3xl font-display text-[clamp(2.2rem,4.8vw,4rem)] font-bold leading-[0.98] tracking-[-0.04em]">
              What it does not do yet.
            </h2>
            <div className="mt-14 grid gap-x-16 sm:grid-cols-2">
              {LIMITS.map((limit, i) => (
                <div
                  key={limit.title}
                  className="border-t border-white/15 py-8"
                  data-reveal
                  style={{ transitionDelay: `${i * 60}ms` }}
                >
                  <span className={`block h-2.5 w-2.5 ${limit.mark}`} />
                  <h3 className="mt-5 font-display text-2xl font-semibold tracking-[-0.02em] sm:text-3xl">
                    {limit.title}
                  </h3>
                  <p className="mt-2 max-w-sm text-sm leading-relaxed text-white/50">{limit.body}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* ── 10 / PRICING ─────────────────────────────────── */}
        <section id="pricing" className="border-b border-ink/10">
          <div className="mx-auto max-w-[1360px] px-6 py-24 sm:px-10 sm:py-32">
            <div className="flex flex-col gap-6 sm:flex-row sm:items-end sm:justify-between">
              <div data-reveal>
                <p className="mb-5 flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.18em] text-ink/45">
                  <span className="h-2 w-2 bg-signal-yellow" />
                  10 — Pricing
                </p>
                <h2 className="heading-lg">Simple pricing.</h2>
              </div>
              <a
                href="/pricing"
                className="inline-flex items-center gap-2 text-sm font-semibold text-ink no-underline transition-opacity hover:opacity-60"
              >
                Compare all plans <span aria-hidden="true">→</span>
              </a>
            </div>

            <div className="mt-14 border-t border-ink">
              {PLANS.map((plan) => (
                <div
                  key={plan.name}
                  className="grid grid-cols-[1fr_auto] items-baseline gap-3 border-b border-ink/10 py-6 sm:grid-cols-[260px_1fr_auto] sm:gap-8"
                  data-reveal
                >
                  <span className="font-display text-2xl font-semibold tracking-[-0.02em]">
                    {plan.name}
                  </span>
                  <span className="hidden text-sm text-ink/45 sm:block">{plan.desc}</span>
                  <span className="whitespace-nowrap font-display text-3xl font-bold tracking-[-0.03em]">
                    {plan.price}
                    <span className="text-sm font-medium text-ink/35">{plan.period}</span>
                  </span>
                  <span className="col-span-2 -mt-2 text-sm text-ink/45 sm:hidden">
                    {plan.desc}
                  </span>
                </div>
              ))}
            </div>

            <div className="mt-10 flex flex-col gap-6 sm:flex-row sm:items-center sm:justify-between">
              <p className="max-w-md text-xs leading-relaxed text-ink/40">
                Early access. Plans and limits may change. [TODO: confirm pricing before launch]
              </p>
              <a href="/downloads" className="btn-primary self-start no-underline sm:self-auto">
                Download the app
              </a>
            </div>
          </div>
        </section>
      </main>

      <Footer />
    </div>
  );
}
