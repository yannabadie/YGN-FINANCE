"""Abstract base class for all scrapers in the YGN-FINANCE pipeline.

Every concrete scraper (RSS, arXiv, GitHub, etc.) inherits from BaseScraper
and implements fetch() and parse().
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from src.storage.models import DiscoveredSource


class BaseScraper(ABC):
    """Abstract base scraper that defines the fetch-then-parse contract.

    Subclasses must set a ``name`` class attribute and implement both
    :meth:`fetch` and :meth:`parse`.
    """

    name: str = ""

    def __init__(self, config: dict) -> None:
        self.config = config

    async def run(self) -> list[DiscoveredSource]:
        """Execute the scraper: fetch raw items then parse them into sources."""
        raw_items = await self.fetch()
        return await self.parse(raw_items)

    @abstractmethod
    async def fetch(self) -> list[dict]:
        """Fetch raw data from the external source."""
        ...

    @abstractmethod
    async def parse(self, raw_items: list[dict]) -> list[DiscoveredSource]:
        """Transform raw items into validated DiscoveredSource models."""
        ...
