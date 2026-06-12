## Why

No structured pipeline exists to collect Ukrainian parliamentary data (votes, bills, MPs) into a queryable store. Week 1 builds the foundation all AI-powered features depend on — without it, nothing can be summarized, analyzed, or alerted on.

## What Changes

- New async Python collectors for Rada votes API and bill texts
- New bill text scraper (zakon.rada.gov.ua) with size guard
- New MongoDB schema with all core collections
- New Docker Compose stack (MongoDB + FastAPI skeleton)
- New seed script for local testing without live API hits
- New `.env` structure for LLM and data source credentials

## Capabilities

### New Capabilities

- `rada-collector`: Async fetcher for votes and bills from data.rada.gov.ua and iportal.rada.gov.ua. Rate-limited, retries with exponential backoff, tolerates unstable API structure.
- `bill-scraper`: Scrapes full bill text from zakon.rada.gov.ua, strips HTML, enforces 50KB storage cap (stores URL-only if exceeded).
- `mongodb-schema`: Core collections — `mps`, `bills`, `votes`, `promises`, `inconsistencies`, `alerts`. Async motor driver, Ukrainian collation.
- `docker-infra`: Docker Compose config for local dev — MongoDB + FastAPI skeleton with `/health` endpoint only.
- `seed-data`: `scripts/seed_test_data.py` for offline development and CI without hitting live government APIs.

### Modified Capabilities

_(none — greenfield project)_

## Impact

- **New dependencies**: `motor`, `fastapi`, `httpx`, `beautifulsoup4`, `pydantic-settings`, `taskiq`, `google-generativeai` (placeholder, used in Week 2)
- **External APIs**: data.rada.gov.ua, iportal.rada.gov.ua, zakon.rada.gov.ua — all unauthenticated for MVP
- **Environment**: Docker required for local dev; `.env` with `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`, `MONGODB_URL`
- **No breaking changes** — new project
