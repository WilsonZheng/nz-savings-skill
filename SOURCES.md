# Data sources & compliance

Every source is classified before any code touches it.
**Unknown permission = automated access off.** Robots.txt is a
crawling signal, not a content licence; terms govern.

The 2026-12-19 parser/history fixes retain this source boundary: Cheapies
RSS only for automated deals, MBIE CSV manually downloaded and parsed
locally. No merchant scraper, paid source, or refusal bypass was added.

| Source | Mode | Terms / licence (checked 2026-12-13) | Frequency |
|---|---|---|---|
| Cheapies (ChoiceCheapies) RSS `cheapies.nz/deals/feed`, category & tag feeds | **Automated** | Terms: individual consumer use is **non-commercial**. Personal use only. Robots disallows `/search/` and `/goto/` — this project never requests them and never follows affiliate redirects. | Cached 6h, ≤12 req/day/source |
| MBIE weekly fuel price monitoring | **Manual download + local parse** (`fuel --csv`) | **CC BY 4.0 NZ** — attribution required, week must be stated. MBIE and data.govt.nz serve bot challenges to scripts and catalogue robots disallows `/api/`; we do not fight WAFs, so the CSV is downloaded in a browser weekly; no automated fetch path exists in code. If no fresh CSV is provided for two weeks the digest states 油价数据缺席 with the last data week instead of reusing stale numbers. | Weekly (manual) |
| PriceSpy NZ, PriceMe, PB Tech, JB Hi-Fi NZ, Noel Leeming, Harvey Norman, Mighty Ape, Chemist Warehouse, Bargain Chemist, supermarkets | Manual browser check | No automation permission established. Human/agent browsing of public pages, one product at a time. | On demand |
| Grocer.nz, Gaspy | Manual app/web check | No licence for scripted reuse found; Grocer prices are themselves collected from retailers. Default off for automation. Written permission from the developer would change this. | On demand |
| ShopBack NZ | Optional, user's own account via Muse connector | Cashback is contingent: tracking, category caps, exclusions, confirmation delay. Always reported separately from landed price. | On demand |
| Powerswitch, Broadband Compare, MoneyHub | Manual browser check | Need address/usage for accurate quotes; comparison sites may earn commissions — cross-check with provider pages. | Monthly / on demand |
| First Table, Bookme, GrabOne, Beat That Flight | Manual browser check | Leads only; verify live availability and fees. | On demand |
| Skyscanner, Amazon AU (bulk) | **Excluded** | Skyscanner terms forbid unauthorised automated scanning. Amazon: single-item manual check only, incl. NZ GST/shipping landed maths. | — |
| Cashrewards NZ | **Excluded** | Offers stopped September 2025. Old articles still circulate; do not use. | — |
| Paid APIs (Keepa, PriceSpy resellers, …) | **Excluded** | This project is all-free by design. | — |

## Kill criteria — remove a source the same day if:

- its terms change to forbid automated access or reuse;
- the operator asks us to stop;
- it returns 403 / 429 / CAPTCHA / login wall (the fetcher disables
  it automatically and never retries around a refusal);
- a 20-item spot check shows >20% of prices wrong by >5%.

## Data handling

- The repository contains **code and synthetic test fixtures only** —
  no scraped content, no cached feeds, no real price dumps.
- Runtime state (cache, price history, watchlist) lives in
  `~/.nz-savings/` on the user's machine, is git-ignored, and can be
  wiped with `nz_savings privacy delete-all`.
- The MIT licence covers this project's code only. Deal content
  belongs to its posters/merchants; MBIE data remains CC BY 4.0 NZ
  with attribution.
- Commercial use of third-party sources is the operator's own
  responsibility; this tool is built for personal use.
