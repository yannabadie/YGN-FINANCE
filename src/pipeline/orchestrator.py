"""Pipeline orchestrator that ties scrapers, analyzers, and NotebookLM together.

Iterates all configured scrapers, deduplicates against the local database,
classifies and scores each new source, persists it, and pushes high-scoring
sources to the appropriate NotebookLM notebooks.
"""

from __future__ import annotations

from datetime import timezone

from rich.console import Console

from src.analyzers.classifier import DomainClassifier
from src.analyzers.scorer import RelevanceScorer
from src.notebooklm.client import NLMClient
from src.scrapers.base import BaseScraper
from src.storage.database import Database
from src.storage.models import DiscoveredSource, NotebookConfig

console = Console()


class PipelineOrchestrator:
    """Core pipeline: scrape -> classify -> score -> store -> push.

    Parameters
    ----------
    scrapers:
        List of :class:`BaseScraper` instances (or mocks) to fetch sources from.
    classifier:
        Domain classifier that maps text to finance domains.
    scorer:
        Relevance scorer that produces a 1-10 score.
    db:
        Database instance for persistence and deduplication.
    nlm_client:
        NotebookLM client wrapper for pushing sources.
    notebook_configs:
        List of :class:`NotebookConfig` defining which domains map to which notebooks.
    push_threshold:
        Minimum score for pushing a source to a domain-specific notebook (default 6).
    meta_threshold:
        Minimum score for pushing a source to the meta notebook (default 8).
    """

    def __init__(
        self,
        scrapers: list[BaseScraper],
        classifier: DomainClassifier,
        scorer: RelevanceScorer,
        db: Database,
        nlm_client: NLMClient,
        notebook_configs: list[NotebookConfig],
        push_threshold: int = 6,
        meta_threshold: int = 8,
    ) -> None:
        self.scrapers = scrapers
        self.classifier = classifier
        self.scorer = scorer
        self.db = db
        self.nlm_client = nlm_client
        self.notebook_configs = notebook_configs
        self.push_threshold = push_threshold
        self.meta_threshold = meta_threshold

    async def run_once(self) -> dict[str, int]:
        """Execute one full pipeline cycle across all scrapers.

        For each source returned by each scraper:
        1. Skip if the URL already exists in the database.
        2. Classify into finance domains (skip if no domains match).
        3. Score relevance.
        4. Insert into the database.
        5. Push to NotebookLM notebooks if score meets thresholds.

        Returns
        -------
        dict[str, int]
            Statistics: ``{"scraped": N, "new": N, "pushed": N}``.
        """
        stats = {"scraped": 0, "new": 0, "pushed": 0}

        for scraper in self.scrapers:
            scraper_name = getattr(scraper, "name", "unknown")
            console.log(f"[bold blue]Running scraper:[/] {scraper_name}")

            try:
                sources = await scraper.run()
            except Exception as exc:
                console.log(f"[bold red]Scraper {scraper_name} failed:[/] {exc}")
                continue

            for source in sources:
                stats["scraped"] += 1

                # 1. Deduplication check
                if self.db.url_exists(source.url):
                    console.log(f"  [dim]Skipping duplicate:[/] {source.url}")
                    continue

                # 2. Classify domains
                domains = self.classifier.classify(source.title, source.summary)
                if not domains:
                    console.log(f"  [yellow]No domains matched:[/] {source.title}")
                    continue

                # 3. Score relevance
                # Ensure discovered_at is timezone-aware (models store naive UTC)
                discovered_at = source.discovered_at
                if discovered_at.tzinfo is None:
                    discovered_at = discovered_at.replace(tzinfo=timezone.utc)
                score = self.scorer.score(
                    title=source.title,
                    summary=source.summary,
                    discovered_at=discovered_at,
                )

                # 4. Build the enriched source and insert
                enriched = DiscoveredSource(
                    url=source.url,
                    title=source.title,
                    summary=source.summary,
                    domains=domains,
                    score=score,
                    source_type=source.source_type,
                    discovered_at=source.discovered_at,
                )

                inserted = self.db.insert_source(enriched)
                if not inserted:
                    console.log(f"  [dim]Insert skipped (race):[/] {source.url}")
                    continue

                stats["new"] += 1
                console.log(
                    f"  [green]New source[/] score={score} domains={[d.value for d in domains]}: "
                    f"{source.title}"
                )

                # 5. Push to notebooks if score meets threshold
                if score >= self.push_threshold:
                    notebook_ids = await self._push_to_notebooks(enriched)
                    if notebook_ids:
                        self.db.mark_pushed(enriched.url, notebook_ids)
                        stats["pushed"] += len(notebook_ids)
                        console.log(
                            f"  [bold green]Pushed to {len(notebook_ids)} notebook(s)[/]"
                        )

        console.log(
            f"[bold]Pipeline complete:[/] scraped={stats['scraped']} "
            f"new={stats['new']} pushed={stats['pushed']}"
        )
        return stats

    async def _push_to_notebooks(self, source: DiscoveredSource) -> list[str]:
        """Push a source to all matching NotebookLM notebooks.

        For each notebook config, checks whether the source's domains
        overlap with the config's domains.  The meta notebook (a config
        whose domains cover all :class:`Domain` values) uses
        ``meta_threshold`` instead of ``push_threshold``.

        Parameters
        ----------
        source:
            The enriched :class:`DiscoveredSource` to push.

        Returns
        -------
        list[str]
            List of notebook IDs the source was pushed to.
        """
        pushed_ids: list[str] = []
        source_domains = set(source.domains)

        for config in self.notebook_configs:
            config_domains = set(config.domains)
            # Determine if this is a meta notebook (covers all domains)
            from src.storage.models import Domain

            is_meta = config_domains >= set(Domain)

            # Choose the appropriate threshold
            threshold = self.meta_threshold if is_meta else self.push_threshold

            if source.score < threshold:
                continue

            # Check domain overlap
            if not source_domains & config_domains:
                continue

            try:
                notebook_id = await self.nlm_client.get_or_create_notebook(config.name)
                await self.nlm_client.push_source(notebook_id, source)
                pushed_ids.append(notebook_id)
                console.log(
                    f"    [cyan]Pushed to notebook[/] '{config.name}' ({notebook_id})"
                )
            except Exception as exc:
                console.log(
                    f"    [bold red]Failed to push to '{config.name}':[/] {exc}"
                )

        return pushed_ids
