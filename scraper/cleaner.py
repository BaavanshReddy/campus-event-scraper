"""Data cleaning and normalization utilities."""

import re
from datetime import datetime
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class DataCleaner:
    """Handles text normalization, date parsing, and data validation."""

    @staticmethod
    def clean_text(text: Optional[str]) -> Optional[str]:
        """
        Clean and normalize text by removing extra whitespace and HTML entities.

        Args:
            text: Raw text potentially containing whitespace, newlines, or HTML entities

        Returns:
            Cleaned text or None if input is None/empty
        """
        if not text:
            return None

        # Remove HTML entities
        text = (
            text.replace("&nbsp;", " ")
            .replace("&quot;", '"')
            .replace("&#39;", "'")
            .replace("&amp;", "&")
        )

        # Remove extra whitespace and newlines
        text = re.sub(r"\s+", " ", text).strip()

        return text if text else None

    @staticmethod
    def parse_date(date_str: Optional[str]) -> Optional[str]:
        """
        Parse and normalize date strings to ISO format (YYYY-MM-DD).

        Args:
            date_str: Date string in various formats

        Returns:
            Normalized date string in YYYY-MM-DD format or None if unparseable
        """
        if not date_str:
            return None

        date_str = DataCleaner.clean_text(date_str)
        if not date_str:
            return None

        # Common date formats to try
        formats = [
            "%Y-%m-%d",
            "%m/%d/%Y",
            "%m-%d-%Y",
            "%B %d, %Y",
            "%b %d, %Y",
            "%d %B %Y",
            "%d %b %Y",
            "%Y/%m/%d",
            "%m/%d/%y",
            "%d-%m-%Y",
        ]

        for fmt in formats:
            try:
                parsed = datetime.strptime(date_str, fmt)
                return parsed.strftime("%Y-%m-%d")
            except ValueError:
                continue

        logger.warning(f"Could not parse date: {date_str}")
        return date_str

    @staticmethod
    def normalize_location(location: Optional[str]) -> Optional[str]:
        """
        Normalize location strings by cleaning and standardizing.

        Args:
            location: Raw location string

        Returns:
            Normalized location or None
        """
        if not location:
            return None

        location = DataCleaner.clean_text(location)
        if not location:
            return None

        # Remove common prefixes
        location = re.sub(r"^(Location|Place|Venue):\s*", "", location, flags=re.IGNORECASE)
        location = location.strip()

        return location if location else None

    @staticmethod
    def normalize_time(time_str: Optional[str]) -> Optional[str]:
        """
        Normalize time strings to HH:MM format.

        Args:
            time_str: Raw time string

        Returns:
            Normalized time in HH:MM format or None
        """
        if not time_str:
            return None

        time_str = DataCleaner.clean_text(time_str)
        if not time_str:
            return None

        # Remove common time prefixes
        time_str = re.sub(r"^(Time|Start):\s*", "", time_str, flags=re.IGNORECASE)

        # Try to parse common time formats
        formats = ["%H:%M", "%H:%M:%S", "%I:%M %p", "%I:%M:%S %p"]
        for fmt in formats:
            try:
                parsed = datetime.strptime(time_str.strip(), fmt)
                return parsed.strftime("%H:%M")
            except ValueError:
                continue

        # Return as-is if it looks reasonable (HH:MM format)
        if re.match(r"^\d{1,2}:\d{2}", time_str.strip()):
            return time_str.strip()

        logger.warning(f"Could not normalize time: {time_str}")
        return time_str.strip()

    @staticmethod
    def validate_event(title: str, date: Optional[str] = None) -> bool:
        """
        Validate that an event has minimum required fields.

        Args:
            title: Event title
            date: Event date (optional but nice to have)

        Returns:
            True if event meets minimum validation requirements
        """
        if not title or not title.strip():
            return False

        if len(title.strip()) < 3:
            return False

        return True
