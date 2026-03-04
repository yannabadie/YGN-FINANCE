"""Tests for GitHubScraper."""

from __future__ import annotations

from src.scrapers.github_scraper import GitHubScraper
from src.storage.models import DiscoveredSource, SourceType


class TestGitHubScraper:
    """Tests for the GitHub repository search scraper."""

    async def test_github_parse(self):
        """parse() converts raw GitHub API data into DiscoveredSource with source_type=GITHUB."""
        config = {
            "search_queries": ["finrl"],
            "min_stars": 50,
        }
        scraper = GitHubScraper(config=config)

        raw_items = [
            {
                "full_name": "AI4Finance-Foundation/FinRL",
                "html_url": "https://github.com/AI4Finance-Foundation/FinRL",
                "description": "FinRL: Financial Reinforcement Learning.",
                "stargazers_count": 9500,
                "language": "Python",
                "created_at": "2020-08-18T13:29:03Z",
            },
        ]

        results = await scraper.parse(raw_items)

        assert len(results) == 1
        source = results[0]
        assert isinstance(source, DiscoveredSource)
        assert source.source_type == SourceType.GITHUB
        assert source.title == "AI4Finance-Foundation/FinRL"
        assert source.url == "https://github.com/AI4Finance-Foundation/FinRL"
        assert source.summary == "FinRL: Financial Reinforcement Learning."
        assert source.domains == []
        assert source.score == 1

    def test_github_scraper_name(self):
        """GitHubScraper.name is 'github'."""
        scraper = GitHubScraper(config={})
        assert scraper.name == "github"
