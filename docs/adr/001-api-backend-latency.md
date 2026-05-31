# ADR-001: Выбор backend для inference API (v1 Flask vs v2 FastAPI)

## Status

**Accepted** (2026-05-31)

## Context

Для ML-сервиса прогноза спроса нужно выбрать HTTP-стек inference API. Кандидаты:

- **v1:** Flask + sync workers (эмуляция legacy)
- **v2:** FastAPI + uvicorn (текущая реализация в `src/api/main.py`)

Проведён **MDD-анализ** (Model/Data/**Deployment**) по latency двух вариантов на синтетических логах нагрузочного теста (`data/mdd/`).

### Статистический тест

| Параметр | Значение |
|----------|----------|
| Тест | Welch independent **t-test** (неравные дисперсии) |
| **H₀** | μ₁ = μ₂ (средние latency равны) |
| **H₁** | μ₁ ≠ μ₂ (средние различаются) |
| **α** | 0.05 |
| n (v1 / v2) | 1000 / 1000 |
| mean v1 | ~180 ms |
| mean v2 | ~95 ms |
| **p-value** | < 0.001 (см. `data/mdd/test_result.json`) |
| Вывод | **Отвергаем H₀** — различие статистически значимо |

Воспроизведение:

```bash
python scripts/generate_latency_samples.py
python scripts/mdd_latency_test.py
```

## Decision

Принять **v2 (FastAPI + uvicorn)** как production API и деплоить в **Yandex Serverless Containers**.

## Consequences

### Положительные

- p95 latency укладывается в SLO 200 ms (`docs/SLI_SLO.md`)
- Встроенные Prometheus-метрики на `/metrics`
- OpenAPI для интеграции с закупками

### Отрицательные

- Миграция клиентов с legacy Flask endpoint (если был)
- Требуется async-совместимый feature store client в будущем

## Alternatives considered

| Вариант | Причина отказа |
|---------|----------------|
| Flask v1 | Выше latency, нет native OpenAPI |
| gRPC | Избыточен для учебного/демо scope |

## Links

- `scripts/mdd_latency_test.py`
- `docs/SLI_SLO.md` — API SLO
- `deploy/yandex-cloud/README.md`
