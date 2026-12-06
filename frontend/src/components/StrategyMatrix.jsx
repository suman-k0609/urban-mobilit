import React from "react";

/**
 * StrategyMatrix Component
 * Presents the 4-way strategy comparison matching Table III of the paper:
 * - Strategies: Fastest Route, Provider Fuel-Efficient, Proposed (Balanced), Proposed (Eco)
 * - Columns: Strategy, Route ID, Time (min), Delay (%), CO₂ (kg), Exposure Proxy (P)
 * - Highlights recommended route and displays percentage savings vs Fastest Route baseline.
 */
export default function StrategyMatrix({ data, selectedRouteId, onSelectRoute }) {
  if (!data || !data.routes || data.routes.length === 0) {
    return null;
  }

  // Extract or derive 4 strategies
  const strategies = getStrategyItems(data);
  if (!strategies || strategies.length === 0) {
    return null;
  }

  const recommendedId = data.recommended_route_id;

  // Identify baseline (Fastest Route) and recommended strategy
  const fastestItem =
    strategies.find((s) => s.strategy_name.toLowerCase().includes("fastest")) || strategies[0];
  const recommendedItem =
    strategies.find((s) => s.route_id === recommendedId && s.strategy_name.includes("Proposed")) ||
    strategies.find((s) => s.route_id === recommendedId) ||
    strategies.find((s) => s.strategy_name.includes("Balanced")) ||
    strategies[0];

  // Calculate percentage savings of recommended vs fastest baseline
  const savings = calculateSavings(fastestItem, recommendedItem);

  return (
    <div className="bg-slate-900/90 backdrop-blur-md rounded-xl border border-slate-700/80 p-5 text-slate-100 shadow-xl flex flex-col gap-4">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-3">
        <div>
          <h3 className="font-bold text-base text-emerald-400 flex items-center gap-2">
            <span>📊</span> Multi-Strategy Comparison Matrix
          </h3>
          <p className="text-xs text-slate-400">
            Benchmarking Navigation Strategies (Paper Table III: Fastest vs Provider vs Proposed MOO)
          </p>
        </div>
        <span className="text-[11px] font-mono bg-purple-950/80 text-purple-300 border border-purple-500/40 px-2.5 py-1 rounded-full font-semibold">
          Table III Evaluation
        </span>
      </div>

      {/* Percentage Savings Banner */}
      {savings && (
        <div className="bg-slate-800/80 rounded-xl p-3 border border-emerald-500/30 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs">
          <div className="flex items-center gap-2">
            <span className="text-sm">🎯</span>
            <div>
              <div className="font-bold text-emerald-300">
                Recommended Route Savings{" "}
                <span className="text-slate-400 font-normal">
                  (Route {recommendedItem.route_id} vs {fastestItem.route_id} Fastest)
                </span>
              </div>
              <div className="text-[11px] text-slate-400">
                Multi-objective trade-off over baseline speed-first routing
              </div>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`px-2.5 py-1 rounded-lg border font-mono font-bold text-[11px] flex items-center gap-1 ${
                Math.abs(savings.co2Pct) < 0.05
                  ? "bg-slate-800 border-slate-700 text-slate-300"
                  : savings.co2Pct > 0
                  ? "bg-emerald-950/90 border-emerald-500/50 text-emerald-300"
                  : "bg-rose-950/80 border-rose-500/40 text-rose-300"
              }`}
            >
              <span>🌱 CO₂:</span>
              <span>{formatSavingsPct(savings.co2Pct)}</span>
            </span>

            <span
              className={`px-2.5 py-1 rounded-lg border font-mono font-bold text-[11px] flex items-center gap-1 ${
                Math.abs(savings.exposurePct) < 0.05
                  ? "bg-slate-800 border-slate-700 text-slate-300"
                  : savings.exposurePct > 0
                  ? "bg-cyan-950/90 border-cyan-500/50 text-cyan-300"
                  : "bg-rose-950/80 border-rose-500/40 text-rose-300"
              }`}
            >
              <span>🛡️ Exposure (P):</span>
              <span>{formatSavingsPct(savings.exposurePct)}</span>
            </span>

            <span
              className={`px-2.5 py-1 rounded-lg border font-mono font-bold text-[11px] flex items-center gap-1 ${
                Math.abs(savings.delayPct) < 0.05
                  ? "bg-slate-800 border-slate-700 text-slate-300"
                  : savings.delayPct > 0
                  ? "bg-purple-950/90 border-purple-500/50 text-purple-300"
                  : "bg-amber-950/80 border-amber-500/40 text-amber-300"
              }`}
            >
              <span>⏱️ Delay:</span>
              <span>{formatSavingsPct(savings.delayPct)}</span>
            </span>
          </div>
        </div>
      )}

      {/* Table */}
      <div className="overflow-x-auto rounded-lg border border-slate-800">
        <table className="w-full text-xs text-left">
          <thead className="bg-slate-800/90 text-slate-300 uppercase tracking-wider text-[10px] font-semibold border-b border-slate-700">
            <tr>
              <th scope="col" className="px-3 py-2.5">Strategy</th>
              <th scope="col" className="px-3 py-2.5 text-center">Route ID</th>
              <th scope="col" className="px-3 py-2.5 text-right">Time (min)</th>
              <th scope="col" className="px-3 py-2.5 text-right">Delay (%)</th>
              <th scope="col" className="px-3 py-2.5 text-right">CO₂ (kg)</th>
              <th scope="col" className="px-3 py-2.5 text-right">Exposure Proxy (P)</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60 font-mono">
            {strategies.map((item, idx) => {
              const isRec = item.route_id === recommendedId || item.strategy_name.includes("Balanced");
              const isSelected = item.route_id === selectedRouteId;
              const meta = getStrategyMeta(item.strategy_name);

              return (
                <tr
                  key={`${item.strategy_name}-${idx}`}
                  onClick={() => onSelectRoute && onSelectRoute(item.route_id)}
                  className={`cursor-pointer transition-colors ${
                    isSelected
                      ? "bg-emerald-950/40 ring-1 ring-inset ring-emerald-500/60"
                      : isRec
                      ? "bg-slate-800/60 hover:bg-slate-800/90"
                      : "hover:bg-slate-800/40"
                  }`}
                >
                  <td className="px-3 py-2.5 font-sans">
                    <div className="flex items-center gap-2">
                      <span className="text-base">{meta.icon}</span>
                      <div>
                        <div className="font-semibold text-slate-100 flex items-center gap-1.5">
                          <span>{item.strategy_name}</span>
                          {isRec && (
                            <span className="text-[9px] bg-emerald-950 text-emerald-300 border border-emerald-500/50 px-1.5 py-0.2 rounded-full font-bold">
                              ⭐ Recommended
                            </span>
                          )}
                        </div>
                        <div className="text-[10px] text-slate-400 font-normal">{meta.description}</div>
                      </div>
                    </div>
                  </td>

                  <td className="px-3 py-2.5 text-center">
                    <span
                      className={`inline-block px-2 py-0.5 rounded text-xs font-bold ${
                        isSelected
                          ? "bg-emerald-600 text-white"
                          : "bg-slate-800 text-slate-300 border border-slate-700"
                      }`}
                    >
                      {item.route_id}
                    </span>
                  </td>

                  <td className="px-3 py-2.5 text-right text-slate-200">
                    {formatNumber(item.duration_min, 1)}
                  </td>

                  <td className="px-3 py-2.5 text-right">
                    <span
                      className={
                        item.delay_pct <= 10
                          ? "text-emerald-400"
                          : item.delay_pct <= 25
                          ? "text-amber-400"
                          : "text-rose-400"
                      }
                    >
                      {formatNumber(item.delay_pct, 1)}%
                    </span>
                  </td>

                  <td className="px-3 py-2.5 text-right text-emerald-400 font-semibold">
                    {formatNumber(item.co2_kg, 2)}
                  </td>

                  <td className="px-3 py-2.5 text-right text-cyan-300">
                    {formatNumber(item.pollution_index, 1)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <div className="flex items-center justify-between text-[11px] text-slate-500">
        <span>💡 Click any strategy row to select and visualize route polyline on map.</span>
        <span>Exposure Proxy P ∈ [10, 100] per Eq. (6)</span>
      </div>
    </div>
  );
}

function formatNumber(val, decimals = 1) {
  if (val === undefined || val === null || isNaN(val)) return "—";
  return Number(val).toFixed(decimals);
}

function formatSavingsPct(val) {
  if (val === undefined || val === null || isNaN(val)) return "0.0%";
  if (Math.abs(val) < 0.05) return "0.0%";
  return val > 0 ? `-${val.toFixed(1)}%` : `+${Math.abs(val).toFixed(1)}%`;
}

function getStrategyMeta(name = "") {
  const lower = name.toLowerCase();
  if (lower.includes("fastest")) {
    return { icon: "⚡", description: "Standard shortest travel-time routing" };
  }
  if (lower.includes("provider") || lower.includes("fuel")) {
    return { icon: "⛽", description: "Provider's reference eco-routing alternative" };
  }
  if (lower.includes("balanced")) {
    return { icon: "⚖️", description: "TOPSIS compromise (Time 30%, Eco 30%, Delay 20%, AQI 20%)" };
  }
  if (lower.includes("eco")) {
    return { icon: "🌿", description: "Aggressive decarbonization (Time 10%, Eco 70%, Delay 10%, AQI 10%)" };
  }
  return { icon: "📍", description: "Navigation Strategy" };
}

function calculateSavings(fastest, recommended) {
  if (!fastest || !recommended) return null;

  const fCo2 = Number(fastest.co2_kg || 0);
  const rCo2 = Number(recommended.co2_kg || 0);
  const fPoll = Number(fastest.pollution_index || 0);
  const rPoll = Number(recommended.pollution_index || 0);
  const fDelay = Number(fastest.delay_pct || 0);
  const rDelay = Number(recommended.delay_pct || 0);

  const co2Pct = fCo2 > 0 ? ((fCo2 - rCo2) / fCo2) * 100 : 0;
  const exposurePct = fPoll > 0 ? ((fPoll - rPoll) / fPoll) * 100 : 0;
  const delayPct = fDelay > 0 ? ((fDelay - rDelay) / fDelay) * 100 : 0;

  return {
    co2Pct,
    exposurePct,
    delayPct,
  };
}

function getStrategyItems(data) {
  if (data.strategy_comparison && Array.isArray(data.strategy_comparison) && data.strategy_comparison.length > 0) {
    return data.strategy_comparison.map((item) => ({
      strategy_name: item.strategy_name || "Strategy",
      route_id: item.route_id || "R1",
      duration_min: item.duration_min ?? item.time ?? 0,
      delay_pct: item.delay_pct ?? item.delay_percentage ?? 0,
      co2_kg: item.co2_kg ?? item.co2_emissions_kg ?? 0,
      pollution_index: item.pollution_index ?? item.pollution_exposure_index ?? 0,
    }));
  }

  // Fallback derivation from routes
  const routes = data.routes || [];
  if (routes.length === 0) return [];

  const fastest = [...routes].sort((a, b) => a.traffic_aware_duration_min - b.traffic_aware_duration_min)[0];
  const fuelEfficient =
    routes.find((r) => r.is_provider_fuel_efficient) ||
    [...routes].sort(
      (a, b) => (a.effective_co2_kg ?? a.co2_emissions_kg) - (b.effective_co2_kg ?? b.co2_emissions_kg)
    )[0];
  const balanced =
    routes.find((r) => r.route_id === data.recommended_route_id) ||
    [...routes].sort((a, b) => (b.moo_score || 0) - (a.moo_score || 0))[0];
  const eco = [...routes].sort(
    (a, b) => (a.effective_co2_kg ?? a.co2_emissions_kg) - (b.effective_co2_kg ?? b.co2_emissions_kg)
  )[0];

  return [
    {
      strategy_name: "Fastest Route",
      route_id: fastest.route_id,
      duration_min: fastest.traffic_aware_duration_min,
      delay_pct: fastest.delay_percentage,
      co2_kg: fastest.effective_co2_kg ?? fastest.co2_emissions_kg,
      pollution_index: fastest.pollution_exposure_index ?? 40.0,
    },
    {
      strategy_name: "Provider Fuel-Efficient",
      route_id: fuelEfficient.route_id,
      duration_min: fuelEfficient.traffic_aware_duration_min,
      delay_pct: fuelEfficient.delay_percentage,
      co2_kg: fuelEfficient.effective_co2_kg ?? fuelEfficient.co2_emissions_kg,
      pollution_index: fuelEfficient.pollution_exposure_index ?? 40.0,
    },
    {
      strategy_name: "Proposed (Balanced)",
      route_id: balanced.route_id,
      duration_min: balanced.traffic_aware_duration_min,
      delay_pct: balanced.delay_percentage,
      co2_kg: balanced.effective_co2_kg ?? balanced.co2_emissions_kg,
      pollution_index: balanced.pollution_exposure_index ?? 40.0,
    },
    {
      strategy_name: "Proposed (Eco)",
      route_id: eco.route_id,
      duration_min: eco.traffic_aware_duration_min,
      delay_pct: eco.delay_percentage,
      co2_kg: eco.effective_co2_kg ?? eco.co2_emissions_kg,
      pollution_index: eco.pollution_exposure_index ?? 40.0,
    },
  ];
}
