"""Tests for PipelineOrchestrator (classify -> score -> push flow)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.analyzers.classifier import DomainClassifier
from src.analyzers.scorer import RelevanceScorer
from src.pipeline.orchestrator import PipelineOrchestrator
from src.storage.database import Database
from src.storage.models import DiscoveredSource, Domain, NotebookConfig, SourceType


def _make_mock_scraper(sources: list[DiscoveredSource]) -> AsyncMock:
    """Create a mock scraper that returns the given sources from run()."""
    scraper = AsyncMock()
    scraper.name = "mock"
    scraper.run.return_value = sources
    return scraper


def _make_source(
    url: str = "https://arxiv.org/abs/2401.99999",
    title: str = "AI Trading Agent",
    summary: str = "Autonomous trading with AI",
    domains: list[Domain] | None = None,
    score: int = 8,
    source_type: SourceType = SourceType.ARXIV,
) -> DiscoveredSource:
    """Helper factory for DiscoveredSource instances."""
    return DiscoveredSource(
        url=url,
        title=title,
        summary=summary,
        domains=domains or [Domain.TRADING],
        score=score,
        source_type=source_type,
    )


@pytest.fixture
def db(tmp_path: Path) -> Database:
    """Create and initialize a Database instance in a temp directory."""
    database = Database(tmp_path / "test.db")
    database.initialize()
    return database


async def test_orchestrator_processes_new_sources(db: Database, tmp_path: Path):
    """run_once() picks up new sources, classifies, scores, and inserts them."""
    # Arrange: mock scraper returning 1 source
    raw_source = _make_source(
        title="AI Trading Agent",
        summary="Autonomous trading with AI",
    )
    scraper = _make_mock_scraper([raw_source])

    # Classifier with trading keywords
    classifier = DomainClassifier({"trading": ["trading", "market making"]})

    # Scorer with keywords that will match
    scorer = RelevanceScorer(keywords=["trading", "AI"])

    # NLM client as AsyncMock
    nlm_client = AsyncMock()
    nlm_client.get_or_create_notebook.return_value = "nb-trading-001"

    # Notebook configs: trading and meta notebooks
    notebook_configs = [
        NotebookConfig(name="YGN-Trading", domains=[Domain.TRADING]),
        NotebookConfig(name="YGN-Meta", domains=[d for d in Domain]),
    ]

    orchestrator = PipelineOrchestrator(
        scrapers=[scraper],
        classifier=classifier,
        scorer=scorer,
        db=db,
        nlm_client=nlm_client,
        notebook_configs=notebook_configs,
        push_threshold=6,
        meta_threshold=8,
    )

    # Act
    stats = await orchestrator.run_once()

    # Assert
    assert stats["scraped"] == 1
    assert stats["new"] == 1


async def test_orchestrator_skips_duplicates(db: Database, tmp_path: Path):
    """run_once() skips sources whose URL is already in the database."""
    # Arrange: pre-insert a source in DB
    existing = _make_source(
        url="https://arxiv.org/abs/2401.99999",
        title="AI Trading Agent",
        summary="Autonomous trading with AI",
    )
    db.insert_source(existing)

    # Mock scraper returns same URL
    raw_source = _make_source(
        url="https://arxiv.org/abs/2401.99999",
        title="AI Trading Agent",
        summary="Autonomous trading with AI",
    )
    scraper = _make_mock_scraper([raw_source])

    classifier = DomainClassifier({"trading": ["trading"]})
    scorer = RelevanceScorer(keywords=["trading"])
    nlm_client = AsyncMock()

    notebook_configs = [
        NotebookConfig(name="YGN-Trading", domains=[Domain.TRADING]),
    ]

    orchestrator = PipelineOrchestrator(
        scrapers=[scraper],
        classifier=classifier,
        scorer=scorer,
        db=db,
        nlm_client=nlm_client,
        notebook_configs=notebook_configs,
    )

    # Act
    stats = await orchestrator.run_once()

    # Assert: source was scraped but not new (duplicate)
    assert stats["scraped"] == 1
    assert stats["new"] == 0
