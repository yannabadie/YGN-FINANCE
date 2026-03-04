"""Tests for the YAML configuration loader."""

from pathlib import Path

import pytest

from src.config import AppConfig, load_config

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "sources.yaml"


@pytest.fixture
def config() -> AppConfig:
    """Load the application configuration from the YAML file."""
    return load_config(CONFIG_PATH)


def test_load_config_from_yaml(config: AppConfig) -> None:
    """Loading config/sources.yaml should parse scoring values correctly."""
    assert config.scoring.push_threshold == 6
    assert config.scoring.meta_threshold == 8
    assert config.scoring.recency_bonus_days == 30


def test_config_notebooks(config: AppConfig) -> None:
    """The 'trading' notebook should exist with correct name and domain metadata."""
    assert "trading" in config.notebooks
    trading = config.notebooks["trading"]
    assert trading.name == "YGN-FINANCE-TRADING"
    # The meta notebook should also exist
    assert "meta" in config.notebooks
    assert config.notebooks["meta"].name == "YGN-FINANCE-META"


def test_config_scrapers(config: AppConfig) -> None:
    """The arxiv scraper should be enabled with correct interval and categories."""
    assert "arxiv" in config.scrapers
    arxiv = config.scrapers["arxiv"]
    assert arxiv["enabled"] is True
    assert arxiv["interval_hours"] == 6
    assert "cs.AI" in arxiv["categories"]


def test_config_domains(config: AppConfig) -> None:
    """The 'trading' domain should have a keywords list."""
    assert "trading" in config.domains
    trading_domain = config.domains["trading"]
    assert "keywords" in trading_domain
    assert isinstance(trading_domain["keywords"], list)
    assert len(trading_domain["keywords"]) > 0


def test_config_rotation(config: AppConfig) -> None:
    """Rotation config should have max_sources=50 and the correct strategy."""
    assert config.rotation.max_sources == 50
    assert config.rotation.strategy == "oldest_lowest_score"
