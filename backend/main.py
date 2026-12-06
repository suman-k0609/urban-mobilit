"""
FastAPI application entry point.
AI-Driven Multi-Objective Route Optimization Platform for Sustainable Urban Mobility.
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

_env_path = Path(__file__).resolve().parent / ".env"
if _env_path.exists():
    load_dotenv(dotenv_path=_env_path)
load_dotenv()

from routers import traffic
from services.ml_traffic_predictor import get_ml_predictor

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing ML Traffic Predictor model...")
    predictor = get_ml_predictor()
    logger.info("ML Model pre-warmed. Metrics: %s", predictor.metrics)
    yield


app = FastAPI(
    title="AI-Driven Sustainable Urban Mobility API",
    description=(
        "Full Stack & Data Science Platform for Real-Time Traffic Intelligence, "
        "ML-Based Travel Time Prediction, Environmental CO2 Emissions Engine, "
        "and Multi-Objective Route Optimization (TOPSIS & Pareto Dominance)."
    ),
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(traffic.router, prefix="/traffic", tags=["Traffic & MOO Optimization"])


@app.get("/health", tags=["System"])
async def health_check():
    return {
        "status": "ok",
        "version": "2.0.0",
        "platform": "AI-Driven Multi-Objective Sustainable Urban Mobility",
        "objectives_active": [
            "Obj 1: Real-Time Route Retrieval & Traffic Scoring",
            "Obj 2: Machine Learning Traffic & Duration Prediction",
            "Obj 3: Environmental CO2 Emissions Engine",
            "Obj 4: Multi-Objective Optimization Framework (TOPSIS & Pareto)",
        ],
    }
