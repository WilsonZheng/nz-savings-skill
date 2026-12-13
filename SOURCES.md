# Data Sources & Kill Criteria

## Source Classification

| Source | Type | Method | License / Terms | Status |
| :--- | :--- | :--- | :--- | :--- |
| Cheapies.nz (`deals`, `groceries`, `automotive`, `health-beauty`, `fuel`) | RSS Feed | `PoliteFetcher` (6h cache, 12/day) | Public RSS | Active |
| MBIE Weekly Fuel Price Monitoring | Open Data CSV | Manual download + `parse_mbie_csv` | CC BY 4.0 NZ | Active (Manual) |
| Grocer / Gaspy / PriceSpy | Retail/Aggregator | **Prohibited** | Anti-scraping / ToS | Excluded |

## Kill Criteria

A source is immediately disabled (circuit-broken) if:
- HTTP `403` or `429` is returned.
- Response contains CAPTCHA, Turnstile, or `"Pardon Our Interruption"`.
- `robots.txt` disallows the user agent.
- Daily request count reaches 12 for that source.
