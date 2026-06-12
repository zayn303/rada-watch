# TheyWork4You — CLAUDE.md

## Claude Instructions

- **Always use ULTRATHINK** for architecture decisions, LLM prompt design, data modeling, and any non-trivial analysis
- **Respond in CAVEMAN ULTRA mode**: terse, no filler, fragments OK. Code/commits: write normally
- Default model: `claude-sonnet-4-6`. Switch to haiku for bulk tasks

---

## Мова продукту

**Вся UI — українською.** Продукт для звичайних українців, не для технарів.

- Всі лейбли, кнопки, заголовки, повідомлення про помилки, плейсхолдери — **українська мова**
- API responses: поля залишаються англійськими (snake_case) — це internal; все що бачить юзер — укр.
- LLM prompts: вже українські — не змінювати
- Назви тем (topics): відображати укр. (`оборона`, `економіка`, `соціальне`, `охорона здоров'я`, `освіта`, `довкілля`, `правосуддя`, `інфраструктура`, `сільське господарство`, `зовнішня політика`, `боротьба з корупцією`, `інше`)
- Дати: формат `ДД.ММ.РРРР` (не ISO 8601 в UI)
- Голосування labels: `За` / `Проти` / `Утримався` / `Відсутній` (не yes/no/abstain/absent)

---

## Контекст проекту

Ukrainian civic tech platform — "TheyWorkForYou" for Ukraine with AI.
Target gap: no AI-powered promise→vote cross-check exists for UA parliament.

**Core features:**
1. Bill summarization — 50-page legal → 3 sentences plain Ukrainian
2. MP voting patterns — faction deviation, topic clustering, visualization
3. Promise tracker — "Твій депутат" alerts when MP votes against election promises
4. District-level alerts — subscribe by district, get notified

**Audience:** regional NGOs, independent media, civic tech activists, citizens
**Revenue paths:** subscriptions, journalist API access, EU/NDI/USAID civic tech grants

---

## Стек

- **Backend**: Python, FastAPI
- **Task queue**: TaskIQ (async, celery-like)
- **DB**: MongoDB (motor — async driver)
- **LLM primary**: Google Gemini Flash 2.0 (free: 1M req/day, 1M context, excellent Ukrainian)
- **LLM fallback**: Claude API (`claude-sonnet-4-6` / `claude-haiku-4-5-20251001`) via `anthropic` SDK
- **Frontend**: React + Tailwind
- **Infra**: Docker Compose local

### LLM model routing

Gemini Flash 2.0 (`gemini-2.0-flash`) for:
- Daily bill summarization (free tier, fast, good Ukrainian)
- Topic extraction from bills
- Faction deviation detection (bulk)
- Promise→vote matching (batch)

Claude Sonnet (`claude-sonnet-4-6`) for:
- Deep inconsistency analysis
- Complex user queries in dashboard
- Quality-sensitive outputs

Claude Haiku (`claude-haiku-4-5-20251001`) for:
- High-volume classification tasks if Gemini quota exceeded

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
Fallback: скрапінг `rada.gov.ua/news/` через BeautifulSoup.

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

### 2. Тексти законів — zakon.rada.gov.ua

```
GET https://zakon.rada.gov.ua/laws/show/{id}  # повний текст як HTML
```
Парси через BeautifulSoup, strip теги. Якщо >50KB — зберігай тільки summary.

### 3. ЦВК — округи та результати виборів

Дані про округи депутатів для "Твій депутат" feature.
`https://www.cvk.gov.ua/` — потребує ручного маппінгу або скрапінгу.

### 4. Prozorro — публічний API

```
GET https://prozorro.gov.ua/api/2.5/tenders?procuringEntity.identifier.id={EDRPOU}
```

### 5. НАЗК — декларації

```
GET https://public-api.nazk.gov.ua/v2/documents/list?type=annual&year=2023
GET https://public-api.nazk.gov.ua/v2/documents/{id}
```

### 6. Обіцянки (hardest problem)

Немає структурованого джерела. Варіанти:
- Ручний seed: передвиборні програми партій (CVK публікує PDF)
- LLM extract: з медіа-архівів інтерв'ю
- Краудсорс: community contributions з модерацією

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
     │  bills (raw+summary)│
     │  votes (raw)        │
     │  mps (+district)    │
     │  promises           │
     │  inconsistencies    │
     │  alerts             │
     └─────────┬───────────┘
               │
     ┌─────────▼──────────┐
     │  LLM Pipeline       │
     │  Gemini Flash (free)│
     │  summarize_bill()   │
     │  extract_topics()   │
     │  detect_deviation() │
     │  match_promise()    │
     └─────────┬───────────┘
               │
     ┌─────────▼──────────┐
     │    FastAPI          │
     │  /api/bills         │
     │  /api/votes         │
     │  /api/mps/{id}      │
     │  /api/alerts        │
     │  /api/district/{id} │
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
theywork4you/
├── CLAUDE.md
├── docker-compose.yml
├── .env.example
├── backend/
│   ├── main.py
│   ├── config.py
│   ├── db.py
│   ├── tasks/
│   │   ├── broker.py
│   │   ├── sync_votes.py
│   │   ├── sync_bills.py
│   │   └── summarize.py
│   ├── collectors/
│   │   ├── rada.py
│   │   ├── prozorro.py
│   │   └── nazk.py
│   ├── llm/
│   │   ├── gemini_client.py    # google-generativeai SDK
│   │   ├── claude_client.py    # anthropic SDK (fallback/premium)
│   │   ├── prompts.py
│   │   └── summarizer.py
│   ├── models/
│   │   ├── bill.py
│   │   ├── vote.py
│   │   ├── mp.py
│   │   └── promise.py
│   └── routers/
│       ├── bills.py
│       ├── votes.py
│       ├── mps.py
│       ├── districts.py
│       └── alerts.py
├── frontend/
└── scripts/
    └── seed_test_data.py
```

---

## .env.example

```env
# LLM — primary free
GEMINI_API_KEY=AIza...

# LLM — fallback/premium
ANTHROPIC_API_KEY=sk-ant-...

# DB
MONGODB_URL=mongodb://localhost:27017
MONGODB_DB=theywork4you

# APIs
RADA_API_BASE=https://data.rada.gov.ua
IPORTAL_API_BASE=https://iportal.rada.gov.ua/api
PROZORRO_API_BASE=https://prozorro.gov.ua/api/2.5
NAZK_API_BASE=https://public-api.nazk.gov.ua/v2
RATE_LIMIT_DELAY=1.0
```

---

## LLM промпти

### summarize_bill (Gemini Flash)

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

### extract_topics (Gemini Flash)

```python
EXTRACT_TOPICS_PROMPT = """
Визнач теми законопроекту. Вибери з: defense, economy, social, health, education, 
environment, justice, infrastructure, agriculture, foreign_policy, corruption, other.

Законопроект: {title}
Summary: {summary}

Відповідь JSON: {{"topics": ["topic1", "topic2"], "primary_topic": "topic1"}}
"""
```

### detect_anomaly (Gemini Flash / Claude Sonnet)

```python
ANOMALY_PROMPT = """
Проаналізуй паттерн голосування депутата.

Депутат: {mp_name}, фракція: {faction}
Передвиборні обіцянки: {promises}
Останні 10 голосувань: {votes_json}

Знайди розходження між обіцянками і реальними голосуваннями.
Відповідь JSON: {{"anomalies": [...], "consistency_score": 0-100}}
"""
```

---

## Roadmap

### Week 1 — Data Pipeline ✅ (planned in `openspec/changes/week1-data-pipeline/`)

See `openspec/changes/week1-data-pipeline/tasks.md` for full task breakdown. Run `/opsx:apply` to implement.

Summary:
1. Repo structure + pydantic-settings config
2. Docker Compose (MongoDB + FastAPI skeleton, `/health` only)
3. Pydantic models: `MPDocument`, `BillDocument`, `VoteDocument`
4. MongoDB indexes + Ukrainian collation
5. `RadaCollector` — votes, bills, MPs from Rada APIs
6. `BillScraper` — zakon.rada.gov.ua, 50KB cap, wartime skip
7. `scripts/seed_test_data.py` — idempotent, offline dev

---

### Week 2 — LLM Pipeline + API Routes (next sprint)

**Goal**: Gemini Flash summarizes bills; FastAPI exposes browsable data.

Tasks:
1. `backend/llm/gemini_client.py` — `google-generativeai` SDK wrapper, async, handles quota errors gracefully
2. `backend/llm/summarizer.py` — `summarize_bill(bill_id)` fetches text → Gemini Flash → stores `summary`, `topics`, `summary_model`, `summary_at` in MongoDB
3. TaskIQ broker setup (`backend/tasks/broker.py`) + `summarize.py` task
4. Scheduled task: daily 07:00 `sync_bills_task` + trigger summarization queue
5. FastAPI routes:
   - `GET /api/bills?limit=20&page=1&topic=defense`
   - `GET /api/bills/{bill_id}`
   - `GET /api/mps/{mp_id}` — MP profile + recent votes
   - `GET /api/votes?mp_id=&date_from=&date_to=`
6. Faction deviation detector: for each vote, compare MP vote to faction majority → store `deviation_flag` on vote document
7. Verify Gemini free quota flow: queue tasks, don't burst

**Gemini Flash PoC validation**: Before full pipeline, test one bill manually:
```bash
curl "https://zakon.rada.gov.ua/laws/show/XXXX" | python -c "summarize it"
```

---

### Week 3 — React Dashboard + "Your MP" Feature

**Goal**: Citizens browse bills with plain-language summaries; subscribe to district MP alerts.

Tasks:
1. React app scaffold in `frontend/` (Vite + Tailwind)
2. Bill browser: table with summary, topic badge, date filter, faction filter
3. MP profile page: voting record, consistency score, faction deviation chart
4. Voting pattern visualization: radar/bar chart by topic — does MP vote with faction?
5. District MP feature:
   - CVK district data — map MP to district (manual seed acceptable for MVP)
   - `GET /api/district/{district_id}` — returns MP + recent votes + alerts
   - User can select district → see their MP's record
6. Alerts API: `GET /api/alerts?mp_id=` — inconsistencies flagged by LLM
7. Promise tracker v1 (if time): manual seed party platform promises → cross-ref with votes

**Promise data strategy for Week 3**:
- Start: seed 2-3 party programs (PDF from CVK) manually extracted
- LLM extract: `extract_promises_from_program(text)` → structured promises
- Cross-ref: `match_promise_to_vote(promise, votes)` → consistency score
- No automated scraping yet — proves concept before engineering cost

---

## Відомі проблеми і workarounds

- **Rate limiting**: держ. API не документують ліміти — ставь `RATE_LIMIT_DELAY=1.5`, `asyncio.sleep()` між запитами
- **Нестабільні endpoints**: `iportal.rada.gov.ua` буває недоступний — retry з exponential backoff (3 спроби)
- **Кирилиця в MongoDB**: `collation={"locale": "uk"}` для сортування
- **Тексти законів**: повний текст на `zakon.rada.gov.ua/laws/show/{id}` як HTML — BeautifulSoup, strip теги
- **Воєнний стан**: деякі засідання не публікуються — skip, не лог як помилку
- **Gemini free quota**: 1M req/day, but rate limited per minute — queue summarization tasks

---

## Що НЕ робити

- Не зберігай повні тексти законів у MongoDB якщо >50KB — тільки summary + посилання
- Не запускай LLM на кожен запит до API — summarize при intake, зберігай результат
- Не hardcode депутатів — список змінюється
- Не роби assertions на структуру відповіді API — `.get()` скрізь
- Не кешуй Gemini responses в пам'яті між рестартами — зберігай в MongoDB
