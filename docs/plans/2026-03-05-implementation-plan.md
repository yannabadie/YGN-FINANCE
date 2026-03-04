# YGN-FINANCE Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build an automated research pipeline that scrapes finance+AI sources, classifies and scores findings, and pushes them to domain-specific Google NotebookLM notebooks.

**Architecture:** Async Python pipeline with 3 layers: Scrapers (fetch data from arXiv, GitHub, HF, RSS, YouTube) → Analyzers (classify by finance domain, score relevance) → NotebookLM Pusher (multi-notebook strategy via notebooklm-py). SQLite for deduplication. APScheduler for continuous runs.

**Tech Stack:** Python 3.11+, notebooklm-py, httpx, APScheduler, pydantic, feedparser, arxiv, rich, pyyaml, sqlite3

---

## Task 1: Pydantic Data Models

**Files:**
- Create: `src/storage/models.py`
- Test: `tests/test_models.py`

**Step 1: Write the failing test**

```python
# tests/test_models.py
import json
from datetime import datetime

from src.storage.models import DiscoveredSource, NotebookConfig, SourceType, Domain


def test_source_type_enum():
    assert SourceType.ARXIV == "arxiv"
    assert SourceType.GITHUB == "github"
    assert SourceType.RSS == "rss"


def test_domain_enum():
    assert Domain.TRADING == "trading"
    assert Domain.RISK == "risk"
    assert Domain.DEFI == "defi"


def test_discovered_source_creation():
    source = DiscoveredSource(
        url="https://arxiv.org/abs/2403.12345",
        title="AI Trading Agent",
        summary="An autonomous trading agent using LLMs",
        domains=[Domain.TRADING, Domain.DATA],
        score=7,
        source_type=SourceType.ARXIV,
    )
    assert source.url == "https://arxiv.org/abs/2403.12345"
    assert source.score == 7
    assert Domain.TRADING in source.domains
    assert source.pushed_to_nlm is False
    assert source.id is not None  # auto-generated UUID
    assert isinstance(source.discovered_at, datetime)


def test_discovered_source_domains_json():
    source = DiscoveredSource(
        url="https://example.com",
        title="Test",
        domains=[Domain.RISK, Domain.COMPLIANCE],
        score=5,
        source_type=SourceType.RSS,
    )
    domains_json = source.domains_json
    assert json.loads(domains_json) == ["risk", "compliance"]


def test_notebook_config():
    config = NotebookConfig(
        name="YGN-FINANCE-TRADING",
        domains=[Domain.TRADING],
        notebook_id=None,
    )
    assert config.name == "YGN-FINANCE-TRADING"
    assert config.notebook_id is None


def test_source_score_validation():
    from pydantic import ValidationError
    import pytest

    with pytest.raises(ValidationError):
        DiscoveredSource(
            url="https://example.com",
            title="Test",
            domains=[Domain.TRADING],
            score=11,  # > 10
            source_type=SourceType.ARXIV,
        )

    with pytest.raises(ValidationError):
        DiscoveredSource(
            url="https://example.com",
            title="Test",
            domains=[Domain.TRADING],
            score=0,  # < 1
            source_type=SourceType.ARXIV,
        )
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_models.py -v`
Expected: FAIL — cannot import `src.storage.models`

**Step 3: Write minimal implementation**

```python
# src/storage/models.py
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from enum import StrEnum

from pydantic import BaseModel, Field, field_validator


class SourceType(StrEnum):
    ARXIV = "arxiv"
    GITHUB = "github"
    HUGGINGFACE = "hf"
    YOUTUBE = "youtube"
    TWITTER = "twitter"
    RSS = "rss"


class Domain(StrEnum):
    TRADING = "trading"
    RISK = "risk"
    COMPLIANCE = "compliance"
    ADVISORY = "advisory"
    INSURANCE = "insurance"
    CREDIT = "credit"
    DEFI = "defi"
    PAYMENTS = "payments"
    DATA = "data"


class DiscoveredSource(BaseModel):
    id: str = Field(default_factory=lambda: uuid.uuid4().hex[:12])
    url: str
    title: str
    summary: str | None = None
    domains: list[Domain]
    score: int = Field(ge=1, le=10)
    source_type: SourceType
    discovered_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    pushed_to_nlm: bool = False
    notebook_ids: list[str] = Field(default_factory=list)

    @property
    def domains_json(self) -> str:
        return json.dumps([d.value for d in self.domains])

    @field_validator("score")
    @classmethod
    def validate_score(cls, v: int) -> int:
        if not 1 <= v <= 10:
            raise ValueError("Score must be between 1 and 10")
        return v


class NotebookConfig(BaseModel):
    name: str
    domains: list[Domain]
    notebook_id: str | None = None
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_models.py -v`
Expected: All 6 tests PASS

**Step 5: Commit**

```bash
git add src/storage/models.py tests/test_models.py
git commit -m "feat: add Pydantic data models (DiscoveredSource, NotebookConfig, enums)"
```

---

## Task 2: Configuration Loader

**Files:**
- Create: `src/config.py`
- Test: `tests/test_config.py`
- Read: `config/sources.yaml`

**Step 1: Write the failing test**

```python
# tests/test_config.py
from pathlib import Path

from src.config import AppConfig, load_config


def test_load_config_from_yaml():
    config = load_config(Path("config/sources.yaml"))
    assert config.scoring.push_threshold == 6
    assert config.scoring.meta_threshold == 8
    assert config.scoring.recency_bonus_days == 30


def test_config_notebooks():
    config = load_config(Path("config/sources.yaml"))
    assert "trading" in config.notebooks
    assert config.notebooks["trading"].name == "YGN-FINANCE-TRADING"
    assert config.notebooks["meta"].name == "YGN-FINANCE-META"


def test_config_scrapers():
    config = load_config(Path("config/sources.yaml"))
    assert config.scrapers["arxiv"]["enabled"] is True
    assert config.scrapers["arxiv"]["interval_hours"] == 6
    assert "cs.AI" in config.scrapers["arxiv"]["categories"]


def test_config_domains():
    config = load_config(Path("config/sources.yaml"))
    assert "trading" in config.domains
    assert "trading" in config.domains["trading"]["keywords"]


def test_config_rotation():
    config = load_config(Path("config/sources.yaml"))
    assert config.rotation.max_sources == 50
    assert config.rotation.strategy == "oldest_lowest_score"
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_config.py -v`
Expected: FAIL — cannot import `src.config`

**Step 3: Write minimal implementation**

```python
# src/config.py
from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, Field

from src.storage.models import Domain, NotebookConfig


class ScoringConfig(BaseModel):
    push_threshold: int = 6
    meta_threshold: int = 8
    recency_bonus_days: int = 30


class RotationConfig(BaseModel):
    max_sources: int = Field(alias="max_sources_per_notebook", default=50)
    strategy: str = "oldest_lowest_score"


class AppConfig(BaseModel):
    scoring: ScoringConfig
    notebooks: dict[str, NotebookConfig]
    rotation: RotationConfig
    scrapers: dict[str, dict]
    domains: dict[str, dict]


def load_config(path: Path) -> AppConfig:
    with open(path) as f:
        raw = yaml.safe_load(f)

    notebooks = {}
    for key, nb_raw in raw.get("notebooks", {}).items():
        notebooks[key] = NotebookConfig(
            name=nb_raw["name"],
            domains=[Domain(d) for d in nb_raw.get("domains", [])],
        )

    return AppConfig(
        scoring=ScoringConfig(**raw.get("scoring", {})),
        notebooks=notebooks,
        rotation=RotationConfig(**raw.get("rotation", {})),
        scrapers=raw.get("scrapers", {}),
        domains=raw.get("domains", {}),
    )
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_config.py -v`
Expected: All 5 tests PASS

**Step 5: Commit**

```bash
git add src/config.py tests/test_config.py
git commit -m "feat: add YAML configuration loader with Pydantic validation"
```

---

## Task 3: SQLite Database Layer

**Files:**
- Create: `src/storage/database.py`
- Test: `tests/test_database.py`

**Step 1: Write the failing test**

```python
# tests/test_database.py
import pytest
from pathlib import Path

from src.storage.database import Database
from src.storage.models import DiscoveredSource, Domain, SourceType


@pytest.fixture
def db(tmp_path):
    db = Database(tmp_path / "test.db")
    db.initialize()
    return db


def test_initialize_creates_table(db):
    # Should not raise
    assert db.path.exists()


def test_insert_and_get_source(db):
    source = DiscoveredSource(
        url="https://arxiv.org/abs/2403.001",
        title="Test Paper",
        summary="A test paper",
        domains=[Domain.TRADING],
        score=7,
        source_type=SourceType.ARXIV,
    )
    db.insert_source(source)
    result = db.get_source_by_url("https://arxiv.org/abs/2403.001")
    assert result is not None
    assert result.title == "Test Paper"
    assert result.score == 7


def test_insert_duplicate_url_ignored(db):
    source = DiscoveredSource(
        url="https://example.com/dup",
        title="First",
        domains=[Domain.RISK],
        score=5,
        source_type=SourceType.RSS,
    )
    db.insert_source(source)
    db.insert_source(source)  # should not raise
    results = db.get_unpushed_sources(min_score=1)
    urls = [r.url for r in results]
    assert urls.count("https://example.com/dup") == 1


def test_get_unpushed_sources(db):
    for i in range(5):
        db.insert_source(DiscoveredSource(
            url=f"https://example.com/{i}",
            title=f"Source {i}",
            domains=[Domain.TRADING],
            score=i + 3,  # scores 3,4,5,6,7
            source_type=SourceType.ARXIV,
        ))
    results = db.get_unpushed_sources(min_score=6)
    assert len(results) == 2  # scores 6 and 7


def test_mark_pushed(db):
    source = DiscoveredSource(
        url="https://example.com/push",
        title="Push Test",
        domains=[Domain.DEFI],
        score=8,
        source_type=SourceType.GITHUB,
    )
    db.insert_source(source)
    db.mark_pushed(source.url, ["notebook-123"])
    result = db.get_source_by_url("https://example.com/push")
    assert result.pushed_to_nlm is True
    assert "notebook-123" in result.notebook_ids


def test_url_exists(db):
    source = DiscoveredSource(
        url="https://example.com/exists",
        title="Exists Test",
        domains=[Domain.DATA],
        score=5,
        source_type=SourceType.RSS,
    )
    assert db.url_exists("https://example.com/exists") is False
    db.insert_source(source)
    assert db.url_exists("https://example.com/exists") is True
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_database.py -v`
Expected: FAIL — cannot import `src.storage.database`

**Step 3: Write minimal implementation**

```python
# src/storage/database.py
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from src.storage.models import DiscoveredSource, Domain, SourceType


class Database:
    def __init__(self, path: Path):
        self.path = path
        self._conn: sqlite3.Connection | None = None

    def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.path))
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS sources (
                id TEXT PRIMARY KEY,
                url TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                summary TEXT,
                domains TEXT NOT NULL,
                score INTEGER NOT NULL,
                source_type TEXT NOT NULL,
                discovered_at TEXT NOT NULL,
                pushed_to_nlm INTEGER DEFAULT 0,
                notebook_ids TEXT DEFAULT '[]',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        self._conn.commit()

    @property
    def conn(self) -> sqlite3.Connection:
        if self._conn is None:
            raise RuntimeError("Database not initialized. Call initialize() first.")
        return self._conn

    def insert_source(self, source: DiscoveredSource) -> bool:
        try:
            self.conn.execute(
                """INSERT OR IGNORE INTO sources
                   (id, url, title, summary, domains, score, source_type, discovered_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    source.id,
                    source.url,
                    source.title,
                    source.summary,
                    source.domains_json,
                    source.score,
                    source.source_type.value,
                    source.discovered_at.isoformat(),
                ),
            )
            self.conn.commit()
            return self.conn.total_changes > 0
        except sqlite3.IntegrityError:
            return False

    def url_exists(self, url: str) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM sources WHERE url = ?", (url,)
        ).fetchone()
        return row is not None

    def get_source_by_url(self, url: str) -> DiscoveredSource | None:
        row = self.conn.execute(
            "SELECT * FROM sources WHERE url = ?", (url,)
        ).fetchone()
        if row is None:
            return None
        return self._row_to_source(row)

    def get_unpushed_sources(self, min_score: int) -> list[DiscoveredSource]:
        rows = self.conn.execute(
            "SELECT * FROM sources WHERE pushed_to_nlm = 0 AND score >= ? ORDER BY score DESC",
            (min_score,),
        ).fetchall()
        return [self._row_to_source(row) for row in rows]

    def mark_pushed(self, url: str, notebook_ids: list[str]):
        existing = self.get_source_by_url(url)
        if existing is None:
            return
        merged = list(set(existing.notebook_ids + notebook_ids))
        self.conn.execute(
            "UPDATE sources SET pushed_to_nlm = 1, notebook_ids = ? WHERE url = ?",
            (json.dumps(merged), url),
        )
        self.conn.commit()

    def _row_to_source(self, row: tuple) -> DiscoveredSource:
        return DiscoveredSource(
            id=row[0],
            url=row[1],
            title=row[2],
            summary=row[3],
            domains=[Domain(d) for d in json.loads(row[4])],
            score=row[5],
            source_type=SourceType(row[6]),
            discovered_at=row[7],
            pushed_to_nlm=bool(row[8]),
            notebook_ids=json.loads(row[9]) if row[9] else [],
        )
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_database.py -v`
Expected: All 6 tests PASS

**Step 5: Commit**

```bash
git add src/storage/database.py tests/test_database.py
git commit -m "feat: add SQLite database layer with deduplication and push tracking"
```

---

## Task 4: BaseScraper Abstract Class

**Files:**
- Create: `src/scrapers/base.py`
- Test: `tests/test_scraper_base.py`

**Step 1: Write the failing test**

```python
# tests/test_scraper_base.py
import pytest
from src.scrapers.base import BaseScraper
from src.storage.models import DiscoveredSource


class MockScraper(BaseScraper):
    name = "mock"

    async def fetch(self) -> list[dict]:
        return [{"url": "https://example.com", "title": "Mock", "raw": "data"}]

    async def parse(self, raw_items: list[dict]) -> list[DiscoveredSource]:
        from src.storage.models import Domain, SourceType
        return [
            DiscoveredSource(
                url=item["url"],
                title=item["title"],
                domains=[Domain.TRADING],
                score=5,
                source_type=SourceType.RSS,
            )
            for item in raw_items
        ]


@pytest.mark.asyncio
async def test_scraper_run():
    scraper = MockScraper(config={})
    results = await scraper.run()
    assert len(results) == 1
    assert results[0].title == "Mock"


def test_scraper_name():
    scraper = MockScraper(config={})
    assert scraper.name == "mock"


def test_base_scraper_is_abstract():
    with pytest.raises(TypeError):
        BaseScraper(config={})
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_scraper_base.py -v`
Expected: FAIL — cannot import `src.scrapers.base`

**Step 3: Write minimal implementation**

```python
# src/scrapers/base.py
from __future__ import annotations

from abc import ABC, abstractmethod

from src.storage.models import DiscoveredSource


class BaseScraper(ABC):
    name: str = ""

    def __init__(self, config: dict):
        self.config = config

    async def run(self) -> list[DiscoveredSource]:
        raw = await self.fetch()
        return await self.parse(raw)

    @abstractmethod
    async def fetch(self) -> list[dict]:
        ...

    @abstractmethod
    async def parse(self, raw_items: list[dict]) -> list[DiscoveredSource]:
        ...
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_scraper_base.py -v`
Expected: All 3 tests PASS

**Step 5: Commit**

```bash
git add src/scrapers/base.py tests/test_scraper_base.py
git commit -m "feat: add BaseScraper abstract class"
```

---

## Task 5: Domain Classifier

**Files:**
- Create: `src/analyzers/classifier.py`
- Test: `tests/test_classifier.py`
- Read: `config/sources.yaml` (domains section)

**Step 1: Write the failing test**

```python
# tests/test_classifier.py
from src.analyzers.classifier import DomainClassifier
from src.storage.models import Domain


def test_classify_trading():
    classifier = DomainClassifier(domain_keywords={
        "trading": ["trading", "market making", "HFT", "algorithmic trading"],
        "risk": ["risk management", "VaR", "stress test"],
    })
    domains = classifier.classify(
        title="Autonomous Algorithmic Trading Agent",
        summary="An LLM-based agent for market making and HFT strategies",
    )
    assert Domain.TRADING in domains
    assert Domain.RISK not in domains


def test_classify_multi_domain():
    classifier = DomainClassifier(domain_keywords={
        "trading": ["trading"],
        "risk": ["risk management"],
        "compliance": ["AML", "KYC"],
    })
    domains = classifier.classify(
        title="AI Risk Management and AML Trading System",
        summary="Combining trading with risk management and AML compliance",
    )
    assert Domain.TRADING in domains
    assert Domain.RISK in domains
    assert Domain.COMPLIANCE in domains


def test_classify_no_match_returns_empty():
    classifier = DomainClassifier(domain_keywords={
        "trading": ["trading"],
    })
    domains = classifier.classify(title="Cooking recipe", summary="How to make pasta")
    assert len(domains) == 0


def test_classify_case_insensitive():
    classifier = DomainClassifier(domain_keywords={
        "defi": ["DeFi", "decentralized finance"],
    })
    domains = classifier.classify(title="defi protocol analysis", summary="")
    assert Domain.DEFI in domains
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_classifier.py -v`
Expected: FAIL — cannot import `src.analyzers.classifier`

**Step 3: Write minimal implementation**

```python
# src/analyzers/classifier.py
from __future__ import annotations

import re

from src.storage.models import Domain


class DomainClassifier:
    def __init__(self, domain_keywords: dict[str, list[str]]):
        self._patterns: dict[str, list[re.Pattern]] = {}
        for domain, keywords in domain_keywords.items():
            self._patterns[domain] = [
                re.compile(re.escape(kw), re.IGNORECASE) for kw in keywords
            ]

    def classify(self, title: str, summary: str | None = None) -> list[Domain]:
        text = f"{title} {summary or ''}".strip()
        matched = []
        for domain_str, patterns in self._patterns.items():
            if any(p.search(text) for p in patterns):
                matched.append(Domain(domain_str))
        return matched
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_classifier.py -v`
Expected: All 4 tests PASS

**Step 5: Commit**

```bash
git add src/analyzers/classifier.py tests/test_classifier.py
git commit -m "feat: add keyword-based domain classifier"
```

---

## Task 6: Relevance Scorer

**Files:**
- Create: `src/analyzers/scorer.py`
- Test: `tests/test_scorer.py`

**Step 1: Write the failing test**

```python
# tests/test_scorer.py
from datetime import datetime, timezone, timedelta

from src.analyzers.scorer import RelevanceScorer


def test_score_high_keyword_match():
    scorer = RelevanceScorer(
        keywords=["autonomous agent", "LLM trading", "AI finance"],
        recency_bonus_days=30,
    )
    score = scorer.score(
        title="Autonomous Agent for LLM Trading in AI Finance",
        summary="This paper presents an autonomous agent for LLM trading",
        discovered_at=datetime.now(timezone.utc),
        engagement=100,
    )
    assert 7 <= score <= 10


def test_score_no_keyword_match():
    scorer = RelevanceScorer(keywords=["autonomous agent"], recency_bonus_days=30)
    score = scorer.score(
        title="Cooking with Python",
        summary="A recipe book",
        discovered_at=datetime.now(timezone.utc),
        engagement=0,
    )
    assert 1 <= score <= 3


def test_score_recency_bonus():
    scorer = RelevanceScorer(keywords=["AI"], recency_bonus_days=30)
    recent = scorer.score(
        title="AI paper",
        summary="",
        discovered_at=datetime.now(timezone.utc),
        engagement=0,
    )
    old = scorer.score(
        title="AI paper",
        summary="",
        discovered_at=datetime.now(timezone.utc) - timedelta(days=90),
        engagement=0,
    )
    assert recent > old


def test_score_clamped_1_to_10():
    scorer = RelevanceScorer(keywords=["a"], recency_bonus_days=30)
    score = scorer.score(title="", summary="", discovered_at=datetime.now(timezone.utc), engagement=0)
    assert 1 <= score <= 10


def test_score_engagement_bonus():
    scorer = RelevanceScorer(keywords=["AI"], recency_bonus_days=30)
    low = scorer.score(title="AI", summary="", discovered_at=datetime.now(timezone.utc), engagement=5)
    high = scorer.score(title="AI", summary="", discovered_at=datetime.now(timezone.utc), engagement=500)
    assert high >= low
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_scorer.py -v`
Expected: FAIL — cannot import `src.analyzers.scorer`

**Step 3: Write minimal implementation**

```python
# src/analyzers/scorer.py
from __future__ import annotations

import math
import re
from datetime import datetime, timezone


class RelevanceScorer:
    def __init__(self, keywords: list[str], recency_bonus_days: int = 30):
        self._patterns = [re.compile(re.escape(kw), re.IGNORECASE) for kw in keywords]
        self._recency_days = recency_bonus_days

    def score(
        self,
        title: str,
        summary: str | None,
        discovered_at: datetime,
        engagement: int = 0,
    ) -> int:
        text = f"{title} {summary or ''}".strip()

        # Keyword score: 0-5 points based on fraction of keywords matched
        matches = sum(1 for p in self._patterns if p.search(text))
        keyword_score = min(5, (matches / max(len(self._patterns), 1)) * 5) if self._patterns else 0

        # Recency score: 0-3 points
        age_days = (datetime.now(timezone.utc) - discovered_at).days
        if age_days <= self._recency_days:
            recency_score = 3.0
        elif age_days <= self._recency_days * 3:
            recency_score = 1.5
        else:
            recency_score = 0.0

        # Engagement score: 0-2 points (log scale)
        engagement_score = min(2.0, math.log1p(engagement) / 3) if engagement > 0 else 0.0

        raw = keyword_score + recency_score + engagement_score
        return max(1, min(10, round(raw)))
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_scorer.py -v`
Expected: All 5 tests PASS

**Step 5: Commit**

```bash
git add src/analyzers/scorer.py tests/test_scorer.py
git commit -m "feat: add relevance scorer with keyword, recency, and engagement factors"
```

---

## Task 7: arXiv Scraper

**Files:**
- Create: `src/scrapers/arxiv_scraper.py`
- Test: `tests/test_arxiv_scraper.py`

**Step 1: Write the failing test**

```python
# tests/test_arxiv_scraper.py
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime

from src.scrapers.arxiv_scraper import ArxivScraper
from src.storage.models import SourceType


def _make_mock_result(title, summary, entry_id, categories, published=None):
    r = MagicMock()
    r.title = title
    r.summary = summary
    r.entry_id = entry_id
    r.categories = categories
    r.published = published or datetime(2026, 3, 1)
    return r


@pytest.mark.asyncio
async def test_arxiv_scraper_parse():
    config = {
        "categories": ["cs.AI"],
        "keywords": ["autonomous agent"],
        "max_results": 10,
    }
    scraper = ArxivScraper(config=config)
    raw = [
        {
            "title": "Autonomous Agent for Trading",
            "summary": "An autonomous agent for finance",
            "url": "https://arxiv.org/abs/2403.001",
            "categories": ["cs.AI"],
            "published": "2026-03-01T00:00:00",
        },
    ]
    sources = await scraper.parse(raw)
    assert len(sources) == 1
    assert sources[0].source_type == SourceType.ARXIV
    assert sources[0].url == "https://arxiv.org/abs/2403.001"


def test_arxiv_scraper_name():
    scraper = ArxivScraper(config={"categories": [], "keywords": [], "max_results": 10})
    assert scraper.name == "arxiv"
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_arxiv_scraper.py -v`
Expected: FAIL — cannot import

**Step 3: Write minimal implementation**

```python
# src/scrapers/arxiv_scraper.py
from __future__ import annotations

import asyncio
from datetime import datetime, timezone

import arxiv

from src.scrapers.base import BaseScraper
from src.storage.models import DiscoveredSource, SourceType


class ArxivScraper(BaseScraper):
    name = "arxiv"

    async def fetch(self) -> list[dict]:
        categories = self.config.get("categories", [])
        keywords = self.config.get("keywords", [])
        max_results = self.config.get("max_results", 50)

        queries = []
        for cat in categories:
            for kw in keywords:
                queries.append(f"cat:{cat} AND all:{kw}")

        if not queries:
            return []

        combined_query = " OR ".join(f"({q})" for q in queries[:5])

        def _search():
            client = arxiv.Client()
            search = arxiv.Search(
                query=combined_query,
                max_results=max_results,
                sort_by=arxiv.SortCriterion.SubmittedDate,
            )
            results = []
            for r in client.results(search):
                results.append({
                    "title": r.title,
                    "summary": r.summary,
                    "url": r.entry_id,
                    "categories": r.categories,
                    "published": r.published.isoformat() if r.published else None,
                })
            return results

        return await asyncio.to_thread(_search)

    async def parse(self, raw_items: list[dict]) -> list[DiscoveredSource]:
        sources = []
        for item in raw_items:
            published = item.get("published")
            discovered = (
                datetime.fromisoformat(published).replace(tzinfo=timezone.utc)
                if published
                else datetime.now(timezone.utc)
            )
            sources.append(
                DiscoveredSource(
                    url=item["url"],
                    title=item["title"],
                    summary=item.get("summary", ""),
                    domains=[],  # classifier fills this later
                    score=1,     # scorer fills this later
                    source_type=SourceType.ARXIV,
                    discovered_at=discovered,
                )
            )
        return sources
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_arxiv_scraper.py -v`
Expected: All 2 tests PASS

**Step 5: Commit**

```bash
git add src/scrapers/arxiv_scraper.py tests/test_arxiv_scraper.py
git commit -m "feat: add arXiv scraper with async search"
```

---

## Task 8: RSS Scraper (Blogs + Podcasts)

**Files:**
- Create: `src/scrapers/rss_scraper.py`
- Test: `tests/test_rss_scraper.py`

**Step 1: Write the failing test**

```python
# tests/test_rss_scraper.py
import pytest
from unittest.mock import patch, MagicMock
from src.scrapers.rss_scraper import RssScraper
from src.storage.models import SourceType


@pytest.mark.asyncio
async def test_rss_parse():
    config = {
        "feeds": [{"url": "https://example.com/feed", "name": "Test"}],
    }
    scraper = RssScraper(config=config)
    raw = [
        {
            "title": "AI in Finance Blog Post",
            "link": "https://example.com/post/1",
            "summary": "A blog post about AI in finance",
            "published": "2026-03-01T00:00:00",
            "feed_name": "Test",
        },
    ]
    sources = await scraper.parse(raw)
    assert len(sources) == 1
    assert sources[0].source_type == SourceType.RSS
    assert sources[0].url == "https://example.com/post/1"


def test_rss_scraper_name():
    scraper = RssScraper(config={"feeds": []})
    assert scraper.name == "rss"
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_rss_scraper.py -v`
Expected: FAIL

**Step 3: Write minimal implementation**

```python
# src/scrapers/rss_scraper.py
from __future__ import annotations

import asyncio
from datetime import datetime, timezone

import feedparser

from src.scrapers.base import BaseScraper
from src.storage.models import DiscoveredSource, SourceType


class RssScraper(BaseScraper):
    name = "rss"

    async def fetch(self) -> list[dict]:
        feeds = self.config.get("feeds", [])
        items = []

        for feed_cfg in feeds:
            url = feed_cfg["url"]
            feed_name = feed_cfg.get("name", url)

            def _parse(u=url):
                return feedparser.parse(u)

            parsed = await asyncio.to_thread(_parse)
            for entry in parsed.entries:
                items.append({
                    "title": entry.get("title", ""),
                    "link": entry.get("link", ""),
                    "summary": entry.get("summary", ""),
                    "published": entry.get("published", ""),
                    "feed_name": feed_name,
                })

        return items

    async def parse(self, raw_items: list[dict]) -> list[DiscoveredSource]:
        sources = []
        for item in raw_items:
            if not item.get("link"):
                continue
            try:
                discovered = datetime.fromisoformat(item["published"]).replace(tzinfo=timezone.utc)
            except (ValueError, KeyError):
                discovered = datetime.now(timezone.utc)

            sources.append(
                DiscoveredSource(
                    url=item["link"],
                    title=item.get("title", "Untitled"),
                    summary=item.get("summary"),
                    domains=[],
                    score=1,
                    source_type=SourceType.RSS,
                    discovered_at=discovered,
                )
            )
        return sources
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_rss_scraper.py -v`
Expected: All 2 tests PASS

**Step 5: Commit**

```bash
git add src/scrapers/rss_scraper.py tests/test_rss_scraper.py
git commit -m "feat: add RSS scraper for blogs and podcasts"
```

---

## Task 9: GitHub Scraper

**Files:**
- Create: `src/scrapers/github_scraper.py`
- Test: `tests/test_github_scraper.py`

**Step 1: Write the failing test**

```python
# tests/test_github_scraper.py
import pytest
from src.scrapers.github_scraper import GitHubScraper
from src.storage.models import SourceType


@pytest.mark.asyncio
async def test_github_parse():
    config = {
        "search_queries": ["AI finance"],
        "min_stars": 10,
        "language_filter": ["python"],
    }
    scraper = GitHubScraper(config=config)
    raw = [
        {
            "full_name": "user/ai-trading",
            "html_url": "https://github.com/user/ai-trading",
            "description": "Autonomous AI trading agent",
            "stargazers_count": 150,
            "language": "Python",
            "created_at": "2026-01-15T00:00:00Z",
        },
    ]
    sources = await scraper.parse(raw)
    assert len(sources) == 1
    assert sources[0].source_type == SourceType.GITHUB
    assert sources[0].url == "https://github.com/user/ai-trading"
    assert sources[0].title == "user/ai-trading"


def test_github_scraper_name():
    scraper = GitHubScraper(config={"search_queries": [], "min_stars": 0})
    assert scraper.name == "github"
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_github_scraper.py -v`
Expected: FAIL

**Step 3: Write minimal implementation**

```python
# src/scrapers/github_scraper.py
from __future__ import annotations

from datetime import datetime, timezone

import httpx

from src.scrapers.base import BaseScraper
from src.storage.models import DiscoveredSource, SourceType


class GitHubScraper(BaseScraper):
    name = "github"

    async def fetch(self) -> list[dict]:
        queries = self.config.get("search_queries", [])
        min_stars = self.config.get("min_stars", 10)
        items = []

        async with httpx.AsyncClient() as client:
            for query in queries:
                q = f"{query} stars:>={min_stars}"
                resp = await client.get(
                    "https://api.github.com/search/repositories",
                    params={"q": q, "sort": "updated", "per_page": 20},
                    headers={"Accept": "application/vnd.github.v3+json"},
                )
                if resp.status_code == 200:
                    data = resp.json()
                    items.extend(data.get("items", []))

        # Deduplicate by url
        seen = set()
        unique = []
        for item in items:
            url = item["html_url"]
            if url not in seen:
                seen.add(url)
                unique.append(item)
        return unique

    async def parse(self, raw_items: list[dict]) -> list[DiscoveredSource]:
        sources = []
        for item in raw_items:
            try:
                created = datetime.fromisoformat(
                    item["created_at"].replace("Z", "+00:00")
                )
            except (ValueError, KeyError):
                created = datetime.now(timezone.utc)

            sources.append(
                DiscoveredSource(
                    url=item["html_url"],
                    title=item["full_name"],
                    summary=item.get("description"),
                    domains=[],
                    score=1,
                    source_type=SourceType.GITHUB,
                    discovered_at=created,
                )
            )
        return sources
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_github_scraper.py -v`
Expected: All 2 tests PASS

**Step 5: Commit**

```bash
git add src/scrapers/github_scraper.py tests/test_github_scraper.py
git commit -m "feat: add GitHub scraper with search API"
```

---

## Task 10: HuggingFace Scraper

**Files:**
- Create: `src/scrapers/huggingface_scraper.py`
- Test: `tests/test_huggingface_scraper.py`

**Step 1: Write the failing test**

```python
# tests/test_huggingface_scraper.py
import pytest
from src.scrapers.huggingface_scraper import HuggingFaceScraper
from src.storage.models import SourceType


@pytest.mark.asyncio
async def test_hf_parse():
    config = {"search_queries": ["financial"], "tags": []}
    scraper = HuggingFaceScraper(config=config)
    raw = [
        {
            "modelId": "ProsusAI/finbert",
            "url": "https://huggingface.co/ProsusAI/finbert",
            "description": "Financial sentiment analysis model",
            "downloads": 50000,
            "created_at": "2023-01-01T00:00:00Z",
        },
    ]
    sources = await scraper.parse(raw)
    assert len(sources) == 1
    assert sources[0].source_type == SourceType.HUGGINGFACE
    assert "finbert" in sources[0].title


def test_hf_scraper_name():
    scraper = HuggingFaceScraper(config={"search_queries": []})
    assert scraper.name == "huggingface"
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_huggingface_scraper.py -v`
Expected: FAIL

**Step 3: Write minimal implementation**

```python
# src/scrapers/huggingface_scraper.py
from __future__ import annotations

from datetime import datetime, timezone

import httpx

from src.scrapers.base import BaseScraper
from src.storage.models import DiscoveredSource, SourceType


class HuggingFaceScraper(BaseScraper):
    name = "huggingface"

    async def fetch(self) -> list[dict]:
        queries = self.config.get("search_queries", [])
        items = []

        async with httpx.AsyncClient() as client:
            for query in queries:
                resp = await client.get(
                    "https://huggingface.co/api/models",
                    params={"search": query, "sort": "downloads", "limit": 20},
                )
                if resp.status_code == 200:
                    for model in resp.json():
                        items.append({
                            "modelId": model.get("modelId", ""),
                            "url": f"https://huggingface.co/{model.get('modelId', '')}",
                            "description": model.get("pipeline_tag", ""),
                            "downloads": model.get("downloads", 0),
                            "created_at": model.get("createdAt", ""),
                        })

        seen = set()
        unique = []
        for item in items:
            if item["modelId"] not in seen:
                seen.add(item["modelId"])
                unique.append(item)
        return unique

    async def parse(self, raw_items: list[dict]) -> list[DiscoveredSource]:
        sources = []
        for item in raw_items:
            try:
                created = datetime.fromisoformat(
                    item["created_at"].replace("Z", "+00:00")
                )
            except (ValueError, KeyError):
                created = datetime.now(timezone.utc)

            sources.append(
                DiscoveredSource(
                    url=item["url"],
                    title=item["modelId"],
                    summary=item.get("description"),
                    domains=[],
                    score=1,
                    source_type=SourceType.HUGGINGFACE,
                    discovered_at=created,
                )
            )
        return sources
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_huggingface_scraper.py -v`
Expected: All 2 tests PASS

**Step 5: Commit**

```bash
git add src/scrapers/huggingface_scraper.py tests/test_huggingface_scraper.py
git commit -m "feat: add HuggingFace model scraper"
```

---

## Task 11: NotebookLM Client Wrapper

**Files:**
- Create: `src/notebooklm/client.py`
- Test: `tests/test_nlm_client.py`

**Step 1: Write the failing test**

```python
# tests/test_nlm_client.py
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.notebooklm.client import NLMClient
from src.storage.models import NotebookConfig, Domain, DiscoveredSource, SourceType


@pytest.fixture
def notebook_configs():
    return {
        "trading": NotebookConfig(name="YGN-FINANCE-TRADING", domains=[Domain.TRADING]),
        "meta": NotebookConfig(name="YGN-FINANCE-META", domains=[]),
    }


@pytest.mark.asyncio
async def test_nlm_client_get_or_create_notebook():
    mock_nlm = AsyncMock()
    mock_nb = MagicMock()
    mock_nb.id = "nb-123"
    mock_nb.title = "YGN-FINANCE-TRADING"
    mock_nlm.notebooks.list.return_value = []
    mock_nlm.notebooks.create.return_value = mock_nb

    client = NLMClient(nlm_client=mock_nlm, notebooks_cache={})
    nb_id = await client.get_or_create_notebook("YGN-FINANCE-TRADING")

    assert nb_id == "nb-123"
    mock_nlm.notebooks.create.assert_called_once_with("YGN-FINANCE-TRADING")


@pytest.mark.asyncio
async def test_nlm_client_push_url_source():
    mock_nlm = AsyncMock()
    mock_source = MagicMock()
    mock_source.title = "Test"
    mock_nlm.sources.add_url.return_value = mock_source

    client = NLMClient(nlm_client=mock_nlm, notebooks_cache={"YGN-FINANCE-TRADING": "nb-123"})
    source = DiscoveredSource(
        url="https://arxiv.org/abs/2403.001",
        title="Test",
        domains=[Domain.TRADING],
        score=7,
        source_type=SourceType.ARXIV,
    )
    await client.push_source("nb-123", source)
    mock_nlm.sources.add_url.assert_called_once_with("nb-123", "https://arxiv.org/abs/2403.001")


@pytest.mark.asyncio
async def test_nlm_client_push_youtube_source():
    mock_nlm = AsyncMock()
    mock_source = MagicMock()
    mock_source.title = "Video"
    mock_nlm.sources.add_youtube.return_value = mock_source

    client = NLMClient(nlm_client=mock_nlm, notebooks_cache={})
    source = DiscoveredSource(
        url="https://youtube.com/watch?v=abc123",
        title="Video",
        domains=[Domain.TRADING],
        score=7,
        source_type=SourceType.YOUTUBE,
    )
    await client.push_source("nb-456", source)
    mock_nlm.sources.add_youtube.assert_called_once_with("nb-456", "https://youtube.com/watch?v=abc123")
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_nlm_client.py -v`
Expected: FAIL

**Step 3: Write minimal implementation**

```python
# src/notebooklm/client.py
from __future__ import annotations

import asyncio
import json
from pathlib import Path

from src.storage.models import DiscoveredSource, SourceType


class NLMClient:
    def __init__(self, nlm_client, notebooks_cache: dict[str, str] | None = None):
        self._client = nlm_client
        self._cache: dict[str, str] = notebooks_cache or {}
        self._cache_path = Path("data/notebooks.json")

    async def get_or_create_notebook(self, name: str) -> str:
        if name in self._cache:
            return self._cache[name]

        notebooks = await self._client.notebooks.list()
        for nb in notebooks:
            if nb.title == name:
                self._cache[name] = nb.id
                self._save_cache()
                return nb.id

        nb = await self._client.notebooks.create(name)
        self._cache[name] = nb.id
        self._save_cache()
        return nb.id

    async def push_source(self, notebook_id: str, source: DiscoveredSource):
        if source.source_type == SourceType.YOUTUBE:
            await self._client.sources.add_youtube(notebook_id, source.url)
        elif source.source_type == SourceType.TWITTER:
            await self._client.sources.add_text(
                notebook_id, title=source.title, content=source.summary or source.title
            )
        else:
            await self._client.sources.add_url(notebook_id, source.url)

    async def get_source_count(self, notebook_id: str) -> int:
        sources = await self._client.sources.list(notebook_id)
        return len(sources)

    async def remove_oldest_source(self, notebook_id: str):
        sources = await self._client.sources.list(notebook_id)
        if sources:
            oldest = sources[-1]
            await self._client.sources.delete(notebook_id, oldest.id)

    def _save_cache(self):
        self._cache_path.parent.mkdir(parents=True, exist_ok=True)
        self._cache_path.write_text(json.dumps(self._cache, indent=2))

    def load_cache(self):
        if self._cache_path.exists():
            self._cache = json.loads(self._cache_path.read_text())
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_nlm_client.py -v`
Expected: All 3 tests PASS

**Step 5: Commit**

```bash
git add src/notebooklm/client.py tests/test_nlm_client.py
git commit -m "feat: add NotebookLM client wrapper with multi-notebook support"
```

---

## Task 12: Notebook Rotation Logic

**Files:**
- Create: `src/notebooklm/rotation.py`
- Test: `tests/test_rotation.py`

**Step 1: Write the failing test**

```python
# tests/test_rotation.py
import pytest
from unittest.mock import AsyncMock, MagicMock

from src.notebooklm.rotation import RotationManager


@pytest.mark.asyncio
async def test_rotation_not_needed():
    nlm_client = AsyncMock()
    manager = RotationManager(nlm_client=nlm_client, max_sources=50)
    nlm_client.get_source_count.return_value = 30
    needs = await manager.needs_rotation("nb-123")
    assert needs is False


@pytest.mark.asyncio
async def test_rotation_needed():
    nlm_client = AsyncMock()
    manager = RotationManager(nlm_client=nlm_client, max_sources=50)
    nlm_client.get_source_count.return_value = 50
    needs = await manager.needs_rotation("nb-123")
    assert needs is True


@pytest.mark.asyncio
async def test_ensure_capacity_removes_when_full():
    nlm_client = AsyncMock()
    manager = RotationManager(nlm_client=nlm_client, max_sources=50)
    nlm_client.get_source_count.return_value = 50
    await manager.ensure_capacity("nb-123")
    nlm_client.remove_oldest_source.assert_called_once_with("nb-123")
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_rotation.py -v`
Expected: FAIL

**Step 3: Write minimal implementation**

```python
# src/notebooklm/rotation.py
from __future__ import annotations

from src.notebooklm.client import NLMClient


class RotationManager:
    def __init__(self, nlm_client: NLMClient, max_sources: int = 50):
        self._client = nlm_client
        self._max = max_sources

    async def needs_rotation(self, notebook_id: str) -> bool:
        count = await self._client.get_source_count(notebook_id)
        return count >= self._max

    async def ensure_capacity(self, notebook_id: str):
        if await self.needs_rotation(notebook_id):
            await self._client.remove_oldest_source(notebook_id)
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_rotation.py -v`
Expected: All 3 tests PASS

**Step 5: Commit**

```bash
git add src/notebooklm/rotation.py tests/test_rotation.py
git commit -m "feat: add notebook rotation manager"
```

---

## Task 13: Pipeline Orchestrator

**Files:**
- Create: `src/pipeline/orchestrator.py`
- Test: `tests/test_orchestrator.py`

**Step 1: Write the failing test**

```python
# tests/test_orchestrator.py
import pytest
from unittest.mock import AsyncMock, MagicMock
from pathlib import Path

from src.pipeline.orchestrator import PipelineOrchestrator
from src.storage.models import DiscoveredSource, Domain, SourceType, NotebookConfig
from src.storage.database import Database
from src.analyzers.classifier import DomainClassifier
from src.analyzers.scorer import RelevanceScorer


@pytest.fixture
def db(tmp_path):
    d = Database(tmp_path / "test.db")
    d.initialize()
    return d


@pytest.fixture
def classifier():
    return DomainClassifier(domain_keywords={
        "trading": ["trading", "market making"],
        "risk": ["risk management"],
    })


@pytest.fixture
def scorer():
    return RelevanceScorer(keywords=["trading", "AI"], recency_bonus_days=30)


@pytest.fixture
def notebook_configs():
    return {
        "trading": NotebookConfig(name="YGN-FINANCE-TRADING", domains=[Domain.TRADING]),
        "risk": NotebookConfig(name="YGN-FINANCE-RISK", domains=[Domain.RISK, Domain.COMPLIANCE]),
        "meta": NotebookConfig(name="YGN-FINANCE-META", domains=[]),
    }


@pytest.mark.asyncio
async def test_orchestrator_processes_new_sources(db, classifier, scorer, notebook_configs):
    mock_nlm = AsyncMock()
    mock_scraper = AsyncMock()
    mock_scraper.name = "test"
    mock_scraper.run.return_value = [
        DiscoveredSource(
            url="https://example.com/new",
            title="AI Trading Agent",
            summary="Autonomous trading with AI",
            domains=[],
            score=1,
            source_type=SourceType.ARXIV,
        )
    ]

    orchestrator = PipelineOrchestrator(
        scrapers=[mock_scraper],
        classifier=classifier,
        scorer=scorer,
        db=db,
        nlm_client=mock_nlm,
        notebook_configs=notebook_configs,
        push_threshold=6,
        meta_threshold=8,
    )
    results = await orchestrator.run_once()
    assert results["scraped"] == 1
    assert results["new"] == 1


@pytest.mark.asyncio
async def test_orchestrator_skips_duplicates(db, classifier, scorer, notebook_configs):
    # Pre-insert a source
    existing = DiscoveredSource(
        url="https://example.com/existing",
        title="Old Source",
        domains=[Domain.TRADING],
        score=7,
        source_type=SourceType.ARXIV,
    )
    db.insert_source(existing)

    mock_nlm = AsyncMock()
    mock_scraper = AsyncMock()
    mock_scraper.name = "test"
    mock_scraper.run.return_value = [
        DiscoveredSource(
            url="https://example.com/existing",  # duplicate
            title="Old Source",
            domains=[],
            score=1,
            source_type=SourceType.ARXIV,
        )
    ]

    orchestrator = PipelineOrchestrator(
        scrapers=[mock_scraper],
        classifier=classifier,
        scorer=scorer,
        db=db,
        nlm_client=mock_nlm,
        notebook_configs=notebook_configs,
        push_threshold=6,
        meta_threshold=8,
    )
    results = await orchestrator.run_once()
    assert results["new"] == 0
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_orchestrator.py -v`
Expected: FAIL

**Step 3: Write minimal implementation**

```python
# src/pipeline/orchestrator.py
from __future__ import annotations

from rich.console import Console

from src.analyzers.classifier import DomainClassifier
from src.analyzers.scorer import RelevanceScorer
from src.notebooklm.client import NLMClient
from src.scrapers.base import BaseScraper
from src.storage.database import Database
from src.storage.models import Domain, DiscoveredSource, NotebookConfig

console = Console()


class PipelineOrchestrator:
    def __init__(
        self,
        scrapers: list[BaseScraper],
        classifier: DomainClassifier,
        scorer: RelevanceScorer,
        db: Database,
        nlm_client: NLMClient | None,
        notebook_configs: dict[str, NotebookConfig],
        push_threshold: int = 6,
        meta_threshold: int = 8,
    ):
        self._scrapers = scrapers
        self._classifier = classifier
        self._scorer = scorer
        self._db = db
        self._nlm = nlm_client
        self._notebooks = notebook_configs
        self._push_threshold = push_threshold
        self._meta_threshold = meta_threshold

    async def run_once(self) -> dict[str, int]:
        stats = {"scraped": 0, "new": 0, "pushed": 0}

        for scraper in self._scrapers:
            console.print(f"[cyan]Running scraper: {scraper.name}[/cyan]")
            try:
                raw_sources = await scraper.run()
            except Exception as e:
                console.print(f"[red]Scraper {scraper.name} failed: {e}[/red]")
                continue

            stats["scraped"] += len(raw_sources)

            for source in raw_sources:
                if self._db.url_exists(source.url):
                    continue

                # Classify domains
                source.domains = self._classifier.classify(source.title, source.summary)
                if not source.domains:
                    continue

                # Score relevance
                source.score = self._scorer.score(
                    title=source.title,
                    summary=source.summary,
                    discovered_at=source.discovered_at,
                )

                self._db.insert_source(source)
                stats["new"] += 1

                # Push to NotebookLM if above threshold
                if self._nlm and source.score >= self._push_threshold:
                    pushed_to = await self._push_to_notebooks(source)
                    if pushed_to:
                        self._db.mark_pushed(source.url, pushed_to)
                        stats["pushed"] += 1

        console.print(f"[green]Pipeline complete: {stats}[/green]")
        return stats

    async def _push_to_notebooks(self, source: DiscoveredSource) -> list[str]:
        pushed_ids = []
        for key, config in self._notebooks.items():
            if key == "meta":
                if source.score < self._meta_threshold:
                    continue
            else:
                if not any(d in config.domains for d in source.domains):
                    continue

            try:
                nb_id = await self._nlm.get_or_create_notebook(config.name)
                await self._nlm.push_source(nb_id, source)
                pushed_ids.append(nb_id)
                console.print(f"  [green]Pushed to {config.name}[/green]")
            except Exception as e:
                console.print(f"  [red]Failed to push to {config.name}: {e}[/red]")

        return pushed_ids
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_orchestrator.py -v`
Expected: All 2 tests PASS

**Step 5: Commit**

```bash
git add src/pipeline/orchestrator.py tests/test_orchestrator.py
git commit -m "feat: add pipeline orchestrator with classify -> score -> push flow"
```

---

## Task 14: Main Entry Point with Scheduler

**Files:**
- Create: `src/main.py`
- Test: `tests/test_main.py`

**Step 1: Write the failing test**

```python
# tests/test_main.py
import pytest
from unittest.mock import patch, AsyncMock

from src.main import build_scrapers, build_pipeline


def test_build_scrapers():
    config_scrapers = {
        "arxiv": {"enabled": True, "categories": ["cs.AI"], "keywords": ["AI"], "max_results": 10},
        "rss": {"enabled": True, "feeds": []},
        "github": {"enabled": True, "search_queries": [], "min_stars": 10},
        "huggingface": {"enabled": True, "search_queries": []},
        "twitter": {"enabled": False},
    }
    scrapers = build_scrapers(config_scrapers)
    names = [s.name for s in scrapers]
    assert "arxiv" in names
    assert "rss" in names
    assert "github" in names
    assert "huggingface" in names
    # twitter disabled
    assert "twitter" not in names
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_main.py -v`
Expected: FAIL

**Step 3: Write minimal implementation**

```python
# src/main.py
from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from rich.console import Console

from src.analyzers.classifier import DomainClassifier
from src.analyzers.scorer import RelevanceScorer
from src.config import AppConfig, load_config
from src.pipeline.orchestrator import PipelineOrchestrator
from src.scrapers.arxiv_scraper import ArxivScraper
from src.scrapers.base import BaseScraper
from src.scrapers.github_scraper import GitHubScraper
from src.scrapers.huggingface_scraper import HuggingFaceScraper
from src.scrapers.rss_scraper import RssScraper
from src.storage.database import Database

console = Console()

SCRAPER_MAP = {
    "arxiv": ArxivScraper,
    "github": GitHubScraper,
    "huggingface": HuggingFaceScraper,
    "rss": RssScraper,
}


def build_scrapers(config_scrapers: dict, only: str | None = None) -> list[BaseScraper]:
    scrapers = []
    for name, cfg in config_scrapers.items():
        if not cfg.get("enabled", False):
            continue
        if only and name != only:
            continue
        cls = SCRAPER_MAP.get(name)
        if cls:
            scrapers.append(cls(config=cfg))
    return scrapers


def build_pipeline(config: AppConfig, only_scraper: str | None = None) -> PipelineOrchestrator:
    db = Database(Path("data/ygn_finance.db"))
    db.initialize()

    scrapers = build_scrapers(config.scrapers, only=only_scraper)

    # Build keyword lists for scorer from all scraper keywords
    all_keywords = []
    for scraper_cfg in config.scrapers.values():
        all_keywords.extend(scraper_cfg.get("keywords", []))
        all_keywords.extend(scraper_cfg.get("search_queries", []))

    classifier = DomainClassifier(
        domain_keywords={name: d["keywords"] for name, d in config.domains.items()}
    )
    scorer = RelevanceScorer(
        keywords=list(set(all_keywords)),
        recency_bonus_days=config.scoring.recency_bonus_days,
    )

    return PipelineOrchestrator(
        scrapers=scrapers,
        classifier=classifier,
        scorer=scorer,
        db=db,
        nlm_client=None,  # Initialized separately when NotebookLM is available
        notebook_configs=config.notebooks,
        push_threshold=config.scoring.push_threshold,
        meta_threshold=config.scoring.meta_threshold,
    )


async def run_once(config: AppConfig, only_scraper: str | None = None):
    pipeline = build_pipeline(config, only_scraper=only_scraper)
    stats = await pipeline.run_once()
    return stats


async def run_scheduled(config: AppConfig):
    from apscheduler.schedulers.asyncio import AsyncIOScheduler

    scheduler = AsyncIOScheduler()
    # Run immediately then schedule
    await run_once(config)

    for name, cfg in config.scrapers.items():
        if not cfg.get("enabled", False):
            continue
        interval = cfg.get("interval_hours", 12)
        scheduler.add_job(
            run_once, "interval", hours=interval, args=[config, name], id=f"scraper_{name}"
        )

    scheduler.start()
    console.print("[bold green]Scheduler started. Press Ctrl+C to stop.[/bold green]")
    try:
        while True:
            await asyncio.sleep(60)
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()


def main():
    parser = argparse.ArgumentParser(description="YGN-FINANCE Research Pipeline")
    parser.add_argument("--once", action="store_true", help="Run once then exit")
    parser.add_argument("--scraper", type=str, help="Run only a specific scraper")
    parser.add_argument(
        "--config", type=str, default="config/sources.yaml", help="Config file path"
    )
    args = parser.parse_args()

    config = load_config(Path(args.config))

    if args.once or args.scraper:
        asyncio.run(run_once(config, only_scraper=args.scraper))
    else:
        asyncio.run(run_scheduled(config))


if __name__ == "__main__":
    main()
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_main.py -v`
Expected: All 1 test PASS

**Step 5: Commit**

```bash
git add src/main.py tests/test_main.py
git commit -m "feat: add main entry point with CLI args and scheduler"
```

---

## Task 15: Integration Test — Full Pipeline Dry Run

**Files:**
- Create: `tests/test_integration.py`

**Step 1: Write the integration test**

```python
# tests/test_integration.py
import pytest
from pathlib import Path
from unittest.mock import AsyncMock

from src.config import load_config
from src.main import build_pipeline


@pytest.mark.asyncio
async def test_full_pipeline_dry_run(tmp_path, monkeypatch):
    """End-to-end test: config -> scrapers -> classify -> score -> store (no NotebookLM push)."""
    config = load_config(Path("config/sources.yaml"))

    # Patch DB path to tmp
    monkeypatch.setattr(
        "src.main.Path",
        lambda x: tmp_path / "test.db" if "ygn_finance" in str(x) else Path(x),
    )

    pipeline = build_pipeline(config)
    # Should have at least arxiv + rss + github + hf scrapers
    assert len(pipeline._scrapers) >= 3
    assert pipeline._nlm is None  # No NotebookLM in test


def test_config_loads_all_domains():
    config = load_config(Path("config/sources.yaml"))
    assert len(config.domains) >= 9  # 9 finance domains
    for domain, d in config.domains.items():
        assert "keywords" in d
        assert len(d["keywords"]) > 0
```

**Step 2: Run to verify it passes**

Run: `python -m pytest tests/test_integration.py -v`
Expected: All 2 tests PASS

**Step 3: Commit**

```bash
git add tests/test_integration.py
git commit -m "test: add integration test for full pipeline dry run"
```

---

## Task 16: Run Full Test Suite and Verify

**Step 1: Run all tests**

Run: `python -m pytest tests/ -v --tb=short`
Expected: All tests PASS (approx. 30 tests)

**Step 2: Run ruff linter**

Run: `ruff check src/ tests/`
Expected: No errors (or fix any that appear)

**Step 3: Final commit if any fixes**

```bash
git add -A
git commit -m "chore: fix linting issues"
```

---

## Summary

| Task | Component | Tests |
|------|-----------|-------|
| 1 | Pydantic Models | 6 |
| 2 | Config Loader | 5 |
| 3 | SQLite Database | 6 |
| 4 | BaseScraper | 3 |
| 5 | Domain Classifier | 4 |
| 6 | Relevance Scorer | 5 |
| 7 | arXiv Scraper | 2 |
| 8 | RSS Scraper | 2 |
| 9 | GitHub Scraper | 2 |
| 10 | HuggingFace Scraper | 2 |
| 11 | NLM Client | 3 |
| 12 | Rotation Manager | 3 |
| 13 | Pipeline Orchestrator | 2 |
| 14 | Main Entry Point | 1 |
| 15 | Integration Test | 2 |
| 16 | Full Suite + Lint | — |
| **Total** | | **~48 tests** |

**Build order follows dependency chain:** Models → Config → DB → BaseScraper → Analyzers → Scrapers → NLM Client → Rotation → Orchestrator → Main → Integration
