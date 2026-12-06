"""
Route-Level Environmental CO2 Emissions Engine (Objective 3).

Estimates route-level CO2 emissions, fuel/energy consumption, and carbon offset
by incorporating vehicle powertrain, distance, and traffic-induced stop-and-go
fuel consumption multipliers.

Vehicle Types Supported:
  - PETROL (Petrol Internal Combustion Engine Car)
  - DIESEL (Diesel Internal Combustion Engine Car)
  - HYBRID (Hybrid Petrol-Electric Car)
  - ELECTRIC (Battery Electric Vehicle - EV)
  - MOTORCYCLE (Two-wheeler Petrol Engine)
  - BUS (Public Transit Bus)
"""

import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

POWERTRAIN_PROFILES = {
    "PETROL": {
        "label": "Petrol Car",
        "unit": "Liters",
        "base_rate_per_100km": 7.5,      # L / 100 km
        "carbon_factor": 2.31,           # kg CO2 per Liter
        "is_electric": False,
    },
    "DIESEL": {
        "label": "Diesel Car",
        "unit": "Liters",
        "base_rate_per_100km": 6.2,      # L / 100 km
        "carbon_factor": 2.68,           # kg CO2 per Liter
        "is_electric": False,
    },
    "HYBRID": {
        "label": "Hybrid Car",
        "unit": "Liters",
        "base_rate_per_100km": 4.2,      # L / 100 km
        "carbon_factor": 2.31,           # kg CO2 per Liter
        "is_electric": False,
    },
    "ELECTRIC": {
        "label": "Electric Vehicle (EV)",
        "unit": "kWh",
        "base_rate_per_100km": 16.0,     # kWh / 100 km
        "carbon_factor": 0.45,           # kg CO2 per kWh (Average electricity grid intensity)
        "is_electric": True,
    },
    "MOTORCYCLE": {
        "label": "Motorcycle / Scooter",
        "unit": "Liters",
        "base_rate_per_100km": 3.2,      # L / 100 km
        "carbon_factor": 2.31,           # kg CO2 per Liter
        "is_electric": False,
    },
    "BUS": {
        "label": "Public Transit Bus",
        "unit": "Liters",
        "base_rate_per_100km": 28.0,     # L / 100 km (total bus)
        "carbon_factor": 2.68,           # kg CO2 per Liter
        "is_electric": False,
        "passenger_occupancy": 25,       # Avg urban ridership for per-passenger footprint
    },
}

# Congestion multipliers on fuel/energy efficiency
# Stop-and-go traffic and idling severely reduce combustion efficiency
CONGESTION_MULTIPLIERS = {
    "NORMAL": 1.00,
    "SLOW": 1.35,
    "TRAFFIC_JAM": 2.10,
}


def calculate_route_emissions(
    distance_km: float,
    normal_pct: float,
    slow_pct: float,
    jam_pct: float,
    powertrain: str = "PETROL",
) -> Dict[str, Any]:
    """
    Compute total CO2 emissions (kg), fuel/energy consumption, EV savings,
    and Environmental Impact Score (0-100).
    """
    powertrain_key = powertrain.upper()
    profile = POWERTRAIN_PROFILES.get(powertrain_key, POWERTRAIN_PROFILES["PETROL"])

    # Compute weighted congestion multiplier
    f_normal = normal_pct / 100.0
    f_slow = slow_pct / 100.0
    f_jam = jam_pct / 100.0

    total_frac = f_normal + f_slow + f_jam
    if total_frac <= 0.0:
        congestion_mult = CONGESTION_MULTIPLIERS["NORMAL"]
    else:
        # Normalize in case percentages sum to e.g. 99.8% or are partial
        f_norm = f_normal / total_frac
        f_sl = f_slow / total_frac
        f_jm = f_jam / total_frac
        congestion_mult = max(
            1.0,
            (f_norm * CONGESTION_MULTIPLIERS["NORMAL"]) +
            (f_sl * CONGESTION_MULTIPLIERS["SLOW"]) +
            (f_jm * CONGESTION_MULTIPLIERS["TRAFFIC_JAM"])
        )

    # Calculate baseline and traffic-adjusted consumption
    base_consumption = (distance_km / 100.0) * profile["base_rate_per_100km"]
    actual_consumption = base_consumption * congestion_mult

    # CO2 emissions in kg
    co2_emissions_kg = actual_consumption * profile["carbon_factor"]
    co2_per_km_g = (co2_emissions_kg * 1000.0) / max(distance_km, 0.1)

    # For shared public transit (BUS), evaluate per-passenger footprint for fair MOO comparison
    occupancy = profile.get("passenger_occupancy", 1)
    effective_co2_kg = co2_emissions_kg / occupancy
    effective_co2_per_km_g = co2_per_km_g / occupancy

    # Benchmark against standard Petrol Car (solo occupant) for offset calculation
    petrol_profile = POWERTRAIN_PROFILES["PETROL"]
    petrol_consumption = (distance_km / 100.0) * petrol_profile["base_rate_per_100km"] * congestion_mult
    petrol_co2_kg = petrol_consumption * petrol_profile["carbon_factor"]

    ev_savings_kg = max(0.0, petrol_co2_kg - effective_co2_kg)

    # Environmental Impact Score (0 to 100) based on effective per-passenger footprint
    # 100 = 0 g/km CO2, decreases as g/km increases
    # Typical petrol car = ~170 g/km -> score ~ 45
    # EV = ~72 g/km grid -> score ~ 75
    # Bus (25 pass) = ~30 g/km per rider -> score ~ 90
    raw_env_score = 100.0 - (effective_co2_per_km_g * 0.30)
    environmental_score = int(max(0, min(100, round(raw_env_score))))

    return {
        "powertrain": powertrain_key,
        "powertrain_label": profile["label"],
        "unit": profile["unit"],
        "co2_emissions_kg": round(co2_emissions_kg, 3),
        "effective_co2_kg": round(effective_co2_kg, 3),
        "co2_per_km_g": round(co2_per_km_g, 1),
        "effective_co2_per_km_g": round(effective_co2_per_km_g, 1),
        "fuel_energy_consumed": round(actual_consumption, 2),
        "congestion_multiplier": round(congestion_mult, 2),
        "ev_co2_savings_kg": round(ev_savings_kg, 3),
        "environmental_score": environmental_score,
        "is_electric": profile["is_electric"],
    }
