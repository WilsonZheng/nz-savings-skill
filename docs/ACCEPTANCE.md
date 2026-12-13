# Acceptance & Review Summary (v0.1.0)

## Three-Round Review Conclusions

1. **Compliance & Politeness**: Replaced any automated government portal fetching with manual CSV download (`parse_mbie_csv`) due to MBIE bot challenge; enforced HTTPS-only, `robots.txt`, 6h cache, 12/day cap, and instant circuit-breaker on 403/429/CAPTCHA.
2. **Pricing & Condition Accuracy**: Skipped `A$` in favour of `~NZ$`, excluded `$0 C&C` / `$99 order` thresholds from item prices, handled `Free:` vs `Get One Free`, and added EN/ZH condition detection.
3. **Honest Metrics & Scoring**: Unknown fields remain `None`; `observed_low` is strictly labeled `"lowest observed in last N days"`; expired deals score `0` and are excluded from `rank()`.

## Sample Validation Metrics

- **Feed sample**: 30 Cheapies RSS items evaluated
- **Price extraction**: 26/30 accurately extracted
- **Expired filtering**: 6/6 expired items correctly excluded
- **MBIE fuel**: Switched to manual CSV workflow after encountering bot challenge
- **Reliability disclaimer**: Do not claim long-term reliability until >= 50 samples and >= 1 week of continuous observation are recorded.
