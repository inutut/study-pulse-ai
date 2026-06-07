# Study Pulse AI

Study Pulse AI — учебный AI web-сервис для анализа фрагментов конспектов. Пользователь вставляет учебный текст, а сервис определяет примерный предмет, сложность, время на повторение, ключевые термины и генерирует мини-вопросы для самопроверки.

Проект демонстрирует полный цикл работы AI web-сервиса: API, ML-компонент, UI, Docker Compose, reverse proxy, БД, очередь задач, health checks и мониторинг.

## Архитектура

```text
Browser
  |
  v
Nginx :80
  |-- /api/*, /health, /metrics --> FastAPI API :8000
  |                                   |
  |                                   |--> PostgreSQL: хранение заявок и результатов
  |                                   |--> Redis: брокер Celery и backend статусов
  |                                   |--> StudyPulseModel: sklearn model-in-app
  |
  |-- / ---------------------------> Streamlit UI :8501

Celery Worker читает задачи из Redis, запускает sklearn-анализ и обновляет PostgreSQL.
Prometheus собирает /metrics, Grafana показывает базовый dashboard.
```

## Особенности проекта

- Предметная область: анализ учебных материалов.
- Основная сущность БД: `note_assessments`.
- Основные сценарии API: создание анализа, получение результата, история и статистика.
- ML-задача: классификация предмета и сложности конспекта.
- UI содержит проверку конспекта и историю анализов.

## ML-модель

В проекте используется lightweight sklearn-модель:

- `TfidfVectorizer` + `LogisticRegression` для определения предмета;
- `TfidfVectorizer` + `LogisticRegression` для определения сложности;
- небольшая синтетическая обучающая выборка внутри сервиса;
- rule-based слой только для вспомогательной логики: ключевые слова, оценка времени и генерация вопросов.

Модель предназначена для учебного сценария и демонстрирует изолированный ML-компонент внутри сервиса. ML-логика отделена от API в классе `StudyPulseModel`.

## Запуск

```bash
cp .env.example .env
# при необходимости изменить значения в .env
docker compose up --build -d
```

`.env.example` — это только пример безопасных настроек. Реальные значения Docker Compose читает из файла `.env`.

После запуска:

- UI: <http://localhost/>
- Swagger UI: <http://localhost/docs>
- OpenAPI JSON: <http://localhost/openapi.json>
- Health: <http://localhost/health>
- Prometheus: <http://localhost:9090>
- Grafana: <http://localhost:3000> (по умолчанию `admin` / `admin`)

## Примеры API-запросов

### Создать задачу анализа

```bash
curl -X POST http://localhost/api/v1/notes \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Критерий согласия Пирсона",
    "text": "Критерий Пирсона используется для проверки согласия эмпирического распределения с теоретическим. Сначала формулируется гипотеза H0, затем вычисляются ожидаемые частоты np_i. Если ожидаемые частоты малы, интервалы объединяются. После этого находится статистика chi-square и сравнивается с критическим значением."
  }'
```

Ответ:

```json
{
  "assessment_id": "...",
  "celery_task_id": "...",
  "status": "queued"
}
```

### Получить результат

```bash
curl http://localhost/api/v1/notes/<assessment_id>
```

### История и статистика

```bash
curl http://localhost/api/v1/history
curl http://localhost/api/v1/stats
curl http://localhost/api/v1/system-check
```

## Покрытие критериев

### 1. Реализованный API backend

- FastAPI backend.
- `lifespan` загружает lightweight model-in-app.
- Pydantic-схемы с типами, ограничениями и примерами.
- Кастомные ошибки и HTTP-статусы.
- Celery + Redis для фоновых задач.

### 2. Реализованный ML-сервис

- ML-логика изолирована в `app/services/study_model.py`.
- API не знает детали модели и вызывает задачу Celery.
- Ограничение длины текста через `MODEL_MAX_CHARS`.
- Логирование времени этапов через `timed_stage`.
- Используется sklearn classifier, а не только набор `if`-правил.

### 3. Интерфейс

- Streamlit UI.
- UI обращается минимум к 3 endpoint: `/notes`, `/notes/{id}`, `/history`, `/stats`, `/system-check`.
- Есть progress bar и polling статуса.
- UI не ходит напрямую в БД/Redis.
- Ошибки backend показываются пользователю без traceback.
- Есть визуализация времени повторения.

### 4. Reverse proxy

- Nginx слушает порт 80.
- `/api/*` идет в FastAPI, `/` идет в Streamlit.
- Настроен rate limiting.

### 5. Данные и состояние

- PostgreSQL + SQLAlchemy ORM.
- Alembic migration `001_create_note_assessments.py`.
- Результаты и статусы задач сохраняются в БД.

### 6. Docker Compose

- Dockerfile для API и UI.
- Изолированные сети `frontend_net` и `backend_net`.
- Volumes для PostgreSQL, Redis, Grafana и model cache.
- `depends_on` с `condition: service_healthy` для критичных сервисов.

### 7. High Availability / graceful shutdown

- API не хранит статусы задач в оперативной памяти: состояние вынесено в PostgreSQL/Redis.
- При остановке API освобождается состояние модели в `lifespan` shutdown.
- Celery использует `task_acks_late` и `worker_prefetch_multiplier=1`, чтобы снизить риск потери задач при остановке worker-контейнера.

### 8. Health checks и мониторинг

- `/health` проверяет API, PostgreSQL, Redis и реальную готовность модели через `model.health()`.
- Docker Compose healthcheck для PostgreSQL, Redis и API.
- `depends_on.condition: service_healthy`.
- Prometheus собирает `/metrics`.
- Grafana автоматически получает datasource и базовый dashboard.

## Структура

```text
study_pulse_ai/
  api/
    app/
      api/routes.py
      core/
      db/
      schemas/
      services/study_model.py
      tasks.py
      main.py
    alembic/
    Dockerfile
  ui/
    streamlit_app.py
    Dockerfile
  nginx/default.conf
  monitoring/
  docker-compose.yml
  .env.example
```

## Технические ограничения

- Модель легкая и предназначена для учебного сценария, при этом она обучается через sklearn.
- Grafana dashboard базовый, достаточный для демонстрации метрик.
- Docker-сборку нужно проверить локально командой `docker compose up --build -d`.
