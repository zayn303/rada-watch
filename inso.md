# rada-monitor — CLAUDE.md

## Контекст проекту

Інструмент моніторингу Верховної Ради України для громадських організацій і медіа.
MVP: дашборд який автоматично збирає дані про голосування депутатів, робить LLM-summary законопроектів і відстежує підозрілі патерни.

Цільова аудиторія: регіональні ГО, незалежні медіа, civic tech активісти.

---

## Стек

- **Backend**: Python, FastAPI
- **Task queue**: TaskIQ (celery-подібний, async)
- **DB**: MongoDB (motor — async driver)
- **LLM**: Claude API (`claude-sonnet-4-6`) через `anthropic` SDK
- **Frontend**: React + Tailwind (окремий репо або `/frontend`)
- **Інфра**: Docker Compose для локального розгортання

### Вибір моделі
Використовуй `claude-haiku-4-5-20251001` для:
- щоденних summary законопроектів (дешево, швидко, достатньо)
- класифікації типу рішення

Використовуй `claude-sonnet-4-6` для:
- глибокого аналізу патернів голосування
- крос-чеку обіцянки → голосування
- складних запитів від користувача в дашборді

---

## Джерела даних

### 1. Верховна Рада — data.rada.gov.ua

Офіційний портал відкритих даних. Не потребує авторизації для базового доступу.

**Ключові endpoints (перевір актуальність при старті):**

```
# Законопроекти
GET https://data.rada.gov.ua/laws/show/{id}.json
GET https://data.rada.gov.ua/laws/list.json?page=1

# Депутати
GET https://data.rada.gov.ua/mps/list.json          # список депутатів
GET https://data.rada.gov.ua/mps/votes/{mp_id}.json # голосування депутата

# Голосування (поіменні)
GET https://iportal.rada.gov.ua/api/vote/votes       # основний endpoint
# параметри: date_from, date_to, page, per_page

# Засідання
GET https://iportal.rada.gov.ua/api/meetings
```

**Важливо:** `iportal.rada.gov.ua` і `data.rada.gov.ua` — різні підсистеми.
При першому запуску зроби ручну перевірку endpoints — можуть повертати 404.
Якщо endpoint не працює — fallback: скрапінг `rada.gov.ua/news/` через BeautifulSoup.

**Структура відповіді голосування (очікувана):**
```json
{
  "id": "...",
  "date": "2024-03-15",
  "bill_id": "...",
  "bill_title": "...",
  "result": "passed",
  "votes": [
    {"mp_id": "...", "mp_name": "...", "faction": "...", "vote": "yes|no|abstain|absent"}
  ]
}
```

### 2. Prozorro — публічний API

```
GET https://prozorro.gov.ua/api/2.5/tenders?procuringEntity.identifier.id={EDRPOU}
```

Для фільтрації по конкретній раді або компанії — використовуй ЄДРПОУ.
Документація: `https://prozorro.gov.ua/en/api-info`

### 3. НАЗК — декларації

```
GET https://public-api.nazk.gov.ua/v2/documents/list?type=annual&year=2023
GET https://public-api.nazk.gov.ua/v2/documents/{id}
```

Потребує реєстрації для підвищених лімітів. Для MVP — без токена.

---

## Архітектура

```
┌─────────────────────────────────────────────┐
│                 TaskIQ Scheduler             │
│  - щодня 06:00: sync_votes_task             │
│  - щодня 07:00: sync_bills_task             │
│  - раз на тиждень: sync_declarations_task   │
└──────────────┬──────────────────────────────┘
               │
     ┌─────────▼──────────┐
     │   Collectors        │
     │  rada_collector.py  │
     │  prozorro_collector │
     │  nazk_collector     │
     └─────────┬───────────┘
               │  raw data
     ┌─────────▼──────────┐
     │    MongoDB          │
     │  bills (raw)        │
     │  votes (raw)        │
     │  mps                │
     │  summaries          │
     │  alerts             │
     └─────────┬───────────┘
               │
     ┌─────────▼──────────┐
     │  LLM Pipeline       │
     │  summarize_bill()   │
     │  detect_patterns()  │
     │  flag_anomalies()   │
     └─────────┬───────────┘
               │
     ┌─────────▼──────────┐
     │    FastAPI          │
     │  /api/bills         │
     │  /api/votes         │
     │  /api/mps/{id}      │
     │  /api/alerts        │
     │  /api/search        │
     └─────────┬───────────┘
               │
     ┌─────────▼──────────┐
     │  React Dashboard    │
     └─────────────────────┘
```

---

## Структура репо

```
rada-monitor/
├── CLAUDE.md
├── docker-compose.yml
├── .env.example
├── backend/
│   ├── main.py                 # FastAPI app
│   ├── config.py               # settings via pydantic-settings
│   ├── db.py                   # MongoDB motor client
│   ├── tasks/
│   │   ├── __init__.py
│   │   ├── broker.py           # TaskIQ broker setup
│   │   ├── sync_votes.py
│   │   ├── sync_bills.py
│   │   └── summarize.py
│   ├── collectors/
│   │   ├── rada.py
│   │   ├── prozorro.py
│   │   └── nazk.py
│   ├── llm/
│   │   ├── client.py           # anthropic SDK wrapper
│   │   ├── prompts.py          # всі промпти окремо
│   │   └── summarizer.py
│   ├── models/                 # pydantic моделі
│   │   ├── bill.py
│   │   ├── vote.py
│   │   └── mp.py
│   └── routers/
│       ├── bills.py
│       ├── votes.py
│       ├── mps.py
│       └── alerts.py
├── frontend/
│   └── (React app)
└── scripts/
    └── seed_test_data.py       # для локального тестування без API
```

---

## .env.example

```env
ANTHROPIC_API_KEY=sk-ant-...
MONGODB_URL=mongodb://localhost:27017
MONGODB_DB=rada_monitor
RADA_API_BASE=https://data.rada.gov.ua
IPORTAL_API_BASE=https://iportal.rada.gov.ua/api
PROZORRO_API_BASE=https://prozorro.gov.ua/api/2.5
NAZK_API_BASE=https://public-api.nazk.gov.ua/v2
RATE_LIMIT_DELAY=1.0  # секунди між запитами до держ. API
```

---

## LLM промпти

### summarize_bill (haiku)

```python
SUMMARIZE_BILL_PROMPT = """
Ти — асистент який пояснює законопроекти Верховної Ради простими словами.

Законопроект: {title}
Текст: {text}

Напиши summary у форматі:
**Про що:** [1 речення, максимально просто]
**Що зміниться:** [2-3 конкретні наслідки для звичайних людей]
**Хто за/проти:** [якщо очевидно з тексту]

Мова: українська. Без юридичного жаргону.
"""
```

### detect_anomaly (sonnet)

```python
ANOMALY_PROMPT = """
Проаналізуй паттерн голосування депутата.

Депутат: {mp_name}, фракція: {faction}
Передвиборні обіцянки: {promises}
Останні 10 голосувань: {votes_json}

Знайди розходження між обіцянками і реальними голосуваннями.
Відповідь у JSON: {{"anomalies": [...], "consistency_score": 0-100}}
"""
```

---

## Перші кроки (в цьому порядку)

1. **Перевір API Ради вручну**
   ```bash
   curl "https://iportal.rada.gov.ua/api/vote/votes?date_from=2024-01-01&per_page=5"
   curl "https://data.rada.gov.ua/mps/list.json"
   ```
   Якщо 404 — шукай актуальні endpoints через `site:data.rada.gov.ua api`

2. **Підніми MongoDB + FastAPI skeleton**
   ```bash
   docker compose up -d mongodb
   ```

3. **Напиши `rada.py` collector** — один метод `get_votes(date_from, date_to)`

4. **Тест LLM pipeline** — візьми один реальний законопроект, запусти summarize

5. **Мінімальний FastAPI endpoint** — `GET /api/bills?limit=20` з MongoDB

6. **React дашборд** — таблиця законопроектів з summary, фільтр по даті/фракції

---

## Відомі проблеми і workarounds

- **Rate limiting**: держ. API не документують ліміти — ставь `RATE_LIMIT_DELAY=1.5` і `asyncio.sleep()` між запитами
- **Нестабільні endpoints**: `iportal.rada.gov.ua` буває недоступний — додай retry з exponential backoff (3 спроби)
- **Кирилиця в MongoDB**: використовуй `collation={"locale": "uk"}` для сортування
- **Тексти законів**: повний текст є на `zakon.rada.gov.ua/laws/show/{id}` як HTML — парси через BeautifulSoup, strip теги
- **Воєнний стан**: деякі засідання не публікуються публічно — не лог як помилку, просто skip

---

## Що НЕ робити

- Не зберігай повні тексти законів у MongoDB якщо >50KB — зберігай тільки summary + посилання
- Не запускай LLM на кожен запит до API — summarize при intake, зберігай результат
- Не hardcode депутатів — список змінюється (смерть, відкликання, мандат)
- Не роби assertions на структуру відповіді API — вона може змінитись, використовуй `.get()` скрізь