# Campus Event Scraper

A Python scraper that pulls university event listings off the web, cleans them up, and stuffs them into a SQLite database you can actually query. It's defensive about the parts of the real world that break scrapers: messy HTML, half empty fields, flaky networks, and the same event showing up in three places.

I built this because I wanted a small but real backend project covering scraping, data cleaning, schema design, and a CLI all in one repo.

## What it does

* Pulls events from a list of configured university pages
* Normalizes dates, times, and locations so they're consistent in the DB
* Retries on network failures with exponential backoff
* Falls back to a mock dataset when sources are unreachable, so you can still run it offline
* Skips duplicates using the event URL as the unique key
* Indexes the SQLite tables for fast searches and date range queries
* Ships with a small CLI for scraping, listing, searching, and stats

## Stack

Python 3.7 or newer. BeautifulSoup4 for HTML parsing, `requests` for HTTP, `urllib3` for the retry/backoff config, and `sqlite3` (stdlib) for storage.

## Setup

```bash
cd campus-event-scraper
pip install -r requirements.txt
```

## Using the CLI

### Scrape

```bash
python main.py scrape
```

This hits every configured source and writes any new events to the database. A run looks like this:

```
Starting scraper...
INFO - Fetching https://www.rutgers.edu/events...
INFO - Extracted 4 events from Rutgers Events

============================================================
SCRAPE RESULTS
============================================================
Total events scraped:    4
Events inserted to DB:   4
Duplicate events skipped: 0
============================================================

Sample events:
1. Introduction to Web Development Workshop
   Date: 2026-04-08
   Location: Hill Center Room 123
   Source: Rutgers Events (mock)
...
```

### List everything

```bash
python main.py list
python main.py list --limit 10
```

### Search

```bash
python main.py search --query "python"
```

Looks for the query string in titles, descriptions, and locations.

### Stats

```bash
python main.py stats
```

Sample output:

```
============================================================
DATABASE STATISTICS
============================================================
Total events:              4

Events by source:
  Rutgers Events (mock): 4

Earliest event date:       2026-04-08
Latest event date:         2026-04-21
Events in next 7 days:     2
============================================================
```

## Layout

```
campus-event-scraper/
├── scraper/
│   ├── __init__.py
│   ├── models.py     # Event dataclass with validation
│   ├── database.py   # SQLite operations
│   ├── cleaner.py    # Text and date normalization
│   └── scraper.py    # The actual scraper, built on requests + BS4
├── main.py           # CLI entry point (argparse)
├── config.py         # Configuration: sources, timeouts, retry, logging
├── requirements.txt
└── README.md
```

## How the pipeline flows

```
Web sources
   ↓
EventScraper (with retry logic)
   ↓
BeautifulSoup (HTML parsing)
   ↓
DataCleaner (text + date normalization)
   ↓
Event model (validation)
   ↓
DatabaseManager (SQLite, dedupe on URL)
   ↓
CLI: list, search, stats
```

## Event schema

Each event ends up shaped like this:

| Field | Type | Notes |
|---|---|---|
| `title` | str | Required |
| `description` | str | Full text |
| `date` | str | YYYY-MM-DD |
| `time` | str | HH:MM |
| `location` | str | Venue |
| `url` | str | Unique key, used for dedupe |
| `source` | str | Which source it came from |
| `scraped_at` | datetime | When it was pulled |

### Table

```sql
CREATE TABLE events (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT,
    date TEXT,
    time TEXT,
    location TEXT,
    url TEXT UNIQUE,
    source TEXT NOT NULL,
    scraped_at TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
)
```

Indexes sit on `date`, `source`, and `title` for the queries the CLI actually runs.

## Error handling

A few layers, because anything that touches the network needs them:

1. HTTP layer retries with exponential backoff (configurable)
2. Parser tolerates malformed markup, missing fields, weird whitespace
3. The Event model validates fields and skips bad rows with a log line
4. If a network call ultimately fails, the scraper drops back to mock HTML so the rest of the pipeline still has something to chew on
5. The DB layer treats unique constraint violations as "already seen", not as errors

## Config

Open `config.py` to tweak:

* `SOURCES`: dictionary of source name to URL
* `USER_AGENT`: HTTP User-Agent string
* `REQUEST_TIMEOUT`: per request timeout in seconds
* `REQUEST_DELAY`: politeness delay between hits
* `RETRY_TOTAL`: max retries
* `RETRY_BACKOFF_FACTOR`: backoff multiplier
* `LOG_LEVEL`: how loud the logs are

## Adding a new source

1. Add the URL to `SOURCES`:

   ```python
   SOURCES = {
       "Rutgers Events": "https://www.rutgers.edu/events",
       "My Campus Portal": "https://events.mycampus.edu/list",
   }
   ```

2. If the new site's HTML is shaped differently, update `_parse_events()` in the scraper.

3. Run `python main.py scrape`.

## Performance

First run is the slow one: 10 to 30 seconds depending on how the upstream sites feel. Searches are basically instant since SQLite is indexed. Storage is around 100 to 200 bytes per event, so the DB stays small for a long time.

## Testing it offline

The fallback mock HTML means the whole CLI works without an internet connection. Useful for CI and for working on a plane:

```bash
python main.py scrape   # uses mock data when sources are unreachable
python main.py list
python main.py stats
```

## Known limits and stuff I'd improve

Right now:

* Single threaded, sources are fetched one at a time
* Search is `LIKE` based, not full text
* Mock data is hardcoded rather than loaded from a fixtures file

Possible upgrades:

* `asyncio` and `httpx` for concurrent fetches
* SQLite FTS5 for real full text search
* A cron friendly entry point for scheduled scraping
* Tag based recommendation
* A small web dashboard
* Postgres support once the dataset outgrows SQLite
* Webhook or email notifications for new events

## License

Educational portfolio project.

## Author

Baavansh Reddy Gundlapalli. Built to show off some basic web scraping, data engineering, and CLI work.
