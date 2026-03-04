"""Tests for ArxivScraper concrete scraper."""

from __future__ import annotations

import pytest

from src.scrapers.arxiv_scraper import ArxivScraper
from src.storage.models import DiscoveredSource, SourceType


class TestArxivScraper:
    """Test ArxivScraper implementation."""

    def test_arxiv_scraper_name(self):
        """ArxivScraper.name is 'arxiv'."""
        scraper = ArxivScraper(config={"categories": [], "keywords": [], "max_results": 10})
        assert scraper.name == "arxiv"

    async def test_arxiv_scraper_parse(self):
        """parse() converts raw dicts to DiscoveredSource with source_type=ARXIV."""
        scraper = ArxivScraper(config={"categories": [], "keywords": [], "max_results": 10})

        raw_items = [
            {
                "title": "Autonomous Trading Agents Using LLMs",
                "summary": "We propose a novel multi-agent framework for financial trading.",
                "url": "https://arxiv.org/abs/2403.12345",
                "categories": ["cs.AI", "q-fin.TR"],
                "published": "2026-03-01T12:00:00",
            },
            {
                "title": "Risk Management with Reinforcement Learning",
                "summary": "A deep RL approach to portfolio risk management.",
                "url": "https://arxiv.org/abs/2403.67890",
                "categories": ["q-fin.RM", "cs.LG"],
                "published": "2026-02-28T09:30:00",
            },
        ]

        results = await scraper.parse(raw_items)

        assert len(results) == 2
        for result in results:
            assert isinstance(result, DiscoveredSource)
            assert result.source_type == SourceType.ARXIV
            assert result.domains == []
            assert result.score == 1

        assert results[0].url == "https://arxiv.org/abs/2403.12345"
        assert results[0].title == "Autonomous Trading Agents Using LLMs"
        assert results[0].summary == (
            "We propose a novel multi-agent framework for financial trading."
        )
        assert results[1].url == "https://arxiv.org/abs/2403.67890"
        assert results[1].title == "Risk Management with Reinforcement Learning"
