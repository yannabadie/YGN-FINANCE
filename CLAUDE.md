# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**YGN-FINANCE** is an automated research pipeline that discovers, analyzes, and organizes knowledge about autonomous AI agents in finance. It scrapes multiple sources (arXiv, GitHub, HuggingFace, YouTube, Twitter/X, RSS blogs, podcasts), classifies findings by finance domain, scores relevance, and pushes high-value discoveries into domain-specific Google NotebookLM notebooks via `notebooklm-py`.

## Architecture

```
Scheduler (APScheduler, configurable intervals)
    ↓
Scrapers (async, one per source type)
    ↓
Analyzers (domain classification + relevance scoring 1-10)
    ↓
SQLite (deduplication + index)
    ↓
NotebookLM Pusher (multi-notebook strategy via notebooklm-py)
```

### Multi-Notebook Strategy

Sources are pushed to domain-specific NotebookLM notebooks based on classification tags:

| Notebook | Domains | Score Threshold |
|----------|---------|-----------------|
| `YGN-FINANCE-TRADING` | trading | >= 6 |
| `YGN-FINANCE-RISK` | risk, compliance | >= 6 |
| `YGN-FINANCE-ADVISORY` | advisory, insurance | >= 6 |
| `YGN-FINANCE-DEFI` | defi, payments | >= 6 |
| `YGN-FINANCE-GENERAL` | credit, data, cross-domain | >= 6 |
| `YGN-FINANCE-META` | all (best only) | >= 8 |

Rotation at 50 sources per notebook (oldest/lowest-scored removed first).

## Key Directories

```
src/scrapers/       # One async scraper per source (BaseScraper subclasses)
src/analyzers/      # Domain classifier + relevance scorer
src/notebooklm/     # notebooklm-py wrapper, multi-notebook management, rotation
src/storage/        # SQLite operations, Pydantic models
src/pipeline/       # Orchestrator: scrape → analyze → push
config/             # sources.yaml (URLs, keywords, channels, frequencies)
data/               # ygn_finance.db (SQLite)
reports/            # Generated synthesis reports
```

## Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run the pipeline (one-shot)
python -m src.main --once

# Run the pipeline (scheduled, continuous)
python -m src.main

# Run a specific scraper only
python -m src.main --scraper arxiv

# Run tests
python -m pytest tests/

# Run a single test
python -m pytest tests/test_scrapers.py::test_arxiv -v
```

## Tech Stack

- **Python 3.11+** with native asyncio
- **notebooklm-py** — Google NotebookLM API (async, requires pre-configured credentials)
- **httpx** — Async HTTP client
- **APScheduler** — Task scheduling
- **pydantic** — Data validation/models
- **sqlite3** — Storage (stdlib, zero external dependency)
- **feedparser** — RSS feed parsing
- **arxiv** — arXiv API wrapper
- **rich** — CLI output formatting

## Finance Domain Taxonomy

Multi-label classification tags: `trading`, `risk`, `compliance`, `advisory`, `insurance`, `credit`, `defi`, `payments`, `data`.

Keywords and scoring rules are configured in `config/sources.yaml`.

## NotebookLM Integration

All NotebookLM operations use `notebooklm-py` (fully async):
- Credentials must be pre-configured via `NotebookLMClient.from_storage()`
- Notebook IDs are cached in `data/notebooks.json` after first creation
- Source types mapped: `add_url()` for web/papers/repos, `add_youtube()` for videos, `add_text()` for tweets/scraped content, `add_file()` for PDFs
- Rate limiting handled with exponential backoff

## Scraper Schedule

| Source | Frequency | API/Method |
|--------|-----------|------------|
| arXiv | 6h | `arxiv` lib (cs.AI, cs.LG, q-fin.*) |
| GitHub | 12h | GitHub REST API |
| HuggingFace | 12h | HF Hub API |
| YouTube | 24h | `yt-dlp` metadata |
| Twitter/X | 6h | `tweepy` / scraping |
| Blogs/News | 12h | RSS via `feedparser` |
| Podcasts | 24h | RSS feeds |

## Development Conventions

- All I/O operations must be async (`httpx`, not `requests`)
- Scrapers inherit from `BaseScraper` in `src/scrapers/base.py`
- Data models use Pydantic in `src/storage/models.py`
- SQLite is the only storage backend — no ORM
- Configuration in `config/sources.yaml`, not hardcoded
- `.env` for NotebookLM credentials — never committed

## Design Document

Full design with rationale: `docs/plans/2026-03-05-ygn-finance-design.md`
