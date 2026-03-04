"""Tests for Pydantic data models (DiscoveredSource, NotebookConfig, enums)."""

from __future__ import annotations

import json
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from src.storage.models import (
    DiscoveredSource,
    Domain,
    NotebookConfig,
    SourceType,
)


class TestSourceTypeEnum:
    """Test SourceType StrEnum values."""

    def test_source_type_enum(self):
        assert SourceType.ARXIV == "arxiv"
        assert SourceType.GITHUB == "github"
        assert SourceType.HUGGINGFACE == "hf"
        assert SourceType.YOUTUBE == "youtube"
        assert SourceType.TWITTER == "twitter"
        assert SourceType.RSS == "rss"
        # Verify all members are present
        assert len(SourceType) == 6


class TestDomainEnum:
    """Test Domain StrEnum values."""

    def test_domain_enum(self):
        assert Domain.TRADING == "trading"
        assert Domain.RISK == "risk"
        assert Domain.COMPLIANCE == "compliance"
        assert Domain.ADVISORY == "advisory"
        assert Domain.INSURANCE == "insurance"
        assert Domain.CREDIT == "credit"
        assert Domain.DEFI == "defi"
        assert Domain.PAYMENTS == "payments"
        assert Domain.DATA == "data"
        # Verify all members are present
        assert len(Domain) == 9


class TestDiscoveredSource:
    """Test DiscoveredSource model creation and properties."""

    def test_discovered_source_creation(self):
        """Auto id, auto datetime, default pushed_to_nlm=False."""
        source = DiscoveredSource(
            url="https://arxiv.org/abs/2401.00001",
            title="Finance Paper",
            domains=[Domain.TRADING, Domain.RISK],
            score=7,
            source_type=SourceType.ARXIV,
        )
        # Auto-generated id should be 12 hex characters
        assert len(source.id) == 12
        assert all(c in "0123456789abcdef" for c in source.id)
        # Auto datetime should be set and recent
        assert isinstance(source.discovered_at, datetime)
        assert source.discovered_at.tzinfo is None or source.discovered_at.tzinfo == timezone.utc
        # Default values
        assert source.pushed_to_nlm is False
        assert source.notebook_ids == []
        # Provided values
        assert source.url == "https://arxiv.org/abs/2401.00001"
        assert source.title == "Finance Paper"
        assert source.summary is None
        assert source.score == 7
        assert source.source_type == SourceType.ARXIV

    def test_discovered_source_domains_json(self):
        """domains_json property returns JSON string of domain values."""
        source = DiscoveredSource(
            url="https://example.com",
            title="Test",
            domains=[Domain.DEFI, Domain.PAYMENTS],
            score=5,
            source_type=SourceType.RSS,
        )
        parsed = json.loads(source.domains_json)
        assert parsed == ["defi", "payments"]

    def test_source_score_validation(self):
        """Score must be between 1 and 10 inclusive."""
        base_kwargs = dict(
            url="https://example.com",
            title="Test",
            domains=[Domain.TRADING],
            source_type=SourceType.ARXIV,
        )
        # Score too high (11) should raise ValidationError
        with pytest.raises(ValidationError):
            DiscoveredSource(score=11, **base_kwargs)
        # Score too low (0) should raise ValidationError
        with pytest.raises(ValidationError):
            DiscoveredSource(score=0, **base_kwargs)
        # Boundary values should work
        s1 = DiscoveredSource(score=1, **base_kwargs)
        assert s1.score == 1
        s10 = DiscoveredSource(score=10, **base_kwargs)
        assert s10.score == 10


class TestNotebookConfig:
    """Test NotebookConfig model."""

    def test_notebook_config(self):
        config = NotebookConfig(
            name="Trading Research",
            domains=[Domain.TRADING, Domain.DEFI],
        )
        assert config.name == "Trading Research"
        assert config.domains == [Domain.TRADING, Domain.DEFI]
        assert config.notebook_id is None

        # With notebook_id
        config2 = NotebookConfig(
            name="Risk Monitor",
            domains=[Domain.RISK],
            notebook_id="nb-12345",
        )
        assert config2.notebook_id == "nb-12345"
