"""SQLite database operations for events."""

import sqlite3
from pathlib import Path
from typing import List, Optional, Tuple
from datetime import datetime
import logging

from .models import Event

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Manages SQLite database operations for event storage and retrieval."""

    def __init__(self, db_path: str = "events.db"):
        """
        Initialize database manager.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def create_tables(self) -> None:
        """Create database tables if they don't exist."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Main events table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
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
            """
        )

        # Index for faster searching and filtering
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_date ON events(date)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_source ON events(source)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_title ON events(title)"
        )

        conn.commit()
        conn.close()
        logger.info(f"Database initialized at {self.db_path}")

    def insert_event(self, event: Event) -> bool:
        """
        Insert a single event into the database with deduplication by URL.

        Args:
            event: Event object to insert

        Returns:
            True if inserted successfully, False if duplicate or error
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute(
                """
                INSERT INTO events (title, description, date, time, location, url, source, scraped_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event.title,
                    event.description,
                    event.date,
                    event.time,
                    event.location,
                    event.url,
                    event.source,
                    event.scraped_at.isoformat(),
                ),
            )
            conn.commit()
            conn.close()
            return True
        except sqlite3.IntegrityError:
            # Duplicate URL - event already exists
            logger.debug(f"Duplicate event skipped: {event.title}")
            return False
        except Exception as e:
            logger.error(f"Error inserting event: {e}")
            return False

    def insert_events(self, events: List[Event]) -> Tuple[int, int]:
        """
        Insert multiple events into the database.

        Args:
            events: List of Event objects

        Returns:
            Tuple of (inserted_count, skipped_count)
        """
        inserted = 0
        skipped = 0

        for event in events:
            if self.insert_event(event):
                inserted += 1
            else:
                skipped += 1

        return inserted, skipped

    def get_all_events(self, limit: Optional[int] = None) -> List[dict]:
        """
        Retrieve all events from the database.

        Args:
            limit: Optional limit on number of results

        Returns:
            List of event dictionaries
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        query = "SELECT * FROM events ORDER BY date DESC, time DESC"
        if limit:
            query += f" LIMIT {limit}"

        cursor.execute(query)
        events = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return events

    def search_events(self, query: str) -> List[dict]:
        """
        Search events by title, description, or location.

        Args:
            query: Search query string

        Returns:
            List of matching event dictionaries
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        search_term = f"%{query}%"
        cursor.execute(
            """
            SELECT * FROM events
            WHERE title LIKE ? OR description LIKE ? OR location LIKE ?
            ORDER BY date DESC, time DESC
            """,
            (search_term, search_term, search_term),
        )

        events = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return events

    def get_events_by_date(self, date: str) -> List[dict]:
        """
        Retrieve events for a specific date.

        Args:
            date: Date in YYYY-MM-DD format

        Returns:
            List of event dictionaries for that date
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM events WHERE date = ? ORDER BY time",
            (date,),
        )

        events = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return events

    def get_events_by_source(self, source: str) -> List[dict]:
        """
        Retrieve events from a specific source.

        Args:
            source: Source identifier

        Returns:
            List of event dictionaries from that source
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM events WHERE source = ? ORDER BY date DESC",
            (source,),
        )

        events = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return events

    def get_stats(self) -> dict:
        """
        Get database statistics.

        Returns:
            Dictionary with stats (total, by_source, date_range, etc.)
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Total events
        cursor.execute("SELECT COUNT(*) FROM events")
        total = cursor.fetchone()[0]

        # Events by source
        cursor.execute(
            "SELECT source, COUNT(*) as count FROM events GROUP BY source"
        )
        by_source = {row[0]: row[1] for row in cursor.fetchall()}

        # Date range
        cursor.execute("SELECT MIN(date), MAX(date) FROM events")
        min_date, max_date = cursor.fetchone()

        # Recent events count
        cursor.execute(
            "SELECT COUNT(*) FROM events WHERE date >= date('now', '-7 days')"
        )
        recent_7d = cursor.fetchone()[0]

        conn.close()

        return {
            "total_events": total,
            "by_source": by_source,
            "earliest_date": min_date,
            "latest_date": max_date,
            "events_in_last_7_days": recent_7d,
        }

    def delete_all_events(self) -> int:
        """
        Delete all events from the database (useful for testing/reset).

        Returns:
            Number of events deleted
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM events")
        count = cursor.fetchone()[0]

        cursor.execute("DELETE FROM events")
        conn.commit()
        conn.close()

        logger.info(f"Deleted {count} events from database")
        return count
