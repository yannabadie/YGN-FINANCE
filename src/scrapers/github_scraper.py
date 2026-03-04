"""GitHub repository search scraper.

Searches the GitHub REST API for repositories matching configured queries
and converts results into DiscoveredSource models.
"""

from __future__ import annotations

import httpx

from src.scrapers.base import BaseScraper
from src.storage.models import DiscoveredSource, SourceType


class GitHubScraper(BaseScraper):
    """Scraper that discovers GitHub repositories via the search API.

    Config keys:
        search_queries (list[str]): Keywords to search for (e.g. ["finrl", "quant trading"]).
        min_stars (int): Minimum star count filter (default 50).
    """

    name = "github"

    async def fetch(self) -> list[dict]:
        """Search GitHub for repositories matching each configured query.

        Calls ``https://api.github.com/search/repositories`` for every query in
        ``config["search_queries"]``, deduplicates results by ``html_url``, and
        returns the raw repository dicts.
        """
        queries: list[str] = self.config.get("search_queries", [])
        min_stars: int = self.config.get("min_stars", 50)

        seen_urls: set[str] = set()
        results: list[dict] = []

        async with httpx.AsyncClient() as client:
            for query in queries:
                params = {
                    "q": f"{query} stars:>={min_stars}",
                    "sort": "updated",
                    "per_page": 20,
                }
                response = await client.get(
                    "https://api.github.com/search/repositories",
                    params=params,
                )
                response.raise_for_status()

                data = response.json()
                for item in data.get("items", []):
                    url = item.get("html_url", "")
                    if url and url not in seen_urls:
                        seen_urls.add(url)
                        results.append(item)

        return results

    async def parse(self, raw_items: list[dict]) -> list[DiscoveredSource]:
        """Convert raw GitHub API repository dicts into DiscoveredSource models.

        Mapping:
            - source_type = GITHUB
            - title = full_name
            - url = html_url
            - summary = description
            - domains = [] (to be classified downstream)
            - score = 1 (to be scored downstream)
        """
        sources: list[DiscoveredSource] = []
        for item in raw_items:
            sources.append(
                DiscoveredSource(
                    source_type=SourceType.GITHUB,
                    title=item["full_name"],
                    url=item["html_url"],
                    summary=item.get("description"),
                    domains=[],
                    score=1,
                )
            )
        return sources
