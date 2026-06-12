## ADDED Requirements

### Requirement: Docker Compose brings up MongoDB and FastAPI
`docker-compose.yml` SHALL define two services: `mongodb` (mongo:7) and `api` (Python FastAPI). `api` SHALL depend_on `mongodb`. Both SHALL read config from `.env` file at repo root.

#### Scenario: Local dev startup
- **WHEN** developer runs `docker compose up`
- **THEN** MongoDB starts on port 27017, FastAPI starts on port 8000, both healthy

#### Scenario: Missing .env
- **WHEN** `.env` file absent at startup
- **THEN** compose fails with clear error — not silent misconfiguration

### Requirement: FastAPI app exposes /health only in Week 1
The FastAPI skeleton SHALL expose a single `GET /health` endpoint returning `{"status": "ok", "db": "<connected|error>"}`. No business routes needed in Week 1.

#### Scenario: Health check passes
- **WHEN** `GET /health` called with MongoDB running
- **THEN** returns HTTP 200 `{"status": "ok", "db": "connected"}`

#### Scenario: Health check with DB down
- **WHEN** `GET /health` called with MongoDB unreachable
- **THEN** returns HTTP 200 `{"status": "ok", "db": "error"}` — API stays up, reports DB state
