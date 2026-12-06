"""
Google Routes API client.

Single-call architecture:
  Sends one TRAFFIC_AWARE request per query, retrieving:
    - routes.duration: Live traffic-aware duration (Ta)
    - routes.staticDuration: Free-flow baseline duration (Tu)
    - routes.travelAdvisory.speedReadingIntervals: Segment-level congestion data
    - routes.routeLabels: Provider route flags, including FUEL_EFFICIENT
    - requestedReferenceRoutes: ["FUEL_EFFICIENT"] for eco-friendly routing

Honest traffic delay:
    traffic_delay = Ta (duration) − Tu (staticDuration)
If staticDuration is absent from the provider, Tu is estimated as:
    Tu = (L / 40.0) * 3600  (assuming conservative 40 km/h urban free-flow speed)
"""

import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Union

import httpx

logger = logging.getLogger(__name__)

ROUTES_API_URL = "https://routes.googleapis.com/directions/v2:computeRoutes"

# Field masks — requested fields for single-call TRAFFIC_AWARE query
FIELD_MASK = ",".join([
    "routes.duration",
    "routes.staticDuration",
    "routes.distanceMeters",
    "routes.description",
    "routes.routeLabels",
    "routes.polyline.encodedPolyline",
    "routes.travelAdvisory.speedReadingIntervals",
    "routes.legs.travelAdvisory.speedReadingIntervals",
])

# Backward-compatibility aliases
AWARE_FIELD_MASK = FIELD_MASK
UNAWARE_FIELD_MASK = "routes.duration,routes.staticDuration,routes.distanceMeters"


def _parse_duration_seconds(raw: Union[str, int, float]) -> float:
    """Convert Google's '1680s' duration string or numeric seconds to float seconds."""
    if isinstance(raw, (int, float)):
        return float(raw)
    return float(str(raw).rstrip("s"))


def _build_request_body(
    origin: str,
    destination: str,
    routing_preference: str = "TRAFFIC_AWARE_OPTIMAL",
    departure_time: Optional[str] = None,
    extra_computations: Optional[List[str]] = None,
    vehicle_type: str = "CAR",
) -> dict:
    travel_mode = "TWO_WHEELER" if (vehicle_type and vehicle_type.upper() == "MOTORCYCLE") else "DRIVE"
    body: dict = {
        "origin": {"address": origin},
        "destination": {"address": destination},
        "travelMode": travel_mode,
        "computeAlternativeRoutes": True,
        "languageCode": "en-US",
        "units": "METRIC",
    }
    # Google Routes API requirement:
    # When requestedReferenceRoutes contains FUEL_EFFICIENT (DRIVE mode only),
    # routingPreference MUST be TRAFFIC_AWARE_OPTIMAL.
    if travel_mode == "DRIVE":
        body["routingPreference"] = "TRAFFIC_AWARE_OPTIMAL"
        body["requestedReferenceRoutes"] = ["FUEL_EFFICIENT"]
        emission_type = (
            "ELECTRIC"
            if (vehicle_type and vehicle_type.upper() == "ELECTRIC")
            else "GASOLINE"
        )
        body["routeModifiers"] = {
            "vehicleInfo": {"emissionType": emission_type}
        }
    else:
        body["routingPreference"] = "TRAFFIC_AWARE"

    # departureTime is required for traffic-aware routing and must be now-or-future
    if departure_time:
        body["departureTime"] = departure_time
    if extra_computations:
        body["extraComputations"] = extra_computations
    return body


async def _call_routes_api(
    client: httpx.AsyncClient,
    api_key: str,
    origin: str,
    destination: str,
    routing_preference: str = "TRAFFIC_AWARE",
    field_mask: str = FIELD_MASK,
    departure_time: Optional[str] = None,
    extra_computations: Optional[List[str]] = None,
    vehicle_type: str = "CAR",
) -> dict:
    """Single call to the Google Routes API. Returns parsed JSON."""
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": field_mask,
    }
    body = _build_request_body(
        origin=origin,
        destination=destination,
        routing_preference=routing_preference,
        departure_time=departure_time,
        extra_computations=extra_computations,
        vehicle_type=vehicle_type,
    )

    logger.info("Calling Routes API [%s] for %s → %s (mode: %s)", routing_preference, origin, destination, body.get("travelMode"))

    response = await client.post(
        ROUTES_API_URL,
        json=body,
        headers=headers,
        timeout=15.0,
    )
    response.raise_for_status()
    return response.json()


def _extract_speed_intervals(route: dict) -> list[dict]:
    """
    Extract speedReadingIntervals from the route's travelAdvisory.

    Google may return intervals at route level or leg level. We prefer
    the top-level travelAdvisory; fall back to the first leg's data.
    """
    advisory = route.get("travelAdvisory", {})
    intervals = advisory.get("speedReadingIntervals", [])

    if not intervals:
        legs = route.get("legs", [])
        if legs:
            leg_advisory = legs[0].get("travelAdvisory", {})
            intervals = leg_advisory.get("speedReadingIntervals", [])

    return intervals


def parse_routes(routes_json: dict, unaware_json: Optional[dict] = None) -> list[dict]:
    """
    Parse Routes API response into a list of raw route dicts for downstream scoring.

    Extracts:
      - Live duration (Ta) from 'duration'
      - Baseline duration (Tu) from 'staticDuration'
      - If 'staticDuration' is absent, estimates Tu = (L / 40.0) * 3600 (speed: 40 km/h)
        and flags is_estimated_baseline = True
      - Detects routeLabel 'FUEL_EFFICIENT' and flags is_provider_fuel_efficient = True
    """
    routes = routes_json.get("routes", [])
    unaware_routes = unaware_json.get("routes", []) if unaware_json else []

    parsed = []
    for i, route in enumerate(routes):
        aware_seconds = _parse_duration_seconds(route.get("duration", "0s"))
        distance_meters = route.get("distanceMeters", 0)

        # Baseline duration (Tu)
        static_raw = route.get("staticDuration")
        if static_raw:
            static_seconds = _parse_duration_seconds(static_raw)
            is_estimated_baseline = False
        elif i < len(unaware_routes) and unaware_routes[i].get("duration"):
            static_seconds = _parse_duration_seconds(unaware_routes[i]["duration"])
            is_estimated_baseline = False
        else:
            # Estimate Tu = (L / 40.0) * 3600 where L is distance in kilometers
            distance_km = distance_meters / 1000.0
            static_seconds = (distance_km / 40.0) * 3600.0 if distance_km > 0 else 0.0
            is_estimated_baseline = True

        route_labels = route.get("routeLabels", [])
        is_provider_fuel_efficient = "FUEL_EFFICIENT" in route_labels

        polyline = ""
        if isinstance(route.get("polyline"), dict):
            polyline = route.get("polyline", {}).get("encodedPolyline", "")
        elif isinstance(route.get("polyline"), str):
            polyline = route.get("polyline")

        parsed.append({
            "index": i,
            "description": route.get("description", f"Route {chr(65 + i)}"),
            "route_labels": route_labels,
            "polyline": polyline,
            "distance_meters": distance_meters,
            "aware_seconds": aware_seconds,
            "static_duration": static_seconds,
            "unaware_seconds": static_seconds,  # For backward-compatibility with traffic_scorer
            "is_estimated_baseline": is_estimated_baseline,
            "is_provider_fuel_efficient": is_provider_fuel_efficient,
            "is_simulated": False,
            "speed_intervals": _extract_speed_intervals(route),
        })

    return parsed


async def fetch_routes_with_traffic(
    api_key: str,
    origin: str,
    destination: str,
    vehicle_type: str = "CAR",
    departure_time: Optional[str] = None,
) -> list[dict]:
    """
    Public entry point. Fires a single API call with TRAFFIC_AWARE preference,
    requesting staticDuration alongside live duration, speed intervals,
    and fuel-efficient reference routes.
    """
    # Defensive check: if vehicle_type looks like a timestamp (e.g. legacy positional argument)
    if (
        vehicle_type
        and vehicle_type[:4].isdigit()
        and ("-" in vehicle_type or "T" in vehicle_type)
        and departure_time is None
    ):
        departure_time = vehicle_type
        vehicle_type = "CAR"

    # Use provided departure_time or a safe future buffer (+60s) to prevent Google clock-skew 400 errors
    if not departure_time:
        departure_time = (datetime.now(timezone.utc) + timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")

    is_two_wheeler = bool(vehicle_type and vehicle_type.upper() in ("MOTORCYCLE", "TWO_WHEELER"))
    routing_pref = "TRAFFIC_AWARE" if is_two_wheeler else "TRAFFIC_AWARE_OPTIMAL"

    async with httpx.AsyncClient() as client:
        routes_json = await _call_routes_api(
            client=client,
            api_key=api_key,
            origin=origin,
            destination=destination,
            routing_preference=routing_pref,
            field_mask=FIELD_MASK,
            departure_time=departure_time,
            extra_computations=["TRAFFIC_ON_POLYLINE"],
            vehicle_type=vehicle_type,
        )

    return parse_routes(routes_json)
