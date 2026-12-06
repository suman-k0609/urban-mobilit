/**
 * TrafficBadge — reusable colored badge for traffic levels and speed categories.
 *
 * Accepts both TrafficLevel values (LOW / MODERATE / HEAVY / SEVERE)
 * and SpeedCategory values (NORMAL / SLOW / TRAFFIC_JAM / UNSPECIFIED)
 * so the same component works in RouteCard, SegmentBreakdown, and SummaryBar.
 *
 * Props
 * ─────
 *   level      {string}  — traffic level or speed category key
 *   showEmoji  {boolean} — whether to prefix the colored circle emoji (default: true)
 *   size       {"xs"|"sm"|"md"} — badge size (default: "sm")
 */

const META = {
  // Traffic Levels (from TrafficLevel enum)
  LOW:         { emoji: "🟢", label: "LOW",         cls: "bg-traffic-normal/10 text-traffic-normal border-traffic-normal/30" },
  MODERATE:    { emoji: "🟡", label: "MODERATE",     cls: "bg-traffic-slow/10   text-traffic-slow   border-traffic-slow/30"   },
  HEAVY:       { emoji: "🔴", label: "HEAVY",        cls: "bg-traffic-jam/10    text-traffic-jam    border-traffic-jam/30"    },
  SEVERE:      { emoji: "🔴", label: "SEVERE",       cls: "bg-traffic-jam/10    text-traffic-jam    border-traffic-jam/30"    },

  // Speed Categories (from SpeedCategory enum)
  NORMAL:      { emoji: "🟢", label: "Normal",       cls: "bg-traffic-normal/10 text-traffic-normal border-traffic-normal/30" },
  SLOW:        { emoji: "🟡", label: "Slow",         cls: "bg-traffic-slow/10   text-traffic-slow   border-traffic-slow/30"   },
  TRAFFIC_JAM: { emoji: "🔴", label: "Traffic Jam",  cls: "bg-traffic-jam/10    text-traffic-jam    border-traffic-jam/30"    },
  UNSPECIFIED: { emoji: "⚪", label: "Unknown",      cls: "bg-slate-800/50      text-slate-400      border-slate-700"         },
};

const SIZE_CLASS = {
  xs: "text-[10px] px-1.5 py-0.5 gap-0.5",
  sm: "text-xs    px-2.5  py-1   gap-1",
  md: "text-sm    px-3    py-1.5 gap-1.5",
};

export default function TrafficBadge({ level, showEmoji = true, size = "sm" }) {
  const meta      = META[level] || META.UNSPECIFIED;
  const sizeClass = SIZE_CLASS[size] || SIZE_CLASS.sm;

  return (
    <span
      className={`inline-flex items-center rounded-lg border font-semibold ${sizeClass} ${meta.cls}`}
      title={`Traffic: ${meta.label}`}
    >
      {showEmoji && <span aria-hidden="true">{meta.emoji}</span>}
      {meta.label}
    </span>
  );
}
