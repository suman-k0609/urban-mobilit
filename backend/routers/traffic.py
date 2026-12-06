"""
Traffic Router — Full Stack & Data Science Pipeline.

Handles:
  1. POST /traffic/fetch   — Full pipeline (Retrieval -> ML Predict -> CO2 Engine -> TOPSIS MOO)
  2. POST /traffic/rerank  — Instant dynamic re-ranking with updated user preference sliders
  3. GET  /traffic/ml-info — Inspect ML model features & training performance metrics
"""

import logging
import os
from datetime import datetime, timezone
import httpx
from pathlib import Path
from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException, status

_env_path = Path(__file__).resolve().parent.parent / ".env"
if _env_path.exists():
    load_dotenv(dotenv_path=_env_path)
load_dotenv()

from models.schemas import (
    ErrorResponse,
    SpeedCategory,
    SpeedSegment,
    RouteResult,
    StrategyComparisonItem,
    TrafficFetchRequest,
    TrafficFetchResponse,
    MooReRankRequest,
    TrafficLevel,
    UserPreferences,
)
from services.traffic_provider import get_provider
from services.traffic_scorer import score_all_routes
from services.ml_traffic_predictor import get_ml_predictor
from services.emissions_calculator import calculate_route_emissions
from services.moo_optimizer import optimize_and_rank_routes, compute_strategy_comparison

logger = logging.getLogger(__name__)
router = APIRouter()


def _get_api_key() -> str:
    key = os.getenv("GOOGLE_ROUTES_API_KEY", "")
    if not key or key.startswith("your_") or not key.startswith("AIza"):
        logger.info("No valid Google API key detected. Using MockTrafficProvider fallback.")
        return ""
    return key


def _build_route_result(scored: dict) -> RouteResult:
    """Cast full scored & ranked dict into typed Pydantic RouteResult schema."""
    segments = [
        SpeedSegment(
            segment_id=s["segment_id"],
            start_idx=s["start_idx"],
            end_idx=s["end_idx"],
            speed_category=SpeedCategory(s["speed_category"]),
            color=s["color"],
        )
        for s in scored["segments"]
    ]
    return RouteResult(
        route_id=scored["route_id"],
        description=scored["description"],
        distance_km=scored["distance_km"],
        traffic_aware_duration_min=scored["traffic_aware_duration_min"],
        free_flow_duration_min=scored["free_flow_duration_min"],
        traffic_delay_min=scored["traffic_delay_min"],
        delay_percentage=scored["delay_percentage"],
        traffic_score=scored["traffic_score"],
        overall_traffic_level=TrafficLevel(scored["overall_traffic_level"]),
        predicted_duration_min=scored["predicted_duration_min"],
        predicted_delay_min=scored["predicted_delay_min"],
        predicted_congestion_level=TrafficLevel(scored["predicted_congestion_level"]),
        co2_emissions_kg=scored["co2_emissions_kg"],
        effective_co2_kg=scored.get("effective_co2_kg", scored.get("co2_emissions_kg", 0.0)),
        co2_per_km_g=scored["co2_per_km_g"],
        fuel_energy_consumed=scored["fuel_energy_consumed"],
        unit=scored["unit"],
        ev_co2_savings_kg=scored["ev_co2_savings_kg"],
        environmental_score=scored["environmental_score"],
        pollution_exposure_index=scored["pollution_exposure_index"],
        congestion_multiplier=scored.get("congestion_multiplier", 1.0),
        powertrain_label=scored.get("powertrain_label", "Vehicle"),
        is_electric=scored.get("is_electric", False),
        is_simulated=scored.get("is_simulated", False),
        is_provider_fuel_efficient=scored.get("is_provider_fuel_efficient", scored.get("eco_friendly", False)),
        moo_score=scored["moo_score"],
        is_pareto_optimal=scored["is_pareto_optimal"],
        route_tags=scored.get("route_tags", []),
        primary_tag=scored.get("primary_tag", "Route"),
        segments=segments,
        normal_pct=scored["normal_pct"],
        slow_pct=scored["slow_pct"],
        jam_pct=scored["jam_pct"],
        eco_friendly=scored["eco_friendly"],
        polyline=scored["polyline"],
    )


@router.post(
    "/fetch",
    response_model=TrafficFetchResponse,
    summary="Fetch & Rank Routes using Real-Time Traffic, ML Predictions, CO2 Engine, and TOPSIS MOO",
)
async def fetch_traffic(request: TrafficFetchRequest) -> TrafficFetchResponse:
    api_key = _get_api_key()
    provider = get_provider(api_key)
    ml_predictor = get_ml_predictor()

    logger.info(
        "Traffic fetch pipeline: %s → %s [Vehicle: %s, Powertrain: %s]",
        request.origin,
        request.destination,
        request.vehicle_type,
        request.powertrain,
    )

    # Validate departure time: Ensure past timestamps do not trigger routing API 400 errors
    departure_dt = None
    if request.departure_time:
        try:
            parsed_dt = datetime.fromisoformat(request.departure_time.replace("Z", "+00:00"))
            if parsed_dt.tzinfo is None:
                parsed_dt = parsed_dt.replace(tzinfo=timezone.utc)
            now_utc = datetime.now(timezone.utc)
            if parsed_dt <= now_utc:
                logger.info("Provided departure_time is in the past; defaulting to safe future time")
                request.departure_time = None
                departure_dt = now_utc
            else:
                departure_dt = parsed_dt
        except ValueError:
            logger.warning("Invalid departure_time '%s'; ignoring", request.departure_time)
            request.departure_time = None

    provider_fallback_warning = None
    try:
        raw_routes = await provider.fetch(
            origin=request.origin,
            destination=request.destination,
            vehicle_type=request.vehicle_type.value,
            departure_time=request.departure_time,
        )
    except httpx.HTTPStatusError as exc:
        logger.warning("Traffic provider HTTP %s error: %s. Falling back to MockTrafficProvider.", exc.response.status_code, exc.response.text)
        fallback_provider = get_provider("")
        raw_routes = await fallback_provider.fetch(
            origin=request.origin,
            destination=request.destination,
            vehicle_type=request.vehicle_type.value,
            departure_time=request.departure_time,
        )
        provider = fallback_provider
        provider_fallback_warning = f"Live Google Routes API returned HTTP {exc.response.status_code} (Permission Denied / API not enabled). Operating in Simulated Mode."
    except httpx.RequestError as exc:
        logger.warning("Network error calling traffic provider: %s. Falling back to MockTrafficProvider.", exc)
        fallback_provider = get_provider("")
        raw_routes = await fallback_provider.fetch(
            origin=request.origin,
            destination=request.destination,
            vehicle_type=request.vehicle_type.value,
            departure_time=request.departure_time,
        )
        provider = fallback_provider
        provider_fallback_warning = "Could not reach Google Routes API. Operating in Simulated Mode."

    if not raw_routes:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No candidate routes found for origin/destination pair.",
        )

    # Step 1: Real-Time Traffic Scoring (Objective 1)
    provider_is_simulated = getattr(provider, "is_simulated", False)
    scored_routes, _ = score_all_routes(raw_routes)
    for i, route in enumerate(scored_routes):
        raw = raw_routes[i] if i < len(raw_routes) else {}
        route["is_simulated"] = raw.get("is_simulated", provider_is_simulated)
        route["is_provider_fuel_efficient"] = raw.get(
            "is_provider_fuel_efficient",
            "FUEL_EFFICIENT" in raw.get("route_labels", []) or route.get("eco_friendly", False)
        )

    # Step 2: ML Traffic Prediction Engine (Objective 2)
    for route in scored_routes:
        ml_pred = ml_predictor.predict_route_traffic(
            distance_km=route["distance_km"],
            free_flow_duration_min=route["free_flow_duration_min"],
            departure_dt=departure_dt,
        )
        route["predicted_duration_min"] = ml_pred["predicted_duration_min"]
        route["predicted_delay_min"] = ml_pred["predicted_delay_min"]
        route["predicted_congestion_level"] = ml_pred["predicted_congestion_level"]

    # Step 3: Environmental CO2 Emissions Engine (Objective 3)
    for route in scored_routes:
        emissions = calculate_route_emissions(
            distance_km=route["distance_km"],
            normal_pct=route["normal_pct"],
            slow_pct=route["slow_pct"],
            jam_pct=route["jam_pct"],
            powertrain=request.powertrain.value,
        )
        route.update(emissions)

    # Step 4: Multi-Objective Optimization (TOPSIS & Pareto) (Objective 4)
    user_weights = (
        request.user_preferences.model_dump()
        if request.user_preferences
        else {"w_time": 0.3, "w_eco": 0.3, "w_traffic": 0.2, "w_pollution": 0.2}
    )

    moo_ranked_routes, recommended_id = optimize_and_rank_routes(scored_routes, user_weights)
    route_results = [_build_route_result(r) for r in moo_ranked_routes]

    strat_comp_dicts = compute_strategy_comparison(moo_ranked_routes)
    strategy_comparison = [StrategyComparisonItem(**item) for item in strat_comp_dicts]
    is_simulated_effective = provider_is_simulated or any(r.get("is_simulated", False) for r in scored_routes)

    return TrafficFetchResponse(
        origin=request.origin,
        destination=request.destination,
        fetched_at=datetime.now(timezone.utc).isoformat(),
        powertrain=request.powertrain.value,
        user_preferences=request.user_preferences or UserPreferences(),
        routes=route_results,
        recommended_route_id=recommended_id,
        ml_model_metrics=ml_predictor.metrics,
        is_simulated=is_simulated_effective,
        warning=provider_fallback_warning,
        strategy_comparison=strategy_comparison,
    )


@router.post(
    "/rerank",
    response_model=TrafficFetchResponse,
    summary="Re-rank candidate routes instantly using updated MOO preference sliders",
)
async def rerank_routes(request: MooReRankRequest) -> TrafficFetchResponse:
    """Fast in-memory re-scoring with new user preference weights without calling external APIs."""
    raw_dicts = [r.model_dump() for r in request.routes]
    user_weights = request.user_preferences.model_dump()

    moo_ranked_routes, recommended_id = optimize_and_rank_routes(raw_dicts, user_weights)
    route_results = [_build_route_result(r) for r in moo_ranked_routes]

    is_simulated = any(r.is_simulated for r in request.routes)
    strat_comp_dicts = compute_strategy_comparison(moo_ranked_routes)
    strategy_comparison = [StrategyComparisonItem(**item) for item in strat_comp_dicts]

    return TrafficFetchResponse(
        origin=request.origin or "Current Search Origin",
        destination=request.destination or "Current Search Destination",
        fetched_at=datetime.now(timezone.utc).isoformat(),
        powertrain=request.powertrain or "PETROL",
        user_preferences=request.user_preferences,
        routes=route_results,
        recommended_route_id=recommended_id,
        ml_model_metrics=get_ml_predictor().metrics,
        is_simulated=is_simulated,
        strategy_comparison=strategy_comparison,
    )


@router.get(
    "/ml-info",
    summary="Get ML Predictor model info & evaluation metrics",
)
async def get_ml_info():
    predictor = get_ml_predictor()
    return {
        "model_type": "HistGradientBoostingRegressor",
        "features": [
            "hour_of_day",
            "day_of_week",
            "is_weekend",
            "is_rush_hour",
            "distance_km",
            "free_flow_duration_min",
            "urban_density_index",
        ],
        "metrics": predictor.metrics,
    }
import json
from pathlib import Path
from fastapi import HTTPException

@router.get("/model-comparison")
async def model_comparison():
    path = Path(__file__).resolve().parent.parent / "model_comparison.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Run python evaluate_models.py first.")
    return json.loads(path.read_text(encoding="utf-8"))