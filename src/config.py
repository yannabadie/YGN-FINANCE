"""YAML configuration loader with Pydantic validation.

Loads config/sources.yaml and returns a validated AppConfig object
containing scoring thresholds, notebook mappings, rotation policy,
scraper settings, and domain keyword definitions.
"""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, Field

from src.storage.models import Domain, NotebookConfig


class ScoringConfig(BaseModel):
    """Score thresholds and recency bonus configuration."""

    push_threshold: int = 6
    meta_threshold: int = 8
    recency_bonus_days: int = 30


class RotationConfig(BaseModel):
    """Notebook source rotation policy."""

    max_sources: int = Field(default=50, alias="max_sources_per_notebook")
    strategy: str = "oldest_lowest_score"

    model_config = {"populate_by_name": True}


class AppConfig(BaseModel):
    """Top-level application configuration."""

    scoring: ScoringConfig
    notebooks: dict[str, NotebookConfig]
    rotation: RotationConfig
    scrapers: dict[str, dict]
    domains: dict[str, dict]


def load_config(path: Path) -> AppConfig:
    """Load and validate YAML configuration from *path*.

    Notebook entries are converted into :class:`NotebookConfig` objects,
    with their ``domains`` lists parsed as :class:`Domain` enum values.

    Parameters
    ----------
    path:
        Filesystem path to the YAML configuration file.

    Returns
    -------
    AppConfig
        A fully validated configuration object.
    """
    with open(path, "r", encoding="utf-8") as fh:
        raw: dict = yaml.safe_load(fh)

    # Convert raw notebook dicts into NotebookConfig with Domain enums
    notebooks: dict[str, NotebookConfig] = {}
    for key, nb_data in raw.get("notebooks", {}).items():
        notebooks[key] = NotebookConfig(
            name=nb_data["name"],
            domains=[Domain(d) for d in nb_data.get("domains", [])],
            notebook_id=nb_data.get("notebook_id"),
        )

    return AppConfig(
        scoring=ScoringConfig(**raw.get("scoring", {})),
        notebooks=notebooks,
        rotation=RotationConfig(**raw.get("rotation", {})),
        scrapers=raw.get("scrapers", {}),
        domains=raw.get("domains", {}),
    )
