"""FastAPI ML price-suggestion microservice for Circulate."""
from __future__ import annotations

import json
import math
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from fastapi import FastAPI, HTTPException, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel, Field, field_validator

from app.features import build_feature_matrix, normalize_text

ML_DIR = Path(__file__).resolve().parents[1]
DEFAULT_ARTIFACT_PATH = ML_DIR / "artifacts" / "price_model.joblib"
DEFAULT_INFO_PATH = ML_DIR / "artifacts" / "model-info.json"

PREDICTIONS_TOTAL = Counter(
    "ml_predictions_total",
    "Total number of price predictions served",
    labelnames=["status"],
)
PREDICTION_LATENCY = Histogram(
    "ml_prediction_duration_seconds",
    "Prediction latency in seconds",
    buckets=[0.001, 0.0025, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5],
)
INPUT_LENGTH_CHARS = Histogram(
    "ml_input_length_chars",
    "Combined title and description character length for input drift monitoring",
    buckets=[10, 25, 50, 100, 200, 400, 800, 1600, 3200],
)


class PredictRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    item_description: str = Field(default="", max_length=4000)
    category_name: str = Field(default="", max_length=200)
    brand_name: str = Field(default="unknown", max_length=120)
    item_condition_id: int = Field(default=3, ge=1, le=5)
    shipping: int = Field(default=0, ge=0, le=1)

    @field_validator("name")
    @classmethod
    def strip_non_empty_name(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("name must not be blank")
        return cleaned

    @field_validator("shipping", mode="before")
    @classmethod
    def coerce_shipping_bool(cls, v: Any) -> int:
        if isinstance(v, bool):
            return 1 if v else 0
        return v


class PredictResponse(BaseModel):
    suggested_price: float
    low: float
    high: float
    model_version: str


class ModelState:
    bundle: dict[str, Any] | None = None
    info: dict[str, Any] = {}


state = ModelState()


def load_artifacts() -> None:
    artifact_path = Path(os.getenv("MODEL_ARTIFACT_PATH", str(DEFAULT_ARTIFACT_PATH)))
    info_path = Path(os.getenv("MODEL_INFO_PATH", str(DEFAULT_INFO_PATH)))
    if not artifact_path.exists():
        raise FileNotFoundError(f"Model artifact not found at {artifact_path}")
    state.bundle = joblib.load(artifact_path)
    if info_path.exists():
        state.info = json.loads(info_path.read_text(encoding="utf-8"))
    else:
        state.info = {
            "version": state.bundle.get("version", "ridge-v1.0.0"),
            "trained_at": "unknown",
            "rmsle": state.bundle.get("rmsle", 0.5),
            "training_rows": 0,
            "feature_count": 0,
            "data_source": "unknown",
        }


@asynccontextmanager
async def lifespan(_app: FastAPI):
    load_artifacts()
    yield
    state.bundle = None


app = FastAPI(
    title="Circulate ML Price Suggestion Service",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health")
def health() -> dict[str, Any]:
    if state.bundle is None:
        raise HTTPException(status_code=503, detail="model not loaded")
    return {
        "status": "ok",
        "model_loaded": True,
        "model_version": state.info.get("version", state.bundle.get("version", "unknown")),
        "data_source": state.info.get("data_source", "unknown"),
    }


@app.get("/model-info")
def model_info() -> dict[str, Any]:
    if state.bundle is None:
        raise HTTPException(status_code=503, detail="model not loaded")
    return {
        "version": state.info.get("version", "ridge-v1.0.0"),
        "trained_at": state.info.get("trained_at", "unknown"),
        "rmsle": state.info.get("rmsle", 0.0),
        "training_rows": state.info.get("training_rows", 0),
        "holdout_rows": state.info.get("holdout_rows", 0),
        "feature_count": state.info.get("feature_count", 0),
        "data_source": state.info.get("data_source", "unknown"),
        "artifact_size_mb": state.info.get("artifact_size_mb", 0.0),
    }


@app.post("/predict", response_model=PredictResponse)
def predict(payload: PredictRequest) -> PredictResponse:
    if state.bundle is None:
        PREDICTIONS_TOTAL.labels(status="error").inc()
        raise HTTPException(status_code=503, detail="model not loaded")

    started = time.perf_counter()
    try:
        combined_text = normalize_text(payload.name, payload.item_description)
        INPUT_LENGTH_CHARS.observe(len(combined_text))

        features = build_feature_matrix(
            [payload.model_dump()],
            state.bundle["text_vectorizer"],
            state.bundle["cat_encoder"],
            fit=False,
        )
        log_pred = float(np.clip(state.bundle["model"].predict(features)[0], 0.0, 10.0))
        suggested = max(1.0, math.expm1(log_pred))

        residual_std = float(state.bundle.get("residual_std", 0.5))
        spread = min(max(0.45 * residual_std, 0.15), 0.35)
        low = max(1.0, math.expm1(max(0.0, log_pred - spread)))
        high = max(suggested, math.expm1(log_pred + spread))

        PREDICTIONS_TOTAL.labels(status="ok").inc()
        return PredictResponse(
            suggested_price=round(suggested, 2),
            low=round(min(low, suggested), 2),
            high=round(max(high, suggested), 2),
            model_version=str(state.info.get("version", state.bundle.get("version", "ridge-v1.0.0"))),
        )
    except Exception as exc:
        PREDICTIONS_TOTAL.labels(status="error").inc()
        raise HTTPException(status_code=500, detail=f"prediction failed: {exc}") from exc
    finally:
        PREDICTION_LATENCY.observe(time.perf_counter() - started)


@app.get("/metrics")
def metrics() -> Response:
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
