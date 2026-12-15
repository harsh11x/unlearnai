const ITEMS = [
  "Import a pretrained model",
  "Remove redundant weights",
  "Export a smaller file",
  "Run it locally",
  "Safetensors",
  "PyTorch",
  "GGUF",
  "Model folders",
];

const MARKS = ["bg-signal-red", "bg-signal-yellow", "bg-signal-green"];

export default function Ticker() {
  const row = [...ITEMS, ...ITEMS];
  return (
    <div
      aria-hidden="true"
      className="overflow-hidden border-b border-ink/10 bg-white py-5 select-none"
    >
      <div className="marquee-track">
        {row.map((item, i) => (
          <span
            key={i}
            className="flex shrink-0 items-center gap-6 pr-12 font-display text-xl font-medium tracking-[-0.02em] text-ink sm:text-2xl"
          >
            <span className={`inline-block h-2 w-2 ${MARKS[i % MARKS.length]}`} />
            {item}
          </span>
        ))}
      </div>
    </div>
  );
}
