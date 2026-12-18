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
