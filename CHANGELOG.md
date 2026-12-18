# Changelog

## Unreleased — 2026-12-19

- Exclude added gift-card/bonus values from item prices while retaining
  purchased gift-card prices, cashback separation and pricebeat prices.
  Require word boundaries so "Widget" does not match "get".
- Judge evergreen status before recording in both deals and digest,
  using the candidate price across the 30 complete UTC days before today.
- Support the documented watch phrase / `--max-price` shorthand alongside
  the existing flags; fix source-tree PYTHONPATH and unit-price examples.
- Upgrade CI to checkout v7, setup-python v7 and gitleaks-action v3
  (Node 24), verified against official latest stable releases.
- Add private-state-preserving local skill sync instructions.
- Observation-review rules: deadline provenance (unknown stays
  unknown, order/booking/use semantics), daily board recheck against
  expired flags, verification-level labels, condition details
  (promo code, participating locations, benefit validity,
  per-customer limit; app-only/login-required conditions at −6 each),
  MBIE manual-CSV-only with explicit fuel-data-absence state, and
  history-review expiry filtering with filtered counts.
- Merged the parallel local/GitHub implementations into one baseline
  (GitHub scoring gates + local Chinese digest and disclaimer footer);
  removed the automated MBIE fetch path so code and docs agree.

## 0.1.0 — 2026-12-13

- Cheapies RSS deal scoring (category thresholds, votes, expiry,
  condition penalties, evergreen detection).
- Landed-price calculator with cashback hard-isolated.
- Unit-price normalisation ($/100g, $/100ml, $/each).
- Local watchlist + SQLite price history + private daily digest.
- MBIE weekly fuel CSV parser (CC BY 4.0 NZ, manual download).
- Polite fetcher: cache, daily caps, robots checks, circuit breaker.
- SKILL.md browser workflows for retailers, supermarkets, utilities.
