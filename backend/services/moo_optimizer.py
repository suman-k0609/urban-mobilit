"""
Multi-Objective Optimization (MOO) Framework (Objective 4).

Ranks candidate routes by jointly minimizing four conflicting objectives:
  1. Travel Time (min)
  2. Traffic Delay Percentage (%)
  3. CO2 Emissions (kg)
  4. Air Quality / Pollution Exposure Index

Algorithm:
  - Pareto Dominance Check: Identifies non-dominated candidate routes.
  - TOPSIS (Technique for Order Preference by Similarity to Ideal Solution):
    Normalizes decision matrix, applies user-defined preference weights
    (w_time, w_eco, w_traffic, w_pollution), and calculates relative closeness
    to the ideal solution.
"""

import math
import logging
from typing import List, Dict, Any, Tuple

logger = logging.getLogger(__name__)


def check_pareto_dominance(routes_metrics: List[Dict[str, float]]) -> List[bool]:
    """
    Given a list of routes with 4 minimization objectives:
      [time, delay_pct, co2_kg, pollution_index]
    Returns a list of booleans indicating if each route is Pareto-optimal.
    """
    n = len(routes_metrics)
    is_pareto = [True] * n

    for i in range(n):
        for j in range(n):
            if i == j:
                continue

            r_i = routes_metrics[i]
            r_j = routes_metrics[j]

            # Check if r_j dominates r_i
            # r_j dominates r_i if r_j is <= r_i on all metrics AND < on at least one metric
            j_no_worse = (
                r_j["time"] <= r_i["time"] and
                r_j["delay_pct"] <= r_i["delay_pct"] and
                r_j["co2_kg"] <= r_i["co2_kg"] and
                r_j["pollution_index"] <= r_i["pollution_index"]
            )
            j_strictly_better = (
                r_j["time"] < r_i["time"] or
                r_j["delay_pct"] < r_i["delay_pct"] or
                r_j["co2_kg"] < r_i["co2_kg"] or
                r_j["pollution_index"] < r_i["pollution_index"]
            )

            if j_no_worse and j_strictly_better:
                is_pareto[i] = False
                break

    return is_pareto


def compute_topsis_scores(
    routes_metrics: List[Dict[str, float]],
    weights: Dict[str, float],
) -> List[float]:
    """
    Compute TOPSIS closeness score (0.0 to 100.0) for each candidate route.

    weights dict keys: 'w_time', 'w_eco', 'w_traffic', 'w_pollution' (sum to ~1.0)
    """
    n = len(routes_metrics)
    if n == 0:
        return []
    if n == 1:
        return [100.0]

    w_time = max(0.01, weights.get("w_time", 0.30))
    w_eco = max(0.01, weights.get("w_eco", 0.30))
    w_traffic = max(0.01, weights.get("w_traffic", 0.20))
    w_pollution = max(0.01, weights.get("w_pollution", 0.20))

    # Normalize weights vector
    total_w = w_time + w_eco + w_traffic + w_pollution
    w_time /= total_w
    w_eco /= total_w
    w_traffic /= total_w
    w_pollution /= total_w

    # Step A: Build Decision Matrix X [n x 4]
    X_time = [r["time"] for r in routes_metrics]
    X_delay = [r["delay_pct"] for r in routes_metrics]
    X_co2 = [r["co2_kg"] for r in routes_metrics]
    X_poll = [r["pollution_index"] for r in routes_metrics]

    # Step B: Vector Normalization denominators
    denom_time = math.sqrt(sum(x ** 2 for x in X_time)) or 1.0
    denom_delay = math.sqrt(sum(x ** 2 for x in X_delay)) or 1.0
    denom_co2 = math.sqrt(sum(x ** 2 for x in X_co2)) or 1.0
    denom_poll = math.sqrt(sum(x ** 2 for x in X_poll)) or 1.0

    # Step C: Weighted Normalized Matrix V [n x 4]
    V = []
    for i in range(n):
        V.append([
            (X_time[i] / denom_time) * w_time,
            (X_delay[i] / denom_delay) * w_traffic,
            (X_co2[i] / denom_co2) * w_eco,
            (X_poll[i] / denom_poll) * w_pollution,
        ])

    # Step D: Positive Ideal Solution (A+) and Negative Ideal Solution (A-)
    # Since all 4 are cost criteria (to be MINIMIZED):
    # A+ = min values across columns, A- = max values across columns
    A_plus = [min(V[i][j] for i in range(n)) for j in range(4)]
    A_minus = [max(V[i][j] for i in range(n)) for j in range(4)]

    # Step E: Euclidean Distances to A+ and A-
    scores = []
    for i in range(n):
        d_plus = math.sqrt(sum((V[i][j] - A_plus[j]) ** 2 for j in range(4)))
        d_minus = math.sqrt(sum((V[i][j] - A_minus[j]) ** 2 for j in range(4)))

        if (d_plus + d_minus) == 0:
            c_i = 1.0
        else:
            c_i = d_minus / (d_plus + d_minus)

        scores.append(round(c_i * 100.0, 1))

    return scores


class MooOptimizationResult(tuple):
    """Tuple subclass preserving (sorted_routes, recommended_id) unpacking while carrying strategy_comparison."""
    def __new__(cls, sorted_routes, recommended_id, strategy_comparison=None):
        return super().__new__(cls, (sorted_routes, recommended_id))

    def __init__(self, sorted_routes, recommended_id, strategy_comparison=None):
        self.strategy_comparison = strategy_comparison or []


def _compute_route_metrics(routes: List[Dict[str, Any]]) -> List[Dict[str, float]]:
    """
    Synthesize Air Quality Pollution Exposure Index Eq. (6) and build TOPSIS metrics matrix.
    Eq. (6): P = clamp(25 + 55 f_j + 0.40 L, 10, 100), where f_j = jam_pct / 100.0 and L = distance_km.
    Uses effective_co2_kg for fair per-passenger evaluation of public transit (e.g. BUS).
    """
    routes_metrics = []
    for r in routes:
        jam_pct = float(r.get("jam_pct") or 0.0)
        dist_km = float(r.get("distance_km") or 10.0)

        # Paper Eq. (6): P = clamp(25 + 55 f_j + 0.40 L, 10, 100)
        f_j = jam_pct / 100.0
        poll_val = 25.0 + (55.0 * f_j) + (0.40 * dist_km)
        poll_index = round(max(10.0, min(100.0, poll_val)), 1)
        r["pollution_exposure_index"] = poll_index

        co2_val = r.get("effective_co2_kg")
        if co2_val is None or co2_val == 0.0:
            co2_val = r.get("co2_emissions_kg", 2.5)

        pred_time = r.get("predicted_duration_min")
        aware_time = r.get("traffic_aware_duration_min")
        route_time = float(pred_time) if pred_time is not None else (float(aware_time) if aware_time is not None else 30.0)
        delay_pct = float(r.get("delay_percentage") or 0.0)

        metrics = {
            "time": route_time,
            "delay_pct": delay_pct,
            "co2_kg": float(co2_val or 0.0),
            "pollution_index": poll_index,
        }
        routes_metrics.append(metrics)
    return routes_metrics


def compute_strategy_comparison(routes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Compute strategy comparison list with 4 strategies matching paper Table III:
      a. "Fastest Route" (min duration)
      b. "Provider Fuel-Efficient" (route with is_provider_fuel_efficient, or fallback to min co2)
      c. "Proposed (Balanced)" (TOPSIS winner under weights 0.30, 0.30, 0.20, 0.20)
      d. "Proposed (Eco)" (TOPSIS winner under weights 0.10, 0.70, 0.10, 0.10)
    """
    if not routes:
        return []

    routes_metrics = _compute_route_metrics(routes)

    def _get_route_duration(r: Dict[str, Any]) -> float:
        val = r.get("traffic_aware_duration_min")
        if val is None:
            val = r.get("predicted_duration_min")
        return float(val) if val is not None else 9999.0

    def _get_route_co2(r: Dict[str, Any]) -> float:
        val = r.get("effective_co2_kg")
        if val is None:
            val = r.get("co2_emissions_kg")
        return float(val) if val is not None else 9999.0

    # a. Fastest Route (min duration)
    fastest_route = min(routes, key=_get_route_duration)

    # b. Provider Fuel-Efficient (route with is_provider_fuel_efficient or eco_friendly, or fallback to min co2)
    pfe_route = next(
        (r for r in routes if r.get("is_provider_fuel_efficient") or r.get("eco_friendly")),
        None
    )
    if pfe_route is None:
        pfe_route = min(routes, key=_get_route_co2)

    # c. Proposed (Balanced): TOPSIS winner under weights 0.30, 0.30, 0.20, 0.20
    balanced_weights = {"w_time": 0.30, "w_eco": 0.30, "w_traffic": 0.20, "w_pollution": 0.20}
    scores_balanced = compute_topsis_scores(routes_metrics, balanced_weights)
    balanced_idx = max(range(len(routes)), key=lambda i: scores_balanced[i])
    balanced_route = routes[balanced_idx]

    # d. Proposed (Eco): TOPSIS winner under weights 0.10, 0.70, 0.10, 0.10
    eco_weights = {"w_time": 0.10, "w_eco": 0.70, "w_traffic": 0.10, "w_pollution": 0.10}
    scores_eco = compute_topsis_scores(routes_metrics, eco_weights)
    eco_idx = max(range(len(routes)), key=lambda i: scores_eco[i])
    eco_route = routes[eco_idx]

    def _format_item(strategy_name: str, r: Dict[str, Any]) -> Dict[str, Any]:
        co2_val = r.get("effective_co2_kg")
        if co2_val is None or co2_val == 0.0:
            co2_val = r.get("co2_emissions_kg") or 0.0

        dur_val = r.get("traffic_aware_duration_min")
        if dur_val is None:
            dur_val = r.get("predicted_duration_min") or 0.0

        delay_val = r.get("delay_percentage")
        if delay_val is None:
            delay_val = 0.0

        poll_val = r.get("pollution_exposure_index")
        if poll_val is None:
            poll_val = 0.0

        return {
            "strategy_name": strategy_name,
            "route_id": str(r.get("route_id", "")),
            "duration_min": round(float(dur_val), 1),
            "delay_pct": round(float(delay_val), 1),
            "co2_kg": round(float(co2_val), 3),
            "pollution_index": round(float(poll_val), 1),
        }

    return [
        _format_item("Fastest Route", fastest_route),
        _format_item("Provider Fuel-Efficient", pfe_route),
        _format_item("Proposed (Balanced)", balanced_route),
        _format_item("Proposed (Eco)", eco_route),
    ]


def optimize_and_rank_routes(
    routes: List[Dict[str, Any]],
    user_weights: Dict[str, float],
) -> Tuple[List[Dict[str, Any]], str]:
    """
    Main MOO engine entry point.
    Takes scored routes dicts + user_weights, performs Pareto analysis & TOPSIS scoring,
    assigns route tags, and selects the recommended route.
    """
    if not routes:
        return [], ""

    routes_metrics = _compute_route_metrics(routes)

    # 1. Pareto Dominance Check
    pareto_flags = check_pareto_dominance(routes_metrics)

    # 2. TOPSIS Multi-Objective Scoring
    topsis_scores = compute_topsis_scores(routes_metrics, user_weights)

    # 3. Attach MOO metrics to routes
    for i, r in enumerate(routes):
        r["is_pareto_optimal"] = pareto_flags[i]
        r["moo_score"] = topsis_scores[i]

    # 4. Determine special category leaders
    def _duration_key(r: Dict[str, Any]) -> float:
        d = r.get("traffic_aware_duration_min")
        if d is None:
            d = r.get("predicted_duration_min")
        return float(d) if d is not None else 9999.0

    def _co2_key(r: Dict[str, Any]) -> float:
        c = r.get("effective_co2_kg")
        if c is None:
            c = r.get("co2_emissions_kg")
        return float(c) if c is not None else 9999.0

    fastest_id = min(routes, key=_duration_key)["route_id"]
    eco_greenest_id = min(routes, key=_co2_key)["route_id"]
    least_congested_id = max(routes, key=lambda r: float(r.get("traffic_score") or 0))["route_id"]
    moo_best_id = max(routes, key=lambda r: float(r.get("moo_score") or 0))["route_id"]

    for r in routes:
        tags = []
        r_id = r["route_id"]

        if r_id == moo_best_id:
            tags.append("MOO Optimal")
        if r_id == eco_greenest_id:
            tags.append("Eco-Greenest")
        if r_id == fastest_id:
            tags.append("Fastest Route")
        if r_id == least_congested_id and "Fastest Route" not in tags:
            tags.append("Least Congested")

        r["route_tags"] = tags
        r["primary_tag"] = tags[0] if tags else "Alternative"

    # Sort routes by TOPSIS MOO score descending
    sorted_routes = sorted(routes, key=lambda r: r["moo_score"], reverse=True)

    strategy_comparison = compute_strategy_comparison(routes)

    return MooOptimizationResult(sorted_routes, moo_best_id, strategy_comparison)
