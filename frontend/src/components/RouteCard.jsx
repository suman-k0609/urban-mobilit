import TrafficBadge from "./TrafficBadge";

export default function RouteCard({ route, isSelected, isRecommended, onSelect }) {
  const mooScore = route.moo_score ? route.moo_score.toFixed(1) : "50.0";
  const tags = route.route_tags || [];
  const isBus =
    route.powertrain_label?.toLowerCase().includes("bus") ||
    (route.effective_co2_kg !== undefined &&
      route.effective_co2_kg > 0 &&
      route.effective_co2_kg !== route.co2_emissions_kg) ||
    route.description?.toLowerCase().includes("bus");

  return (
    <div
      onClick={onSelect}
      className={`rounded-xl p-4 cursor-pointer transition-all duration-300 border text-slate-100 ${
        isSelected
          ? "bg-slate-800/95 border-emerald-500 shadow-lg shadow-emerald-500/10 ring-1 ring-emerald-500/50"
          : "bg-slate-900/80 border-slate-800 hover:border-slate-700 hover:bg-slate-800/60"
      }`}
    >
      {/* Header */}
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-3">
          <div
            className={`w-9 h-9 rounded-lg flex items-center justify-center font-bold text-sm ${
              isSelected ? "bg-emerald-600 text-white" : "bg-slate-800 text-slate-300 border border-slate-700"
            }`}
          >
            {route.route_id}
          </div>
          <div>
            <h4 className="font-bold text-sm text-slate-100 leading-tight">
              {route.description || `Route ${route.route_id}`}
            </h4>
            <div className="flex flex-wrap items-center gap-2 text-xs text-slate-400 mt-0.5">
              <span>{route.distance_km} km</span>
              <span>•</span>
              <span className="text-emerald-400 font-semibold">{route.co2_emissions_kg} kg CO₂</span>
              {isBus && (
                <span
                  className="text-[10px] bg-emerald-950/90 text-emerald-300 px-1.5 py-0.5 rounded border border-emerald-500/40 font-mono font-semibold"
                  title="Per-passenger CO₂ footprint (N=25 capacity)"
                >
                  👥 {route.effective_co2_kg != null ? Number(route.effective_co2_kg).toFixed(3) : (route.co2_emissions_kg / 25).toFixed(3)} kg/pax
                </span>
              )}
              <span>•</span>
              <TrafficBadge level={route.overall_traffic_level} size="xs" />
            </div>
          </div>
        </div>

        <div className="flex flex-col items-end gap-1">
          <div className="flex items-center gap-1.5">
            <span className="text-xs font-bold text-purple-400 font-mono bg-purple-950/80 px-2 py-0.5 rounded border border-purple-500/40">
              MOO: {mooScore}
            </span>
          </div>
          {isRecommended && (
            <span className="text-[10px] bg-emerald-950/80 text-emerald-300 px-1.5 py-0.5 rounded border border-emerald-500/40 font-semibold">
              ⭐ Recommended
            </span>
          )}
          {route.is_pareto_optimal && (
            <span className="text-[10px] bg-amber-950/80 text-amber-300 px-1.5 py-0.5 rounded border border-amber-500/40 font-semibold">
              Pareto Optimal
            </span>
          )}
          {route.is_provider_fuel_efficient && (
            <span className="text-[10px] bg-teal-950/90 text-teal-300 px-1.5 py-0.5 rounded border border-teal-500/40 font-semibold flex items-center gap-1 shadow-sm">
              <span>🌱</span> Provider Fuel-Efficient
            </span>
          )}
        </div>
      </div>

      {/* Tags */}
      {tags.length > 0 && (
        <div className="flex flex-wrap gap-1.5 mb-3">
          {tags.map((tag) => (
            <span
              key={tag}
              className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${
                tag === "MOO Optimal"
                  ? "bg-purple-900/60 border-purple-400 text-purple-200"
                  : tag === "Eco-Greenest"
                  ? "bg-emerald-900/60 border-emerald-400 text-emerald-200"
                  : tag === "Fastest Route"
                  ? "bg-blue-900/60 border-blue-400 text-blue-200"
                  : tag === "Provider Fuel-Efficient"
                  ? "bg-teal-900/60 border-teal-400 text-teal-200"
                  : "bg-slate-800 border-slate-700 text-slate-300"
              }`}
            >
              {tag}
            </span>
          ))}
        </div>
      )}

      {/* Durations Grid */}
      <div className="bg-slate-950/60 rounded-lg p-2.5 mb-3 border border-slate-800/80 grid grid-cols-3 gap-2 text-center text-xs">
        <div>
          <div className="text-[10px] text-slate-400 font-medium">Live ETA</div>
          <div className="font-bold text-white text-sm">{Math.round(route.traffic_aware_duration_min)} min</div>
          <div className="text-[9px] text-slate-500">API Aware</div>
        </div>

        <div className="border-x border-slate-800">
          <div className="text-[10px] text-slate-400 font-medium">ML Predicted</div>
          <div className="font-bold text-cyan-300 text-sm">{Math.round(route.predicted_duration_min)} min</div>
          <div className="text-[9px] text-slate-500">Scikit-Learn</div>
        </div>

        <div>
          <div className="text-[10px] text-slate-400 font-medium">Delay</div>
          <div
            className={`font-bold text-sm ${
              route.traffic_delay_min <= 3
                ? "text-emerald-400"
                : route.traffic_delay_min <= 8
                ? "text-amber-400"
                : "text-rose-400"
            }`}
          >
            +{Math.round(route.traffic_delay_min)} min
          </div>
          <div className="text-[9px] text-slate-500">{route.delay_percentage}% slowdown</div>
        </div>
      </div>

      {/* Segment Breakdown */}
      <div className="space-y-1">
        <div className="h-1.5 rounded-full overflow-hidden flex bg-slate-800">
          {route.normal_pct > 0 && (
            <div style={{ width: `${route.normal_pct}%` }} className="bg-emerald-500 h-full" />
          )}
          {route.slow_pct > 0 && (
            <div style={{ width: `${route.slow_pct}%` }} className="bg-amber-500 h-full" />
          )}
          {route.jam_pct > 0 && (
            <div style={{ width: `${route.jam_pct}%` }} className="bg-rose-500 h-full" />
          )}
        </div>
        <div className="flex justify-between text-[10px] text-slate-400 font-mono">
          <span>🟢 {route.normal_pct}% clear</span>
          <span>🟡 {route.slow_pct}% slow</span>
          <span>🔴 {route.jam_pct}% jam</span>
        </div>
      </div>
    </div>
  );
}
