"""HuggingFace model scraper for discovering ML models relevant to finance.

Queries the HuggingFace API (https://huggingface.co/api/models) for models
matching configured search queries, sorted by download count.
"""

from __future__ import annotations

import httpx

from src.scrapers.base import BaseScraper
from src.storage.models import DiscoveredSource, SourceType

HF_API_URL = "https://huggingface.co/api/models"


class HuggingFaceScraper(BaseScraper):
    """Scraper that discovers ML models on HuggingFace Hub.

    Config keys:
        search_queries (list[str]): List of search terms to query the HF API.
    """

    name: str = "huggingface"

    async def fetch(self) -> list[dict]:
        """Fetch models from the HuggingFace API for each configured search query.

        For each query, calls the HF models API with ``search=query``,
        ``sort=downloads``, and ``limit=20``.  Results are deduplicated by
        ``modelId`` across all queries.

        Returns:
            A list of dicts with keys: modelId, url, description, downloads, created_at.
        """
        seen: set[str] = set()
        items: list[dict] = []

        queries: list[str] = self.config.get("search_queries", [])

        async with httpx.AsyncClient() as client:
            for query in queries:
                params = {
                    "search": query,
                    "sort": "downloads",
                    "limit": 20,
                }
                resp = await client.get(HF_API_URL, params=params)
                resp.raise_for_status()

                for model in resp.json():
                    model_id: str = model.get("modelId", model.get("id", ""))
                    if model_id and model_id not in seen:
                        seen.add(model_id)
                        items.append(
                            {
                                "modelId": model_id,
                                "url": f"https://huggingface.co/{model_id}",
                                "description": model.get("pipeline_tag", ""),
                                "downloads": model.get("downloads", 0),
                                "created_at": model.get("createdAt", ""),
                            }
                        )

        return items

    async def parse(self, raw_items: list[dict]) -> list[DiscoveredSource]:
        """Convert raw HuggingFace model data into DiscoveredSource instances.

        Each item is assigned ``source_type=HUGGINGFACE``, ``domains=[]``, and
        ``score=1`` (domain classification and scoring happen downstream).

        Args:
            raw_items: Dicts produced by :meth:`fetch`.

        Returns:
            A list of validated DiscoveredSource models.
        """
        return [
            DiscoveredSource(
                url=item["url"],
                title=item["modelId"],
                summary=item.get("description"),
                source_type=SourceType.HUGGINGFACE,
                domains=[],
                score=1,
            )
            for item in raw_items
        ]
