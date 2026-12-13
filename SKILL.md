---
name: nz-savings
description: Free, compliance-first New Zealand deal radar and price toolkit (Cheapies RSS + manual MBIE fuel CSV).
---

# NZ Savings Skill

## Golden Rules

1. **Compliance-First**: Only fetch official HTTPS RSS feeds (`cheapies.nz`). Never scrape Grocer, Gaspy, PriceSpy, or follow `/goto/` redirects.
2. **Respect Circuit Breakers**: On 403/429/CAPTCHA/"Pardon Our Interruption", stop immediately—never retry or bypass challenges.
3. **Honest Unknowns**: Never infer missing shipping, tax, or prices as `0`. Keep unknown fields as `None`.
4. **Local-Only Data**: Store observations, cache, and `watchlist.json` only in `~/.nz-savings` (or `$NZ_SAVINGS_HOME`).

## Automated Source Commands

```bash
PYTHONPATH=src python3 -m nz_savings deals --feed deals --min-score 45 --limit 10
PYTHONPATH=src python3 -m nz_savings digest --min-score 45 --limit 10
PYTHONPATH=src python3 -m nz_savings watch list
PYTHONPATH=src python3 -m nz_savings unit-price --price 5 --qty 500g
PYTHONPATH=src python3 -m nz_savings landed --item 100 --shipping 10 --tax 15
```

## Manual Browser Workflow (MBIE Fuel & Blocked Sites)

1. Open the official MBIE Weekly Fuel Price Monitoring page in your browser and download the CSV manually.
2. Parse it locally with attribution preserved:
   ```bash
   PYTHONPATH=src python3 -m nz_savings fuel --csv ~/Downloads/weekly-fuel-prices.csv
   ```
3. Never automate bypassing bot challenges on government or retail portals.
