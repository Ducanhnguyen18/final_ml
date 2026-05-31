"""Train demand forecast model and register in MLflow."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import joblib
import lightgbm as lgb
import mlflow
import pandas as pd
from sklearn.metrics import mean_absolute_percentage_error, mean_squared_error
from sklearn.model_selection import train_test_split

from src.features import FEATURE_COLUMNS, build_features


def _needs_proxy_artifacts(artifact_location: str) -> bool:
    return not artifact_location.startswith(
        ("mlflow-artifacts:", "s3://", "http://", "https://", "wasb://", "gs://")
    )


def _setup_experiment(experiment_name: str, tracking_uri: str) -> None:
    if tracking_uri.startswith("http"):
        client = mlflow.tracking.MlflowClient()
        exp = client.get_experiment_by_name(experiment_name)
        if exp is None:
            mlflow.create_experiment(
                experiment_name, artifact_location="mlflow-artifacts:/"
            )
        elif _needs_proxy_artifacts(exp.artifact_location):
            remote_name = f"{experiment_name}-remote"
            if client.get_experiment_by_name(remote_name) is None:
                mlflow.create_experiment(
                    remote_name, artifact_location="mlflow-artifacts:/"
                )
            experiment_name = remote_name
    mlflow.set_experiment(experiment_name)


def train_model(
    data_path: Path,
    model_dir: Path,
    experiment_name: str = "demand-forecast",
) -> dict:
    df = pd.read_csv(data_path)
    featured = build_features(df)
    X = featured[FEATURE_COLUMNS]
    y = featured["target"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, shuffle=False
    )

    model = lgb.LGBMRegressor(
        n_estimators=120,
        learning_rate=0.08,
        max_depth=6,
        random_state=42,
        verbose=-1,
    )
    model.fit(X_train, y_train)
    preds = model.predict(X_test)
    mape = mean_absolute_percentage_error(y_test, preds)
    rmse = mean_squared_error(y_test, preds) ** 0.5

    model_dir.mkdir(parents=True, exist_ok=True)
    model_path = model_dir / "model.joblib"
    joblib.dump({"model": model, "features": FEATURE_COLUMNS}, model_path)

    tracking_uri = os.getenv("MLFLOW_TRACKING_URI", f"file://{(Path('mlruns').resolve())}")
    fallback_uri = f"file://{(Path('mlruns').resolve())}"
    mlflow.set_tracking_uri(tracking_uri)
    try:
        _setup_experiment(experiment_name, tracking_uri)
    except Exception as exc:
        if tracking_uri == fallback_uri:
            raise
        print(f"MLflow server unavailable ({exc}), fallback -> {fallback_uri}")
        mlflow.set_tracking_uri(fallback_uri)
        _setup_experiment(experiment_name, fallback_uri)

    metrics = {"mape": mape, "rmse": rmse}
    metrics_path = Path("metrics.json")
    pd.Series(metrics).to_json(metrics_path, indent=2)

    with mlflow.start_run(run_name="lgbm-demand"):
        mlflow.log_params(
            {
                "n_estimators": 120,
                "learning_rate": 0.08,
                "max_depth": 6,
            }
        )
        mlflow.log_metrics(metrics)
        mlflow.sklearn.log_model(model, "model")
        mlflow.log_artifact(str(model_path))

    return {**metrics, "model_path": str(model_path)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=Path("data/raw/sales.csv"))
    parser.add_argument("--model-dir", type=Path, default=Path("models"))
    args = parser.parse_args()
    metrics = train_model(args.data, args.model_dir)
    print(metrics)


if __name__ == "__main__":
    main()
