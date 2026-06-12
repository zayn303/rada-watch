## ADDED Requirements

### Requirement: Seed script populates all core collections with realistic test data
`scripts/seed_test_data.py` SHALL insert at minimum: 5 MPs, 10 bills (mix of with/without full text), 50 votes (spread across MPs and bills), 2 promises. Data SHALL be realistic enough to exercise all collector and schema code paths without hitting live APIs.

#### Scenario: Seed runs against local MongoDB
- **WHEN** developer runs `python scripts/seed_test_data.py`
- **THEN** all collections populated, script exits 0, prints count summary

#### Scenario: Seed is idempotent
- **WHEN** seed script run twice
- **THEN** no duplicate documents created — upsert semantics used

#### Scenario: Seed includes edge cases
- **WHEN** seed data inserted
- **THEN** includes: one bill with `full_text=None` (over 50KB scenario), one MP with missing faction, one vote with `vote="absent"`
