// Early-access facts only. Every value here is verified in the project, or is a placeholder.
const FACTS = [
  { value: "89", label: "Probes", sublabel: "in the capability test set" },
  { value: "24", label: "Categories", sublabel: "20 Python + 5 protected areas" },
  { value: "110", label: "Tests passing", sublabel: "on torch-free code paths" },
  { value: "[TODO]", label: "Real benchmark results", sublabel: "pending. See Benchmarks" },
];

export default function AnimatedStats() {
  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-0 border border-border">
      {FACTS.map((f) => (
        <div key={f.label} className="p-6 border-b md:border-b-0 md:border-r border-border last:border-r-0 text-center">
          <p className="font-display text-4xl md:text-5xl font-bold tracking-tight">{f.value}</p>
          <p className="font-display font-semibold text-sm mt-2">{f.label}</p>
          <p className="body-sm mt-1">{f.sublabel}</p>
        </div>
      ))}
    </div>
  );
}
