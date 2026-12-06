"""
Reproduce paper Table III: delay-multiplier prediction on held-out synthetic data.

Run from the backend folder:
    python evaluate_models.py

All four models use the project's own synthetic generator and ONE shared 80/20
split. Results are written to model_comparison.json (served by the
/traffic/model-comparison endpoint) and model_comparison.csv.

The numbers are whatever this code produces. If they differ from the manuscript,
update the manuscript. Do not tune anything to match the old values.
"""
import csv
import json
from pathlib import Path

import numpy as np
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

from services.ml_traffic_predictor import generate_synthetic_historical_dataset

N_SAMPLES = 5000
TEST_SIZE = 0.20
SPLIT_SEED = 42      # must equal the seed used by train_ml_model(); checked below
TARGET = None        # set the column name here if auto-detection picks the wrong one
EXPECTED_FEATURES = 7

OUT_DIR = Path(__file__).resolve().parent


def metrics(y_true, y_pred):
    return {
        "r2": round(float(r2_score(y_true, y_pred)), 3),
        "mae": round(float(mean_absolute_error(y_true, y_pred)), 3),
        "rmse": round(float(np.sqrt(mean_squared_error(y_true, y_pred))), 3),
    }


def main():
    df = generate_synthetic_historical_dataset(n_samples=N_SAMPLES)
    print("Dataset columns:", list(df.columns))

    target = TARGET
    if target is None:
        candidates = [c for c in df.columns if "multiplier" in c.lower()]
        if len(candidates) != 1:
            raise SystemExit(
                f"Could not auto-detect the target column (found {candidates}). "
                "Set TARGET at the top of this file."
            )
        target = candidates[0]

    features = [c for c in df.select_dtypes(include=[np.number]).columns if c != target]
    print("Target  :", target)
    print("Features:", features)
    if len(features) != EXPECTED_FEATURES:
        print(
            f"WARNING: {len(features)} features found, the paper says {EXPECTED_FEATURES}. "
            "Remove any column that is derived from the target (data leakage) before trusting the results."
        )

    X, y = df[features].to_numpy(), df[target].to_numpy()
    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=TEST_SIZE, random_state=SPLIT_SEED
    )

    models = [
        ("Historical-mean baseline", DummyRegressor(strategy="mean"), False),
        ("Linear regression", LinearRegression(), False),
        ("Random forest", RandomForestRegressor(n_estimators=100, random_state=SPLIT_SEED, n_jobs=-1), False),
        (
            "HistGradientBoosting (proposed)",
            HistGradientBoostingRegressor(
                max_iter=150, learning_rate=0.08, max_leaf_nodes=31, random_state=SPLIT_SEED
            ),
            True,
        ),
    ]

    rows = []
    for name, model, proposed in models:
        model.fit(X_tr, y_tr)
        rows.append({"name": name, "proposed": proposed, **metrics(y_te, model.predict(X_te))})

    # Consistency check against the model stored by the backend
    try:
        from services.ml_traffic_predictor import get_ml_predictor

        stored = get_ml_predictor().metrics
        mine = rows[-1]["r2"]
        print(f"\nStored backend R2 = {stored.get('r2_score')}, this script R2 = {mine}")
        if abs(float(stored.get("r2_score", mine)) - mine) > 0.005:
            print("WARNING: differs from the stored model. Check the split seed and hyperparameters "
                  "used in train_ml_model() and make this script match them.")
    except Exception as exc:  # noqa: BLE001
        print("Could not compare with the stored model:", exc)

    result = {
        "dataset": "Synthetic rule-generated records",
        "n_samples": int(len(df)),
        "n_train": int(len(X_tr)),
        "n_test": int(len(X_te)),
        "split_seed": SPLIT_SEED,
        "target": target,
        "features": features,
        "rf_trees": 100,
        "models": rows,
        "note": ("Held-out synthetic split. The targets come from the same rules the models learn, "
                 "so these values measure recovery of the generator, not forecasting accuracy on real traffic."),
    }
    (OUT_DIR / "model_comparison.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    with open(OUT_DIR / "model_comparison.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Model", "R2", "MAE", "RMSE"])
        for r in rows:
            w.writerow([r["name"], r["r2"], r["mae"], r["rmse"]])

    print(f"\nTable III (test n = {len(X_te)}, train n = {len(X_tr)})")
    print(f"{'Model':34s}{'R2':>8s}{'MAE':>8s}{'RMSE':>8s}")
    for r in rows:
        print(f"{r['name']:34s}{r['r2']:8.3f}{r['mae']:8.3f}{r['rmse']:8.3f}")
    print("\nSaved model_comparison.json and model_comparison.csv")


if __name__ == "__main__":
    main()