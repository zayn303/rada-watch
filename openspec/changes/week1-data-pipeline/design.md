## Context

Greenfield project. No existing code. Ukrainian government APIs (`data.rada.gov.ua`, `iportal.rada.gov.ua`, `zakon.rada.gov.ua`) are public but undocumented, unstable, and rate-sensitive. Wartime conditions mean some data is intentionally withheld. MongoDB chosen for schema flexibility — API response shapes can change without breaking the pipeline.

## Goals / Non-Goals

**Goals:**
- Async Python collectors that tolerate unstable government APIs
- MongoDB with indexes and Ukrainian collation ready for all future features
- Docker Compose for zero-friction local dev
- Seed script enabling offline development
- FastAPI skeleton wired to DB — ready for Week 2 routes

**Non-Goals:**
- No LLM calls in Week 1 (Gemini pipeline is Week 2)
- No frontend, no auth, no public endpoints
- No production deployment configuration
- No TaskIQ scheduler (Week 2)
- No promise data collection (Week 2+)

## Decisions

### Decision: httpx over aiohttp for HTTP
`httpx` has cleaner API, built-in retry hooks, and timeout config. Same async interface. `aiohttp` requires more boilerplate for our pattern of simple GET + retry.

### Decision: motor (async) over pymongo (sync)
FastAPI is async. Mixing sync DB calls blocks the event loop. Motor is the official async MongoDB driver — no workaround needed.

### Decision: Pydantic-settings for config
All env vars validated at startup via `pydantic-settings`. Fails fast with clear error if required var missing. No scattered `os.getenv()` calls.

### Decision: `.get()` everywhere on API responses
Government API schemas change without notice. Strict key access (`response["field"]`) crashes the collector on any API change. `.get()` with defaults keeps the pipeline running and logs what's missing.

### Decision: 50KB bill text cap
Full bill texts can be 200KB+. MongoDB document limit is 16MB but storing large blobs bloats collection scans. Store URL-only for large bills; summarization pipeline fetches on demand in Week 2.

### Decision: Upsert over insert for all collections
Collectors will run daily. Duplicate inserts would corrupt data. Upsert on natural key (`mp_id`, `bill_id`, `vote_id`) is idempotent and safe to re-run.

### Decision: Seed script uses same upsert logic as collectors
Seed must be idempotent and exercise the same code paths as production collectors. Avoids hidden bugs where seed works but real collector fails.

## Risks / Trade-offs

- **API instability** → Mitigation: `.get()` everywhere, retry with backoff, log 404s as warnings not errors. First-run manual curl verification required (see CLAUDE.md).
- **Rate limiting undocumented** → Mitigation: conservative 1.5s delay default, configurable via `RATE_LIMIT_DELAY`. If blocked, increase to 3s.
- **iportal.rada.gov.ua downtime** → Mitigation: exponential backoff (1s/2s/4s), return empty list on failure. Scheduler retries next day.
- **Wartime data gaps** → Mitigation: 403 and empty body logged at INFO not ERROR. Gaps are expected, not bugs.
- **MongoDB no auth in dev** → Acceptable for local-only Docker dev. Production will require auth (out of scope Week 1).

## Migration Plan

Week 1 is greenfield — no migration needed. Deploy order:
1. `docker compose up -d mongodb`
2. `python scripts/seed_test_data.py` (verify schema)
3. `docker compose up api`
4. `curl localhost:8000/health`

Rollback: `docker compose down -v` (drops MongoDB volume — data is re-seedable)

## Open Questions

- Do `iportal.rada.gov.ua` endpoints require any session headers (User-Agent, Referer)? Verify with manual curl before implementing collector.
- Does CVK publish MP→district mapping as structured data, or requires scraping? (Needed for Week 3 "your MP" feature — not blocking Week 1.)
