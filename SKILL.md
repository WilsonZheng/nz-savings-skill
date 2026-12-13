---
name: nz-savings
description: Free, compliance-first New Zealand deal radar and price toolkit (Cheapies RSS + manual MBIE fuel CSV + manual browser workflows).
---

# NZ Savings Skill

## Golden Rules

1. **Search Snippets Are Leads Only**: Never treat search snippets or summaries as verified prices; confirm on the actual target page before quoting.
2. **Cashback Is Not a Price Deduction**: Never subtract cashback, rewards, or gift-card rebates from the checkout/sticker price.
3. **Honest Unknowns**: Never fabricate or infer missing shipping, GST/tax, or prices as `0`. Keep unknown fields as `None`.
4. **No "All-Time Low" Within 90 Days**: Do not label any price as an all-time low ("史低") without at least 90 days of verified local observation history.
5. **Stop Immediately When Blocked**: On HTTP `403`, `429`, CAPTCHA, Turnstile, `"Pardon Our Interruption"`, or login walls, stop immediately—never retry or bypass challenges.
6. **Local-Only Privacy**: Store all observations, cache, and `watchlist.json` strictly on the local machine in `~/.nz-savings` (or `$NZ_SAVINGS_HOME`).

## Automated Source Commands

```bash
PYTHONPATH=src python3 -m nz_savings deals --feed deals --min-score 45 --limit 10
PYTHONPATH=src python3 -m nz_savings digest --min-score 45 --limit 10
PYTHONPATH=src python3 -m nz_savings watch list
PYTHONPATH=src python3 -m nz_savings unit-price --price 5 --qty 500g
PYTHONPATH=src python3 -m nz_savings landed --item 100 --shipping 10 --tax 15
```

## Manual Browser & App Workflows

All retail, aggregator, utility, dining, and flight checks below are **manual-only** (open in your browser or mobile app; never automate or scrape):

1. **Electronics & General Retail Comparison**:
   - Check aggregators: **PriceSpy**, **PriceMe**.
   - Cross-check major retailers: **PB Tech**, **JB Hi-Fi**, **Noel Leeming**, **Mighty Ape**.
   - Compare landed cost (item + shipping + GST) using `nz_savings landed`.
2. **Supermarket Whole-Basket Comparison**:
   - Use the **Grocer App** manually to compare whole-basket totals across supermarkets.
   - Use `nz_savings unit-price` for per-100g / per-L unit-price checks.
3. **Fuel Prices**:
   - **Nearby stations**: Check the **Gaspy App** manually.
   - **National/regional trend**: Open the official **MBIE Weekly Fuel Price Monitoring** page in your browser, download the CSV manually, and parse it locally with attribution preserved:
     ```bash
     PYTHONPATH=src python3 -m nz_savings fuel --csv ~/Downloads/weekly-fuel-prices.csv
     ```
4. **Power & Broadband (On-Demand)**:
   - Compare plans manually on **Powerswitch** (electricity/gas) and **Broadband Compare** (fibre/wireless).
5. **Dining & Flight Leads**:
   - Check **First Table** and **Bookme** manually for dining/activity discounts.
   - Treat flight deal posts as leads only; verify final fares directly on airline/booking pages.
