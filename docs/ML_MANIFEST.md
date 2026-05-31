# ML-манифест: прогноз спроса (Demand Forecast)

**Проект:** `final_ml` · **Владелец:** MLOps team · **Дата:** 2026-05-31  
**Уровень зрелости ML-системы: 2** (Managed & Automated)

---

## 1. Предыстория

Закупки опирались на средние продажи за 4 недели. На промо и сезонных пиках возникали stockout (12%) и излишки. Нужна автоматизированная система прогноза с мониторингом и переобучением.

## 2. Цели

- **Бизнес:** stockout rate 12% → 8%.
- **ML:** MAPE < 15%, RMSE — минимизация.
- **Технические:** API p95 < 200 ms, ежедневное обновление прогноза.

## 3. Пользователи и сценарии

| Пользователь | Сценарий |
|--------------|----------|
| Менеджер закупок | Получает прогноз по SKU на завтра через API/дашборд |
| Data Scientist | Эксперименты в MLflow, запуск DAG в Airflow |
| SRE | Мониторинг SLI/SLO, алерты по drift и latency |

## 4. Данные

- **Источник:** синтетический `data/raw/sales.csv` (date, sku, quantity, promo, category_id).
- **Объём:** 50 SKU × 730 дней ≈ 36.5K строк.
- **Версионирование:** DVC (remote: Yandex Object Storage / local).
- **Feature store:** PostgreSQL (`demand_features`, version=`v1`).

## 5. Метрики

См. `docs/GOALS.md` и `docs/SLI_SLO.md` (бизнес / модель / технические).

## 6. Модель

- **Baseline:** rolling mean 7 дней.
- **Production:** LightGBM Regressor (лаги, rolling, promo, календарь).
- **Регистрация:** MLflow Model Registry, артефакт `models/model.joblib`.

## 7. Инфраструктура

| Слой | Технология |
|------|------------|
| API | FastAPI + uvicorn |
| Обучение | Airflow DAG `demand_forecast_pipeline` |
| Эксперименты | MLflow 2.x |
| Данные | DVC |
| Feature store | PostgreSQL (YC Managed PostgreSQL в prod) |
| Деплой | Docker → Yandex Container Registry → Serverless Containers |
| CI/CD | GitHub Actions |
| Мониторинг | Prometheus (`/metrics`) + YC Monitoring |

## 8. Риски и митигация

| Риск | Митигация |
|------|------------|
| Data drift | PSI по `quantity`, алерт SLO |
| Деградация модели | Champion/challenger в MLflow, ежедневный retrain |
| Простой API | SLO 99.5%, health-check, rollback образа |
| Утечка PII | Только агрегаты по SKU, без клиентских ID |

## 9. Этика и compliance

Персональные данные не обрабатываются. Прогноз не используется для ценообразования/дискриминации — только логистика.

## 10. План релизов

| Версия | Содержание |
|--------|------------|
| v0.1 | Локальный pipeline + API |
| v1.0 | Yandex Cloud deploy + Airflow daily |
| v1.1 | Drift dashboards, A/B challenger |

## 11. Команда

| Роль | Ответственность |
|------|-----------------|
| Product | Stockout KPI |
| ML Engineer | Модель, MLflow, DVC |
| MLOps | Airflow, CI/CD, YC |
| SRE | SLI/SLO, инциденты |

## 12. Уровень зрелости — обоснование Level 2

| Критерий L2 | Реализация в проекте |
|-------------|----------------------|
| Версионирование кода/данных | Git + DVC |
| CI/CD | `.github/workflows/ci.yml`, `deploy-yandex.yml` |
| Feature store | PostgreSQL `demand_features` |
| API serving | FastAPI `/predict` |
| Мониторинг | Prometheus metrics |
| MLflow/DVC | MLflow tracking + DVC pipeline |
| Оркестратор | Airflow DAG |

**Статус:** система соответствует **уровню 2** — управляемая и автоматизированная ML-платформа.
