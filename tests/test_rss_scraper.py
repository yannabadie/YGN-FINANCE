"""Tests for RssScraper."""

from __future__ import annotations

from src.scrapers.rss_scraper import RssScraper
from src.storage.models import DiscoveredSource, SourceType


class TestRssScraper:
    """Test RssScraper behaviour."""

    async def test_rss_parse(self):
        """parse() converts raw dicts into DiscoveredSource with source_type=RSS."""
        scraper = RssScraper(config={"feeds": []})
        raw_items = [
            {
                "title": "AI in Finance",
                "link": "https://blog.example.com/ai-finance",
                "summary": "A great article about AI in finance.",
                "published": "2026-01-15",
                "feed_name": "FinanceBlog",
            },
            {
                "title": "No Link Entry",
                "link": "",
                "summary": "This entry has no link and should be skipped.",
                "published": "2026-01-16",
                "feed_name": "FinanceBlog",
            },
            {
                "title": "Missing Link Key",
                "summary": "This entry has no link key at all and should be skipped.",
                "published": "2026-01-17",
                "feed_name": "FinanceBlog",
            },
        ]

        results = await scraper.parse(raw_items)

        # Only the first item has a valid link
        assert len(results) == 1
        source = results[0]
        assert isinstance(source, DiscoveredSource)
        assert source.source_type == SourceType.RSS
        assert source.url == "https://blog.example.com/ai-finance"
        assert source.title == "AI in Finance"
        assert source.summary == "A great article about AI in finance."
        assert source.domains == []
        assert source.score == 1

    def test_rss_scraper_name(self):
        """RssScraper.name should be 'rss'."""
        scraper = RssScraper(config={"feeds": []})
        assert scraper.name == "rss"
