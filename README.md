# Demand Forecast MLOps (final_ml)

ML-система прогноза спроса по SKU: **уровень зрелости 2**, деплой в **Яндекс Облако**, оркестрация **Airflow**, синтетические данные.

## Документация (задание)

| Шаг | Файл |
|-----|------|
| 1. Цель и метрики | [docs/GOALS.md](docs/GOALS.md) |
| 2. ML-манифест (12 разделов, L2) | [docs/ML_MANIFEST.md](docs/ML_MANIFEST.md) |
| 4. SLI/SLO | [docs/SLI_SLO.md](docs/SLI_SLO.md) |
| 5. ADR + MDD | [docs/adr/001-api-backend-latency.md](docs/adr/001-api-backend-latency.md) |

## Быстрый старт (локально)

### Вариант A — без Docker (проще)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
bash scripts/run_local.sh
uvicorn src.api.main:app --reload --port 8000
```

### Вариант B — полный стек (Docker)

> **Docker Desktop должен быть запущен.** Проверка: `docker ps`  
> Если ошибка `Cannot connect to the Docker daemon` — откройте **Docker Desktop** и подождите ~30 сек.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt   # без Airflow (конфликт SQLAlchemy)
# Airflow ставится только в Docker (requirements-airflow.txt)

docker compose up -d
# Postgres доступен на localhost:5433 (не 5432!)
MLFLOW_TRACKING_URI=http://localhost:5001 bash scripts/run_pipeline.sh
```

| Сервис | URL |
|--------|-----|
| API | http://localhost:8000/docs |
| MLflow | http://localhost:5001 |
| Airflow | http://localhost:8080 (admin/admin) |
| Prometheus | http://localhost:9090 |

### Пример запроса

```bash
curl http://localhost:8000/health

curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"sku":"SKU-001","as_of":"2024-06-15","promo":0}'
```

## MDD-анализ (шаг 5)

```bash
python scripts/generate_latency_samples.py
python scripts/mdd_latency_test.py
cat data/mdd/test_result.json
```

## DVC

```bash
dvc repro
dvc metrics show
```

## Деплой в Яндекс Облако

Инструкция: [deploy/yandex-cloud/README.md](deploy/yandex-cloud/README.md)

```bash
export YC_REGISTRY_ID=crp0m27eh7d35vpq9atl YC_SERVERLESS_CONTAINER_ID=... FEATURE_STORE_URL=...
bash deploy/yandex-cloud/deploy.sh latest
```

CI/CD: `.github/workflows/deploy-yandex.yml` (нужны secrets `YC_*`).

## Структура

```
src/           # generate_data, features, train, api
dags/          # Airflow DAG
docs/          # manifest, SLI/SLO, ADR, goals
scripts/       # pipeline, MDD tests
deploy/        # Yandex Cloud
monitoring/    # Prometheus
.github/       # CI/CD
```

## Стек (Maturity Level 2)

- **Git** + **DVC** — версионирование
- **GitHub Actions** — CI/CD
- **PostgreSQL** — feature store
- **MLflow** — эксперименты и модели
- **Airflow** — ETL / train DAG
- **FastAPI** — serving
- **Prometheus** — мониторинг
- **Yandex Cloud** — Container Registry + Serverless Containers
# final_ml
