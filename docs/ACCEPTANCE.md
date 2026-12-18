# Acceptance notes

Honest validation log. Small samples are reported as small samples —
no reliability claims beyond what was actually observed.

## Design review (2026-12-13)

Three independent reviewers (engineering, NZ source coverage,
adversarial/compliance) reviewed the plan over three rounds.
Consensus changes adopted: cashback hard-isolated from landed price,
unknown fields never inferred, "all-time low" banned under 90 days of
observations, category-specific thresholds, evergreen-promo
detection, repo contains code + synthetic fixtures only, per-source
compliance classification with kill criteria, MVP cut to two
compliant automated sources plus manual browser workflows.

## Live feed sample (2026-12-13, Cheapies deals feed)

- 30 items parsed; votes present on 30/30, expiry on 18/30.
- Price extracted on 26/30. The 4 without a single price genuinely
  had none in the title (BOGOF, referral, multi-item bundles).
- 6 expired items correctly excluded from recommendations.
- Bugs found by this sample and fixed before release: feed votes/
  expiry live in `ozb:meta` attributes (its `url` is an image, its
  `link` is the `/goto/` redirect — both now ignored); `$0 C&C` and
  `$99 order` thresholds no longer parsed as prices; A$ amounts no
  longer treated as NZD; discount ranges use the lower bound;
  member-only detection covers `[Rebel Members]` style tags;
  tiny-saving and shipping-dwarfs-item penalties added.
- Ranked output at threshold 45: 6 deals, none expired, conditions
  labelled. Free items with strong community votes rank top; a free
  $1.59 game is penalised to the threshold line.

## Fuel source

MBIE weekly data is CC BY 4.0 NZ, but both mbie.govt.nz and
catalogue.data.govt.nz serve bot challenges to scripts (and the
catalogue robots.txt disallows `/api/`). Per kill criteria we do not
fight the WAF: `fuel --csv` parses a browser-downloaded
`weekly-table.csv`. The digest degrades gracefully and says so.

## Gates before calling it "reliable"

- [ ] ≥50 manually verified samples across ≥3 merchants
      (electronics hard-match precision ≥95%; supermarket soft-match
      usability ≥85%, reported with denominators).
- [ ] One week of live digests with false-positive log
      (member-only / min-spend / sold-out posts that scored high).
- [ ] Until then: observation results only, no reliability claim.

## Observation review (2026-12-19, one day early)

- 50-sample scorecard (2026-12-14): verified 8 / expired 10 /
  unverifiable 32; same-day 31 items had none expired, ~16% confirmed
  on merchant pages. Public wording stays at "reliable leads, check
  before ordering" — never verified/real-time/all-time-low.
- Board recheck (2026-12-18 digest, 8 items): verified 2 / expired 1 /
  unverifiable 5 (3 partly verified); no wrong prices found, feed
  reconciliation 8/8; 3 of 8 deadlines were wrong or unsourced.
- Rules adopted from that review: deadline provenance + unknown
  labelling, daily expired recheck, verification levels, condition
  details (code/locations/benefit validity/limit, app-only and
  login-required −6 each), MBIE manual-CSV-only with honest absence,
  single-baseline merge of the local and GitHub implementations
  (GitHub scoring gates + local Chinese digest/footer), and
  history-review expiry filtering. Offline tests: 34 passing.

## Parser/history follow-up (2026-12-19)

- Synthetic regressions cover an added gift card preceding the item
  price, a purchased gift card plus bonus, cashback, pricebeat and the
  "Widget" / "get" word-boundary counterexample.
- Both deals and digest check the candidate price before recording it.
  Tests cover first appearance, repeated same-day runs, 13 prior dates
  plus today, 14 prior dates with the full 25-point penalty, a new lower
  price, distinct-day counting and both ends of the 30-prior-UTC-date
  window. Today and future timestamps are excluded.
- Offline suite: 45 passing; source-tree compilation passes. Documented
  README (both languages) and SKILL.md CLI examples parse; watch shorthand,
  legacy watch flags and landed calculations execute against isolated state.
- A fresh isolated live digest read only the three existing Cheapies RSS
  feeds: 6 Top entries, no feed warnings, no merchant-page verification.
  The reported smartwatch lead was present and its added gift-card value
  was excluded from the item price. Fuel was honestly absent without a
  manually supplied CSV. Runtime output and cache remain outside the repo.
- Official latest stable action releases checked on 2026-12-19:
  [checkout v7.0.1](https://github.com/actions/checkout/releases/tag/v7.0.1),
  [setup-python v7.1.0](https://github.com/actions/setup-python/releases/tag/v7.1.0),
  [gitleaks-action v3.0.0](https://github.com/gitleaks/gitleaks-action/releases/tag/v3.0.0).
  CI now uses majors v7/v7/v3. All three action manifests declare Node 24;
  Python 3.10/3.12 and the personal-account secret scan remain the checks.
- [Local sync instructions](LOCAL_SYNC.md) copy the reported Git commit
  while preserving watchlists, observation history, cache and manual CSVs.
  The installed destination must be selected explicitly; it is not inferred
  from a private runtime directory.
