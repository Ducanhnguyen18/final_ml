FROM python:3.11-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV MLFLOW_TRACKING_URI=file:///tmp/mlruns \
    FEATURE_SNAPSHOT_PATH=/app/data/processed/features.parquet

RUN python src/generate_data.py \
    && python -c "import pandas as pd; from src.features import save_feature_snapshot; save_feature_snapshot(pd.read_csv('data/raw/sales.csv'), __import__('pathlib').Path('data/processed/features.parquet'))" \
    && python src/train.py

EXPOSE 8000
CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
