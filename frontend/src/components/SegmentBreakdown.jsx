/**
 * SegmentBreakdown — tabular view of every speed segment in the selected route.
 *
 * Shows: segment #, polyline point range, speed category with badge, and color swatch.
 * This is where researchers can inspect the raw per-segment data from the API.
 */
const CATEGORY_META = {
  NORMAL:      { label: "Normal",      bg: "bg-traffic-normal/10", text: "text-traffic-normal", border: "border-traffic-normal/30", dot: "#22c55e" },
  SLOW:        { label: "Slow",        bg: "bg-traffic-slow/10",   text: "text-traffic-slow",   border: "border-traffic-slow/30",   dot: "#f59e0b" },
  TRAFFIC_JAM: { label: "Traffic Jam", bg: "bg-traffic-jam/10",    text: "text-traffic-jam",    border: "border-traffic-jam/30",    dot: "#ef4444" },
  UNSPECIFIED: { label: "Unknown",     bg: "bg-slate-800/50",      text: "text-slate-400",      border: "border-slate-700",         dot: "#94a3b8" },
};

export default function SegmentBreakdown({ route }) {
  if (!route) return null;

  const meta = CATEGORY_META;

  return (
    <div className="glass rounded-2xl p-5 shadow-card animate-slide-up">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-sm font-semibold text-white">
            Segment Breakdown — Route {route.route_id}
          </h3>
          <p className="text-[11px] text-slate-500 mt-0.5">
            {route.segments.length} traffic zones · {route.description}
          </p>
        </div>
        {/* Summary pills */}
        <div className="flex gap-1.5 flex-wrap justify-end">
          <span className="text-[10px] px-2 py-0.5 rounded-full bg-traffic-normal/10 text-traffic-normal border border-traffic-normal/30 font-medium">
            🟢 {route.normal_pct}%
          </span>
          <span className="text-[10px] px-2 py-0.5 rounded-full bg-traffic-slow/10 text-traffic-slow border border-traffic-slow/30 font-medium">
            🟡 {route.slow_pct}%
          </span>
          <span className="text-[10px] px-2 py-0.5 rounded-full bg-traffic-jam/10 text-traffic-jam border border-traffic-jam/30 font-medium">
            🔴 {route.jam_pct}%
          </span>
        </div>
      </div>

      {route.segments.length === 0 ? (
        <div className="text-center py-8 text-slate-500 text-sm">
          No segment data available for this route.
          <p className="text-xs mt-1 text-slate-600">
            The Google Routes API may not have returned speedReadingIntervals.
          </p>
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="text-slate-500 uppercase tracking-wider text-[10px]">
                <th className="text-left pb-2 pr-3 font-medium">Seg #</th>
                <th className="text-left pb-2 pr-3 font-medium">Polyline Points</th>
                <th className="text-left pb-2 pr-3 font-medium">Span</th>
                <th className="text-left pb-2 font-medium">Speed Category</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border/50">
              {route.segments.map(seg => {
                const m = meta[seg.speed_category] || meta.UNSPECIFIED;
                const span = seg.end_idx - seg.start_idx;
                return (
                  <tr key={seg.segment_id} className="hover:bg-bg-hover/50 transition-colors">
                    <td className="py-2 pr-3 font-mono text-slate-400">
                      #{seg.segment_id + 1}
                    </td>
                    <td className="py-2 pr-3 font-mono text-slate-300">
                      {seg.start_idx} → {seg.end_idx}
                    </td>
                    <td className="py-2 pr-3 text-slate-400">
                      {span} pts
                    </td>
                    <td className="py-2">
                      <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg border font-medium text-[11px] ${m.bg} ${m.text} ${m.border}`}>
                        <span className="w-2 h-2 rounded-full flex-shrink-0" style={{ backgroundColor: m.dot }} />
                        {m.label}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      <p className="text-[10px] text-slate-600 mt-3 pt-3 border-t border-border">
        Data source: Google Routes API speedReadingIntervals (TRAFFIC_AWARE).
        Indices correspond to decoded encoded polyline points.
      </p>
    </div>
  );
}
