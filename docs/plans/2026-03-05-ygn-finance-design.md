# YGN-FINANCE Design Document

**Date**: 2026-03-05
**Author**: Yann Abadie
**Status**: Approved

## Purpose

Automated research pipeline for discovering, analyzing, and organizing knowledge about autonomous AI agents in finance. Discoveries are stored in domain-specific Google NotebookLM notebooks via `notebooklm-py`.

## Architecture

```
Scheduler (APScheduler)
    │
    ▼
Scrapers (async) ──► Analyzers (classify + score) ──► NotebookLM Pusher
    │                        │                              │
    ▼                        ▼                              ▼
[arXiv, GitHub,        [Domain tags,              [Multi-notebook strategy]
 HuggingFace,           Score 1-10]               YGN-FINANCE-TRADING
 YouTube, X,                                      YGN-FINANCE-RISK
 RSS blogs,                                       YGN-FINANCE-ADVISORY
 Podcasts]                                        YGN-FINANCE-DEFI
    │                                             YGN-FINANCE-GENERAL
    ▼                                             YGN-FINANCE-META
SQLite (dedup + index)
```

## Scrapers

| Source | Library/API | Frequency | Content |
|--------|------------|-----------|---------|
| arXiv | `arxiv` lib | 6h | cs.AI, cs.LG, q-fin.* |
| GitHub | GitHub REST API | 12h | Trending repos finance+AI |
| HuggingFace | HF Hub API | 12h | Finance models/datasets |
| YouTube | `yt-dlp` metadata | 24h | AI finance talks/demos |
| Twitter/X | `tweepy`/scraping | 6h | Influencer threads |
| Blogs/News | `feedparser` RSS | 12h | a16z, Sequoia, TDS, regulators |
| Podcasts | RSS feeds | 24h | Finance/AI podcasts |

All scrapers inherit from `BaseScraper` with `fetch()`, `parse()`, `filter()` methods.

## Finance Taxonomy

Tags (multi-label):
- `trading` - Algo trading, market making, HFT, execution
- `risk` - Risk management, VaR, stress testing, credit risk
- `compliance` - RegTech, AML/KYC, regulatory reporting
- `advisory` - Robo-advisors, wealth management
- `insurance` - InsurTech, actuarial, claims
- `credit` - Credit scoring, lending, underwriting
- `defi` - DeFi protocols, smart contracts, yield farming
- `payments` - Payments, remittances, CBDC
- `data` - Alternative data, NLP finance, sentiment analysis

## Scoring

Score 1-10 based on:
- Keyword matches in title/abstract
- Recency bonus (< 30 days)
- Citations/stars/engagement
- Push threshold: score >= 6 (configurable)
- META notebook threshold: score >= 8

## Multi-Notebook Strategy

| Notebook | Domains | Threshold |
|----------|---------|-----------|
| YGN-FINANCE-TRADING | trading | >= 6 |
| YGN-FINANCE-RISK | risk, compliance | >= 6 |
| YGN-FINANCE-ADVISORY | advisory, insurance | >= 6 |
| YGN-FINANCE-DEFI | defi, payments | >= 6 |
| YGN-FINANCE-GENERAL | credit, data, cross-domain | >= 6 |
| YGN-FINANCE-META | all domains (best only) | >= 8 |

Source rotation when a notebook reaches 50 sources: oldest/lowest-scored removed first.

## NotebookLM Integration

Via `notebooklm-py` (async):
- `add_url()` for web articles, arXiv papers, GitHub repos
- `add_youtube()` for YouTube videos
- `add_text()` for tweets, scraped content
- `add_file()` for downloaded PDFs
- `chat.ask()` for thematic summaries
- `artifacts.generate_audio()` for podcast generation (optional)
- Exponential backoff for rate limiting

## Data Model

```sql
CREATE TABLE sources (
    id TEXT PRIMARY KEY,
    url TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    summary TEXT,
    domains TEXT NOT NULL,  -- JSON array of domain tags
    score INTEGER NOT NULL,
    source_type TEXT NOT NULL,  -- arxiv, github, hf, youtube, twitter, rss
    discovered_at TEXT NOT NULL,
    pushed_to_nlm INTEGER DEFAULT 0,
    notebook_ids TEXT,  -- JSON array of notebook IDs pushed to
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
```

## Tech Stack

- Python 3.11+ (asyncio)
- `notebooklm-py` - NotebookLM API
- `arxiv` - arXiv scraping
- `httpx` - Async HTTP
- `feedparser` - RSS
- `APScheduler` - Task scheduling
- `pydantic` - Data models
- `sqlite3` - Storage (stdlib)
- `rich` - CLI output
