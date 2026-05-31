#!/usr/bin/env bash
# Manual deploy helper for Yandex Cloud Serverless Containers
set -euo pipefail

: "${YC_REGISTRY_ID:?Set YC_REGISTRY_ID}"
: "${YC_SERVERLESS_CONTAINER_ID:?Set YC_SERVERLESS_CONTAINER_ID}"
: "${FEATURE_STORE_URL:?Set FEATURE_STORE_URL}"

TAG="${1:-latest}"
IMAGE="cr.yandex/${YC_REGISTRY_ID}/demand-forecast-api:${TAG}"

docker build -t "demand-forecast-api:${TAG}" .
yc container registry configure-docker
docker tag "demand-forecast-api:${TAG}" "$IMAGE"
docker push "$IMAGE"

yc serverless container revision deploy \
  --container-id "$YC_SERVERLESS_CONTAINER_ID" \
  --image "$IMAGE" \
  --cores 1 \
  --memory 512MB \
  --execution-timeout 30s \
  --environment MODEL_PATH=/app/models/model.joblib \
  --environment FEATURE_STORE_URL="$FEATURE_STORE_URL" \
  --environment FEATURE_SNAPSHOT_PATH=/app/data/processed/features.parquet

echo "Deployed $IMAGE"
