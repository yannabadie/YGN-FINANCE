"""Main entry point for the YGN-FINANCE research pipeline.

Provides CLI arguments for one-shot or scheduled execution, builds the
full pipeline from configuration, and orchestrates scraping cycles using
APScheduler for periodic runs.
"""

from __future__ import annotations

import argparse
import asyncio
import signal
import sys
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

SCRAPER_MAP: dict[str, type[BaseScraper]] = {
    "arxiv": ArxivScraper,
    "github": GitHubScraper,
    "huggingface": HuggingFaceScraper,
    "rss": RssScraper,
}


def build_scrapers(
    config_scrapers: dict, only: str | None = None
) -> list[BaseScraper]:
    """Build a list of scraper instances from the scrapers configuration.

    Parameters
    ----------
    config_scrapers:
        Dict mapping scraper names to their config dicts. Each config
        must contain an ``enabled`` boolean key.
    only:
        If set, only the scraper whose name matches this string is
        included (provided it is enabled and exists in SCRAPER_MAP).

    Returns
    -------
    list[BaseScraper]
        Instantiated scraper objects ready for use in the pipeline.
    """
    scrapers: list[BaseScraper] = []

    for name, cfg in config_scrapers.items():
        if not cfg.get("enabled", False):
            continue
        if only is not None and name != only:
            continue
        scraper_cls = SCRAPER_MAP.get(name)
        if scraper_cls is None:
            continue
        scrapers.append(scraper_cls(cfg))

    return scrapers


def build_pipeline(
    config: AppConfig, only_scraper: str | None = None
) -> PipelineOrchestrator:
    """Build the full pipeline from an AppConfig.

    Creates the database, scrapers, classifier, and scorer, then wires
    them together into a :class:`PipelineOrchestrator`.

    Parameters
    ----------
    config:
        Validated application configuration.
    only_scraper:
        If set, only the named scraper is included in the pipeline.

    Returns
    -------
    PipelineOrchestrator
        Ready-to-run orchestrator instance (with ``nlm_client=None``).
    """
    # Database
    db = Database(Path("data/ygn_finance.db"))
    db.initialize()

    # Scrapers
    scrapers = build_scrapers(config.scrapers, only=only_scraper)

    # Collect all keywords from all scraper configs
    all_keywords: list[str] = []
    for scraper_cfg in config.scrapers.values():
        all_keywords.extend(scraper_cfg.get("keywords", []))
        all_keywords.extend(scraper_cfg.get("search_queries", []))

    # Classifier
    domain_keywords: dict[str, list[str]] = {}
    for domain_name, domain_cfg in config.domains.items():
        domain_keywords[domain_name] = domain_cfg.get("keywords", [])
    classifier = DomainClassifier(domain_keywords)

    # Scorer
    scorer = RelevanceScorer(
        keywords=all_keywords,
        recency_bonus_days=config.scoring.recency_bonus_days,
    )

    # Notebook configs
    notebook_configs = list(config.notebooks.values())

    return PipelineOrchestrator(
        scrapers=scrapers,
        classifier=classifier,
        scorer=scorer,
        db=db,
        nlm_client=None,
        notebook_configs=notebook_configs,
        push_threshold=config.scoring.push_threshold,
        meta_threshold=config.scoring.meta_threshold,
    )


async def run_once(
    config: AppConfig, only_scraper: str | None = None
) -> dict[str, int]:
    """Build the pipeline and execute a single scraping cycle.

    Parameters
    ----------
    config:
        Validated application configuration.
    only_scraper:
        If set, only run the named scraper.

    Returns
    -------
    dict[str, int]
        Pipeline run statistics.
    """
    pipeline = build_pipeline(config, only_scraper=only_scraper)
    return await pipeline.run_once()


async def run_scheduled(config: AppConfig) -> None:
    """Run the pipeline on a schedule using APScheduler.

    Executes one immediate cycle, then schedules each scraper to run
    at the interval defined in its configuration. Runs until interrupted
    with Ctrl+C.

    Parameters
    ----------
    config:
        Validated application configuration.
    """
    from apscheduler.schedulers.asyncio import AsyncIOScheduler

    scheduler = AsyncIOScheduler()

    # Run once immediately
    console.log("[bold green]Running initial pipeline cycle...[/]")
    await run_once(config)

    # Schedule each scraper individually
    for name, scraper_cfg in config.scrapers.items():
        if not scraper_cfg.get("enabled", False):
            continue
        if name not in SCRAPER_MAP:
            continue

        interval_hours = scraper_cfg.get("interval_hours", 12)
        console.log(
            f"[blue]Scheduling[/] {name} every {interval_hours}h"
        )

        # Use a default-arg closure to capture `name` properly
        async def _job(scraper_name: str = name) -> None:
            console.log(f"[bold blue]Scheduled run:[/] {scraper_name}")
            await run_once(config, only_scraper=scraper_name)

        scheduler.add_job(
            _job,
            "interval",
            hours=interval_hours,
            kwargs={"scraper_name": name},
            id=f"scraper_{name}",
        )

    scheduler.start()
    console.log("[bold green]Scheduler started. Press Ctrl+C to stop.[/]")

    # Keep running until interrupted
    stop_event = asyncio.Event()

    def _handle_signal() -> None:
        console.log("[yellow]Shutting down...[/]")
        stop_event.set()

    loop = asyncio.get_event_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, _handle_signal)
        except NotImplementedError:
            # Windows does not support add_signal_handler for SIGTERM
            pass

    try:
        await stop_event.wait()
    except KeyboardInterrupt:
        console.log("[yellow]Shutting down...[/]")
    finally:
        scheduler.shutdown(wait=False)
        console.log("[bold green]Scheduler stopped.[/]")


def main() -> None:
    """CLI entry point for the YGN-FINANCE pipeline.

    Flags
    -----
    --once : Run a single scraping cycle and exit.
    --scraper NAME : Only run the named scraper.
    --config PATH : Path to the YAML configuration file (default: config/sources.yaml).
    """
    parser = argparse.ArgumentParser(
        description="YGN-FINANCE: Automated research pipeline for AI in finance"
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run a single scraping cycle and exit",
    )
    parser.add_argument(
        "--scraper",
        type=str,
        default=None,
        help="Only run the named scraper (e.g. arxiv, rss, github)",
    )
    parser.add_argument(
        "--config",
        type=str,
        default="config/sources.yaml",
        help="Path to the YAML configuration file",
    )

    args = parser.parse_args()

    config = load_config(Path(args.config))

    if args.once or args.scraper:
        asyncio.run(run_once(config, only_scraper=args.scraper))
    else:
        asyncio.run(run_scheduled(config))


if __name__ == "__main__":
    main()
