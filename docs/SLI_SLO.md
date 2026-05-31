# SLI / SLO — управление рисками

Окно измерения: **30 дней**. Error budget = **100% − SLO**.

---

## 1. API (FastAPI / Yandex Serverless Container)

| Уровень | SLI | SLO | Error budget |
|---------|-----|-----|--------------|
| **Технический** | p95 `api_request_duration_seconds` < 200 ms | 99.5% запросов | 0.5% (~3.6 ч/мес) |
| **Технический** | CPU utilization контейнера < 70% | avg < 70% | — |
| **Модельный** | — (inference внутри API) | inference < 50 ms p95 | — |
| **Бизнесовый** | Доля успешных `/predict` (HTTP 2xx) | ≥ 99.9% | 0.1% |

---

## 2. Модель (LightGBM)

| Уровень | SLI | SLO | Error budget |
|---------|-----|-----|--------------|
| **Технический** | Время batch-inference 1000 SKU | < 30 s | — |
| **Модельный** | MAPE на hold-out | < 15% | retrain при > 17% 3 дня подряд |
| **Модельный** | PSI (`quantity`) | < 0.2 | алерт при ≥ 0.25 |
| **Бизнесовый** | Stockout rate (оценка по симуляции) | ↓ 10% vs baseline | откат модели |

---

## 3. Pipeline (Airflow DAG `demand_forecast_pipeline`)

| Уровень | SLI | SLO | Error budget |
|---------|-----|-----|--------------|
| **Технический** | DAG success rate | ≥ 99% | 1% failed runs (~7/год) |
| **Технический** | Длительность DAG | < 30 min p95 | — |
| **Модельный** | MAPE после retrain vs prod | не хуже +5% | блокировка promote |
| **Бизнесовый** | Свежесть прогноза | данные < 24 ч | эскалация P1 |

---

## 4. Feature Store (PostgreSQL)

| Уровень | SLI | SLO | Error budget |
|---------|-----|-----|--------------|
| **Технический** | Read latency p95 | < 100 ms | — |
| **Модельный** | % NULL в обязательных фичах | < 1% | — |
| **Модельный** | Расхождение offline/online фич | < 0.1% rows | — |
| **Бизнесовый** | Покрытие SKU с актуальными фичами | 100% топ-50 SKU | — |

---

## 5. MLflow

| Уровень | SLI | SLO | Error budget |
|---------|-----|-----|--------------|
| **Технический** | Доступность tracking UI/API | 99.5% | 0.5% |
| **Модельный** | Champion vs challenger MAPE gap | challenger лучше на ≥ 2% для promote | — |
| **Бизнесовый** | Time-to-deploy новой модели | < 1 рабочий день | — |

---

## 6. DVC / Object Storage (Yandex S3)

| Уровень | SLI | SLO | Error budget |
|---------|-----|-----|--------------|
| **Технический** | `dvc push` success rate | 99% | 1% |
| **Модельный** | Воспроизводимость hash данных | 100% match | — |
| **Бизнесовый** | RTO восстановления датасета | < 4 ч | — |

---

## Эскалация

| Severity | Условие | Действие |
|----------|---------|----------|
| P1 | API SLO breach > 1% budget за 24 ч | Rollback контейнера |
| P2 | MAPE > 17% 3 дня | Запуск внепланового retrain |
| P3 | PSI ≥ 0.25 | Анализ drift, freeze promote |
