# Деплой в Яндекс Облако

## Архитектура

| Компонент | Сервис YC |
|-----------|-----------|
| API inference | **Serverless Containers** |
| Docker-образ | **Container Registry** |
| Feature store + MLflow DB | **Managed PostgreSQL** |
| Артефакты DVC/MLflow | **Object Storage** (S3-совместимый) |
| Мониторинг | **Monitoring** + Prometheus `/metrics` на API |
| Оркестрация | Airflow на **Compute Cloud** VM или локально в Docker |

## 1. Подготовка

```bash
# Установка CLI: https://cloud.yandex.ru/docs/cli/quickstart
yc init
export YC_FOLDER_ID=$(yc config get folder-id)
```

Создайте:

1. Container Registry: `yc container registry create --name mlops-registry`
2. Service Account с ролями `container-registry.images.pusher`, `serverless.containers.invoker`
3. Managed PostgreSQL (3 БД: `feature_store`, `mlflow`, `airflow`)
4. Serverless Container: `yc serverless container create --name demand-api`

## 2. Сборка и пуш образа

```bash
cd /path/to/final_ml
yc container registry configure-docker
export YC_REGISTRY_ID=crp0m27eh7d35vpq9atl
docker build -t cr.yandex/$YC_REGISTRY_ID/demand-forecast-api:latest .
docker push cr.yandex/$YC_REGISTRY_ID/demand-forecast-api:latest
```

## 3. Деплой ревизии Serverless Container

```bash
export CONTAINER_ID=<serverless-container-id>
export PG_URL="postgresql://user:pass@c-<cluster>.rw.mdb.yandexcloud.net:6432/feature_store"

yc serverless container revision deploy \
  --container-id "$CONTAINER_ID" \
  --image "cr.yandex/$YC_REGISTRY_ID/demand-forecast-api:latest" \
  --cores 1 \
  --memory 512MB \
  --execution-timeout 30s \
  --service-account-id <sa-id> \
  --environment MODEL_PATH=/app/models/model.joblib \
  --environment FEATURE_STORE_URL="$PG_URL"

# Публичный invoker (для демо)
yc serverless container allow-unauthenticated-invoke --name demand-api
```

URL API:

```bash
yc serverless container get --name demand-api
# invoke: https://<container-id>.containers.yandexcloud.net/
```

## 4. Object Storage для DVC

```bash
dvc remote add -d yandex s3://<bucket>/dvc
dvc remote modify yandex endpointurl https://storage.yandexcloud.net
dvc remote modify yandex region ru-central1
# credentials via `dvc remote modify --local yandex access_key_id ...`
```

## 5. Airflow на VM (опционально)

```bash
# Ubuntu VM + Docker
git clone <repo> && cd final_ml
docker compose up -d airflow mlflow postgres
```

UI: `http://<vm-ip>:8080` (admin/admin)

## 6. GitHub Actions secrets

| Secret | Описание |
|--------|----------|
| `YC_SA_JSON_CREDENTIALS` | JSON ключ SA |
| `YC_FOLDER_ID` | ID каталога |
| `YC_REGISTRY_ID` | `crp0m27eh7d35vpq9atl` |
| `YC_SERVERLESS_CONTAINER_ID` | ID контейнера |
| `YC_SA_ID` | ID SA для revision |
| `FEATURE_STORE_URL` | PostgreSQL URL |
| `MLFLOW_TRACKING_URI` | URL MLflow |

## 7. Проверка

```bash
curl https://<container-id>.containers.yandexcloud.net/health
curl -X POST https://<...>/predict \
  -H "Content-Type: application/json" \
  -d '{"sku":"SKU-001","as_of":"2024-06-01","promo":0}'
```
