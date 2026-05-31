"""Feature engineering and feature store persistence."""

from __future__ import annotations

import os
from datetime import date
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

FEATURE_COLUMNS = [
    "lag_1",
    "lag_7",
    "rolling_mean_7",
    "rolling_mean_28",
    "promo",
    "category_id",
    "day_of_week",
    "month",
]


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["sku", "date"])

    for lag in (1, 7):
        df[f"lag_{lag}"] = df.groupby("sku")["quantity"].shift(lag)

    df["rolling_mean_7"] = df.groupby("sku")["quantity"].transform(
        lambda s: s.shift(1).rolling(7, min_periods=1).mean()
    )
    df["rolling_mean_28"] = df.groupby("sku")["quantity"].transform(
        lambda s: s.shift(1).rolling(28, min_periods=1).mean()
    )
    df["day_of_week"] = df["date"].dt.dayofweek
    df["month"] = df["date"].dt.month
    df["target"] = df["quantity"]
    df = df.dropna(subset=["lag_7", "rolling_mean_28"])
    return df


def get_engine():
    url = os.getenv(
        "FEATURE_STORE_URL",
        "postgresql://mluser:mlpass@localhost:5432/feature_store",
    )
    return create_engine(url)


def init_feature_store() -> None:
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS demand_features (
                    date DATE NOT NULL,
                    sku VARCHAR(32) NOT NULL,
                    lag_1 DOUBLE PRECISION,
                    lag_7 DOUBLE PRECISION,
                    rolling_mean_7 DOUBLE PRECISION,
                    rolling_mean_28 DOUBLE PRECISION,
                    promo INTEGER,
                    category_id INTEGER,
                    day_of_week INTEGER,
                    month INTEGER,
                    target DOUBLE PRECISION,
                    version VARCHAR(16) DEFAULT 'v1',
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (date, sku, version)
                );
                """
            )
        )


def save_feature_snapshot(df: pd.DataFrame, path: Path, version: str = "v1") -> int:
    out = build_features(df)
    out["date"] = out["date"].dt.date
    out["version"] = version
    cols = ["date", "sku"] + FEATURE_COLUMNS + ["target", "version"]
    path.parent.mkdir(parents=True, exist_ok=True)
    out[cols].to_parquet(path, index=False)
    return len(out)


def upsert_features(df: pd.DataFrame, version: str = "v1") -> int:
    snapshot_path = Path(os.getenv("FEATURE_SNAPSHOT_PATH", "data/processed/features.parquet"))
    n = save_feature_snapshot(df, snapshot_path, version=version)
    try:
        init_feature_store()
        payload = pd.read_parquet(snapshot_path)
        engine = get_engine()
        payload.to_sql("demand_features", engine, if_exists="replace", index=False)
    except Exception as exc:
        print(f"Feature store DB unavailable, snapshot only: {exc}")
    return n


def load_features(version: str = "v1") -> pd.DataFrame:
    engine = get_engine()
    query = text(
        "SELECT * FROM demand_features WHERE version = :version ORDER BY date, sku"
    )
    return pd.read_sql(query, engine, params={"version": version})


def load_features_for_inference(sku: str, as_of: date, version: str = "v1") -> dict | None:
    snapshot = os.getenv("FEATURE_SNAPSHOT_PATH")
    if snapshot and Path(snapshot).exists():
        df = pd.read_parquet(snapshot)
        df["date"] = pd.to_datetime(df["date"]).dt.date
        mask = (df["sku"] == sku) & (df["date"] == as_of) & (df.get("version", "v1") == version)
        hit = df.loc[mask]
        if hit.empty:
            return None
        return hit.iloc[0].to_dict()

    engine = get_engine()
    query = text(
        """
        SELECT * FROM demand_features
        WHERE sku = :sku AND date = :as_of AND version = :version
        LIMIT 1
        """
    )
    row = pd.read_sql(
        query, engine, params={"sku": sku, "as_of": as_of, "version": version}
    )
    if row.empty:
        return None
    return row.iloc[0].to_dict()
