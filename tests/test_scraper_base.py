"""Tests for BaseScraper abstract base class."""

from __future__ import annotations

import pytest

from src.scrapers.base import BaseScraper
from src.storage.models import DiscoveredSource, Domain, SourceType


class MockScraper(BaseScraper):
    """Concrete scraper for testing purposes."""

    name = "mock"

    async def fetch(self) -> list[dict]:
        return [{"url": "https://example.com", "title": "Mock", "raw": "data"}]

    async def parse(self, raw_items: list[dict]) -> list[DiscoveredSource]:
        return [
            DiscoveredSource(
                url=item["url"],
                title=item["title"],
                domains=[Domain.TRADING],
                score=5,
                source_type=SourceType.RSS,
            )
            for item in raw_items
        ]


class TestBaseScraper:
    """Test BaseScraper abstract class behavior."""

    async def test_scraper_run(self):
        """run() calls fetch() then parse() and returns results."""
        scraper = MockScraper(config={"key": "value"})
        results = await scraper.run()

        assert len(results) == 1
        source = results[0]
        assert isinstance(source, DiscoveredSource)
        assert source.url == "https://example.com"
        assert source.title == "Mock"
        assert source.domains == [Domain.TRADING]
        assert source.score == 5
        assert source.source_type == SourceType.RSS

    def test_scraper_name(self):
        """MockScraper has name attribute set to 'mock'."""
        scraper = MockScraper(config={})
        assert scraper.name == "mock"

    def test_base_scraper_is_abstract(self):
        """BaseScraper cannot be instantiated directly."""
        with pytest.raises(TypeError):
            BaseScraper(config={})
