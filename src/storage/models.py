"""Pydantic data models for the YGN-FINANCE research pipeline.

Defines the core domain models: SourceType, Domain, DiscoveredSource, and NotebookConfig.
All other modules depend on these models.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from enum import StrEnum

from pydantic import BaseModel, Field


class SourceType(StrEnum):
    """Supported content source types."""

    ARXIV = "arxiv"
    GITHUB = "github"
    HUGGINGFACE = "hf"
    YOUTUBE = "youtube"
    TWITTER = "twitter"
    RSS = "rss"


class Domain(StrEnum):
    """Finance domain categories for source classification."""

    TRADING = "trading"
    RISK = "risk"
    COMPLIANCE = "compliance"
    ADVISORY = "advisory"
    INSURANCE = "insurance"
    CREDIT = "credit"
    DEFI = "defi"
    PAYMENTS = "payments"
    DATA = "data"


def _generate_short_id() -> str:
    """Generate a 12-character hex ID from a UUID4."""
    return uuid.uuid4().hex[:12]


def _utcnow() -> datetime:
    """Return current UTC time (naive, for storage consistency)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class DiscoveredSource(BaseModel):
    """A research source discovered by the scraping pipeline."""

    id: str = Field(default_factory=_generate_short_id)
    url: str
    title: str
    summary: str | None = None
    domains: list[Domain]
    score: int = Field(ge=1, le=10)
    source_type: SourceType
    discovered_at: datetime = Field(default_factory=_utcnow)
    pushed_to_nlm: bool = False
    notebook_ids: list[str] = Field(default_factory=list)

    @property
    def domains_json(self) -> str:
        """Return a JSON string of domain values."""
        return json.dumps([d.value for d in self.domains])


class NotebookConfig(BaseModel):
    """Configuration mapping domains to a NotebookLM notebook."""

    name: str
    domains: list[Domain]
    notebook_id: str | None = None
