"""API smoke tests (run after pipeline)."""

from __future__ import annotations

from pathlib import Path

import joblib
import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.features import FEATURE_COLUMNS

MODEL = Path("models/model.joblib")


@pytest.fixture
def client():
    return TestClient(app)


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert "status" in r.json()


@pytest.mark.skipif(not MODEL.exists(), reason="model not trained")
def test_predict_batch(client):
    bundle = joblib.load(MODEL)
    model = bundle["model"]
    import pandas as pd
    import numpy as np

    row = {c: 1.0 for c in FEATURE_COLUMNS}
    row["promo"] = 0
    row["category_id"] = 1
    X = pd.DataFrame([row])
    expected = float(model.predict(X[FEATURE_COLUMNS])[0])

    r = client.post("/predict/batch", json=[row])
    assert r.status_code == 200
    assert abs(r.json()["predictions"][0] - expected) < 1e-3
