"""Configuration for the Campus Event Scraper."""

import os
from pathlib import Path

# Database configuration
PROJECT_ROOT = Path(__file__).parent
DB_PATH = PROJECT_ROOT / "events.db"

# Event sources to scrape
SOURCES = {
    "Rutgers Events": "https://www.rutgers.edu/events",
}

# HTTP request settings
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
)
REQUEST_TIMEOUT = 10  # seconds
REQUEST_DELAY = 1    # seconds between requests to be polite

# Retry configuration with exponential backoff
RETRY_TOTAL = 3
RETRY_BACKOFF_FACTOR = 0.5
RETRY_STATUS_FORCELIST = [429, 500, 502, 503, 504]

# Logging configuration
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
