<div align="center">

# 🐼 省钱 Skill · NZ Savings Skill

**A free, compliance-first money-saving skill for Aotearoa New Zealand.**
**全免费、合规优先的新西兰日常省钱比价 Skill。**

Daily deal radar · landed-price maths · unit-price comparison · watchlist · fuel trends
每日神价雷达 · 落地价计算 · 单位价比价 · 关注清单 · 油价趋势

[![CI](https://github.com/WilsonZheng/nz-savings-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/WilsonZheng/nz-savings-skill/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](pyproject.toml)
[![No paid APIs](https://img.shields.io/badge/Paid%20APIs-none-brightgreen.svg)](SOURCES.md)

[中文说明](README.zh-CN.md) · [Skill guide](SKILL.md) · [Sources & compliance](SOURCES.md) · [Acceptance notes](docs/ACCEPTANCE.md)

</div>

---

## Why this exists

Most "deal" tools either charge for API access, scrape sites that
never agreed to it, or shout about fake half-price theatre. This
project takes the opposite bet:

- **All free.** No paid APIs, no keys, no subscriptions. Python
  standard library only.
- **Compliance-first.** Every data source is classified in
  [SOURCES.md](SOURCES.md) before code touches it. Unknown permission
  means automation stays off. A 403/CAPTCHA disables a source — we
  never route around a refusal.
- **Honest maths.** Cashback is never subtracted from the price you
  pay today. Unknown shipping means the total is withheld, not
  invented. "All-time low" is banned until 90 days of observations
  exist.
- **Built for NZ.** NZD everywhere, Auckland-first, category-aware
  thresholds — a 30% unit-price drop on groceries is a real deal;
  50% off an inflated RRP is not.

## What it does

| Capability | How |
|---|---|
| 🔥 Daily deal digest | Cheapies RSS scored by category threshold, community votes, expiry and conditions (member-only / min-spend / targeted offers are penalised, expired deals excluded) |
| 🧮 Landed price | Item + shipping + tax − promo, with contingent cashback reported separately |
| ⚖️ Unit price | Normalises $/100g, $/100ml, $/each so pack sizes compare fairly |
| 🎯 Watchlist | Local-only terms + max price; digest flags matches |
| 📉 Price history | Local SQLite observations; evergreen-promo detection (same price ≥14 of last 30 days) |
| ⛽ Fuel trend | MBIE weekly national averages (CC BY 4.0 NZ), parsed from a manually downloaded CSV |
| 🛒 Browser workflows | SKILL.md playbooks for PriceSpy/PriceMe/retailers, supermarket baskets, power/broadband, dining and flights — manual verification, no scrapers |

## Quick start

```bash
git clone https://github.com/WilsonZheng/nz-savings-skill.git
cd nz-savings-skill

PYTHONPATH=src python3 -m nz_savings digest
PYTHONPATH=src python3 -m nz_savings deals --feed groceries --limit 10
PYTHONPATH=src python3 -m nz_savings watch add "airpods" --max-price 250
PYTHONPATH=src python3 -m nz_savings landed --item 100 --shipping 10 --cashback-pct 10
PYTHONPATH=src python3 -m nz_savings unit-price --price 9 --qty 1kg
```

As a **Muse skill**, drop this folder into your custom skills
directory and ask things like “查本周超市半价”, “搜某款数码史低” or
“看宽带电费返现” — [SKILL.md](SKILL.md) teaches the agent the
verification workflow.

Keep an installed skill on the same commit using the
[local sync instructions](docs/LOCAL_SYNC.md), which preserve private state.
The landed example intentionally leaves tax unknown, so its total stays
unknown and cashback is shown separately. Supply `--tax 0` only when the
item price is confirmed to include all applicable tax.

## Design principles

1. **Search snippets are leads, not prices.** Verify on the merchant
   page before recommending anything.
2. **An empty digest is a valid digest.** No padding with 10%-off noise.
3. **Private by default.** Watchlist, history and cache live in
   `~/.nz-savings/` on your machine. The repo contains code and
   synthetic fixtures only — never scraped data.
   Wipe everything with `PYTHONPATH=src python3 -m nz_savings privacy delete-all`.
4. **Polite by construction.** 6-hour cache, daily request caps,
   robots checks, honest User-Agent, circuit breaker on refusals.

## Architecture

```mermaid
flowchart LR
    A[Cheapies RSS<br/>personal use] --> F[Polite fetcher<br/>cache · caps · robots · breaker]
    B[MBIE weekly CSV<br/>CC BY 4.0 · manual download] --> F
    F --> S[Scoring<br/>category thresholds · votes<br/>conditions · evergreen check]
    S --> D[Private daily digest]
    S --> H[(Local history<br/>SQLite, never leaves machine)]
    W[Watchlist] --> D
    M[Manual browser checks<br/>PriceSpy · retailers · supermarkets] --> L[Landed price<br/>cashback separate]
```

## Testing

Offline by construction — the test suite disables sockets:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Live validation notes (sample sizes, extraction accuracy, known
limits) are recorded honestly in [docs/ACCEPTANCE.md](docs/ACCEPTANCE.md).

## Roadmap

- [ ] One-week live observation log with false-positive tracking
- [ ] Stats NZ food-price benchmark as a "is this actually cheap?" reference
- [ ] Optional Grocer/Gaspy automation **if** written permission is obtained
- [ ] More category feeds and Auckland-specific filters

## Disclaimer

Prices change fast and community deal posts can be wrong — always
verify on the merchant page before buying. This is a personal-use
tool, not financial advice. Third-party content belongs to its
owners; see [SOURCES.md](SOURCES.md). Commercial use of third-party
sources is your own responsibility.

## License

[MIT](LICENSE) for this project's code. Data remains under its
owners' terms (MBIE data: CC BY 4.0 NZ with attribution).
