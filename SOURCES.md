# Data Sources & Kill Criteria

## Source Classification

| Source | Type | Method | License / Terms | Status |
| :--- | :--- | :--- | :--- | :--- |
| Cheapies.nz (`deals`, `groceries`, `automotive`, `health-beauty`, `fuel`) | RSS Feed | Personal, non-commercial automation via `PoliteFetcher` (6h cache, max 12/day) | Personal, non-commercial use ([Terms](https://www.cheapies.nz/wiki/help:terms)) | Active |
| MBIE Weekly Fuel Price Monitoring | Open Data CSV | Manual browser download + local `parse_mbie_csv` | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) ([Source](https://www.mbie.govt.nz/building-and-energy/energy-and-natural-resources/energy-statistics-and-modelling/energy-statistics/weekly-fuel-price-monitoring/); weekly national average prices, may lag current pump prices; 4-week change calculated by this tool) | Active (Manual) |
| PriceSpy / PriceMe / PB Tech / JB Hi-Fi / Noel Leeming / Mighty Ape | Retail & Comparison | Manual browser check only | Terms unverified, disabled by default, manual workflow only (条款未核实，默认关闭，只走手动流程) | Manual Only |
| Powerswitch / Broadband Compare | Utilities Comparison | Manual browser check on demand | Terms unverified, disabled by default, manual workflow only (条款未核实，默认关闭，只走手动流程) | Manual Only |
| First Table / Bookme / Flight Leads | Dining & Travel | Manual browser check only | Terms unverified, disabled by default, manual workflow only (条款未核实，默认关闭，只走手动流程) | Manual Only |
| Grocer App / Gaspy App | Mobile / App Data | Manual app check only | Terms unverified, disabled by default, manual workflow only (条款未核实，默认关闭，只走手动流程) | Disabled by Default |
| Skyscanner / Amazon Bulk Scraping / Cashrewards / Paid APIs | Aggregators & Paid APIs | **Prohibited** | ToS / Cost / Access | Explicitly Excluded |

## Kill Criteria

A source is immediately disabled (circuit-broken) or removed if any of the following occur:

1. **Terms & Legal Notice**:
   - The provider updates its Terms of Service to prohibit automated access or data reuse -> **delete the offending integration code the same day** (当天删掉该源的代码).
   - A takedown or cease-and-desist request is received -> **delete the offending integration code the same day** (当天删掉该源的代码).
2. **Access & Anti-Bot Signals**:
   - HTTP `403` or `429` is returned.
   - Response contains CAPTCHA, Turnstile, `"Pardon Our Interruption"`, or a login wall.
   - `robots.txt` disallows the user agent or fails to load (fail-closed).
3. **Data Quality**:
   - Spot-check error rate (e.g., mismatched prices, broken parsing, stale/corrupted fields) exceeds acceptable thresholds -> disable the source until verified.

## Rate Limiting & Polite Fetching

- **Daily request cap**: Maximum 12 requests per source per day.
- **Cache TTL**: 6-hour local response cache under `~/.nz-savings/cache` (mode `0o700`).
