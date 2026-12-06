import data from "../model_comparison.json";

// model_comparison.json is produced by `python evaluate_models.py` in the backend folder.
// Copy it into your frontend `src/` folder (next to main.jsx) and re-copy it if you re-run the script.

const fmt = (v) => Number(v).toFixed(3);

export default function ModelComparisonTable() {
  return (
    <section className="rounded-2xl border border-border bg-bg-card p-5 shadow-card">
      <h2 className="text-lg font-semibold text-white">
        Table III. Delay-multiplier prediction on held-out data
      </h2>
      <p className="mt-1 text-sm text-slate-400">
        {data.dataset}: {data.n_train} training and {data.n_test} test records, one shared split for all models.
      </p>

      <div className="mt-4 overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b border-border text-slate-400">
              <th className="py-2 pr-4 font-medium">Model</th>
              <th className="py-2 px-3 text-right font-medium">R²</th>
              <th className="py-2 px-3 text-right font-medium">MAE</th>
              <th className="py-2 pl-3 text-right font-medium">RMSE</th>
            </tr>
          </thead>
          <tbody>
            {data.models.map((m) => (
              <tr
                key={m.name}
                className={`border-b border-border/60 ${
                  m.proposed ? "bg-accent-glow font-semibold text-white" : "text-slate-200"
                }`}
              >
                <td className="py-2 pr-4">{m.name}</td>
                <td className="py-2 px-3 text-right font-mono">{fmt(m.r2)}</td>
                <td className="py-2 px-3 text-right font-mono">{fmt(m.mae)}</td>
                <td className="py-2 pl-3 text-right font-mono">{fmt(m.rmse)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <p className="mt-3 text-xs leading-relaxed text-slate-400">
        MAE and RMSE are in multiplier units. {data.note}
      </p>
    </section>
  );
}
