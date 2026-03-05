"""Seed the NotebookLM notebooks with initial high-value research sources.

Usage:
    python -m src.seed                    # Seed all notebooks
    python -m src.seed --dry-run          # Preview without pushing to NotebookLM
    python -m src.seed --notebook trading # Seed only one notebook
"""

from __future__ import annotations

import argparse
import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path

from rich.console import Console
from rich.table import Table

from src.config import load_config
from src.storage.database import Database
from src.storage.models import DiscoveredSource, Domain, SourceType

console = Console()
SEED_PATH = Path("config/seed_sources.json")


def _load_seeds() -> list[dict]:
    return json.loads(SEED_PATH.read_text())


def _to_source(raw: dict) -> DiscoveredSource:
    return DiscoveredSource(
        url=raw["url"],
        title=raw["title"],
        summary=raw["summary"],
        domains=[Domain(d) for d in raw["domains"]],
        score=raw["score"],
        source_type=SourceType(raw["source_type"]),
        discovered_at=datetime.now(timezone.utc),
    )


async def seed_database(db: Database) -> list[DiscoveredSource]:
    """Insert all seed sources into the database, skipping duplicates."""
    seeds = _load_seeds()
    inserted = []
    for raw in seeds:
        source = _to_source(raw)
        if not db.url_exists(source.url):
            db.insert_source(source)
            inserted.append(source)
    return inserted


async def seed_notebooklm(
    sources: list[DiscoveredSource], config_path: Path,
):
    """Push seed sources to NotebookLM notebooks."""
    from notebooklm import NotebookLMClient as NLMRawClient
    from src.notebooklm.client import NLMClient

    config = load_config(config_path)

    async with await NLMRawClient.from_storage() as raw_client:
        nlm = NLMClient(nlm_client=raw_client)
        nlm.load_cache()

        for source in sources:
            for key, nb_config in config.notebooks.items():
                if key == "meta":
                    if source.score < config.scoring.meta_threshold:
                        continue
                elif not any(
                    d in nb_config.domains for d in source.domains
                ):
                    continue

                try:
                    nb_id = await nlm.get_or_create_notebook(
                        nb_config.name,
                    )
                    await nlm.push_source(nb_id, source)
                    console.print(
                        f"  [green]Pushed -> {nb_config.name}[/]"
                    )
                except Exception as e:
                    console.print(
                        f"  [red]Failed {nb_config.name}: {e}[/]"
                    )


async def run_seed(
    dry_run: bool = False,
    notebook: str | None = None,
    force: bool = False,
):
    config_path = Path("config/sources.yaml")
    db = Database(Path("data/ygn_finance.db"))
    db.initialize()

    console.print("[bold cyan]Seeding YGN-FINANCE...[/bold cyan]")
    inserted = await seed_database(db)
    seeds = _load_seeds()
    all_sources = [_to_source(raw) for raw in seeds]
    console.print(
        f"[green]{len(inserted)} new / {len(seeds)} total[/green]"
    )

    table = Table(title="Seed Sources")
    table.add_column("Score", style="bold")
    table.add_column("Title", max_width=50)
    table.add_column("Domains")
    table.add_column("Type")
    table.add_column("Status")

    for source in all_sources:
        is_new = any(s.url == source.url for s in inserted)
        table.add_row(
            str(source.score),
            source.title[:50],
            ", ".join(d.value for d in source.domains),
            source.source_type.value,
            "[green]NEW[/]" if is_new else "[dim]exists[/]",
        )
    console.print(table)

    if dry_run:
        console.print("[yellow]Dry run — skipping NLM push[/]")
        return

    to_push = all_sources if force else inserted
    if not to_push:
        console.print("[yellow]No new sources to push[/]")
        console.print("[dim]Use --force to push all sources[/]")
        return

    console.print(
        f"\n[cyan]Pushing {len(to_push)} to NLM...[/]"
    )
    await seed_notebooklm(to_push, config_path)
    console.print("[bold green]Seeding complete![/bold green]")


def main():
    parser = argparse.ArgumentParser(
        description="Seed YGN-FINANCE with curated sources",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Preview without pushing to NotebookLM",
    )
    parser.add_argument(
        "--notebook", type=str,
        help="Only seed a specific notebook",
    )
    parser.add_argument(
        "--force", action="store_true",
        help="Push all sources even if already in DB",
    )
    args = parser.parse_args()

    asyncio.run(
        run_seed(
            dry_run=args.dry_run,
            notebook=args.notebook,
            force=args.force,
        ),
    )


if __name__ == "__main__":
    main()
