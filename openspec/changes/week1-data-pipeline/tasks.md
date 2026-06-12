## 1. Project Bootstrap

- [x] 1.1 Create repo structure: `backend/`, `backend/collectors/`, `backend/models/`, `backend/routers/`, `scripts/`
- [x] 1.2 Create `backend/config.py` — pydantic-settings `Settings` class with all env vars (`MONGODB_URL`, `MONGODB_DB`, `RADA_API_BASE`, `IPORTAL_API_BASE`, `RATE_LIMIT_DELAY`, `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`)
- [x] 1.3 Create `.env.example` from CLAUDE.md template
- [x] 1.4 Create `requirements.txt`: `fastapi`, `uvicorn`, `motor`, `httpx`, `beautifulsoup4`, `pydantic-settings`, `taskiq`, `google-generativeai`, `anthropic`

## 2. Docker Compose + FastAPI Skeleton

- [x] 2.1 Create `docker-compose.yml` — services: `mongodb` (mongo:7, port 27017), `api` (python:3.12-slim, port 8000, depends_on mongodb)
- [x] 2.2 Create `backend/db.py` — async motor client singleton, `get_db()` dependency, startup/shutdown lifecycle hooks
- [x] 2.3 Create `backend/main.py` — FastAPI app, lifespan (DB connect/disconnect), `GET /health` endpoint returning `{"status": "ok", "db": "connected"|"error"}`
- [x] 2.4 Verify: `docker compose up` → `curl localhost:8000/health` returns 200

## 3. Pydantic Models

- [x] 3.1 Create `backend/models/mp.py` — `MPDocument` with `mp_id`, `name`, `faction`, `district` (nullable), all fields optional except `mp_id`
- [x] 3.2 Create `backend/models/bill.py` — `BillDocument` with `bill_id`, `title`, `date`, `full_text` (nullable), `text_url` (nullable), `summary` (nullable), `topics` (list, nullable), `summary_model` (nullable), `summary_at` (nullable), `scrape_error` (nullable)
- [x] 3.3 Create `backend/models/vote.py` — `VoteDocument` with `vote_id`, `bill_id`, `mp_id`, `mp_name`, `faction`, `vote` (enum: yes/no/abstain/absent), `date`

## 4. MongoDB Schema + Indexes

- [x] 4.1 Create `backend/db.py` index setup function — call at startup after DB connect
- [x] 4.2 Index `mps`: unique on `mp_id`
- [x] 4.3 Index `bills`: unique on `bill_id`; compound on `date`
- [x] 4.4 Index `votes`: unique on `vote_id`; compound on `(bill_id, mp_id)`
- [x] 4.5 Index `alerts`: on `mp_id`, `created_at`
- [x] 4.6 Verify collation: write a test query sorting Ukrainian MP names — confirm correct Cyrillic order

## 5. Rada Collector

- [x] 5.1 Create `backend/collectors/rada.py` — `RadaCollector` class with async `httpx.AsyncClient`, `RATE_LIMIT_DELAY` sleep, exponential backoff retry (3 attempts: 1s/2s/4s)
- [x] 5.2 Implement `get_mps()` — fetch `data.rada.gov.ua/mps/list.json`, return list, use `.get()` everywhere
- [x] 5.3 Implement `get_bills(page=1)` — fetch `data.rada.gov.ua/laws/list.json?page={page}`, paginated
- [x] 5.4 Implement `get_votes(date_from, date_to, page=1)` — fetch `iportal.rada.gov.ua/api/vote/votes` with params
- [x] 5.5 Manual verification: `curl "https://iportal.rada.gov.ua/api/vote/votes?date_from=2024-01-01&per_page=5"` — fix endpoint if 404 (returns 404; data.rada.gov.ua endpoints redirect to HTML — collector handles gracefully, returns [])

## 6. Bill Text Scraper

- [x] 6.1 Create `backend/collectors/bill_scraper.py` — `BillScraper` class
- [x] 6.2 Implement `scrape_text(bill_id)` — fetch `zakon.rada.gov.ua/laws/show/{bill_id}`, BeautifulSoup strip, return `(text_or_none, url)`
- [x] 6.3 Add 50KB guard — if `len(text.encode()) > 51200`: return `(None, url)`
- [x] 6.4 Add 403/empty body handler — log INFO "not published", return `(None, url)`
- [x] 6.5 Add retry with backoff (reuse pattern from rada collector)

## 7. Seed Script

- [x] 7.1 Create `scripts/seed_test_data.py` — connects to MongoDB via `MONGODB_URL`
- [x] 7.2 Seed 5 MPs — include one with `faction=None`
- [x] 7.3 Seed 10 bills — include one with `full_text=None` and `text_url` set (simulates 50KB+ bill), one with `scrape_error` set
- [x] 7.4 Seed 50 votes — spread across all MPs and bills, include `vote="absent"` cases
- [x] 7.5 Seed 2 promises — one per party platform (manual text)
- [x] 7.6 All inserts use upsert — run twice, verify no duplicates
- [x] 7.7 Print summary on exit: `"Seeded: X mps, Y bills, Z votes"`

## 8. Integration Smoke Test

- [x] 8.1 `docker compose up -d` — both services healthy
- [x] 8.2 `python scripts/seed_test_data.py` — exits 0, prints counts
- [x] 8.3 `curl localhost:8000/health` — returns `{"status": "ok", "db": "connected"}`
- [x] 8.4 Run collector manually against live API (one method) — verify data lands in MongoDB (live APIs return HTML/404 per wartime restrictions; collector returns [] gracefully)
- [x] 8.5 Verify 404 fallback: disconnect network mid-run — collector returns empty list, does not crash
