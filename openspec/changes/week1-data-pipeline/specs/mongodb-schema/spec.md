## ADDED Requirements

### Requirement: Core collections defined with indexes
MongoDB SHALL have five collections: `mps`, `bills`, `votes`, `promises`, `alerts`. Each SHALL have a unique index on its primary identifier field. `bills` and `votes` SHALL have a compound index on `date`. All text-sort operations on Ukrainian content SHALL use `collation={"locale": "uk"}`.

#### Scenario: MP upsert
- **WHEN** `mps` collection receives an MP document
- **THEN** upsert on `mp_id` — no duplicates created

#### Scenario: Bill upsert
- **WHEN** `bills` collection receives a bill document
- **THEN** upsert on `bill_id`; index on `date` enables range queries

#### Scenario: Vote upsert
- **WHEN** `votes` collection receives a vote document
- **THEN** upsert on `vote_id`; compound index on `(bill_id, mp_id)` enforces uniqueness

#### Scenario: Ukrainian text sort
- **WHEN** any query sorts on a Ukrainian text field
- **THEN** `collation={"locale": "uk"}` applied — Cyrillic sorts correctly

### Requirement: Bills schema includes LLM output fields
`bills` documents SHALL include: `bill_id`, `title`, `date`, `full_text` (nullable), `text_url`, `summary` (nullable), `topics` (array, nullable), `summary_model`, `summary_at`, `scrape_error` (nullable).

#### Scenario: Fresh bill without summary
- **WHEN** bill ingested before LLM processing
- **THEN** `summary`, `topics`, `summary_model`, `summary_at` are all `None`

#### Scenario: Bill after summarization
- **WHEN** LLM pipeline runs on bill
- **THEN** `summary` populated, `topics` array populated, `summary_model` and `summary_at` set

### Requirement: Async motor client singleton
Database connection SHALL use `motor.motor_asyncio.AsyncIOMotorClient`. A single client instance SHALL be created at app startup and reused across all requests.

#### Scenario: Client initialized at startup
- **WHEN** FastAPI app starts
- **THEN** motor client connects to `MONGODB_URL`, `db` object available globally
