"""Integration tests verifying full pipeline wiring (no network calls).

These tests load the real YAML configuration and build the complete
pipeline to confirm that all components wire together correctly
without making any network requests or interacting with NotebookLM.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from src.config import AppConfig, load_config
from src.main import build_pipeline
from src.pipeline.orchestrator import PipelineOrchestrator

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "sources.yaml"


@pytest.fixture
def config() -> AppConfig:
    """Load the real application configuration from sources.yaml."""
    return load_config(CONFIG_PATH)


def test_full_pipeline_dry_run(
    config: AppConfig, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Build the full pipeline from real config and verify wiring.

    Ensures that:
    - build_pipeline returns a PipelineOrchestrator instance
    - At least 3 scrapers are wired (arxiv, rss, github, hf)
    - nlm_client is None (no NotebookLM in test)
    - Classifier and scorer are present
    - Database is initialised
    """
    # Redirect the database to a temp directory so we don't pollute the real data/
    monkeypatch.chdir(tmp_path)

    pipeline = build_pipeline(config)

    # Type check
    assert isinstance(pipeline, PipelineOrchestrator)

    # At least 3 scrapers wired (arxiv, rss, github, huggingface are all enabled)
    assert len(pipeline.scrapers) >= 3
    scraper_names = {s.name for s in pipeline.scrapers}
    # Verify the expected scrapers are present
    assert "arxiv" in scraper_names
    assert "rss" in scraper_names
    assert "github" in scraper_names
    assert "huggingface" in scraper_names

    # nlm_client should be None (no NotebookLM wired in build_pipeline)
    assert pipeline.nlm_client is None

    # Classifier and scorer should be wired
    assert pipeline.classifier is not None
    assert pipeline.scorer is not None

    # Database should be initialised
    assert pipeline.db is not None

    # Notebook configs should be present
    assert len(pipeline.notebook_configs) > 0

    # Thresholds should match config
    assert pipeline.push_threshold == config.scoring.push_threshold
    assert pipeline.meta_threshold == config.scoring.meta_threshold


def test_config_loads_all_domains(config: AppConfig) -> None:
    """Verify the config loads all 9 finance domains with keywords.

    Ensures that:
    - There are at least 9 domains defined
    - Each domain has a 'keywords' key with at least 1 keyword
    """
    assert len(config.domains) >= 9, (
        f"Expected at least 9 domains, got {len(config.domains)}: "
        f"{list(config.domains.keys())}"
    )

    for domain_name, domain_cfg in config.domains.items():
        assert "keywords" in domain_cfg, (
            f"Domain '{domain_name}' is missing a 'keywords' key"
        )
        assert isinstance(domain_cfg["keywords"], list), (
            f"Domain '{domain_name}' keywords should be a list"
        )
        assert len(domain_cfg["keywords"]) >= 1, (
            f"Domain '{domain_name}' should have at least 1 keyword, "
            f"got {len(domain_cfg['keywords'])}"
        )
