"""
Pydantic schemas for the Urban Mobility API.
Covers Real-Time Traffic, ML Prediction, Environmental CO2 Engine, and MOO Framework.
"""

from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum


# ─── Enums ───────────────────────────────────────────────────────────────────

class VehicleType(str, Enum):
    CAR = "CAR"
    MOTORCYCLE = "MOTORCYCLE"
    ELECTRIC = "ELECTRIC"


class PowertrainType(str, Enum):
    PETROL = "PETROL"
    DIESEL = "DIESEL"
    HYBRID = "HYBRID"
    ELECTRIC = "ELECTRIC"
    MOTORCYCLE = "MOTORCYCLE"
    BUS = "BUS"


class SpeedCategory(str, Enum):
    NORMAL = "NORMAL"
    SLOW = "SLOW"
    TRAFFIC_JAM = "TRAFFIC_JAM"
    UNSPECIFIED = "UNSPECIFIED"


class TrafficLevel(str, Enum):
    LOW = "LOW"
    MODERATE = "MODERATE"
    HEAVY = "HEAVY"
    SEVERE = "SEVERE"


# ─── User Preferences for MOO ───────────────────────────────────────────────

class UserPreferences(BaseModel):
    w_time: float = Field(0.30, ge=0.0, le=1.0, description="Weight for minimizing travel time")
    w_eco: float = Field(0.30, ge=0.0, le=1.0, description="Weight for minimizing CO2 emissions")
    w_traffic: float = Field(0.20, ge=0.0, le=1.0, description="Weight for avoiding congestion")
    w_pollution: float = Field(0.20, ge=0.0, le=1.0, description="Weight for minimizing air pollution exposure")


# ─── Request ─────────────────────────────────────────────────────────────────

class TrafficFetchRequest(BaseModel):
    origin: str = Field(..., min_length=2, description="Origin address or place name")
    destination: str = Field(..., min_length=2, description="Destination address or place name")
    vehicle_type: VehicleType = VehicleType.CAR
    powertrain: PowertrainType = PowertrainType.PETROL
    departure_time: Optional[str] = Field(None, description="ISO-8601 departure timestamp (e.g. 2026-09-16T18:30:00)")
    user_preferences: Optional[UserPreferences] = Field(default_factory=UserPreferences)

    model_config = {
        "json_schema_extra": {
            "example": {
                "origin": "Hyderabad, India",
                "destination": "Secunderabad, India",
                "vehicle_type": "CAR",
                "powertrain": "PETROL",
                "departure_time": "2026-09-16T18:30:00",
                "user_preferences": {
                    "w_time": 0.35,
                    "w_eco": 0.35,
                    "w_traffic": 0.15,
                    "w_pollution": 0.15
                }
            }
        }
    }


# ─── Segment ─────────────────────────────────────────────────────────────────

class SpeedSegment(BaseModel):
    """A single traffic-speed segment of a route polyline."""
    segment_id: int
    start_idx: int
    end_idx: int
    speed_category: SpeedCategory
    color: str = Field(..., description="Hex color for map rendering")


# ─── Per-Route Result ─────────────────────────────────────────────────────────

class RouteResult(BaseModel):
    route_id: str
    description: str
    distance_km: float

    # Objective 1: Real-time traffic metrics
    traffic_aware_duration_min: float
    free_flow_duration_min: float
    traffic_delay_min: float
    delay_percentage: float
    traffic_score: int = Field(..., ge=0, le=100)
    overall_traffic_level: TrafficLevel

    # Objective 2: ML Prediction metrics
    predicted_duration_min: float
    predicted_delay_min: float
    predicted_congestion_level: TrafficLevel

    # Objective 3: Route CO2 & Environmental metrics
    co2_emissions_kg: float
    effective_co2_kg: float = 0.0
    co2_per_km_g: float
    fuel_energy_consumed: float
    unit: str
    ev_co2_savings_kg: float
    environmental_score: int = Field(..., ge=0, le=100)
    pollution_exposure_index: float
    congestion_multiplier: float = 1.0
    powertrain_label: Optional[str] = "Vehicle"
    is_electric: Optional[bool] = False
    is_simulated: bool = False
    is_provider_fuel_efficient: bool = False

    # Objective 4: MOO Framework metrics
    moo_score: float = Field(..., ge=0.0, le=100.0)
    is_pareto_optimal: bool
    route_tags: List[str]
    primary_tag: str

    # Segment breakdown & polyline
    segments: List[SpeedSegment]
    normal_pct: float
    slow_pct: float
    jam_pct: float
    eco_friendly: bool
    polyline: str


# ─── Dynamic Re-Ranking Request ──────────────────────────────────────────────

class MooReRankRequest(BaseModel):
    routes: List[RouteResult]
    user_preferences: UserPreferences
    origin: Optional[str] = None
    destination: Optional[str] = None
    powertrain: Optional[str] = None


# ─── Strategy Comparison Schema ──────────────────────────────────────────────

class StrategyComparisonItem(BaseModel):
    strategy_name: str
    route_id: str
    duration_min: float
    delay_pct: float
    co2_kg: float
    pollution_index: float


# ─── Full Response ────────────────────────────────────────────────────────────

class TrafficFetchResponse(BaseModel):
    origin: str
    destination: str
    fetched_at: str
    powertrain: str
    user_preferences: UserPreferences
    routes: List[RouteResult]
    recommended_route_id: str
    ml_model_metrics: Optional[dict] = None
    note: str = "Routes scored and ranked via Multi-Objective Optimization (TOPSIS) & ML Traffic Prediction Engine."
    is_simulated: bool = False
    warning: Optional[str] = None
    strategy_comparison: List[StrategyComparisonItem] = []


# ─── Error ───────────────────────────────────────────────────────────────────

class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
