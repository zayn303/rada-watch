## ADDED Requirements

### Requirement: Scrape full bill text from zakon.rada.gov.ua
The scraper SHALL fetch HTML from `zakon.rada.gov.ua/laws/show/{bill_id}`, strip all HTML tags via BeautifulSoup, and return plain text. If plain text exceeds 50KB, the system SHALL store only the source URL in `bills.text_url` and set `bills.full_text` to `None`.

#### Scenario: Bill text under 50KB
- **WHEN** scraper fetches bill with text ≤50KB
- **THEN** `bills.full_text` stores stripped plain text, `bills.text_url` stores source URL

#### Scenario: Bill text over 50KB
- **WHEN** scraper fetches bill with text >50KB
- **THEN** `bills.full_text` is `None`, `bills.text_url` stores source URL, warning logged

#### Scenario: Scrape fails after retries
- **WHEN** HTTP request fails 3 times
- **THEN** `bills.full_text` is `None`, `bills.scrape_error` set to error message, no exception raised

### Requirement: Wartime session skip
The scraper SHALL treat HTTP 403 or empty body responses as "not published" — log at INFO level (not ERROR) and return `None` for text.

#### Scenario: Restricted session content
- **WHEN** zakon.rada.gov.ua returns 403 or empty body
- **THEN** logged at INFO as "not published", no alert or error raised
