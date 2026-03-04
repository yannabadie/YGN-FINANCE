"""Tests for SQLite database layer (Database class)."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest

from src.storage.database import Database
from src.storage.models import DiscoveredSource, Domain, SourceType


def _make_source(
    url: str = "https://arxiv.org/abs/2401.00001",
    title: str = "Finance Paper",
    summary: str | None = "A summary",
    domains: list[Domain] | None = None,
    score: int = 7,
    source_type: SourceType = SourceType.ARXIV,
    pushed_to_nlm: bool = False,
    notebook_ids: list[str] | None = None,
) -> DiscoveredSource:
    """Helper factory for creating DiscoveredSource instances."""
    return DiscoveredSource(
        url=url,
        title=title,
        summary=summary,
        domains=domains or [Domain.TRADING, Domain.RISK],
        score=score,
        source_type=source_type,
        pushed_to_nlm=pushed_to_nlm,
        notebook_ids=notebook_ids or [],
    )


@pytest.fixture
def db(tmp_path: Path) -> Database:
    """Create and initialize a Database instance in a temp directory."""
    database = Database(tmp_path / "sub" / "test.db")
    database.initialize()
    return database


class TestDatabase:
    """Tests for the Database class."""

    def test_initialize_creates_table(self, tmp_path: Path):
        """initialize() creates parent dirs and the sources table."""
        db_path = tmp_path / "nested" / "dir" / "test.db"
        database = Database(db_path)
        database.initialize()

        # Parent directories should exist
        assert db_path.parent.exists()

        # The sources table should exist with expected columns
        conn = sqlite3.connect(str(db_path))
        cursor = conn.execute("PRAGMA table_info(sources)")
        columns = {row[1] for row in cursor.fetchall()}
        conn.close()

        expected_columns = {
            "id",
            "url",
            "title",
            "summary",
            "domains",
            "score",
            "source_type",
            "discovered_at",
            "pushed_to_nlm",
            "notebook_ids",
            "created_at",
        }
        assert columns == expected_columns

    def test_insert_and_get_source(self, db: Database):
        """insert_source stores a source; get_source_by_url retrieves it."""
        source = _make_source()
        inserted = db.insert_source(source)
        assert inserted is True

        fetched = db.get_source_by_url(source.url)
        assert fetched is not None
        assert fetched.id == source.id
        assert fetched.url == source.url
        assert fetched.title == source.title
        assert fetched.summary == source.summary
        assert fetched.domains == source.domains
        assert fetched.score == source.score
        assert fetched.source_type == source.source_type
        assert fetched.pushed_to_nlm == source.pushed_to_nlm
        assert fetched.notebook_ids == source.notebook_ids

    def test_insert_duplicate_url_ignored(self, db: Database):
        """Inserting a source with the same URL twice returns False the second time."""
        source1 = _make_source(url="https://example.com/dup")
        source2 = _make_source(url="https://example.com/dup", title="Different Title")

        assert db.insert_source(source1) is True
        assert db.insert_source(source2) is False

        # The original should remain unchanged
        fetched = db.get_source_by_url("https://example.com/dup")
        assert fetched is not None
        assert fetched.title == "Finance Paper"

    def test_get_unpushed_sources(self, db: Database):
        """get_unpushed_sources returns sources with score >= min_score, ordered DESC."""
        for i, score in enumerate(range(3, 8)):  # scores 3, 4, 5, 6, 7
            source = _make_source(
                url=f"https://example.com/{i}",
                title=f"Paper {score}",
                score=score,
            )
            db.insert_source(source)

        results = db.get_unpushed_sources(min_score=6)
        assert len(results) == 2
        # Should be ordered by score DESC (7 first, then 6)
        assert results[0].score == 7
        assert results[1].score == 6

    def test_mark_pushed(self, db: Database):
        """mark_pushed sets pushed_to_nlm=1 and stores notebook_ids."""
        source = _make_source(url="https://example.com/push-test")
        db.insert_source(source)

        db.mark_pushed("https://example.com/push-test", ["nb-001", "nb-002"])

        fetched = db.get_source_by_url("https://example.com/push-test")
        assert fetched is not None
        assert fetched.pushed_to_nlm is True
        assert fetched.notebook_ids == ["nb-001", "nb-002"]

        # Calling mark_pushed again should merge notebook_ids
        db.mark_pushed("https://example.com/push-test", ["nb-002", "nb-003"])
        fetched2 = db.get_source_by_url("https://example.com/push-test")
        assert fetched2 is not None
        assert sorted(fetched2.notebook_ids) == ["nb-001", "nb-002", "nb-003"]

    def test_url_exists(self, db: Database):
        """url_exists returns True if URL is in DB, False otherwise."""
        assert db.url_exists("https://example.com/nope") is False

        source = _make_source(url="https://example.com/yes")
        db.insert_source(source)

        assert db.url_exists("https://example.com/yes") is True
        assert db.url_exists("https://example.com/nope") is False
