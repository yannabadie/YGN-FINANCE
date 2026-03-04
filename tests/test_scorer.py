"""Tests for the RelevanceScorer analyzer."""

from datetime import datetime, timedelta, timezone

import pytest

from src.analyzers.scorer import RelevanceScorer

KEYWORDS = ["machine learning", "trading", "reinforcement learning"]


@pytest.fixture
def scorer() -> RelevanceScorer:
    """Return a RelevanceScorer with standard keywords and 30-day recency bonus."""
    return RelevanceScorer(keywords=KEYWORDS, recency_bonus_days=30)


def _recent(days_ago: int = 0) -> datetime:
    """Return a timezone-aware UTC datetime *days_ago* days in the past."""
    return datetime.now(tz=timezone.utc) - timedelta(days=days_ago)


def test_score_high_keyword_match(scorer: RelevanceScorer) -> None:
    """Title with 3/3 keywords, recent date, and engagement 100 -> score 7-10."""
    title = "Reinforcement Learning for Trading with Machine Learning"
    score = scorer.score(
        title=title,
        summary=None,
        discovered_at=_recent(0),
        engagement=100,
    )
    assert 7 <= score <= 10


def test_score_no_keyword_match(scorer: RelevanceScorer) -> None:
    """Title with zero keyword matches -> score 1-3."""
    score = scorer.score(
        title="Cooking with Python",
        summary=None,
        discovered_at=_recent(0),
        engagement=0,
    )
    assert 1 <= score <= 3


def test_score_recency_bonus(scorer: RelevanceScorer) -> None:
    """Same title: a recent article should score higher than a 90-day-old one."""
    title = "Machine Learning in Finance"
    recent_score = scorer.score(
        title=title,
        summary=None,
        discovered_at=_recent(1),
        engagement=0,
    )
    old_score = scorer.score(
        title=title,
        summary=None,
        discovered_at=_recent(90),
        engagement=0,
    )
    assert recent_score > old_score


def test_score_clamped_1_to_10(scorer: RelevanceScorer) -> None:
    """Score must always be between 1 and 10 inclusive, regardless of input."""
    # Minimal input -> should be >= 1
    low = scorer.score(
        title="nothing relevant",
        summary=None,
        discovered_at=_recent(365),
        engagement=0,
    )
    assert low >= 1

    # Maximum input -> should be <= 10
    high = scorer.score(
        title="machine learning trading reinforcement learning",
        summary="machine learning trading reinforcement learning",
        discovered_at=_recent(0),
        engagement=999_999,
    )
    assert high <= 10


def test_score_engagement_bonus(scorer: RelevanceScorer) -> None:
    """Same title: engagement 500 should score >= engagement 5."""
    title = "Machine Learning Insights"
    low_engagement = scorer.score(
        title=title,
        summary=None,
        discovered_at=_recent(0),
        engagement=5,
    )
    high_engagement = scorer.score(
        title=title,
        summary=None,
        discovered_at=_recent(0),
        engagement=500,
    )
    assert high_engagement >= low_engagement
