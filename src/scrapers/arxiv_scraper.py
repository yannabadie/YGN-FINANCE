"""arXiv scraper for the YGN-FINANCE research pipeline.

Searches arXiv for papers matching configured categories and keywords,
using the ``arxiv`` Python library with ``asyncio.to_thread()`` for
non-blocking I/O.
"""

from __future__ import annotations

import asyncio
from datetime import datetime

import arxiv

from src.scrapers.base import BaseScraper
from src.storage.models import DiscoveredSource, SourceType


class ArxivScraper(BaseScraper):
    """Scraper that fetches recent papers from arXiv.

    Config keys
    -----------
    categories : list[str]
        arXiv category codes to search (e.g. ``"cs.AI"``, ``"q-fin.TR"``).
    keywords : list[str]
        Free-text search terms combined with OR.
    max_results : int
        Maximum number of results to return per query.
    """

    name: str = "arxiv"

    async def fetch(self) -> list[dict]:
        """Build a query from config categories + keywords and search arXiv.

        Uses ``asyncio.to_thread`` to run the synchronous ``arxiv`` library
        search without blocking the event loop.

        Returns
        -------
        list[dict]
            Raw paper data with keys: title, summary, url, categories, published.
        """
        categories: list[str] = self.config.get("categories", [])
        keywords: list[str] = self.config.get("keywords", [])
        max_results: int = self.config.get("max_results", 50)

        # Build query: combine categories (cat:X OR cat:Y) AND keywords (kw1 OR kw2)
        query_parts: list[str] = []

        if categories:
            cat_query = " OR ".join(f"cat:{cat}" for cat in categories)
            query_parts.append(f"({cat_query})")

        if keywords:
            kw_query = " OR ".join(f'"{kw}"' for kw in keywords)
            query_parts.append(f"({kw_query})")

        query = " AND ".join(query_parts) if query_parts else "all"

        search = arxiv.Search(
            query=query,
            max_results=max_results,
            sort_by=arxiv.SortCriterion.SubmittedDate,
            sort_order=arxiv.SortOrder.Descending,
        )

        client = arxiv.Client()

        # Run synchronous arxiv search in a thread to avoid blocking
        results = await asyncio.to_thread(list, client.results(search))

        return [
            {
                "title": result.title,
                "summary": result.summary,
                "url": result.entry_id,
                "categories": result.categories,
                "published": result.published.isoformat() if result.published else None,
            }
            for result in results
        ]

    async def parse(self, raw_items: list[dict]) -> list[DiscoveredSource]:
        """Convert raw arXiv paper dicts into DiscoveredSource models.

        Sets ``source_type=ARXIV``, ``domains=[]``, and ``score=1``.
        Domain classification and scoring are performed by downstream analyzers.

        Parameters
        ----------
        raw_items:
            List of dicts from :meth:`fetch`.

        Returns
        -------
        list[DiscoveredSource]
            Validated source models ready for analysis.
        """
        return [
            DiscoveredSource(
                url=item["url"],
                title=item["title"],
                summary=item.get("summary"),
                domains=[],
                score=1,
                source_type=SourceType.ARXIV,
            )
            for item in raw_items
        ]
