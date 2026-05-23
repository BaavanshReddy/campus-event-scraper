#!/usr/bin/env python3
"""Campus Event Scraper - CLI entry point."""

import argparse
import logging
import sys
from pathlib import Path

from scraper import EventScraper, DatabaseManager
from config import DB_PATH, LOG_LEVEL, LOG_FORMAT

# Setup logging
logging.basicConfig(level=LOG_LEVEL, format=LOG_FORMAT)
logger = logging.getLogger(__name__)


def setup_database():
    """Create and initialize database."""
    db_manager = DatabaseManager(str(DB_PATH))
    db_manager.create_tables()
    return db_manager


def cmd_scrape(args):
    """Execute scrape command."""
    logger.info("Starting scraper...")
    db_manager = setup_database()
    scraper = EventScraper(db_manager=db_manager)

    result = scraper.run(db_manager=db_manager)

    print("\n" + "=" * 60)
    print("SCRAPE RESULTS")
    print("=" * 60)
    print(f"Total events scraped:    {result['scraped']}")
    print(f"Events inserted to DB:   {result['inserted']}")
    print(f"Duplicate events skipped: {result['skipped']}")
    print("=" * 60 + "\n")

    if result["scraped"] > 0:
        print(f"Sample events:")
        for i, event in enumerate(result["events"][:3], 1):
            print(f"\n{i}. {event.title}")
            if event.date:
                print(f"   Date: {event.date}")
            if event.location:
                print(f"   Location: {event.location}")
            if event.source:
                print(f"   Source: {event.source}")

    return 0


def cmd_list(args):
    """Execute list command."""
    db_manager = setup_database()
    limit = args.limit if hasattr(args, "limit") and args.limit else None

    events = db_manager.get_all_events(limit=limit)

    if not events:
        print("No events found in database.")
        return 0

    print(f"\n{'=' * 60}")
    print(f"EVENTS IN DATABASE ({len(events)} total)")
    print("=" * 60 + "\n")

    for i, event in enumerate(events, 1):
        print(f"{i}. {event['title']}")
        if event["date"]:
            print(f"   Date: {event['date']}")
        if event["time"]:
            print(f"   Time: {event['time']}")
        if event["location"]:
            print(f"   Location: {event['location']}")
        print(f"   Source: {event['source']}")
        print()

    return 0


def cmd_search(args):
    """Execute search command."""
    if not args.query:
        print("Error: --query is required for search command")
        return 1

    db_manager = setup_database()
    events = db_manager.search_events(args.query)

    if not events:
        print(f"No events found matching '{args.query}'")
        return 0

    print(f"\n{'=' * 60}")
    print(f"SEARCH RESULTS FOR '{args.query}' ({len(events)} events)")
    print("=" * 60 + "\n")

    for i, event in enumerate(events, 1):
        print(f"{i}. {event['title']}")
        if event["date"]:
            print(f"   Date: {event['date']}")
        if event["location"]:
            print(f"   Location: {event['location']}")
        print()

    return 0


def cmd_stats(args):
    """Execute stats command."""
    db_manager = setup_database()
    stats = db_manager.get_stats()

    print(f"\n{'=' * 60}")
    print("DATABASE STATISTICS")
    print("=" * 60)
    print(f"Total events:              {stats['total_events']}")

    if stats["by_source"]:
        print("\nEvents by source:")
        for source, count in stats["by_source"].items():
            print(f"  - {source}: {count}")

    if stats["earliest_date"]:
        print(f"\nEarliest event date:       {stats['earliest_date']}")
    if stats["latest_date"]:
        print(f"Latest event date:         {stats['latest_date']}")

    print(f"Events in next 7 days:     {stats['events_in_last_7_days']}")
    print("=" * 60 + "\n")

    return 0


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Campus Event Scraper - Collect and manage university events",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py scrape          - Scrape events and store in database
  python main.py list            - List all events in database
  python main.py list --limit 5  - Show only first 5 events
  python main.py search --query "python"  - Search for events containing "python"
  python main.py stats           - Show database statistics
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="Command to execute")

    # Scrape command
    scrape_parser = subparsers.add_parser(
        "scrape", help="Scrape events from configured sources"
    )
    scrape_parser.set_defaults(func=cmd_scrape)

    # List command
    list_parser = subparsers.add_parser("list", help="List all events in database")
    list_parser.add_argument(
        "--limit", type=int, help="Limit number of results"
    )
    list_parser.set_defaults(func=cmd_list)

    # Search command
    search_parser = subparsers.add_parser(
        "search", help="Search events by keyword"
    )
    search_parser.add_argument(
        "--query", required=True, help="Search query string"
    )
    search_parser.set_defaults(func=cmd_search)

    # Stats command
    stats_parser = subparsers.add_parser("stats", help="Show database statistics")
    stats_parser.set_defaults(func=cmd_stats)

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    try:
        return args.func(args)
    except Exception as e:
        logger.error(f"Error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
