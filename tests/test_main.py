"""Tests for the main entry point and scraper builder."""

from __future__ import annotations

from src.main import SCRAPER_MAP, build_scrapers
from src.scrapers.arxiv_scraper import ArxivScraper
from src.scrapers.github_scraper import GitHubScraper
from src.scrapers.huggingface_scraper import HuggingFaceScraper
from src.scrapers.rss_scraper import RssScraper


def test_scraper_map_contains_all_entries():
    """SCRAPER_MAP should map names to all four scraper classes."""
    assert SCRAPER_MAP["arxiv"] is ArxivScraper
    assert SCRAPER_MAP["github"] is GitHubScraper
    assert SCRAPER_MAP["huggingface"] is HuggingFaceScraper
    assert SCRAPER_MAP["rss"] is RssScraper


def test_build_scrapers():
    """build_scrapers returns only enabled scrapers that exist in SCRAPER_MAP."""
    config_scrapers = {
        "arxiv": {
            "enabled": True,
            "categories": ["cs.AI"],
            "keywords": ["trading"],
            "max_results": 10,
        },
        "rss": {
            "enabled": True,
            "feeds": [{"url": "https://example.com/feed", "name": "test"}],
        },
        "github": {
            "enabled": True,
            "search_queries": ["fintech"],
            "min_stars": 5,
        },
        "huggingface": {
            "enabled": True,
            "search_queries": ["financial"],
        },
        "twitter": {
            "enabled": False,
            "accounts": [],
        },
    }

    scrapers = build_scrapers(config_scrapers)
    names = {s.name for s in scrapers}

    assert "arxiv" in names
    assert "rss" in names
    assert "github" in names
    assert "huggingface" in names
    assert "twitter" not in names
    assert len(scrapers) == 4


def test_build_scrapers_only_filter():
    """build_scrapers with only= returns just the matching scraper."""
    config_scrapers = {
        "arxiv": {"enabled": True, "keywords": []},
        "rss": {"enabled": True, "feeds": []},
    }

    scrapers = build_scrapers(config_scrapers, only="arxiv")
    assert len(scrapers) == 1
    assert scrapers[0].name == "arxiv"


def test_build_scrapers_skips_unknown():
    """build_scrapers silently skips scraper names not in SCRAPER_MAP."""
    config_scrapers = {
        "arxiv": {"enabled": True, "keywords": []},
        "some_unknown_scraper": {"enabled": True},
    }

    scrapers = build_scrapers(config_scrapers)
    assert len(scrapers) == 1
    assert scrapers[0].name == "arxiv"
