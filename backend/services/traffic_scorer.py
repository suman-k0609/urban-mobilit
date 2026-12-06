"""
Traffic Scoring Engine — Phase 1 of the Sustainability Scoring pipeline.

This is OUR system's contribution, separate from what the Google Routes API
provides.  The scorer takes raw route data and produces:

  • Per-segment speed categorisation with hex colours
  • Percentage breakdown (normal / slow / jam)
  • A traffic_score  [0–100]  (100 = no congestion, 0 = completely jammed)
  • A traffic_level  LOW | MODERATE | HEAVY | SEVERE
  • An honest traffic_delay computed as:
        TRAFFIC_AWARE duration − TRAFFIC_UNAWARE (free-flow) duration

Design rationale
────────────────
The penalty model weights SLOW at 0.40 and TRAFFIC_JAM at 0.80 per unit of
route length.  These weights were chosen based on typical speed ratios found
in urban traffic studies (SLOW ≈ 50–70 % of free-flow; JAM < 30 % of
free-flow) so that a fully-jammed route scores near 0 and a fully-clear
route scores 100.  Weights are parameterised for easy tuning / ablation.

References to later phases
───────────────────────────
traffic_score will be one input to the multi-objective Sustainability Engine
in Phase 3.  The w_traffic weight there will interact with CO₂, AQI, and
risk scores.  For Phase 1 we expose only the raw traffic metrics.
"""

from __future__ import annotations
from typing import Optional

# ─── Colour map ──────────────────────────────────────────────────────────────
SPEED_COLORS: dict[str, str] = {
    "NORMAL":      "#22c55e",   # green-500
    "SLOW":        "#f59e0b",   # amber-500
    "TRAFFIC_JAM": "#ef4444",   # red-500
    "UNSPECIFIED": "#94a3b8",   # slate-400 (fallback)
}

# ─── Penalty weights (tunable) ───────────────────────────────────────────────
SLOW_PENALTY:  float = 0.40
JAM_PENALTY:   float = 0.80

# ─── Level thresholds (traffic_score) ────────────────────────────────────────
LEVEL_THRESHOLDS = [
    (75, "LOW"),
    (50, "MODERATE"),
    (25, "HEAVY"),
    (0,  "SEVERE"),
]


def _score_to_level(score: int) -> str:
    for threshold, label in LEVEL_THRESHOLDS:
        if score >= threshold:
            return label
    return "SEVERE"


def _parse_intervals(raw_intervals: list[dict]) -> list[dict]:
    """
    Normalise Google's speedReadingIntervals.

    Google omits startPolylinePointIndex when it is 0, so we default it.
    Intervals are guaranteed to be contiguous and cover the whole polyline.
    """
    parsed = []
    for i, interval in enumerate(raw_intervals):
        parsed.append({
            "start_idx": interval.get("startPolylinePointIndex", 0),
            "end_idx":   interval.get("endPolylinePointIndex", 0),
            "speed_category": interval.get("speed", "UNSPECIFIED"),
        })
    return parsed


def score_route(raw_route: dict) -> dict:
    """
    Given a raw route dict from google_routes.parse_routes(), compute all
    traffic metrics and return a dict ready to be cast to RouteResult.

    Key calculation (as corrected in design review):

        traffic_delay_min = traffic_aware_duration_min
                          − free_flow_duration_min

    where free_flow_duration_min comes from the TRAFFIC_UNAWARE API call,
    NOT from routes.duration of the TRAFFIC_AWARE call.
    """
    route_id = chr(65 + raw_route["index"])   # 0→A, 1→B, 2→C

    # ── Duration maths ──────────────────────────────────────────────────────
    aware_min   = raw_route["aware_seconds"]   / 60.0
    unaware_sec = raw_route["unaware_seconds"]

    if unaware_sec is not None:
        free_flow_min = unaware_sec / 60.0
    else:
        # Fallback: no UNAWARE baseline for this route index.
        # Estimate free-flow duration from distance at a conservative
        # 40 km/h urban free-flow speed.
        distance_km = raw_route["distance_meters"] / 1000.0
        free_flow_min = (distance_km / 40.0) * 60.0

    traffic_delay_min = max(0.0, aware_min - free_flow_min)
    delay_percentage  = (
        round((traffic_delay_min / free_flow_min) * 100, 1)
        if free_flow_min > 0 else 0.0
    )

    # ── Segment classification ───────────────────────────────────────────────
    raw_intervals = raw_route.get("speed_intervals", [])
    intervals     = _parse_intervals(raw_intervals)

    segments = []
    for i, iv in enumerate(intervals):
        cat = iv["speed_category"]
        segments.append({
            "segment_id":     i,
            "start_idx":      iv["start_idx"],
            "end_idx":        iv["end_idx"],
            "speed_category": cat,
            "color":          SPEED_COLORS.get(cat, SPEED_COLORS["UNSPECIFIED"]),
        })

    # ── Percentage breakdown (weighted by polyline-point count) ─────────────
    normal_pts = slow_pts = jam_pts = 0
    for iv in intervals:
        length = max(1, iv["end_idx"] - iv["start_idx"])
        cat    = iv["speed_category"]
        if cat == "NORMAL":
            normal_pts += length
        elif cat == "SLOW":
            slow_pts += length
        elif cat == "TRAFFIC_JAM":
            jam_pts += length

    # If no congestion intervals are reported, default to 100% normal/clear
    if not intervals or (slow_pts == 0 and jam_pts == 0 and normal_pts == 0):
        normal_pct = 100.0
        slow_pct = 0.0
        jam_pct = 0.0
        slow_frac = 0.0
        jam_frac = 0.0
    else:
        total_pts = max(normal_pts + slow_pts + jam_pts, 1)
        normal_pct = round((normal_pts / total_pts) * 100, 1)
        slow_pct   = round((slow_pts   / total_pts) * 100, 1)
        jam_pct    = round((jam_pts    / total_pts) * 100, 1)
        slow_frac  = slow_pts / total_pts
        jam_frac   = jam_pts  / total_pts

    # ── Traffic score ────────────────────────────────────────────────────────
    #
    #  penalty = slow_pct * SLOW_PENALTY + jam_pct * JAM_PENALTY
    #            (both expressed as fractions 0–1, not 0–100)
    #
    penalty    = (slow_frac * SLOW_PENALTY) + (jam_frac * JAM_PENALTY)
    raw_score  = (1.0 - penalty) * 100.0
    traffic_score = max(0, min(100, round(raw_score)))

    # ── Labels ───────────────────────────────────────────────────────────────
    eco_friendly = "FUEL_EFFICIENT" in raw_route.get("route_labels", [])

    return {
        "route_id":                    route_id,
        "description":                 raw_route.get("description", f"Route {route_id}"),
        "distance_km":                 round(raw_route["distance_meters"] / 1000.0, 2),
        # duration fields
        "traffic_aware_duration_min":  round(aware_min, 1),
        "free_flow_duration_min":      round(free_flow_min, 1),
        "traffic_delay_min":           round(traffic_delay_min, 1),
        "delay_percentage":            delay_percentage,
        # scoring
        "traffic_score":               traffic_score,
        "overall_traffic_level":       _score_to_level(traffic_score),
        # breakdown
        "segments":                    segments,
        "normal_pct":                  normal_pct,
        "slow_pct":                    slow_pct,
        "jam_pct":                     jam_pct,
        # misc
        "eco_friendly":                eco_friendly,
        "polyline":                    raw_route.get("polyline", ""),
    }


def score_all_routes(raw_routes: list[dict]) -> tuple[list[dict], str]:
    """
    Score every route and determine the recommended route (highest traffic_score).

    Returns (scored_routes, recommended_route_id).
    """
    scored = [score_route(r) for r in raw_routes]
    best   = max(scored, key=lambda r: r["traffic_score"])
    return scored, best["route_id"]
