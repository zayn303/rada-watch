## ADDED Requirements

### Requirement: Fetch votes from iportal API
The collector SHALL fetch paginated vote records from `iportal.rada.gov.ua/api/vote/votes` with `date_from`, `date_to`, `page`, `per_page` parameters. All response fields SHALL be accessed via `.get()` — never direct key access. Failed requests SHALL retry up to 3 times with exponential backoff (1s, 2s, 4s). Between successful requests SHALL sleep `RATE_LIMIT_DELAY` seconds (default 1.5).

#### Scenario: Successful vote fetch
- **WHEN** collector calls `get_votes(date_from, date_to)`
- **THEN** returns list of raw vote dicts with at minimum `id`, `date`, `bill_id`, `votes` fields (others optional)

#### Scenario: API returns 404 or 5xx
- **WHEN** endpoint returns non-2xx after 3 retries
- **THEN** collector logs warning and returns empty list (does not raise)

#### Scenario: Rate limit enforced
- **WHEN** any successful HTTP response is received
- **THEN** `asyncio.sleep(RATE_LIMIT_DELAY)` executes before next request

### Requirement: Fetch MP list from data.rada.gov.ua
The collector SHALL fetch the full MP list from `data.rada.gov.ua/mps/list.json`. Response SHALL be stored as-is in `mps` collection with upsert on `mp_id`.

#### Scenario: MP list fetch
- **WHEN** collector calls `get_mps()`
- **THEN** returns list of MP dicts; each stored/updated in MongoDB `mps` collection

#### Scenario: Partial response tolerated
- **WHEN** response is missing expected fields
- **THEN** missing fields stored as `None` via `.get()`, no exception raised

### Requirement: Fetch bill list from data.rada.gov.ua
The collector SHALL fetch paginated bill metadata from `data.rada.gov.ua/laws/list.json`.

#### Scenario: Bill metadata fetch
- **WHEN** collector calls `get_bills(page)`
- **THEN** returns list of bill dicts with at minimum `id` and `title` fields

#### Scenario: Endpoint unavailable — fallback logged
- **WHEN** `data.rada.gov.ua` returns 404 after retries
- **THEN** collector logs warning with endpoint URL and returns empty list
