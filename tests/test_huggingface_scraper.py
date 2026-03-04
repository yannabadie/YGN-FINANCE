"""Tests for HuggingFaceScraper."""

from __future__ import annotations

import pytest

from src.scrapers.huggingface_scraper import HuggingFaceScraper
from src.storage.models import DiscoveredSource, SourceType


class TestHuggingFaceScraper:
    """Tests for the HuggingFace model search scraper."""

    async def test_hf_parse(self):
        """parse() converts raw HF API data into DiscoveredSource with source_type=HUGGINGFACE."""
        config = {
            "search_queries": ["finbert"],
        }
        scraper = HuggingFaceScraper(config=config)

        raw_items = [
            {
                "modelId": "ProsusAI/finbert",
                "url": "https://huggingface.co/ProsusAI/finbert",
                "description": "text-classification",
                "downloads": 5000000,
                "created_at": "2020-03-11T16:23:00.000Z",
            },
        ]

        results = await scraper.parse(raw_items)

        assert len(results) == 1
        source = results[0]
        assert isinstance(source, DiscoveredSource)
        assert source.source_type == SourceType.HUGGINGFACE
        assert "finbert" in source.title.lower()
        assert source.url == "https://huggingface.co/ProsusAI/finbert"
        assert source.domains == []
        assert source.score == 1

    def test_hf_scraper_name(self):
        """HuggingFaceScraper.name is 'huggingface'."""
        scraper = HuggingFaceScraper(config={})
        assert scraper.name == "huggingface"
