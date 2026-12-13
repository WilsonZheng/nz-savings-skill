<div align="center">

# NZ Savings Skill

**Free, compliance-first New Zealand deal radar & price toolkit.**

[![CI](https://github.com/WilsonZheng/nz-savings-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/WilsonZheng/nz-savings-skill/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/downloads/)
[![No Paid APIs](https://img.shields.io/badge/APIs-No%20Paid%20APIs-brightgreen.svg)](#design-principles)

[English](README.md) | [简体中文](README.zh-CN.md)

</div>

## Why

New Zealand shoppers and AI assistants often lack a clean, zero-cost way to track local deals without brittle scrapers or paid APIs. **NZ Savings Skill** uses only official RSS feeds (Cheapies.nz) and manual open-data CSVs (MBIE Fuel), enforces strict politeness and circuit-breaking, and scores deals transparently.

## Features

| Feature | Command | Description |
| :--- | :--- | :--- |
| Deal Radar | `nz-savings deals` | Fetch, parse, score, and rank Cheapies.nz RSS feeds |
| Daily Digest | `nz-savings digest` | Merge `deals`, `groceries`, `fuel`, deduplicate, match watchlist |
| Fuel Monitor | `nz-savings fuel --csv` | Parse manually downloaded MBIE CC BY 4.0 NZ fuel CSVs |
| Landed Cost | `nz-savings landed` | `item + shipping + tax - promo` (cashback listed separately) |
| Unit Price | `nz-savings unit-price` | Normalize `500g`, `1kg`, `750ml`, `2L`, `6 pack` to `$/100g`, `$/100ml`, `$/each` |
| Watchlist | `nz-savings watch` | Local keyword & target-price watchlist in `~/.nz-savings` |
| Privacy | `nz-savings privacy delete-all` | Wipe all local SQLite observations, cache, and watchlist |

## Quick Start

```bash
git clone https://github.com/WilsonZheng/nz-savings-skill.git
cd nz-savings-skill

# Run CLI directly
PYTHONPATH=src python3 -m nz_savings deals --feed deals --min-score 45 --limit 10
PYTHONPATH=src python3 -m nz_savings digest --min-score 45 --limit 10
PYTHONPATH=src python3 -m nz_savings unit-price --price 5 --qty 500g
```

## Design Principles

1. **Compliance-First**: HTTPS-only, `robots.txt` checked, 6h cache, 12 requests/source/day cap, instant circuit-breaker on 403/429/CAPTCHA.
2. **No Scraping**: Never scrapes Grocer, Gaspy, PriceSpy, or `/goto/` redirects.
3. **Honest Unknowns**: Missing fields stay `None` (never inferred as `0`); `observed_low` is strictly `"lowest observed in last N days"`.
4. **Local-Only State**: All SQLite observations, cache, and `watchlist.json` live in `~/.nz-savings` (or `$NZ_SAVINGS_HOME`).

## Architecture

```mermaid
flowchart LR
  RSS["Cheapies.nz RSS (5 feeds)"] --> Fetcher["PoliteFetcher (6h cache, 12/day, robots.txt)"]
  CSV["Manual MBIE Fuel CSV"] --> Sources["sources.py"]
  Fetcher --> Sources
  Sources --> Pricing["pricing.py (NZD, conditions, unit/landed)"]
  Pricing --> Scoring["scoring.py (category thresholds, penalties)"]
  Scoring --> History["history.py (SQLite + watchlist.json)"]
  History --> CLI["cli.py (deals, digest, fuel, watch, privacy)"]
```

## Testing

```bash
python3 -m compileall -q src tests
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Roadmap

- [x] v0.1.0: Cheapies RSS, MBIE manual CSV, PoliteFetcher, scoring, SQLite history, CLI
- [ ] v0.2.0: Extended unit-price pack parsing & optional Markdown/JSON export templates

## Disclaimer

For personal, non-commercial use only. Prices and availability change rapidly; always verify on the merchant's site before purchasing.

## License

[MIT](LICENSE) © 2026 WilsonZheng

The MIT license applies only to the code; data copyrights belong to their respective sources, and this project does not distribute data.
