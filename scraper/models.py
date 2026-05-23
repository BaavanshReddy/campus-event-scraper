"""Event data model."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Event:
    """Represents a university event with structured data."""

    title: str
    description: Optional[str] = None
    date: Optional[str] = None
    time: Optional[str] = None
    location: Optional[str] = None
    url: Optional[str] = None
    source: str = "unknown"
    scraped_at: datetime = field(default_factory=datetime.now)

    def __post_init__(self):
        """Validate required fields."""
        if not self.title or not self.title.strip():
            raise ValueError("Event title is required and cannot be empty")

    def to_dict(self) -> dict:
        """Convert event to dictionary for database storage."""
        return {
            "title": self.title,
            "description": self.description,
            "date": self.date,
            "time": self.time,
            "location": self.location,
            "url": self.url,
            "source": self.source,
            "scraped_at": self.scraped_at.isoformat(),
        }

    def __str__(self) -> str:
        """User-friendly string representation."""
        parts = [f"Title: {self.title}"]
        if self.date:
            parts.append(f"Date: {self.date}")
        if self.time:
            parts.append(f"Time: {self.time}")
        if self.location:
            parts.append(f"Location: {self.location}")
        if self.url:
            parts.append(f"URL: {self.url}")
        return " | ".join(parts)
