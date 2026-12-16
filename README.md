# Data Quality Pipeline

Навчальний production-like проєкт для збору даних з API, перевірки контрактів,
виявлення аномалій, карантину невалідних записів і завантаження чистих даних у PostgreSQL.

## Потік даних

```mermaid
flowchart TD
    A[External API] --> B[Compatibility check]
    B --> C[Pydantic schema validation]
    C -->|invalid| Q[Dead-letter quarantine]
    C --> D[Business anomaly rules]
    D -->|anomaly| Q
    D --> E[Great Expectations batch checks]
    E -->|failed| Q
    E -->|passed| F[PostgreSQL UPSERT]
    F --> G[Structured JSON logs]
```

## Стек

- Python 3.11+
- Pydantic v2 — версіонований контракт вхідних даних.
- Great Expectations 1.x — перевірки якості на рівні набору даних.
- PostgreSQL + psycopg 3 — збереження та ідемпотентний UPSERT за `event_id`.
- JSONL quarantine — dead-letter queue для записів, які не пройшли перевірки.
- structlog — структуровані JSON-логи з маскуванням чутливих полів.
- pytest, Docker Compose, GitHub Actions.

## Швидкий запуск локально

1. Створи віртуальне середовище та активуй його.
2. Встанови залежності:
   ```powershell
   py -3.12 -m venv .venv
   .venv\\Scripts\\Activate.ps1
   pip install -e ".[dev]"
   ```
3. Скопіюй `.env.example` у `.env` та за потреби зміни `API_URL`.
4. Запусти PostgreSQL:
   ```powershell
   docker compose up -d db
   ```
5. Запусти pipeline:
   ```powershell
   python -m app
   ```
6. Перевір тести:
   ```powershell
   pytest
   ```

## Запуск повністю в Docker

```powershell
Copy-Item .env.example .env
docker compose up --build
```

## Контракт вхідного запису

```json
{
  "schema_version": 1,
  "event_id": "purchase-0001",
  "source": "billing-api",
  "email": "person@example.com",
  "phone": "+380501234567",
  "amount": 125.50,
  "occurred_at": "2026-12-16T10:00:00Z",
  "payload": {"currency": "UAH"}
}
```

`email` і `phone` є необов'язковими. У реальному інтеграційному сценарії їх слід
передавати лише за наявності законної потреби.

## Карантин і повторна обробка

Невалідні, несумісні за версією схеми або аномальні записи додаються в
`data/quarantine.jsonl`. Кожен рядок містить час, `run_id`, причини та оригінальний
запис. Файл є append-only; перед production використанням його варто замінити
на окрему таблицю або брокер повідомлень із політикою доступу, retention та replay.

## Сумісність бібліотек

До будь-якого мережевого запиту та запису в БД виконується перевірка:
Pydantic має бути major v2, Great Expectations — major v1. Це свідомо зафіксована
комбінація для адаптера `gx.from_pandas`. Якщо оновлюєш major-версію GX, спершу
онови адаптер і тести, а не вимикай перевірку.

## Приклади аномалій

- `amount < 0` — відхиляється Pydantic-контрактом.
- `amount > 1,000,000` — бізнес-поріг, запис іде в карантин.
- `occurred_at` у майбутньому — запис іде в карантин.
- `schema_version != SCHEMA_VERSION` — несумісний контракт, запис іде в карантин.
- дубль `event_id` — UPSERT оновлює запис замість створення дубля.

## Межі навчальної реалізації

- JSONPlaceholder має іншу структуру, ніж наш контракт. Для повноцінного запуску
  вкажи `API_URL` на endpoint, який повертає масив об'єктів відповідно до контракту.
- `gx.from_pandas` — GX 1.x API; перевіряй його сумісність під час оновлення.
- Маскування логів не замінює контроль доступу, шифрування, секрет-менеджмент або
  data minimization. Не логуй сирі записи.
- Перед production потрібні retry/backoff, транзакційна пакетна вставка,
  метрики/алерти, контроль доступу до DLQ, retention, replay та міграції БД.

## Структура

```text
app/
  compat.py          # перевірка версій до старту
  config.py          # конфігурація через environment
  database.py        # PostgreSQL schema + UPSERT
  logging_config.py  # JSON-логи та маскування
  pipeline.py        # оркестрація
  quality.py         # Great Expectations + anomaly rules
  quarantine.py      # dead-letter queue
  schemas.py         # Pydantic contract
  source.py          # HTTP ingestion
tests/
  test_schemas.py
  test_quality.py
  test_quarantine.py
```
