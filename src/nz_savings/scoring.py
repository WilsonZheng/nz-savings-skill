"""Category classification, deal scoring, and ranking."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Optional

from nz_savings.models import Deal, _parse_iso_datetime

CATEGORY_THRESHOLDS: dict[str, int] = {
    "groceries": 25,
    "health": 30,
    "electronics": 20,
    "gaming": 30,
    "fashion": 40,
    "home": 35,
    "dining": 30,
    "travel": 15,
    "automotive": 15,
    "telecom": 40,
    "default": 35,
}

CONDITION_PENALTIES: dict[str, int] = {
    "targeted": 15,
    "min_spend": 10,
    "member_only": 8,
    "signup_required": 6,
    "in_store_only": 6,
    "limited_stock": 4,
    "code_required": 2,
    "app_only": 6,
    "login_required": 6,
}

# Ordered intentionally: telecom & travel BEFORE electronics so eSIM/mobile plans stay in telecom/travel.
_CATEGORY_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("telecom", re.compile(r"\b(?:esim|sim\s*card|mobile\s*plan|prepay|broadband|fibre|spark|one\s*nz|2degrees|skinny|kogan\s*mobile|roaming)\b", re.IGNORECASE)),
    ("travel", re.compile(r"\b(?:flight|air\s*new\s*zealand|jetstar|hotel|booking\.com|expedia|travel|cruise|rental\s*car)\b", re.IGNORECASE)),
    ("automotive", re.compile(r"\b(?:repco|supercheap\s*auto|tyre|tire|motor\s*oil|wiper|dashcam|fuel|petrol|diesel|gull|z\s*energy|bp)\b", re.IGNORECASE)),
    ("groceries", re.compile(r"\b(?:woolworths|countdown|pak'?n'?save|new\s*world|grocery|groceries|chocolate|coffee|milk|cheese|snack|tea)\b", re.IGNORECASE)),
    ("health", re.compile(r"\b(?:chemist\s*warehouse|pharmacy|vitamin|supplement|skincare|sunscreen|toothpaste|shampoo|health|beauty)\b", re.IGNORECASE)),
    ("gaming", re.compile(r"\b(?:ps5|playstation|xbox|nintendo|switch|steam|epic\s*games|game\s*pass|gaming)\b", re.IGNORECASE)),
    ("electronics", re.compile(r"\b(?:pb\s*tech|noel\s*leeming|jb\s*hi-?fi|laptop|monitor|ssd|nvme|headphones|earbuds|usb-?c|charger|tv|iphone|ipad|samsung|garmin)\b", re.IGNORECASE)),
    ("fashion", re.compile(r"\b(?:merino|icebreaker|kathmandu|macpac|nike|adidas|asics|shoes|jacket|hoodie|jeans|apparel|clothing)\b", re.IGNORECASE)),
    ("home", re.compile(r"\b(?:kmart|briscoes|mitre\s*10|bunnings|farmers|vacuum|air\s*fryer|mattress|towel|kitchen|appliance)\b", re.IGNORECASE)),
    ("dining", re.compile(r"\b(?:uber\s*eats|doordash|kfc|mcdonald'?s|domino'?s|pizza|burger|restaurant|cafe|coffee\s*club|dining)\b", re.IGNORECASE)),
]


def classify_category(deal: Deal) -> str:
    """Classify deal category; travel/telecom are checked before electronics."""
    if deal.category and deal.category.lower() in CATEGORY_THRESHOLDS:
        return deal.category.lower()
    text = f"{deal.title} {deal.merchant or ''}"
    for cat, pattern in _CATEGORY_RULES:
        if pattern.search(text):
            return cat
    return "default"


def score_deal(deal: Deal, is_evergreen: bool = False) -> Deal:
    """Compute score (0-100) and populate deal.score and deal.score_reasons."""
    reasons: list[str] = []

    if deal.is_expired:
        deal.score = 0.0
        deal.score_reasons = ["expired: 0"]
        return deal

    category = classify_category(deal)
    deal.category = category
    threshold = CATEGORY_THRESHOLDS.get(category, CATEGORY_THRESHOLDS["default"])

    score = 0.0

    # Base discount / free score
    if deal.price_nzd == 0.0:
        score += 38.0
        reasons.append("free item base: +38")
    elif deal.discount_pct is not None:
        if deal.discount_pct >= threshold:
            # 35 base for meeting threshold + up to 25 bonus for deeper discount
            bonus = min(25.0, (deal.discount_pct - threshold) * 0.8)
            pts = round(35.0 + bonus, 1)
            score += pts
            reasons.append(f"discount {deal.discount_pct:.0f}% >= {category} threshold {threshold}%: +{pts}")
        else:
            ratio = max(0.0, deal.discount_pct / threshold)
            pts = round(25.0 * ratio, 1)
            score += pts
            reasons.append(f"discount {deal.discount_pct:.0f}% < {category} threshold {threshold}%: +{pts}")
    else:
        score += 20.0
        reasons.append("no discount% (neutral base): +20")

    # Community votes
    pos = deal.votes_pos or 0
    neg = deal.votes_neg or 0
    net_votes = pos - neg
    if net_votes > 0:
        vote_pts = min(25.0, net_votes * 1.5)
        score += vote_pts
        reasons.append(f"community votes (+{pos}/-{neg}): +{vote_pts:.1f}")
    elif net_votes < 0:
        vote_pen = min(15.0, abs(net_votes) * 2.0)
        score -= vote_pen
        reasons.append(f"negative votes (+{pos}/-{neg}): -{vote_pen:.1f}")

    # Expiring within 48h bonus
    exp_dt = _parse_iso_datetime(deal.expires_at)
    if exp_dt is not None:
        hours_left = (exp_dt - datetime.now(timezone.utc)).total_seconds() / 3600.0
        if 0 < hours_left <= 48:
            score += 5.0
            reasons.append("expiring within 48h: +5")

    # Absolute saving adjustments
    if deal.price_nzd is not None and deal.was_price_nzd is not None:
        saving = deal.was_price_nzd - deal.price_nzd
        if saving < 2.0:
            score -= 12.0
            reasons.append(f"small saving (${saving:.2f} < $2): -12")
        elif saving >= 100.0:
            score += 6.0
            reasons.append(f"large saving (${saving:.2f} >= $100): +6")

    # Shipping > 50% of item price penalty
    if (
        deal.price_nzd is not None
        and deal.price_nzd > 0
        and deal.shipping_nzd is not None
        and deal.shipping_nzd > deal.price_nzd * 0.5
    ):
        score -= 12.0
        reasons.append("shipping > 50% of price: -12")

    # Condition penalties
    for cond in deal.conditions:
        pen = CONDITION_PENALTIES.get(cond)
        if pen:
            score -= pen
            reasons.append(f"condition {cond}: -{pen}")

    # Evergreen penalty
    if is_evergreen:
        score -= 25.0
        reasons.append("evergreen (same price >=14d in 30d): -25")

    # Eligibility gate: no verifiable price or discount cannot pass min_score=45 on votes alone
    if deal.price_nzd is None and deal.discount_pct is None:
        if score > 35.0:
            score = 35.0
        reasons.append("no verifiable price or discount (capped at 35)")

    deal.score = round(max(0.0, min(100.0, score)), 1)
    deal.score_reasons = reasons
    return deal


def rank(deals: list[Deal], min_score: float = 45.0) -> list[Deal]:
    """Filter out expired deals and deals below min_score, sorted descending by score."""
    scored: list[Deal] = []
    for d in deals:
        if d.score is None:
            score_deal(d)
        if d.is_expired:
            continue
        if (d.score or 0.0) >= min_score:
            scored.append(d)
    scored.sort(key=lambda d: d.score or 0.0, reverse=True)
    return scored


def refresh_board(previous: list[Deal], fresh: list[Deal]) -> list[Deal]:
    """Daily recheck of boarded deals against the fresh feed (rule 2).

    A boarded deal whose fresh feed entry is marked expired (or whose
    expiry has passed) is dropped immediately instead of waiting for
    natural turnover. Exception: if the merchant page was rechecked and
    still lists the price, the deal is kept but relabelled via
    merchant_still_listed so output must flag it as status-unknown.
    Rechecking reads only the public RSS feed; a blocked source means
    "not rechecked", never a bypass.
    """
    fresh_by_key = {(d.deal_url or d.title).strip().lower(): d for d in fresh}
    kept: list[Deal] = []
    for deal in previous:
        key = (deal.deal_url or deal.title).strip().lower()
        current = fresh_by_key.get(key)
        if current is not None and current.is_expired and not deal.is_expired:
            if deal.merchant_still_listed:
                deal.expired = True
                deal.verification_level = "feed_only"
                kept.append(deal)
            # else: dropped from the board today
            continue
        if deal.is_expired and not deal.merchant_still_listed:
            continue
        kept.append(deal)
    return kept


def filter_history_review(deals: list[Deal]) -> tuple[list[Deal], int]:
    """Filter stock/history items before any retrospective output (rule 7).

    Expired or past-expiry items are removed; items with no expiry date
    and no expired flag stay out unless reverified_live is set (original
    post rechecked and still valid). Returns (kept, filtered_count) so
    callers must state how many were filtered.
    """
    kept: list[Deal] = []
    filtered = 0
    for deal in deals:
        if deal.is_expired:
            filtered += 1
        elif not deal.expires_at and not deal.reverified_live:
            filtered += 1
        else:
            kept.append(deal)
    return kept, filtered
