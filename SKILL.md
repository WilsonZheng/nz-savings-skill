---
name: nz-savings
description: Free New Zealand / Auckland money-saving and price-comparison skill. Use for daily deal digests, supermarket and retail price checks, landed-price maths with cashback kept separate, unit-price comparison, watchlists, and fuel-price trends. Compliance-first — no paid APIs, no scrapers, no bypassing logins or CAPTCHAs.
---

# 省钱 Skill · NZ Savings

Find real savings in Aotearoa New Zealand without paid APIs and without
fighting websites. Two compliant automated sources, everything else is
a disciplined browser workflow.

## Golden rules

1. **Search results are leads, not prices.** Never quote a search
   snippet as a current price. Open the merchant page and verify
   price, stock, shipping, conditions and deadline before recommending.
2. **Cashback is not a discount.** Report the landed price you pay
   today, and contingent cashback (ShopBack etc.) on a separate line
   with its exclusions. Never subtract it.
3. **Unknown stays unknown.** If shipping/tax/stock is not evidenced,
   say so. Never invent zeros to produce a tidy total.
4. **No fake "all-time lows".** Say "lowest observed in the last N
   days" with sample size. Under 90 days of observations, the phrase
   "史低 / all-time low" is banned.
5. **Respect refusals.** 403 / 429 / CAPTCHA / login wall = stop that
   source. No bypassing, no alternate-route scraping. See SOURCES.md.
6. **Private by default.** Watchlists, history and digests live on the
   user's machine only. Never commit or share them.
7. **Deadlines need provenance.** `expires_at` may only come from the
   feed expiry attribute, the original post, or a merchant page stating
   a deadline, with the source recorded. Otherwise it stays empty and
   output says 截止日未知 (deadline unknown) — never infer a date from
   publish date or promo cycles. Distinguish order / booking / use
   deadlines as the original wording does.
8. **Recheck the board daily.** On every refresh, boarded deals whose
   original post is now marked expired (or past expiry) drop off the
   same day. If the merchant page still lists the price, keep the lead
   only relabelled 原帖已标过期…活动状态未知，下单前再核对 — never as
   a normal live deal. Rechecks read public pages only; 403/429/CAPTCHA
   means stop and mark 未复检.
9. **Label the verification level.** Every deal shows 商家页已核对
   (date) / 仅原帖核对，商家页无法访问 / 优惠码/结账价未验证 /
   部分平台已核对. A blocked merchant page downgrades the level; it
   never triggers a bypass. Levels do not change the score.
10. **Show stated conditions.** Promo code, participating locations,
    benefit/points validity, per-customer limit, app-only and
    login-required (each −6) are surfaced in digest output whenever
    the original text states them; unstated stays unknown.
11. **MBIE is manual-CSV only.** Download `weekly-table.csv` in a
    browser weekly; digest states the data week and attribution. No
    fresh CSV for two weeks → digest says 油价数据缺席 with the last
    data week. No code path fetches MBIE/data.govt.nz automatically;
    during official publication pauses, never pass old data as current.
12. **History reviews filter first.** Any retrospective output drops
    expired/past-expiry items and undated stock (unless rechecked live)
    and states how many were filtered.

This repository is the single baseline: code, SKILL.md, SOURCES.md and
docs/ACCEPTANCE.md change together in the same commit.
Follow [local sync instructions](docs/LOCAL_SYNC.md) when updating an
installed copy; never replace its private state with repository files.

## Automated sources (scripts)

Run from the skill directory:

```bash
PYTHONPATH=src python3 -m nz_savings digest            # private daily digest
PYTHONPATH=src python3 -m nz_savings deals --feed groceries
PYTHONPATH=src python3 -m nz_savings deals --feed fuel
PYTHONPATH=src python3 -m nz_savings watch add "airpods" --max-price 250
PYTHONPATH=src python3 -m nz_savings landed --item 100 --shipping 10 --cashback-pct 10
PYTHONPATH=src python3 -m nz_savings unit-price --price 9 --qty 1kg
PYTHONPATH=src python3 -m nz_savings fuel --csv ~/Downloads/weekly-table.csv
```

The landed example leaves tax unknown and therefore withholds the total;
cashback remains separate. `watch add` accepts a search phrase plus
`--max-price`, or the existing `--name`, `--keywords`, `--target-price` flags.
Evergreen checks compare the candidate price with distinct dates in the
30 complete UTC days before today, before recording today's observation.

- **Cheapies RSS** — personal, non-commercial use; the script reads
  merchant discussion links only, never `/goto/` redirects or
  `/search/` paths, and scores by category threshold + community
  votes + expiry + conditions (member-only, min-spend, targeted…).
- **MBIE weekly fuel** — CC BY 4.0 NZ national averages. The MBIE and
  data.govt.nz sites bot-challenge scripts, so download
  `weekly-table.csv` in a browser weekly and parse it with
  `fuel --csv`. Always attribute MBIE and state the week; it is a
  trend signal, never a station price. For "where is fuel cheap near
  me", check the Gaspy app manually before driving.

## Manual browser workflows (no scrapers)

### Product price check （数码/家电/日用）
1. Search the exact model/SKU/barcode; collect candidates from
   PriceSpy NZ, PriceMe, PB Tech, JB Hi-Fi NZ, Noel Leeming,
   Harvey Norman, Mighty Ape, Chemist Warehouse, Bargain Chemist.
2. Open each merchant page: confirm exact variant (capacity, colour,
   parallel import), NZD price incl. GST, Auckland pickup stock,
   shipping to the user's area, promo conditions and end date.
3. Compute landed price with the `landed` command; add ShopBack
   cashback as a separate contingent line (check rate, cap and
   exclusions fresh — rates change).
4. Verdict format: buy / wait / not enough info, with the evidence
   and what would change the verdict. Compare against the observed
   history, not marketing RRP.

### Supermarket basket （超市整篮）
No compliant free API exists. For the user's 5–10 staple items:
compare unit prices ($/100g, $/100ml) on Woolworths / New World /
PAK'nSAVE / Chemist Warehouse pages, or check the Grocer app
manually. A 25–35% unit-price drop on staples is a strong deal;
"half price" on an inflated RRP is not. Don't split a basket across
stores if extra trips/fees eat the saving.

### Utilities, broadband, dining, flights (on demand, low frequency)
- Power/broadband: Powerswitch and Broadband Compare need the user's
  address/usage — ask, compute annual total cost incl. credits,
  contract and exit fees. Monthly at most; these are annual decisions.
- Dining/entertainment: First Table (new slots after midday),
  Bookme, GrabOne — verify date, party size, fees and exclusions.
- Flights: Beat That Flight / Cheapies travel posts are leads;
  verify live fares on the airline/Google Flights manually. Never
  automate Skyscanner (its terms forbid it).

## Deal quality bar

Push only: ≥50% off a credible reference, category-threshold deals
with community support, observed lows, NZ$150+ switching credits, or
genuinely free items of real value. Ordinary ~10% promos, evergreen
"sales" (same price ≥14 of last 30 days) and member/targeted offers
the user can't use are filtered or clearly labelled. An empty digest
is a valid digest — never pad it.
