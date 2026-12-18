"""CLI entrypoint for NZ Savings Skill."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from nz_savings.fetching import FetchError, PoliteFetcher
from nz_savings.history import HistoryStore
from nz_savings.models import Deal
from nz_savings.pricing import landed_price, unit_price
from nz_savings.scoring import rank, score_deal
from nz_savings.sources import (
    CHEAPIES_FEEDS,
    fetch_cheapies_feed,
    mbie_fuel_status,
    parse_cheapies_rss,
    parse_mbie_csv,
)


def _format_deal_line(idx: int, deal: Deal) -> str:
    price_str = f"NZ${deal.price_nzd:.2f}" if deal.price_nzd is not None else "Price N/A"
    if deal.discount_pct is not None:
        price_str += f" ({deal.discount_pct:.0f}% off)"
    cond_str = f" [{', '.join(deal.conditions)}]" if deal.conditions else ""
    url_str = deal.deal_url or ""
    # Rules 1/3/4: deadline with provenance (or unknown), verification
    # level, and stated conditions are always shown, never hidden.
    extras = [deal.expiry_label, deal.verification_label]
    if deal.promo_code:
        extras.append(f"code: {deal.promo_code}")
    if deal.participating_locations:
        extras.append(deal.participating_locations)
    if deal.benefit_validity:
        extras.append(deal.benefit_validity)
    if deal.per_customer_limit:
        extras.append(deal.per_customer_limit)
    if deal.is_expired and deal.merchant_still_listed:
        # Rule 2: never present as a normal live deal.
        price_note = f"商家页核查时仍显示 NZ${deal.price_nzd:.2f}" if deal.price_nzd is not None else "商家页核查时仍在架"
        extras.append(f"原帖已标过期，{price_note}，活动状态未知，下单前再核对")
    extra_str = " | ".join(extras)
    return f"{idx}. **[{deal.score:.1f}]** {deal.title} — {price_str}{cond_str} ({deal.category}) [{extra_str}] {url_str}".strip()


def _cmd_deals(args: argparse.Namespace) -> int:
    if args.fixture:
        xml_text = Path(args.fixture).read_text(encoding="utf-8")
        deals = parse_cheapies_rss(xml_text, source_name=f"fixture:{args.feed}")
    else:
        fetcher = PoliteFetcher()
        deals = fetch_cheapies_feed(feed=args.feed, fetcher=fetcher)

    store = HistoryStore()
    for d in deals:
        item_key = (d.deal_url or d.title).strip().lower()
        evergreen = d.price_nzd is not None and store.is_evergreen(item_key, price_nzd=d.price_nzd)
        score_deal(d, is_evergreen=evergreen)
        if d.price_nzd is not None:
            store.record_observation(
                item_key=item_key,
                title=d.title,
                price_nzd=d.price_nzd,
                source=d.source,
            )
    ranked = rank(deals, min_score=args.min_score)[: args.limit]

    if args.json:
        print(json.dumps([d.to_dict() for d in ranked], indent=2))
    else:
        if not ranked:
            print(f"No non-expired deals >= {args.min_score} in feed '{args.feed}'.")
        for i, d in enumerate(ranked, 1):
            print(_format_deal_line(i, d))
    return 0


def _cmd_fuel(args: argparse.Namespace) -> int:
    result = parse_mbie_csv(args.csv)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"### MBIE Fuel Prices (Week ending {result['week_ending']})")
        print(f"Source: {result['attribution']}\n")
        for row in result["fuels"]:
            chg = f" (4w: {row['change_4w_nzd']:+.3f})" if row["change_4w_nzd"] is not None else ""
            print(f"- **{row['fuel']}**: NZ${row['price_nzd_per_l']:.3f}/L{chg}")
    return 0


def _cmd_landed(args: argparse.Namespace) -> int:
    res = landed_price(
        item=args.item,
        shipping=args.shipping,
        tax=args.tax,
        promo=args.promo,
        cashback_pct=args.cashback_pct,
        cashback_cap=args.cashback_cap,
    )
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        total_str = f"NZ${res['total_nzd']:.2f}" if res["total_nzd"] is not None else f"Unknown ({res['note']})"
        print(f"Landed total: {total_str}")
        if res["cashback_nzd"] is not None:
            print(f"Cashback (separate, not deducted): NZ${res['cashback_nzd']:.2f}")
    return 0


def _cmd_unit_price(args: argparse.Namespace) -> int:
    res = unit_price(args.price, args.qty)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"NZ${res['unit_price_nzd']:.2f} {res['unit']} ({res['quantity']} @ NZ${res['price_nzd']:.2f})")
    return 0


def _cmd_watch(args: argparse.Namespace) -> int:
    store = HistoryStore()
    if args.watch_cmd == "add":
        name = args.name or args.term
        if not name:
            raise ValueError("watch add requires a term or --name")
        entry = store.watch_add(
            name=name,
            keywords=args.keywords or [name],
            target_price_nzd=args.target_price,
            category=args.category,
        )
        print(json.dumps(entry, indent=2))
        return 0
    if args.watch_cmd == "remove":
        removed = store.watch_remove(args.name)
        print("Removed." if removed else "Not found.")
        return 0 if removed else 1
    if args.watch_cmd == "list":
        print(json.dumps(store.watch_list(), indent=2))
        return 0
    if args.watch_cmd == "matches":
        fetcher = PoliteFetcher()
        all_deals: list[Deal] = []
        for feed in ("deals", "groceries", "fuel"):
            try:
                all_deals.extend(fetch_cheapies_feed(feed, fetcher=fetcher))
            except FetchError as exc:
                print(f"Warning: {feed} failed: {exc}", file=sys.stderr)
        matches = store.watch_matches(all_deals)
        print(json.dumps([{"watch": m["watch"], "deal": m["deal"].to_dict()} for m in matches], indent=2))
        return 0
    return 1


def build_digest(
    feeds: tuple[str, ...] = ("deals", "groceries", "fuel"),
    min_score: float = 45.0,
    limit: int = 10,
    fuel_csv: Optional[str] = None,
    fetcher: Optional[PoliteFetcher] = None,
    store: Optional[HistoryStore] = None,
) -> dict:
    """Merge deals+groceries+fuel, deduplicate, match watchlist, and rank."""
    active_fetcher = fetcher or PoliteFetcher()
    active_store = store or HistoryStore()
    warnings: list[str] = []
    seen_keys: set[str] = set()
    merged: list[Deal] = []

    for feed in feeds:
        try:
            items = fetch_cheapies_feed(feed, fetcher=active_fetcher)
        except Exception as exc:
            warnings.append(f"Feed '{feed}' failed: {exc}")
            continue
        for d in items:
            dedup_key = (d.deal_url or d.title).strip().lower()
            if dedup_key in seen_keys:
                continue
            seen_keys.add(dedup_key)
            evergreen = d.price_nzd is not None and active_store.is_evergreen(dedup_key, price_nzd=d.price_nzd)
            score_deal(d, is_evergreen=evergreen)
            if d.price_nzd is not None:
                active_store.record_observation(
                    item_key=dedup_key,
                    title=d.title,
                    price_nzd=d.price_nzd,
                    source=d.source,
                )
            merged.append(d)

    ranked = rank(merged, min_score=min_score)[:limit]
    matches = active_store.watch_matches(merged)
    fuel_data = parse_mbie_csv(fuel_csv) if fuel_csv else None

    return {
        "top_deals": ranked,
        "watch_matches": matches,
        "fuel": fuel_data,
        "warnings": warnings,
    }


def _cmd_digest(args: argparse.Namespace) -> int:
    res = build_digest(min_score=args.min_score, limit=args.limit, fuel_csv=args.fuel_csv)
    if args.json:
        payload = {
            "top_deals": [d.to_dict() for d in res["top_deals"]],
            "watch_matches": [{"watch": m["watch"], "deal": m["deal"].to_dict()} for m in res["watch_matches"]],
            "fuel": res["fuel"],
            "warnings": res["warnings"],
        }
        print(json.dumps(payload, indent=2))
        return 0

    lines: list[str] = ["# NZ Savings Digest", ""]
    if res["warnings"]:
        lines.append("> **Warnings:** " + "; ".join(res["warnings"]))
        lines.append("")

    if res["watch_matches"]:
        lines.append("## Watchlist Matches")
        for m in res["watch_matches"]:
            d = m["deal"]
            lines.append(f"- **{m['watch']}**: {d.title} ({d.deal_url or ''})")
        lines.append("")

    lines.append(f"## Top Deals (min_score={args.min_score})")
    if not res["top_deals"]:
        lines.append("- No non-expired deals met the minimum score.")
    else:
        for i, d in enumerate(res["top_deals"], 1):
            lines.append(_format_deal_line(i, d))
    lines.append("")

    lines.append("## Fuel")
    lines.append(f"- {mbie_fuel_status(res['fuel'])}")
    if res["fuel"] and "缺席" not in mbie_fuel_status(res["fuel"]):
        lines.append(f"Week ending {res['fuel']['week_ending']} — {res['fuel']['attribution']}")
        for row in res["fuel"]["fuels"]:
            chg = f" (4w: {row['change_4w_nzd']:+.3f})" if row["change_4w_nzd"] is not None else ""
            lines.append(f"- **{row['fuel']}**: NZ${row['price_nzd_per_l']:.3f}/L{chg}")
    lines.append("")
    lines.append("_价格为 feed 线索，下单前请打开商家页核价。返现与实付价分开计算。_")

    print("\n".join(lines))
    return 0


def _cmd_privacy(args: argparse.Namespace) -> int:
    if args.privacy_cmd == "delete-all":
        store = HistoryStore()
        deleted = store.delete_all()
        print("All local NZ Savings data deleted." if deleted else "No local data found.")
        return 0
    return 1


def build_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser."""
    parser = argparse.ArgumentParser(prog="nz-savings", description="NZ Savings Skill CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    # deals
    p_deals = sub.add_parser("deals", help="Fetch and rank deals from a Cheapies RSS feed")
    p_deals.add_argument("--feed", default="deals", choices=list(CHEAPIES_FEEDS.keys()))
    p_deals.add_argument("--min-score", type=float, default=45.0)
    p_deals.add_argument("--limit", type=int, default=15)
    p_deals.add_argument("--json", action="store_true")
    p_deals.add_argument("--fixture", help="Path to local RSS XML fixture")
    p_deals.set_defaults(func=_cmd_deals)

    # fuel
    p_fuel = sub.add_parser("fuel", help="Parse manually downloaded MBIE fuel CSV")
    p_fuel.add_argument("--csv", required=True, help="Path to MBIE CSV file")
    p_fuel.add_argument("--json", action="store_true")
    p_fuel.set_defaults(func=_cmd_fuel)

    # landed
    p_landed = sub.add_parser("landed", help="Compute landed price")
    p_landed.add_argument("--item", type=float, required=True)
    p_landed.add_argument("--shipping", type=float, default=None)
    p_landed.add_argument("--tax", type=float, default=None)
    p_landed.add_argument("--promo", type=float, default=0.0)
    p_landed.add_argument("--cashback-pct", type=float, default=None)
    p_landed.add_argument("--cashback-cap", type=float, default=None)
    p_landed.add_argument("--json", action="store_true")
    p_landed.set_defaults(func=_cmd_landed)

    # unit-price
    p_unit = sub.add_parser("unit-price", help="Normalize unit price ($/100g, $/100ml, $/each)")
    p_unit.add_argument("--price", type=float, required=True)
    p_unit.add_argument("--qty", required=True, help="e.g. 500g, 1kg, 750ml, 2L, '6 pack'")
    p_unit.add_argument("--json", action="store_true")
    p_unit.set_defaults(func=_cmd_unit_price)

    # watch
    p_watch = sub.add_parser("watch", help="Manage local watchlist")
    watch_sub = p_watch.add_subparsers(dest="watch_cmd", required=True)
    p_w_add = watch_sub.add_parser("add")
    watch_name = p_w_add.add_mutually_exclusive_group(required=True)
    watch_name.add_argument("term", nargs="?", help="Watch name and default search phrase")
    watch_name.add_argument("--name")
    p_w_add.add_argument("--keywords", nargs="+", help="Search terms (default: watch name)")
    p_w_add.add_argument("--target-price", "--max-price", dest="target_price", type=float, default=None)
    p_w_add.add_argument("--category", default=None)
    p_w_rm = watch_sub.add_parser("remove")
    p_w_rm.add_argument("--name", required=True)
    watch_sub.add_parser("list")
    watch_sub.add_parser("matches")
    p_watch.set_defaults(func=_cmd_watch)

    # digest
    p_digest = sub.add_parser("digest", help="Generate markdown digest across deals, groceries, and fuel")
    p_digest.add_argument("--min-score", type=float, default=45.0)
    p_digest.add_argument("--limit", type=int, default=10)
    p_digest.add_argument("--fuel-csv", default=None)
    p_digest.add_argument("--json", action="store_true")
    p_digest.set_defaults(func=_cmd_digest)

    # privacy
    p_priv = sub.add_parser("privacy", help="Privacy controls")
    priv_sub = p_priv.add_subparsers(dest="privacy_cmd", required=True)
    priv_sub.add_parser("delete-all")
    p_priv.set_defaults(func=_cmd_privacy)

    return parser


def main(argv: Optional[list[str]] = None) -> int:
    """CLI main function."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))
