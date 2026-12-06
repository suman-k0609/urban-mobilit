"""
Traffic Provider Abstraction Layer — Phase 1.

Defines a TrafficProvider interface and concrete providers:
  - GoogleRoutesProvider: Real-time Google Routes API v2 (single-call TRAFFIC_AWARE)
  - MockTrafficProvider: Offline synthetic corridor data with realistic static durations

Why this exists
───────────────
The router and scorer must NOT be coupled to Google directly.
By routing all calls through this layer, we can swap in
TomTomProvider, HereProvider, or a mock provider for testing
without touching any other file.

Provider hierarchy
──────────────────
    TrafficProvider   (ABC — interface contract)
        │
        ├── GoogleRoutesProvider   ← active with valid Google API key
        │
        ├── MockTrafficProvider     ← active for offline/fallback/testing
        │
        └── FutureProvider        ← placeholder for Phase 2+

Factory
───────
    get_provider(api_key)  →  TrafficProvider
    Call this from the router; never instantiate providers directly.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Optional

from services.google_routes import fetch_routes_with_traffic

logger = logging.getLogger(__name__)


# ─── Abstract Interface ───────────────────────────────────────────────────────

class TrafficProvider(ABC):
    """
    Contract every traffic data provider must implement.

    Returns raw route dicts that are consumed by traffic_scorer.score_route().
    The schema of those dicts is defined in google_routes.parse_routes() and
    must remain stable across providers.
    """
    is_simulated: bool = False

    @abstractmethod
    async def fetch(
        self,
        origin: str,
        destination: str,
        vehicle_type: str = "CAR",
        departure_time: Optional[str] = None,
    ) -> list[dict]:
        """
        Fetch traffic-aware route data for origin → destination.

        Args:
            origin:       Human-readable origin (address, place name, or coords).
            destination:  Human-readable destination.
            vehicle_type: One of "CAR", "MOTORCYCLE", "BUS", "ELECTRIC", etc.
                          Maps to TWO_WHEELER for MOTORCYCLE, DRIVE for others.
            departure_time: ISO-8601 UTC departure timestamp.

        Returns:
            List of raw route dicts (see google_routes.parse_routes for schema).
        """
        ...

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Human-readable name for logging and API responses."""
        ...


# ─── Google Routes Provider ───────────────────────────────────────────────────

class GoogleRoutesProvider(TrafficProvider):
    """
    Concrete provider backed by the Google Routes API v2.

    Single-call architecture:
      - routingPreference: TRAFFIC_AWARE
      - requestedReferenceRoutes: ["FUEL_EFFICIENT"]
      - Requests duration (Ta) and staticDuration (Tu) in one call
      - travelMode: TWO_WHEELER if vehicle_type == "MOTORCYCLE", else DRIVE
    """
    is_simulated: bool = False

    def __init__(self, api_key: str) -> None:
        self._api_key = api_key

    @property
    def provider_name(self) -> str:
        return "Google Routes API v2"

    async def fetch(
        self,
        origin: str,
        destination: str,
        vehicle_type: str = "CAR",
        departure_time: Optional[str] = None,
    ) -> list[dict]:
        logger.info(
            "[%s] Fetching routes: %s → %s (vehicle: %s)",
            self.provider_name, origin, destination, vehicle_type,
        )
        return await fetch_routes_with_traffic(
            api_key=self._api_key,
            origin=origin,
            destination=destination,
            vehicle_type=vehicle_type,
            departure_time=departure_time,
        )


# ─── Mock Traffic Provider ───────────────────────────────────────────────────

class MockTrafficProvider(TrafficProvider):
    """
    Mock provider for offline testing and fallback when no Google API key is set.
    Returns 3 realistic urban routes with encoded polylines, speed reading intervals,
    static baseline durations, and fuel-efficiency tags.
    """
    is_simulated: bool = True

    @property
    def provider_name(self) -> str:
        return "Mock Urban Traffic Provider (Offline/Fallback)"

    async def fetch(
        self,
        origin: str,
        destination: str,
        vehicle_type: str = "CAR",
        departure_time: Optional[str] = None,
    ) -> list[dict]:
        logger.info(
            "[%s] Generating synthetic routes: %s → %s [%s]",
            self.provider_name, origin, destination, vehicle_type,
        )

        # Polyline points for 3 distinct realistic corridors (Hyderabad to Secunderabad, 25 points each)
        # Encoded polylines for rendering on Leaflet maps
        poly_a = "gobiB{l`~MiMqHiMmHgMeHiM{GiMoGiM}FgMiFiMsEiM}DiMcDgMiCiMmBiMqAiMw@gM]iMCiMRiMf@gM|@iMjAiMzAiMdBgMjBiMnB"
        poly_b = "gobiB{l`~MiM}SiMuSgMaSiMcRiM_QiMqOgM{MiM_LiM_JiMwGgMqEiMeCiM{@iMNgMvAiM|CiM~EiMxGgMnIiM|JiMbLiM~LgMrMiM|M"
        poly_c = "gobiB{l`~MiMdHiM`HgMpGiM~FiMbFiMfEgM`DiMvBiMlAiM\\gMSiMgAiMyBiMmDgM}EiMmGiM{HiMaJgMgKiMgLiM_MiMsMgMaNiMgN"

        return [
            {
                "index": 0,
                "description": "via Central Arterial Expressway (Fastest)",
                "route_labels": ["DEFAULT_ROUTE"],
                "polyline": poly_a,
                "distance_meters": 14200,
                "aware_seconds": 1320,      # 22.0 min live Ta
                "static_duration": 1080,    # 18.0 min free-flow Tu (+4.0 min delay)
                "unaware_seconds": 1080,    # backward-compatibility with traffic_scorer
                "is_estimated_baseline": False,
                "is_provider_fuel_efficient": False,
                "is_simulated": True,
                "speed_intervals": [
                    {"startPolylinePointIndex": 0, "endPolylinePointIndex": 7, "speed": "NORMAL"},
                    {"startPolylinePointIndex": 7, "endPolylinePointIndex": 13, "speed": "SLOW"},
                    {"startPolylinePointIndex": 13, "endPolylinePointIndex": 18, "speed": "TRAFFIC_JAM"},
                    {"startPolylinePointIndex": 18, "endPolylinePointIndex": 24, "speed": "NORMAL"},
                ],
            },
            {
                "index": 1,
                "description": "via Ring Road Bypass (Green Corridor)",
                "route_labels": ["FUEL_EFFICIENT"],
                "polyline": poly_b,
                "distance_meters": 16800,
                "aware_seconds": 1140,      # 19.0 min live Ta
                "static_duration": 1020,    # 17.0 min free-flow Tu (+2.0 min delay)
                "unaware_seconds": 1020,    # backward-compatibility with traffic_scorer
                "is_estimated_baseline": False,
                "is_provider_fuel_efficient": True,
                "is_simulated": True,
                "speed_intervals": [
                    {"startPolylinePointIndex": 0, "endPolylinePointIndex": 10, "speed": "NORMAL"},
                    {"startPolylinePointIndex": 10, "endPolylinePointIndex": 16, "speed": "SLOW"},
                    {"startPolylinePointIndex": 16, "endPolylinePointIndex": 24, "speed": "NORMAL"},
                ],
            },
            {
                "index": 2,
                "description": "via Inner City Connector",
                "route_labels": [],
                "polyline": poly_c,
                "distance_meters": 12500,
                "aware_seconds": 1680,      # 28.0 min live Ta
                "static_duration": 960,     # 16.0 min free-flow Tu (+12.0 min delay)
                "unaware_seconds": 960,     # backward-compatibility with traffic_scorer
                "is_estimated_baseline": False,
                "is_provider_fuel_efficient": False,
                "is_simulated": True,
                "speed_intervals": [
                    {"startPolylinePointIndex": 0, "endPolylinePointIndex": 5, "speed": "NORMAL"},
                    {"startPolylinePointIndex": 5, "endPolylinePointIndex": 12, "speed": "TRAFFIC_JAM"},
                    {"startPolylinePointIndex": 12, "endPolylinePointIndex": 18, "speed": "SLOW"},
                    {"startPolylinePointIndex": 18, "endPolylinePointIndex": 24, "speed": "TRAFFIC_JAM"},
                ],
            },
        ]


# ─── Future Provider Placeholder ──────────────────────────────────────────────

class FutureProvider(TrafficProvider):
    """
    Placeholder for a future alternative provider (e.g. TomTom, HERE).
    """
    is_simulated: bool = False

    @property
    def provider_name(self) -> str:
        return "FutureProvider (not implemented)"

    async def fetch(
        self,
        origin: str,
        destination: str,
        vehicle_type: str = "CAR",
        departure_time: Optional[str] = None,
    ) -> list[dict]:
        raise NotImplementedError(
            "FutureProvider.fetch() is not yet implemented. "
            "Use GoogleRoutesProvider or MockTrafficProvider."
        )


# ─── Factory ─────────────────────────────────────────────────────────────────

def get_provider(api_key: str = "") -> TrafficProvider:
    """
    Factory function — returns the active traffic provider.

    If api_key is empty, dummy, or invalid, returns MockTrafficProvider.
    """
    if (
        not api_key
        or api_key == "your_google_routes_api_key_here"
        or api_key.startswith("mock")
        or not api_key.startswith("AIza")
    ):
        logger.info("Using MockTrafficProvider for traffic route fetching.")
        return MockTrafficProvider()
    return GoogleRoutesProvider(api_key=api_key)
