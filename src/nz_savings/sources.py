"""Official RSS feed and manual CSV parsers (Cheapies NZ & MBIE Fuel)."""

from __future__ import annotations

import csv
import io
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlparse

from nz_savings.fetching import PoliteFetcher
from nz_savings.models import Deal
from nz_savings.pricing import detect_conditions, parse_prices

CHEAPIES_FEEDS: dict[str, str] = {
    "deals": "https://www.cheapies.nz/deals/feed",
    "groceries": "https://www.cheapies.nz/cat/groceries/feed",
    "automotive": "https://www.cheapies.nz/cat/automotive/feed",
    "health-beauty": "https://www.cheapies.nz/cat/health-beauty/feed",
    "fuel": "https://www.cheapies.nz/tag/fuel/feed",
}

MBIE_ATTRIBUTION = (
    "Ministry of Business, Innovation and Employment (MBIE) — Weekly Fuel Price Monitoring "
    "(CC BY 4.0: https://creativecommons.org/licenses/by/4.0/, "
    "Source: https://www.mbie.govt.nz/building-and-energy/energy-and-natural-resources/"
    "energy-statistics-and-modelling/energy-statistics/weekly-fuel-price-monitoring/; "
    "weekly national average prices, may lag current pump prices; "
    "4-week change calculated by this tool)"
)

_IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg")


def _sanitize_cheapies_deal_url(raw_url: Optional[str]) -> Optional[str]:
    if not raw_url or not raw_url.strip():
        return None
    url = raw_url.strip()
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme in ("http", "https") and host in ("cheapies.nz", "www.cheapies.nz"):
        if parsed.path.startswith("/node/"):
            return url
    return None


def _sanitize_merchant_url(raw_url: Optional[str]) -> Optional[str]:
    if not raw_url or not raw_url.strip():
        return None
    url = raw_url.strip()
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in ("http", "https") or not host:
        return None
    if host in ("cheapies.nz", "www.cheapies.nz", "files.cheapies.nz"):
        return None
    if parsed.path.lower().endswith(_IMAGE_EXTS):
        return None
    return url

_EXPIRED_TITLE_RE = re.compile(r"\[(?:expired|oos|out\s+of\s+stock)\]", re.IGNORECASE)


def _to_iso_utc(raw: Optional[str]) -> Optional[str]:
    if not raw or not raw.strip():
        return None
    text = raw.strip()
    try:
        dt = parsedate_to_datetime(text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except (TypeError, ValueError):
        pass
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except ValueError:
        return None


def _safe_int(val: Optional[str]) -> Optional[int]:
    if val is None or val == "":
        return None
    try:
        return int(val)
    except ValueError:
        return None


def parse_cheapies_rss(xml_text: str, source_name: str = "cheapies:deals") -> list[Deal]:
    """Parse Cheapies.nz RSS XML into Deal objects.

    deal_url only keeps cheapies.nz/node/... URLs (/goto/ or other links become None).
    merchant_url is extracted from ozb:meta url only when it is an external http(s) non-image URL.
    """
    root = ET.fromstring(xml_text)
    now_iso = datetime.now(timezone.utc).isoformat()
    deals: list[Deal] = []

    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        deal_url = _sanitize_cheapies_deal_url(item.findtext("link"))
        merchant_url: Optional[str] = None
        pub_raw = item.findtext("pubDate")
        published_at = _to_iso_utc(pub_raw)
        desc = (item.findtext("description") or "").strip()

        votes_pos: Optional[int] = None
        votes_neg: Optional[int] = None
        expires_at: Optional[str] = None
        expired_flag: Optional[bool] = None

        for child in item:
            tag_lower = child.tag.lower()
            if tag_lower.endswith("}meta") or tag_lower == "ozb:meta" or tag_lower == "meta":
                attrib = child.attrib
                votes_pos = _safe_int(attrib.get("votes-pos"))
                votes_neg = _safe_int(attrib.get("votes-neg"))
                if "url" in attrib and merchant_url is None:
                    merchant_url = _sanitize_merchant_url(attrib.get("url"))
                if "expiry" in attrib:
                    expires_at = _to_iso_utc(attrib.get("expiry"))
                if "expired" in attrib:
                    expired_flag = attrib.get("expired", "").lower() in ("1", "true", "yes")

        if _EXPIRED_TITLE_RE.search(title):
            expired_flag = True

        prices = parse_prices(title)
        conditions = detect_conditions(f"{title} {desc}")

        deals.append(
            Deal(
                title=title,
                source=source_name,
                deal_url=deal_url,
                merchant_url=merchant_url,
                merchant=None,
                category=None,
                price_nzd=prices["price_nzd"],
                was_price_nzd=prices["was_price_nzd"],
                discount_pct=prices["discount_pct"],
                shipping_nzd=prices["shipping_nzd"],
                currency="NZD" if prices["price_nzd"] is not None else None,
                votes_pos=votes_pos,
                votes_neg=votes_neg,
                published_at=published_at,
                expires_at=expires_at,
                expired=expired_flag,
                conditions=conditions,
                checked_at=now_iso,
                confidence="rss",
            )
        )
    return deals


def fetch_cheapies_feed(
    feed: str = "deals",
    fetcher: Optional[PoliteFetcher] = None,
) -> list[Deal]:
    """Fetch and parse one of the 5 Cheapies.nz RSS feeds."""
    if feed not in CHEAPIES_FEEDS:
        raise ValueError(f"Unknown feed '{feed}'. Choose from: {', '.join(CHEAPIES_FEEDS)}")
    active_fetcher = fetcher or PoliteFetcher()
    xml_text = active_fetcher.fetch(CHEAPIES_FEEDS[feed], source=f"cheapies:{feed}")
    return parse_cheapies_rss(xml_text, source_name=f"cheapies:{feed}")


def _pick_col(fieldnames: list[str], candidates: tuple[str, ...]) -> Optional[str]:
    norm_map = {re.sub(r"[^a-z0-9]", "", col.lower()): col for col in fieldnames}
    for cand in candidates:
        key = re.sub(r"[^a-z0-9]", "", cand.lower())
        if key in norm_map:
            return norm_map[key]
    return None


def parse_mbie_csv(csv_source: str) -> dict[str, Any]:
    """Parse a manually downloaded MBIE weekly fuel price CSV file or CSV text.

    Converts cents to NZD dollars, computes 4-week change per fuel type,
    and includes CC BY 4.0 NZ attribution and week_ending.
    """
    path = Path(csv_source)
    if path.exists() and path.is_file():
        text = path.read_text(encoding="utf-8-sig")
    else:
        text = csv_source

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("MBIE CSV has no header row.")

    date_col = _pick_col(reader.fieldnames, ("week_ending", "weekending", "date", "week"))
    fuel_col = _pick_col(reader.fieldnames, ("fuel_type", "fuel", "product", "grade"))
    price_col = _pick_col(
        reader.fieldnames,
        ("retail_price_nzd_cents", "retail_price", "price_cents", "price", "cents", "value"),
    )

    if not (date_col and fuel_col and price_col):
        raise ValueError(
            f"Could not identify required columns (date/fuel/price) in: {reader.fieldnames}"
        )

    by_fuel: dict[str, list[tuple[str, float]]] = {}
    all_dates: list[str] = []

    for row in reader:
        raw_date = (row.get(date_col) or "").strip()
        raw_fuel = (row.get(fuel_col) or "").strip()
        raw_price = (row.get(price_col) or "").strip()
        if not raw_date or not raw_fuel or not raw_price:
            continue
        try:
            val = float(raw_price)
        except ValueError:
            continue
        # Convert cents to dollars if value looks like cents (> 20)
        dollars = round(val / 100.0, 3) if val > 20.0 else round(val, 3)
        by_fuel.setdefault(raw_fuel, []).append((raw_date, dollars))
        all_dates.append(raw_date)

    if not by_fuel:
        raise ValueError("No valid fuel price rows found in MBIE CSV.")

    week_ending = max(all_dates)
    fuels: list[dict[str, Any]] = []
    for fuel_name, entries in sorted(by_fuel.items()):
        entries.sort(key=lambda x: x[0])
        latest_date, latest_price = entries[-1]
        prev_idx = max(0, len(entries) - 5)
        prev_price = entries[prev_idx][1]
        change_4w = round(latest_price - prev_price, 3) if len(entries) >= 2 else None
        fuels.append(
            {
                "fuel": fuel_name,
                "week_ending": latest_date,
                "price_nzd_per_l": latest_price,
                "change_4w_nzd": change_4w,
            }
        )

    return {
        "attribution": MBIE_ATTRIBUTION,
        "week_ending": week_ending,
        "fuels": fuels,
    }
