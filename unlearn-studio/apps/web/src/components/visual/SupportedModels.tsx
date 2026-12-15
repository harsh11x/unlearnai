// Status is a claim about the software. Only "Supported" means tested end to end.
// [TODO: confirm each status against the test suite before launch]
const MODELS = [
  { name: "LLaMA 2", org: "Meta", params: "7B / 13B / 70B", status: "Planned" },
  { name: "Mistral 7B", org: "Mistral AI", params: "7B", status: "Planned" },
  { name: "CodeLlama", org: "Meta", params: "7B / 13B / 34B", status: "Planned" },
  { name: "Falcon", org: "TII", params: "7B / 40B", status: "Planned" },
  { name: "Phi-2", org: "Microsoft", params: "2.7B", status: "Planned" },
  { name: "Gemma", org: "Google", params: "2B / 7B", status: "Planned" },
  { name: "Qwen 2", org: "Alibaba", params: "0.5B–72B", status: "Experimental" },
  { name: "DeepSeek", org: "DeepSeek", params: "7B / 67B", status: "Experimental" },
];

const STATUS_STYLE: Record<string, string> = {
  Supported: "text-highlight border-highlight/30",
  Experimental: "text-text border-border",
  Planned: "text-text-subtle border-border",
};

export default function SupportedModels() {
  return (
    <div className="border border-border">
      <div className="overflow-x-auto">
        <table className="w-full text-left">
          <caption className="sr-only">Model families and their support status</caption>
          <thead>
            <tr className="border-b border-border">
              <th scope="col" className="p-3 mono text-[10px] text-text-subtle uppercase">Model</th>
              <th scope="col" className="p-3 mono text-[10px] text-text-subtle uppercase">Sizes</th>
              <th scope="col" className="p-3 mono text-[10px] text-text-subtle uppercase">Status</th>
            </tr>
          </thead>
          <tbody>
            {MODELS.map((m) => (
              <tr key={m.name} className="border-b border-border last:border-b-0">
                <td className="p-3">
                  <span className="font-display font-bold text-sm">{m.name}</span>
                  <span className="body-sm ml-2">{m.org}</span>
                </td>
                <td className="p-3 mono text-xs text-text-muted">{m.params}</td>
                <td className="p-3">
                  <span className={`mono text-[10px] font-bold tracking-wider uppercase px-2 py-0.5 border ${STATUS_STYLE[m.status]}`}>
                    {m.status}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="body-sm p-3 border-t border-border">
        No accuracy or speed figures are shown. They appear only when linked to a published benchmark.
        [TODO: add benchmark links per model]
      </p>
    </div>
  );
}
