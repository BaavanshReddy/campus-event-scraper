"""Event scraper with retry logic and mock fallback."""

import logging
from typing import List, Optional
from datetime import datetime, timedelta
import time
import sys
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from urllib3.util.retry import Retry
from requests.adapters import HTTPAdapter

from .models import Event
from .cleaner import DataCleaner

logger = logging.getLogger(__name__)

# Load config from parent directory
_project_root = Path(__file__).parent.parent
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))
import config


class EventScraper:
    """
    Scrapes university events from configured sources.

    Handles HTML parsing, data extraction, error handling, and retry logic.
    Includes fallback mock data to ensure offline functionality.
    """

    def __init__(self, db_manager=None):
        """
        Initialize the event scraper.

        Args:
            db_manager: DatabaseManager instance for storing events
        """
        self.db_manager = db_manager
        self.cleaner = DataCleaner()
        self.events = []
        self.session = self._create_session()

    def _create_session(self) -> requests.Session:
        """
        Create a requests session with retry logic and backoff.

        Returns:
            Configured requests.Session with retry strategy
        """
        session = requests.Session()

        # Configure retry strategy with exponential backoff
        retry_strategy = Retry(
            total=config.RETRY_TOTAL,
            backoff_factor=config.RETRY_BACKOFF_FACTOR,
            status_forcelist=config.RETRY_STATUS_FORCELIST,
            allowed_methods=["GET"],
        )

        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)

        # Set user agent
        session.headers.update({"User-Agent": config.USER_AGENT})

        return session

    def _get_mock_html(self) -> str:
        """
        Generate mock HTML for offline testing and demonstration.

        Returns:
            HTML string with sample events
        """
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%B %d, %Y")
        next_week = (datetime.now() + timedelta(days=7)).strftime("%B %d, %Y")

        return f"""
        <!DOCTYPE html>
        <html>
        <head><title>Mock Rutgers Events</title></head>
        <body>
            <div class="event">
                <h3 class="event-title">Introduction to Web Development Workshop</h3>
                <p class="event-description">Learn the basics of HTML, CSS, and JavaScript.
                   Perfect for beginners looking to start their web development journey.</p>
                <p class="event-date">Date: {tomorrow}</p>
                <p class="event-time">Time: 2:00 PM - 4:00 PM</p>
                <p class="event-location">Location: Hill Center Room 123</p>
                <a href="https://www.rutgers.edu/events/web-dev-101" class="event-link">Learn More</a>
            </div>
            <div class="event">
                <h3 class="event-title">AI and Machine Learning Seminar</h3>
                <p class="event-description">Distinguished speaker discussing recent advances in
                   deep learning and their applications to real-world problems.</p>
                <p class="event-date">Date: {next_week}</p>
                <p class="event-time">Time: 3:30 PM - 5:00 PM</p>
                <p class="event-location">Location: Busch Campus, CoRE Building Auditorium</p>
                <a href="https://www.rutgers.edu/events/ai-ml-seminar" class="event-link">Learn More</a>
            </div>
            <div class="event">
                <h3 class="event-title">Diversity & Inclusion Panel Discussion</h3>
                <p class="event-description">Join us for an open discussion on building inclusive
                   tech teams and communities with industry leaders.</p>
                <p class="event-date">Date: {tomorrow}</p>
                <p class="event-time">Time: 5:00 PM - 6:30 PM</p>
                <p class="event-location">Location: Student Center Ballroom</p>
                <a href="https://www.rutgers.edu/events/diversity-panel" class="event-link">Learn More</a>
            </div>
            <div class="event">
                <h3 class="event-title">Career Fair 2026</h3>
                <p class="event-description">Meet recruiters from top tech companies including Google,
                   Microsoft, Amazon, and more. Bring your resume!</p>
                <p class="event-date">Date: {(datetime.now() + timedelta(days=14)).strftime('%B %d, %Y')}</p>
                <p class="event-time">Time: 10:00 AM - 4:00 PM</p>
                <p class="event-location">Location: Athletic Center</p>
                <a href="https://www.rutgers.edu/events/career-fair" class="event-link">Learn More</a>
            </div>
        </body>
        </html>
        """

    def _fetch_html(self, url: str) -> Optional[str]:
        """
        Fetch HTML content from a URL with error handling.

        Args:
            url: URL to fetch

        Returns:
            HTML content or None if fetch fails
        """
        try:
            logger.info(f"Fetching {url}...")
            response = self.session.get(url, timeout=config.REQUEST_TIMEOUT)
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            logger.warning(f"Failed to fetch {url}: {e}")
            return None

    def _parse_events(self, html: str, source: str) -> List[Event]:
        """
        Parse events from HTML content.

        Args:
            html: HTML content to parse
            source: Source identifier for the events

        Returns:
            List of extracted Event objects
        """
        events = []

        try:
            soup = BeautifulSoup(html, "lxml")
            event_elements = soup.find_all("div", class_="event")

            for elem in event_elements:
                try:
                    # Extract event data
                    title_elem = elem.find("h3", class_="event-title")
                    title = (
                        self.cleaner.clean_text(title_elem.get_text())
                        if title_elem
                        else None
                    )

                    desc_elem = elem.find("p", class_="event-description")
                    description = (
                        self.cleaner.clean_text(desc_elem.get_text())
                        if desc_elem
                        else None
                    )

                    date_elem = elem.find("p", class_="event-date")
                    date_text = (
                        date_elem.get_text().replace("Date:", "").strip()
                        if date_elem
                        else None
                    )
                    date = (
                        self.cleaner.parse_date(date_text) if date_text else None
                    )

                    time_elem = elem.find("p", class_="event-time")
                    time_text = (
                        time_elem.get_text().replace("Time:", "").strip()
                        if time_elem
                        else None
                    )
                    time = (
                        self.cleaner.normalize_time(time_text) if time_text else None
                    )

                    location_elem = elem.find("p", class_="event-location")
                    location_text = (
                        location_elem.get_text().replace("Location:", "").strip()
                        if location_elem
                        else None
                    )
                    location = (
                        self.cleaner.normalize_location(location_text)
                        if location_text
                        else None
                    )

                    url_elem = elem.find("a", class_="event-link")
                    url = url_elem.get("href") if url_elem else None

                    # Validate and create event
                    if self.cleaner.validate_event(title, date):
                        event = Event(
                            title=title,
                            description=description,
                            date=date,
                            time=time,
                            location=location,
                            url=url,
                            source=source,
                        )
                        events.append(event)
                        logger.debug(f"Parsed event: {title}")
                    else:
                        logger.debug(
                            f"Event validation failed: {title}"
                        )

                except Exception as e:
                    logger.warning(f"Error parsing individual event: {e}")
                    continue

        except Exception as e:
            logger.error(f"Error parsing HTML from {source}: {e}")

        return events

    def scrape_source(self, url: str, source: str) -> List[Event]:
        """
        Scrape a single source URL.

        Args:
            url: URL to scrape
            source: Source identifier

        Returns:
            List of scraped Event objects
        """
        logger.info(f"Scraping {source} from {url}")

        html = self._fetch_html(url)

        # Fallback to mock data if fetch fails
        if not html:
            logger.warning(f"Using mock data for {source}")
            html = self._get_mock_html()
            source = f"{source} (mock)"

        events = self._parse_events(html, source)
        logger.info(f"Extracted {len(events)} events from {source}")

        return events

    def scrape(self) -> List[Event]:
        """
        Scrape all configured sources.

        Returns:
            List of all scraped Event objects
        """
        all_events = []

        for source_name, source_url in config.SOURCES.items():
            try:
                events = self.scrape_source(source_url, source_name)
                all_events.extend(events)
                time.sleep(config.REQUEST_DELAY)  # Be polite to servers
            except Exception as e:
                logger.error(f"Error scraping {source_name}: {e}")
                continue

        self.events = all_events
        return all_events

    def run(self, db_manager=None) -> dict:
        """
        Run the complete scraping pipeline: fetch, parse, and store.

        Args:
            db_manager: DatabaseManager instance (uses self.db_manager if not provided)

        Returns:
            Dictionary with pipeline results (scraped, inserted, skipped counts)
        """
        db_mgr = db_manager or self.db_manager

        if not db_mgr:
            logger.warning("No database manager provided, events not stored")
            events = self.scrape()
            return {
                "scraped": len(events),
                "inserted": 0,
                "skipped": 0,
                "events": events,
            }

        # Create database tables
        db_mgr.create_tables()

        # Scrape events
        events = self.scrape()
        logger.info(f"Total events scraped: {len(events)}")

        # Store in database
        inserted, skipped = db_mgr.insert_events(events)
        logger.info(f"Inserted: {inserted}, Skipped (duplicates): {skipped}")

        return {
            "scraped": len(events),
            "inserted": inserted,
            "skipped": skipped,
            "events": events,
        }
