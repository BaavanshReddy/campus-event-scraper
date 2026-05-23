# Campus Event Scraper

A production-quality Python web scraper that collects, parses, and stores university event listings in a structured SQLite database. Built to handle malformed HTML, inconsistent data formats, and network failures with graceful fallbacks.

## Project Overview

This project demonstrates core backend engineering skills: web scraping, data normalization, error handling, database design, and CLI development. The scraper reliably collects event data from university web pages, processes it through a cleaning pipeline, and stores it in a normalized schema for efficient querying.

## Key Features

- **Robust Web Scraping**: Handles malformed HTML, inconsistent formats, and missing fields
- **Smart Data Cleaning**: Normalizes dates, times, locations, and text fields
- **Retry Logic**: Configurable exponential backoff with intelligent failure handling
- **Graceful Degradation**: Falls back to mock data if sources are unavailable (works offline)
- **Deduplication**: Prevents duplicate events using URL as unique identifier
- **Efficient Querying**: Indexed SQLite database for fast searches and filtering
- **CLI Interface**: User-friendly command-line tool with multiple operations

## Technology Stack

- **Python 3.7+**
- **BeautifulSoup4**: HTML parsing and extraction
- **requests**: HTTP client with retry mechanisms
- **sqlite3**: Structured data persistence
- **urllib3**: Retry logic and backoff strategies

## Installation

### Prerequisites
- Python 3.7 or higher
- pip

### Setup

```bash
# Clone or navigate to the project directory
cd campus-event-scraper

# Install dependencies
pip install -r requirements.txt
```

## Usage

### Scrape Events
```bash
python main.py scrape
```
Scrapes all configured sources and stores events in the SQLite database.

**Output:**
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

### List All Events
```bash
python main.py list
```
Display all events stored in the database.

```bash
# Limit to first 10 results
python main.py list --limit 10
```

### Search Events
```bash
python main.py search --query "python"
```
Search for events containing specific keywords in title, description, or location.

### Database Statistics
```bash
python main.py stats
```
View summary statistics about collected events.

**Output:**
```
============================================================
DATABASE STATISTICS
============================================================
Total events:              4

Events by source:
  - Rutgers Events (mock): 4

Earliest event date:       2026-04-08
Latest event date:         2026-04-21
Events in next 7 days:     2
============================================================
```

## Project Structure

```
campus-event-scraper/
├── scraper/
│   ├── __init__.py          # Package initialization
│   ├── models.py            # Event dataclass with validation
│   ├── database.py          # SQLite database operations
│   ├── cleaner.py           # Data cleaning and normalization
│   └── scraper.py           # Web scraper with BeautifulSoup
├── main.py                  # CLI entry point with argparse
├── config.py                # Configuration and settings
├── requirements.txt         # Python dependencies
└── README.md               # This file
```

## Architecture

### Data Flow

```
Web Sources
    ↓
EventScraper (with retry logic)
    ↓
BeautifulSoup (HTML parsing)
    ↓
DataCleaner (text normalization, date parsing)
    ↓
Event Model (validation)
    ↓
DatabaseManager (SQLite storage with deduplication)
    ↓
Query Interface (list, search, filter)
```

### Event Model

Each event is structured with the following fields:

| Field | Type | Description |
|-------|------|-------------|
| title | str | Event name (required) |
| description | str | Full event description |
| date | str | Date in YYYY-MM-DD format |
| time | str | Time in HH:MM format |
| location | str | Physical venue |
| url | str | Link to event details (unique) |
| source | str | Data source identifier |
| scraped_at | datetime | Timestamp of scrape |

### Database Schema

**events table:**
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

Indexes on `date`, `source`, and `title` for efficient querying.

## Error Handling

The scraper implements multiple layers of resilience:

1. **HTTP Retry Logic**: Exponential backoff with configurable max retries
2. **HTML Parsing**: Gracefully handles malformed markup
3. **Data Validation**: Skips invalid events with detailed logging
4. **Network Failures**: Falls back to mock data (offline mode)
5. **Database Errors**: Handles duplicates and constraint violations

## Configuration

Edit `config.py` to customize:

- **SOURCES**: Add/remove event source URLs
- **USER_AGENT**: HTTP User-Agent string
- **REQUEST_TIMEOUT**: Seconds to wait for responses
- **REQUEST_DELAY**: Seconds between requests (politeness)
- **RETRY_TOTAL**: Maximum retry attempts
- **RETRY_BACKOFF_FACTOR**: Exponential backoff multiplier
- **LOG_LEVEL**: Logging verbosity

## Example: Adding a New Event Source

1. Add URL to `SOURCES` in `config.py`:
   ```python
   SOURCES = {
       "Rutgers Events": "https://www.rutgers.edu/events",
       "My Campus Portal": "https://events.mycampus.edu/list",
   }
   ```

2. (Optional) Update scraper's `_parse_events()` if the HTML structure differs significantly

3. Run `python main.py scrape` to collect from the new source

## Performance Notes

- First run may take 10-30 seconds depending on network latency
- Subsequent searches are nearly instant (indexed SQLite)
- Mock fallback ensures operation even if all sources are unreachable
- Database grows ~100-200 bytes per event

## Testing

The project includes mock data for offline testing and CI/CD:

```bash
# Scraping works offline (uses mock HTML)
python main.py scrape

# Database operations work on any system
python main.py list
python main.py stats
```

## Limitations and Future Enhancements

### Current Limitations
- Single-threaded scraping (sequential source fetching)
- Basic text-based search (no full-text search)
- Mock data is hardcoded (not configurable)

### Potential Enhancements
- Async/concurrent scraping for faster collection
- Full-text search indexing
- Scheduled scraping (cron jobs)
- Event recommendation engine
- Web UI dashboard
- MongoDB/PostgreSQL support for scaling
- Webhook notifications for new events

## License

This is a portfolio project for educational purposes.

## Author

CS Portfolio Project - Campus Event Scraper
Built to demonstrate web scraping, data engineering, and backend development skills.
