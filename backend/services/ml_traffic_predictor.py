"""
Machine Learning Traffic & Travel Time Prediction Module (Objective 2).

Uses historical traffic, temporal, and geographical features to predict
traffic congestion severity and route travel time.

Features used:
  - hour_of_day (0-23)
  - day_of_week (0-6)
  - is_weekend (0 or 1)
  - is_rush_hour (0 or 1: 7:30-9:30 AM or 17:00-19:30 PM)
  - distance_km (route length)
  - free_flow_duration_min (unaware baseline)
  - urban_density_index (corridor congestion factor)

Model:
  HistGradientBoostingRegressor trained on synthetic urban traffic data.
  Target: delay_multiplier (aware_duration / free_flow_duration)
"""

import os
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Tuple, Optional
import numpy as np
import pandas as pd
import joblib
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score, mean_absolute_error, mean_squared_error

logger = logging.getLogger(__name__)

IST = timezone(timedelta(hours=5, minutes=30))

MODEL_DIR = os.path.join(os.path.dirname(__file__), "..", "models_saved")
MODEL_PATH = os.path.join(MODEL_DIR, "traffic_model.joblib")
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
DATA_PATH = os.path.join(DATA_DIR, "traffic_historical_dataset.csv")

FEATURE_COLUMNS = [
    "hour_of_day",
    "day_of_week",
    "is_weekend",
    "is_rush_hour",
    "distance_km",
    "free_flow_duration_min",
    "urban_density_index",
]


def extract_features(
    distance_km: float,
    free_flow_duration_min: float,
    departure_dt: Optional[datetime] = None,
    urban_density_index: float = 1.0,
) -> Dict[str, float]:
    """Extract model input features from route metrics and timestamp (normalized to IST)."""
    if departure_dt is None:
        departure_dt = datetime.now(IST)
    elif departure_dt.tzinfo is not None:
        departure_dt = departure_dt.astimezone(IST)

    hour = departure_dt.hour + (departure_dt.minute / 60.0)
    day_of_week = departure_dt.weekday()  # 0=Mon, 6=Sun
    is_weekend = 1.0 if day_of_week in (5, 6) else 0.0

    # Rush hour windows: Morning 7:30-9:30 AM (7.5 - 9.5), Evening 5:00-7:30 PM (17.0 - 19.5)
    is_morning_rush = (7.5 <= hour <= 9.5) and (is_weekend == 0.0)
    is_evening_rush = (17.0 <= hour <= 19.5) and (is_weekend == 0.0)
    is_rush_hour = 1.0 if (is_morning_rush or is_evening_rush) else 0.0

    return {
        "hour_of_day": round(hour, 2),
        "day_of_week": float(day_of_week),
        "is_weekend": is_weekend,
        "is_rush_hour": is_rush_hour,
        "distance_km": round(distance_km, 2),
        "free_flow_duration_min": round(free_flow_duration_min, 2),
        "urban_density_index": round(urban_density_index, 2),
    }


def generate_synthetic_historical_dataset(n_samples: int = 5000) -> pd.DataFrame:
    """
    Generate realistic synthetic urban traffic historical dataset.
    Reflects morning/evening rush hour peaks, weekend lower congestion,
    and distance-correlated congestion accumulation.
    """
    np.random.seed(42)

    hours = np.random.uniform(0, 24, n_samples)
    days = np.random.randint(0, 7, n_samples)
    distances = np.random.uniform(2.0, 45.0, n_samples)
    density_indices = np.random.uniform(0.7, 1.4, n_samples)

    records = []
    for h, d, dist, density in zip(hours, days, distances, density_indices):
        free_flow_min = (dist / 45.0) * 60.0  # ~45 km/h urban free flow
        is_wknd = 1.0 if d in (5, 6) else 0.0
        is_rush = 1.0 if ((7.5 <= h <= 9.5 or 17.0 <= h <= 19.5) and is_wknd == 0.0) else 0.0

        base_mult = 1.0
        if is_rush:
            congestion_boost = np.random.uniform(0.45, 0.85) * density
        elif 10.0 <= h <= 16.0 and not is_wknd:
            congestion_boost = np.random.uniform(0.15, 0.35) * density
        elif is_wknd and 12.0 <= h <= 20.0:
            congestion_boost = np.random.uniform(0.20, 0.40) * density
        else:
            congestion_boost = np.random.uniform(0.02, 0.12)

        noise = np.random.normal(0, 0.04)
        delay_multiplier = max(1.0, base_mult + congestion_boost + noise)

        records.append({
            "hour_of_day": round(h, 2),
            "day_of_week": float(d),
            "is_weekend": is_wknd,
            "is_rush_hour": is_rush,
            "distance_km": round(dist, 2),
            "free_flow_duration_min": round(free_flow_min, 2),
            "urban_density_index": round(density, 2),
            "delay_multiplier": round(delay_multiplier, 3),
        })

    df = pd.DataFrame(records)
    os.makedirs(DATA_DIR, exist_ok=True)
    df.to_csv(DATA_PATH, index=False)
    logger.info("Saved %d synthetic traffic records to %s", n_samples, DATA_PATH)
    return df


def train_ml_model(force_retrain: bool = False) -> Tuple[Any, Dict[str, float]]:
    """
    Train or load the ML Traffic Predictor model.
    Returns (fitted_model, evaluation_metrics_dict).
    """
    os.makedirs(MODEL_DIR, exist_ok=True)

    if os.path.exists(MODEL_PATH) and not force_retrain:
        try:
            saved_data = joblib.load(MODEL_PATH)
            logger.info("Loaded pre-trained ML Traffic Model from %s", MODEL_PATH)
            return saved_data["model"], saved_data.get("metrics", {})
        except Exception as e:
            logger.warning("Could not load saved model (%s), retraining...", e)

    if not os.path.exists(DATA_PATH):
        df = generate_synthetic_historical_dataset()
    else:
        df = pd.read_csv(DATA_PATH)

    X = df[FEATURE_COLUMNS]
    y = df["delay_multiplier"]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    model = HistGradientBoostingRegressor(
        max_iter=150,
        learning_rate=0.08,
        max_leaf_nodes=31,
        random_state=42,
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    metrics = {
        "r2_score": round(float(r2_score(y_test, y_pred)), 4),
        "mae": round(float(mean_absolute_error(y_test, y_pred)), 4),
        "rmse": round(float(np.sqrt(mean_squared_error(y_test, y_pred))), 4),
        "samples": len(df),
    }

    joblib.dump({"model": model, "metrics": metrics, "feature_names": FEATURE_COLUMNS}, MODEL_PATH)
    logger.info("Trained & saved ML Traffic Model. Metrics: %s", metrics)
    return model, metrics


class MLTrafficPredictor:
    """Inference engine wrapper for the trained Scikit-Learn Traffic Model."""

    def __init__(self):
        self.model, self.metrics = train_ml_model()

    def predict_route_traffic(
        self,
        distance_km: float,
        free_flow_duration_min: float,
        departure_dt: Optional[datetime] = None,
        urban_density_index: float = 1.0,
    ) -> Dict[str, Any]:
        """Predict expected delay multiplier, predicted travel time, and delay min."""
        feats = extract_features(
            distance_km=distance_km,
            free_flow_duration_min=free_flow_duration_min,
            departure_dt=departure_dt,
            urban_density_index=urban_density_index,
        )

        df_feat = pd.DataFrame([feats])[FEATURE_COLUMNS]
        predicted_mult = float(self.model.predict(df_feat)[0])
        predicted_mult = max(1.0, predicted_mult)

        predicted_duration_min = round(free_flow_duration_min * predicted_mult, 1)
        predicted_delay_min = round(predicted_duration_min - free_flow_duration_min, 1)

        if predicted_mult < 1.15:
            pred_level = "LOW"
        elif predicted_mult < 1.40:
            pred_level = "MODERATE"
        elif predicted_mult < 1.75:
            pred_level = "HEAVY"
        else:
            pred_level = "SEVERE"

        return {
            "predicted_delay_multiplier": round(predicted_mult, 3),
            "predicted_duration_min": predicted_duration_min,
            "predicted_delay_min": predicted_delay_min,
            "predicted_congestion_level": pred_level,
            "is_rush_hour": bool(feats["is_rush_hour"] == 1.0),
            "features_used": feats,
        }


_predictor_instance: Optional[MLTrafficPredictor] = None


def get_ml_predictor() -> MLTrafficPredictor:
    global _predictor_instance
    if _predictor_instance is None:
        _predictor_instance = MLTrafficPredictor()
    return _predictor_instance