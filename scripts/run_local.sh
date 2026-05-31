#!/usr/bin/env bash
# Локальный pipeline без Docker (Postgres / Airflow / MLflow не нужны)
set -euo pipefail
cd "$(dirname "$0")/.."

export PYTHONPATH="${PYTHONPATH:-}:$(pwd)"
export FEATURE_SNAPSHOT_PATH="${FEATURE_SNAPSHOT_PATH:-$(pwd)/data/processed/features.parquet}"
export MLFLOW_TRACKING_URI="${MLFLOW_TRACKING_URI:-file://$(pwd)/mlruns}"

echo "==> Generate synthetic data"
python src/generate_data.py --output data/raw/sales.csv

echo "==> Build feature snapshot (no Postgres required)"
python -c "
import pandas as pd
from src.features import upsert_features
df = pd.read_csv('data/raw/sales.csv')
print('rows:', upsert_features(df))
"

echo "==> Train model"
python src/train.py --data data/raw/sales.csv --model-dir models

echo "==> MDD latency test"
python scripts/generate_latency_samples.py
python scripts/mdd_latency_test.py

echo ""
echo "Done. Start API:"
echo "  source .venv/bin/activate"
echo "  export PYTHONPATH=. FEATURE_SNAPSHOT_PATH=$FEATURE_SNAPSHOT_PATH"
echo "  uvicorn src.api.main:app --reload --port 8000"
