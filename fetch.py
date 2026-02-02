# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "aiohttp",
#     "feedparser",
# ]
# ///
"""
Fetch RSS feeds and filter posts by ISO week.

Usage:
    uv run fetch.py                    # current week
    uv run fetch.py --week 2024-W05    # specific week
    uv run fetch.py --week last        # previous week
"""

import argparse
import asyncio
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

import aiohttp
import feedparser


def get_iso_week(week_arg: str | None) -> tuple[int, int]:
    """Return (year, week_number) for the target week."""
    today = datetime.now()

    if week_arg is None or week_arg == "current":
        return today.isocalendar()[:2]
    elif week_arg == "last":
        last_week = today - timedelta(weeks=1)
        return last_week.isocalendar()[:2]
    else:
        # Parse "2024-W05" format
        year, week = week_arg.split("-W")
        return int(year), int(week)


def post_in_week(post: dict, year: int, week: int) -> bool:
    """Check if a post was published in the target ISO week."""
    published = post.get("published_parsed") or post.get("updated_parsed")
    if not published:
        return False

    try:
        dt = datetime(*published[:6])
        post_year, post_week, _ = dt.isocalendar()
        return post_year == year and post_week == week
    except (TypeError, ValueError):
        return False


def extract_post_data(post: dict, blog_name: str) -> dict:
    """Extract relevant fields from a feed entry."""
    published = post.get("published_parsed") or post.get("updated_parsed")
    date_str = ""
    if published:
        try:
            date_str = datetime(*published[:6]).strftime("%Y-%m-%d")
        except (TypeError, ValueError):
            pass

    # Get excerpt from summary or content
    excerpt = ""
    if post.get("summary"):
        excerpt = post["summary"][:500]
    elif post.get("content"):
        excerpt = post["content"][0].get("value", "")[:500]

    return {
        "title": post.get("title", "Untitled"),
        "link": post.get("link", ""),
        "date": date_str,
        "blog": blog_name,
        "excerpt": excerpt,
    }


async def fetch_feed(session: aiohttp.ClientSession, feed: dict, year: int, week: int) -> list[dict]:
    """Fetch a single feed and return posts from the target week."""
    url = feed["url"]
    name = feed["name"]

    try:
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=15)) as response:
            if response.status != 200:
                return []

            content = await response.text()
            parsed = feedparser.parse(content)

            posts = []
            for entry in parsed.entries:
                if post_in_week(entry, year, week):
                    posts.append(extract_post_data(entry, name))

            return posts
    except Exception:
        return []


async def fetch_all_feeds(feeds: list[dict], year: int, week: int) -> list[dict]:
    """Fetch all feeds in parallel and return filtered posts."""
    connector = aiohttp.TCPConnector(limit=20)
    async with aiohttp.ClientSession(connector=connector) as session:
        tasks = [fetch_feed(session, feed, year, week) for feed in feeds]
        results = await asyncio.gather(*tasks)

    # Flatten results
    all_posts = []
    for posts in results:
        all_posts.extend(posts)

    # Sort by blog name, then by date
    all_posts.sort(key=lambda p: (p["blog"].lower(), p["date"]))

    return all_posts


def main():
    parser = argparse.ArgumentParser(description="Fetch RSS feeds for a specific week")
    parser.add_argument("--week", type=str, default=None, help="ISO week (e.g., 2024-W05) or 'last' for previous week")
    args = parser.parse_args()

    # Load feeds
    feeds_path = Path(__file__).parent / "feeds.json"
    with open(feeds_path) as f:
        data = json.load(f)

    feeds = data["feeds"]
    year, week = get_iso_week(args.week)

    # Fetch posts
    posts = asyncio.run(fetch_all_feeds(feeds, year, week))

    # Output as JSON
    output = {
        "year": year,
        "week": week,
        "week_label": f"{year}-W{week:02d}",
        "post_count": len(posts),
        "blog_count": len(set(p["blog"] for p in posts)),
        "posts": posts,
    }

    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
