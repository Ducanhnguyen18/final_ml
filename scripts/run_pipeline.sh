#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

export PYTHONPATH="${PYTHONPATH:-}:$(pwd)"
# 5433 на хосте — чтобы не конфликтовать с локальным Postgres на 5432
export FEATURE_STORE_URL="${FEATURE_STORE_URL:-postgresql://mluser:mlpass@localhost:5433/feature_store}"
export FEATURE_SNAPSHOT_PATH="${FEATURE_SNAPSHOT_PATH:-$(pwd)/data/processed/features.parquet}"
# file:// по умолчанию; для Docker MLflow: MLFLOW_TRACKING_URI=http://localhost:5001
export MLFLOW_TRACKING_URI="${MLFLOW_TRACKING_URI:-file://$(pwd)/mlruns}"

echo "==> Generate synthetic data"
python src/generate_data.py --output data/raw/sales.csv

echo "==> Build feature store"
python -c "
import pandas as pd
from src.features import upsert_features
df = pd.read_csv('data/raw/sales.csv')
print('rows:', upsert_features(df))
"

echo "==> Train model"
python src/train.py --data data/raw/sales.csv --model-dir models

echo "==> Done. Start API:"
echo "  export PYTHONPATH=. FEATURE_SNAPSHOT_PATH=$FEATURE_SNAPSHOT_PATH"
echo "  uvicorn src.api.main:app --reload --port 8000"
