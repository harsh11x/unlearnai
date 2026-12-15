const COLUMNS = ["Model", "Hardware", "Size before → after", "VRAM", "Quality metric"];

const ROWS = [
  ["[TODO: model]", "[TODO: hardware]", "[TODO: before → after]", "[TODO: VRAM]", "[TODO: metric + dataset]"],
  ["[TODO: model]", "[TODO: hardware]", "[TODO: before → after]", "[TODO: VRAM]", "[TODO: metric + dataset]"],
  ["[TODO: model]", "[TODO: hardware]", "[TODO: before → after]", "[TODO: VRAM]", "[TODO: metric + dataset]"],
];

export default function Benchmarks() {
  return (
    <div className="mt-12 overflow-x-auto scroll-x-mobile" data-reveal>
      <table className="w-full min-w-[820px] border-collapse text-left">
        <caption className="sr-only">
          Benchmark table. Rows are placeholders until real measurements are published.
        </caption>
        <thead>
          <tr className="border-b border-ink">
            {COLUMNS.map((label) => (
              <th
                key={label}
                scope="col"
                className="whitespace-nowrap py-4 pr-8 text-[11px] font-semibold uppercase tracking-[0.14em] text-ink/45"
              >
                {label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {ROWS.map((row, rowIndex) => (
            <tr
              key={rowIndex}
              className="border-b border-ink/10 transition-colors duration-200 hover:bg-surface"
            >
              {row.map((cell, cellIndex) => (
                <td
                  key={cellIndex}
                  className="whitespace-nowrap py-5 pr-8 font-mono text-xs text-ink/45"
                >
                  {cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
