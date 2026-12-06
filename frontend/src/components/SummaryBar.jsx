/**
 * SummaryBar — shows the recommended route and key metrics at a glance.
 * Sits between the header and main content when results are available.
 */
import { LEVEL_COLORS } from "../utils";

export default function SummaryBar({ data }) {
  if (!data) return null;

  const rec = data.routes.find(r => r.route_id === data.recommended_route_id);
  const colors = rec ? (LEVEL_COLORS[rec.overall_traffic_level] || LEVEL_COLORS.MODERATE) : LEVEL_COLORS.MODERATE;

  return (
    <div className="glass rounded-2xl px-5 py-4 shadow-card border-border animate-fade-in">
      <div className="flex flex-wrap items-center gap-x-8 gap-y-3">

        {/* Recommendation */}
        <div className="flex items-center gap-3 min-w-0">
          <div className="w-8 h-8 rounded-xl bg-accent flex items-center justify-center text-sm font-bold text-white flex-shrink-0">
            {data.recommended_route_id}
          </div>
          <div className="min-w-0">
            <p className="text-xs text-slate-400">Recommended by TOPSIS (MOO Optimal)</p>
            <p className="text-sm font-semibold text-white truncate">
              {rec?.description || `Route ${data.recommended_route_id}`}
            </p>
          </div>
        </div>

        <div className="h-8 w-px bg-border hidden sm:block" />

        {/* Origin → Destination */}
        <div>
          <p className="text-xs text-slate-400">Route</p>
          <p className="text-sm font-medium text-white">
            <span className="text-accent-light">{data.origin}</span>
            <span className="text-slate-500 mx-2">→</span>
            <span className="text-cyan">{data.destination}</span>
          </p>
        </div>

        <div className="h-8 w-px bg-border hidden sm:block" />

        {/* Key numbers */}
        {rec && (
          <>
            <div>
              <p className="text-xs text-slate-400">ETA (with traffic)</p>
              <p className="text-sm font-bold text-white">{Math.round(rec.traffic_aware_duration_min)} min</p>
            </div>
            <div>
              <p className="text-xs text-slate-400">Free-flow baseline</p>
              <p className="text-sm font-bold text-slate-300">{Math.round(rec.free_flow_duration_min)} min</p>
            </div>
            <div>
              <p className="text-xs text-slate-400">Delay</p>
              <p className={`text-sm font-bold ${
                rec.traffic_delay_min <= 2 ? "text-traffic-normal"
                : rec.traffic_delay_min <= 8 ? "text-traffic-slow"
                : "text-traffic-jam"
              }`}>
                +{Math.round(rec.traffic_delay_min)} min
              </p>
            </div>
            <div>
              <p className="text-xs text-slate-400">Traffic Level</p>
              <span className={`text-xs font-bold px-2 py-0.5 rounded-full border ${colors.text} ${colors.bg} ${colors.border}`}>
                {rec.overall_traffic_level}
              </span>
            </div>
          </>
        )}

        <div className="ml-auto text-right hidden lg:block">
          <p className="text-[10px] text-slate-600">Fetched at</p>
          <p className="text-[10px] text-slate-500 font-mono">
            {new Date(data.fetched_at).toLocaleTimeString()}
          </p>
        </div>
      </div>
    </div>
  );
}
