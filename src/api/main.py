"""FastAPI inference service with Prometheus metrics."""

from __future__ import annotations

import os
import time
from datetime import date
from pathlib import Path

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel, Field
from starlette.responses import Response

from src.features import FEATURE_COLUMNS, load_features_for_inference

MODEL_PATH = Path(os.getenv("MODEL_PATH", "models/model.joblib"))

REQUESTS = Counter("api_requests_total", "Total API requests", ["endpoint", "status"])
LATENCY = Histogram(
    "api_request_duration_seconds",
    "Request latency",
    ["endpoint"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0),
)

app = FastAPI(title="Demand Forecast API", version="1.0.0")
_model_bundle: dict | None = None


class PredictRequest(BaseModel):
    sku: str = Field(..., examples=["SKU-001"])
    as_of: date = Field(..., description="Forecast date")
    promo: int = Field(0, ge=0, le=1)


class PredictResponse(BaseModel):
    sku: str
    as_of: date
    predicted_quantity: float
    model_version: str


def load_model() -> dict:
    global _model_bundle
    if _model_bundle is None:
        if not MODEL_PATH.exists():
            raise FileNotFoundError(f"Model not found: {MODEL_PATH}")
        _model_bundle = joblib.load(MODEL_PATH)
    return _model_bundle


@app.on_event("startup")
def startup() -> None:
    try:
        load_model()
    except FileNotFoundError:
        pass  # health still works; train step must run first


@app.get("/health")
def health():
    ready = MODEL_PATH.exists()
    REQUESTS.labels(endpoint="health", status="ok" if ready else "degraded").inc()
    return {"status": "ok" if ready else "degraded", "model_loaded": ready}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/predict", response_model=PredictResponse)
def predict(body: PredictRequest):
    start = time.perf_counter()
    try:
        bundle = load_model()
        model = bundle["model"]
        row = load_features_for_inference(body.sku, body.as_of)
        if row is None:
            raise HTTPException(
                status_code=404,
                detail=f"No features for sku={body.sku} date={body.as_of}",
            )
        row["promo"] = body.promo
        X = pd.DataFrame([{c: row[c] for c in FEATURE_COLUMNS}])
        pred = float(model.predict(X)[0])
        REQUESTS.labels(endpoint="predict", status="ok").inc()
        return PredictResponse(
            sku=body.sku,
            as_of=body.as_of,
            predicted_quantity=round(pred, 2),
            model_version="lgbm-v1",
        )
    except HTTPException:
        REQUESTS.labels(endpoint="predict", status="error").inc()
        raise
    except Exception as exc:
        REQUESTS.labels(endpoint="predict", status="error").inc()
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    finally:
        LATENCY.labels(endpoint="predict").observe(time.perf_counter() - start)


@app.post("/predict/batch")
def predict_batch(features: list[dict]):
    """Direct feature vector inference (for load tests / MDD)."""
    start = time.perf_counter()
    try:
        bundle = load_model()
        model = bundle["model"]
        df = pd.DataFrame(features)
        missing = set(FEATURE_COLUMNS) - set(df.columns)
        if missing:
            raise HTTPException(400, f"Missing features: {missing}")
        preds = model.predict(df[FEATURE_COLUMNS])
        REQUESTS.labels(endpoint="predict_batch", status="ok").inc()
        return {"predictions": [float(p) for p in preds]}
    finally:
        LATENCY.labels(endpoint="predict_batch").observe(time.perf_counter() - start)
