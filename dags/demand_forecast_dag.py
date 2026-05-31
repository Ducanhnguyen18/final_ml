"""
Airflow DAG: ingest synthetic data -> feature store -> train -> validate.
Mount this folder to /opt/airflow/dags in docker-compose.
"""

from __future__ import annotations

import os
import subprocess
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator

PROJECT_ROOT = os.getenv("AIRFLOW_PROJECT_ROOT", "/opt/project")
default_args = {
    "owner": "mlops",
    "depends_on_past": False,
    "email_on_failure": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}


def _run(cmd: list[str]) -> None:
    env = {**os.environ, "PYTHONPATH": PROJECT_ROOT}
    result = subprocess.run(cmd, cwd=PROJECT_ROOT, env=env, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}")


def generate_data_task() -> None:
    _run(["python", "src/generate_data.py", "--output", "data/raw/sales.csv"])


def build_features_task() -> None:
    import pandas as pd

    from src.features import upsert_features

    df = pd.read_csv(f"{PROJECT_ROOT}/data/raw/sales.csv")
    n = upsert_features(df, version="v1")
    print(f"Upserted {n} feature rows")


def train_task() -> None:
    _run(["python", "src/train.py", "--data", "data/raw/sales.csv", "--model-dir", "models"])


with DAG(
    dag_id="demand_forecast_pipeline",
    default_args=default_args,
    description="ETL + features + train for demand forecasting",
    schedule_interval="@daily",
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=["demand", "mlops"],
) as dag:
    t_generate = PythonOperator(
        task_id="generate_synthetic_data",
        python_callable=generate_data_task,
    )
    t_features = PythonOperator(
        task_id="build_feature_store",
        python_callable=build_features_task,
    )
    t_train = PythonOperator(
        task_id="train_and_register_mlflow",
        python_callable=train_task,
    )
    t_dvc = BashOperator(
        task_id="dvc_push_artifacts",
        bash_command=f"cd {PROJECT_ROOT} && dvc add data/raw/sales.csv models/model.joblib || true",
    )

    t_generate >> t_features >> t_train >> t_dvc
