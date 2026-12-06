"""
Automated Test Suite for Full Stack + Data Science Objectives.
Run: python test_full_stack_ds.py
"""

import sys
import asyncio
import logging
from datetime import datetime
from services.traffic_scorer import score_route
from services.ml_traffic_predictor import get_ml_predictor
from services.emissions_calculator import calculate_route_emissions
from services.moo_optimizer import (
    optimize_and_rank_routes,
    check_pareto_dominance,
    compute_topsis_scores,
    compute_strategy_comparison,
)
from services.google_routes import parse_routes, _build_request_body, FIELD_MASK
from services.traffic_provider import MockTrafficProvider, GoogleRoutesProvider
from models.schemas import StrategyComparisonItem, RouteResult
from evaluate_benchmark import run_benchmark_evaluation, evaluate_topsis_stability, get_benchmark_corridors

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("TestRunner")


def test_objective_1():
    logger.info("=== Testing Objective 1: Real-Time Traffic Retrieval & Scoring ===")
    mock_raw_route = {
        "index": 0,
        "description": "via Test Corridor A",
        "route_labels": ["FUEL_EFFICIENT"],
        "polyline": "gq`iA~`ahM_@a@cBsAcDeCmEiDsBsAs@y@eAaAaCaCwCiCwA{Aw@cAc@g@a@c@mAiAcBaBmCsCaAeAaCaCw@q@eAaA",
        "distance_meters": 15000,
        "aware_seconds": 1200,   # 20 min
        "unaware_seconds": 900,  # 15 min free flow (+5 min delay)
        "speed_intervals": [
            {"startPolylinePointIndex": 0, "endPolylinePointIndex": 10, "speed": "NORMAL"},
            {"startPolylinePointIndex": 10, "endPolylinePointIndex": 20, "speed": "SLOW"},
            {"startPolylinePointIndex": 20, "endPolylinePointIndex": 30, "speed": "TRAFFIC_JAM"},
        ],
    }

    scored = score_route(mock_raw_route)
    assert scored["route_id"] == "A"
    assert scored["distance_km"] == 15.0
    assert scored["traffic_aware_duration_min"] == 20.0
    assert scored["free_flow_duration_min"] == 15.0
    assert scored["traffic_delay_min"] == 5.0
    assert 0 <= scored["traffic_score"] <= 100
    assert scored["eco_friendly"] is True

    # 1. Verify Single-Call staticDuration field mask and parsing
    assert "routes.staticDuration" in FIELD_MASK
    mock_single_call_response = {
        "routes": [
            {
                "duration": "1200s",
                "staticDuration": "900s",
                "distanceMeters": 15000,
                "description": "via Green Corridor",
                "routeLabels": ["FUEL_EFFICIENT"],
                "polyline": {"encodedPolyline": "mockPolyline123"},
                "travelAdvisory": {
                    "speedReadingIntervals": [
                        {"startPolylinePointIndex": 0, "endPolylinePointIndex": 10, "speed": "NORMAL"}
                    ]
                },
            }
        ]
    }
    parsed = parse_routes(mock_single_call_response)
    assert len(parsed) == 1
    r0 = parsed[0]
    assert r0["aware_seconds"] == 1200.0
    assert r0["static_duration"] == 900.0
    assert r0["unaware_seconds"] == 900.0
    assert r0["is_estimated_baseline"] is False
    assert r0["is_provider_fuel_efficient"] is True
    assert r0["is_simulated"] is False

    # 2. Verify staticDuration absent fallback estimation: Tu = (L / 40.0) * 3600
    mock_no_static = {
        "routes": [
            {
                "duration": "1500s",
                "distanceMeters": 20000,  # 20 km -> 40 km/h -> 0.5 h = 1800 s
                "routeLabels": [],
            }
        ]
    }
    parsed_est = parse_routes(mock_no_static)
    assert parsed_est[0]["static_duration"] == 1800.0
    assert parsed_est[0]["is_estimated_baseline"] is True
    assert parsed_est[0]["is_provider_fuel_efficient"] is False

    # 3. Verify Motorcycle TWO_WHEELER travel mode & FUEL_EFFICIENT reference routes
    moto_body = _build_request_body("Origin A", "Destination B", vehicle_type="MOTORCYCLE")
    assert moto_body["travelMode"] == "TWO_WHEELER"
    assert moto_body["routingPreference"] == "TRAFFIC_AWARE"
    assert "requestedReferenceRoutes" not in moto_body  # Eco-routing is DRIVE-only in Google API

    car_body = _build_request_body("Origin A", "Destination B", vehicle_type="CAR")
    assert car_body["travelMode"] == "DRIVE"
    assert car_body["requestedReferenceRoutes"] == ["FUEL_EFFICIENT"]

    # 4. Verify MockTrafficProvider returns realistic static_duration and is_simulated: True
    mock_provider = MockTrafficProvider()
    assert mock_provider.is_simulated is True
    mock_routes = asyncio.run(mock_provider.fetch("Hyderabad", "Secunderabad"))
    assert len(mock_routes) == 3
    for mr in mock_routes:
        assert mr["is_simulated"] is True
        assert mr["static_duration"] > 0
        assert mr["aware_seconds"] > 0

    assert GoogleRoutesProvider.is_simulated is False

    logger.info("✓ Objective 1 Passed: Single-Call staticDuration, Motorcycle TWO_WHEELER, and Provider Flags Verified.")


def test_objective_2():
    logger.info("=== Testing Objective 2: ML Traffic & Travel Time Prediction ===")
    predictor = get_ml_predictor()
    res = predictor.predict_route_traffic(
        distance_km=15.0,
        free_flow_duration_min=15.0,
        departure_dt=datetime(2026, 9, 16, 8, 30),  # Rush hour morning
    )

    assert "predicted_duration_min" in res
    assert res["predicted_duration_min"] >= 15.0
    assert "predicted_congestion_level" in res
    assert res["is_rush_hour"] is True
    logger.info("✓ Objective 2 Passed: Predicted Duration=%.1f min, Congestion Level=%s, R² Score=%.4f",
                res["predicted_duration_min"], res["predicted_congestion_level"], predictor.metrics.get("r2_score", 0))


def test_objective_3():
    logger.info("=== Testing Objective 3: Route-Level CO2 Emissions Engine ===")
    petrol_res = calculate_route_emissions(distance_km=15.0, normal_pct=50, slow_pct=30, jam_pct=20, powertrain="PETROL")
    ev_res = calculate_route_emissions(distance_km=15.0, normal_pct=50, slow_pct=30, jam_pct=20, powertrain="ELECTRIC")
    bus_res = calculate_route_emissions(distance_km=15.0, normal_pct=50, slow_pct=30, jam_pct=20, powertrain="BUS")

    assert petrol_res["co2_emissions_kg"] > 0
    assert petrol_res["effective_co2_kg"] == petrol_res["co2_emissions_kg"]

    assert ev_res["co2_emissions_kg"] < petrol_res["co2_emissions_kg"]
    assert ev_res["ev_co2_savings_kg"] > 0
    assert ev_res["environmental_score"] > petrol_res["environmental_score"]

    # Verify BUS per-passenger TOPSIS normalization (N = 25 riders)
    assert bus_res["co2_emissions_kg"] > petrol_res["co2_emissions_kg"]  # Gross vehicle total is higher
    assert bus_res["effective_co2_kg"] < petrol_res["co2_emissions_kg"]  # Per-passenger footprint is lower
    assert abs(bus_res["effective_co2_kg"] - (bus_res["co2_emissions_kg"] / 25.0)) <= 0.005
    assert bus_res["environmental_score"] > petrol_res["environmental_score"]

    logger.info("✓ Objective 3 Passed: Petrol CO2=%.3f kg, EV CO2=%.3f kg, Bus Gross=%.3f kg (Per-Passenger=%.3f kg)",
                petrol_res["co2_emissions_kg"], ev_res["co2_emissions_kg"],
                bus_res["co2_emissions_kg"], bus_res["effective_co2_kg"])


def test_objective_4():
    logger.info("=== Testing Objective 4: Multi-Objective Optimization (TOPSIS & Pareto) ===")
    mock_routes = [
        {
            "route_id": "A",
            "distance_km": 15.0,
            "traffic_aware_duration_min": 25.0,
            "predicted_duration_min": 24.0,
            "delay_percentage": 30.0,
            "co2_emissions_kg": 2.8,
            "effective_co2_kg": 2.8,
            "traffic_score": 60,
            "jam_pct": 20.0,
            "is_provider_fuel_efficient": False,
        },
        {
            "route_id": "B",
            "distance_km": 17.5,
            "traffic_aware_duration_min": 20.0,  # Fastest
            "predicted_duration_min": 19.5,
            "delay_percentage": 10.0,
            "co2_emissions_kg": 3.1,
            "effective_co2_kg": 3.1,
            "traffic_score": 85,
            "jam_pct": 5.0,
            "is_provider_fuel_efficient": True,
        },
        {
            "route_id": "C",
            "distance_km": 12.0,
            "traffic_aware_duration_min": 28.0,
            "predicted_duration_min": 27.5,
            "delay_percentage": 45.0,
            "co2_emissions_kg": 1.9,  # Eco-greenest
            "effective_co2_kg": 1.9,
            "traffic_score": 40,
            "jam_pct": 35.0,
            "is_provider_fuel_efficient": False,
        },
    ]

    # Test 1: Balanced weights
    weights_balanced = {"w_time": 0.3, "w_eco": 0.3, "w_traffic": 0.2, "w_pollution": 0.2}
    ranked_balanced, rec_balanced = optimize_and_rank_routes(mock_routes, weights_balanced)

    assert len(ranked_balanced) == 3
    assert rec_balanced in ["A", "B", "C"]
    assert ranked_balanced[0]["moo_score"] >= ranked_balanced[1]["moo_score"]

    # Test 2: Eco-Warrior weights (w_eco = 0.8)
    weights_eco = {"w_time": 0.1, "w_eco": 0.8, "w_traffic": 0.05, "w_pollution": 0.05}
    ranked_eco, rec_eco = optimize_and_rank_routes(mock_routes, weights_eco)
    assert rec_eco == "C"  # Route C has lowest CO2 emissions

    # Test 3: Public Transit Bus per-passenger TOPSIS equity
    # Solo car vs Public transit bus (gross = 10.5 kg, effective per-passenger = 0.42 kg)
    routes_transit = [
        {
            "route_id": "CAR_SOLO",
            "distance_km": 15.0,
            "traffic_aware_duration_min": 25.0,
            "delay_percentage": 20.0,
            "co2_emissions_kg": 2.8,
            "effective_co2_kg": 2.8,
            "jam_pct": 10.0,
        },
        {
            "route_id": "BUS_TRANSIT",
            "distance_km": 15.0,
            "traffic_aware_duration_min": 26.0,
            "delay_percentage": 20.0,
            "co2_emissions_kg": 10.5,
            "effective_co2_kg": 0.42,
            "jam_pct": 10.0,
        },
    ]
    ranked_transit, rec_transit = optimize_and_rank_routes(routes_transit, weights_eco)
    assert rec_transit == "BUS_TRANSIT", "Bus must be evaluated on effective_co2_kg per-passenger in TOPSIS matrix"

    # Test 4: Strategy Comparison Generation (4 strategies matching paper Table III)
    strat_comp = compute_strategy_comparison(mock_routes)
    assert len(strat_comp) == 4
    strategy_names = [s["strategy_name"] for s in strat_comp]
    assert "Fastest Route" in strategy_names
    assert "Provider Fuel-Efficient" in strategy_names
    assert "Proposed (Balanced)" in strategy_names
    assert "Proposed (Eco)" in strategy_names

    for s_item in strat_comp:
        validated = StrategyComparisonItem(**s_item)
        assert validated.route_id in ["A", "B", "C"]
        assert validated.duration_min > 0
        assert validated.co2_kg > 0
        assert 10.0 <= validated.pollution_index <= 100.0

    # Test 5: Verify Benchmark Suite Execution & TOPSIS Rank-1 Stability Rate
    logger.info("=== Running Benchmark Suite Verification ===")
    benchmark_res = run_benchmark_evaluation()
    assert benchmark_res["corridors_count"] == 10
    assert len(benchmark_res["summary_table"]) == 4
    stability_pct = benchmark_res["topsis_rank1_stability_pct"]
    assert 80.0 <= stability_pct <= 92.0, f"Expected TOPSIS stability ~86%, got {stability_pct}%"

    logger.info("✓ Objective 4 Passed: TOPSIS Ranking, Bus Equity, Strategy Comparison, and Stability (%.1f%%) Verified.", stability_pct)


if __name__ == "__main__":
    print("==================================================")
    print("   AI-Driven Urban Mobility Test Suite            ")
    print("==================================================")
    test_objective_1()
    test_objective_2()
    test_objective_3()
    test_objective_4()
    print("==================================================")
    print("   ALL 4 OBJECTIVE TESTS PASSED SUCCESSFULLY!     ")
    print("==================================================")
