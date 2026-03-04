"""RSS feed scraper for blogs, podcasts, and news sources.

Uses the ``feedparser`` library to pull entries from a configurable list of
RSS/Atom feeds and converts them into DiscoveredSource models.
"""

from __future__ import annotations

import asyncio
from typing import Any

import feedparser

from src.scrapers.base import BaseScraper
from src.storage.models import DiscoveredSource, SourceType


class RssScraper(BaseScraper):
    """Scraper that reads RSS/Atom feeds and yields DiscoveredSource items.

    Config schema::

        feeds:
          - url: "https://example.com/feed.xml"
            name: "Example Blog"
    """

    name: str = "rss"

    async def fetch(self) -> list[dict]:
        """Fetch entries from all configured RSS feeds.

        Each feed is parsed via ``feedparser`` in a background thread so that
        the event loop is never blocked by network I/O.  Returns a flat list
        of dicts with keys: title, link, summary, published, feed_name.
        """
        feeds: list[dict[str, str]] = self.config.get("feeds", [])
        items: list[dict[str, Any]] = []

        for feed_cfg in feeds:
            url = feed_cfg.get("url", "")
            name = feed_cfg.get("name", url)
            parsed = await asyncio.to_thread(feedparser.parse, url)

            for entry in parsed.entries:
                items.append(
                    {
                        "title": getattr(entry, "title", ""),
                        "link": getattr(entry, "link", ""),
                        "summary": getattr(entry, "summary", ""),
                        "published": getattr(entry, "published", ""),
                        "feed_name": name,
                    }
                )

        return items

    async def parse(self, raw_items: list[dict]) -> list[DiscoveredSource]:
        """Convert raw feed items into DiscoveredSource models.

        Items without a ``link`` value are silently skipped.  All returned
        sources get ``source_type=RSS``, ``domains=[]``, and ``score=1``
        (to be enriched later by the classifier and scorer).
        """
        sources: list[DiscoveredSource] = []

        for item in raw_items:
            link = item.get("link", "")
            if not link:
                continue

            sources.append(
                DiscoveredSource(
                    url=link,
                    title=item.get("title", ""),
                    summary=item.get("summary") or None,
                    source_type=SourceType.RSS,
                    domains=[],
                    score=1,
                )
            )

        return sources
