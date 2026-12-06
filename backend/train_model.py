"""
CLI script to train, evaluate, and save the ML Traffic Predictor model.
Run: python train_model.py
"""

import sys
import logging
from services.ml_traffic_predictor import train_ml_model, generate_synthetic_historical_dataset

logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(levelname)-8s  %(message)s")

if __name__ == "__main__":
    print("==================================================")
    print("   Urban Mobility ML Traffic Model Trainer         ")
    print("==================================================")
    
    print("\n1. Generating synthetic urban historical dataset...")
    df = generate_synthetic_historical_dataset(n_samples=5000)
    print(f"   Generated {len(df)} records.")
    
    print("\n2. Training Scikit-Learn HistGradientBoostingRegressor model...")
    model, metrics = train_ml_model(force_retrain=True)
    
    print("\n==================================================")
    print("   MODEL EVALUATION METRICS                       ")
    print("==================================================")
    print(f"   R² Score (Accuracy):   {metrics.get('r2_score'):.4f}")
    print(f"   Mean Absolute Error:   {metrics.get('mae'):.4f}")
    print(f"   Root Mean Sq Error:    {metrics.get('rmse'):.4f}")
    print(f"   Training Samples:      {metrics.get('samples')}")
    print("==================================================")
    print("   Model saved successfully!")
