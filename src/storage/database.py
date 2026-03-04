"""SQLite database layer for persisting discovered sources.

Provides deduplication via UNIQUE constraint on URL, push tracking for
NotebookLM integration, and score-based filtering for unpushed sources.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path

from src.storage.models import DiscoveredSource, Domain, SourceType


class Database:
    """SQLite storage backend for DiscoveredSource records."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._conn: sqlite3.Connection | None = None

    def initialize(self) -> None:
        """Create parent directories, connect to SQLite, and create the sources table."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.path))
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sources (
                id              TEXT PRIMARY KEY,
                url             TEXT UNIQUE NOT NULL,
                title           TEXT NOT NULL,
                summary         TEXT,
                domains         TEXT NOT NULL,
                score           INTEGER NOT NULL,
                source_type     TEXT NOT NULL,
                discovered_at   TEXT NOT NULL,
                pushed_to_nlm   INTEGER DEFAULT 0,
                notebook_ids    TEXT DEFAULT '[]',
                created_at      TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        self._conn.commit()

    @property
    def conn(self) -> sqlite3.Connection:
        """Return the active connection, raising RuntimeError if not initialized."""
        if self._conn is None:
            raise RuntimeError("Database not initialized. Call initialize() first.")
        return self._conn

    def insert_source(self, source: DiscoveredSource) -> bool:
        """Insert a source using INSERT OR IGNORE. Returns True if a row was inserted."""
        cursor = self.conn.execute(
            """
            INSERT OR IGNORE INTO sources
                (id, url, title, summary, domains, score, source_type,
                 discovered_at, pushed_to_nlm, notebook_ids)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                source.id,
                source.url,
                source.title,
                source.summary,
                source.domains_json,
                source.score,
                source.source_type.value,
                source.discovered_at.isoformat(),
                int(source.pushed_to_nlm),
                json.dumps(source.notebook_ids),
            ),
        )
        self.conn.commit()
        return cursor.rowcount > 0

    def url_exists(self, url: str) -> bool:
        """Check whether a URL already exists in the sources table."""
        cursor = self.conn.execute(
            "SELECT 1 FROM sources WHERE url = ? LIMIT 1", (url,)
        )
        return cursor.fetchone() is not None

    def get_source_by_url(self, url: str) -> DiscoveredSource | None:
        """Fetch a source by URL and convert it to a DiscoveredSource model."""
        cursor = self.conn.execute(
            """
            SELECT id, url, title, summary, domains, score, source_type,
                   discovered_at, pushed_to_nlm, notebook_ids
            FROM sources WHERE url = ?
            """,
            (url,),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return self._row_to_source(row)

    def get_unpushed_sources(self, min_score: int) -> list[DiscoveredSource]:
        """Return unpushed sources with score >= min_score, ordered by score DESC."""
        cursor = self.conn.execute(
            """
            SELECT id, url, title, summary, domains, score, source_type,
                   discovered_at, pushed_to_nlm, notebook_ids
            FROM sources
            WHERE pushed_to_nlm = 0 AND score >= ?
            ORDER BY score DESC
            """,
            (min_score,),
        )
        return [self._row_to_source(row) for row in cursor.fetchall()]

    def mark_pushed(self, url: str, notebook_ids: list[str]) -> None:
        """Mark a source as pushed and merge notebook_ids with existing ones."""
        # Fetch existing notebook_ids to merge
        cursor = self.conn.execute(
            "SELECT notebook_ids FROM sources WHERE url = ?", (url,)
        )
        row = cursor.fetchone()
        if row is None:
            return

        existing: list[str] = json.loads(row[0])
        merged = sorted(set(existing) | set(notebook_ids))

        self.conn.execute(
            """
            UPDATE sources
            SET pushed_to_nlm = 1, notebook_ids = ?
            WHERE url = ?
            """,
            (json.dumps(merged), url),
        )
        self.conn.commit()

    @staticmethod
    def _row_to_source(row: tuple) -> DiscoveredSource:
        """Convert a database row tuple to a DiscoveredSource model."""
        (
            id_,
            url,
            title,
            summary,
            domains_json,
            score,
            source_type,
            discovered_at,
            pushed_to_nlm,
            notebook_ids_json,
        ) = row

        return DiscoveredSource(
            id=id_,
            url=url,
            title=title,
            summary=summary,
            domains=[Domain(d) for d in json.loads(domains_json)],
            score=score,
            source_type=SourceType(source_type),
            discovered_at=datetime.fromisoformat(discovered_at),
            pushed_to_nlm=bool(pushed_to_nlm),
            notebook_ids=json.loads(notebook_ids_json),
        )
